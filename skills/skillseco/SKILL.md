---
name: skillseco
description: >-
  Manage a population of agent skills as an ecosystem: inventory and health-check
  installed skills, select a skill composition for a task within a context
  budget, record fulfillment outcomes in an auditable ledger, and get
  promote/demote/retire proposals. Use when the user asks which skills to use,
  whether their skills overlap or are rotting, to audit/clean up a skills
  directory, to record whether a skill helped or hurt, or mentions SkillsEco,
  skill ecosystem, skill ledger, skill selection, or skill health check
  （技能体检 / 技能账本 / 技能选择 / 技能生态）.
---

# SkillsEco — skill ecosystem management

SkillsEco is a zero-dependency Python CLI that treats a user's installed
skills as a population: every skill has a niche, duplication is niche-overlap
competition, retirement is niche loss, and a proven composition solidified
into a workflow is speciation. This skill teaches you when and how to drive
the `skillseco` CLI; it does not replace the skills it manages.

## When to use

- The user has many installed skills and asks which ones overlap, conflict,
  never trigger, or should be retired → `scan` + `policy`.
- A task could be served by several skills and the choice should be
  evidence-based and budget-aware → `select` before starting.
- A task finished and the user (or an auto-record protocol) wants the outcome
  on the record: which composition ran, did it help or hurt → `record`.
- The user asks "which of my skills actually work?" → `report` (gain/regression
  dual report), never answer from memory alone if a ledger exists.
- The user asks about skill relationships, duplicates, or composition
  candidates → `network` / `breed`.

## When NOT to use

- The user already named the exact skill to run — run it; selection is for
  open choices, not for overriding instructions.
- One-off tasks in an environment with no skill population (nothing to scan).
- As a substitute for reading a skill's own instructions. SkillsEco selects
  and accounts; the selected skill still governs execution.
- To auto-apply retirements or promotions. `policy` output is proposals
  behind an approval gate; never delete or disable a skill on its say-so
  without the user's explicit approval.

## Install

Requires Python ≥ 3.10, zero runtime dependencies. Not yet on PyPI — install
from a clone:

```bash
# one-shot, nothing installed permanently:
uvx --from git+https://github.com/Greatbeing/SkillsEco skillseco scan
# or keep it:
pipx install git+https://github.com/Greatbeing/SkillsEco
skillseco --help
```

If `skillseco` is not on PATH, run it as `python -m skillseco.cli` from the
clone with `PYTHONPATH=src`, or ask the user where their clone lives. Do not
invent an install path or a PyPI package name.

## Commands (verified against the CLI)

Global options come **before** the subcommand:
`--config`, `--roots`, `--overlay`, `--stopped`, `--meta`, `--ledger`.
Defaults: roots `~/.claude/skills`, `~/.agents/skills`, `~/.codex/skills`,
`~/workspace/custom-skills`; config `~/.skillseco/config.json` if present;
ledger `~/.skillseco/ledger.jsonl`.

```bash
# 1. Inventory: population registry + niche overlaps (JSON)
skillseco scan
skillseco --roots ~/.claude/skills scan          # restrict to one root

# 2. Select a composition for a task, within a context budget
skillseco select "deep research on social-media pain points" --task-type research
#    options: --budget-chars 32000 (default), --exploration-rate 0.1, --no-record,
#             --seed N, --task-type <research|build|review|write|visual|ops>,
#             --host-model <name>

# 3. Record the fulfillment outcome after the task
skillseco record "that task" --composition deep-research \
  --outcome success --review-burden 2 --task-type research --elapsed-min 30
#    --outcome is required: success | partial | failure | negative_transfer
#    --composition is required: comma-separated skill names actually used
#    --run-id <id from select> links the outcome to its selection event
#    (unknown/mismatched/duplicate run_ids are rejected);
#    --baseline-run-id <id> points at a recorded same-task evaluation

# 4. Gain/regression dual report from the ledger
skillseco report

# 5. Selection-pressure proposals: promote / demote / retire + quarantine queue
skillseco policy        # proposals only — approval-gated, nothing auto-applies

# 6. Relationship network (complement/niche/substitute/cross_ref/bridge/…)
skillseco network                          # JSON
skillseco network --format html --out network.html

# 7. Speciation: pairs whose ledger evidence earns breeding, or scaffold one
skillseco breed
skillseco breed --parents a,b --name offspring
```

Semantic selection uses any OpenAI-compatible embedding endpoint via
`SKILLSECO_EMBEDDING_BASE_URL` / `_API_KEY` / `_MODEL`. Without one, a TF-IDF
fallback runs and results are labelled degraded — say so when reporting
selection quality; do not present TF-IDF ranking as semantic ranking.

## Workflow contract

1. **Select before, record after.** If you used `select` to choose a
   composition, record the real outcome with `record` when the task ends —
   including `failure` and `negative_transfer`. A ledger with only successes
   is marketing, not evidence.
2. **Record what actually ran**, not what was suggested. If the user overrode
   the selection, record the composition that executed and note the override
   with `--note`.
3. **Report numbers with their sample size.** Ledger credit from a handful of
   records is a hint, not a verdict. Cold-start protection exists for a
   reason: skills with <3 runs are never demoted or retired by `policy`.
4. **Proposals need approval.** Present `policy` actions (promote / demote /
   retire / quarantine) to the user; apply nothing silently.
5. **Self-generated skills go through quarantine.** New skills written by an
   agent without ledger evidence belong in the quarantine lane (exploration
   trials only) until they earn graduation (≥3 runs, ≥0.8 success,
   0 regressions). Do not let an unproven self-generated skill become the
   primary pick for a real task.

## Honest limitations

- Early project (v0.2 line): small user base, no external fulfillment
  signals yet. Treat its recommendations as auditable suggestions, not
  ground truth.
- No in-host sensors: SkillsEco cannot observe task execution by itself.
  Outcomes enter the ledger only when a user or host integration records
  them; unrecorded work is invisible to it.
- Memory population management, conflict detection, and automatic policy
  application are **not implemented**. Do not claim them.
- Selection quality depends on skill descriptions. Skills with missing or
  vague descriptions are contract-silent and rank poorly; `scan` reports
  them — fix the description (or supply an `--overlay`) rather than trusting
  the ranking.
- Performance is O(n²) pure Python in overlap/network computation; very
  large populations (hundreds of skills) can take tens of seconds.
- Historical experiment numbers in the project README come from the
  author's own controlled tests; raw data for some is not in the repo and
  third parties cannot reproduce them. Cite them as such, never as
  benchmarks.
