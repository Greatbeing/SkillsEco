# Experiment 016 results — non-uniform hub budget, trigger segment only

Date: 2026-12-22. Preregistration: EXPERIMENT_016_PREREGISTRATION.md
(committed before running). Runner: run_experiment_016.py;
raw: results_016.json. Population: 92 active skills; tasks: 40
Exp012 holdout tasks (implicit phrasing, gold known). One batched
gemini-2.5-flash call per arm; segment 1 only (load + expected pick).

| Arm | Resident bytes | Load rate | pick==gold |
|---|---|---|---|
| A UNIFORM (family-folded names) | 980 | 1.000 | 17/40 = 0.425 |
| B NONUNIFORM (fold + member tokens + opaque gloss) | 1024 | 1.000 | 28/40 = 0.700 |
| C NATIVE-FLAT (reference ceiling) | 33,013 | 0.975 | 37/40 = 0.925 |

Criteria:
- H1 (B <= 1024 bytes): **pass** (exactly 1024).
- H2 (B pick >= A pick + 0.10 and B load >= A load): **pass**
  (+0.275, load equal). The non-uniform allocation proposition
  stands; `skillseco hub --nonuniform` ships as opt-in.

Where the gain came from: A's misses concentrate in folded families
(15 of 23 misses are ljg-* golds the model could not name from
`ljg-*(26)` alone, defaulting to deep-research/active-learning).
Restoring family member tokens (ljg 26/26, *-writing 12/17 within
budget; remotion-*(14) got none — budget exhausted) recovered most
of them. B's remaining misses: 2 within-family confusions
(ljg-teach->ljg-is, ljg-read->ljg-classic — segment-2 territory),
2 remotion picks left at family level, and descriptive-name
near-neighbors (grilling/grill-me etc.) that even native-flat
misses (h29). Opaque glosses applied: cangjie, monid, reelcue, tdd,
find-skills (12-char description-derived).

Honest bounds: single model (Gemini proxy, not Claude), single
batched run per arm, temperature uncontrolled; all 40 tasks have a
gold, so load rate 1.0 has no false-positive arm — load is
uninformative here, pick carries the signal. B at exactly 1024/1024
bytes means any population growth truncates family tokens further
(*-writing already 12/17); the allocation order (largest family
first, 25% gloss reserve) is a budget-arithmetic choice, not tuned
on answers. Native-flat still wins pick (0.925) at 32x the resident
bytes — non-uniform hub closes ~55% of the uniform->native pick gap
for +44 bytes over uniform.

Implication: uniform compression (Magpie-style tiers) loses trigger
precision mainly by folding away identity; spending the same bytes
non-uniformly — identity where the name is opaque, nothing where it
is descriptive — recovers most of it. This is a directory-layer
result, not a selection result: the model still chooses.
