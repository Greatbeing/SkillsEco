# Experiment 017 — Self-organization leg (pre-registration, 2026-12-22)

Committed before the runner exists. Question: does the loop's
self-organization leg — audit/policy proposals applied to population
structure (retire, demote, merge near-duplicates) plus credit-tiered
direct pinning — improve task outcomes beyond the credit leg alone?
Exp013 showed the selection/credit leg is real, small, saturating
(Δ≈+0.01 exposure). SELECTION_LOOP.md left this leg untested with a
written flip line: *audit/policy proposals adopted, then 30 days with
no improvement in named skills' failure records ⇒ structure value
recorded as zero.* This experiment is the simulation front-test of
that line; the live 30-day verdict remains separate and is not
replaced by this result.

## Design

Longitudinal simulation, paired replicates. Population: owner's
custom-skills scan, active only (92 at registration). History task
pool: tasks_006 (87 gold tasks); evaluation: Exp012's 40 holdout
tasks, never in history. Selector: shipped defaults with
`latin_min_coverage=0.0` to isolate structure/credit from the
Exp014 refusal gate (same isolation as Exp013), seed fixed.

Each replicate draws one shared sequence of 200 history tasks
(common random numbers across arms: same task order, same outcome
uniforms per draw index). Time is batched into 4 epochs of 50 draws
(≈30 days of ledger growth compressed; batch update is the realistic
weekly cadence). Credit and population structure freeze within an
epoch and update only at epoch boundaries. Outcome model (Exp013):
success p=0.85 if executed composition contains gold, else p=0.35;
a failure is a regression with p=0.25, else plain failure. Credit:
success +1 / failure −0.5 / regression −1, split across composition
members. Evidence: each composition member +1 run and +1 of the
outcome category.

Four arms, same history, differing only in what the loop may change:

- **A control** — no credit spent, population never changes.
- **B credit only** — ledger credit in selector (Exp013 replication).
- **C structure only** — at each epoch boundary, audit/policy
  proposals are *applied* (approval assumed granted for the test;
  in production the approval gate stays): `retire_candidate` and
  `demote_or_fix_contract` remove the skill for the remainder
  (demote has no selector semantics today; removal is the aggressive
  reading, stated here so the harm side is measured, not hidden),
  `niche_duplicate` merges by removing the lower-credit member
  (tie: remove the later-registered), `stale_no_evidence` removes.
  No credit in selector.
- **D structure + credit** — both.

Two population regimes, same arms:

1. **Clean** — the real 92-skill population as scanned.
2. **Polluted** — clean population plus synthetic degradation:
   15 near-duplicate clones (`<name>-v2`, identical contract/body,
   of skills chosen by fixed seed) and 10 generic stale skills
   (broad trigger description, incomplete contract, old mtime).
   Gold remains the original skill; a clone pick counts as a miss.
   This regime exists because audit on the clean population finds
   ~nothing (1 niche pair at 0.52): self-organization's value, if
   any, is conditional on population health, and a clean-only test
   would be a strawman in the other direction. Pollution is
   synthetic and labeled; its rate is a design choice, not a
   measurement of any real ecosystem.

24 replicates per regime. Metrics per arm: final holdout exposure
(gold in composition), top1, mean composition size, mean activation
chars; cumulative history success rate; final population size,
skills removed by kind, holdout golds removed (harm count);
non-uniform hub description bytes with credit-tiered direct pinning
(top-8, D/B arms) vs no pinning (A/C).

## Pre-registered criteria

1. **Structure adds over credit (primary)**: in at least one regime,
   mean final exposure(D) − exposure(B) ≥ +0.025 (one holdout task)
   with the paired 95% CI excluding 0. If neither regime clears it,
   the structure leg is **not demonstrated** in simulation, and
   structure value stays at the SELECTION_LOOP default: zero until
   the live 30-day test says otherwise. No regime-shopping after
   the fact: both regimes reported either way.
2. **Structure alone**: exposure(C) − exposure(A) reported with CI;
   a negative point estimate in the clean regime is evidence the
   aggressive demote=remove reading harms a healthy population —
   reported as a policy-semantics finding, not buried.
3. **Harm bound**: holdout golds removed per replicate reported per
   regime; if D removes ≥1 gold in >25% of clean replicates, the
   approval gate is load-bearing and auto-apply is ruled out
   regardless of criterion 1.
4. **Cost side**: activation chars and hub bytes reported; a
   structure win bought by larger compositions is discounted in
   the write-up, not hidden.

## Known synthetic limits (stated in results)

Feedback informativeness (0.85/0.35, regression share 0.25) assumed,
not measured — same caveat as Exp013, and structure decisions are
more sensitive to it than credit (removal is irreversible within a
replicate). History distribution is the author's task phrasing.
Approval is assumed granted and instant; real approval friction and
contract-fixing (the non-removal half of demote) are not modeled.
Pollution rate/type is invented. Epoch batching compresses 30 days;
nothing here measures calendar time. A pass licenses the live 30-day
test, not a value claim; a fail downgrades structure value to zero
pending live evidence, per the flip line already written.
