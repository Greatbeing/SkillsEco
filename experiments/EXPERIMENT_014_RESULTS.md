# Experiment 014 — English refusal repair (results)

Pre-registration: EXPERIMENT_013_014_PREREGISTRATION.md.
Problem: EN off-topic refusal 3/10 (Exp012 TUNED) / 5/10 (current
defaults) vs ZH 10/10 at tier 92.

## Diagnosis

False picks clear the relevance floor on generic vocabulary overlap
("book"→ljg-book, "music"→reelcue, "package"→remotion-upgrade).
Score cannot separate them: false picks 0.097–0.195 overlap true
tasks (lowest true top score 0.073). Unweighted query-feature
coverage of the top pick also fails on short queries (fresh EN
refusal 0.40→0.45 at gate 0.20): few features, generic words present
in bodies. **idf-weighted coverage separates**: generic matched terms
appear in many bodies (low idf), specific matched terms carry weight.
False picks mostly ≤0.34, English true tasks ≥0.39 except one (0.26).

## Repair

`latin_min_coverage=0.35` (new selector default): Latin-script query
(≥10 Latin letters, >3× CJK), population ≥20 eligible skills, top
pick's idf-weighted query coverage < 0.35 → refuse with note.
Chinese tasks exempt (cross-lingual coverage structurally low for
true tasks). Parameter chosen on DIAG+FRESH sets; validated on a
second fresh set (FRESH2, written after the parameter was fixed).

## Validation (FRESH2, untouched; results_014b.json)

| arm | EN refusal (20) | ZH refusal (20) | holdout exposure | holdout empty |
|---|---|---|---|---|
| base | 0.50 | 1.00 | 0.750 | 6 |
| gate 0.35 | **0.95** | 1.00 | 0.725 | 7 |

Pre-registered criteria: EN ≥0.80 ✓, ZH ≥0.80 ✓, exposure drop
≤1 task ✓ (exactly 1: the 0.26-coverage English true task),
empty increase ≤1 ✓. **Repair ships as default.**

159 tests pass (4 new gate tests). Known cost: short genuine English
tasks with generic phrasing can be refused — the gate trades one
holdout task for 9/10 fewer false activations on everyday requests.
Refusal is the veto side working: saying "no skill fits" is a
selection outcome, now symmetric across languages.
