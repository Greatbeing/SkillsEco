"""Selection-pressure policy: demotion, retirement, solidification.

Rules are pre-registered constants, not tuned after seeing results.
Every action is a *proposal* behind an approval gate — the policy never
mutates the population by itself.

Evidence standard (v0.2): thresholds count **non-seed** fulfillment runs
only. Seed records were written by hand from memory; they may adjust
ranking credit at a discount (see ledger.py), but they never promote a
composition, demote or retire a skill, or graduate a quarantined one.
The `evidence` block of each `Ledger.report()` entry carries those
non-seed counts; flat dicts without the block are treated as evidence.

Diversity protection is structural, not decorative: cold-start skills
(fewer than 3 non-seed runs) are protected from demotion and retirement,
and exploration candidates are always surfaced. Repeated regressions
(>= 2) override cold-start protection: negative transfer is a strong
signal even at a small sample size, so the cold-start bar is protection
from *slow* starts, not immunity from demonstrated harm.
"""
from __future__ import annotations

from .quarantine import evidence_of, quarantine_report

# Pre-registered thresholds (founding values, 2026-12-18).
PROMOTE_MIN_RUNS = 3
PROMOTE_MIN_SUCCESS_RATE = 0.8
DEMOTE_MIN_RUNS = 3
DEMOTE_MIN_FAILURE_RATE = 0.5
RETIRE_MIN_RUNS = 5
RETIRE_MAX_SUCCESS_RATE = 0.2
RETIRE_MIN_REGRESSIONS = 2
COLD_START_RUNS = 3  # below this (non-seed), protected from demotion/retirement


def _rate(ev: dict, key: str) -> float | None:
    rate = ev.get("success_rate")
    if rate is not None:
        return float(rate)
    runs = ev.get("runs", 0)
    return (ev.get("success", 0) / runs) if runs else None


def evaluate(skills: list, ledger_report: dict, overlaps: list | None = None) -> dict:
    per_skill = ledger_report.get("per_skill", {}) or {}
    actions = []

    for combo in ledger_report.get("per_composition", []) or []:
        names = combo.get("composition", [])
        ev = evidence_of(combo)
        runs = ev.get("runs", 0)
        if len(names) <= 1 or runs < PROMOTE_MIN_RUNS:
            continue
        ev = {**ev, "runs": runs}
        success_rate = _rate(ev, "success_rate")
        if (success_rate is not None
                and success_rate >= PROMOTE_MIN_SUCCESS_RATE
                and ev.get("regressions", 0) == 0):
            actions.append({"action": "promote_to_workflow", "composition": names,
                            "evidence": ev,
                            "reason": "repeated high-fulfillment composition "
                                      "(non-seed evidence): speciation candidate"})

    exploration_candidates = []
    for s in skills:
        if s.status != "active":
            continue
        raw_stats = per_skill.get(s.name)
        ev = evidence_of(raw_stats) if raw_stats is not None else {}
        runs = ev.get("runs", 0)
        regressions = ev.get("regressions", 0)
        # Repeated regressions override cold-start protection: negative
        # transfer is a strong signal even at small sample sizes.
        if regressions >= RETIRE_MIN_REGRESSIONS:
            actions.append({"action": "retire_candidate", "skill": s.name,
                            "evidence": ev,
                            "reason": "repeated regressions override cold-start protection"})
            continue
        if runs < COLD_START_RUNS:
            exploration_candidates.append(s.name)
            continue  # cold-start protection: no demotion, no retirement
        success_rate = _rate(ev, "success_rate")
        failures = ev.get("failure", 0) + ev.get("negative_transfer", 0)
        failure_rate = failures / runs if runs else 0.0
        if runs >= RETIRE_MIN_RUNS and success_rate is not None \
                and success_rate <= RETIRE_MAX_SUCCESS_RATE:
            actions.append({"action": "retire_candidate", "skill": s.name,
                            "evidence": ev,
                            "reason": "niche no longer fulfilled: retirement is a "
                                      "performance component, not housekeeping"})
        elif runs >= DEMOTE_MIN_RUNS and failure_rate >= DEMOTE_MIN_FAILURE_RATE:
            actions.append({"action": "demote_or_fix_contract", "skill": s.name,
                            "evidence": ev,
                            "reason": "failure rate above threshold: fix the contract "
                                      "or shrink the niche"})

    for ov in overlaps or []:
        actions.append({"action": "niche_overlap", **ov,
                        "reason": "near-duplicate trigger descriptions: merge or differentiate"})

    evidence_map = {name: evidence_of(stats) for name, stats in per_skill.items()}
    return {
        "quarantine": quarantine_report(skills, evidence_map),
        "actions": actions,
        "exploration_candidates": exploration_candidates,
        "approval_gate": "all actions are proposals; nothing is applied automatically",
        "thresholds": {
            "promote": f">={PROMOTE_MIN_RUNS} non-seed runs, "
                      f">={PROMOTE_MIN_SUCCESS_RATE} success, 0 regressions",
            "demote": f">={DEMOTE_MIN_RUNS} non-seed runs, "
                      f">={DEMOTE_MIN_FAILURE_RATE} failure rate",
            "retire": f">={RETIRE_MIN_RUNS} non-seed runs and "
                      f"<={RETIRE_MAX_SUCCESS_RATE} success, "
                      f"or >={RETIRE_MIN_REGRESSIONS} regressions",
            "cold_start_protection": f"<{COLD_START_RUNS} non-seed runs: protected from "
                                     f"demotion/retirement, unless "
                                     f">={RETIRE_MIN_REGRESSIONS} regressions (override)",
            "seed_policy": "seed records never count toward promotion, demotion, "
                           "retirement or quarantine graduation; they only adjust "
                           "ranking credit at a discount",
        },
    }
