# SkillsEco

**English** | [中文](README.zh-CN.md)

**Core idea: Skills should self-organize, continuously evolve, and emerge — like an ecosystem.**

**AI skills ecosystem management — every skill has its own niche.**

> Status: **v0.2 MVP (2026-12-19)**. The minimal loop runs and the evidence chain is closed: population registry, selector, fulfillment ledger (selection events + `run_id` linked to actual execution), selection-pressure policy, relationship network (seven edge layers), breeding/speciation, CLI, tests. v0.2 fixes the v0.1 review findings — encoding, evidence linkage, HTML XSS, seed thresholds, lineage/quarantine consistency, cost accounting, portability — see [docs/MVP_V0.2.zh-CN.md](docs/MVP_V0.2.zh-CN.md). Memory population, in-host sensors, conflict detection, and automatic policy application are **not yet implemented**, and no general effect numbers are claimed beyond the audited experiments below. Everything claimed here must be auditable against a fulfillment record — that is the project's reason to exist.

## Quick start

Zero dependencies, Python ≥ 3.10.

```bash
pip install -e .
skillseco --version
skillseco scan        # default roots: ~/.claude/skills, ~/.agents/skills, ~/.codex/skills, ~/.config/opencode/skills, ~/workspace/custom-skills
# repeatable roots: skillseco --roots <dir1> --roots <dir2> scan

# 1) select: persists a selection event by default and prints a run_id
skillseco select "deep research on social-media pain points" --task-type research
# 2) after execution, record against that run_id (task is inherited if omitted)
skillseco record --run-id <run_id> --composition social-research \
  --outcome success --baseline-run-id <baseline_run_id> --review-burden 2 \
  --elapsed-min 30 --harness claude-code
# manual record without run_id (marked legacy_unlinked; seed records never count toward thresholds)
skillseco record "that task" --composition deep-research --outcome success \
  --task-type research --seed
skillseco report      # gain/regression dual report + evidence-chain audit
skillseco policy      # promote / demote / retire proposals + RSI quarantine queue (approval-gated)
skillseco network     # relationship network: complement/niche/substitute/cross_ref/bridge/lineage/sequence
skillseco network --format html --out network.html  # force-directed page
skillseco breed       # speciation: pairs whose ledger evidence earns breeding
skillseco breed --parents a,b --name offspring  # scaffold only for eligible parents
```

Persistent config lives in `~/.skillseco/config.json` (`roots` / `overlay` / `stopped` / `meta` / `ledger`), format in `examples/config.example.json`. `--overlay` declares contract repairs, role/family, and optional `sequences` (directed pipeline links); library-specific taxonomies are config, not source code.
`record` validates composition skill names against the scanned population to reject ghost skills; pass `--allow-unknown` only when intentionally recording an out-of-registry skill.

Evidence chain (`run_id`): a normal `select` persists a selection event and returns a `run_id` (use `select --no-record` only to opt out deliberately). After execution, `record --run-id <run_id>` links the **actual** executed composition to that recommendation; unknown run IDs, task mismatches and duplicate evaluations are rejected. A linked success without a baseline is task success, not measured incremental gain (`neutral`): on linked runs a baseline label requires `--baseline-run-id` pointing at a recorded evaluation of the same task, while a self-reported `--baseline-outcome` (`reported_claim`) is accepted only on legacy unlinked records, which stay readable and are counted separately as unlinked evidence.

Semantic selection uses any OpenAI-compatible embedding endpoint via
`SKILLSECO_EMBEDDING_BASE_URL/_API_KEY/_MODEL`; without one, a TF-IDF
fallback runs and is labelled degraded in every result. See
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### Google Gemini embedding (example)

Gemini exposes an OpenAI-compatible `/embeddings` endpoint. For text-only
embeddings (`gemini-embedding-001`, 3072 dimensions), set user-level variables
in PowerShell (reopen the terminal; keep API keys out of the repository):

```powershell
[Environment]::SetEnvironmentVariable('SKILLSECO_EMBEDDING_BASE_URL', 'https://generativelanguage.googleapis.com/v1beta/openai', 'User')
[Environment]::SetEnvironmentVariable('SKILLSECO_EMBEDDING_MODEL', 'gemini-embedding-001', 'User')
[Environment]::SetEnvironmentVariable('SKILLSECO_EMBEDDING_API_KEY', $env:GEMINI_API_KEY, 'User')
```

- Effective when `skillseco select ...` reports `"embedder": "openai-compatible-embeddings"`; `tfidf-fallback (lexical, degraded)` means the new process does not see the variables.
- First use warms a local cache: `select` embeds all active skill metadata plus the query (265 skills in the current local population); the first `scan` / `policy` / `network` additionally embeds stripped trigger descriptions for niche similarity. Cache files live in `~/.skillseco/cache/embeddings-<endpoint+model hash>.json`, keyed by SHA-256 of text with no plaintext; only uncached text is sent later. Each batch is persisted before the next one, so a 429 does not discard completed work. On this machine, `select` warm-up took ~3.6 min (265 metadata docs + query); adding 265 descriptions for `scan`/`policy`/`network` took ~3.2 min, ~6.9 min total, producing a 38.8 MB cache (561 vectors).
- Dense-vector calibration (measured 2026-12-19): `gemini-embedding-001` raw cosines share a high baseline (unrelated task/skill pairs on the 265-skill population reached 0.41–0.77), so the TF-IDF `0.08` floor would mark almost every skill relevant. `select` subtracts the candidate population mean before cosine, reports `"score_calibration": "centered-cosine"`, and uses a `0.20` relevance floor. `scan` / `policy` use `0.60` for niche overlap; `network` uses `0.40` for adjacency, `0.60` for overlap, and `0.25` for same-role substitutes. `network --min-similarity` defaults to the embedder's calibrated value.
- Calibration evidence and residuals: on 31 real Chinese tasks (8 clearly no-match), 7 no-match tasks correctly returned an empty composition; `JSON sorting` and `TDD bug fix` still matched `external-api-quirk-db` at `0.209` / `0.262`. This is a known embedding-ranking residual, not a general accuracy claim. Thresholds are model/population-specific; recalibrate after changing the embedding model or a large population shift.
- Warm-cache performance here: one `select` ~0.4–0.8 s; `scan` ~34.6 s, `network` ~39.9 s, `policy` ~50 s (all-pairs similarity for 265 skills is O(n²) in pure Python).
- Privacy and quota: task text and skill trigger descriptions are sent to Google; use a local endpoint if that is a concern. Free-tier limits are shown in Google AI Studio. On 2026-12-19, `gemini-embedding-001` free tier reported `embed_content_free_tier_requests`, 1000 inputs/day; daily quota resets at midnight Pacific (08:00 UTC in PST, 07:00 UTC in PDT). On 429 the client honours `Retry-After` / Google `retryDelay`; waits longer than 65 s fail fast instead of hanging.
- Tunables: `SKILLSECO_EMBEDDING_BATCH_SIZE` (default 32), `SKILLSECO_EMBEDDING_TIMEOUT` (default 60 s), `SKILLSECO_CACHE_DIR` (default `~/.skillseco/cache`).

## Strategy and design

- [Vision and product boundaries](docs/VISION.md)
- [Engineering principles](docs/PRINCIPLES.md) ([中文](docs/PRINCIPLES.zh-CN.md))
- [Auto-record protocol (effective 2026-12-19)](docs/AUTO_RECORD.md) ([中文](docs/AUTO_RECORD.zh-CN.md))
- [Evolution mechanisms and falsifiable experiments](docs/EVOLUTION.md)
- [Development as validation](docs/DEVELOPMENT_AS_VALIDATION.md)
- [Positioning and strategy summary](docs/POSITIONING.md)
- [First ecosystem health report (2026-12-18)](docs/reports/SkillsEco生态体检报告-20261218.md) ([HTML](docs/reports/SkillsEco生态体检报告-20261218.html))
- [Skills relationship network (2026-12-18)](docs/reports/skills-network-20261218.md) ([HTML graph](docs/reports/skills-network-20261218.html), [JSON](docs/reports/skills-network-20261218.json))
- [ljg is a chain: sequence layer (2026-12-19)](docs/reports/skills-network-20261219.md) ([HTML graph](docs/reports/skills-network-20261219.html), [JSON](docs/reports/skills-network-20261219.json))

## The problem

AI coding and agent users are accumulating skills, memories, and MCP tools, but there is no ecosystem management:

- **Context bloat**: Stuffing every skill and tool into the context collapses tool-selection accuracy (RAG-MCP measured tool-selection accuracy at 43.13% with a retrieved subset vs 13.62% with all tool descriptions stuffed in). When everything gets in, nothing is selected.
- **Memory backlash** (hypothesis, not yet measured here): Memory only grows and never retires; the more an agent remembers, the worse it may perform.
- **Unmanaged skills**: Dozens of installed skills — duplicated, conflicting, never triggered, silently rotting — with no inventory and no evidence of which ones actually work.
- **Ad-hoc composition**: A simple task needs one skill; a complex task needs several skills composed, even solidified into a workflow. But composition selection, fulfillment accounting, and evolution have no closed loop.
- **Unauditable claims**: The ecosystem is full of "auto-composition" and "self-evolution" marketing with no third-party fulfillment record to check against. Claiming a niche is not occupying it.

## Positioning: the niche

SkillsEco treats a user's skills and memories as an **ecological population**, not a pile of files:

- Every skill has its own **niche**: which tasks it serves, what it complements, and how it has performed.
- **Duplication** = niche-overlap competition; **composition** = complementary niche coverage; **retirement** = niche loss; **a high-performing composition solidified into a workflow** = speciation.
- Skills, memory, and context are three states of the same thing: **a skill is solidified memory, memory is an unsolidified skill, and context is the working set a task activates from both.**
- So the product manages **activation selection**: when a task arrives, select a skill subset (memory subset not yet implemented) within the context budget; record fulfillment afterwards; demote and retire low performers, promote skill compositions into workflows — one evolutionary chain (memory promotion is designed, not built).

In one line: **in an age of free variation, selection is the most expensive service.** Skill supply is already overabundant and perishable; what is scarce is selection pressure — who plays, who retires, and which compositions deserve to be inherited.

## Form

Skills are the procedure layer (how to do it), MCP is the tool layer (what to do it with), and agents own composition execution. SkillsEco is the **selection system** outside all three:

1. **Population registry**: Cross-host inventory of skills (.claude / .agents / .codex and similar directories), detecting duplication and niche overlap. Memory inventory and conflict detection are not yet implemented.
2. **Selector**: Activation selection by task and context budget — one skill for simple tasks, a composition for complex ones.
3. **Fulfillment ledger**: Records which composition succeeded on which task, at what review burden, and where negative transfer occurred. The ledger follows the person, not the host.
4. **Selection-pressure policy**: Demotion, retirement, promotion, and solidification driven by the fulfillment record. A ledger that records but never changes selection is an archive, not an evolutionary system.
5. **Auditability**: Every recommendation and judgment traces back to fulfillment records; negative results stay on the record.

Design principle (complex systems): design only three simple rules — contract matching, fulfillment accounting, and selection pressure — and do not design composition outcomes. Compositions and workflow species emerge from the real task stream, not from a static rule table; static rules inevitably fail when the task distribution drifts.

## Verified and falsified (founding evidence)

A round of research and experiments preceded this project; negative results are kept (note: the numbers below come from early author reports in `docs/reports/`; raw data and scripts are not in the repository, so they are not independently reproducible, and v0.2 did not rerun those controlled experiments — they are cited as historical founding evidence only):

- **Falsified**: Processing skills into "contract assets" adds no increment (pre-registered first test: contract-processed arm in-scope quality 0.917 < progressive-disclosure arm 1.000, with heavier review burden). The increment is in selection and governance actions, not asset form.
- **Verified**: The skill increment is real under an equal-compute baseline (0.917 vs 0.667); raw dumping is harmful (the only negative-transfer event came from stuffing everything in).
- **Research-supported**: Social-pain research indicates the pain is real and a pricing structure has formed — storing / installing / viewing is free, verification / policy / audit is paid; but cross-host fulfillment ledgers, composition-level credit assignment, and automatic retirement are unoccupied.
- **Unverified**: Whether external users will report task success/failure signals. This is the life-or-death line; the roadmap pre-registers abandonment signals for it.
- **Falsified (2026-12-18 controlled experiment)**: Unconditional ledger credit adds no increment — the with-ledger arm scored −0.125/task vs without, seed credit squeezed into unrelated tasks. Fix shipped: contextual credit (task_type/host_model labels, credit shrunk by context similarity, seed records discounted and expiring at 20 real runs or first regression) and an objective-vector ledger (Q/T/C/L/R reported as a vector, no blended score until weights are calibrated). Retest ran at 22 real records including a regression: ledger credit turned positive in this sample (B−A=+0.500/task) but contextual credit did not beat global credit (C−B=−0.075/task; falsification line 2 triggered — simple global credit kept, contextual increment not claimed; 10 tasks, 2 blind judges, selection quality not execution).
  - **v0.2 implementation note**: the selector adjusts scores only when contextual credit is passed explicitly (`select` spends no credit by default; the CLI `select` passes `task_type`/`host_model`-contextualized credit, and without context labels the weight is zero rather than silently falling back to unconditional global credit). Whether this yields an increment must be retested on the real ledger; it is not claimed. All experiment numbers above come from author reports; raw data/scripts are not in the repo and were not rerun for v0.2.
- **Fixed (2026-12-18, solving as validation)**: cross-language contract silence (English-description skills invisible to Chinese tasks) repaired via overlay append; exploration gated by relevance so diversity protection cannot inject unrelated skills; maintenance-only meta skills registered but never selected.

## Roadmap

- **Days 0–14 (evidence) — largely run**: Controlled experiment and three-arm retest completed (results above); real-record accounting, health report, relationship network, and first speciation shipped. Still open: memory-backlash event recording and external fulfillment signals.
- **Days 15–45 (first external signal)**: Acquire users with a health-check report; validate willingness to report success/failure signals. No signal, downgrade or stop.
- **Quarter (governance product)**: Automatic retirement / solidification behind an approval gate, anonymized composition-credit data, subscription validation.

Abandonment signals are written down in advance: composition selection fails to beat the baseline, external signals are zero at day 45, emergence hypotheses show no observable signal in 90 days, or activation selection reduces usage but also fulfillment — any trigger fires the pre-registered disposition; criteria are not revised after the fact.

## Sister projects

- [compute-recycling](https://github.com/Greatbeing/compute-recycling): Compute Recycling — sourcing, extraction, verification, and recycling-rate measurement for skill and code assets. Recycling governs what comes in; SkillsEco governs the ecosystem.
- AI-Knowledge-Bank: intelligence reuse and asset sedimentation.

## License

MIT
