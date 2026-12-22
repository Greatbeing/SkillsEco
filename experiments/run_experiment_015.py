#!/usr/bin/env python3
"""Exp015: hub two-level disclosure vs native flat vs selector (reference).
Criteria pre-registered in EXPERIMENT_015_PREREGISTRATION.md."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import scan
from skillseco.hub import hub_description, render_hub

skills = [s for s in scan([str(Path("~/workspace/custom-skills").expanduser())])["skills"]
          if s.status == "active"]
tasks = [json.loads(l) for l in open(Path(__file__).parent / "tasks_012_holdout.jsonl")]
by_name = {s.name: s for s in skills}
native_chars = sum(len(s.name) + len(s.trigger_description or s.description or "") for s in skills)
desc, tier = hub_description(skills)
hub_bytes = len(desc.encode())

def terms(text):
    return set(re.findall(r"[a-z][a-z0-9_-]{2,}", text.lower())) | set(re.findall(r"[\u4e00-\u9fff]{2,}", text))

exposed, failures = 0, []
for t in tasks:
    gold = by_name.get(t["gold"])
    if gold is None:
        failures.append((t["id"], t["gold"], "gold not in population")); continue
    summary = (gold.trigger_description or gold.description or "")[:tier] if tier > 0 else ""
    overlap = terms(summary + " " + gold.name) & terms(t["task"])
    present = gold.name in desc or (gold.name.split("-")[0]+"-*") in desc
    if present and overlap:
        exposed += 1
    else:
        failures.append((t["id"], t["gold"], "no trigger overlap" if present else "name absent"))

result = {"population": len(skills), "tasks": len(tasks), "tier": tier,
          "hub_bytes": hub_bytes, "native_flat_chars": native_chars,
          "hub_ratio": round(hub_bytes / native_chars, 4),
          "hub_exposure": exposed / len(tasks), "failures": failures,
          "selector_reference_exp012": 0.775}
print(json.dumps(result, ensure_ascii=False, indent=1))
Path(__file__).with_name("results_015.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
