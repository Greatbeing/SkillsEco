<div align="center">

# SkillsEco

**Skills should self-organize, continuously evolve, and emerge — like an ecosystem.**

The selection loop for your agent skills: selection produces data,
evaluation turns data into credit, and credit drives the population to
self-organize — promote, quarantine, retire, breed. Evaluation
amortization (fulfillment ledger + quarantine lane + fulfillment
capture) is the mechanism that makes the loop cheap enough to keep
turning; the selector is the loop's entry point, not a standalone
product. Which skills you have, which ones actually help, and which
should retire, answered from records instead of repeated evaluation runs.

[![CI](https://github.com/Greatbeing/SkillsEco/actions/workflows/tests.yml/badge.svg)](https://github.com/Greatbeing/SkillsEco/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat&logo=python&logoColor=white)](https://pypi.org/project/skillseco/)
[![PyPI](https://img.shields.io/pypi/v/skillseco?style=flat)](https://pypi.org/project/skillseco/)
[![Downloads](https://img.shields.io/pypi/dm/skillseco?style=flat)](https://pypi.org/project/skillseco/)
[![Stars](https://img.shields.io/github/stars/Greatbeing/SkillsEco?style=flat)](https://github.com/Greatbeing/SkillsEco/stargazers)

**English** | [中文](README.zh-CN.md)

[PyPI package](https://pypi.org/project/skillseco/) · [Agent skill on skills.sh](https://www.skills.sh/greatbeing/skillseco/skillseco) · [Live site](https://greatbeing.github.io/SkillsEco/) · `pip install skillseco` · [Releases](https://github.com/Greatbeing/SkillsEco/releases)

</div>

> **Your 70 skills, graded.** One health check tells you what you actually
> have: duplicates competing for the same niche, skills that never trigger,
> compositions that earned their keep — and the ones the ledger says hurt.
> *(From the author's first ecosystem health report, 2026-12-18: 70 skills,
> 60 active, 0 duplicates, 13,590 chars if all stuffed into context at once.
> Your numbers will differ; that is the point of running it.)*

## Quick start (30 seconds)

Zero dependencies, Python 3.10+. Install from PyPI and run your first health check:

```bash
pip install skillseco
skillseco scan        # inventory your skills + niche overlaps
skillseco policy      # promote / demote / retire proposals (approval-gated)
```

Give your agent the wrapper skill too (skills.sh / Claude Code / Codex / OpenCode and other compatible hosts):

```bash
npx skills add Greatbeing/SkillsEco --skill skillseco
```

No permanent install? Run the CLI straight from PyPI or GitHub:

```bash
uvx --from skillseco skillseco scan
# or from the repository:
uvx --from git+https://github.com/Greatbeing/SkillsEco skillseco scan
```

(For development: git clone + pip install -e .)

Defaults scan `~/.claude/skills`, `~/.agents/skills`, `~/.codex/skills`
(and `~/workspace/custom-skills`); point `--roots` anywhere else.
The ledger lives at `~/.skillseco/ledger.jsonl`.

## Why

Agent users are accumulating skills, memories, and MCP tools with no
ecosystem management:

- **Context bloat.** Stuffing every skill description into context collapses
  selection accuracy (RAG-MCP measured tool-selection accuracy at 43.13%
  with a retrieved subset vs 13.62% with everything stuffed in).
  When everything gets in, nothing is selected.
- **Unmanaged skills.** Dozens installed — duplicated, conflicting, never
  triggered, silently rotting — with no inventory and no evidence of which
  ones work.
- **Ad-hoc composition.** Complex tasks need several skills composed, but
  selection, fulfillment accounting, and evolution have no closed loop.
- **Unauditable claims.** "Auto-composition" and "self-evolution" marketing
  with no fulfillment record to check against. Claiming a niche is not
  occupying it.

In one line: **selection without feedback is not the value — the loop
is.** Our own preregistered experiments (below) falsified
selector-as-product: native discovery matched or beat the selector on
single tasks, and evaluation consumed ~92% of experiment cost
(Exp 005). But the same experiments found the loop's first positive
signal: global ledger credit beat no-ledger selection (B−A = +0.521).
SkillsEco therefore sells the whole loop — selection → fulfillment →
credit → self-organization — with evaluation amortization (ledger +
quarantine + fulfillment capture) as the mechanism that keeps feedback
cheap, the selector as its auditable entry point, and negative
selection (`audit`: duplicates, stale skills, incomplete contracts)
as the veto side. Full assessment, including what remains unproven
and the falsification lines for the loop claim:
[docs/SELECTION_LOOP.md](docs/SELECTION_LOOP.md).

## Features

- **Population registry** (`scan`) — cross-host inventory of skill
  directories; duplicate and niche-overlap detection; contract-silent
  skills (missing/vague descriptions) called out instead of silently
  mis-ranked.
- **Selector** (`select`) — activation selection by task and context budget,
  with an exploration quota so unproven skills get trials without hijacking
  real tasks. Semantic ranking via any OpenAI-compatible embedding
  endpoint; the TF-IDF fallback is labelled degraded in every result and
  carries body-aware scoring (Exp 003) plus a cross-lingual zh<->en
  lexical repair (Exp 004), each switchable back to its baseline.
- **Fulfillment ledger** (`record`, `report`) — which composition ran, on
  what task, outcome `success` / `partial` / `failure` /
  `negative_transfer`, review burden, elapsed time. Gain/regression dual
  report; objective vector Q/T/C/L/R reported separately, never blended
  into a single score before weights are calibrated.
- **Evidence chain** — selection events are append-only
  with a unique `run_id`; recording an outcome links to its selection and
  rejects unknown, mismatched, or duplicate run_ids; a baseline must point
  at a recorded evaluation of the same task. Task success and measured gain
  stay distinct.
- **Selection-pressure policy** (`policy`) — promote / demote / retire
  proposals driven by the ledger, cold-start protection (skills with <3
  runs are never demoted or retired), and a **quarantine lane** for
  self-generated skills without ledger evidence: exploration trials only,
  graduation at ≥3 runs, ≥0.8 success, 0 regressions. Every action is a
  proposal behind an approval gate — nothing applies automatically.
- **Relationship network** (`network`) — seven edge layers (complement /
  niche / substitute / cross_ref / bridge / lineage / sequence), as JSON or
  a force-directed HTML page.
- **Speciation** (`breed`) — composition pairs whose ledger evidence earns
  breeding, plus an offspring scaffold carrying its lineage.
- **Negative selection** (`audit`) — name conflicts, niche duplicates,
  stale skills with no ledger evidence, and incomplete contracts, all as
  approval-gated proposals. The veto side is where selection earns.
- **Fulfillment capture** (`capture`, `capture-sync`, `capture-report`) —
  opt-in capture events close into ledger evaluations (dry-run by
  default, run_id must match a recorded selection, idempotent);
  completeness reporting names stalled loads with no outcome. This is
  the amortization mechanism: evaluation as a by-product of work.
- **Wrapper skill** (`skills/skillseco/SKILL.md`) — drop it into your agent's
  skills directory and the agent knows when to run a health check, select
  before a task, and record the outcome after.

## Usage

```bash
# Select a composition for a task (default budget: 32,000 chars of full SKILL.md activation)
skillseco select "deep research on social-media pain points" --task-type research

# Record what actually happened
skillseco record "that task" --composition deep-research \
  --outcome success --review-burden 2 --task-type research --elapsed-min 30

skillseco report     # gain/regression dual report
skillseco network --format html --out network.html
skillseco breed      # pairs whose evidence earns speciation
```

Real output, trimmed (3-skill demo population; your scan will be longer):

```json
$ skillseco policy
{
  "quarantine": { "quarantined": [], "graduated": [],
    "bar": { "min_runs": 3, "min_success_rate": 0.8, "max_regressions": 0 } },
  "actions": [
    { "action": "niche_overlap", "a": "alpha-research", "b": "beta-research",
      "similarity": 0.612,
      "reason": "near-duplicate trigger descriptions: merge or differentiate" }
  ],
  "approval_gate": "all actions are proposals; nothing is applied automatically"
}
```

And from the author's real population (2026-12-18 health report, reproducible
with `scan` / `report` / `policy` on that machine): 70 skills (60 active,
9 stopped, 1 meta), 70/70 contract-complete, 0 duplicates, ledger 28 records
(22 gain / 1 regression / 5 neutral). Full report:
[docs/reports/](docs/reports/).

Semantic selection is optional: set `SKILLSECO_EMBEDDING_BASE_URL`,
`SKILLSECO_EMBEDDING_API_KEY`, `SKILLSECO_EMBEDDING_MODEL` to any
OpenAI-compatible endpoint. Without one, TF-IDF runs and says so.

## How it works

A skill is solidified memory; memory is an unsolidified skill; context is
the working set a task activates from both. SkillsEco manages **activation
selection** — the layer outside skills (procedure), MCP (tools), and agents
(execution):

```
population ──scan──▶ registry (niches, overlaps, activation cost)
task ──select──▶ composition within budget (+ exploration quota)
execution ──record──▶ fulfillment ledger (append-only, run_id-linked)
ledger ──policy──▶ promote / demote / retire / quarantine proposals
proven composition ──breed──▶ offspring skill with lineage
```

Three designed rules, no designed outcomes: **contract matching,
fulfillment accounting, selection pressure.** Compositions and workflow
species emerge from the real task stream, not a static rule table — static
rules fail when the task distribution drifts. Three evolution rules govern
the population: variation is free, selection is accounted, breeding has a
threshold and retirement needs approval. See
[docs/PRINCIPLES.md](docs/PRINCIPLES.md) and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Evidence — including what falsified our own design

Negative results stay on the record. **Historical numbers below come from
the author's own controlled experiments; raw data and scripts for some are
not in this repository and third parties cannot reproduce them.** They are
the founding rationale, not benchmarks.

- **Falsified:** processing skills into "contract assets" adds no increment
  (pre-registered test: contract-processed 0.917 < progressive-disclosure
  1.000, heavier review burden). The increment is in selection and
  governance, not asset form. That line was stopped.
- **Verified in that test:** the skill increment is real under an
  equal-compute baseline (0.917 vs 0.667); raw dumping is harmful — the only
  negative-transfer event came from stuffing everything in.
- **Falsified, then fixed:** unconditional ledger credit scored −0.125/task
  vs no ledger (seed credit self-reinforcing). After seed discounting and
  expiry plus real-record accounting, a 10-task retest put ledger credit
  positive (B−A = +0.500/task) — but contextual credit did **not** beat
  global credit (C−B = −0.075/task). Simple global credit is kept; no
  contextual increment is claimed. Selection quality was judged, not
  execution outcomes; n=10.
- **Quarantine flood test (synthetic):** 60 self-generated skills hijacked
  3/10 tasks without quarantine, 0/10 with it. Synthetic evidence only; no
  general effect size claimed.
- **Body-aware retrieval (Exp 002/003, preregistered):** on a 507-skill
  public dataset, metadata-only hit@5 on body-only tasks was 0.025;
  combined metadata+body first-stage scoring reached 0.575 held-out.
  Reranking metadata candidates was falsified as the architecture.
- **Cross-lingual repair (Exp 004, preregistered):** in a mixed
  Chinese/English population, English tasks scored Chinese skills
  exactly 0 while English function words carried maximum IDF and
  selected any English skill. Stopword/stemming hygiene plus a frozen
  zh<->en concept dictionary raised held-out cross-lingual hit@5
  0.148 -> 0.852 (524 skills; author-constructed tasks, an upper
  bound), same-language controls undegraded.
- **Selector tuning falsified on holdout (Exp 007–012, preregistered):**
  five tuning rounds reached in-sample exposure 1.000, but on 40 new
  holdout tasks (golds disjoint from tuning, 92-skill population) the
  tuned selector scored 0.775 vs 0.750 pre-tuning and 0.750
  metadata-only — below the pre-registered 0.85 bar. Tuned defaults
  were reverted; the knobs remain opt-in. Recommendation is not the
  value; the veto side is (`skillseco audit`: duplicates, stale,
  incomplete contracts). See experiments/EXPERIMENT_012_RESULTS.md.
- **Selector value falsified (Exp 001/005/006/012, preregistered):**
  selection value was not demonstrated (Exp 001); native discovery read
  the gold skill 19/20 vs the selector's 14/20 and evaluation was ~92%
  of total cost (Exp 005); across population sizes 91/250/524 native
  exposure stayed ahead with no crossover, so the scale-insurance claim
  was withdrawn (Exp 006); tuned defaults then failed holdout
  (Exp 012, above). Positioning consequence, decided 2026-12-22 and
  corrected the same day: single-task selection is falsified, so the
  product is the selection → feedback → self-organization loop, with
  evaluation amortization as its mechanism — not evaluation
  amortization alone, and not the selector alone. See
  docs/SELECTION_LOOP.md.
- **Credit density simulated (Exp 013, synthetic, preregistered):**
  with noisy-but-informative synthetic fulfillment history, ledger
  credit moves 5.9% of picks at N=200 and adds +0.013 exposure
  (95% CI excludes 0) — but the gain saturates by N≈25 and does not
  grow to 400. The loop's selection leg is real, small, and flat;
  the live ≥200-entry test remains the verdict.
  See experiments/EXPERIMENT_013_RESULTS.md.
- **English refusal repaired (Exp 014, preregistered):** EN off-topic
  refusal was 0.50 vs ZH 1.00 (generic vocabulary clearing the floor).
  An idf-weighted query-coverage gate for Latin queries
  (`latin_min_coverage=0.35`, new default) raised fresh-set EN refusal
  to 0.95 at a cost of one holdout task. The veto now works in both
  languages. See experiments/EXPERIMENT_014_RESULTS.md.
- **Unverified:** whether external users will report fulfillment signals.
  That is the project's life-or-death line (45 days from 2026-12-18), with
  abandonment signals pre-registered in [docs/EVOLUTION.md](docs/EVOLUTION.md).

## Status

v0.2.2 — the minimal loop runs end to end:
registry, selector, ledger, policy, audit, capture/capture-sync/
capture-report, network, breed, quarantine, CLI,
159 tests, CI on ubuntu + windows × Python 3.10–3.13.

**Not yet implemented** — and not claimed anywhere: memory population,
in-host sensors (capture is opt-in and agent-reported, labelled as
such; no causal proof), automatic policy application. Known limits: overlap/network computation is O(n²)
pure Python (hundreds of skills can take tens of seconds); selection
quality depends on description quality. Field blind spots from five months
of real use (host-loader visibility, cross-root content drift, the host's
60-char description clip, usage-record import, `.archive` exclusion) are
listed in [the field case](docs/reports/田野案例-技能生态管理五个月-20261221.md).

## Documentation

- [Vision and product boundaries](docs/VISION.md)
- [Engineering principles](docs/PRINCIPLES.md) ([中文](docs/PRINCIPLES.zh-CN.md))
- [Architecture](docs/ARCHITECTURE.md)
- [Evolution mechanisms and falsifiable experiments](docs/EVOLUTION.md)
- [Auto-record protocol](docs/AUTO_RECORD.md) ([中文](docs/AUTO_RECORD.zh-CN.md))
- [Positioning and strategy](docs/POSITIONING.md)
- [Development as validation](docs/DEVELOPMENT_AS_VALIDATION.md)
- [Reports: health check, relationship network, speciation, quarantine](docs/reports/)
- [Field case: five months of skill-ecosystem-management (external field record, 2026-12-21)](docs/reports/田野案例-技能生态管理五个月-20261221.md)

## Sister projects

- [compute-recycling](https://github.com/Greatbeing/compute-recycling) —
  sourcing, extraction, verification, and recycling-rate measurement for
  skill and code assets. Recycling governs what comes in; SkillsEco
  governs the ecosystem.
- AI-Knowledge-Bank — intelligence reuse and asset sedimentation.

## Contributing

Issues and pull requests are welcome. Two house rules, because this
project's reason to exist is auditability:

1. **Claims need records.** A feature or effect number in docs must trace
   to a test, a ledger record, or an experiment report in `docs/reports/`;
   negative results are kept, not deleted.
2. **Proposals stay proposals.** Nothing that retires, demotes, or rewrites
   a user's skills may bypass the approval gate.

Run the tests before submitting: `PYTHONPATH=src python -m unittest discover -s tests`. If you use SkillsEco on your own population, the most
valuable contribution is a fulfillment signal: open an issue saying what
the health check found and whether the ledger's judgment matched reality.

## License

MIT — see [LICENSE](LICENSE).
