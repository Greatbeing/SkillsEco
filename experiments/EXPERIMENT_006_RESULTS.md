# Experiment 006 — Results: the scale-insurance claim is falsified in the measurable range

Protocol: `docs/EXPERIMENT_006.md` (preregistered, merged before the run
as PR #10; tasks sha256
`17348fe5c76a326d0df29e0dc49045eab4f67cda27633d064cf12a1a7b210ef3`).
Raw records: `experiments/results_006.jsonl` (406 cells = 203 per arm;
sha256 `e0710c4916f83b5a2a5f5171de499e58136f69e9c400f371df8a85ab1d8b8320`).
No tuning, no re-runs of completed cells. Arm A model
`gemini-2.5-flash`, temperature 0; 4,857,415 prompt tokens total across
203 calls (plus retries: 42 cells needed >1 attempt, mostly `[]`
abstentions or malformed names at temperature 0; 0 cells failed
outright). Arm B: shipped `select()`, TF-IDF, body-aware +
cross-lingual, no memory, seed 20261221.

## Primary set (n=29 per tier, gold reachable at all tiers)

| N | A exposure (top-5) | B exposure (composition) | A top-1 | B top-1 | A mis-select | B mis-select | A context chars/task | B activation chars/task (median / mean) |
|---|---|---|---|---|---|---|---|---|
| 91 | 27/29 = 0.931 | 19/29 = 0.655 | 0.862 | 0.552 | 0.138 | 0.448 | 20,670 | 3,053 / 5,775 |
| 250 | 22/29 = 0.759 | 20/29 = 0.690 | 0.655 | 0.552 | 0.345 | 0.448 | 64,770 | 3,053 / 7,717 |
| 524 | 24/29 = 0.828 | 19/29 = 0.655 | 0.690 | 0.414 | 0.310 | 0.586 | 134,574 | 3,053 / 7,634 |

A prompt tokens per task (median): 8,382 → 18,313 → 34,677.
Paired exposure at N=524: both hit 18, A-only 6, B-only 1, neither 4.
B empty compositions: 4/29 at every tier. A empty replies: 1, 2, 1.

By source (exposure): Exp 005 held-out (n=20) A 0.90 → 0.75 → 0.90,
B 0.65 → 0.70 → 0.65. Exp 004 EN→ZH held-out (n=9) A 1.00 → 0.78 →
0.67, B 0.667 at all tiers.

## Secondary set (n=58, core golds, N=250/524 only, descriptive)

| N | A exposure | B exposure | A top-1 | B top-1 | A mis-select | B mis-select |
|---|---|---|---|---|---|---|
| 250 | 30/58 = 0.517 | 35/58 = 0.603 | 0.362 | 0.483 | 0.638 | 0.517 |
| 524 | 31/58 = 0.534 | 32/58 = 0.552 | 0.276 | 0.379 | 0.724 | 0.621 |

The B lead here is carried by Exp 003 body-only tasks (n=40: A 0.325 /
0.375 vs B 0.525 / 0.450), where the gold is by construction not
identifiable from name+description — arm A never sees bodies — and
where A abstained (`[]`) on 15/40 at N=250. On Exp 004 ZH→EN (n=18),
A leads B at both tiers (0.944 / 0.889 vs 0.778 / 0.778). Per the
preregistration, secondary results cannot overturn the primary rules.

## Verdict against the frozen rules

- **H1 (A falls, B flat, curves cross): not supported.** B is flat
  (0.655 → 0.690 → 0.655), but A does not fall monotonically
  (0.931 → 0.759 → 0.828) and stays above B at every tier. No crossing
  point N* exists in the measured range; the N=250 dip (driven by the
  Exp 005 subset, 0.90 → 0.75 → 0.90) does not persist at 524. At
  n=29 one task is 3.4pp, so the dip is within noise of a flat-ish A
  curve — either way, no crossing.
- **H2 (A cost linear, B ~constant): supported.** A listing chars
  20,670 → 64,770 → 134,574 (6.5× from 91 to 524); B median activation
  chars constant at 3,053 on the primary set. At N=524 the selector
  spends ~1/44 of the median context chars — and exposes gold less
  often. Cheap and wrong is still wrong.
- **Falsification line triggered:** at N=524, A exposure 0.828 ≥ B
  0.655 on the primary set. Per the preregistration, **the
  "scale insurance" claim is withdrawn**: in the measurable range
  (N ≤ 524) the selector does not pay on exposure, and no extrapolation
  beyond 524 is claimed. SkillsEco's remaining unproven lines are the
  ledger, the quarantine lane, and evaluation-cost amortization.

## What this does and does not say

- Native discovery with a modern model reading name+description is a
  much stronger baseline than the Exp 002–004 metadata-TF-IDF numbers
  suggested; those measured lexical routing, not a model. The
  selector's measured edge is confined to tasks whose gold is
  identifiable only from body text (secondary body-only subset) — a
  real but narrow niche, and one where a host that lets the model grep
  bodies would compete directly.
- One model, one listing format, English distractors, n=29 primary:
  a weaker host model, worse descriptions, or same-language
  near-duplicate distractors could move A's curve down. Those are new
  preregistrations, not reinterpretations of this one.
- Exposure ≠ outcome quality; Exp 005 human scoring is still pending
  and this experiment does not substitute for it. The 45-day
  external-signal deadline (~2027-02-01) is unchanged, and this result
  removes the strongest internal argument for the selector as a
  standalone product claim.
