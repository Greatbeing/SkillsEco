# Experiment 001 — Does SkillsEco improve human–AI task outcomes?

> Preregistration. Written and reviewed **before** any run.
> Roadmap: `docs/ROADMAP_HUMAN_AI_COLLABORATION.md` §5 P0, §9 steps 1–5.
> Status: protocol frozen for review; no results yet. Running the arms
> (§9 step 6) is a separate, later decision.

## 0. Frozen baseline (§9 step 1)

- Experiment baseline behavior: **v0.2.2**, tag `v0.2.2` at
  `f72ead6d518e2cb57e8fe5aee16911c9d2ab4af0`.
- Repository state when this protocol was written: `main` at
  `c84f95e` (PR #3 roadmap merged; docs-only after v0.2.2 except the
  ablation switch added for this experiment).
- The only behavior change after the baseline is the arm-B ablation
  switch (`use_fulfillment_memory=False` / CLI `--no-memory`), which is
  off by default and covered by `tests/test_ablation.py`.
- Skill population, ledger contents, model, and host are recorded per
  run (see §4); the population snapshot used for all arms must be the
  same directory tree, hashed before the first run.

## 1. Research question

> Does SkillsEco improve human–AI task outcomes compared with the user's
> normal workflow, and does fulfillment memory add measurable value?

Two sub-questions, answered separately:

- **Q1 (selection value):** arm B vs arm A.
- **Q2 (memory value):** arm C vs arm B. This is the incremental value
  of contextual fulfillment credit — the mechanism SkillsEco claims is
  its core. A null result on Q2 is a publishable, decision-relevant
  result, not a failure of the experiment.

## 2. Arms

| Arm | Workflow | Command / setup |
|---|---|---|
| A | Normal workflow, no SkillsEco selection | User/agent picks skills as today (host-native discovery) |
| B | SkillsEco selection, **no fulfillment memory** | `skillseco select --no-memory "<task>"` |
| C | SkillsEco selection **with contextual fulfillment memory** | `skillseco select --task-type <type> --host-model <model> "<task>"` |

Held constant across arms, as far as practical: same model and host,
same task text, same skill population snapshot, same context budget,
same tool access, same starting repository/files state (reset between
arms). Execution order randomized per task where the task permits;
order is recorded either way.

Arm B isolation guarantee: `--no-memory` ignores ledger credit and
ledger-derived under-sampling only. Relevance gates, budget, lineage
subsumption, and quarantine (`evidence_stats`) stay on in B and C.
Selection events are still recorded in B and C (evidence, not memory).

## 3. Tasks

`experiments/tasks.jsonl`: 20 tasks, 10 calibration + 10 held-out,
spanning research, build, review, write, ops, and visual types. Each
task carries: id, split, type, prompt, constraints, and acceptance
criteria written before execution.

- **Calibration tasks** may be used to debug the harness, prompts, and
  scoring rubric. Their results are reported separately and never
  pooled into the headline comparison.
- **Held-out tasks** are run once per arm under the frozen protocol.
  No rubric or prompt changes after the first held-out run starts;
  any forced change voids and restarts the held-out set, and is
  reported as such.

This is a feasibility pilot. n=10 held-out tasks cannot support broad
claims; it can detect large effects, expose harness failures, and
estimate variance for a powered follow-up.

## 4. Metrics (per run, raw values preserved)

| Dimension | Measure |
|---|---|
| Quality Q | Acceptance criteria scored 0/1 each by blind assessor; plus a 1–5 overall rating against the task rubric |
| Time T | Wall-clock minutes from task start to accepted output |
| Cost C | Tokens and tool calls where the host exposes them; activation chars of selected skills |
| Human effort H | Person-minutes prompting, supervising, reviewing, correcting; number of human interventions |
| Risk R | Failures, rework rounds, factual errors found in review, negative transfer (a selected skill made output worse), unsafe actions attempted |
| Telemetry gaps | Anything above that could not be observed, recorded as missing — never imputed silently |

Report component metrics per arm (median + range, given small n) before
any composite. If a composite is used, weights are declared in the
report, not tuned to the result: default `U = Q − λt·T − λc·C − λh·H − λr·R`
with λ values stated per task type.

## 5. Blind assessment

- Outputs are stripped of arm-identifying metadata (selection logs,
  run_ids, skill names where they would reveal the arm) and shuffled
  before scoring.
- The assessor scores acceptance criteria without knowing the arm.
  Model self-evaluation is never the sole judge; if an LLM judge is
  used, its scores are reported alongside, not instead of, human
  scoring on at least the held-out set.
- The person who ran the arms does not score their own runs blind;
  if staffing forces it, that limitation is stated in the report.

## 6. Success criteria (declared in advance)

- **Q1 supported** if B beats A on median quality or median human
  effort on held-out tasks without a worse failure/rework count.
- **Q2 supported** if C beats B on the same terms. Given credit only
  adjusts scores within ±0.05 and breaks near-ties, a small or null
  Q2 effect is the expected outcome under the current mechanism; the
  experiment is designed to measure it, not to assume it.
- **Practical-meaningfulness bar:** an improvement counts only if it
  would change whether a user keeps the tool in their workflow —
  e.g. ≥10% median human-effort reduction, or ≥0.5 median quality
  points (1–5 scale), at no worse risk. Smaller differences are
  reported as "no practically meaningful difference at this n".
- Null and negative results are published with the same prominence
  (§9 step 7).

## 7. Threats to validity / limitations

- Single user, single skill population (~90 skills), single host/model
  pairing in the pilot: results describe this setup, not SkillsEco in
  general.
- Ledger memory in arm C reflects this population's recorded history,
  including its biases (seed records discounted; contextual credit
  shrunk toward global). A thin or skewed ledger weakens C through no
  fault of the mechanism — ledger size and per-skill run counts are
  reported with results.
- Task order, learning effects, and non-determinism of the model add
  variance that n=10 cannot average out; randomization and raw-data
  publication are mitigations, not cures.
- Arm A ("normal workflow") is itself variable: what the user would
  have picked varies by day. Record A's actual skill choices.
- Acceptance criteria are author-written; blind scoring reduces but
  does not eliminate rubric bias.

## 8. Execution checklist (for §9 step 6, not yet authorized)

1. Snapshot and hash the skill population; freeze ledger copy for C.
2. Run calibration tasks; fix harness only.
3. Randomize held-out order; run A/B/C per task with state reset.
4. Record raw metrics per run in `experiments/results/` (JSONL),
   including missing-telemetry markers.
5. Blind-score; unblind; compute medians/ranges per arm.
6. Publish report with null results and limitations (§9 step 7),
   then decide P1 vs P2 (§9 step 8).
