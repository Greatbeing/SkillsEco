# Experiment 013 — Credit-density simulation (results)

Pre-registration: EXPERIMENT_013_014_PREREGISTRATION.md. **Synthetic
history** — mechanism-capacity test, not real-world value. History
tasks from tasks_006 (87, golds disjoint from holdout golds, so credit
accrues mostly to competitors: conservative). Outcome model: success
p=0.85 if executed pick contains gold, p=0.35 otherwise. Evaluation
on Exp012's 40 holdout tasks, 30 replicates per N, credit band ±0.05
as shipped. Exp014 gate disabled to isolate credit.

| ledger N | exposure | Δ vs credit-off | 95% CI | pick-change rate | top1 |
|---|---|---|---|---|---|
| 0 (base) | 0.750 | — | — | — | 0.700 |
| 25 | 0.760 | +0.010 | [0.006, 0.015] | 0.023 | 0.700 |
| 49 | 0.760 | +0.010 | [0.006, 0.015] | 0.033 | 0.699 |
| 100 | 0.759 | +0.009 | [0.005, 0.014] | 0.052 | 0.698 |
| 200 | 0.762 | +0.013 | [0.008, 0.017] | 0.059 | 0.698 |
| 400 | 0.761 | +0.011 | [0.006, 0.015] | 0.062 | 0.695 |

## Verdict against pre-registered criteria

1. **Mechanism triggers: PASS.** At N=200 pick-change rate 5.9% ≥ 5%.
   It already moves 2.3% of picks at N=25 — credit is not decoration
   at current band width. (Exp001's null at 46 entries was a
   contextual-credit/threshold artifact, not absence of mechanism.)
2. **Direction: PASS, small.** Δ exposure positive at every N, CI
   excludes 0 — but magnitude saturates around +0.01 (half a task in
   40) by N≈25 and does not grow to 400. Top1 flat-to-slightly-down.
3. Density curve: flat after ~25. More ledger does not buy more
   selection quality under this credit shape; the band saturates
   (credit ≥1 hits the ±0.05 cap after a few successes).

## What this means for the loop proposition

The loop's selection leg works but is **small and saturating** under
synthetic informative feedback. If real feedback is noisier than
0.85/0.35, Δ shrinks toward 0. The ≥200-entry live test remains the
real verdict, but expectations should be set at Δ≈+0.01 exposure,
not a crossover vs native discovery. The loop's larger value, if
any, must come from the self-organization leg (audit/policy/breed
changing population structure), which this simulation does not test.

Synthetic limits: informativeness assumed not measured; history
distribution is the author's task phrasing; binary outcomes.
