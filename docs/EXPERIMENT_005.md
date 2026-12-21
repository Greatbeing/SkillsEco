# Experiment 005 — Preregistration: routing × adherence × verification, stratified by process enforcement

Status: **preregistered, not yet run** (2026-12-21). This document freezes
the design before any Exp 005 data exists. Deviations during the run must
be reported as deviations, not edited into this file.

## Why this experiment

Exp 001 found no demonstrated selection or memory value, and its
post-hoc diagnostic review (see `experiments/EXPERIMENT_001_RESULTS.md`)
decomposed the null into three chain failures: routing was broken
(since repaired, Exp 002–004), exposure adherence was saturated by
harness instruction, and verification scope was never instrumented.

Two external results frame the design (cited as evidence, structure
borrowed, content not copied):

- *When Skill Libraries Help Coding Agents* (arXiv:2612.26833): on 500
  SWE-bench Verified tasks, one library moved success 76.4% → 79.0%
  (not significant), another to 89.2% (+12.8pp, significant); across 54
  settings only 9 improved significantly. Their diagnostics — skill
  routing, process adherence, verification scope — showed adherence
  rising without correctness following. Reading: benefit is decided by
  fit and quality, not by skill presence.
- *acumen: optimizing package-specific agentic skills*
  (arXiv:2612.27552): one-shot skill generation gave no significant gain
  (54% no-skill → 59%/57% first drafts); failure-driven iteration
  reached 93% on held-out tasks for one model (62% for another) at
  unchanged per-run cost ($0.126), but one optimization loop cost ~$322
  (range ~$200–440), 86–98% of it repeated agent evaluation, not skill
  authoring. Reading: evaluation, not generation, is the expensive part;
  any skill system that cannot amortize evaluation cost cannot afford
  iteration.

## Hypotheses

- **H1 (routing repair transfers):** with post-Exp-004 routing, SkillsEco
  selection (arm B) beats the normal workflow (arm A) on held-out task
  outcomes by at least the practical bar below. Exp 001 could not test
  this because routing was broken.
- **H2 (process-enforcement stratification):** the selection effect is
  concentrated in **strong-process** skills (prescribed steps, gates,
  mandatory checks — e.g. TDD, debugging protocols, review checklists)
  and is near zero or negative for **weak-process** skills (style,
  cognition, taste guidance). This is our local analogue of the
  Superpowers-vs-mattpocock contrast: enforcement, not content volume,
  drives the effect.
- **H3 (adherence ≠ correctness):** process adherence will be higher in
  B/C than A, but adherence gains in the weak-process stratum will not
  convert into outcome gains.
- **H4 (evaluation cost structure):** at our scale, evaluation
  (judging + verification + re-runs) will dominate total experiment
  cost the way it dominates acumen's optimization loop (86–98%).
  Measured, not assumed: every run and every judging pass is costed.

Memory (arm C vs B) is retained as a secondary question only if the
ledger has grown enough to change selections; otherwise C is dropped
before the run and the drop is reported (Exp 001 Q2 was null because
the mechanism never fired).

## Design

- **Arms:** A normal workflow (native discovery only); B SkillsEco
  selection, `--no-memory`; C selection + memory (conditional, above).
  Same model, host, population snapshot (hash recorded), task instances
  identical across arms, isolated run per cell.
- **Tasks:** new task set, disjoint from Exp 001's 20. Minimum 20
  held-out tasks (10 strong-process-relevant, 10 weak-process-relevant)
  plus a separate calibration set used only for harness fixes. Task
  stratum is assigned **before** the run by two independent criteria:
  (a) does a gold skill exist whose body prescribes ordered steps or a
  mandatory gate? (b) would skipping a step be detectable in the
  deliverable? Both yes → strong-process; otherwise weak-process.
  Assignments are frozen in the task file before execution.
- **Gold routing labels:** each task names its gold skill(s) in advance
  (authored independently of selector output), enabling hit@k routing
  measurement inside the outcome experiment — the label Exp 001 lacked.
- **Randomization:** run order randomized per task; outputs stripped of
  arm metadata and shuffled before judging.

## Metrics

Outcome metrics (primary):

- Acceptance-criteria fraction per task (preregistered criteria, 0/1).
- Overall quality 1–5, blind LLM judge **and** human scoring on
  held-out (human scoring is a hard requirement this time; Exp 001's
  outstanding debt is not repeated). Judge–human disagreement reported.
- Failure / rework / negative-transfer counts.

Process diagnostics (the borrowed structure):

1. **Routing:** hit@1/hit@5 vs gold labels, false-top1 rate, empty
   selection rate, activation chars spent on non-gold skills.
2. **Process adherence:** step-level, not exposure. For each selected
   strong-process skill, its prescribed steps are extracted before the
   run into a checklist; adherence = fraction of steps observably
   performed (from transcript/tool record), scored blind to outcome.
   Exposure (skills read / selected) reported separately and never
   conflated with adherence.
3. **Verification scope:** fraction of deliverable claims checked
   against an independent source or re-execution; number and type of
   verification actions (test run, source citation check, recomputation,
   none); whether verification caught an error before delivery.

Cost accounting (H4):

- Per run: wall time, tool calls, activation chars, tokens where the
  host exposes them (missing marked missing, never imputed).
- Per evaluation pass: judge runs, human minutes, re-runs, and their
  share of total experiment cost. Report the evaluation share of total
  cost as a headline number, comparable to acumen's 86–98%.
- Derived: cost per unit outcome gain (if any); if no gain, cost of
  the null is reported as the price of the answer.

## Decision rules (frozen)

- **Practical bar:** B−A criteria-fraction mean difference ≥ +0.10 on
  held-out, or overall median difference ≥ +0.5 **with** criteria
  difference in the same direction, and no increase in partial-failure
  count. (Exp 001's +0.5 overall with flat criteria did not count; it
  still does not.)
- **H2 supported** if the strong-process stratum clears the bar and the
  weak-process stratum does not, with routing hit@5 comparable across
  strata (otherwise the stratum contrast is confounded by routing).
- **H3 supported** if adherence B>A in both strata but outcome gain
  appears in at most one.
- **H4** is descriptive: report evaluation cost share; ≥70% counts as
  "evaluation-dominated at our scale too", <50% counts as refutation
  of transfer.
- Null and negative results are published with equal prominence.
  n=20 held-out detects only large effects; absence of significance is
  reported as "not demonstrated at this n", never as "no effect".

## What this experiment will not claim

- No generalization beyond this user/population/host/model.
- No causal claim from adherence–outcome correlation within an arm.
- No memory-value claim unless C selections actually differ from B.
- Routing numbers from Exp 002–004 populations do not substitute for
  routing measured here on the live population.
