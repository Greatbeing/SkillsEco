<div align="center">

<img src="https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/site/favicon.svg" width="64" height="64" alt="SkillsEco">

# SkillsEco

**Which skill ran? What changed? Did the fix hold?**

Inspect duplicate skill bundles, trace host events, and catch regressions that a single pass rate hides.<br>
Local files, Python 3.10+, zero runtime dependencies.

[![tests](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/tests.svg)](https://github.com/Greatbeing/SkillsEco/actions/workflows/tests.yml)
[![PyPI](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/pypi.svg)](https://pypi.org/project/skillseco/)
[![downloads](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/downloads.svg)](https://pypistats.org/packages/skillseco)
[![Python](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/python.svg)](https://pypi.org/project/skillseco/)
[![License](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/license.svg)](LICENSE)

**English** | [中文](README.zh-CN.md)

[Install](#install) · [Quick start](#quick-start) · [Live site](https://greatbeing.github.io/SkillsEco/) · [Docs](docs/)<br>
[PyPI package](https://pypi.org/project/skillseco/) · [Agent skill on skills.sh](https://www.skills.sh/greatbeing/skillseco/skillseco) · [Container image](https://github.com/Greatbeing/SkillsEco/pkgs/container/skillseco) · [Releases](https://github.com/Greatbeing/SkillsEco/releases)

</div>

## Two versions. Both pass 2/3. One breaks an existing case.

| Offline fixture | Original | Candidate | Repair |
|:---|:---:|:---:|:---:|
| Strip surrounding spaces | pass | **fail** | pass |
| Lowercase ASCII | pass | pass | pass |
| Fold `Straße` → `strasse` | fail | pass | pass |

**0.3.1** — install from PyPI or run without a persistent install:

```bash
pip install skillseco==0.3.1
skillseco doctor --demo --html review.html
skillseco doctor
skillseco trace
```

The demo runs real Python scripts on synthetic inputs in temporary folders. Open `review.html` offline: both manifests are identical, and the changed script is the cause in this fixed example. `doctor` examines local files; `trace` is empty until events arrive.

> **Boundaries.** `organize` defaults to shadow. `bench` runs local scripts in temporary directories, not a sandbox — only run trusted scripts. The `hook` adapter has synthetic event tests, not a production-host certification.
>
> [Host adapter, paired CI checks and repair verification](docs/EVIDENCE.md) · [Governance gates](docs/ORGANIZE.md)

## Install

| Channel | Command |
|:---|:---|
| **PyPI** | `pip install skillseco` |
| **Ephemeral** | `uvx --from skillseco skillseco scan` |
| **Container** | `docker run --rm ghcr.io/greatbeing/skillseco:0.3.1 doctor --demo` |
| **Agent skill** | `npx skills add Greatbeing/SkillsEco --skill skillseco` |

Run the CLI straight from GitHub without installing:

```bash
uvx --from git+https://github.com/Greatbeing/SkillsEco skillseco scan
```

For development: `git clone` the repository and run `pip install -e .`.

## Quick start

Zero dependencies, Python 3.10+. Install from PyPI and run your first health check:

```bash
pip install skillseco
skillseco scan        # inventory your skills + niche overlaps
skillseco policy      # promote / demote / retire proposals (approval-gated)
```

Defaults scan `~/.claude/skills`, `~/.agents/skills`, `~/.codex/skills` (and `~/workspace/custom-skills`); point `--roots` anywhere else. The ledger lives at `~/.skillseco/ledger.jsonl`.

## Why

Agent users are accumulating skills, memories, and MCP tools with no ecosystem management:

- **Context bloat.** Stuffing every skill description into context collapses selection accuracy (RAG-MCP measured tool-selection accuracy at 43.13% with a retrieved subset vs 13.62% with everything stuffed in). When everything gets in, nothing is selected.
- **Unmanaged skills.** Dozens installed — duplicated, conflicting, never triggered, silently rotting — with no inventory and no evidence of which ones work.
- **Ad-hoc composition.** Complex tasks need several skills composed, but selection, fulfillment accounting, and evolution have no closed loop.
- **Unauditable claims.** "Auto-composition" and "self-evolution" marketing with no fulfillment record to check against. Claiming a niche is not occupying it.

> **Selection without feedback is not the value — the loop is.**

Our own preregistered experiments (below) falsified selector-as-product: native discovery matched or beat the selector on single tasks, and evaluation consumed ~92% of experiment cost (Exp 005). But the same experiments found the loop's first positive signal: global ledger credit beat no-ledger selection (B−A = +0.521).

SkillsEco therefore builds the whole loop — selection → fulfillment → credit → self-organization — with evaluation amortization (ledger + quarantine + fulfillment capture) as the mechanism that keeps feedback cheap, the selector as its auditable entry point, and negative selection (`audit`: duplicates, stale skills, incomplete contracts) as the veto side. Full assessment, including what remains unproven and the falsification lines for the loop claim: [docs/SELECTION_LOOP.md](docs/SELECTION_LOOP.md).

## The loop

A skill is solidified memory; memory is an unsolidified skill; context is the working set a task activates from both. SkillsEco manages **activation selection** — the layer outside skills (procedure), MCP (tools), and agents (execution):

```text
population          ──scan──▶    registry · niches, overlaps, activation cost
task                ──select──▶  composition within budget + exploration quota
execution           ──record──▶  fulfillment ledger · append-only, run_id-linked
ledger              ──policy──▶  promote / demote / retire / quarantine proposals
proven composition  ──breed───▶  offspring skill with lineage
```

Three designed rules, no designed outcomes: **contract matching, fulfillment accounting, selection pressure.** Compositions and workflow species emerge from the real task stream, not a static rule table — static rules fail when the task distribution drifts. Three evolution rules govern the population: variation is free, selection is accounted, breeding has a threshold and retirement needs approval. See [docs/PRINCIPLES.md](docs/PRINCIPLES.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Features

### Inspect and verify

- **`doctor`** — read-only inventory compares same-name skill bundles across manifests, scripts, references and assets. Distinguishes aliases, redirect stubs, router indexes, identical copies, CRLF-only changes, manifest changes, resource-only changes and unreadable entries; redirect stubs and router indexes are layout pointers and stay out of the review count. Local paths stay out of JSON unless `--paths` is passed.
- **`trace` · `hook`** — inspect observed host events, reported outcomes and corrections without treating a file load as an invocation or a successful task as measured contribution. The opt-in Claude Code `PostToolUse` adapter records `Read` and `Skill` calls without storing prompts, raw paths, arguments or tool results; the same hook endpoint also accepts normalized host events (`event_type`, `run_id`, `source`, `skill`, `payload`) from any adapter. Capture duplicate checks use a verified run_id sidecar index (JSONL remains the source of truth).
- **`bench`** — run paired checks against trusted, self-contained Python skill scripts. A single aggregate pass rate can hide a regression; `--previous` verifies the baseline, suite and runner context before accepting a repair. Opt-in `--cache` reuses per-revision case statuses when the skill bundle, suite and runner context are identical (disabled with `--record`; cached rows are marked `cached: true`).

### Select and account

- **Population registry** (`scan`) — cross-host inventory of skill directories; duplicate and niche-overlap detection; contract-silent skills (missing/vague descriptions) called out instead of silently mis-ranked. Records content `sha256`/`mtime` (cross-root content drift, with forwarding stubs classified rather than counted as drift), flags strict-YAML escape suspects, supports `--ignore` path globs, `--prompt-clip` for the description prefix a host index shows, `--host-snapshot` loader visibility, and records declared `platforms`/`loadable_on_host` without silently dropping skills. CLI scans reuse a persistent snapshot keyed by scanned-directory and file stat identity, invalidated by content or directory changes.
- **Selector** (`select`) — activation selection by task and context budget, with an exploration quota so unproven skills get trials without hijacking real tasks. Semantic ranking via any OpenAI-compatible embedding endpoint; the TF-IDF fallback is labelled degraded in every result and carries body-aware scoring (Exp 003) plus a cross-lingual zh↔en lexical repair (Exp 004), each switchable back to its baseline. Embedding vectors are cached in a float64 binary store (legacy JSON caches migrate automatically) and dense pair similarities are cached by active-population fingerprint.
- **Usage seed import** (`import-usage`) — import a host usage record (e.g. Hermes `.usage.json`) as idempotent, half-weight **seed** records for cold-start ranking. Usage is never treated as measured outcome and never counts toward policy/quarantine/breed thresholds.
- **Fulfillment ledger** (`record`, `report`) — which composition ran, on what task, outcome `success` / `partial` / `failure` / `negative_transfer`, review burden, elapsed time. Gain/regression dual report; objective vector Q/T/C/L/R reported separately, never blended into a single score before weights are calibrated.
- **Evidence chain** — selection events are append-only with a unique `run_id`; recording an outcome links to its selection and rejects unknown, mismatched, or duplicate run_ids; a baseline must point at a recorded evaluation of the same task. Task success and measured gain stay distinct.

### Govern and evolve

- **Selection-pressure policy** (`policy`) — promote / demote / retire proposals driven by the ledger, cold-start protection (skills with fewer than 3 runs are never demoted or retired), and a **quarantine lane** for self-generated skills without ledger evidence: exploration trials only, graduation at ≥3 runs, ≥0.8 success, 0 regressions. Every action is a proposal behind an approval gate — nothing applies automatically.
- **Negative selection** (`audit`) — name conflicts, niche duplicates, stale skills with no ledger evidence, and incomplete contracts, all as approval-gated proposals. The veto side is where selection earns.
- **Fulfillment capture** (`capture`, `capture-sync`, `capture-report`) — opt-in capture events close into ledger evaluations (dry-run by default, run_id must match a recorded selection, idempotent); completeness reporting names stalled loads with no outcome. Opt-in `--auto-baseline` on `record`/`capture`/`capture-sync` links the latest same-task non-seed evaluation as a recorded baseline and marks it `baseline_inferred` — no baseline is ever fabricated. This is the amortization mechanism: evaluation as a by-product of work.
- **Gap discovery** (`gap`) — read-only, evidence-grounded missing-skill report: boundary references pointing at absent/inactive skills, missing workflow-sequence steps, missing lineage parents, host usage of absent/inactive skills (`--usage`), and empty-selection demand from the ledger. Every gap carries evidence, severity and a suggested query/acceptance check; nothing is installed or generated automatically (see [docs/GAP.md](docs/GAP.md)).
- **Self-organization** (`organize`, `recall`, `hub`) — credit tiers, audit proposals, toxicity cold layer and hub render. `organize` defaults to shadow; `--apply` requires the 30-day L1 review gate with dated, deduplicated, policy-scoped verdicts. `hub --tree-dir DIR` writes a two-level index: a bounded ≤1024-byte root description listing shard labels plus per-shard files that together contain every indexed skill exactly once, so population growth does not grow the resident description.
- **Relationship network** (`network`) — seven edge layers (complement / niche / substitute / cross_ref / bridge / lineage / sequence), as JSON or a force-directed HTML page using a Barnes-Hut quadtree (O(n log n) per frame) instead of all-pairs repulsion.
- **Speciation** (`breed`) — composition pairs whose ledger evidence earns breeding, plus an offspring scaffold carrying its lineage.
- **Wrapper skill** (`skills/skillseco/SKILL.md`) — drop it into your agent's skills directory and the agent knows when to run a health check, select before a task, and record the outcome after.
- **Population checkup** (`checkup`) — one read-only health report: seven-dimension score (contract / duplicates / staleness / credit / niche coverage / toxicity / evidence supply), issue list, top-3 fixes. Toxicity is capped while the detector is unarmed, so "no suspects" never reads as "clean". See `docs/CHECKUP.md`.

## Usage

```bash
# Select a composition for a task (default budget: 32,000 chars of full SKILL.md activation)
skillseco select "deep research on social-media pain points" --task-type research

# Record what actually happened
skillseco record "that task" --composition deep-research \
  --outcome success --review-burden 2 --task-type research --elapsed-min 30

skillseco report     # gain/regression dual report
skillseco import-usage ~/AppData/Local/hermes/skills/.usage.json --dry-run  # seed-only cold start
skillseco gap --usage ~/AppData/Local/hermes/skills/.usage.json --format md  # read-only missing-skill gaps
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

From the author's real population (2026-12-18 health report, reproducible with `scan` / `report` / `policy` on that machine):

| Snapshot | Value |
|:---|:---|
| Skills | 70 — 60 active · 9 stopped · 1 meta |
| Contract-complete | 70 / 70 |
| Duplicates | 0 |
| Ledger | 28 records — 22 gain · 1 regression · 5 neutral |

Full report: [docs/reports/](docs/reports/).

Semantic selection is optional: set `SKILLSECO_EMBEDDING_BASE_URL`, `SKILLSECO_EMBEDDING_API_KEY`, `SKILLSECO_EMBEDDING_MODEL` to any OpenAI-compatible endpoint. Without one, TF-IDF runs and says so.

## Evidence — including what falsified our own design

> Negative results stay on the record. **Historical numbers below come from the author's own controlled experiments; raw data and scripts for some are not in this repository and third parties cannot reproduce them.** They are the founding rationale, not benchmarks.

- **Falsified:** processing skills into "contract assets" adds no increment (pre-registered test: contract-processed 0.917 < progressive-disclosure 1.000, heavier review burden). The increment is in selection and governance, not asset form. That line was stopped.
- **Verified in that test:** the skill increment is real under an equal-compute baseline (0.917 vs 0.667); raw dumping is harmful — the only negative-transfer event came from stuffing everything in.
- **Falsified, then fixed:** unconditional ledger credit scored −0.125/task vs no ledger (seed credit self-reinforcing). After seed discounting and expiry plus real-record accounting, a 10-task retest put ledger credit positive (B−A = +0.500/task) — but contextual credit did **not** beat global credit (C−B = −0.075/task). Simple global credit is kept; no contextual increment is claimed. Selection quality was judged, not execution outcomes; n=10.
- **Quarantine flood test (synthetic):** 60 self-generated skills hijacked 3/10 tasks without quarantine, 0/10 with it. Synthetic evidence only; no general effect size claimed.
- **Body-aware retrieval (Exp 002/003, preregistered):** on a 507-skill public dataset, metadata-only hit@5 on body-only tasks was 0.025; combined metadata+body first-stage scoring reached 0.575 held-out. Reranking metadata candidates was falsified as the architecture.
- **Cross-lingual repair (Exp 004, preregistered):** in a mixed Chinese/English population, English tasks scored Chinese skills exactly 0 while English function words carried maximum IDF and selected any English skill. Stopword/stemming hygiene plus a frozen zh↔en concept dictionary raised held-out cross-lingual hit@5 0.148 → 0.852 (524 skills; author-constructed tasks, an upper bound), same-language controls undegraded.
- **Selector tuning falsified on holdout (Exp 007–012, preregistered):** five tuning rounds reached in-sample exposure 1.000, but on 40 new holdout tasks (golds disjoint from tuning, 92-skill population) the tuned selector scored 0.775 vs 0.750 pre-tuning and 0.750 metadata-only — below the pre-registered 0.85 bar. Tuned defaults were reverted; the knobs remain opt-in. Recommendation is not the value; the veto side is (`skillseco audit`: duplicates, stale, incomplete contracts). See [experiments/EXPERIMENT_012_RESULTS.md](experiments/EXPERIMENT_012_RESULTS.md).
- **Selector value falsified (Exp 001/005/006/012, preregistered):** selection value was not demonstrated (Exp 001); native discovery read the gold skill 19/20 vs the selector's 14/20 and evaluation was ~92% of total cost (Exp 005); across population sizes 91/250/524 native exposure stayed ahead with no crossover, so the scale-insurance claim was withdrawn (Exp 006); tuned defaults then failed holdout (Exp 012, above). Positioning consequence, decided 2026-12-22 and corrected the same day: single-task selection is falsified, so the product is the selection → feedback → self-organization loop, with evaluation amortization as its mechanism — not evaluation amortization alone, and not the selector alone. See [docs/SELECTION_LOOP.md](docs/SELECTION_LOOP.md).
- **Credit density simulated (Exp 013, synthetic, preregistered):** with noisy-but-informative synthetic fulfillment history, ledger credit moves 5.9% of picks at N=200 and adds +0.013 exposure (95% CI excludes 0) — but the gain saturates by N≈25 and does not grow to 400. The loop's selection leg is real, small, and flat; the live ≥200-entry test remains the verdict. See [experiments/EXPERIMENT_013_RESULTS.md](experiments/EXPERIMENT_013_RESULTS.md).
- **English refusal repaired (Exp 014, preregistered):** EN off-topic refusal was 0.50 vs ZH 1.00 (generic vocabulary clearing the floor). An idf-weighted query-coverage gate for Latin queries (`latin_min_coverage=0.35`, new default) raised fresh-set EN refusal to 0.95 at a cost of one holdout task. The veto now works in both languages. See [experiments/EXPERIMENT_014_RESULTS.md](experiments/EXPERIMENT_014_RESULTS.md).
- **Hub directory compression (Exp 015, preregistered):** a two-level hub keeps the resident directory at 980 bytes (4.8% of the 20,498-char native flat listing) for a 92-skill population via family folding (`ljg-*(26)`); names alone (1,578 bytes) exceed a 1024-byte budget, so family folding is a necessary tier. Trigger quality was not measurable with the preregistered proxy (Chinese tasks vs English names) and was not claimed — that needed a live-model test (Exp 016). See [experiments/EXPERIMENT_015_RESULTS.md](experiments/EXPERIMENT_015_RESULTS.md).
- **Non-uniform hub budget (Exp 016, preregistered, live model):** at the same 1024 resident bytes, spending the budget non-uniformly — family member tokens plus glosses for opaque names, nothing for descriptive ones — raised trigger-segment pick accuracy from 0.425 (uniform family-folded names) to **0.700**, closing ~55% of the gap to native-flat (0.925 at 32x the bytes). Single model (gemini-2.5-flash), single batched run per arm, 40 holdout tasks; `skillseco hub --nonuniform` ships opt-in. Uniform compression loses trigger precision mainly by folding away identity. See [experiments/EXPERIMENT_016_RESULTS.md](experiments/EXPERIMENT_016_RESULTS.md).
- **Self-organization falsified as auto-applied structure (Exp 017, preregistered, synthetic):** applying audit/policy proposals automatically (retire/demote = removal) scored D−B **−0.126** clean / −0.082 polluted vs credit-only — structure value recorded as **zero**. Mechanism: policy thresholds were base-rate blind (demote at >=3 runs, >=50% failure, in a stream where nearly every frequently-picked skill accumulates a failure majority); ~23 of 92 skills culled per replicate including 7.54/40 holdout golds, in 100% of replicates. Audit did find the injected clones; retire/demote culling swamped it. **The approval gate is load-bearing; auto-applying policy proposals is ruled out.** See [experiments/EXPERIMENT_017_RESULTS.md](experiments/EXPERIMENT_017_RESULTS.md).
- **Toxicity-hunting cold layer: right direction, bar not met (Exp 018/019, preregistered, synthetic):** the redesigned architecture (hunt toxicity, not mediocrity; demote = reversible cold layer, never removal) reached detection precision 1.0 (Exp 018) / 0.923 with in-cycle peeling (Exp 019) and zero clean-regime harm, but utility D−B was +0.0206 / +0.0231 against a pre-registered +0.025 bar — **not met, structure value stays recorded as zero**. Failure mode flipped from false kills to misses: recall only 8.6% -> 9.4%, because long-tail toxic skills lack the run evidence to cross the posterior line. Peeling is falsified as a recall lever; the bottleneck is evidence supply (real-ledger baseline coverage was 2.4%), not the estimator. Honestly reported: scorched-earth culling won utility in the toxic regime (+0.109) at the cost of exposure −0.119 and clean-regime utility −0.046. See [experiments/EXPERIMENT_018_RESULTS.md](experiments/EXPERIMENT_018_RESULTS.md) and [experiments/EXPERIMENT_019_RESULTS.md](experiments/EXPERIMENT_019_RESULTS.md).
- **Unverified:** whether external users will report fulfillment signals. That is the project's life-or-death line (45 days from 2026-12-18), with abandonment signals pre-registered in [docs/EVOLUTION.md](docs/EVOLUTION.md).

## Status

- **Shipped in v0.3.1** — the evidence loop runs end to end: `doctor` inventory, `trace` host events, `bench` regression re-checks, `checkup` population health report, plus registry, selector, ledger, policy, audit, capture/capture-sync/capture-report, network, breed, quarantine, `organize`, `hub`, `gap` discovery, `import-usage` seed import and the CLI. 227 tests, CI on ubuntu + windows × Python 3.10–3.13.
- **Not yet implemented — and not claimed anywhere** — memory population, in-host sensors (capture is opt-in and agent-reported, labelled as such; no causal proof), automatic policy application.
- **Field checks (2026-12-21 case)** — content drift hashes, strict-YAML escape check, loader visibility snapshot, 60-char prompt clip, `.archive`/path ignore globs, platform loadability and usage seed import are implemented in `scan`/`import-usage`; see [the field case](docs/reports/田野案例-技能生态管理五个月-20261221.md).
- **Known limits** — overlap/network computation is O(n²) pure Python (a few seconds for hundreds of skills with embeddings cached); full scans still walk the root trees; selection quality depends on description quality.

## Documentation

- **Foundation** — [Vision and product boundaries](docs/VISION.md) · [Positioning and strategy](docs/POSITIONING.md) · [Engineering principles](docs/PRINCIPLES.md) ([中文](docs/PRINCIPLES.zh-CN.md))
- **Design** — [Architecture](docs/ARCHITECTURE.md) · [Evolution mechanisms and falsifiable experiments](docs/EVOLUTION.md) · [Selection loop](docs/SELECTION_LOOP.md)
- **Guides** — [Host adapter, paired checks and repair verification](docs/EVIDENCE.md) · [Governance gates](docs/ORGANIZE.md) · [Distribution](docs/DISTRIBUTION.md) · [Auto-record protocol](docs/AUTO_RECORD.md) ([中文](docs/AUTO_RECORD.zh-CN.md))
- **Validation** — [Development as validation](docs/DEVELOPMENT_AS_VALIDATION.md) · [Reports: health check, relationship network, speciation, quarantine](docs/reports/)
- **Field case** — [Five months of skill-ecosystem management (external field record, 2026-12-21)](docs/reports/田野案例-技能生态管理五个月-20261221.md)

## Sister projects

- [compute-recycling](https://github.com/Greatbeing/compute-recycling) — sourcing, extraction, verification, and recycling-rate measurement for skill and code assets. Recycling governs what comes in; SkillsEco governs the ecosystem.
- AI-Knowledge-Bank — intelligence reuse and asset sedimentation.

## Contributing

Issues and pull requests are welcome. Two house rules, because this project's reason to exist is auditability:

1. **Claims need records.** A feature or effect number in docs must trace to a test, a ledger record, or an experiment report in `docs/reports/`; negative results are kept, not deleted.
2. **Proposals stay proposals.** Nothing that retires, demotes, or rewrites a user's skills may bypass the approval gate.

Run the tests before submitting: `PYTHONPATH=src python -m unittest discover -s tests`. If you use SkillsEco on your own population, the most valuable contribution is a fulfillment signal: open an issue saying what the health check found and whether the ledger's judgment matched reality.

## License

MIT — see [LICENSE](LICENSE).
