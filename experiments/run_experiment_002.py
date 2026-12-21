#!/usr/bin/env python3
"""Experiment 002 runner: body-aware rerank vs metadata-only (P1).

Protocol: docs/EXPERIMENT_002.md (preregistered). Dataset is downloaded
read-only data, never installed/executed:

  git clone --depth 1 https://github.com/obra/superpowers
  git clone --depth 1 https://github.com/anthropics/skills
  git clone --depth 1 https://github.com/alirezarezvani/claude-skills

Usage: python3 experiments/run_experiment_002.py \
    --core /path/superpowers --core /path/anthropics-skills \
    --distractors /path/claude-skills --out experiments/results_002.json
"""
import argparse
import json
import random
import re
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import scan  # noqa: E402
from skillseco.selector import TfidfEmbedder  # noqa: E402

SEED = 20261221
GENERIC = {"overview", "usage", "instructions", "example", "examples",
           "introduction", "getting started", "quick start", "notes",
           "reference", "resources", "workflow", "process", "steps",
           "requirements", "prerequisites", "output", "outputs", "input",
           "inputs", "when to use", "how to use", "best practices",
           "troubleshooting", "faq", "summary", "conclusion", "license"}
STOP = {"the", "a", "an", "and", "or", "of", "to", "for", "with", "in",
        "on", "your", "you", "this", "that", "how", "what", "when"}


def tokens(text):
    return {w for w in re.findall(r"[a-z][a-z0-9_-]{2,}", text.lower())
            if w not in STOP}


def body_of(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4:]
    return text


def headings(body):
    out = []
    for line in body.splitlines():
        m = re.match(r"^#{2,3}\s+(.+)$", line.strip())
        if not m:
            continue
        h = re.sub(r"[`*_#>\[\]()]", "", m.group(1))
        h = re.sub(r"^\s*(step\s*)?\d+[\).\:\-]\s*", "", h, flags=re.I)
        h = re.sub(r"\s+", " ", h).strip(" :-")
        if h:
            out.append(h)
    return out


def build_tasks(core_skills, bodies):
    rng = random.Random(SEED)
    names = sorted(s.name for s in core_skills)
    rng.shuffle(names)
    split = {n: ("calibration" if i < len(names) // 2 else "heldout")
             for i, n in enumerate(names)}
    tasks = []
    for s in core_skills:
        meta_tokens = tokens(s.name + " " + s.trigger_description)
        cands = []
        for h in headings(bodies[s.name]):
            words = h.split()
            if not (3 <= len(words) <= 9) or h.lower() in GENERIC:
                continue
            ht = tokens(h)
            if not ht or len(ht & meta_tokens) / len(ht) >= 0.30:
                continue
            cands.append(h)
        rng.shuffle(cands)
        for h in cands[:3]:
            tasks.append({"kind": "body", "split": split[s.name],
                          "skill": s.name,
                          "task": f"Help me with the following: {h}"})
        desc = re.split(r"(?<=[.!?])\s", s.trigger_description.strip())[0]
        desc = re.sub(re.escape(s.name), "", desc, flags=re.I).strip()
        if len(desc.split()) >= 4:
            tasks.append({"kind": "metadata", "split": split[s.name],
                          "skill": s.name, "task": desc})
    return tasks


def rank(scores):
    return [n for n, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))]


def metrics(rows):
    if not rows:
        return {"n": 0}
    return {
        "n": len(rows),
        "hit@1": round(statistics.mean(r["rank"] == 1 for r in rows), 3),
        "hit@5": round(statistics.mean(r["rank"] <= 5 for r in rows), 3),
        "mrr@10": round(statistics.mean(
            1 / r["rank"] if r["rank"] <= 10 else 0 for r in rows), 3),
        "false_top1": round(statistics.mean(r["rank"] != 1 for r in rows), 3),
        "median_ms": round(statistics.median(r["ms"] for r in rows), 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", action="append", required=True)
    ap.add_argument("--distractors", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    core = scan(args.core)["skills"]
    pop = scan(args.core + [args.distractors])["skills"]
    pop = [s for s in pop if s.status == "active"]
    bodies = {s.name: body_of(s.path) for s in pop}
    tasks = build_tasks(core, bodies)

    emb = TfidfEmbedder()
    meta_text = {s.name: f"{s.name} {s.trigger_description} {' '.join(s.triggers)}"
                 for s in pop}
    names = [s.name for s in pop]
    meta_vecs = dict(zip(names, emb.embed([meta_text[n] for n in names])))
    body_emb = TfidfEmbedder()
    body_vecs = dict(zip(names, body_emb.embed([bodies[n] for n in names])))

    def run(task, weight):
        t0 = time.perf_counter()
        q = emb.embed_query(task["task"])
        meta_scores = {n: emb.cosine(q, meta_vecs[n]) for n in names}
        m_rank = rank(meta_scores)
        qb = body_emb.embed_query(task["task"])
        body_scores = {n: body_emb.cosine(qb, body_vecs[n]) for n in names}
        f_rank = rank(body_scores)
        cand = m_rank[:20]
        combined = {n: (1 - weight) * meta_scores[n] + weight * body_scores[n]
                    for n in names}
        c_rank = rank(combined)
        reranked = sorted(
            cand, key=lambda n: (-((1 - weight) * meta_scores[n]
                                    + weight * body_scores[n]), n))
        b_rank = reranked + [n for n in m_rank if n not in set(reranked)]
        ms = (time.perf_counter() - t0) * 1000
        gold = task["skill"]
        return {"M": m_rank.index(gold) + 1, "B": b_rank.index(gold) + 1,
                "F": f_rank.index(gold) + 1, "C": c_rank.index(gold) + 1,
                "ms": ms,
                "top1": {"M": m_rank[0], "B": b_rank[0], "F": f_rank[0],
                         "C": c_rank[0]}}

    # Calibration: choose w on body-only hit@5 (ties -> smaller w).
    cal = [t for t in tasks if t["split"] == "calibration" and t["kind"] == "body"]
    cal_scores = {}
    cal_scores_c = {}
    for w in (0.3, 0.5, 0.7):
        rs = [run(t, w) for t in cal]
        cal_scores[w] = statistics.mean(r["B"] <= 5 for r in rs)
        cal_scores_c[w] = statistics.mean(r["C"] <= 5 for r in rs)
    weight_b = max(sorted(cal_scores), key=lambda w: cal_scores[w])
    weight = max(sorted(cal_scores_c), key=lambda w: cal_scores_c[w])

    rows = []
    for t in tasks:
        r = run(t, weight)
        rows.append({**t, "ranks": {a: r[a] for a in "MBFC"},
                     "top1": r["top1"], "ms": round(r["ms"], 2)})

    summary = {}
    for split in ("calibration", "heldout"):
        for kind in ("body", "metadata"):
            sub = [r for r in rows if r["split"] == split and r["kind"] == kind]
            summary[f"{split}/{kind}"] = {
                arm: metrics([{"rank": r["ranks"][arm], "ms": r["ms"]}
                              for r in sub])
                for arm in "MBFC"}
    meta_chars = round(statistics.median(len(meta_text[n]) for n in names))
    body_chars = round(statistics.median(len(bodies[n]) for n in names))
    out = {"seed": SEED, "population": len(pop), "core_skills": len(core),
           "chosen_weight": weight,
           "calibration_body_hit5_by_weight": {str(k): round(v, 3)
                                               for k, v in cal_scores.items()},
           "exp003_weight": weight, "exp002_weight": weight_b,
           "calibration_body_hit5_C_by_weight": {str(k): round(v, 3)
                                                 for k, v in cal_scores_c.items()},
           "median_chars": {"metadata": meta_chars, "body": body_chars,
                            "rerank_reads_20_bodies": 20 * body_chars},
           "summary": summary, "rows": rows}
    Path(args.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in
                      ("population", "core_skills", "chosen_weight",
                       "calibration_body_hit5_by_weight", "median_chars",
                       "summary")}, indent=1))


if __name__ == "__main__":
    main()
