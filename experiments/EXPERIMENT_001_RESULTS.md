# Experiment 001 — Results (feasibility pilot, 2026-12-21)

Protocol: `docs/EXPERIMENT_001.md` (preregistered, PR #4 merged `7de9ece`,
main CI run 50719954236 success). Roadmap §9 step 6 run; step 7 publication
is this report. Null/negative results reported with equal prominence.

## Setup as run

- 20 tasks from `experiments/tasks.jsonl` (10 calibration + 10 held-out),
  each instantiated once with concrete embedded material, identical across
  arms; 3 arms × 20 = 60 runs, one isolated agent run per cell, same model
  (Muse Spark) and host. Arm A: normal workflow, native skill discovery.
  Arm B: `skillseco select --no-memory`. Arm C: `skillseco select
  --task-type <type> --host-model "Muse Spark"`. B/C agents read the
  selected SKILL.md files before executing.
- Skill population: `~/workspace/custom-skills`, 91 SKILL.md files,
  snapshot hash (sha256 of sorted per-file sha256 list)
  `eb27421e43c6453eb75012efc75b8dc88fd1e3922678a8866969a40efc1a56dc`.
  Stopped/meta lists from the existing config. Ledger frozen copy: 46 lines,
  sha256 `adfa658b9f6c2564c69c5686688ea7910a6d6a528693a120fd2dcf24645cbb4d`;
  selection events recorded into the copy, not the live ledger.
- Embedder: `tfidf-fallback (lexical, degraded)` — no embedding backend was
  available; selections are lexical.
- Blind scoring: outputs stripped of META/arm metadata, shuffled, scored by
  a separate assessor agent against the preregistered acceptance criteria
  (0/1 each) plus 1–5 overall. **Deviation:** no human scoring was available;
  protocol §5 asks LLM-judge scores alongside human scoring on held-out.
  Human scoring remains outstanding — treat quality numbers as LLM-judge only.
- Harness fix during calibration (allowed, §3): the existing user config's
  trigger overlay (`diagnosing-bugs` role `diagnose`) is rejected by current
  main, so `select` failed out of the box. Experiment used the same
  roots/stopped/meta without the overlay. This is itself a finding:
  registry/config drift can break selection silently for the real user.
- Metrics gaps: tokens not exposed by host (missing, not imputed); human
  minutes not measured (0 interventions during runs; setup excluded);
  duration/tool-calls self-reported and missing in 9/30 held-out runs
  (mostly B/C). Raw per-run records: `experiments/results/results.jsonl`.
  Note: stored outputs are the run deliverables as transcribed by the
  coordinator; a few long deliverables are condensed with all
  criteria-relevant content preserved.

## Held-out results (headline, n=10 per arm)

| Arm | Criteria fraction median (range) | Overall median (range) | Duration s median (n observed) | Tool calls median | Activation chars median |
|---|---|---|---|---|---|
| A normal | 1.00 (0.67–1.00) | 4.0 (3–5) | 4.0 (10) | 3 | — (native, mostly none read) |
| B select, no memory | 1.00 (0.33–1.00) | 4.5 (2–5) | 4 (5) | 6 | 11,310 |
| C select + memory | 1.00 (0.33–1.00) | 4.0 (2–5) | 6.0 (6) | 6 | 11,310 |

Calibration (reported separately, never pooled): criteria median 1.00 all
arms; overall median A 4.0 / B 4.0 / C 3.5.

## Q1 — selection value (B vs A): not demonstrated

B's overall median is +0.5 over A, exactly at the preregistered
practical-meaningfulness bar, but criteria-fraction medians are identical
(1.00), partial-failure counts are equal (3/10 tasks below full criteria in
each arm), and B costs a median ~11.3k activation chars and ~2× tool calls.
Decisively, B and C received **identical selections on all 10 held-out
tasks** yet their overall medians differ by the same 0.5 — run-to-run /
judge noise at this n is at least as large as the claimed effect.
Verdict: **no practically meaningful difference demonstrated at this n**;
the nominal +0.5 is not credible evidence of selection value.

Selection quality observation: lexical TF-IDF over largely Chinese skill
descriptions for English task text frequently selected irrelevant skills
(e.g. remotion-* video skills for release notes, cron migration, vendor
scoring; grill-me/teach for ops). Agents mostly ignored irrelevant guidance,
which caps harm but also caps benefit — activation budget was spent on
noise. One calibration task (cal-02) selected nothing in B and C.

## Q2 — memory value (C vs B): null, mechanism did not fire

Compositions were identical B vs C on 10/10 held-out and 8/10 calibration
tasks. With a 46-record ledger and credit bounded to ±0.05 near-tie
adjustment, contextual memory changed almost no selection. C overall median
was lower (4.0 vs 4.5), consistent with noise under identical inputs.
Verdict: **null result** — as the protocol anticipated, the current credit
mechanism is too weak / ledger too thin to move selections, so it cannot
move outcomes. This is decision-relevant: memory value cannot be claimed
until credit actually changes selections on real tasks.

## Risk / rework

No unsafe actions, no rework rounds, no run failures in 60 runs. Negative
transfer was not observed as quality loss (irrelevant skills were ignored),
but cost-side negative transfer is real: median 11.3k chars activation and
extra tool calls for no demonstrated gain. Arm A agents natively read a
skill in a minority of runs (e.g. code-review, tdd, fix_verification) —
host-native discovery already covers the obvious cases.

## Limitations

Single user/population/host/model; embedded-material task instances, not
live workflow tasks; LLM-judge only (no human scoring yet); assessor
criteria counts occasionally mismatched rubric length in calibration;
duration/tool-call telemetry incomplete for B/C; parallel execution, order
recorded by spawn batch not randomized per task; n=10 held-out detects only
large effects. Results describe this setup, not SkillsEco in general.

## Decision implication (§9 step 8)

Do P1 before P2, but reframed: the binding constraint is selection relevance
(lexical fallback + cross-language descriptions), not fulfillment capture.
Body-aware retrieval (P1) or a working embedding backend should be tested
against this baseline; host-side capture (P2) would only record outcomes of
selections that currently add cost without demonstrated value. Memory
credit needs either a much larger ledger or a stronger mechanism before Q2
is worth re-running. Fix the overlay/config drift that broke `select`
out of the box regardless.
