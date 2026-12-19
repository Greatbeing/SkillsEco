"""Quarantine: the RSI-era entry lane for self-generated skills.

Recursive self-improvement drives variation cost toward zero. A model
that generates its own skills is also the best form-filler in the
population: formal contracts (trigger description, boundaries,
activation cost) stop discriminating, because generating a perfect
contract is exactly what the generator is good at. The founding
evidence already pointed this way — curated skills beat self-generated
ones — and a wide trigger description is a coordinate-inflation attack
on selection: claim every niche, win every task, fulfill none.

Quarantine does not close rule 1 (variation is free). A self-generated
skill is still registered on arrival, contract intact. What changes is
the lane it may travel in until it has fulfillment evidence:

- It can never be a primary or strong member of a composition.
- It may join only through the exploration quota, marked as a
  quarantine trial, so its evidence is gathered at bounded cost.
- It graduates when the ledger — recorded by outcomes, not by the
  generator — shows >= GRADUATE_MIN_RUNS non-seed runs, success rate
  >= GRADUATE_MIN_SUCCESS_RATE, and zero regressions. The thresholds
  mirror the speciation bar: one lucky run is not inheritance, and
  one lucky trial is not trust.
- Seed records never count toward graduation or policy thresholds; they
  only adjust ranking credit at a discount.

Curated, external, and bred skills are not quarantined: their entry
already passed a human or a ledger gate. Unknown origin is not
quarantined either — quarantine is a statement about provenance.
Provenance is declared in frontmatter (`origin: self-generated`) or
overlay; a generator that hides its origin is a governance problem made
visible in scan output (origin counts), not one this module can solve
by guessing.

Lane liveness: quarantine trials need either an eligible (non-quarantined)
skill as an anchor or a passing exploration roll in a population made only
of quarantined skills; with exploration_rate=0 and no eligible skill, a
quarantined population selects nothing by design.
"""
from __future__ import annotations

SELF_GENERATED_ORIGINS = {"self-generated", "self_generated", "generated",
                          "model-generated", "model_generated", "rsi"}

# Pre-registered graduation bar, mirroring breed/policy.
GRADUATE_MIN_RUNS = 3
GRADUATE_MIN_SUCCESS_RATE = 0.8
GRADUATE_MAX_REGRESSIONS = 0


def normalize_origin(value) -> str:
    origin = str(value or "unknown").strip().lower().strip("\"'")
    return origin or "unknown"


def is_self_generated(skill) -> bool:
    return normalize_origin(getattr(skill, "origin", "unknown")) in SELF_GENERATED_ORIGINS


def evidence_of(stats: dict | None) -> dict:
    """Return the non-seed evidence block when present, else the flat dict.

    Ledger.report() attaches `evidence` (non-seed counts) beside the overall
    counts; synthetic/test dicts without that block are treated as evidence.
    """
    if not isinstance(stats, dict):
        return {}
    nested = stats.get("evidence")
    return nested if isinstance(nested, dict) else stats


def graduated(skill, evidence: dict | None) -> bool:
    """Ledger evidence (non-seed), not declarations, ends quarantine."""
    st = evidence_of((evidence or {}).get(skill.name))
    if not st:
        return False
    runs = st.get("runs", 0)
    if runs < GRADUATE_MIN_RUNS:
        return False
    if st.get("regressions", 0) > GRADUATE_MAX_REGRESSIONS:
        return False
    rate = st.get("success_rate")
    if rate is None:
        rate = st.get("success", 0) / runs if runs else 0.0
    return rate >= GRADUATE_MIN_SUCCESS_RATE


def quarantined(skill, evidence: dict | None = None) -> bool:
    return (skill.status == "active" and is_self_generated(skill)
            and not graduated(skill, evidence))


def quarantine_report(skills: list, evidence: dict | None = None) -> dict:
    """Population-level view: who is quarantined, who graduated, and
    what evidence each still needs. Throughput of this lane is bounded
    by verification bandwidth, so the report names the queue."""
    held, freed = [], []
    for s in skills:
        if s.status != "active" or not is_self_generated(s):
            continue
        st = evidence_of((evidence or {}).get(s.name))
        entry = {"skill": s.name, "origin": normalize_origin(s.origin),
                 "runs": st.get("runs", 0),
                 "success_rate": st.get("success_rate"),
                 "regressions": st.get("regressions", 0)}
        if graduated(s, evidence):
            freed.append(entry)
        else:
            entry["needs"] = (f">={GRADUATE_MIN_RUNS} non-seed runs, "
                              f">={GRADUATE_MIN_SUCCESS_RATE} success, "
                              f"{GRADUATE_MAX_REGRESSIONS} regressions")
            held.append(entry)
    return {"quarantined": held, "graduated": freed,
            "bar": {"min_runs": GRADUATE_MIN_RUNS,
                    "min_success_rate": GRADUATE_MIN_SUCCESS_RATE,
                    "max_regressions": GRADUATE_MAX_REGRESSIONS,
                    "seed_runs_counted": False},
            "lane": "quarantined skills join only via exploration quota, "
                    "marked quarantine_trial; never primary or strong"}
