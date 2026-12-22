# SkillsEco: From Skill Ecosystem Management to Better Human–AI Outcomes

> Strategic review and development direction  
> Repository: [Greatbeing/SkillsEco](https://github.com/Greatbeing/SkillsEco)  
> Review baseline: `main` at `71f21bda1cb2d571fd26d8dc815d8c48abb56134` (2026-12-21)  
> Status: proposal; this document does not authorize implementation, deployment, or production changes.

## Executive thesis

SkillsEco should not optimize for the number of Skills it manages, the sophistication of its ecosystem graph, or the complexity of its selection algorithm.

Its ultimate purpose is to improve **human–AI collaboration and the quality of the outcomes that collaboration produces**.

The central product question is:

> Given a concrete human goal, how can a system organize people, models, tools, knowledge, Skills, and experience so that the task is completed with better quality, lower cost, less elapsed time, lower human cognitive burden, and acceptable risk?

Skills are an important capability carrier today, but they are not the final abstraction. The long-term system may need to reason about MCP tools, APIs, agents, models, memories, workflows, and human expertise as well.

This is a strategic direction, not a claim that the current prototype already supports those resource types.

## 1. Current repository assessment

At the review baseline, SkillsEco is a Python CLI and library prototype with a broader lifecycle than a basic Skill router.

| Area | Current capability | Assessment |
|---|---|---|
| Registry | Scans Skill roots, detects duplicate names, extracts descriptions and trigger terms, supports overlays and origin metadata | Useful inventory foundation; host-level availability is not fully observable |
| Selector | Relevance-based selection, composition, budget constraints, exploration, contextual fulfillment credit, quarantine handling, lineage-aware selection | Technically substantive; selection quality still needs independent task-level evaluation |
| Ledger | Separates selection events from evaluations, links outcomes to run IDs, records actual composition and optional baseline references | Important evidence-integrity foundation; capture remains partly manual |
| Policy | Produces promotion, demotion, retirement, and quarantine-related proposals | Governance proposals, not autonomous lifecycle management |
| Network | Represents multiple Skill relationships, including lineage | Valuable for diagnosis and research; not yet demonstrated as a primary user benefit |
| Breed | Creates offspring scaffolds from evidence-qualified parent combinations | Interesting hypothesis; evidence is still narrow and some attribution is approximate |
| Quarantine | Restricts unproven self-generated Skills and supports controlled trials | A meaningful defense against declared-origin skill floods; not a complete defense against mislabeling |

### 1.1 Engineering status

- PR #1 (evidence integrity) and PR #2 (MVP integration) are merged.
- The repository has published releases through v0.2.2.
- The main branch CI workflow covers Ubuntu and Windows across Python 3.10–3.13.
- The repository contains field notes and experiments on ecosystem management, quarantine, and offspring formation.

These are engineering milestones. They do **not** establish that SkillsEco improves end-to-end human–AI outcomes in representative use.

### 1.2 What the existing experiments establish—and what they do not

The repository's experiments are useful because they state mechanisms, controls, and limitations rather than presenting features as proof.

- The quarantine experiment supports the claim that declared self-generated Skills with broad triggers can distort selection, and that a quarantine lane can reduce that effect in the tested setup.
- The offspring experiment provides preliminary evidence that a compact offspring Skill can preserve the tested behavior of its parent combination on a small set of synthetic bug-fixing tasks.
- The evidence ledger makes selection and fulfillment traceable and permits explicit same-task baseline linkage.

The evidence remains bounded by the documented conditions: small samples, synthetic or narrowly scoped tasks, single-model execution in some tests, imperfect attribution, and dependence on declared provenance. These results should not be generalized beyond their tested settings.

## 2. The main gaps

### Gap A — Selection is not yet outcome optimization

The current selector primarily uses Skill names, trigger descriptions, extracted trigger terms, relevance scores, contextual fulfillment credit, roles, budget, quarantine status, and lineage.

The registry records Skill content size and extracts metadata from Skill files, but current ranking does not deeply interpret the full operational body of each candidate Skill.

This creates a testable hypothesis:

> For some tasks, body-aware understanding of a Skill's instructions, prerequisites, inputs, outputs, and constraints may improve selection over metadata-only retrieval.

Do not assume this is true. Measure it against the existing baseline before adding a more expensive retrieval stage.

### Gap B — Fulfillment feedback is not reliably captured at the host boundary

The current workflow can link a selection event to a later evaluation, but it does not independently observe every host-side Skill load or actual execution.

Consequences include:

- missed records when an agent forgets to record an outcome;
- inaccurate actual-composition records if the agent reports the recommendation rather than what ran;
- incomplete environment information;
- potential self-evaluation bias.

A future adapter should capture observable events from one chosen host integration, while keeping human correction possible. It should not claim that a Skill was used merely because it was recommended or loaded.

### Gap C — Task-level evidence is not yet a repeatable benchmark

Skill-level success counts are not enough to establish user value.

The system needs a task-level evaluation protocol that can compare:
- the user's normal workflow without SkillsEco;
- SkillsEco selection without fulfillment memory;
- SkillsEco selection with fulfillment memory.

The evaluation should measure output quality, time, resource use, human review burden, and risk. Model self-evaluation must not be the sole judge.

### Gap D — Registry presence is not the same as usable capability

A file can exist without being discoverable by a host, loadable by an agent, actually invoked, or useful to the task.

The lifecycle should distinguish at least:

1. file exists;
2. registry discovers it;
3. host recognizes it;
4. agent can load it;
5. agent actually invokes it;
6. invocation contributes to a validated outcome.

This distinction should inform future telemetry and diagnostics.

### Gap E — Ecosystem complexity may be advancing faster than evidence

Network analysis, breeding, lineage, and quarantine are differentiating research directions. However, more ecosystem machinery is not automatically more user value.

Avoid expanding evolutionary algorithms, causal attribution, or graph complexity until an experiment demonstrates that the added mechanism improves task outcomes enough to justify its complexity.

## 3. Strategic positioning

SkillsEco should not attempt to win by being:
- the largest Skill catalogue;
- another installation or distribution marketplace;
- a generic Skill search engine;
- a complete Agent runtime;
- a universal orchestration platform.

Those are broad and increasingly platform-native categories.

A more defensible direction to investigate is:

**Cross-task, evidence-based capability evaluation and adaptation for human–AI work.**

Other systems may help users find, install, or invoke capabilities. SkillsEco should aim to learn which capabilities and collaboration patterns work, for which task conditions, with which models and environments, and at what cost.

This positioning must be validated with actual users and competing workflows. It is a strategic hypothesis, not yet a proven market moat.

**Decided 2026-12-22 — the selection loop (corrected same day).** After
Exp 001/005/006/012 (selector value not demonstrated; native discovery
19/20 vs selector 14/20; evaluation ~92% of experiment cost; no scale
crossover at 91/250/524; tuned defaults falsified on holdout), an initial
decision fixed positioning as selling evaluation amortization. Corrected
the same day: those experiments falsify single-task selection, not
selection itself — global ledger credit beat no-ledger selection
(B−A = +0.521), the loop's first positive signal. Positioning is the
whole loop — selection → fulfillment → credit → self-organization — with
evaluation amortization (fulfillment ledger + quarantine lane +
fulfillment capture) as the mechanism that keeps feedback cheap, the
selector as its auditable entry point, and negative selection
(`skillseco audit`) as the veto side. Assessment, unproven parts, and
falsification lines: docs/SELECTION_LOOP.md. What remains unvalidated is
external demand — the 45-day external-signal line.

## 4. A better objective function

The product should optimize outcomes, not Skill activity.

A conceptual utility function is:

```text
Utility = f(
  output_quality,
  elapsed_time,
  resource_cost,
  human_cognitive_burden,
  reliability_and_risk
)
```

A simplified weighted form can be used for a particular experiment:

```text
U = Q - λt·T - λc·C - λh·H - λr·R
```

Where:
- `Q`: independently assessed task-output quality;
- `T`: elapsed time;
- `C`: resource cost, such as tokens, tool calls, or API spend;
- `H`: human effort spent prompting, supervising, reviewing, correcting, and coordinating;
- `R`: risk, including factual error, unsafe action, failure, and negative transfer;
- `λ`: task-specific weights.

Do not collapse every task into one universal score. Report the component metrics as well as any composite score. A high-stakes task may prioritize reliability; a routine drafting task may prioritize time and review burden.

## 5. Proposed development roadmap

### P0 — Establish an outcome-oriented experiment baseline

**Priority: immediate**

Research question:

> Does SkillsEco improve human–AI task outcomes compared with the user's normal workflow, and does fulfillment memory add measurable value?

Use three arms:

| Arm | Workflow | What it tests |
|---|---|---|
| A | Normal workflow without SkillsEco selection | Value over the user's existing baseline |
| B | SkillsEco selection without fulfillment memory | Value of selection itself |
| C | SkillsEco selection with contextual fulfillment memory | Incremental value of feedback |

Keep model, host, task, Skill versions, context budget, and other relevant conditions as constant as practical. Randomize execution order where possible. Separate calibration tasks from held-out evaluation tasks. Have outputs assessed blind to arm where feasible.

Measure:
- task-specific quality against predeclared acceptance criteria;
- elapsed time;
- token, tool, and monetary cost where observable;
- human review, correction, and coordination effort;
- failure, rework, and negative transfer;
- missing or uncertain telemetry.

A small initial set (for example, 10 calibration tasks and 10 held-out tasks) is a feasibility pilot, not a statistically conclusive benchmark. Increase sample size and task diversity before making broad claims.

**Minimum deliverables**
- `docs/EXPERIMENT_001.md`: preregistered protocol;
- `experiments/tasks.jsonl`: tasks, task types, constraints, and acceptance criteria;
- a selector ablation option to disable fulfillment memory without disabling unrelated safety controls;
- a small runner or documented manual execution protocol;
- a report generator that preserves raw observations and reports sample sizes;
- tests proving that the ablation changes only the intended input.

**Success criterion:** a repeatable, practically meaningful improvement in quality, efficiency, or human effort without unacceptable regression in other dimensions.

### P1 — Test body-aware retrieval

**Priority: high, experiment before implementation**

Compare:
1. metadata-only retrieval (current baseline);
2. body-aware reranking over a small candidate set.

Test whether Skill instructions, prerequisites, input/output contracts, and constraints improve candidate relevance and reduce harmful selection.

Measure:
- recall of expert-identified relevant Skills;
- top-k precision or task-level selection accuracy;
- downstream task quality;
- latency and context/token cost;
- false-positive and negative-transfer rates.

Only implement a second retrieval stage if it provides meaningful net value over the existing approach. Do not build a large retrieval infrastructure or train a model at this stage.

### P2 — Add low-friction fulfillment capture for one host

**Priority: high after P0**

Choose one host based on actual usage and integration feasibility. Do not attempt universal host coverage first.

The adapter should:
- capture selection and observable load/invocation events separately;
- preserve the `run_id` chain;
- record actual Skill identifiers and versions where observable;
- record model and harness metadata;
- allow the user to correct the record;
- distinguish observed facts from inferred facts;
- support opt-out and sensitive-data exclusion.

A recommendation, load event, or tool call must not automatically be treated as successful fulfillment.

### P3 — Improve registry truthfulness and operational reliability

**Priority: medium**

Use the five-month field case as a source of concrete test cases. Prioritize:
- stricter and better-tested frontmatter parsing;
- Skill content hashes and drift detection;
- configurable ignore patterns;
- host compatibility and loadability diagnostics;
- simulation of host-side description truncation;
- dormant-Skill indicators based on trustworthy exposure data.

Historical usage counts should remain distinct from successful fulfillment outcomes. Imported usage telemetry must not be silently converted into success evidence.

### P4 — Explore human–AI task allocation

**Priority: research track; not immediate implementation**

Once task-level evidence and host-side observations are available, study when:
- AI should execute independently;
- a human should provide judgment or approval;
- the system should ask a clarifying question;
- human and AI should work iteratively;
- the system should stop rather than continue tool use;
- a human correction should update future collaboration.

The objective is not maximum autonomy. It is the best division of labor for the task, considering quality, cost, risk, and human effort.

## 6. Evolving the core abstraction carefully

The current domain model centers on Skills. That is appropriate for the current prototype.

Over time, consider an abstraction ladder:

| Current concept | Potential future concept |
|---|---|
| Skill | Capability |
| Skill composition | Collaboration pattern |
| Skill fulfillment record | Collaboration outcome |
| Skill credit | Contextual capability value |
| Skill selection | Human–AI task orchestration |
| Skill breeding | Validated workflow formation |

A capability may be supplied by a Skill, MCP tool, API, agent, model, memory, workflow, or human expert.

Do not perform a premature rewrite. First identify a real use case that cannot be represented cleanly by the current Skill model. Then introduce the smallest compatible abstraction, preserve backward compatibility, and validate it with an experiment.

## 7. Non-goals for the next iteration

To protect the project from scope expansion, the next iteration should not:
- introduce a database or cloud service;
- build a universal Agent framework;
- train or fine-tune a model;
- implement broad multi-host telemetry;
- add complex evolutionary or graph algorithms without evidence;
- automatically promote, retire, or delete user Skills;
- claim causal improvement from small observational samples;
- optimize for Skill count, graph size, or feature count as success metrics.

## 8. Evidence and decision gates

Every substantial feature should pass the following gates:

1. **Problem evidence:** a real user or workflow exhibits the problem.
2. **Baseline:** current behavior and its limitations are measured.
3. **Mechanism hypothesis:** explain why the proposed change should improve outcomes.
4. **Controlled test:** isolate the change and compare against a credible baseline.
5. **Trade-off assessment:** include latency, cost, reliability, and human effort.
6. **Adoption evidence:** establish that the workflow is usable and worth repeating.
7. **Decision:** ship, revise, defer, or remove based on evidence.

A feature is not successful merely because its unit tests pass. Unit tests establish implementation correctness; task experiments establish performance; user research and repeated use establish product value.

## 9. Immediate execution sequence

The recommended next sequence is deliberately narrow:

1. Freeze the current v0.2 behavior as the experiment baseline.
2. Inspect and test the selector's current ledger-memory path.
3. Add a narrowly scoped no-memory ablation switch and unit tests.
4. Write and review the Experiment 001 preregistration before running it.
5. Select representative tasks and define acceptance criteria before execution.
6. Run the three arms under controlled conditions.
7. Publish results, including null results and limitations.
8. Decide whether body-aware retrieval or host-side capture is the next highest-value engineering investment.

Do not implement P1–P4 in parallel before the P0 results are understood.

## 10. Final strategic principle

The long-term value of SkillsEco is not that it manages an increasingly elaborate ecosystem of Skills.

Its value will be demonstrated if it helps people and AI form better working relationships: choosing the right capabilities, assigning work to the right participant, learning from actual outcomes, and producing better results with less wasted effort.

**The north-star metric is improved human–AI task outcomes—not the size or complexity of the ecosystem.**

The development process itself should remain the validation process: every architectural idea must eventually face a real task, a measurable baseline, and an honest result.

## 11. External evidence update (2026-12-21)

Two external results, reviewed after Exp 001–004, bear directly on this
roadmap. They are cited as evidence; their diagnostic structure is
borrowed, their content is not reproduced.

### 11.1 Skill libraries help conditionally, not categorically

*When Skill Libraries Help Coding Agents* (arXiv:2612.26833) reports, on
500 SWE-bench Verified tasks, one library improving success 76.4% →
79.0% (not significant) and another reaching 89.2% (+12.8pp,
significant), with only 9 of 54 settings improving significantly. Their
three diagnostics — skill routing, process adherence, verification
scope — found agents following process more without correctness
following automatically.

Consistency with our results: Exp 001's null (selection value not
demonstrated; +0.5 overall median with flat criteria attainment, noise
≥ effect) is the local instance of their non-significant case, not an
anomaly. Our routing repairs (Exp 002–004: hit@5 0.025 → 0.575
body-aware; cross-lingual 0.148 → 0.852 upper bound) address the first
diagnostic only. Adherence and verification scope were uninstrumented
in Exp 001; the post-hoc diagnostic review in
`experiments/EXPERIMENT_001_RESULTS.md` now records what the raw data
can and cannot say about them.

Difference / open question: the significant library in that study is a
strong-process library (prescribed workflows and gates), while our
population is weighted toward writing and cognition skills with weak
process enforcement. Whether enforcement strength is the operative
variable — our H2 in `docs/EXPERIMENT_005.md` — is a hypothesis their
contrast suggests and our data has not yet tested.

### 11.2 Evaluation is the expensive part of skill improvement

*acumen: optimizing package-specific agentic skills*
(arXiv:2612.27552) reports one-shot skill generation giving no
significant gain (54% no-skill → 59%/57% first drafts), failure-driven
iteration reaching 93% held-out for one model (62% for another) at
unchanged per-run cost, but ~$322 per optimization loop, 86–98% of it
repeated agent evaluation rather than authoring.

Consistency with our position: this is the cost-side version of
SkillsEco's premise. Generation is cheap; knowing whether a skill
works is not. A fulfillment ledger plus quarantine lane only earns its
keep if it converts evaluation from a dedicated $322 loop into a
by-product of ordinary use — which is precisely what P2 capture is for,
and why P2's six owner decisions (event source, default on/off, task
text handling, retention, outcome grading, version identity) gate real
value rather than polish.

Difference / caution: acumen optimizes single package-specific skills
against a fixed task suite; SkillsEco manages a population across
open-ended tasks. Their 93% is not a target we can import, and their
cost share may not transfer to our scale — Exp 005 H4 measures our own
evaluation cost share instead of assuming theirs.

### 11.3 Roadmap consequence

No change to the §9 sequence's logic; one change to its instrumentation.
The next outcome experiment (Exp 005, preregistered in
`docs/EXPERIMENT_005.md`) carries routing / adherence / verification as
process metrics beside outcome metrics, stratifies by process
enforcement, and accounts evaluation cost explicitly. P2 remains the
amortization mechanism; Exp 005 prices the problem P2 must solve.


### 11.4 Decision update (2026-12-22)

Exp 005/006/012 have since run. Native discovery beat the selector
(19/20 vs 14/20 gold exposure), evaluation was ~92% of total cost, no
population-size crossover appeared (91/250/524), and five tuning rounds
that reached in-sample exposure 1.000 scored 0.775 on a preregistered
40-task holdout — below the 0.85 bar, defaults reverted. P2 capture
(capture-sync/report, opt-in) and negative selection (`skillseco audit`)
are merged. Positioning decided and corrected same day: the selection
loop (selection → fulfillment → credit → self-organization), with
evaluation amortization (ledger + quarantine + fulfillment capture) as
its mechanism and the selector as entry point — see
docs/SELECTION_LOOP.md for the assessment and Exp 013 falsification
lines. Next evidence gate is external: fulfillment signals from users
outside the author's population within the pre-registered 45-day line.
