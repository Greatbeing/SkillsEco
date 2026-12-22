# Experiment 012 — Holdout validation of Exp007–011 (results)

Pre-registration: EXPERIMENT_012_PREREGISTRATION.md (committed before
the runner). 40 new tasks, golds disjoint from the tuning set,
population = owner's 92 active custom-skills. Raw: results_012.json.

| arm | exposure | top1 | empty | median activation chars | refusal (20 neg) |
|---|---|---|---|---|---|
| TUNED (Exp011 defaults) | 0.775 | 0.725 | 5 | 3,267 | 0.65 (EN 3/10, ZH 10/10) |
| BASE (pre-007) | 0.750 | 0.700 | 6 | 3,209 | 0.75 |
| NATIVE-PROXY (metadata only) | 0.750 | 0.675 | 4 | 3,522 | 0.55 |

Native listing cost (name+description, all 92): 20,498 chars.
Net saving of TUNED vs listing everything: 17,231 chars median.

## Verdict against pre-registered criteria

1. **Generalization: FAIL.** TUNED 0.775 < 0.85 bar. Tuning did not
   overfit backwards (0.775 ≥ BASE 0.750, +1 task), but five rounds
   of in-sample tuning bought one holdout task. In-sample 1.000 was
   mostly memorization of the diagnostic set.
2. Net value: context saving is real at this tier (3.3k vs 20.5k),
   but criterion 2 required criterion 1 first — not met.
3. Refusal: 0.65 ≥ 0.50, passes at tier 92 (EN refusal still weak:
   3/10; the 524-tier 0/20 problem is not reproduced here but the
   English direction is the same).
4. Per pre-registration: **Exp007–011 defaults do not merge as-is.**
   The selector code may merge behind non-default flags; defaults
   stay pre-007 until a holdout clears the bar.

## Misses worth naming (TUNED, 9/40)

5 empties (ljg-book, ljg-mechanism, ljg-present, ljg-learn,
zhexuan-writing) — refusal of real tasks, the mirror of the
off-topic problem: threshold cannot tell "no skill fits" from
"fit is phrased unlike the contract". 4 wrong picks, 3 inside the
ljg family (near-duplicate niches). This is negative-selection
territory: niche duplicates and incomplete contracts, now audited
by `skillseco audit` (src/skillseco/negative.py).

## What this changes

- "Selection is not value" survives its strongest counter-test:
  even a selector tuned to in-sample perfection adds ~nothing on
  holdout over metadata-only at the owner's real population size.
- The defensible value remains the veto side + evaluation
  amortization (ledger, quarantine, capture, audit).
- Next selector work, if any, must pre-register a holdout first
  and tune against a training split only.
