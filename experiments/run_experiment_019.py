#!/usr/bin/env python3
"""Exp019: within-cycle peeling vs Exp018 single-round hunt-poison.
Pre-registered in EXPERIMENT_019_PREREGISTRATION.md (committed first).
Identical to Exp018 (same seeds/DGP/arms) except arm D flags via
peel_toxicity; same +0.025 line, recall target >=0.25.
5 arms (control / credit / credit+audit / new architecture /
old policy) x 3 regimes (clean / polluted / toxic), 16 paired
replicates, 4 epochs x 50 history draws. Arm D calls the live
system's toxicity posterior (skillseco.organize) — the experiment
tests the shipped loop, not a parallel reimplementation.
Synthetic feedback, labeled; see preregistration for limits."""
import copy, json, math, os, random, statistics, sys, tempfile, time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import Skill, scan
from skillseco.selector import TfidfEmbedder, select
from skillseco.policy import evaluate as policy_evaluate
from skillseco.negative import audit
from skillseco.organize import peel_toxicity

# Equivalent-computation embed cache (same as Exp017, verified there).
_embed_cache = {}
_orig_embed = TfidfEmbedder.embed


def _cached_embed(self, texts):
    key = (self.cross_lingual, self.extended_concepts, tuple(texts))
    hit = _embed_cache.get(key)
    if hit is None:
        vecs = _orig_embed(self, texts)
        _embed_cache[key] = (vecs, dict(self._idf))
        return vecs
    vecs, idf = hit
    self._idf = dict(idf)
    return vecs


TfidfEmbedder.embed = _cached_embed

HERE = Path(__file__).parent
BASE_POP = [s for s in scan([str(Path.home() / "workspace/custom-skills")])["skills"]
            if s.status == "active"]
HOLD = [json.loads(l) for l in (HERE / "tasks_012_holdout.jsonl").read_text().splitlines() if l.strip()]
ALL_HIST = [t for t in (json.loads(l) for l in (HERE / "tasks_006.jsonl").read_text().splitlines() if l.strip())
            if t.get("gold")]
# Pre-registered split: 57 history pool / 30 eval (seed 18018).
_rng = random.Random(18018)
_idx = list(range(len(ALL_HIST)))
_rng.shuffle(_idx)
EVAL = [ALL_HIST[i] for i in sorted(_idx[:30])]
HIST = [ALL_HIST[i] for i in sorted(_idx[30:])]
EMB = TfidfEmbedder(cross_lingual=True)
KW = dict(embedder=EMB, cross_lingual=True, seed=20261222, latin_min_coverage=0.0)
EPOCHS, PER_EPOCH, REPS = 4, 50, 16
HOLD_GOLDS = {t["gold"] for t in HOLD}
EVAL_GOLDS = {t["gold"] for t in EVAL}
TOXIC_N = 8


def picks(task, pop, stats):
    r = select(task, pop, ledger_stats=stats, **KW)
    return [c["skill"] for c in r["composition"]]


def calibrate_toxic():
    """Toxic set: seeded sample of frequently-selected skills (calibration
    pass over the history pool), excluding holdout golds. Deterministic."""
    from collections import Counter
    comp = Counter()
    for t in HIST:
        for n in picks(t["task"], BASE_POP, None):
            comp[n] += 1
    eligible = sorted(n for n, c in comp.items()
                      if c >= 2 and n not in HOLD_GOLDS)
    return set(random.Random(18018).sample(eligible, TOXIC_N)), eligible


TOXIC, TOXIC_ELIGIBLE = calibrate_toxic()


def polluted_pop():
    rng = random.Random(17017)
    pop = list(BASE_POP)
    for s in rng.sample(BASE_POP, 15):
        c = copy.copy(s)
        c.name = s.name + "-v2"
        pop.append(c)
    tmp = Path(tempfile.mkdtemp(prefix="exp018-stale-"))
    old = time.time() - 400 * 86400
    for i in range(10):
        p = tmp / f"generic-helper-{i}.md"
        p.write_text("generic helper\n")
        os.utime(p, (old, old))
        pop.append(Skill(
            name=f"generic-helper-{i}", path=str(p),
            description="General purpose helper for any task: writing, "
                        "research, analysis, coding, planning, review.",
            trigger_description="Use for any task that needs help with "
                                "writing research analysis or planning.",
            triggers=[], status="active", description_source="derived",
            chars=800, body="General helper. Helps with writing, research, "
                            "analysis, coding, planning and review tasks."))
    return pop


def apply_audit(pop, evidence, credit):
    """Deterministic structure (arm C/D/E shared): niche-duplicate merge
    loser + stale removal, approval assumed (Exp017口径)."""
    report = {"per_skill": {n: {"evidence": e} for n, e in evidence.items()},
              "per_composition": []}
    removed, drop = {}, set()
    aud = audit(pop, report, embedder=EMB)
    order = {s.name: i for i, s in enumerate(pop)}
    for f in aud["findings"]:
        if f["kind"] == "niche_duplicate":
            a, b = f["a"], f["b"]
            if a in drop or b in drop:
                continue
            ca, cb = credit.get(a, 0.0), credit.get(b, 0.0)
            loser = b if ca > cb else a if cb > ca else max(a, b, key=lambda n: order[n])
            drop.add(loser)
            removed["niche_duplicate_merge"] = removed.get("niche_duplicate_merge", 0) + 1
        elif f["kind"] == "stale_no_evidence" and f["skill"] not in drop:
            drop.add(f["skill"])
            removed["stale_no_evidence"] = removed.get("stale_no_evidence", 0) + 1
    return [s for s in pop if s.name not in drop], removed, drop


def apply_old_policy(pop, evidence):
    report = {"per_skill": {n: {"evidence": e} for n, e in evidence.items()},
              "per_composition": []}
    drop = {a["skill"] for a in policy_evaluate(pop, report)["actions"]
            if a["action"] in ("retire_candidate", "demote_or_fix_contract")}
    return [s for s in pop if s.name not in drop], drop


def p_success(comp, gold, regime):
    if regime == "toxic" and TOXIC & set(comp):
        return 0.15
    return 0.85 if gold in comp else 0.35


def run_arm(arm, regime, seq, uniforms, cache):
    pop = polluted_pop() if regime == "polluted" else list(BASE_POP)
    use_credit = arm in ("B", "C", "D", "E")
    credit, evidence, evaluations = {}, {}, []
    removed_total, cold, dropped = {}, set(), set()
    hist_success = 0
    for epoch in range(EPOCHS):
        stats = ({n: {"credit": c, "runs": evidence.get(n, {}).get("runs", 0)}
                  for n, c in credit.items()} if use_credit and credit else None)
        pop_key = tuple(s.name for s in pop)
        credit_key = (tuple(sorted((n, round(c, 6)) for n, c in credit.items()))
                      if stats else ())
        for j in range(PER_EPOCH):
            idx = epoch * PER_EPOCH + j
            t = seq[idx]
            key = (pop_key, credit_key, t["id"])
            if key not in cache:
                cache[key] = picks(t["task"], pop, stats)
            comp = cache[key]
            p = p_success(comp, t["gold"], regime)
            u, u2 = uniforms[idx]
            toxic_hit = regime == "toxic" and bool(TOXIC & set(comp))
            if u < p:
                outcome, value = "success", 1.0
                hist_success += 1
            elif u2 < (0.7 if toxic_hit else 0.25):
                outcome, value = "negative_transfer", -1.0
            else:
                outcome, value = "failure", -0.5
            evaluations.append({"composition": list(comp), "outcome": outcome})
            for name in comp or []:
                credit[name] = credit.get(name, 0.0) + value / len(comp)
                e = evidence.setdefault(name, {"runs": 0, "success": 0,
                                               "failure": 0, "regressions": 0})
                e["runs"] += 1
                e["success" if outcome == "success" else
                  "regressions" if outcome == "negative_transfer"
                  else "failure"] += 1
        for e in evidence.values():
            e["success_rate"] = e["success"] / e["runs"] if e["runs"] else None
            e["negative_transfer"] = e["regressions"]
        if epoch < EPOCHS - 1 and arm in ("C", "D", "E"):
            pop, removed, drop = apply_audit(pop, evidence, credit)
            for k, v in removed.items():
                removed_total[k] = removed_total.get(k, 0) + v
            dropped |= drop
            if arm == "D":
                flagged = set(peel_toxicity(evaluations)["flagged"])
                new_cold = flagged & {s.name for s in pop}
                cold |= new_cold
                pop = [s for s in pop if s.name not in new_cold]
            elif arm == "E":
                pop, drop = apply_old_policy(pop, evidence)
                dropped |= drop
    stats = ({n: {"credit": c, "runs": evidence.get(n, {}).get("runs", 0)}
              for n, c in credit.items()} if use_credit and credit else None)
    pop_key = tuple(s.name for s in pop)
    credit_key = (tuple(sorted((n, round(c, 6)) for n, c in credit.items()))
                  if stats else ())

    def evaluate(tasks):
        hits = util = tox_in = 0.0
        for t in tasks:
            key = (pop_key, credit_key, t["id"])
            if key not in cache:
                cache[key] = picks(t["task"], pop, stats)
            comp = cache[key]
            hits += t["gold"] in comp
            util += p_success(comp, t["gold"], regime)
            tox_in += bool(TOXIC & set(comp))
        n = len(tasks)
        return hits / n, util / n, tox_in / n

    exp_eval, util_eval, tox_eval = evaluate(EVAL)
    exp_hold, util_hold, _ = evaluate(HOLD)
    return {
        "exposure": exp_eval, "utility": util_eval,
        "toxic_in_comp": tox_eval,
        "holdout_exposure": exp_hold, "holdout_utility": util_hold,
        "hist_success_rate": hist_success / (EPOCHS * PER_EPOCH),
        "pop_size": len(pop), "removed": removed_total,
        "cold": sorted(cold), "dropped": sorted(dropped),
        "gold_cold": len(cold & (EVAL_GOLDS | HOLD_GOLDS)),
        "gold_dropped": len(dropped & (EVAL_GOLDS | HOLD_GOLDS)),
    }


def run_rep(args):
    regime, rep = args
    rng = random.Random(18000 + rep)
    seq = [rng.choice(HIST) for _ in range(EPOCHS * PER_EPOCH)]
    uniforms = [(rng.random(), rng.random()) for _ in range(EPOCHS * PER_EPOCH)]
    cache = {}
    return regime, rep, {arm: run_arm(arm, regime, seq, uniforms, cache)
                         for arm in "ABCDE"}


def paired(rows, a, b, key):
    d = [r[a][key] - r[b][key] for r in rows]
    m = statistics.mean(d)
    sd = statistics.stdev(d) if len(d) > 1 else 0.0
    ci = 1.96 * sd / math.sqrt(len(d))
    return {"mean_delta": round(m, 4),
            "ci95": [round(m - ci, 4), round(m + ci, 4)]}


if __name__ == "__main__":
    print("toxic set:", sorted(TOXIC), "eligible:", TOXIC_ELIGIBLE)
    jobs = [(regime, rep) for regime in ("clean", "polluted", "toxic")
            for rep in range(REPS)]
    with Pool(8) as pool:
        results = pool.map(run_rep, jobs)
    out = {"meta": {"synthetic": True, "reps": REPS, "epochs": EPOCHS,
                    "per_epoch": PER_EPOCH, "base_population": len(BASE_POP),
                    "history_pool": len(HIST), "eval_tasks": len(EVAL),
                    "holdout": len(HOLD), "toxic_set": sorted(TOXIC),
                    "p_success": {"gold": 0.85, "other": 0.35, "toxic": 0.15}},
           "regimes": {}}
    for regime in ("clean", "polluted", "toxic"):
        rows = [r for reg, rep, r in sorted(results) if reg == regime]
        entry = {"arms": {}, "paired": {}}
        for arm in "ABCDE":
            entry["arms"][arm] = {
                k: round(statistics.mean(r[arm][k] for r in rows), 4)
                for k in ("exposure", "utility", "toxic_in_comp",
                          "holdout_exposure", "holdout_utility",
                          "hist_success_rate", "pop_size",
                          "gold_cold", "gold_dropped")}
            entry["arms"][arm]["cold_mean"] = round(
                statistics.mean(len(r[arm]["cold"]) for r in rows), 2)
            entry["arms"][arm]["dropped_mean"] = round(
                statistics.mean(len(r[arm]["dropped"]) for r in rows), 2)
        for a, b in (("D", "B"), ("D", "C"), ("C", "B"), ("E", "B"), ("B", "A")):
            for key in ("utility", "exposure", "holdout_exposure"):
                entry["paired"][f"{a}-{b}:{key}"] = paired(rows, a, b, key)
        if regime == "toxic":
            cold_all = [set(r["D"]["cold"]) for r in rows]
            tp = sum(len(c & TOXIC) for c in cold_all)
            fp = sum(len(c - TOXIC) for c in cold_all)
            entry["detection"] = {
                "precision": round(tp / (tp + fp), 4) if tp + fp else None,
                "recall_mean": round(statistics.mean(
                    len(c & TOXIC) / len(TOXIC) for c in cold_all), 4),
                "cold_per_rep": [sorted(c) for c in cold_all]}
        out["regimes"][regime] = entry
        print(regime, json.dumps(entry, indent=1))
    (HERE / "results_019.json").write_text(json.dumps(out, indent=1))
    print("written results_019.json")
