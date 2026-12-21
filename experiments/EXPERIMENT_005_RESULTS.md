# Experiment 005 — Machine-side results (human scoring pending)

Status: **run complete, conclusion pending human blind scoring**
(2026-12-21). Protocol: `docs/EXPERIMENT_005.md` (preregistered).
Human scoring is a hard requirement; the LLM-judge numbers below are
reported for completeness and are **not** the conclusion.

## Setup as run

- Arms: A normal workflow (native skill discovery), B SkillsEco
  selection `--no-memory`. **Arm C dropped before the run** per the
  preregistered condition: with the ledger frozen at 47 entries,
  B and C selections were identical on 19/20 held-out tasks; the sole
  difference added one quarantine-trial skill on one task and changed
  no gold hit. Memory value remains untested, not refuted.
- Tasks: `experiments/tasks_005.jsonl` — 20 held-out (10
  strong-process, 10 weak-process, stratum and gold labels frozen
  before selector output was seen; sha256
  `acbaab07959accf58c44a489ba5447317ea6ea4f94bbe2481ac789ea67846aae`)
  plus 4 calibration tasks (2 run as harness check, not scored).
  Task instances are embedded-material tasks, disjoint from Exp 001.
- Population: live custom-skills population, 91 SKILL.md files
  (snapshot hash recorded in run notes); selector on TF-IDF fallback
  path with body-aware + cross-lingual scoring (post-Exp-004).
- Isolated run per cell, same model/host; outputs stripped of arm
  metadata, shuffled (seed 20261221) into blind codes E5-01..E5-40
  for human and LLM judging. Raw records:
  `experiments/results_005.jsonl`.

## Routing (diagnostic 1)

| Stratum | hit@1 | hit@5 | empty | false top-1 |
|---|---|---|---|---|
| strong | 7/10 | 7/10 | 1 | 2 |
| weak | 7/10 | 7/10 | 2 | 1 |
| all | 14/20 | 14/20 | 3 | 3 |

Routing is comparable across strata (H2 contrast not confounded by
routing), and far above Exp 001's 0.025. But native discovery in
arm A read the gold skill on **19/20** tasks (strong 9/10, weak
10/10), versus B exposure to gold on 14/20. On this population,
where skill names are descriptive and tasks often name the style or
process, the host's native discovery out-routes the selector. This
is a finding about the baseline, not a selector bug per se: the
selector must beat a strong native baseline, not a vacuum.

Median B activation: 3,135 chars. Median deliverable: A 294 chars,
B 372 chars. Median run duration: A 9.5s, B 9.5s (agent-seconds
A 223, B 218; tokens not exposed by host, marked missing).

## Process adherence (diagnostic 2, strong stratum, blind-scored)

Step-level adherence against pre-extracted checklists:
A mean 0.950, B mean 0.975 (10 tasks each). Adherence is near
ceiling in both arms — the tasks themselves prescribe the process
in their constraints, so adherence cannot separate the arms here.
Exposure (skills read) is reported separately in the raw records
and is not adherence.

## Verification scope (diagnostic 3)

Self-reported verification actions (recomputation, test runs, date
checks, length checks) were non-empty in: strong A 6/10, B 6/10;
weak A 5/10, B 4/10. Verification was mostly cheap recomputation;
no arm showed a verification-scope advantage. Whether verification
caught errors before delivery was not separately observable in most
cells — recorded as a measurement limit, not imputed.

## Outcomes (LLM judge only — not the conclusion)

| Stratum/arm | criteria mean | overall median | partial (<1) |
|---|---|---|---|
| strong A | 0.980 | 5.0 | 1/10 |
| strong B | 0.980 | 5.0 | 1/10 |
| weak A | 0.975 | 4.0 | 1/10 |
| weak B | 1.000 | 5.0 | 0/10 |
| all A | 0.978 | 4.5 | 2/10 |
| all B | 0.990 | 5.0 | 1/10 |

Criteria are at ceiling in both arms (paired criteria differences
are 0 on 19/20 tasks). Against the frozen practical bar, the judge
numbers alone would literally clear the "overall median +0.5 with
criteria in same direction" branch overall, driven by the weak
stratum — the opposite stratum pattern from H2. **No hypothesis is
declared supported or refuted until human blind scores land**;
judge–human disagreement will be reported with them.

## Evaluation cost (H4)

- Run cost: 441 agent-seconds total (40 cells).
- Machine evaluation: LLM judging 53 agent-seconds + adherence
  scoring 22 = 75s, i.e. ~15% of machine-side total.
- Human evaluation: estimated ~80 minutes (40 outputs × ~2 min),
  not yet spent. Including that estimate, evaluation is ~92% of
  total experiment cost — inside acumen's 86–98% band, and driven
  almost entirely by human judging, not machine judging. Final H4
  number will use measured human minutes.

## Deviations and limits

- Arm C dropped (above, preregistered condition).
- Calibration: 2 of 4 calibration cells run as harness check.
- Embedded-material tasks, not the user's real workflow; task
  wording often names the process/style, inflating native discovery
  and adherence ceilings. n=20 detects only large effects.
- Single model/host/population; no generalization claimed.
- Tokens and human minutes: missing until human scoring completes.
