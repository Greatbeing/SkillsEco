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

import json
import math
from datetime import datetime, timezone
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


def toxicity_posteriors(evaluations: list) -> dict:
    """Per-skill toxicity posterior: leave-one-out regression contrast.

    Estimator v2 (Exp018 smoke amendment, 2026-12-22): v1 compared each
    skill's regression rate to 2x the population base rate, but frequent
    toxic skills contaminate the base rate itself (observed base 0.33,
    threshold 0.67, nobody flags — the mirror image of Exp017's
    base-rate blindness). v2 contrasts runs containing the skill against
    runs without it: P(rate_with - rate_without > 0.15) > 0.9.
    Rate estimation counts full runs (each run containing the skill is
    one Bernoulli trial of "this composition regressed"); blame sharing
    applies to credit, not to rate denominators. Only regression /
    negative_transfer is toxicity evidence; plain failure feeds credit.
    """
    rows = []
    for e in evaluations:
        if is_seed(e) or "outcome" not in e:
            continue
        comp = _composition(e)
        if comp:
            rows.append((comp, classify(e) == "regression"))
    names = sorted({n for comp, _ in rows for n in comp})
    total_tox = sum(1 for _, t in rows if t)
    base_rate = total_tox / len(rows) if rows else 0.0
    out = {}
    for name in names:
        t1 = n1 = t0 = n0 = 0
        for comp, toxic in rows:
            if name in comp:
                n1 += 1
                t1 += toxic
            else:
                n0 += 1
                t0 += toxic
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
                   duplicates: list | None = None, apply: bool = True,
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
    tox = toxicity_posteriors(evaluations)
    newly_cold = {}
    for name, post in tox["per_skill"].items():
        if post["flagged"] and name not in state["cold"]:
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
                     "flagged": sorted(n for n, p in tox["per_skill"].items()
                                       if p["flagged"])},
        "evidence_supply": {
            "evaluations": len(evaluations),
            "non_seed": len(non_seed),
            "outcomes": outcomes,
            "baseline_coverage": (round(len(with_baseline) / len(non_seed), 3)
                                  if non_seed else None),
            "capture": capture_summary,
        },
        "iteration_criteria": {
            "shadow_precision_floor": 0.5,
            "note": "30d shadow: proposal precision <0.5 => L1 automation "
                    "not released; baseline coverage is the binding "
                    "constraint on toxicity evidence",
        },
        "hub_bytes": len(hub_text.encode("utf-8")),
        "state_path": str(state_path),
    }

    if apply:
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
    result["hub_text"] = hub_text
    return result
