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

## Post-hoc diagnostic review (added 2026-12-21, after PR #7)

This section is a retrospective re-analysis of the raw records above
(`experiments/results/results.jsonl`, 60 runs), structured by the three
process diagnostics used in *When Skill Libraries Help Coding Agents*
(arXiv:2612.26833): **skill routing**, **process adherence**, and
**verification scope**. It changes no preregistered verdict; it explains
where in the chain the null result was produced. Numbers below were
recomputed from the raw records for this review.

### Diagnostic 1 — Routing (did the right skills reach the agent?)

Exp 001 itself carried no gold labels, so routing quality here is
observable only indirectly:

- B/C compositions: median 3 skills per run, 27 distinct skills selected
  across 20 runs per arm, 1 empty selection per arm (cal-02).
- The most-selected skills were generic process skills
  (`external_project_borrowing` 6/20, `agent_tool_preflight` 5/20) and
  known-irrelevant ones (`reelcue`, `remotion-multimedia` 3/20 each) —
  consistent with the qualitative observation that lexical TF-IDF over
  largely Chinese descriptions mis-routed English tasks.
- Gold-labeled routing was measured afterwards, on public populations:
  metadata-only hit@5 **0.025** and rerank **0.125** (Exp 002), combined
  first-stage body-aware scoring **0.575** (Exp 003), cross-lingual
  hit@5 **0.148 → 0.852** after hygiene + frozen concept expansion
  (Exp 004, single-author upper bound). Routing was the binding
  constraint in Exp 001, and it has since been repaired to a measured,
  still-imperfect level.
- Memory routing effect: B and C compositions identical on 10/10
  held-out and 8/10 calibration tasks — the credit mechanism did not
  change routing, so no downstream diagnostic could differ by memory.

### Diagnostic 2 — Process adherence (did the agent act on the skills?)

Measurable from the records only as *exposure*, not as step-level
compliance:

- B/C agents read the selected skills: mean fraction of the composition
  actually read **0.95** on held-out (0.963 calibration), exact-set reads
  in 9/10 held-out runs per arm, 1 run per arm reading an extra skill.
  Exposure adherence was near-total because the harness instructed it.
- Arm A read a skill natively in only 4/20 runs (`code-review`, `tdd`,
  `external_project_borrowing`, `fix_verification`, once each) — host
  discovery covered the obvious cases without SkillsEco.
- Tool calls (held-out, observed runs only): median A 3 (n=10) vs B/C 6
  (n=3 each; telemetry missing in most B/C runs). B/C agents did more
  work, consistent with following loaded process guidance.
- What cannot be measured from these records: whether specific
  prescribed steps inside a skill were followed, skipped, or silently
  overridden. The arXiv:2612.26833 finding — skills raise process
  adherence without guaranteeing correctness — is consistent with what
  we see (more tool calls, same criteria attainment), but our records
  cannot confirm the mechanism. Exp 005 instruments step-level adherence
  explicitly instead of inferring it from exposure.

### Diagnostic 3 — Verification scope (was the output actually checked?)

- Criteria attainment (held-out): median 1.00 in all arms; mean
  A 0.900, B 0.867, C 0.867; partial failures 3/10 in every arm.
  Overall (LLM judge): mean A 4.0, B 4.1, C 4.0.
- Verification-role skills were routed often (role `verify` in 7/20 B
  and 8/20 C compositions; `gate` 5/20 each), and outputs containing
  verification language (verify/check/test/evidence/source terms) were
  A 5/10, B 5/10, C 6/10 held-out — a crude proxy, not a measure of
  verification depth.
- No run performed an independent re-execution or external check of its
  own deliverable beyond what the task material embedded; verification
  scope was bounded by the acceptance criteria themselves. Human
  scoring is still outstanding, so even criteria attainment rests on a
  single LLM judge.

### Diagnostic conclusion

The Exp 001 null decomposes as: **routing was broken** (since repaired
and re-measured in Exp 002–004), **exposure adherence was saturated by
harness instruction** (so adherence could not differentiate arms), and
**verification scope was never instrumented** (so quality differences,
if any, had no independent check to surface through). A re-run that only
fixes routing and re-measures outcomes would repeat the same blind
spots; Exp 005 therefore preregisters all three diagnostics as process
metrics alongside outcome metrics, and adds the process-enforcement
stratification suggested by the external evidence (strong-process vs
weak-process skills).
