# Experiment 002 — Body-aware retrieval vs metadata-only (P1, preregistered)

Protocol frozen before any run (2026-12-21). Roadmap:
`docs/ROADMAP_HUMAN_AI_COLLABORATION.md` §5 P1 ("experiment before
implementation") and §9 step 8 decision gate. Experiment 001 found
selection relevance is the binding constraint: TF-IDF over metadata
frequently selected irrelevant skills, spending activation budget on
noise. This experiment tests the P1 hypothesis only; it does not
implement a second retrieval stage unless the gate below passes.

## Question

> For tasks whose relevant skill is identifiable from body content
> (instructions, workflow steps, output contracts) but not from its
> name/description metadata, does body-aware reranking of a small
> metadata candidate set improve selection over metadata-only ranking,
> without degrading metadata-identifiable tasks?

## Dataset (downloaded, read-only, never installed or executed)

Most-starred public skills repositories, verified 2026-12-21 via
GitHub API star counts:

| Repo | Stars | Commit | SKILL.md | License |
|---|---|---|---|---|
| obra/superpowers | 341,386 | `522986dabe61efd8bee711a6ffe30df679cf6195` | 15 | MIT (repo LICENSE) |
| anthropics/skills | 210,292 | `c82f95bc9d46711013adb11f692bcd915f559ce0` | 20 | per-skill LICENSE.txt in most skill dirs; no repo-level license |
| alirezarezvani/claude-skills | 31,485 | `40b19f35dbeb989f87fae219f700cbc7af635a61` | 502 | MIT |

The two most famous repos are small (35 skills combined), so they form
the **labeled core**: tasks are derived from their skills. The
502-skill repo is the **distractor population** that makes retrieval
realistic (537 skills total before name dedupe). Downloaded content
is experiment data only: no skill code is installed or executed, and
no dataset content is committed to this repository — only derived
task phrases, metrics, and this protocol.

## Task construction (deterministic, no hand-picking)

Seed `20261221`. For each core skill:

- **Body-only tasks**: take markdown headings (`##`/`###`) from the
  SKILL.md body, cleaned of markup/numbering. Keep headings of 3–9
  words whose content-token overlap with name+description is < 30%
  and that are not generic (overview/usage/instructions/examples/…).
  Up to 3 per skill, sampled with the seed. Task text:
  `Help me with the following: <heading>`.
- **Metadata tasks** (control): first sentence of the description,
  skill name removed. One per skill.
- Ground truth is the source skill. Near-duplicate skills in the
  distractor population may also be relevant; strict single-label
  scoring underestimates both arms equally and is reported as such.

Split by skill (no skill in both halves): calibration half chooses
the rerank weight; held-out half is the only basis for the gate.

## Arms

All arms use the shipped TF-IDF fallback embedder (no embedding
backend available; same condition as Experiment 001).

- **M (metadata-only baseline)**: rank all skills by TF-IDF cosine
  over `name + trigger_description + triggers` — exactly what
  `selector.select` scores today.
- **B (body-aware rerank)**: take M's top-20 candidates, rerank by
  `(1-w)·meta_cosine + w·body_cosine`, body TF-IDF over the full
  SKILL.md body text. `w ∈ {0.3, 0.5, 0.7}` chosen on calibration
  body-only hit@5, then frozen for held-out.
- **F (full-body diagnostic)**: rank all skills by body cosine only.
  Not a candidate design (reads every body); an upper-bound check on
  whether body signal exists at all.

## Metrics

Per task set × arm: hit@1, hit@5 (recall@k under single-label),
MRR@10, false-top1 rate (1 − hit@1), median latency ms/query, and
characters read to score (metadata chars vs candidate body chars).
Downstream task quality is **not** measured here (that needs agent
runs; Experiment 001 showed agents mostly ignore irrelevant skills,
so relevance metrics are the binding measurement at this stage).

## Decision gate (frozen)

Implement body-aware reranking in the selector (small candidate set,
no large retrieval infrastructure, no trained model) **iff** on
held-out body-only tasks B beats M on hit@5 by ≥ 10 percentage
points **and** B does not degrade held-out metadata-task hit@5 by
more than 2 points. Otherwise: report the null, do not implement,
and the §9 step-8 decision moves to P2 (host-side fulfillment
capture) evaluation.

## Limitations declared in advance

English dataset vs the user's largely Chinese population — the
cross-language failure from Experiment 001 is not tested here.
Heading-derived tasks are synthetic proxies for body-identifiable
needs, not real user tasks. Single-label ground truth. TF-IDF only;
a semantic embedder may change both arms. n is small (35 core
skills); treat point estimates as feasibility evidence, not proof.
