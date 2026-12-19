"""Selection-pressure policy: demotion, retirement, solidification.

Rules are pre-registered constants, not tuned after seeing results.
Every action is a *proposal* behind an approval gate — the policy never
mutates the population by itself.

Diversity protection is structural, not decorative: cold-start skills
(fewer than 3 recorded runs) can never be retired, and exploration
candidates are always surfaced. Strong selection without exploration
kills diversity and the niche narrative eats itself.
"""
from __future__ import annotations

from .quarantine import quarantine_report

# Pre-registered thresholds (founding values, 2026-12-18).
PROMOTE_MIN_RUNS = 3
PROMOTE_MIN_SUCCESS_RATE = 0.8
DEMOTE_MIN_RUNS = 3
DEMOTE_MIN_FAILURE_RATE = 0.5
RETIRE_MIN_RUNS = 5
RETIRE_MAX_SUCCESS_RATE = 0.2
RETIRE_MIN_REGRESSIONS = 2
COLD_START_RUNS = 3  # below this, a skill is protected from retirement


def evaluate(skills: list, ledger_report: dict, overlaps: list | None = None) -> dict:
    per_skill = ledger_report.get("per_skill", {})
    actions = []

    for combo in ledger_report.get("per_composition", []):
        names = combo["composition"]
        if (len(names) > 1 and combo["runs"] >= PROMOTE_MIN_RUNS
                and combo["success"] / combo["runs"] >= PROMOTE_MIN_SUCCESS_RATE
                and combo["regressions"] == 0):
            actions.append({"action": "promote_to_workflow", "composition": names,
                            "evidence": combo,
                            "reason": "repeated high-fulfillment composition: speciation candidate"})

    exploration_candidates = []
    for s in skills:
        if s.status != "active":
            continue
        st = per_skill.get(s.name)
        runs = st["runs"] if st else 0
        # Repeated regressions override cold-start protection: negative
        # transfer is a strong signal even at small sample sizes.
        if st and st["regressions"] >= RETIRE_MIN_REGRESSIONS:
            actions.append({"action": "retire_candidate", "skill": s.name,
                            "evidence": st,
                            "reason": "repeated regressions override cold-start protection"})
            continue
        if runs < COLD_START_RUNS:
            exploration_candidates.append(s.name)
            continue  # cold-start protection: no demotion, no retirement
        failure_rate = (st["failure"] + st["negative_transfer"]) / runs
        if (runs >= RETIRE_MIN_RUNS and st["success_rate"] <= RETIRE_MAX_SUCCESS_RATE) \
                or st["regressions"] >= RETIRE_MIN_REGRESSIONS:
            actions.append({"action": "retire_candidate", "skill": s.name,
                            "evidence": st,
                            "reason": "niche no longer fulfilled: retirement is a "
                                      "performance component, not housekeeping"})
        elif runs >= DEMOTE_MIN_RUNS and failure_rate >= DEMOTE_MIN_FAILURE_RATE:
            actions.append({"action": "demote_or_fix_contract", "skill": s.name,
                            "evidence": st,
                            "reason": "failure rate above threshold: fix the contract "
                                      "or shrink the niche"})

    for ov in overlaps or []:
        actions.append({"action": "niche_overlap", **ov,
                        "reason": "near-duplicate trigger descriptions: merge or differentiate"})

    return {
        "quarantine": quarantine_report(skills, per_skill),
        "actions": actions,
        "exploration_candidates": exploration_candidates,
        "approval_gate": "all actions are proposals; nothing is applied automatically",
        "thresholds": {
            "promote": f">={PROMOTE_MIN_RUNS} runs, >={PROMOTE_MIN_SUCCESS_RATE} success, 0 regressions",
            "demote": f">={DEMOTE_MIN_RUNS} runs, >={DEMOTE_MIN_FAILURE_RATE} failure rate",
            "retire": f">={RETIRE_MIN_RUNS} runs and <={RETIRE_MAX_SUCCESS_RATE} success, "
                      f"or >={RETIRE_MIN_REGRESSIONS} regressions",
            "cold_start_protection": f"<{COLD_START_RUNS} runs: never demoted or retired",
        },
    }
