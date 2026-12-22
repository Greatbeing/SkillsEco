# P2 — Low-friction fulfillment capture for one host (minimal closed loop)

Roadmap P2: choose one host from actual usage, capture selection and
load/invocation separately, preserve the `run_id` chain, record
actual skill versions and model/harness metadata, allow correction,
separate observed from inferred, support opt-out and sensitive-data
exclusion. A recommendation, load, or tool call is not fulfillment.

## Host choice: the Muse agent host

Actual usage is unambiguous: the owner's population (~78 custom
skills) lives in the Muse host, the auto-record protocol
(`docs/AUTO_RECORD.md`, effective 2026-12-19) already runs there,
and the ledger's real records come from that loop. No other host has
a population, a ledger, or a recording habit to build on. P2 is
therefore: make capture in *this* host low-friction and truthful,
not universal coverage.

## Current state and its gaps

Today capture is two manual CLI calls the agent must remember
(`select` persists a recommendation + `run_id`; `record --run-id`
links the actual composition and outcome). The evidence chain is
sound; the capture is not:

1. **Nothing is observed.** Load/invocation events don't exist;
   "actual composition" is whatever the agent reports afterwards,
   from memory. Selection-vs-actual divergence (the interesting
   signal) rests on self-report.
2. **Skills are names, not versions.** A skill edited between runs
   is the same ledger identity; credit attaches to a drifting
   artifact.
3. **Task text is stored in plaintext** in selection events;
   desensitization is a protocol instruction, not a mechanism.
4. **Friction is memory-shaped.** A forgotten `record` is a missing
   denominator entry, biased toward memorable (successful) tasks —
   exactly the bias the protocol warns about.
5. **Outcome is self-graded** by the executing agent, uncorrected
   unless the owner intervenes through annotations.

## Adapter design

Event layer between host and ledger (`src/skillseco/capture.py`,
prototype in this change):

| Event | Source | Meaning |
|---|---|---|
| `selection_recommended` | reported | selector output + composition |
| `skill_loaded` | observed (host) / reported (agent) | SKILL.md entered context |
| `skill_invoked` | observed / reported | skill actually used in execution |
| `outcome_reported` | reported | success/partial/failure/negative_transfer + actual composition |
| `correction` | reported | owner/agent supersedes outcome or composition; original stays |

Rules enforced in code, not convention:

- **Observed ≠ inferred ≠ reported.** Every event carries `source`.
  Loaded/invoked skills form an *inferred* composition, kept
  separate from the *reported* one; when inference must substitute,
  the ledger record is labelled `capture-inferred-composition`.
- **Load ≠ fulfillment.** `derive_runs` marks fulfillment known only
  from `outcome_reported`/`correction`; `ledger_kwargs` returns
  `None` otherwise. No path converts a load into success evidence.
- **`run_id` chain preserved.** All events anchor to the selection
  `run_id`; the existing linked-evaluation rules (one evaluation per
  run, baseline must reference a recorded evaluation) apply
  unchanged when the derived record enters the ledger.
- **Actual version.** Skill identity = name + `version_hash`
  (sha256 of SKILL.md, truncated). Drift becomes visible instead of
  silently reusing credit.
- **Model/harness metadata** on every event (`host` object), so
  contextual credit can condition on what actually ran.
- **User correction** is an appended event that supersedes; history
  is never edited (same rule as ledger annotations).
- **Opt-out**: `SKILLSECO_CAPTURE=off` or `enabled=False` writes
  nothing at all. **Sensitive-data exclusion**: task text stored as
  hash + length by default (plaintext only on explicit opt-in),
  secret-looking fields dropped recursively.

CLI surface: `skillseco capture --event <type> --run-id <id>
--source <observed|reported|inferred> [--skill NAME]
[--skill-path PATH] [--outcome ...] [--composition a,b]
[--host-model M] [--harness H]`, appending to
`capture-events.jsonl` beside the ledger.

## Closed loop (2026-12-21)

Capture events now close into the ledger instead of sitting beside
it — this is the evaluation-amortization mechanism: outcome evidence
accumulates as a by-product of work, so the next evaluation does not
start from a $322-style blank slate (acumen) or an 80-minute blind
pack (Exp 005).

- `skillseco capture-report` — completeness metrics: full-chain
  (selection -> load/invoke -> outcome) rate, loads stalled without
  outcome (the forgotten-record gap, named by run_id instead of
  silent), correction count, selection-vs-actual divergence rate.
- `skillseco capture-sync` — dry-run by default: reports what would
  sync and every skip reason, writes nothing. `--apply` writes
  ledger evaluations. Gates: outcome required (load never syncs),
  `run_id` must match a ledger selection event (no legacy-unlinked
  fabrication from capture alone), already-evaluated runs skipped
  (idempotent re-sync). Synced records keep their honesty label
  (`capture-reported` vs `capture-inferred-composition`) and the
  linked-evidence rules (one evaluation per run, baseline by
  reference only) apply unchanged.

## What the prototype does not do

It does not emit events by itself. The Muse host does not currently
expose skill-load hooks to SkillsEco, so `skill_loaded` events would
be agent-reported (`source=reported`) until/unless the host offers
observation. That is still an improvement — composition is recorded
at load time, not reconstructed after — but it must not be labelled
observed. The adapter is ready for observed events the day a hook
exists; the honesty label is the point.

## Six decisions: conservative defaults taken (2026-12-21, reversible)

Taken at the owner's "continue" with the most conservative default
each; every one is a one-line reversal, none is baked into the
evidence format.

| # | Decision | Default taken | Reversal |
|---|---|---|---|
| 1 | Event source | Agent-reported loads now, honestly labelled `reported`; `observed` reserved for a real host hook, never claimed without one | Host hook emits `observed`; old events keep their label |
| 2 | Default on/off | **Opt-in per population.** Bare `CaptureLog(path)` writes nothing; `SKILLSECO_CAPTURE=on` or explicit `enabled=True` enables; invoking the CLI is the opt-in; `=off` always wins. Auto-record protocol unchanged until completeness is proven | Flip the env default once capture-report shows value |
| 3 | Task text | Hash + length only; plaintext only on explicit `include_task_text=True` | Opt in per population; old events stay hash-only |
| 4 | Log location & retention | `capture-events.jsonl` beside the ledger, local only, no sync, no pruning (append-only evidence; size is trivial at current volume) | Add rotation/pruning when size or sync needs appear |
| 5 | Who grades | Agent self-grade labelled `capture-reported`, owner correction by appended `correction` event; no blind judge by default (that is the expensive path this loop exists to amortize) | Spot-check sampling on top; labels already distinguish graders |
| 6 | Version identity | Content hash of SKILL.md (`version_hash`), not declared semver (most skills declare none; hash catches silent drift) | Record semver alongside when present |

## Rollout and success measure

Next: wire `capture` into the auto-record protocol as opt-in (agent
emits `skill_loaded` when it reads a SKILL.md, outcome at task end;
`capture-sync` dry-run reviewed before `--apply`), run two weeks,
and measure with `capture-report`: full-chain rate against today's
denominator honesty, stalled-load count, correction rate,
divergence rate. P2 succeeds if completeness rises without the
owner feeling new friction; it fails if events are emitted but
nobody's decisions change, in which case the ledger was already
enough. Global credit (proven increment, C-vs-B retest 2026-12-21)
is what this loop feeds; contextual credit stays record-only.
