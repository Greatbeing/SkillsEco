# Experiments 013/014 — Pre-registration (2026-12-22)

Committed before either runner exists. Population: owner's custom-skills
(scan of ~/workspace/custom-skills, active only). Selector: current
defaults (pre-007 defaults restored by Exp012; heading rerank opt-in).
Seed fixed per runner.

## Exp013 — Credit-density simulation (loop proposition, front test)

Question: as the ledger grows from 49 toward 200+ entries, at what
density does ledger credit start moving selection, and in which
direction? This is a **simulation**: fulfillment history is synthetic.
It tests mechanism capacity (can credit of this shape, at this density,
change picks for the better under noisy-but-informative feedback), not
real-world value. Real verdict stays with the ≥200-entry live test
(SELECTION_LOOP.md Exp013 candidate criterion).

Design:
- Task pool: Exp012 holdout 40 tasks (gold known) + tuning tasks
  (tasks.jsonl / tasks_006.jsonl golds) as the *history* distribution.
  History tasks are disjoint draws; evaluation always on the 40 holdout.
- Synthetic history of size N ∈ {0, 25, 49, 100, 200, 400}: each entry
  samples a history task, the selector's actual pick is "executed",
  outcome = success with p=0.85 if pick contains gold, p=0.35 otherwise
  (noisy agent self-report). Credit per skill = mean outcome share,
  shaped like Ledger credit (equal split, bounded band ±0.05 in
  selector). 30 replicates per N, different seeds.
- Arms: credit OFF (ledger_stats=None) vs credit ON (synthetic stats).
- Metrics: exposure (gold in composition), top1, pick-change rate vs OFF.

Pre-registered criteria:
1. Mechanism triggers: at N=200, pick-change rate ≥ 5% of tasks.
   Below that, credit at current band width is decoration at any
   plausible density — loop proposition must be downgraded or the
   band redesigned.
2. Direction: at N=200, mean exposure(ON) − exposure(OFF) > 0 across
   replicates, and the 95% CI of the mean excludes 0. If ≤0, synthetic
   informative feedback does not convert to better picks — stronger
   downgrade signal.
3. Density curve reported as-is; no cherry-picked N.

Known synthetic limits (stated in results): feedback informativeness
(0.85/0.35) is assumed, not measured; history distribution = author's
own task phrasing; success is binary, real outcomes are graded.

## Exp014 — English refusal repair validation

Problem (Exp012): EN off-topic refusal 3/10 vs ZH 10/10 at tier 92.
Hypothesis: English queries match English skill bodies/metadata by
generic vocabulary overlap, clearing the relevance floor that Chinese
queries (cross-lingual expansion, sparser features) do not.

Design:
- Diagnose first: print top score + pick for the 10 EN negatives and
  10 ZH negatives under current defaults; also score distribution of
  the 40 holdout positives (top raw score).
- Candidate repair (choose by diagnosis, one change only): a
  language-aware floor multiplier for Latin-script queries, OR a
  coverage gate (idf-weighted query coverage of top pick below X →
  refuse). Parameter chosen on the *diagnostic* negatives is tuning;
  validation must use fresh negatives.
- Fresh validation sets, written before the repair is applied:
  20 new EN negatives, 20 new ZH negatives (everyday-life requests no
  skill covers), plus the 40 holdout positives as regression control.

Pre-registered criteria:
1. EN refusal on fresh 20 ≥ 0.80 (from 0.30 diagnostic).
2. ZH refusal on fresh 20 ≥ 0.80 (no regression).
3. Holdout exposure drop ≤ 1 task (0.025) vs current defaults;
   empty-pick increase ≤ 1.
4. If no single-parameter repair meets 1+3, report the tradeoff curve
   and ship nothing (defaults unchanged).
