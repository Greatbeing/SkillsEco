# Auto-record protocol

[中文](AUTO_RECORD.zh-CN.md)

Status: **effective 2026-12-19** (owner-approved). This protocol makes
evolution rule 2 — "selection is recorded" — true in practice. A ledger
filled only when someone remembers is a sample of successes; the
denominator is the honest infrastructure.

## The protocol

1. **Who records.** The agent records after completing a substantive task,
   without being reminded and without reporting each entry in chat.
2. **What counts.** Only tasks that genuinely activated a skill
   composition (research, review, build, write, visual, ops). Small talk,
   simple Q&A, and routine scheduled deliveries are not recorded — no
   padding the denominator.
3. **How.** `skillseco record` with full fields: one-line task,
   `--composition` the skills actually used, `--outcome` honestly one of
   success / partial / failure / negative_transfer, `--task-type` context
   label (required in practice; the ledger validates it against
   research/build/review/write/visual/ops), `--host-model`,
   `--elapsed-min`, `--review-burden` estimated from actual rework, and
   `--risk-note` mandatory for failure or negative transfer.
   **Failures and regressions are recorded with the same priority as
   successes — never only the good ones.**
4. **What is never recorded.** No confidential work content, no
   credentials. Task descriptions are desensitized to the task-type level.
5. **When it speaks.** Silent accumulation. It surfaces only at:
   (a) a retest trigger (real runs ≥ 20 including a regression — already
   reached 2026-12-18, so the next trigger is a contextual-credit
   retest after annotation gaps are filled); (b) one progress line in the
   weekly evolution review. No new scheduled job is created for this.
6. **Owner override.** One "stop recording" stops it. If the owner
   disputes an outcome, the owner's ruling replaces it — by appended
   correction, never by editing history.

## Context annotations (added 2026-12-19)

Early entries were recorded before `task_type` existed or with the
skill's niche instead of the task's context. History is not edited:
corrections go in `ledger-annotations.json` beside the ledger
(`{entry_id: {task_type, reason}}`) and are applied on read, with the
original label preserved as `task_type_original`. Backfilled records of
real but unrecorded tasks must say so in their note, including when the
composition is inferred rather than logged.

## Acceptance

Real records keep growing with regressions included, or the shortfall is
reported honestly (task volume / criteria too strict). The recording
standard is never lowered to hit a number.
