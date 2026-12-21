# Experiment 006 — Selector value as a function of population scale (preregistered)

Frozen before running, 2026-12-21, approved by the owner. Deviations
during the run must be reported as deviations, not edited into this file.

## Why

Three results point at one unmeasured claim:

- Exp 005 (own population, 91 skills, descriptive names): native
  discovery read the gold skill on 19/20 held-out tasks; the selector
  exposed gold on 14/20. The selector lost to a strong baseline.
- Exp 002/003 (507-skill mixed public population, body-only tasks
  n=40): metadata-only hit@5 0.025, combined body-aware scoring 0.575.
- Exp 004 (524 mixed, cross-lingual): hit@5 0.148 → 0.852 (upper bound;
  tasks and dictionary share one author).

Claim under test: **selector value is a function of population scale** —
in a small, well-described population native discovery is already good
and the selector is net cost; as the population grows, native discovery
must read (and pay for) every name+description and starts missing, so
the selector begins to pay. The product claim, if it holds, is
"insurance for when your population grows", not "enhancement for small
populations". Exp 005 measured one point of that curve (N=91), the least
favourable one. This experiment measures the curve.

## Design

Populations are **nested supersets** so the same tasks stay reachable at
every tier and only N varies: N=91 (owner's own population, as Exp 005)
⊂ N=250 (own + 35 labeled core + 124 distractors) ⊂ N=524 (own + core
+ 398 distractors). Distractors are sampled from the Exp 002 read-only
dataset (alirezarezvani/claude-skills@40b19f3, MIT; core:
obra/superpowers@522986d MIT, anthropics/skills@c82f95b per-skill
licenses — Exp 002 record). Read-only: never installed or executed,
content not committed. Sampling: pool after excluding 4 name collisions
with own/core (brand-guidelines, grill-me, internal-comms, tdd) is 470;
sorted, shuffled with `random.Random(20261221)`, tier 250 takes the
first 124, tier 524 the first 398. Full name lists:
`experiments/population_006.json`.

Note on a wording deviation from the draft: the draft's N≈524 was "the
existing mixed population" (core + distractors + writing engines). That
population does not contain the owner's 91 skills, so Exp 005 golds
would be unreachable at the top tier and the task set would change with
N — confounding scale with task difficulty. The nested construction
keeps N=524 and the same distractor source while holding tasks fixed.
This is declared here, before any data exists.

Tasks (`experiments/tasks_006.jsonl`, frozen, sha256
`17348fe5c76a326d0df29e0dc49045eab4f67cda27633d064cf12a1a7b210ef3`),
gold labels unchanged from their source experiments:

- **Primary set (n=29, gold in own population, reachable at all tiers):**
  Exp 005 held-out 20 (task = prompt + constraints, as Exp 005 arm B
  received) + Exp 004 held-out EN→ZH 9 (gold = writing engines, subset
  of own). The scale curve and all decision rules use this set.
- **Secondary set (n=58, gold in labeled core, reachable only at
  N=250/524):** Exp 003 held-out body-only 40 + Exp 004 held-out ZH→EN
  18. **Reachability rule, fixed now:** a task is scored only at tiers
  whose population contains its gold; unreachable cells are excluded,
  never counted as misses. Secondary results are descriptive (the
  250→524 contrast on core-gold tasks) and cannot overturn the primary
  decision rules.

Arms, same tasks, same tiers:

- **A native discovery:** the tier's full name+description listing
  (order shuffled per tier, seed 20261221+N, fixed across tasks) plus
  the task go to one fixed model (`gemini-2.5-flash`, temperature 0),
  which returns a ranked top-5 of skill names it would load. Recorded:
  picks, gold in top-5, gold top-1, listing chars, prompt tokens
  (provider usage), gold position in the listing.
- **B selector:** shipped `select()`, TF-IDF path (the Exp 002–005
  condition; no embedding endpoint), body-aware + cross-lingual on, no
  fulfillment memory, seed 20261221. Recorded: composition, gold in
  composition, gold top-1, empty rate, activation + metadata chars.

Asymmetry declared: A may name 5 skills; B's composition is at most 4
and usually 1, and B may abstain (empty). This biases exposure in A's
favour, i.e. against the selector claim. Top-1 is reported for both.

Metrics: **gold exposure rate (primary)** = A gold-in-top5 / B
gold-in-composition; top-1 rate; mis-selection rate = 1 − top-1 rate
(empty counts as mis-selection for B, unparseable/empty for A);
per-task context cost in chars (A: listing chars; B: activation chars)
and A prompt tokens. Task quality is **not** measured; no human
scoring. Routing and cost only.

Retries: an A cell retries up to 3 attempts on API error or unparseable
reply; a still-empty cell counts as a miss and is flagged. HTTP 429
stops the run with checkpoint saved (resume does not re-ask completed
cells). No parameter tuning, no re-runs of completed cells; a design
change requires a new preregistration.

## Hypotheses and decision rules (frozen)

- **H1:** on the primary set, A's exposure falls as N grows
  (91 → 250 → 524) while B's stays roughly flat; the curves cross at
  some N*.
- **H2:** A's per-task context cost grows ~linearly in N; B's is
  roughly constant.
- **Falsification line:** if at N=524 A's primary exposure is still
  ≥ B's, the "scale insurance" claim is withdrawn; SkillsEco's
  remaining unproven lines are ledger / quarantine / evaluation-cost
  amortization.
- If B already leads at N=91, or the crossing is between measured
  tiers, N* is reported as the bracketing interval, not interpolated
  as a point estimate. If no crossing occurs by N=524, the conclusion
  is "in the measurable range the selector does not pay" — no
  extrapolation beyond 524.
- Results are committed either way; nulls reported as nulls.

## Limitations declared in advance

- One model stands in for "native discovery"; a stronger host model
  shifts A's curve up, a weaker one down. The listing format
  (name: description, shuffled) approximates, not replicates, any
  specific host's skill index.
- Primary n=29: one task ≈ 3.4pp. The curve can show large effects
  only; "not demonstrated at this n" ≠ "no effect".
- Distractors are English public skills; growing the owner's
  population with similar Chinese skills might degrade A (and B)
  differently. Description quality is confounded with scale in the
  secondary set (core descriptions are weaker than own).
- Exp 004 tasks are author-constructed (upper-bound caveat carries
  over); Exp 003 body-only tasks are heading-derived proxies.
- Whether exposure converts to better outcomes remains unmeasured
  (Exp 005 human scoring still pending; this experiment does not
  substitute for it). Real users' population-size distribution is
  unknown, so even a found N* does not say how many users sit right of
  it. The 45-day external-signal deadline (~2027-02-01) is unchanged.
