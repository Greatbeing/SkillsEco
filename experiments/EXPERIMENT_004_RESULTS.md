# Experiment 004 — Results (cross-lingual selection, 2026-12-21)

Protocol: `docs/EXPERIMENT_004.md` (preregistered; protocol commit
precedes candidate/tasks/runner commit, which precedes this run).
Runner: `experiments/run_experiment_004.py`. Raw rows:
`experiments/results_004.json`. Tasks: `experiments/tasks_004.jsonl`.

## Dataset

Exp 002/003 public dataset at identical commits (obra/superpowers
`522986d`, anthropics/skills `c82f95b`, alirezarezvani/claude-skills
`40b19f3`; 507 skills, 35 labeled core) plus the 17 Chinese writing
engines from Greatbeing/writing-engines. Population 524, mixed
language like the owner's. Read-only clones, content not committed.
One author-constructed task per labeled skill per direction, split
by skill (seed 20261221). Expansion weight 1.0 chosen on calibration
(0.5 → hit@5 0.80, 1.0 → 1.00 pooled cross-lingual calibration).

## Held-out results

Cross-lingual pooled (n=27: ZH→EN 18 + EN→ZH 9):

| Arm | hit@1 | hit@5 | false-top1 | abstain | wrong-lang top1 |
|---|---|---|---|---|---|
| A0 baseline (shipped) | 0.074 | 0.148 | 0.926 | 0.667 | 0.852 |
| A1 hygiene only | 0.111 | 0.148 | 0.889 | 0.519 | 0.852 |
| A2 hygiene + expansion | 0.630 | 0.852 | 0.370 | 0.000 | 0.074 |

By direction, held-out hit@5: ZH→EN A0 0.222 → A2 0.889 (n=18);
EN→ZH A0 0.000 → A2 0.778 (n=9), family hit@5 (any writing engine)
0.000 → 1.000.

Same-language controls pooled held-out (n=27): hit@5 A0 0.963,
A1 0.963, A2 0.963 — no degradation. Calibration controls were
less clean: pooled hit@5 A0 1.000 → A2 0.920, driven by Chinese
control tasks (1.000 → 0.750, n=8), where expansion adds English
terms and English distractors (`docker-development`,
`write-a-skill`) outrank the Chinese gold. That trade-off is real:
expanding a Chinese query helps it find English skills and can hurt
it finding Chinese ones. Held-out did not reproduce the drop;
small n both ways. A language-conditional expansion weight is the
obvious follow-up experiment, not a post-hoc tweak here.

A1 (hygiene alone) confirms the diagnosis structure: removing
stopwords/stemming barely moves hit@5 (0.148 → 0.148) because it
creates no cross-lingual signal; it only stops grammar from
selecting. The signal has to come from the dictionary (A2) or from
dense embeddings.

A2 held-out misses (rank > 5): diagnosing-superpowers (8, top1
using-superpowers), discernment-nudge (56), sushi-writing (7, top1
wangzengqi-writing — a substitutable neighbour), zhangailing-writing
(12, top1 user-story).

## Verdict against the frozen gate

- Held-out pooled cross-lingual hit@5 0.852 ≥ 0.40 and ≥ A0 + 20pp
  (0.148 + 0.20): **pass**.
- Same-language control hit@5 degradation 0pp ≤ 2pp: **pass**.

Implemented in the selector TF-IDF path, on by default;
`--no-cross-lingual` (CLI) / `cross_lingual=False` restores the
pre-004 features exactly. Dense embedders untouched.

## Original case re-check

The 19-skill reproduction population (17 engines + ljg-writes +
scrapling-official), five English writing tasks from Exp 001:
before, scrapling top-1 on 5/5 and selected on 2/5. After:
decision-memo task selects gongwen-writing; runbook / README-rewrite
/ release-note tasks abstain with a writing skill or scrapling below
the floor (no wrong pick); post-mortem-brief task still selects
scrapling-official (0.113). Chinese tasks unchanged, correct top-1.
Improvement, not a cure: abstention replacing mis-selection is the
honest shape of a lexical bridge.

## Limitations

As preregistered: tasks and dictionary share one author, so 0.852
is an upper bound, not an expectation on external tasks. The
dictionary covers generic skill-domain vocabulary; a population
whose skills describe other domains (medicine, law, cooking) gets
hygiene benefits only until concepts are added. Dense multilingual
embeddings remain the general fix; this repairs the offline
fallback. Next evidence needed: cross-lingual tasks not written by
the dictionary's author, and the language-conditional weight test.
