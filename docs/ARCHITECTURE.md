# SkillsEco architecture (v0.2 MVP)

Core idea: skills should self-organize, continuously evolve, and emerge —
like an ecosystem. Every skill has its own niche.

## The loop

```
task ──> selector ──> selection event (run_id, persisted)
           │                    │
           │                    v
           │        host agent executes actual composition
           │                    │
           │                    v
           │      record --run-id (linked evaluation)  ──> fulfillment ledger
           │                    │
           └──── select/credit ─┴─> selection-pressure policy (proposals only)
```

Design only three simple rules — contract matching, fulfillment
accounting, selection pressure — and do not design composition outcomes.

## Components (v0.2 MVP)

| Component | Module | What it does |
|---|---|---|
| UTF-8 I/O | `io_utils.py` | Explicit UTF-8 reads (BOM-tolerant) and LF writes; `configure_stdio` emits UTF-8 on pipes/files so Windows legacy code pages cannot corrupt text |
| Population registry | `registry.py` | Cross-host scan of `SKILL.md` folders (junction-aware walk + physical-file read dedupe); machine-readable trigger descriptions (frontmatter → derived → overlay repair); generic role/family heuristics plus overlay overrides; duplicate and niche-overlap detection; contract-silence and encoding-error reporting; separate `metadata_cost` vs `activation_cost` (full SKILL.md chars). Field checks: `sha256`/`mtime` and `content_drift` (forwarding stubs classified via `redirect_stub`), strict-YAML escape suspects (`yaml_ok`), `ignore` globs, `prompt_clip`, `host_names` loader visibility, and `platforms`/`loadable_on_host`. Dense pair similarities cache by active-population fingerprint; CLI scans reuse a persistent snapshot validated by root/directory/file stat identity (content or directory changes invalidate it). |
| Selector | `selector.py` | Activation selection under a context budget measured in real activation cost (full SKILL.md characters); semantic embeddings (pluggable; dense vectors are population-centered and use a calibrated relevance floor), bounded contextual-credit adjustment, relevance-gated exploration quota, quarantine lane, transitive lineage subsumption (an offspring suppresses all ancestors, not just direct parents) |
| Quarantine | `quarantine.py` | RSI entry lane for self-generated skills: never primary/strong until non-seed ledger evidence reaches the graduation bar; joins only via exploration trials; graduate bar reads the non-seed `evidence` block |
| Fulfillment ledger | `ledger.py` | Append-only UTF-8 JSONL (cross-process lock + fsync); **selection events** (`record_selection` → `run_id`) kept apart from **evaluation records**; `record(..., run_id, baseline_run_id)` validates task/context match and links recommendation vs actual composition; linked success without baseline is neutral; legacy rows stay `legacy_unlinked`; gain/regression dual report + objective vector (Q/T/C/L/R); contextual credit; tolerant of corrupt lines; annotation overlay |
| Selection-pressure policy | `policy.py` | Pre-registered thresholds applied to **non-seed** evidence only; promote-to-workflow / demote / retire proposals behind an approval gate; cold-start protection (<3 non-seed runs) with documented override at >=2 regressions; exploration candidates |
| Speciation | `breed.py` | Pair eligibility from non-seed ledger co-occurrence gains with zero regressions; `pair_evidence(min_gains)` and `eligible_pairs(min_gains)` agree; scaffold renderer carries machine-readable `parents:` lineage |
| Relationship network | `network.py` | Seven layers (complement, niche, substitute, cross_ref, lineage, sequence, derived bridge); generic family heuristic + overlay families; `sequence` links come from overlay `sequences` (no hardcoded library chains); deterministic per-layer edge caps; self-contained canvas HTML without CDN, script-JSON escaping, escaped title, DOM `textContent` rendering (no `innerHTML`); Barnes-Hut quadtree repulsion (O(n log n) per frame) |
| Embedding client | `selector.OpenAICompatibleEmbedder` | OpenAI-compatible `/embeddings`: batches of 32, 60 s timeout, retries on transient HTTP/network errors honouring `Retry-After` / Google `RetryInfo` (fails fast when the requested wait exceeds 65 s, e.g. a daily cap), strict response validation including Google's omitted `index` for item 0, dimension-change guard, per-batch disk cache keyed by SHA-256 (never stores plaintext). Cache is a float64 binary store with a header and lazy vector decode; legacy JSON caches load and auto-migrate; corrupt files fall back to empty cache. Tunables for batch size, timeout, cache dir; dense vectors are population-centered with calibrated relevance/niche thresholds (`dense.py`) |
| Gap discovery | `gap.py` | Read-only evidence-grounded missing-skill report (`skillseco gap`): boundary references to absent/inactive skills, sequence/lineage gaps, host usage gaps, and ledger empty-selection demand; suggestions only, approval gate preserved |
| CLI | `cli.py` | `scan / select / record / report / import-usage / capture / capture-sync / capture-report / policy / audit / organize / recall / hub / gap / network / breed / doctor / trace / hook / bench`; `select` persists a selection event and prints `run_id` (`--no-record` to skip); `record` validates ghost skills (`--allow-unknown` escape); `import-usage` writes idempotent seed-only records; repeatable `--roots`/`--ignore`; `--prompt-clip`, `--host-snapshot`; `--version`; friendly errors with exit code 2; `python -m skillseco` |

Not yet implemented: memory population, sensor entry points (skill/MCP
in-host), Shapley-style marginal credit, automatic application of policy
proposals, anonymized cross-user credit data.

## Why activation cost changed

v0.1 called `name + trigger description` the "activation cost" and never
read the SKILL.md body length, so budgets under-counted by an order of
magnitude. v0.2 reports both: `metadata_cost` is what the selector reads
to score a skill; `activation_cost` is the full SKILL.md character count
loaded into context (falling back to metadata for synthetic skills with
no body text). Selection budgets use `activation_cost`.

## Honest limitations

- **Embeddings**: real semantic selection needs an OpenAI-compatible
  embedding endpoint (`SKILLSECO_EMBEDDING_BASE_URL/_API_KEY/_MODEL`).
  Without one, a TF-IDF embedder runs and every result is labelled
  `tfidf-fallback (lexical, degraded)`. Keyword-only selection was
  falsified on real tasks in the founding MVP; TF-IDF plus bilingual
  trigger descriptions is a better baseline, not the destination.
  Sending text to a remote embedding endpoint shares task/trigger text
  with that provider; use a local endpoint if that matters. The client
  caches vectors by SHA-256 of the text (no plaintext); the first run
  embeds the whole active population (e.g. 265 metadata docs for
  `select`, plus 265 stripped descriptions for niche similarity in
  `scan`/`policy`/`network`), so the first run can take minutes and use a
  provider's daily quota. Google `gemini-embedding-001` on its free tier
  reported 1000 inputs/day on 2026-12-19; warming 265 metadata docs took
  ~3.6 min and adding 265 descriptions took ~3.2 min (~6.9 min total,
  38.8 MB cache). Repeated tasks only embed
  uncached text. Dense embeddings are not directly comparable to TF-IDF:
  raw `gemini-embedding-001` cosines on this population ran 0.41–0.77
  for unrelated task/skill pairs, and all 34,980 raw skill-pair cosines
  were >= 0.425. The selector and registry therefore subtract the
  population mean before cosine (`score_calibration=centered-cosine`).
  Calibrated on 31 real Chinese tasks and the 34,980 pairs: relevance
  floor 0.20, niche adjacency 0.40, niche overlap 0.60, same-role
  substitute 0.25. Seven of eight clearly no-match tasks returned an
  empty composition; `JSON sorting` and `TDD bug fix` still matched
  `external-api-quirk-db` at 0.209/0.262 — a known ranking residual, not
  a general accuracy claim. These thresholds are model/population
  specific; recalibrate after changing the embedding model or a large
  population shift. Warm-cache `select` is <1 s in-process; a cold CLI
  invocation still pays embedder cache load plus registry scan. The binary
  cache loads in tens of milliseconds, and derived pair similarity caches
  keyed by the active population avoid recomputing O(n²) pairs when nothing
  changed: warm `scan` on the local 272-skill population is about 1.5 s
  with the persistent scan snapshot (about 2–3 s when it must be rebuilt).
  All-pairs similarity is still O(n²) on a
  cache miss; a cold embedding call still waits on the endpoint.
- **Credit** is equal-split across the composition, then shrunk by
  context similarity: same task_type full, adjacent half, unrelated
  zero, unknown context discounted; seed records count at half and
  expire to tie-break level at 20 real runs or the first regression.
  Unconditional credit was falsified 2026-12-18 (with-ledger arm
  −0.125/task, author report). Marginal (Shapley) credit remains the
  planned upgrade.
- **Heuristics**: role/family inference is name-based and generic; library
  specific roles/families/sequences belong in an overlay. Nested duplicate
  skill folders are deduplicated by name — the first root (and first sorted
  path) wins, later duplicates are listed in `duplicates`.
- **Evidence**: seed records never count toward policy/quarantine/breed
  thresholds. Linked success without a baseline does not claim gain.
  Per-skill credit can include unlinked records; the report exposes
  `linked_runs`, `unlinked_runs`, `baseline_linked_runs`,
  `baseline_claimed_runs`, `linked_success_without_baseline`.
- **Objective vector**: Q/T/C/L/R are reported as a vector. No blended
  U score until weights are calibrated on real runs — a blended score
  with invented weights can wash a negative result positive.
- **Thresholds**: TF-IDF values are pre-registered founding values. Dense
  thresholds were calibrated once on 2026-12-19 against 31 real tasks and
  34,980 skill pairs, and are documented with their residuals above. Any
  change requires a recorded reason, not a better-looking result.
- **Policy never auto-applies.** Demotion/retirement/solidification are
  proposals behind an approval gate.
- **Scale**: network edge layers are capped per layer (see
  `DEFAULT_MAX_EDGES`); the HTML force layout is still O(n²) per frame,
  so populations well beyond a few hundred unique skills are untested in
  the browser.
- **Historical experiment numbers** in `docs/reports/` and the READMEs are
  author-reported; raw data/scripts are not in the repo and were not
  re-run for v0.2.
- **Field blind spots (2026-12-21)** — a five-month external field record
  (`docs/reports/田野案例-技能生态管理五个月-20261221.md`) lists what `scan`
  and `select` cannot see yet: host-loader visibility (a strict-YAML
  failure hides a skill that still scans as contract-complete), same-name
  content drift across roots (duplicates compare names only, no content
  hash), the host's description clip (Hermes clips descriptions to 60
  chars; overlap and selection score the full description), `platforms` /
  `environments` filtering, `.archive`-style directories (no exclude
  globs), selector self-consistency (no repeat report), and a cold-start
  import path for existing usage records (`.usage.json`, 227 entries).
  None are implemented.

## Pre-registered falsification lines (days 0–14)

- Composition selection vs single skill vs stuff-everything, 10 real
  complex tasks, blind evaluation: composition does not beat single
  skill → stop the composition line.
- Ledger signal fed back into selection does not raise selection
  accuracy → evolution is just bookkeeping; downgrade to governance tool.
- Fewer than 20 real-task ledger entries in two weeks → recording
  friction too high; the loop does not close.

## Tests

`python -m pytest -q` (or `python -m unittest discover -s tests -v`):
108 tests as of v0.2, covering registry/frontmatter/overlay/sequences,
selector scoring, exploration gating, budget vs real activation cost,
quarantine, transitive lineage subsumption, ledger evidence chain
(run_id/baseline/legacy/seed/corrupt-line), policy thresholds, breeding
eligibility, network layers/caps, HTML script-injection safety, UTF-8
I/O plus the repository examples, embedder validation/cache, dense-vector
calibration, and CLI end-to-end flows. CI runs the same suite on Ubuntu and Windows without
`PYTHONUTF8`, so the explicit UTF-8 paths are exercised on legacy
Windows code pages.
