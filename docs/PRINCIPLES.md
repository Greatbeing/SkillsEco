# SkillsEco: design principles

**English** | [中文](PRINCIPLES.zh-CN.md)

> This document constrains engineering decisions. If an implementation
> conflicts with a principle, record the trade-off explicitly instead of
> using the principle as a slogan.
> Last updated: 2026-12-19

## 1. Start from real tasks

- Real tasks are the basic setting for selection, evaluation, and experiments.
- Skill names, download counts, install counts, and author reputation do not substitute for fulfillment evidence.
- Do not build mechanisms users do not need in order to display complex-systems theory.
- Identify the frequent, expensive, or high-risk decision points in the user's workflow first; then decide whether to build a feature.

## 2. Establish a traceable loop first

Every selection must link to an actual run. Distinguish at least:

- `run_id`: unique identifier of one task execution;
- `task`: task description and necessary structured labels;
- `environment`: model, host, version, resource budget;
- `recommended_capabilities`: what the system recommended;
- `actual_capabilities`: what execution actually used;
- `outcome`: result and the basis for judging it;
- `costs`: context, tokens, time, money, and human review burden;
- `baseline`: a comparable control result;
- `feedback_provenance`: whether feedback came from the user, an evaluator, or automatic observation.

A recommendation is not an execution fact; an execution fact is not success; success does not necessarily mean the capability added an increment.

## 3. Evaluate increments, not isolated success

- When evaluating a capability, compare "with it" against a reasonable baseline where possible.
- When evaluating compositions, compare single capability, static composition, and dynamically selected composition.
- When evaluating the system, report task quality, resource use, human review burden, and negative transfer together.
- Without a credible baseline, label data observational; do not make causal attributions.
- Do not rank success rates across different difficulties and environments directly.

## 4. Preserve diversity and exploration

In complex environments, the historical optimum is not the future optimum.

- While exploiting known-effective capabilities, keep exploration budgeted and bounded.
- Avoid a single success-rate metric converging the system prematurely.
- Keep uncertainty about low-sample capabilities; do not lightly judge them ineffective.
- Record exploration and its cost; separate exploration returns from routine fulfillment returns.
- When the environment changes, reduce the unconditional dominance of historical records.

Exploration is not randomly stuffing in more skills. It needs an explicit purpose, budget cap, stopping condition, and rollback record.

## 5. Allow competition and synergy

- Capabilities may compete on similar tasks or complement each other across stages.
- Niche overlap is only a candidate signal, not proof of redundancy; compare concrete task performance.
- Composition performance cannot be inferred by simply adding member scores.
- Composition evaluation must record members, order, dependencies, environment, and outcome.
- Record negative transfer, conflict, and redundancy explicitly; do not keep only success cases.

## 6. Local autonomy, unified observation

- Capability units should be independently describable, versionable, and replaceable.
- Selection policy should not require all capabilities to come from one host.
- What is unified is the traceable contract for tasks, execution, feedback, and evaluation — not a forced common internal implementation across hosts.
- Implement only the adapters actually needed now; cross-host compatibility must be proven by real integration tests.

## 7. Reversible, explainable, auditable

- Promotion, demotion, archiving, and retirement first generate proposals.
- Automatic policy application needs an independent enable switch, audit record, and recovery path.
- Every governance recommendation should explain its trigger, sample size, applicable environment, and uncertainty.
- Do not silently delete failure records; append corrections and keep history.
- Do not let a small amount of noisy feedback permanently change a capability's state.

## 8. Data minimization and privacy

- Collect only what evaluation requires by default.
- Task text may contain secrets, personal information, or commercially sensitive material; support redaction, summarization, field-level exclusion, and local storage.
- Without explicit authorization, do not upload raw task content or execution traces.
- Before cross-user aggregation, define anonymization, minimum sample sizes, and re-identification risk bounds.
- Users can inspect, export, and delete local data.

## 9. Simple mechanisms first

- Prefer explainable rules and reproducible statistics.
- Introduce more complex algorithms only when simple methods expose clear limits on real tasks.
- Do not reserve unnecessary architecture for terms like "Shapley", "reinforcement learning", or "knowledge graph".
- Solve data quality, experiment design, and attribution before optimizing models and algorithms.

## 10. Evidence grading

All project documents, reports, and public statements distinguish:

| Level | Meaning | Permitted wording |
|---|---|---|
| Implemented | Code exists and passes corresponding tests | "implemented" |
| Verified | Reproducible result under stated experimental conditions | "verified under those conditions" |
| Observed | Recorded, but without control or causal identification | "observed correlation" |
| Hypothesis | Awaiting experimental test | "hypothesis / to be verified" |
| Vision | Long-term direction | "long-term goal" |

Every performance number states sample size, task scope, model/host environment, baseline, and evaluation method.

## 11. Scope discipline for a solo developer

Priority order:

1. Correct data path;
2. End-to-end traceability;
3. Reproducible baseline experiments;
4. Sustainable external-user feedback;
5. Reproducible selection-effect increments;
6. Only then expand capability types, hosts, and automation.

Do not start large engineering on a later item before the earlier one has evidence. Keep zero dependencies, local-first, and low operational burden unless user needs prove otherwise.

## 12. Philosophical grounding: seeds, manifestation, perfuming, and the strange loop

Core idea: **skills should self-organize, continuously evolve, and
emerge — like an ecosystem.** Every skill has its own niche. This
section records the philosophical grounding of that idea, with sources
checked and analogy separated from claim. It is not evidence:
engineering claims stand or fall on fulfillment records and
pre-registered tests.

### Two sources, stated accurately

#### Yogācāra: seeds, manifestation, perfuming

In Yogācāra (唯识) doctrine, the eighth consciousness,
*ālayavijñāna* (阿赖耶识, the storehouse consciousness), holds all
*seeds* (*bīja*, 种子) — functional differentiations (*功能差别*,
*Cheng Weishi Lun* 成唯识论: "seeds are the functional
differentiations in the root consciousness that directly give rise to
their own fruits"). A seed is not a thing stored in a container;
seed and storehouse are neither identical nor different — the seed
is the storehouse's own capacity to give rise to a manifestation.

When conditions assemble, a seed gives rise to its *manifestation*
(现行): seed gives rise to manifestation (种子生现行). The
manifestation, in turn, *perfumes* (熏习) new seeds back into the
storehouse — precisely, manifestation perfumes seeds (现行熏种子),
leaving dispositions (*vāsanā*, 习气). Classical exposition calls
this the three dharmas and twofold causality (三法二重因果): old
seed, manifestation, new seed, mutually dependent in the same
moment; and seed succeeds seed (种子生种子) across moments. The
shorthand "seeds give rise to manifestation, manifestation gives
rise to seeds" is this loop compressed.

#### Hofstadter: the strange loop

In *Gödel, Escher, Bach* (1979), Douglas Hofstadter coined the
*strange loop*: moving through the levels of a hierarchy and
unexpectedly arriving back where one started — a level-crossing,
self-referential loop (a *tangled hierarchy*). Gödel's
incompleteness construction, Escher's self-drawing hands, and Bach's
canons are his three modalities of a structure referring back to
itself. Hofstadter *proposes* — in GEB and at length in *I Am a
Strange Loop* (2007) — that the self, and consciousness, emerge
from such a loop: symbols in the brain rich enough to twist back
and represent the system that produces them.

Stated plainly: this is an argument built on structural analogy,
not an experimentally established result of modern science, and
critics have long noted the absence of laboratory evidence for it.
SkillsEco borrows the *structure*, not a proof, and claims nothing
about consciousness.

### The mapping

| Yogācāra / GEB | SkillsEco |
|---|---|
| Seed (种子), latent capacity in the storehouse | A registered skill or memory: latent capability, with its contract and credit |
| Manifestation (现行), seed actualized when conditions assemble | Activation: a task selects a skill/memory subset into the context budget and the host executes |
| Perfuming (熏习), manifestation leaves dispositions | Fulfillment accounting: outcome, baseline, and review burden written back as credit — gain and regression alike |
| Storehouse consciousness (阿赖耶识), holding all seeds | The population registry + fulfillment ledger: follows the person, not the host |
| Seed succeeds seed (种子生种子) | Credit and contract carry forward; promotion (memory → skill → workflow) and retirement reshape the population itself |
| Strange loop (怪圈), levels twisting back | Composition refers to the population; the ledger refers to the composition; selection-pressure policy refers to the ledger; the selector's next composition is thereby changed by its own past compositions |

The last row is the engineering content of the analogy. There is no
central manager designing compositions. Order — which compositions
recur, which niches differentiate, which workflow species form —
is expected to emerge from the loop closing, repeatedly, over a
real task stream. That expectation is a hypothesis with
pre-registered observable signals and abandonment lines (see
[ARCHITECTURE.md](ARCHITECTURE.md)), not a conclusion imported
from either tradition.

### The closed-loop criterion

The loop must close and refer to itself. Each break has a name:

- **Manifestation without perfuming** — tasks run, nothing is
  recorded. Seeds are spent but never re-sown; the population
  cannot learn. This is the default state of skill folders today.
- **Perfuming without manifestation changing** — records accumulate
  but selection never changes. A ledger that records but never
  changes selection is an archive, not an evolutionary system.
- **Selection without the ledger** — static rules pick compositions
  regardless of fulfillment history. Static rules inevitably fail
  when the task distribution drifts.
- **No seed succession** — credit dies with the host or the session.
  The storehouse must follow the person across hosts, or every
  migration resets the ecosystem to zero.

Design only the three simple rules — contract matching, fulfillment
accounting, selection pressure — and do not design composition
outcomes. If emergence does not appear under those rules within the
pre-registered window, the narrative is downgraded; the criterion
is not revised after the fact.

### Guardrails

- Analogy is not evidence. Yogācāra and GEB ground the *shape* of
  the system; only fulfillment records ground its claims.
- No claim about consciousness, in agents or in this system.
- Negative results stay on the record — perfuming records
  regression as faithfully as gain.

## 13. The three evolution rules

Complex ecosystems evolve under extremely simple rules. SkillsEco
has exactly three; everything else — the relationship network,
niches, emergence — is a consequence, not an additional rule.

1. **Variation is free.** New skills, new compositions, and new
   offspring may enter the population at any time. Entry has no
   merit threshold: a complete contract (machine-readable trigger
   description, boundaries, activation cost) is enough to be
   registered. Gatekeeping at entry would freeze the gene pool;
   quality is decided by selection, not by admission. One lane is
   not free, though: a self-generated skill (declared
   `origin: self-generated`) enters quarantine — registered, but
   barred from primary and strong slots, admitted only as an
   exploration trial — until ledger evidence graduates it
   (>=3 runs, >=0.8 success, zero regressions). When variation is
   generated by the same system that fills in the contract, a
   perfect contract proves nothing; only fulfillment does.
2. **Selection is accounting.** Every activation is recorded —
   gain and regression alike, with equal priority for negative
   results. Ledger credit only reorders candidates that are already
   relevant; it never lifts an irrelevant skill into a composition
   and never pushes a relevant one out. Seed credit decays
   automatically as real records accumulate, so early guesses cannot
   self-reinforce forever. Selection pressure comes from
   fulfillment, not from declarations.
3. **Breeding has a threshold; retirement needs approval.** A
   composition may hybridize into a new species only on ledger
   evidence: at least three co-occurring gains and zero regressions
   (seed records do not count as heredity). One lucky run is not
   inheritance. Demotion and retirement are proposals only — the
   policy layer never executes them automatically — and new species
   are protected by cold-start rules until they have had a fair
   chance to be selected.

The relationship network is a by-product of the accounting. Niches
are what selection pressure grows. Emergence is the correction that
happens on a chain when a later step adjudicates an earlier one.
The rules stay minimal; the complexity comes from the population
interacting with a drifting task distribution — which is what a
complex system is.
