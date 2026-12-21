# Experiment 003 — Body-aware first-stage retrieval (preregistered)

Frozen before running, 2026-12-21, after Experiment 002 results.

## Why

Experiment 002 (protocol `docs/EXPERIMENT_002.md`): metadata-only
hit@5 on held-out body-only tasks was 0.025; body-aware **reranking
of the metadata top-20** reached 0.125 (+10pp, literally passing
the frozen gate, no metadata-task degradation) — but 0.125 is not
usable selection. The diagnostic full-body arm reached hit@5 0.675
/ hit@1 0.55 on the same tasks. Conclusion: the body signal is
real, but the gold skill usually never enters the metadata
candidate set, so reranking candidates is the wrong architecture.
Implementing arm B as-is would ship a measured-but-useless gain.

## Question

> Does combined first-stage scoring over all skills —
> `(1-w)·metadata_cosine + w·body_cosine` — recover body-only
> tasks close to the full-body diagnostic while keeping
> metadata-task performance at the metadata-only level?

## Setup

Identical dataset, task construction, seed, split, embedder, and
metrics as Experiment 002 (same runner; arm C added). `w ∈
{0.3, 0.5, 0.7}` chosen on calibration body-only hit@5, frozen for
held-out. Cost accounting: body index reads every SKILL.md body
once per scan (median body 7,261 chars × population); per-query
scoring is TF-IDF cosine over precomputed vectors, same order as
metadata scoring. No large retrieval infrastructure, no trained
model — body text is already read by `scan` today and discarded.

## Decision gate (frozen)

Implement combined body-aware scoring in the selector iff on
held-out: body-only hit@5 ≥ 0.40 (usable, not just better than
broken) **and** metadata-task hit@5 degrades ≤ 2pp vs
metadata-only. If it fails, report null and move to P2 evaluation
per roadmap §9 step 8.

## Limitations

Same as Experiment 002: English synthetic heading tasks, single
label, TF-IDF only, small core. A pass justifies implementation
behind measurement on the user's own population, not a general
claim.
