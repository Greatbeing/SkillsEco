<div align="center">

<img src="https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/site/favicon.svg" width="72" height="72" alt="SkillsEco">

# SkillsEco

**Your skills should form an ecosystem — self-organizing, continuously evolving, and emergent.**

Every skill occupies a niche. Duplicates compete for the same niche, compositions cover
complementary niches, proven pairs speciate into new skills, and stale skills retire.
SkillsEco installs the three things an ecosystem needs and a folder of skills lacks:
**contracts, accounting, and selection pressure.**

[![tests](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/tests.svg)](https://github.com/Greatbeing/SkillsEco/actions/workflows/tests.yml)
[![PyPI](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/pypi.svg)](https://pypi.org/project/skillseco/)
[![downloads](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/downloads.svg)](https://pypistats.org/packages/skillseco)
[![Python](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/python.svg)](https://pypi.org/project/skillseco/)
[![License](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/license.svg)](LICENSE)

**English** | [中文](README.zh-CN.md)

[Quick start](#quick-start) · [Why](#why-an-ecosystem) · [How it works](#how-it-works) · [Evidence](#evidence) · [Docs](docs/) · [Live site](https://greatbeing.github.io/SkillsEco/)

</div>

---

## Quick start

Zero runtime dependencies. Python 3.10+. Local files only — nothing leaves your machine.

```bash
pip install skillseco
skillseco checkup     # one read-only health report on your whole skill population
skillseco scan        # inventory, niches, overlaps, activation cost
skillseco policy      # promote / demote / retire proposals — approval-gated, never auto-applied
```

No install? Run it ephemerally:

```bash
uvx --from skillseco skillseco checkup
```

Other channels: [container image](https://github.com/Greatbeing/SkillsEco/pkgs/container/skillseco) ·
[agent skill on skills.sh](https://www.skills.sh/greatbeing/skillseco/skillseco) (`npx skills add Greatbeing/SkillsEco --skill skillseco`) ·
[releases](https://github.com/Greatbeing/SkillsEco/releases)

Defaults scan `~/.claude/skills`, `~/.agents/skills`, `~/.codex/skills` (and
`~/workspace/custom-skills`); point `--roots` anywhere else. The ledger lives at
`~/.skillseco/ledger.jsonl`.

## Why an ecosystem

Agent users are accumulating skills the way early codebases accumulated files: dozens
installed, duplicated, conflicting, never triggered, silently rotting — and no evidence
of which ones actually help. Stuffing every description into context collapses selection
accuracy (RAG-MCP measured tool-selection accuracy at 43.13% with a retrieved subset vs
13.62% with everything stuffed in). When everything gets in, nothing is selected.

A folder can only grow. An ecosystem can adapt — but only if three mechanisms exist:

| Mechanism | In nature | In SkillsEco |
|:---|:---|:---|
| **Contracts** | A niche is defined by what an organism needs and provides | Each skill declares its trigger, boundary, and cost; contract-silent skills are called out, not silently mis-ranked |
| **Accounting** | Fitness is measured by outcomes, not claims | An append-only fulfillment ledger records which composition ran, on what task, and what happened — gain and regression, side by side |
| **Selection pressure** | The environment promotes, demotes, and retires | Ledger credit drives promote / demote / retire / quarantine proposals; proven compositions breed offspring with lineage |

That sentence — *skills should form an ecosystem: self-organizing, continuously
evolving, emergent* — is the whole design. Each word carries a mechanism:

- **Ecosystem, not inventory.** A skill's value is not a property of the skill; it is a
  relation between the skill, its niche, its neighbours, and the environment — your task
  stream, model, host, and budget. The same skill can be essential in one population and
  toxic in another. So SkillsEco manages relations: who overlaps whom, who complements
  whom, who depends on whom, and which niches are empty.
- **Self-organizing, not centrally planned.** No curator decides the final structure.
  Order comes from local rules applied repeatedly — contract matching, fulfillment
  accounting, selection pressure — the way credit tiers, a cold layer, and a hub index
  form out of the ledger rather than out of someone's taxonomy. Design the rules;
  do not pre-design the outcomes.
- **Continuously evolving, not optimized once.** Variation enters constantly (new
  skills, new versions, bred offspring), selection is accounted on every task, and
  inheritance carries lineage and credit across generations. When the environment
  drifts — new model, new task mix — yesterday's fitness expires, and the population
  re-adapts instead of silently rotting. Evolution is a time dimension, not a release.
- **Emergent, not assembled.** A workflow species — a composition that reliably solves a
  class of tasks — is a property of the system, present in no single skill and not
  predictable from the parts. Combinations are non-linear: they complement, conflict,
  and negatively transfer. Emergence is therefore a claim to be measured, with
  pre-registered indicators and falsification lines, not a metaphor to hide behind.

> **Selection without feedback is not the value — the loop is.**
> A single pick is noise. Selection pressure accumulated across tasks is adaptation.

Three designed rules, no designed outcomes: **variation is free** (new skills may enter),
**selection is accounted** (every activation and outcome is recorded), **breeding has a
threshold and retirement needs approval** (nothing is deleted behind your back).
Compositions and workflow species emerge from your real task stream, not a static rule
table — static rules fail when the task distribution drifts.

## How it works

```text
population   ──scan────▶  registry · niches, overlaps, activation cost
task         ──select──▶  composition within budget + exploration quota
execution    ──record──▶  fulfillment ledger · append-only, run_id-linked
ledger       ──policy──▶  promote / demote / retire / quarantine proposals
proven pair  ──breed───▶  offspring skill carrying its lineage
```

A skill is solidified memory; memory is an unsolidified skill; context is the working set
a task activates from both. SkillsEco manages **activation selection** — the layer outside
skills (procedure), MCP (tools), and agents (execution) — and closes the loop from
selection through fulfillment back to population structure.

```bash
# Select a composition for a task (default budget: 32,000 chars of activation)
skillseco select "deep research on social-media pain points" --task-type research

# Record what actually happened
skillseco record "that task" --composition deep-research \
  --outcome success --review-burden 2 --task-type research --elapsed-min 30

skillseco report     # gain / regression dual report
skillseco audit      # the veto side: duplicates, stale skills, broken contracts
skillseco breed      # pairs whose ledger evidence earns speciation
```

## What you get

**See your population**

- `checkup` — one read-only health report: seven-dimension score (contract / duplicates /
  staleness / credit / niche coverage / toxicity / evidence supply), issue list, top-3 fixes.
- `scan` / `doctor` — cross-host inventory; duplicate bundles compared across manifests,
  scripts, and assets; niche overlaps and content drift named, not guessed.
- `network` — the relationship graph: complement / niche / substitute / cross-ref / bridge /
  lineage / sequence edges, as JSON or an interactive HTML page.
- `gap` — evidence-grounded missing-skill report: references pointing at absent skills,
  missing workflow steps, empty-selection demand from the ledger. Nothing is auto-installed.

**Close the loop**

- `select` — activation selection by task and context budget, with an exploration quota so
  unproven skills get trials without hijacking real tasks. Semantic ranking via any
  OpenAI-compatible embedding endpoint; the TF-IDF fallback labels itself degraded.
- `record` / `capture` — fulfillment accounting. Selection and outcome are linked by
  `run_id`; unknown, mismatched, or duplicate records are rejected. Capture is opt-in and
  dry-run by default, so evaluation becomes a by-product of work instead of a separate bill.
- `trace` / `hook` — inspect observed host events without treating a file load as an
  invocation, or a successful task as measured contribution.
- `bench` — paired checks against trusted skill scripts, so a repair that breaks an
  existing case is caught even when the aggregate pass rate hides it.

**Govern and evolve**

- `policy` / `audit` — selection-pressure proposals: promote, demote, retire, merge
  duplicates, fix contracts. Cold-start protection: skills with fewer than 3 runs are
  never demoted or retired. **Every action is a proposal behind an approval gate.**
- Quarantine lane — self-generated skills without ledger evidence get exploration trials
  only; graduation at ≥3 runs, ≥0.8 success, 0 regressions. In a synthetic flood test,
  60 self-generated skills hijacked 3/10 tasks without quarantine, 0/10 with it.
- `organize` / `recall` / `hub` — credit tiers, a reversible toxicity cold layer
  (demote ≠ delete), and a two-level hub index so population growth does not grow the
  resident description. `organize` defaults to shadow.
- `breed` — composition pairs whose ledger evidence earns speciation, plus an offspring
  scaffold carrying its lineage.
- Wrapper skill (`skills/skillseco/SKILL.md`) — drop it into your agent's skills directory
  and the agent knows when to check health, select before a task, and record after.

## Evidence

This project runs on its own medicine: pre-registered experiments, negative results kept
on the record. The headline findings, including the ones that falsified our own design:

| Claim tested | Result | Consequence |
|:---|:---|:---|
| A selector beats native discovery on single tasks | **Falsified** — native read the gold skill 19/20 vs selector 14/20 (Exp 005); no crossover at population 91/250/524 (Exp 006) | The selector is the loop's entry point, not the product; we do not claim better recommendations |
| Tuning the selector harder fixes it | **Falsified** — in-sample exposure 1.000 fell to 0.775 on holdout, below the 0.85 bar (Exp 012) | Tuned defaults reverted; knobs stay opt-in |
| Ledger credit improves later selection | **First positive signal** — global credit beat no-ledger selection (B−A = +0.521, n=12, judged selection quality) | Global credit kept; contextual credit showed no increment twice and was closed |
| Evaluation is cheap | **Falsified** — evaluation was ~92% of experiment cost (Exp 005) | Capture makes evaluation a by-product of work; amortization is the mechanism |
| Auto-applying governance proposals is safe | **Falsified** — auto retire/demote scored −0.126 vs credit-only; ~23 of 92 skills culled per replicate (Exp 017) | **The approval gate is load-bearing.** Proposals stay proposals |
| Toxicity cold layer works | **Direction right, bar not met** — precision 1.0, zero clean-regime harm, utility +0.0206 vs +0.025 bar (Exp 018/019) | Structure value recorded as zero until evidence supply grows |

Full record — methods, raw numbers, falsification lines, and what remains unverified —
in [docs/SELECTION_LOOP.md](docs/SELECTION_LOOP.md) and [experiments/](experiments/).
Historical numbers come from the author's controlled experiments; they are the founding
rationale, not benchmarks. The open question is whether external users will report
fulfillment signals — that is the project's life-or-death line, with abandonment signals
pre-registered in [docs/EVOLUTION.md](docs/EVOLUTION.md).

## Status

- **v0.3.3 shipped** — gap reports now carry evidence-coverage denominators and a verdict; a zero-gap result states what was not covered instead of reading as no gaps exist. v0.3.2 — the loop runs end to end: registry, selector, ledger, policy, audit,
  capture, quarantine, organize, hub, gap, network, breed, checkup, doctor, trace, bench.
  240 tests, CI on Ubuntu + Windows × Python 3.10–3.13.
- **Not claimed** — memory population, in-host sensors (capture is opt-in and
  agent-reported, labelled as such), automatic policy application, emergent intelligence.
  The ecosystem is the design; emergence must earn its evidence.
- **Known limits** — overlap/network computation is O(n²) pure Python (seconds for
  hundreds of skills); selection quality depends on description quality.

## Documentation

- **Foundation** — [Vision](docs/VISION.md) · [Positioning](docs/POSITIONING.md) · [Principles](docs/PRINCIPLES.md) ([中文](docs/PRINCIPLES.zh-CN.md))
- **Design** — [Architecture](docs/ARCHITECTURE.md) · [Evolution mechanisms](docs/EVOLUTION.md) · [Selection loop](docs/SELECTION_LOOP.md)
- **Guides** — [Evidence & host adapter](docs/EVIDENCE.md) · [Governance gates](docs/ORGANIZE.md) · [Auto-record protocol](docs/AUTO_RECORD.md) ([中文](docs/AUTO_RECORD.zh-CN.md)) · [Distribution](docs/DISTRIBUTION.md)
- **Field record** — [Five months of skill-ecosystem management](docs/reports/田野案例-技能生态管理五个月-20261221.md) · [Health reports](docs/reports/)

## Sister projects

- [compute-recycling](https://github.com/Greatbeing/compute-recycling) — sourcing,
  extraction, verification, and recycling-rate measurement for skill and code assets.
  Recycling governs what comes in; SkillsEco governs the ecosystem.
- AI-Knowledge-Bank — intelligence reuse and asset sedimentation.

## Contributing

Issues and pull requests are welcome. Two house rules, because this project's reason to
exist is auditability:

1. **Claims need records.** A feature or effect number in docs must trace to a test, a
   ledger record, or an experiment report; negative results are kept, not deleted.
2. **Proposals stay proposals.** Nothing that retires, demotes, or rewrites a user's
   skills may bypass the approval gate.

Run the tests before submitting: `PYTHONPATH=src python -m unittest discover -s tests`.
If you use SkillsEco on your own population, the most valuable contribution is a
fulfillment signal: open an issue saying what the health check found and whether the
ledger's judgment matched reality.

## License

MIT — see [LICENSE](LICENSE).
