# Experiments 002 + 003 — Results (P1 body-aware retrieval, 2026-12-21)

Protocols: `docs/EXPERIMENT_002.md`, `docs/EXPERIMENT_003.md`
(both preregistered before their runs; git history shows protocol
commits preceding results). Runner: `experiments/run_experiment_002.py`.
Raw rows: `experiments/results_002_003.json`.

## Dataset

Most-starred public skills repos (GitHub API, 2026-12-21), cloned
read-only, never installed/executed, content not committed here:

- obra/superpowers — 341,386 stars, MIT, commit
  `522986dabe61efd8bee711a6ffe30df679cf6195`, 15 SKILL.md
- anthropics/skills — 210,292 stars, per-skill LICENSE.txt, commit
  `c82f95bc9d46711013adb11f692bcd915f559ce0`, 20 SKILL.md
- alirezarezvani/claude-skills — 31,485 stars, MIT, commit
  `40b19f35dbeb989f87fae219f700cbc7af635a61`, 502 SKILL.md
  (distractor population)

Population after dedupe: 507 skills. Labeled core: 35 skills from
the two most famous repos. Tasks: deterministic heading-derived
body-only tasks (75) + description-derived metadata tasks (35),
split by skill into calibration / held-out. TF-IDF fallback
embedder throughout (same condition as Experiment 001).

## Held-out results

Body-only tasks (n=40):

| Arm | hit@1 | hit@5 | MRR@10 | false-top1 |
|---|---|---|---|---|
| M metadata-only (current selector) | 0.000 | 0.025 | 0.015 | 1.000 |
| B rerank metadata top-20 by body (Exp 002) | 0.100 | 0.125 | 0.113 | 0.900 |
| F full-body only (diagnostic) | 0.550 | 0.675 | 0.618 | 0.450 |
| C combined first-stage 0.3·meta+0.7·body (Exp 003) | 0.250 | 0.575 | 0.390 | 0.750 |

Metadata tasks (n=18): M, B, C all hit@1 = hit@5 = 1.000;
F hit@5 0.722. Median latency ~3 ms/query all arms (precomputed
vectors). Median metadata 411 chars vs body 7,261 chars.

## Verdicts against frozen gates

- **Experiment 002 gate literally passed** (B − M = +10pp hit@5,
  no metadata degradation) **but the mechanism is not usable**:
  0.125 absolute. The gold skill usually never enters the metadata
  top-20, so reranking candidates is the wrong architecture.
  Arm B was not implemented.
- **Experiment 003 gate passed**: C held-out body hit@5 0.575 ≥
  0.40, metadata hit@5 undegraded. Combined first-stage scoring
  implemented in the selector (TF-IDF path; dense embedders stay
  metadata-only, labelled in the result; `--no-body-aware`
  restores the old baseline exactly).

## Also fixed (Experiment 001 finding)

Legacy overlay role `diagnose` crashed `select` for the existing
user config. Registry now maps legacy role aliases
(diagnose/debugging→analyze, etc.), warns + infers on unknown
roles, and treats unknown status as stopped (fail-safe) instead of
raising. Verified on the real user config: `select` works,
diagnosing-bugs selected with role analyze, warning surfaced.

## Own-population spot check (descriptive, not a gate)

91-skill Chinese-heavy population, 4 English tasks: research task
improved (grill-me/grilling noise dropped, deep-research alone);
diagnose and code-review unchanged in membership; product-launch
writing still mis-selects scrapling-official under both modes.
Cross-language relevance remains unsolved by body text alone.

## Limitations

English synthetic heading tasks, single-label ground truth
(near-duplicates in distractors count as misses for every arm),
TF-IDF only, 35 core skills, downstream task quality not measured.
Next per roadmap §9 step 8: P1 is now implemented behind
measurement; P2 (host-side fulfillment capture for one host) is
the next evaluation, and memory (Q2 null in Experiment 001) still
needs a thicker ledger before it can move selections.
