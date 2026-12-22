# Experiment 016 preregistration — non-uniform hub budget, trigger segment only

Date: 2026-12-22. Written and committed before running.

Background: Magpie's skill router compresses the catalogue uniformly
(80/40/20 chars per skill, then names only, 1024-byte budget). At this
population the uniform tiers collapse to names-only, and ~half the names
are opaque to an outside model (ljg-* family, *-writing style engines,
pinyin/coined names) — trigger words are lost in segment 1 (deciding
whether to load the hub), not segment 2 (choosing from the hub body).
Quantification: 2026-12-22 compression-loss note (68-skill active set:
20-char tier = 2,865B = 2.8x budget; names-only = 1,023B).

Proposition: non-uniform allocation of the same 1024 bytes — fold
families (ljg-*, *-writing, other prefix/suffix families >=3) to free
budget, spend it only where the model cannot guess: description-derived
glosses for opaque names and family entries; descriptive names stay
names-only at zero extra bytes — improves segment-1 trigger quality
vs uniform names-only.

Arms (same 92-skill active population as Exp015, same 40 Exp012
holdout tasks, implicit phrasing, gold known):
- A UNIFORM: current hub_description (family-folded names tier).
- B NONUNIFORM: hub_description_nonuniform (fold + opaque gloss),
  resident <= 1024 bytes. Glosses derive from skill descriptions
  only, never from the task set.
- C NATIVE-FLAT: full name+description catalogue (reference ceiling,
  resident ~20.5k chars).

Measurement (segment 1 only): live model (gemini-2.5-flash via the
registered Gemini connector; fresh context, no skill list of its own)
receives one arm's resident catalogue text + the 40 tasks, and for
each task answers: load (would you consult this catalogue/hub for
this task?) and pick (the one skill name you expect to find/use, or
null). One batched call per arm. Metrics: load rate, pick==gold rate.
Segment 2 (choosing from full hub body) is not measured.

Criteria (fixed now):
- H1: B resident bytes <= 1024.
- H2: B pick==gold rate >= A pick==gold rate + 0.10 (4 tasks), and
  B load rate >= A load rate.
- If H2 fails, the non-uniform allocation proposition is withdrawn
  (hub stays uniform/opt-in) and the failure is reported, not tuned
  away on this task set. Gloss length/allocation parameters are set
  from the budget arithmetic before seeing model answers.

Limitations stated upfront: single model, single batched run per arm,
temperature uncontrolled, Gemini trigger behavior is a proxy for (not
identical to) Claude's; all 40 tasks have a gold skill, so load rate
has no false-positive arm.
