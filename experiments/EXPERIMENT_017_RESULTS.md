# Experiment 017 — Self-organization leg (results)

Pre-registration: EXPERIMENT_017_PREREGISTRATION.md (committed before
the runner). Runner: run_experiment_017.py; raw: results_017.json.
Longitudinal paired simulation, 24 replicates/regime, 4 epochs × 50
history draws, Exp012 40-task holdout eval. Arms: A control,
B credit only, C structure only (audit/policy proposals applied:
retire/demote = removal, niche-duplicate merge, stale removal),
D structure + credit. Synthetic feedback (0.85/0.35), labeled.

## Clean regime (real 92-skill population)

| Arm | Exposure | Top1 | Hist success | Pop | Golds removed |
|---|---|---|---|---|---|
| A control | 0.750 | 0.700 | 0.467 | 92.0 | 0 |
| B credit | 0.762 | 0.695 | 0.461 | 92.0 | 0 |
| C structure | 0.633 | 0.588 | 0.449 | 69.2 | 7.54 |
| D struct+credit | 0.635 | 0.588 | 0.446 | 69.5 | 7.54 |

Paired Δ exposure: D−B **−0.126** [−0.140, −0.112];
C−A −0.117 [−0.132, −0.101]; B−A +0.012 [+0.006, +0.017]
(Exp013 replication, same magnitude).

## Polluted regime (+15 clones, +10 generic stale; pop 117)

| Arm | Exposure | Top1 | Hist success | Pop | Golds removed |
|---|---|---|---|---|---|
| A control | 0.725 | 0.700 | 0.467 | 117.0 | 0 |
| B credit | 0.729 | 0.678 | 0.460 | 117.0 | 0 |
| C structure | 0.644 | 0.596 | 0.450 | 70.3 | 7.08 |
| D struct+credit | 0.647 | 0.593 | 0.447 | 70.8 | 7.08 |

Paired Δ: D−B **−0.082** [−0.095, −0.069]; C−A −0.081.
Niche merge removed 20.9 skills/replicate here (the 15 clones plus
extra pairs) — the audit leg did find the pollution — but retire/
demote culling (~25/replicate) swamped it.

## Verdict against pre-registered criteria

1. **Structure adds over credit: FAIL, both regimes.** D−B is
   −0.126 / −0.082, CIs far below zero; criterion needed ≥+0.025.
   Structure value is **not demonstrated**; per the SELECTION_LOOP
   flip line it stays recorded as **zero** pending the live 30-day
   test. This is a negative result about auto-applied structure
   under these thresholds, retained as-is.
2. **Structure alone harms a healthy population: confirmed.**
   C−A −0.117 clean. Mechanism: policy thresholds are
   **base-rate blind**. Demote fires at ≥3 runs and ≥50% failure;
   in this task stream the selector's gold-in-composition rate is
   ~23% (hist success 0.467 under 0.85/0.35), so nearly every
   frequently-picked skill accumulates a failure majority — failure
   is charged to every composition member, including picks made for
   tasks whose gold was elsewhere. Result: ~23 of 92 skills culled
   per replicate, including 7.54 of 40 holdout golds, in **100%**
   of replicates. The founding thresholds (2026-12-18) were never
   calibrated against a population base rate or a minimum-evidence
   bar that survives small-n noise.
3. **Harm bound: triggered maximally.** Gold removed in 100% of
   clean replicates (bound was >25%). **The approval gate is
   load-bearing; auto-applying policy proposals is ruled out**
   under current thresholds regardless of any future structure win.
4. **Cost side**: structure arms do cut activation chars
   (6,067→4,827 clean) and composition size — by deleting a
   quarter of the population, golds included. Discounted to zero:
   cheaper because emptier is not a saving. Hub bytes ~1,019 in
   all arms; direct pinning does not move resident bytes materially
   at this population size.

## What this does and does not say

It does not say self-organization is worthless. It says the current
policy semantics — absolute failure thresholds, n≥3, failure charged
to all composition members, demote read as removal — convert noisy
feedback into mass culling of good skills. Three specific repairs
are now the testable candidates, in order: (a) demote ≠ remove
(contract-fix / niche-shrink is the unmodeled half; removal was the
aggressive reading, stated in pre-registration); (b) base-rate-
relative thresholds (demote only if failure rate exceeds population
base rate by a margin, with a real minimum-n); (c) audit-only
structure (merge/stale) without policy culling — polluted-regime
merge found the clones, but this design cannot separate its effect
from the culling it was bundled with. Each needs its own
pre-registration; none is licensed by this result.

Synthetic limits (from pre-registration, all live): feedback
informativeness assumed — real agent self-report success rates are
likely far higher than this stream's 0.467, which would fire demote
far less; that cuts both ways (less culling, also less signal).
Approval assumed instant and total; real approval would have
rejected most gold removals — which is precisely criterion 3's
point. Pollution rate invented. Epoch batching compresses 30 days;
the live 30-day verdict in SELECTION_LOOP.md remains the real test,
and structure value is recorded as zero until it passes.
