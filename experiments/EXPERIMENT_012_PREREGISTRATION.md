# Experiment 012 — Holdout validation of the Exp007–011 selector (pre-registration)

Date: 2026-12-22. Written and committed before any Exp012 run.

## Question

Exp007–011 raised in-sample exposure to 1.000 (73 tasks, tier 524) at
+65% median activation chars and near-zero refusal on English off-topic
queries. Does the tuned selector generalize to tasks and gold skills that
never participated in tuning, and what is the net account vs native
discovery?

## Design

- Population: owner's real custom-skills population (92 active skills,
  scanned locally; content not committed). This is the tier where the
  owner actually lives; the 524 tier needs external corpora not present
  in this environment, so 524 holdout is explicitly out of scope here.
- Holdout tasks: 40 new tasks authored for this experiment, gold skills
  disjoint from every gold in tasks_006.jsonl (the tuning set). Tasks
  written from skill purpose, not copied from SKILL.md trigger text.
  Half Chinese, half English.
- Negatives: 20 off-topic queries (10 EN, 10 ZH) with no gold skill.
- Arms:
  - TUNED: Exp011 NR250 defaults (current selector defaults on the
    trae branch).
  - BASE: pre-007 defaults (heading_weight=0, budget 32000,
    strip_wrapper/heading_normalize/heading_raw_query off,
    extended_concepts off) — ablation of the tuning itself.
  - NATIVE-PROXY: metadata-only selection (body_aware=False), labeled
    a proxy for native discovery, not native discovery itself.
    Native listing cost = sum of name+description chars of the whole
    population (what a harness pays to expose everything).
- Metrics per arm: exposure (gold in composition), top1, empty rate,
  median activation chars; refusal rate on negatives; net account =
  native listing chars − median activation chars (gross saving) reported
  alongside exposure, never alone.

## Pre-registered criteria

1. Generalization holds if TUNED exposure ≥ 0.85 on holdout AND
   TUNED exposure ≥ BASE exposure (tuning did not overfit backwards).
2. Net value holds only if criterion 1 holds AND TUNED median
   activation chars < native listing chars (selector actually saves
   context vs exposing everything at this population size).
3. Refusal is acceptable if ≥ 50% of negatives return empty.
   (Exp011 measured 0/20 EN refusal at tier 524; this checks tier 92.)
4. If criterion 1 fails: Exp007–011 defaults do not merge as-is;
   publish negative result. If 1 holds but 2 or 3 fails: merge only
   with the failing dimension fixed or explicitly documented as a
   known cost in README Evidence.
5. No threshold, task, or gold changes after seeing results. Bugs in
   the runner may be fixed and re-run, disclosed in RESULTS.
