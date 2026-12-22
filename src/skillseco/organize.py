"""Self-organization loop: the living system, not a simulation.

Exp017 falsified auto-applying the old policy (success-rate demote/retire
removed ~23/92 skills per epoch, gold included). The first-principles
diagnosis (2026-12-22): skills are non-rival information goods, population
size is not the cost, and outcome signal is only strong enough for
continuous weak adjustments plus toxicity hunting — never for
success-rate ranking culls. This module is the corrected architecture,
runnable end to end on real ledger/capture data:

  ledger + capture -> credit tiers (L0) -> audit proposals (deterministic)
  -> toxicity posterior (hunt poison, not mediocrity) -> cold layer (L1,
  reversible, recallable) -> hub render -> cycle log -> next cycle reads
  the state it wrote. L2 (merge/delete) stays behind the approval gate.

Action strength <= evidence strength. Demote means cold layer (hub body
searchable, zero resident exposure, one-command recall), never removal.
Blame is shared across the composition exactly like credit — the ledger's
old asymmetry (credit split, blame full-counted) is not repeated here.
Only regression / negative_transfer counts as toxicity evidence; a plain
failure without a baseline is weak signal and feeds credit only.
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .hub import direct_by_credit, render_hub
from .io_utils import read_text, write_text
from .ledger import classify, is_seed
from .negative import audit as negative_audit

# Pre-registered constants (Exp018 preregistration, 2026-12-22).
PRIOR_STRENGTH = 4.0        # Beta prior pseudo-runs at the population base rate
TOXIC_EXCESS = 0.15         # toxicity = regression-rate excess vs runs without it
TOXIC_PROBABILITY = 0.9     # posterior probability required to cold-layer
MIN_EFFECTIVE_RUNS = 5      # runs containing the skill (rate denominator)
STATE_VERSION = 1
POLICY_VERSION = 'toxicity-peel-v1'


# --------------------------------------------------------------- beta math
def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (Numerical
    Recipes betacf); stdlib has no betainc before 3.13's statistics."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < 1e-300:
        d = 1e-300
    d = 1.0 / d
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < 1e-300:
            d = 1e-300
        c = 1.0 + aa / c
        if abs(c) < 1e-300:
            c = 1e-300
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return h


def regularized_beta(x: float, a: float, b: float) -> float:
    """I_x(a, b): CDF of Beta(a, b) at x."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


# ---------------------------------------------------------- toxicity layer
def _composition(entry: dict) -> list:
    comp = entry.get("actual_composition") or entry.get("composition") or []
    return [c for c in comp if isinstance(c, str) and c]


from functools import lru_cache


@lru_cache(maxsize=8192)
def _p_excess(t1, n1, t0, n0, excess=TOXIC_EXCESS):
    """P(rate_with - rate_without > excess) under independent Beta
    posteriors (prior strength 4 at mean 0.25 both sides), by quadrature."""
    a1, b1 = 1.0 + t1, 3.0 + n1 - t1
    a0, b0 = 1.0 + t0, 3.0 + n0 - t0
    norm = math.lgamma(a0) + math.lgamma(b0) - math.lgamma(a0 + b0)
    total, steps = 0.0, 200
    for i in range(steps):
        y = (i + 0.5) / steps * (1.0 - excess)
        logpdf = (a0 - 1) * math.log(y) + (b0 - 1) * math.log(1 - y) - norm
        total += (math.exp(logpdf)
                  * (1.0 - regularized_beta(y + excess, a1, b1))
                  * (1.0 - excess) / steps)
    return total


def _toxicity_rows(evaluations: list) -> list:
    rows = []
    for e in evaluations:
        if is_seed(e) or "outcome" not in e:
            continue
        comp = _composition(e)
        if comp:
            rows.append((comp, classify(e) == "regression"))
    return rows


def _posteriors_from_rows(rows: list) -> dict:
    names = sorted({n for comp, _ in rows for n in comp})
    total_tox = sum(1 for _, t in rows if t)
    base_rate = total_tox / len(rows) if rows else 0.0
    counts = {name: [0, 0] for name in names}  # name -> [runs, toxic]
    for comp, toxic in rows:
        for name in set(comp):
            counts[name][0] += 1
            counts[name][1] += toxic
    out = {}
    for name in names:
        n1, t1 = counts[name]
        n0, t0 = len(rows) - n1, total_tox - t1
        p_toxic = _p_excess(t1, n1, t0, n0) if n0 else 0.0
        out[name] = {
            "runs": n1,
            "effective_runs": float(n1),
            "toxic_evidence": float(t1),
            "rate_with": round(t1 / n1, 4) if n1 else None,
            "rate_without": round(t0 / n0, 4) if n0 else None,
            "posterior_mean": round((1 + t1) / (4 + n1), 4),
            "p_toxic": round(p_toxic, 4),
            "flagged": bool(p_toxic > TOXIC_PROBABILITY
                            and n1 >= MIN_EFFECTIVE_RUNS),
        }
    return {"base_rate": round(base_rate, 4),
            "threshold": TOXIC_EXCESS, "per_skill": out}


def toxicity_posteriors(evaluations: list) -> dict:
    """Per-skill toxicity posterior: leave-one-out regression contrast.

    Estimator v2 (Exp018): contrasts runs containing the skill against
    runs without it: P(rate_with - rate_without > 0.15) > 0.9, runs >= 5.
    Only regression / negative_transfer is toxicity evidence; plain
    failure feeds credit. Single-round; see peel_toxicity for the
    within-cycle iterated version (Exp019)."""
    return _posteriors_from_rows(_toxicity_rows(evaluations))


def peel_toxicity(evaluations: list, max_rounds: int = 16) -> dict:
    """Within-cycle peeling (Exp019 preregistration, 2026-12-22).

    Exp018 recall was 8.6% at precision 1.0: with several toxic skills
    coexisting, rate_without still contains the other toxics, so the
    contrast is diluted and only head toxics cross the line. Peeling
    iterates inside one cycle: flag the single strongest flagged skill,
    drop runs containing already-peeled skills (their regressions are
    explained), recompute, repeat until nobody new flags. Constants
    (excess / probability / min runs) are unchanged — this cleans the
    contrast, it does not move the line. Greedy one-at-a-time so a
    false peel cannot cascade inside a round."""
    rows = _toxicity_rows(evaluations)
    peeled, rounds = [], []
    final = _posteriors_from_rows(rows)
    for round_no in range(1, max_rounds + 1):
        live = [(comp, t) for comp, t in rows
                if not (set(comp) & set(peeled))]
        final = _posteriors_from_rows(live)
        flagged = [(p["p_toxic"], name)
                   for name, p in final["per_skill"].items()
                   if p["flagged"] and name not in peeled]
        if not flagged:
            break
        p_toxic, name = max(flagged)
        peeled.append(name)
        rounds.append({"round": round_no, "peeled": name,
                       "p_toxic": p_toxic,
                       "posterior": final["per_skill"][name],
                       "live_runs": len(live)})
    return {"flagged": peeled, "rounds": rounds,
            "base_rate": final["base_rate"],
            "threshold": TOXIC_EXCESS, "per_skill": final["per_skill"]}


def _armedness(per_skill: dict) -> dict:
    runs = sorted(p["runs"] for p in per_skill.values())
    if not runs:
        return {"skills_with_runs": 0, "median_runs": None,
                "at_min_runs": 0}
    mid = len(runs) // 2
    median = runs[mid] if len(runs) % 2 else (runs[mid - 1] + runs[mid]) / 2
    return {"skills_with_runs": len(runs), "median_runs": median,
            "at_min_runs": sum(1 for r in runs if r >= MIN_EFFECTIVE_RUNS)}


def proposal_fingerprint(prop: dict) -> str:
    """Stable identity of a shadow proposal across cycles.

    Identity fields only (layer/kind/skill pair/action); volatile
    evidence (similarity, posterior, age in reason, peel round) is
    excluded so the same proposal re-generated next cycle fingerprints
    identically and is not re-logged — repeated cycles are not
    independent evidence and must not dilute the gate's denominator.
    """
    identity = {k: prop.get(k) for k in
                ("layer", "kind", "skill", "a", "b", "action")}
    return hashlib.sha256(json.dumps(
        identity, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def _shadow_entries(shadow_path) -> list:
    p = Path(shadow_path).expanduser()
    entries = []
    if p.exists():
        for line in read_text(p).splitlines():
            if line.strip():
                try:
                    entries.append(json.loads(line))
                except ValueError:
                    continue
    return entries


def shadow_release_gate(shadow_log_path, window_days: int = 30,
                        min_adjudicated: int = 10,
                        precision_floor: float = 0.5) -> dict:
    """30-day shadow release gate (Exp019): L1 automation releases only
    with >= min_adjudicated human-adjudicated shadow proposals in the
    window and precision >= floor. Silence is not a pass."""
    entries = _shadow_entries(shadow_log_path)
    now = datetime.now(timezone.utc)
    votes = {}
    for e in entries:
        if not isinstance(e, dict) or e.get('policy_version') != POLICY_VERSION:
            continue
        prop = e.get('proposal')
        if not isinstance(prop, dict) or prop.get('layer') != 'L1' or prop.get('kind') != 'toxicity':
            continue
        skill = prop.get('skill')
        if not isinstance(skill, str) or not skill.strip() or e.get('adjudication') not in ('correct', 'wrong'):
            continue
        try:
            ts = datetime.fromisoformat(str(e.get('ts')).replace('Z', '+00:00'))
        except ValueError:
            continue
        if ts.tzinfo is None or not now - timedelta(days=window_days) <= ts <= now:
            continue
        # Repeated cycles for one skill are not independent evidence.
        if skill not in votes or ts >= votes[skill][0]:
            votes[skill] = (ts, e)
    adjudicated = [e for _, e in votes.values()]
    correct = sum(1 for e in adjudicated if e["adjudication"] == "correct")
    precision = correct / len(adjudicated) if adjudicated else None
    released = bool(len(adjudicated) >= min_adjudicated
                    and precision is not None
                    and precision >= precision_floor)
    distinct = {e.get("fingerprint") or proposal_fingerprint(e["proposal"])
                for e in entries
                if isinstance(e, dict) and isinstance(e.get("proposal"), dict)}
    return {"proposals_logged": len(distinct),
            "proposals_logged_raw": len(entries),
            "adjudicated": len(adjudicated), "correct": correct,
            "precision": round(precision, 4) if precision is not None else None,
            "window_days": window_days,
            "min_adjudicated": min_adjudicated,
            "precision_floor": precision_floor,
            "l1_automation_released": released}


# ------------------------------------------------------------------- state
def default_state_path(ledger_path) -> Path:
    return Path(ledger_path).expanduser().with_name("organize-state.json")


def load_state(path) -> dict:
    p = Path(path).expanduser()
    if not p.exists():
        return {"version": STATE_VERSION, "cold": {}, "cycles": 0}
    state = json.loads(read_text(p))
    if not isinstance(state, dict) or state.get("version") != STATE_VERSION:
        raise ValueError(f"unrecognized organize state: {p}")
    state.setdefault("cold", {})
    state.setdefault("cycles", 0)
    return state


def save_state(path, state: dict) -> None:
    write_text(Path(path).expanduser(),
               json.dumps(state, ensure_ascii=False, indent=2) + "\n")


def recall(state_path, name: str) -> dict:
    """One-command recall from the cold layer; the reversibility that
    makes L1 automation acceptable. Returns the removed cold record."""
    state = load_state(state_path)
    record = state["cold"].pop(name, None)
    if record is None:
        raise ValueError(f"skill is not in the cold layer: {name}")
    save_state(state_path, state)
    return {"recalled": name, "was": record,
            "cold_remaining": sorted(state["cold"])}


# ------------------------------------------------------------------- cycle
def organize_cycle(skills: list, ledger, *, state_path=None,
                   capture_events: list | None = None, embedder=None,
                   duplicates: list | None = None, apply: bool = False,
                   direct_top_k: int = 8, nonuniform: bool = True) -> dict:
    """One full self-organization cycle on real data.

    apply=True writes L1 cold-layer state (reversible via recall) and
    appends the cycle log; apply=False is shadow mode (proposals only,
    the 30-day precision measurement lane). L2 merge/delete proposals
    are never applied here — approval gate.
    """
    active = [s for s in skills if s.status == "active"]
    evaluations = ledger.evaluations()
    report = ledger.report()
    state_path = (Path(state_path).expanduser() if state_path
                  else default_state_path(ledger.path))
    state = load_state(state_path)
    shadow_path = state_path.with_name('organize-shadow.jsonl')
    gate = shadow_release_gate(shadow_path)
    if apply and not gate['l1_automation_released']:
        raise ValueError('L1 gate closed: review distinct toxicity proposals in the last 30 days')
    now = datetime.now(timezone.utc).isoformat()

    # L0: credit tiers from the ledger report (global credit for pinning;
    # contextual credit remains the selector's spending signal).
    credit = {n: s.get("credit", 0.0)
              for n, s in report.get("per_skill", {}).items()}
    direct = direct_by_credit(active, credit, direct_top_k)

    # Deterministic structure facts (audit) -> proposals by layer.
    aud = negative_audit(active, report, duplicates, embedder=embedder)
    proposals = []
    for f in aud["findings"]:
        if f["kind"] == "niche_duplicate":
            proposals.append({
                "layer": "L2", "kind": f["kind"], "a": f["a"], "b": f["b"],
                "similarity": f.get("similarity"),
                "action": "merge_or_differentiate",
                "substitute": f["a"],  # who covers the niche if b merges
                "approval_gate": True})
        elif f["kind"] == "stale_no_evidence":
            proposals.append({
                "layer": "L1", "kind": f["kind"], "skill": f["skill"],
                "action": "cold_layer_candidate",
                "reason": f"untouched {f.get('age_days')}d, 0 ledger runs; "
                          "cold keeps the tail option at zero resident cost",
                "approval_gate": False})
        elif f["kind"] == "incomplete_contract":
            proposals.append({
                "layer": "L1", "kind": f["kind"], "skill": f["skill"],
                "action": "fix_contract",
                "reason": "unauditable contract cannot be selected or "
                          "vetoed on evidence",
                "approval_gate": False})
        else:
            proposals.append({"layer": "L2", "kind": f["kind"],
                              "skill": f.get("skill"),
                              "action": "resolve_name_conflict",
                              "approval_gate": True})

    # Toxicity posterior -> L1 cold layer (the only outcome-driven move).
    # Exp019: within-cycle peeling, same constants, cleaner contrast.
    tox = peel_toxicity(evaluations)
    peel_round = {r["peeled"]: r["round"] for r in tox["rounds"]}
    newly_cold = {}
    for name in tox["flagged"]:
        post = next(r["posterior"] for r in tox["rounds"]
                    if r["peeled"] == name)
        if name not in state["cold"]:
            newly_cold[name] = {
                "since": now, "reason": "toxicity_posterior",
                "p_toxic": post["p_toxic"],
                "posterior_mean": post["posterior_mean"],
                "base_rate": tox["base_rate"],
                "effective_runs": post["effective_runs"],
                "expected_loss": {
                    "miss_cost": "regression on every future selection",
                    "false_alarm_cost": "one recall friction; skill and "
                                        "evidence preserved in cold layer"},
            }
            proposals.append({
                "layer": "L1", "kind": "toxicity", "skill": name,
                "action": "cold_layer", "posterior": post,
                "peel_round": peel_round[name],
                "approval_gate": False})

    cold_after = dict(state["cold"])
    if apply:
        cold_after.update(newly_cold)
    cold_names = sorted(n for n in cold_after
                        if n in {s.name for s in active})
    resident = [s for s in active if s.name not in set(cold_names)]
    direct = [n for n in direct if n not in set(cold_names)]

    # Hub render: resident index + cold section (searchable, not resident).
    hub_text = render_hub(resident, direct=direct, nonuniform=nonuniform)
    if cold_names:
        lines = ["", "Cold layer (recallable, not resident; "
                 "`skillseco recall <name>` restores):"]
        by_name = {s.name: s for s in active}
        for n in cold_names:
            s = by_name[n]
            full = " ".join((s.trigger_description or s.description
                             or "").split())
            lines.append(f"- **{n}** (cold): {full}")
        hub_text += "\n".join(lines) + "\n"

    # Evidence-supply metrics: the iteration criteria live here, because
    # toxicity hunting is only as good as baseline coverage.
    non_seed = [e for e in evaluations if not is_seed(e)]
    with_baseline = [e for e in non_seed if e.get("baseline_outcome")
                     or e.get("baseline_run_id")]
    outcomes = {}
    for e in non_seed:
        outcomes[e["outcome"]] = outcomes.get(e["outcome"], 0) + 1
    capture_summary = None
    if capture_events is not None:
        from .capture import completeness
        capture_summary = completeness(capture_events)

    result = {
        "cycle": state["cycles"] + 1,
        "ts": now,
        "mode": "apply" if apply else "shadow",
        "population": len(active),
        "tiers": {"direct": direct, "resident": len(resident),
                  "cold": cold_names},
        "newly_cold": sorted(newly_cold),
        "proposals": proposals,
        "toxicity": {"base_rate": tox["base_rate"],
                     "threshold": tox["threshold"],
                     "flagged": tox["flagged"],
                     "peel_rounds": [{"round": r["round"],
                                      "peeled": r["peeled"],
                                      "p_toxic": r["p_toxic"]}
                                     for r in tox["rounds"]]},
        "evidence_supply": {
            "evaluations": len(evaluations),
            "non_seed": len(non_seed),
            "outcomes": outcomes,
            "baseline_coverage": (round(len(with_baseline) / len(non_seed), 3)
                                  if non_seed else None),
            "baseline_missing": len(non_seed) - len(with_baseline),
            # Armedness: can the toxicity layer even see? Median
            # per-skill contrast runs + share of skills at min runs.
            "toxicity_armedness": _armedness(tox["per_skill"]),
            "capture": capture_summary,
        },
        "iteration_criteria": {
            "shadow_precision_floor": 0.5,
            "shadow_min_adjudicated": 10,
            "shadow_window_days": 30,
            "note": "30d shadow: >=10 adjudicated proposals and precision "
                    ">=0.5 releases L1 automation; precision <0.5 or "
                    "sample <10 does not (silence is not a pass); "
                    "baseline coverage is the binding constraint",
        },
        "hub_bytes": len(hub_text.encode("utf-8")),
        "state_path": str(state_path),
    }

    if apply:
        result['shadow_gate'] = gate
        state["cold"] = cold_after
        state["cycles"] += 1
        state["last_cycle"] = now
        save_state(state_path, state)
        log_path = state_path.with_name("organize-cycles.jsonl")
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({k: result[k] for k in
                                ("cycle", "ts", "mode", "population",
                                 "tiers", "newly_cold", "toxicity",
                                 "evidence_supply")},
                               ensure_ascii=False) + "\n")
        result["cycle_log"] = str(log_path)
    else:
        # Shadow: state untouched, but proposals are logged for the
        # 30-day precision gate (adjudication filled in by a human).
        # Dedup by fingerprint within the gate window: the same
        # proposal regenerated next cycle is not new evidence. A
        # proposal still present after its entry ages out of the
        # window is re-logged so the gate cannot starve.
        seen = {}
        for e in _shadow_entries(shadow_path):
            if not isinstance(e, dict) or e.get("policy_version") != POLICY_VERSION:
                continue
            prop = e.get("proposal")
            if not isinstance(prop, dict):
                continue
            fp = e.get("fingerprint") or proposal_fingerprint(prop)
            try:
                ts = datetime.fromisoformat(str(e.get("ts")).replace("Z", "+00:00"))
            except ValueError:
                continue
            if ts.tzinfo is not None and (fp not in seen or ts > seen[fp]):
                seen[fp] = ts
        cutoff = datetime.now(timezone.utc) - timedelta(days=30)
        fresh, skipped = [], 0
        for prop in proposals:
            fp = proposal_fingerprint(prop)
            if fp in seen and seen[fp] >= cutoff:
                skipped += 1
            else:
                fresh.append((fp, prop))
                seen[fp] = datetime.now(timezone.utc)
        shadow_path.parent.mkdir(parents=True, exist_ok=True)
        with shadow_path.open("a", encoding="utf-8", newline="\n") as f:
            for fp, prop in fresh:
                f.write(json.dumps(
                    {"ts": now, "cycle": result["cycle"], "policy_version": POLICY_VERSION,
                     "fingerprint": fp, "proposal": prop, "adjudication": None},
                    ensure_ascii=False) + "\n")
        result["shadow_proposals_logged"] = len(fresh)
        result["shadow_proposals_skipped_duplicate"] = skipped
        result["shadow_log"] = str(shadow_path)
        result["shadow_gate"] = shadow_release_gate(shadow_path)
    result["hub_text"] = hub_text
    return result
