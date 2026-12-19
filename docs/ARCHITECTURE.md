# SkillsEco architecture (v0.1 skeleton)

Core idea: skills should self-organize, continuously evolve, and emerge —
like an ecosystem. Every skill has its own niche.

## The loop

```
task ──> selector ──> composition ──> (host agent executes)
              ^                              |
              |                              v
   selection-pressure policy <── fulfillment ledger (gain/regression)
              |
              └── proposals: promote / demote / retire / explore
```

Design only three simple rules — contract matching, fulfillment
accounting, selection pressure — and do not design composition outcomes.

## Components (implemented in v0.1)

| Component | Module | What it does |
|---|---|---|
| Population registry | `registry.py` | Cross-host scan of `SKILL.md` folders; machine-readable trigger descriptions (frontmatter → derived → overlay repair); duplicate and niche-overlap detection; contract-silence reporting |
| Selector | `selector.py` | Activation selection under a context budget: one skill for simple tasks, ordered composition for complex ones; semantic embeddings (pluggable), bounded contextual-credit adjustment, relevance-gated exploration quota, quarantine lane |
| Fulfillment ledger | `ledger.py` | Append-only JSONL selection and evaluation events; `run_id` linkage; recommended vs. actual composition; environment/evaluator metadata; legacy compatibility; outcome + baseline + objective vector (Q/T/C/L/R); gain/regression dual report; equal-split credit shrunk by context (task_type/host_model), seed records discounted and expiring |
| Selection-pressure policy | `policy.py` | Pre-registered thresholds; promote-to-workflow / demote / retire proposals behind an approval gate; cold-start protection; exploration candidates |

Not yet implemented: memory population, sensor entry points (skill/MCP
in-host), Shapley-style marginal credit, automatic application of policy
proposals, anonymized cross-user credit data, automatic capture of host-side
execution traces. The CLI records the selection event and requires the user
or host integration to report the actual executed composition separately.

## Honest limitations

- **Embeddings**: real semantic selection needs an OpenAI-compatible
  embedding endpoint (`SKILLSECO_EMBEDDING_BASE_URL/_API_KEY/_MODEL`).
  Without one, a TF-IDF embedder runs and every result is labelled
  `tfidf-fallback (lexical, degraded)`. Keyword-only selection was
  falsified on real tasks in the founding MVP; TF-IDF plus bilingual
  trigger descriptions is a better baseline, not the destination.
- **Credit** is equal-split across the composition, then shrunk by
  context similarity: same task_type full, adjacent half, unrelated
  zero, unknown context discounted; seed records count at half and
  expire to tie-break level at 20 real runs or the first regression.
  Unconditional credit was falsified 2026-12-18 (with-ledger arm
  −0.125/task). Marginal (Shapley) credit remains the planned upgrade.
- **Objective vector**: Q/T/C/L/R are reported as a vector. No blended
  U score until weights are calibrated on real runs — a blended score
  with invented weights can wash a negative result positive.
- **Thresholds** are pre-registered founding values, not tuned. Changing
  them requires a recorded reason, not a better-looking result.
- **Policy never auto-applies.** Demotion/retirement/solidification are
  proposals behind an approval gate.

## Pre-registered falsification lines (days 0–14)

- Composition selection vs single skill vs stuff-everything, 10 real
  complex tasks, blind evaluation: composition does not beat single
  skill → stop the composition line.
- Ledger signal fed back into selection does not raise selection
  accuracy → evolution is just bookkeeping; downgrade to governance tool.
- Fewer than 20 real-task ledger entries in two weeks → recording
  friction too high; the loop does not close.

## Evidence-integrity workflow (Iteration 1)

The CLI `select` command now writes a selection event by default and returns
its `run_id`. Pass that identifier to `record --run-id` after execution:

```bash
skillseco select "investigate the failing deployment" --model model-id --harness agent-version
# Copy the run_id from the JSON output.
skillseco record "investigate the failing deployment" \
  --run-id RUN_ID --composition skill-a,skill-c --outcome success \
  --model model-id --harness agent-version --evaluation-source manual
skillseco report
```

The selection event stores the recommended composition. The evaluation event
stores the actual composition. A linked evaluation must reference an existing
selection event, match its task, and may be evaluated only once. A baseline
reference must point to a recorded evaluation of the same task; its outcome is
derived from that record and conflicting manually supplied labels are rejected.

Legacy `record` invocations without `--run-id` remain readable and are
reported as unlinked. They are not silently treated as complete evidence
chains. Selection events do not inflate outcome counts in the report. A successful
execution without a linked baseline is reported as neutral, not as an
incremental gain. For linked runs, a baseline label must be derived from a
same-task `baseline_run_id`; a manually supplied baseline outcome without a
traceable baseline is rejected. Legacy unlinked records remain readable and
retain their historical classification.

The activation budget applies to the initial composition and exploratory
additions. If no relevant skill fits, selection returns an empty composition
with an explanatory note rather than exceeding the budget.
