#!/usr/bin/env python3
"""Exp013: credit-density simulation. Pre-registered in
EXPERIMENT_013_014_PREREGISTRATION.md. Synthetic history, labeled."""
import json, math, random, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import scan
from skillseco.selector import TfidfEmbedder, select

HERE = Path(__file__).parent
POP = [s for s in scan([str(Path.home()/"workspace/custom-skills")])["skills"]
       if s.status == "active"]
HOLD = [json.loads(l) for l in (HERE/"tasks_012_holdout.jsonl").read_text().splitlines() if l.strip()]
HIST = [json.loads(l) for l in (HERE/"tasks_006.jsonl").read_text().splitlines() if l.strip()]
HIST = [t for t in HIST if t.get("gold")]
EMB = TfidfEmbedder(cross_lingual=True)
KW = dict(embedder=EMB, cross_lingual=True, seed=20261222, latin_min_coverage=0.0)  # isolate credit from Exp014 gate

def picks(task, stats=None):
    r = select(task, POP, ledger_stats=stats, **KW)
    return [c["skill"] for c in r["composition"]]

# cache selector picks for history tasks (credit-off execution model)
hist_picks = {t["id"]: picks(t["task"]) for t in HIST}
base = {t["id"]: picks(t["task"]) for t in HOLD}
base_exp = statistics.mean(t["gold"] in base[t["id"]] for t in HOLD)
base_top1 = statistics.mean(bool(base[t["id"]]) and base[t["id"]][0]==t["gold"] for t in HOLD)
print(f"pop={len(POP)} holdout={len(HOLD)} hist={len(HIST)} base_exp={base_exp:.3f} base_top1={base_top1:.3f}")

VALUE = {"success":1.0,"failure":-0.5}
def synth_stats(n, rng):
    stats = {}
    for _ in range(n):
        t = rng.choice(HIST)
        comp = hist_picks[t["id"]] or [t["gold"]]
        p = 0.85 if t["gold"] in comp else 0.35
        v = VALUE["success" if rng.random()<p else "failure"]
        for name in comp:
            s = stats.setdefault(name, {"credit":0.0,"runs":0})
            s["credit"] += v/len(comp); s["runs"] += 1
    return stats

from multiprocessing import Pool
def eval_rep(args):
    n, rep = args
    rng = random.Random(1000*n+rep)
    stats = synth_stats(n, rng)
    hits=top=chg=0
    for t in HOLD:
        p = picks(t["task"], stats)
        hits += t["gold"] in p
        top += bool(p) and p[0]==t["gold"]
        chg += p != base[t["id"]]
    return n, hits/len(HOLD), top/len(HOLD), chg/len(HOLD)

out = {"meta":{"synthetic":True,"p_success_gold":0.85,"p_success_other":0.35,
       "population":len(POP),"base_exposure":round(base_exp,3),
       "base_top1":round(base_top1,3)},"by_n":{}}
for n in (200,400):
    with Pool(8) as pool:
        res = pool.map(eval_rep, [(n,rep) for rep in range(30)])
    exps=[r[1] for r in res]; top1s=[r[2] for r in res]; changes=[r[3] for r in res]
    d = [e-base_exp for e in exps]
    mean_d = statistics.mean(d); sd = statistics.stdev(d) if len(d)>1 else 0
    ci = 1.96*sd/math.sqrt(len(d))
    row = {"exposure_mean":round(statistics.mean(exps),3),
           "delta_mean":round(mean_d,4),"delta_ci95":[round(mean_d-ci,4),round(mean_d+ci,4)],
           "top1_mean":round(statistics.mean(top1s),3),
           "pick_change_rate":round(statistics.mean(changes),3)}
    out["by_n"][str(n)] = row
    print(n, row)
(HERE/"results_013b.json").write_text(json.dumps(out,indent=1))
print("written results_013.json")
