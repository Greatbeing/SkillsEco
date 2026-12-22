# Self-organization loop (`skillseco organize`)

The living system, per the 2026-12-22 direction: get the loop running
first, then iterate. Exp017 falsified auto-applying success-rate
demote/retire; the corrected architecture (first-principles check,
2026-12-22) is implemented in `src/skillseco/organize.py` and tested
by Exp018, whose arm D calls this module directly.

## One cycle

```
ledger + capture events
  -> L0 credit tiers (direct-pinned by ledger credit, resident index)
  -> audit proposals (deterministic facts: niche duplicates = L2
     merge-or-differentiate behind approval gate; stale / incomplete
     contract = L1 candidates)
  -> toxicity posterior with within-cycle peeling (Exp019):
     leave-one-out regression contrast P(rate_with - rate_without
     > 0.15) > 0.9, runs >= 5; flag strongest, drop its runs
     (regressions explained), recompute — head toxics no longer
     dilute tail toxics' rate_without. Constants unchanged.
  -> L1 cold layer (reversible; state in ~/.skillseco/organize-state.json)
  -> hub render (resident index + cold section, searchable not resident)
  -> cycle log (~/.skillseco/organize-cycles.jsonl) + evidence-supply
     metrics (baseline coverage, capture completeness)
```

Commands:

```bash
skillseco organize              # default: shadow; no cold-state mutation
skillseco organize --apply      # gate required; reversible L1 only
skillseco organize --shadow     # proposals only; appended to
                                # organize-shadow.jsonl for adjudication
skillseco organize --hub-out path/to/SKILL.md
skillseco recall <name>         # one-command cold-layer recall
```

## Rules that do not move

- Action strength <= evidence strength. Weak signal drives weak,
  reversible action only.
- Hunt poison, not mediocrity. Only regression / negative_transfer is
  toxicity evidence; plain failure feeds credit, never structure.
- Cold layer, never deletion, for outcome-driven moves. L2
  merge/delete stays behind the approval gate with a substitute named.
- Population size is not the cost. Skills are non-rival information
  goods; the cold layer keeps the tail option at zero resident cost.

## Iteration interface and criteria

Each cycle logs tiers, newly-cold, toxicity base rate, and evidence
supply. Iterate on the estimator, never on the falsification line:

- 30-day shadow release gate (Exp019): shadow proposals are logged
  with an `adjudication` field; L1 automation releases only with
  >= 10 adjudicated proposals in 30 days and precision >= 0.5.
  Precision < 0.5 or sample < 10 does not release — silence is not
  a pass. Until the gate passes, periodic runs stay in shadow mode.
- Baseline is a default field (Exp019): capture outcome events take
  `--baseline-outcome` / `--baseline-run-id`; completeness reports
  baseline coverage and lists missing run_ids; each organize cycle
  reports baseline coverage, missing count, and toxicity armedness
  (median per-skill contrast runs, skills at min runs). At 2.4%
  coverage (2026-12-22 real ledger) toxicity evidence is nearly
  unarmed and the layer correctly stays silent — missing baseline
  is counted, never faked.
- Estimator changes require a pre-registered amendment with the
  failure mode named (see Exp018 v1 -> v2: base-rate contamination).
- Exp018 criteria: toxic D-B utility >= +0.025 and detection
  precision >= 0.7; clean non-inferiority >= -0.01; audit-only
  separation |D-C| >= 0.01 or the outcome layer closes.

## Periodic running (shadow first)

Run one shadow cycle on a schedule (daily is plenty; the ledger
grows slowly) and adjudicate proposals as they appear:

```bash
# crontab example — shadow only until the 30-day gate passes
17 9 * * *  cd ~/workspace/skillseco && skillseco organize --shadow >> ~/.skillseco/organize-shadow-run.log 2>&1
```

Each run appends proposals to `organize-shadow.jsonl` beside the
ledger and prints the gate status (`shadow_gate`). A human sets
`adjudication` to `correct`/`wrong` per proposal; the gate math is
`skillseco.organize.shadow_release_gate`. Only after
`l1_automation_released: true` may the schedule explicitly use `--apply`.
Only current-policy L1 toxicity proposals from the past 30 days qualify.
The latest dated verdict per skill counts. Missing metadata, future entries,
stale entries and other finding kinds do not count. Pre-preview shadow rows
without policy identity remain historical only. Keep separate state directories
for separate populations. This gate measures proposal precision, not task gain.

## First live cycle (2026-12-22)

Real ledger (47 evaluations, 42 non-seed, baseline coverage 2.4%),
82 active skills: 8 direct-pinned, 0 cold (correct silence — one
negative_transfer in the whole ledger), 1 L2 proposal
(remotion-create / remotion-studio niche duplicate, similarity
0.515). State and cycle log written beside the ledger; shadow mode
writes no state (Exp019: proposals go to the shadow log only);
recall error path verified.
