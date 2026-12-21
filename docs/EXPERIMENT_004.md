# Experiment 004 — Cross-lingual selection failure (preregistered)

Frozen before running, 2026-12-21, after Experiment 003 shipped
body-aware retrieval. Trigger: on the owner's mixed Chinese/English
population, English writing tasks still mis-select `scrapling-official`
(a web-scraping skill) over Chinese writing skills. Body-aware scoring
(Exp 003) cannot fix a language gap; this experiment finds out why and
tests the cheapest fix that could.

## Root-cause diagnosis (evidence, before this protocol)

Reproduction population: the 17 Chinese writing engines from
Greatbeing/writing-engines (same skills as the owner's population)
+ `ljg-writes` + `scrapling-official`, TF-IDF path, combined
0.3·metadata + 0.7·body scoring as shipped.

- Five English writing tasks (Exp 001 cal-04/08/10, held-04/10):
  `scrapling-official` ranks top-1 on all five; `select()` picks it
  on two (scores 0.177, 0.131, above the 0.07 scaled floor) and
  abstains on three. Chinese writing skills score exactly 0.000 on
  metadata and body (except `ljg-writes`, whose description contains
  English "USE WHEN" text).
- Three Chinese writing tasks select the correct engine top-1
  (luxun-writing, gongwen-writing, ljg-writes). The failure is
  directional: it is the task/skill language mismatch, not writing
  skills being weak.
- Score decomposition for "Write a runbook for rotating an API key
  with zero downtime…": scrapling's metadata score is driven by
  `with` (0.114) more than `write` (0.067) or `api` (0.067); body
  score likewise by `with`/`for`. For "Draft a release note…",
  metadata match is `from` alone.

Three compounding causes, in order:

1. **Disjoint feature spaces.** TF-IDF features are English word
   tokens plus CJK bigrams. A Chinese description/body and an English
   task share no features, so the gold skill's score is exactly 0 —
   no weighting scheme over zero can recover it. (Selector docstring
   already records the founding version of this: "Chinese tasks
   against English descriptions matched nothing".)
2. **No stopword removal + IDF inversion in mixed populations.**
   English function words (`with`, `for`, `from`, `use`, `when`) are
   features. In an all-English population they are common and IDF
   suppresses them; in a mixed population only the English skills
   contain them, so they become maximally "informative" (IDF at the
   corpus maximum) and any English task matches any English skill
   through grammar alone. Exp 002/003's all-English dataset could
   not see this.
3. **Hyphenated names are single tokens, no stemming.**
   `acheng-writing` never yields the feature `writing`, and
   `write` ≠ `writing` ≠ `writes` anyway. The one English signal
   Chinese writing skills carry — their names — is invisible.

Body weight (0.7) is an amplifier, not the cause: metadata-only
already mis-ranks (0.249 vs 0.000). Trigger extraction (24-cap,
English tokens first) is not implicated: metadata scoring reads the
full description regardless.

## Question

> Can deterministic lexical repair — stopword removal, name-token
> splitting, light stemming, plus a small frozen bilingual
> (zh↔en) concept dictionary applied as query expansion — make
> cross-lingual TF-IDF selection usable, without degrading
> same-language selection?

Dense multilingual embeddings would also address this and are already
supported via the OpenAI-compatible path; they are not an arm here
because the failure condition is precisely "no embedding endpoint
configured" (the labelled TF-IDF fallback), and no endpoint is
available to this experiment. The recommendation stands separately.

## Setup

Population (524): the Exp 002/003 public dataset at the same commits
(obra/superpowers 15 + anthropics/skills 20 labeled core,
alirezarezvani/claude-skills 502 distractors; read-only clones,
content not committed) **plus** the 17 Chinese writing engines from
Greatbeing/writing-engines (`engines/`), which make the population
mixed-language like the owner's.

Tasks (author-constructed, one per labeled skill per direction;
split by skill, calibration/held-out, seed 20261221 as Exp 002):

- **ZH→EN**: a natural Chinese task for each of the 35 English core
  skills. Proper nouns a real user would say in English (PDF, Word,
  Slack, API…) stay English; this leaks some signal and is noted.
- **EN→ZH**: a natural English task for each of the 17 Chinese
  writing engines, describing the style/function without naming the
  author in English. Single-label is harsh for substitutable style
  engines, so family hit@5 (any writing engine in top 5) is also
  reported for this direction.
- **Same-language controls**: English description-derived tasks for
  the 35 core (Exp 002 construction) and Chinese tasks for the 17
  engines. Guardrail only.

Arms (all combined 0.3·metadata + 0.7·body, TF-IDF):

- **A0 baseline**: shipped features.
- **A1 lexical hygiene**: English stopwords removed, hyphen/underscore
  token splitting, light suffix stemming (ing/ed/es/s + final-e).
- **A2 hygiene + bilingual expansion**: A1 plus query-side expansion
  through a frozen zh↔en concept dictionary of generic skill-domain
  vocabulary (write/写， test/测试， debug/调试， …). Expansion weight
  ∈ {0.5, 1.0} chosen on calibration cross-lingual hit@5, frozen
  for held-out. The dictionary is committed with the runner, before
  any results; it contains generic concepts, not task phrases.

Metrics: hit@1, hit@5, MRR@10, false-top1, plus abstention rate
(top-1 combined score below the shipped scaled floor 0.07) and
wrong-language top-1 rate on cross-lingual tasks.

## Decision gate (frozen)

Implement A2 in the selector (TF-IDF path, on by default,
`--no-cross-lingual` restores A0 features exactly) iff on held-out:

- pooled cross-lingual (ZH→EN + EN→ZH) hit@5 ≥ 0.40 **and**
  ≥ A0 + 20pp, and
- same-language control hit@5 degrades ≤ 2pp vs A0.

If A2 fails but A1 alone cuts false-top1, that is reported as a
finding, not shipped: the gate is the gate. A null result routes to
"dense embeddings or overlay trigger descriptions are the answer",
stated plainly.

## Limitations (declared in advance)

- Tasks and dictionary share one author; held-out is split by skill
  and the dictionary holds generic concepts, but the effect size is
  an upper bound until external tasks exist.
- One task per skill per direction: held-out cross-lingual n ≈ 26.
  Percentages move in ~4pp steps; treat as feasibility, not proof.
- Writing engines are substitutable; EN→ZH single-label hit@5
  understates usefulness, family hit@5 overstates precision.
- Proper nouns in ZH→EN tasks (PDF/Word/API…) give the baseline
  signal a pure-Chinese phrasing would not.
