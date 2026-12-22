#!/usr/bin/env python3
"""Exp017: self-organization leg. Pre-registered in
EXPERIMENT_017_PREREGISTRATION.md (committed before this runner).
Longitudinal paired simulation: 4 arms (control / credit / structure /
structure+credit) x 2 regimes (clean real population / polluted),
24 replicates, 4 epochs x 50 history draws, Exp012 holdout eval.
Synthetic feedback, labeled; see preregistration for limits."""
import copy, json, math, os, random, statistics, sys, tempfile, time
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import Skill, scan
from skillseco.selector import TfidfEmbedder, select
from skillseco.policy import evaluate as policy_evaluate
from skillseco.negative import audit
from skillseco.hub import hub_description_nonuniform, direct_by_credit

# Equivalent-computation cache: TfidfEmbedder.embed is a pure function of
# the document list (plus _idf side effect used by embed_query). Caching
# by exact document tuple returns identical vectors; verified against the
# uncached smoke replicate before the full run. Without it the selector
# re-embeds all skill bodies on every call (~0.17s/select).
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
HIST = [t for t in (json.loads(l) for l in (HERE / "tasks_006.jsonl").read_text().splitlines() if l.strip())
        if t.get("gold")]
EMB = TfidfEmbedder(cross_lingual=True)
KW = dict(embedder=EMB, cross_lingual=True, seed=20261222, latin_min_coverage=0.0)
EPOCHS, PER_EPOCH, REPS = 4, 50, 24
HOLD_GOLDS = {t["gold"] for t in HOLD}


def polluted_pop():
    rng = random.Random(17017)
    pop = list(BASE_POP)
    for s in rng.sample(BASE_POP, 15):
        c = copy.copy(s)
        c.name = s.name + "-v2"
        pop.append(c)
    tmp = Path(tempfile.mkdtemp(prefix="exp017-stale-"))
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


def picks(task, pop, stats):
    r = select(task, pop, ledger_stats=stats, **KW)
    return [c["skill"] for c in r["composition"]]


def apply_structure(pop, evidence, credit):
    """Apply audit/policy proposals (approval assumed, per prereg).
    Returns (new_pop, removed_by_kind)."""
    report = {"per_skill": {n: {"evidence": e} for n, e in evidence.items()},
              "per_composition": []}
    removed = {}
    drop = set()
    for a in policy_evaluate(pop, report)["actions"]:
        if a["action"] in ("retire_candidate", "demote_or_fix_contract"):
            drop.add(a["skill"])
            removed[a["action"]] = removed.get(a["action"], 0) + 1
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


def run_arm(arm, regime, seq, uniforms):
    pop = list(BASE_POP) if regime == "clean" else polluted_pop()
    use_credit = arm in ("B", "D")
    use_structure = arm in ("C", "D")
    credit, evidence = {}, {}
    removed_total, gold_removed = {}, set()
    hist_success = 0
    cache = {}
    for epoch in range(EPOCHS):
        stats = ({n: {"credit": c, "runs": evidence.get(n, {}).get("runs", 0)}
                  for n, c in credit.items()} if use_credit and credit else None)
        pop_key = tuple(s.name for s in pop)
        for j in range(PER_EPOCH):
            idx = epoch * PER_EPOCH + j
            t = seq[idx]
            key = (epoch, pop_key, t["id"])
            if key not in cache:
                cache[key] = picks(t["task"], pop, stats)
            comp = cache[key]
            p = 0.85 if t["gold"] in comp else 0.35
            u, u2 = uniforms[idx]
            if u < p:
                outcome, value = "success", 1.0
                hist_success += 1
            elif u2 < 0.25:
                outcome, value = "regressions", -1.0
            else:
                outcome, value = "failure", -0.5
            for name in comp or []:
                credit[name] = credit.get(name, 0.0) + value / len(comp)
                e = evidence.setdefault(name, {"runs": 0, "success": 0,
                                               "failure": 0, "regressions": 0})
                e["runs"] += 1
                e[outcome] += 1
        for e in evidence.values():
            e["success_rate"] = e["success"] / e["runs"] if e["runs"] else None
            e["negative_transfer"] = e["regressions"]
        if use_structure and epoch < EPOCHS - 1:
            pop, removed, drop = apply_structure(pop, evidence, credit)
            for k, v in removed.items():
                removed_total[k] = removed_total.get(k, 0) + v
            gold_removed |= (drop & HOLD_GOLDS)
    # final structure state also after last epoch? No: prereg applies at
    # epoch boundaries during the run; final eval uses population as-is.
    stats = ({n: {"credit": c, "runs": evidence.get(n, {}).get("runs", 0)}
              for n, c in credit.items()} if use_credit and credit else None)
    chars = {s.name: s.activation_cost for s in pop}
    hits = top = comp_size = act = 0
    for t in HOLD:
        p = picks(t["task"], pop, stats)
        hits += t["gold"] in p
        top += bool(p) and p[0] == t["gold"]
        comp_size += len(p)
        act += sum(chars.get(n, 0) for n in p)
    direct = direct_by_credit(pop, credit) if use_credit else []
    indexed = [s for s in pop if s.name not in set(direct)]
    hub_bytes = len(hub_description_nonuniform(indexed)[0].encode("utf-8"))
    return {
        "exposure": hits / len(HOLD), "top1": top / len(HOLD),
        "comp_size": comp_size / len(HOLD), "activation_chars": act / len(HOLD),
        "hist_success_rate": hist_success / (EPOCHS * PER_EPOCH),
        "pop_size": len(pop), "removed": removed_total,
        "gold_removed": len(gold_removed), "hub_bytes": hub_bytes,
        "direct_pinned": len(direct),
    }


def run_rep(args):
    regime, rep = args
    rng = random.Random(17000 + rep)
    seq = [rng.choice(HIST) for _ in range(EPOCHS * PER_EPOCH)]
    uniforms = [(rng.random(), rng.random()) for _ in range(EPOCHS * PER_EPOCH)]
    return regime, rep, {arm: run_arm(arm, regime, seq, uniforms)
                         for arm in "ABCD"}


def agg(rows, arm, key):
    vals = [r[arm][key] for r in rows]
    return round(statistics.mean(vals), 4)


def paired(rows, a, b, key="exposure"):
    d = [r[a][key] - r[b][key] for r in rows]
    m = statistics.mean(d)
    sd = statistics.stdev(d) if len(d) > 1 else 0.0
    ci = 1.96 * sd / math.sqrt(len(d))
    return {"mean_delta": round(m, 4),
            "ci95": [round(m - ci, 4), round(m + ci, 4)]}


if __name__ == "__main__":
    jobs = [(regime, rep) for regime in ("clean", "polluted")
            for rep in range(REPS)]
    with Pool(8) as pool:
        results = pool.map(run_rep, jobs)
    out = {"meta": {"synthetic": True, "reps": REPS, "epochs": EPOCHS,
                    "per_epoch": PER_EPOCH, "base_population": len(BASE_POP),
                    "holdout": len(HOLD), "history_pool": len(HIST),
                    "p_success_gold": 0.85, "p_success_other": 0.35,
                    "regression_share_of_failures": 0.25},
           "regimes": {}}
    for regime in ("clean", "polluted"):
        rows = [r for reg, rep, r in sorted(results) if reg == regime]
        entry = {"arms": {}, "paired": {}}
        for arm in "ABCD":
            removed = {}
            for r in rows:
                for k, v in r[arm]["removed"].items():
                    removed[k] = removed.get(k, 0) + v / len(rows)
            entry["arms"][arm] = {
                k: agg(rows, arm, k) for k in
                ("exposure", "top1", "comp_size", "activation_chars",
                 "hist_success_rate", "pop_size", "gold_removed",
                 "hub_bytes", "direct_pinned")}
            entry["arms"][arm]["removed_mean"] = {k: round(v, 2)
                                                  for k, v in removed.items()}
            entry["arms"][arm]["gold_removed_any_rate"] = round(
                statistics.mean(r[arm]["gold_removed"] >= 1 for r in rows), 3)
        for a, b in (("D", "B"), ("C", "A"), ("B", "A"), ("D", "A")):
            entry["paired"][f"{a}-{b}"] = paired(rows, a, b)
        out["regimes"][regime] = entry
        print(regime, json.dumps(entry, indent=1))
    (HERE / "results_017.json").write_text(json.dumps(out, indent=1))
    print("written results_017.json")
