#!/usr/bin/env python3
"""Experiment 006 runner: selector value vs population scale.

Protocol: docs/EXPERIMENT_006.md (preregistered). Populations are nested
(91 own < 250 < 524); manifest experiments/population_006.json, tasks
experiments/tasks_006.jsonl (frozen, sha256 in the protocol). Dataset
skills are downloaded read-only data, never installed/executed; only
name/description/body text is read by scan(), as in Exp 002-004.

Arm A (native discovery): the tier's full name+description listing plus
the task go to one fixed model, which returns a ranked top-5. Arm B
(selector): shipped select(), TF-IDF path, body-aware + cross-lingual
on, no fulfillment memory, fixed seed.

Usage: python3 experiments/run_experiment_006.py \
    --own /path/custom-skills \
    --core /path/superpowers --core /path/anthropics-skills \
    --distractors /path/claude-skills \
    --arm both --out experiments/results_006.jsonl

Arm A needs GEMINI_API_KEY in the environment (or the owner's Muse
connector surrogate, used automatically when importable). Checkpointed:
rerunning with the same --out resumes; completed cells are not re-asked.
"""
import argparse
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import Skill, scan  # noqa: E402
from skillseco.selector import TfidfEmbedder, select  # noqa: E402

SEED = 20261221
MODEL = "gemini-2.5-flash"
PROMPT = """You are an agent with a library of skills. Below is the full list of available skills (name: description). For the task at the end, choose the skills you would load before starting, best first, at most 5. Reply with ONLY a JSON array of skill names, e.g. ["name-one", "name-two"]. No other text.

SKILLS:
{listing}

TASK:
{task}"""


def gemini(prompt, model):
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0, "maxOutputTokens": 4096}}
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        url = ("https://generativelanguage.googleapis.com/v1beta/models/"
               f"{model}:generateContent?key={key}")
        req = urllib.request.Request(
            url, data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=300) as resp:
            return json.loads(resp.read())
    sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
    from dynamic_credentials import (read_json_response,
                                     url_with_surrogate_query_param)
    url = url_with_surrogate_query_param(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent", "custom.gemini",
        allowed_hosts=["generativelanguage.googleapis.com"])

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            raise RuntimeError("redirect refused")

    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.build_opener(NoRedirect()).open(req, timeout=300) as r:
        return read_json_response(r)


def parse_picks(text, valid):
    picks = []
    m = re.search(r"\[.*?\]", text, re.S)
    if m:
        try:
            for name in json.loads(m.group(0)):
                if name in valid and name not in picks:
                    picks.append(name)
        except Exception:
            picks = []
    if not picks:  # fallback: known names in order of appearance
        found = sorted(((text.find(n), n) for n in valid if n in text))
        picks = [n for _, n in found]
    return picks[:5]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--own", required=True)
    ap.add_argument("--core", action="append", default=[])
    ap.add_argument("--distractors")
    ap.add_argument("--dataset-json",
                    help="gzipped JSON export of core+distractors "
                         "(name/description/triggers/body) instead of roots")
    ap.add_argument("--arm", choices=["A", "B", "both"], default="both")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--out", required=True)
    here = Path(__file__).parent
    ap.add_argument("--tasks", default=str(here / "tasks_006.jsonl"))
    ap.add_argument("--population", default=str(here / "population_006.json"))
    args = ap.parse_args()

    manifest = json.loads(Path(args.population).read_text(encoding="utf-8"))
    tasks = [json.loads(l) for l in
             Path(args.tasks).read_text(encoding="utf-8").splitlines() if l.strip()]
    all_skills = {}
    for s in scan([args.own])["skills"]:
        all_skills.setdefault(s.name, s)
    if args.dataset_json:
        import gzip
        d = json.load(gzip.open(args.dataset_json, "rt", encoding="utf-8"))
        for label in ("core_superpowers", "core_anthropics", "distractors"):
            for r in d[label]:
                all_skills.setdefault(r["name"], Skill(
                    name=r["name"], path=r["path"],
                    trigger_description=r["trigger_description"],
                    triggers=r["triggers"], role=r["role"] or "other",
                    family=r["family"] or "core", status=r["status"],
                    chars=r["activation_cost"], body=r["body"]))
    else:
        for root in args.core + [args.distractors]:
            for s in scan([root])["skills"]:
                # First root wins on name collision (own > core >
                # distractors); collision names were excluded from the
                # distractor pool in the manifest, so tiers never
                # contain duplicates.
                all_skills.setdefault(s.name, s)

    done = set()
    out_path = Path(args.out)
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                done.add((r["tier"], r["task_id"], r["arm"]))
    out_f = out_path.open("a", encoding="utf-8")

    def emit(row):
        out_f.write(json.dumps(row, ensure_ascii=False) + "\n")
        out_f.flush()
        print(row["tier"], row["task_id"], row["arm"],
              "gold_hit", row["gold_hit"], "top1_hit", row["top1_hit"],
              flush=True)

    last_tokens, last_end = 0, 0.0
    for tier in ("91", "250", "524"):
        names = manifest["tiers"][tier]
        skills = [all_skills[n] for n in names]
        assert len(skills) == int(tier)
        order = sorted(names)
        random.Random(SEED + int(tier)).shuffle(order)
        by_name = {s.name: s for s in skills}
        listing = "\n".join(
            f"- {n}: {by_name[n].trigger_description}" for n in order)
        for task in tasks:
            if tier not in task["tiers"]:
                continue
            gold = task["gold"]
            if args.arm in ("B", "both") and (tier, task["id"], "B") not in done:
                res = select(task["task"], skills,
                             embedder=TfidfEmbedder(cross_lingual=True),
                             use_fulfillment_memory=False,
                             body_aware=True, cross_lingual=True, seed=SEED,
                             extended_concepts=False, budget_chars=32000,
                             strip_wrapper=False, heading_normalize=False,
                             # 固定为 006 运行时的基线配置，保证冻结实验可复现
                             body_weight=0.7, coverage_weight=0.0,
                             body_floor_scale=0.7, heading_weight=0.0,
                             allow_oversize_single=False)
                comp = [c["skill"] for c in res["composition"]]
                emit({"tier": tier, "task_id": task["id"], "arm": "B",
                      "set": task["set"], "source": task["source"],
                      "gold": gold, "picks": comp,
                      "gold_hit": gold in comp,
                      "top1_hit": bool(comp) and comp[0] == gold,
                      "empty": not comp,
                      "activation_chars": res["activation_chars"],
                      "metadata_chars": res["metadata_chars"],
                      "context_chars": res["activation_chars"]})
            if args.arm in ("A", "both") and (tier, task["id"], "A") not in done:
                prompt = PROMPT.format(listing=listing, task=task["task"])
                row = None
                for attempt in range(3):
                    # Pace to <=200k prompt tokens/min (provider TPM).
                    wait = last_end + last_tokens / 200000 * 60 - time.time()
                    if wait > 0:
                        time.sleep(wait)
                    try:
                        data = gemini(prompt, args.model)
                    except urllib.error.HTTPError as e:
                        if e.code == 429:
                            print("HTTP 429: stopping, checkpoint saved",
                                  flush=True)
                            out_f.close()
                            sys.exit(3)
                        print("HTTP", e.code, "attempt", attempt, flush=True)
                        time.sleep(10 * (attempt + 1))
                        continue
                    except Exception as e:  # timeout etc.
                        print("error", type(e).__name__, "attempt", attempt,
                              flush=True)
                        time.sleep(10 * (attempt + 1))
                        continue
                    usage = data.get("usageMetadata", {})
                    last_tokens = usage.get("promptTokenCount", 0)
                    last_end = time.time()
                    text = "\n".join(
                        p["text"] for c in data.get("candidates", [])
                        for p in c.get("content", {}).get("parts", [])
                        if "text" in p)
                    picks = parse_picks(text, set(names))
                    row = {"tier": tier, "task_id": task["id"], "arm": "A",
                           "set": task["set"], "source": task["source"],
                           "gold": gold, "picks": picks,
                           "gold_hit": gold in picks,
                           "top1_hit": bool(picks) and picks[0] == gold,
                           "empty": not picks,
                           "listing_chars": len(listing),
                           "prompt_chars": len(prompt),
                           "context_chars": len(listing),
                           "gold_position": order.index(gold) + 1,
                           "usage": usage, "raw_reply": text[:500],
                           "attempts": attempt + 1, "model": args.model}
                    if picks:
                        break
                    print("unparseable reply, retry", attempt, flush=True)
                if row is None:
                    row = {"tier": tier, "task_id": task["id"], "arm": "A",
                           "set": task["set"], "source": task["source"],
                           "gold": gold, "picks": [], "gold_hit": False,
                           "top1_hit": False, "empty": True,
                           "listing_chars": len(listing),
                           "context_chars": len(listing),
                           "gold_position": order.index(gold) + 1,
                           "usage": {}, "raw_reply": "", "attempts": 3,
                           "model": args.model, "failed": True}
                emit(row)
    out_f.close()
    print("DONE")


if __name__ == "__main__":
    main()
