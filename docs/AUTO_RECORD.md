# Auto-record protocol

[中文](AUTO_RECORD.zh-CN.md)

Status: **effective 2026-12-19** (owner-approved); v0.2 adds the evidence-link flow. This protocol makes evolution rule 2 — "selection is recorded" — true in practice. A ledger filled only when someone remembers is a sample of successes; the denominator is the honest infrastructure.

## The protocol

1. **Who records.** The agent records after completing a substantive task,
   without being reminded and without reporting each entry in chat.
2. **What counts.** Only tasks that genuinely activated a skill
   composition (research, review, build, write, visual, ops). Small talk,
   simple Q&A, and routine scheduled deliveries are not recorded — no
   padding the denominator.
3. **How (v0.2, two steps).**
   - First `skillseco select "<task>" --task-type <label>`: by default this
     persists the *recommendation* as a selection event and prints a `run_id`
     (`--no-record` opts out). Selection events never count as fulfillment runs.
   - After execution, `skillseco record --run-id <run_id> --composition <actual skills> ...`
     links the *actually executed* composition and outcome to that
     recommendation (`linkage: linked`) and inherits task / task-type /
     host-model. `--composition` must list what was actually used, not the
     recommendation copied.
   - Fields: `--outcome` honestly one of success / partial / failure /
     negative_transfer, `--task-type` context label (validated), `--host-model`,
     `--elapsed-min`, `--review-burden` estimated from actual rework,
     `--harness` executing host, and `--risk-note` mandatory for failure or
     negative transfer. When a recorded baseline evaluation of the same task
     exists, link it with `--baseline-run-id <its run_id>`. On a linked run
     (`--run-id`) a baseline label requires that reference — a self-reported
     `--baseline-outcome` (`reported_claim`) is rejected there and accepted
     only on legacy unlinked records.
   - **Failures and regressions are recorded with the same priority as
     successes — never only the good ones.**
4. **What is never recorded.** No confidential work content, no
   credentials. Task descriptions are desensitized to the task-type level.
5. **When it speaks.** Silent accumulation. It surfaces only at:
   (a) a retest trigger (real runs ≥ 20 including a regression; the next
   trigger is a contextual-credit retest after annotation gaps are filled);
   (b) one progress line in the weekly evolution review. No new scheduled job
   is created for this.
6. **Owner override.** One "stop recording" stops it. If the owner
   disputes an outcome, the owner's ruling replaces it — by appended
   correction, never by editing history.

## Evidence-chain rules (v0.2)

- **linked**: `record --run-id` matched a selection event. Task text, task_type
  and host_model must agree with selection or the record is rejected; a `run_id`
  can be evaluated only once.
- **linked success without baseline**: classified `neutral` (task success is
  not measured incremental gain) and counted in `linked_success_without_baseline`;
  it still contributes ranking credit.
- **legacy_unlinked**: manual/legacy records without `run_id` keep their
  historical classification but are reported separately (`linked_runs` vs
  `unlinked_runs`).
- **Seed records** (`--seed`): cold-start ranking credit only (half weight,
  expiring); they **never count** toward promotion, demotion, retirement or
  quarantine graduation, and cannot be combined with `run_id`.
- **Ghost skills**: `record` validates composition names against the scanned
  population and rejects unknown names unless `--allow-unknown` is passed.
- **Corrupt lines**: reads skip malformed JSON lines and report
  `corrupt_lines`; one bad line never sinks the ledger. Appends use a
  cross-process lock and fsync.

## Context annotations (added 2026-12-19)

Early entries were recorded before `task_type` existed or with the
skill's niche instead of the task's context. History is not edited:
corrections go in `ledger-annotations.json` beside the ledger
(`{entry_id: {task_type, reason}}`) and are applied on read, with the
original label preserved as `task_type_original`. Backfilled records of
real but unrecorded tasks must say so in their note, including when the
composition is inferred rather than logged.

## Optional capture loop (P2, opt-in, 2026-12-21)

Where capture is enabled for the population, the agent additionally
emits `skillseco capture --event skill_loaded --source reported`
when it actually reads a SKILL.md and an `outcome_reported` event at
task end, chained by the same `run_id`. `skillseco capture-report`
shows completeness (stalled loads are named, not silent);
`skillseco capture-sync` is dry-run by default and only `--apply`
writes ledger evaluations. Load events never count as fulfillment.
Defaults and reversals: `docs/P2_FULFILLMENT_CAPTURE.md`.

## Acceptance

Real records keep growing with regressions included, or the shortfall is
reported honestly (task volume / criteria too strict). The recording
standard is never lowered to hit a number.
