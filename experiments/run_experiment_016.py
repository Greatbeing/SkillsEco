#!/usr/bin/env python3
"""Exp016: non-uniform hub budget, trigger segment only.
Criteria pre-registered in EXPERIMENT_016_PREREGISTRATION.md.
One batched live-model call per arm (gemini-2.5-flash)."""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import scan
from skillseco.hub import hub_description, hub_description_nonuniform

HELPER = str(Path("~/workspace/custom-connectors/custom.gemini/bin/gemini_api.py").expanduser())
skills = [s for s in scan([str(Path("~/workspace/custom-skills").expanduser())])["skills"]
          if s.status == "active"]
tasks = [json.loads(l) for l in open(Path(__file__).parent / "tasks_012_holdout.jsonl")]

desc_a, tier_a = hub_description(skills)
desc_b, info_b = hub_description_nonuniform(skills)
native = "\n".join(f"- {s.name}: {' '.join((s.trigger_description or s.description or '').split())}"
                   for s in skills)
arms = {"A_uniform": desc_a, "B_nonuniform": desc_b, "C_native_flat": native}

PROMPT = """You are an AI agent. Your resident skill catalogue (the only skill
information you have before deciding to consult it) is:

{catalogue}

For each task below, decide segment 1 only: (1) load: would you consult
this catalogue/hub for this task? (2) pick: the one skill name you expect
to find/use for this task, or null if none. For folded families like
ljg-*(26):paper/book, the full name is prefix+member (e.g. ljg-paper);
for *-writing(17):luxun, the full name is member+suffix (luxun-writing).
Answer ONLY a JSON array of 40 objects {{"id": "...", "load": true/false,
"pick": "name-or-null"}} in task order, no other text.

Tasks:
{tasks}"""

results = {"population": len(skills), "tasks": len(tasks), "arms": {}}
for arm, catalogue in arms.items():
    task_text = "\n".join(f'{t["id"]}: {t["task"]}' for t in tasks)
    prompt = PROMPT.format(catalogue=catalogue, tasks=task_text)
    out = subprocess.run(["python3", HELPER, "generate", "--prompt", prompt,
                          "--model", "gemini-2.5-flash"],
                         capture_output=True, text=True, timeout=600)
    if out.returncode != 0:
        print(arm, "FAILED", out.stderr[-500:]); sys.exit(1)
    m = re.search(r"\[.*\]", out.stdout, re.S)
    answers = {a["id"]: a for a in json.loads(m.group(0))}
    loads = sum(1 for t in tasks if answers.get(t["id"], {}).get("load"))
    hits = sum(1 for t in tasks if answers.get(t["id"], {}).get("pick") == t["gold"])
    misses = [(t["id"], t["gold"], answers.get(t["id"], {}).get("pick"))
              for t in tasks if answers.get(t["id"], {}).get("pick") != t["gold"]]
    results["arms"][arm] = {
        "resident_bytes": len(catalogue.encode()),
        "load_rate": loads / len(tasks), "pick_gold_rate": hits / len(tasks),
        "hits": hits, "misses": misses,
        "answers": [answers.get(t["id"]) for t in tasks]}
    print(arm, results["arms"][arm]["resident_bytes"], "bytes",
          "load", loads, "hits", hits, "/", len(tasks))

a, b = results["arms"]["A_uniform"], results["arms"]["B_nonuniform"]
results["tier_a"] = tier_a
results["info_b"] = {k: v for k, v in info_b.items() if k != "glossed"}
results["glossed_b"] = info_b.get("glossed", [])
results["H1_B_le_1024"] = b["resident_bytes"] <= 1024
results["H2_B_ge_A_plus_010_and_load"] = (
    b["pick_gold_rate"] >= a["pick_gold_rate"] + 0.10
    and b["load_rate"] >= a["load_rate"])
print("H1", results["H1_B_le_1024"], "H2", results["H2_B_ge_A_plus_010_and_load"])
Path(__file__).with_name("results_016.json").write_text(
    json.dumps(results, ensure_ascii=False, indent=1))
