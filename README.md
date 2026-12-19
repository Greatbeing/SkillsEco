# SkillsEco

**English** | [中文](README.zh-CN.md)

**Core idea: Skills should self-organize, continuously evolve, and emerge — like an ecosystem.**

**AI skills ecosystem management — every skill has its own niche.**

> Status: v0.1 skeleton (2026-12-18). The minimal loop runs: population registry, selector, fulfillment ledger, selection-pressure policy, CLI, tests. Memory population, in-host sensors, and automatic policy application are **not yet implemented**, and no effect numbers are claimed. Everything claimed here must be auditable against a fulfillment record — that is the project's reason to exist.

## Quick start

Zero dependencies, Python ≥ 3.10.

```bash
pip install -e .
skillseco --roots ~/.claude/skills --overlay examples/trigger-overlay.json scan
skillseco select "deep research on social-media pain points" --task-type research
skillseco record "that task" --composition deep-research --outcome success --review-burden 2 --task-type research --elapsed-min 30
skillseco report    # gain/regression dual report
skillseco policy    # promote / demote / retire proposals (approval-gated)
skillseco network   # relationship network: complement/niche/substitute/cross_ref/bridge/lineage/sequence
skillseco network --format html --out network.html  # force-directed page
skillseco breed     # speciation: pairs whose ledger evidence earns breeding
skillseco breed --parents a,b --name offspring  # offspring scaffold with lineage
```

Semantic selection uses any OpenAI-compatible embedding endpoint via
`SKILLSECO_EMBEDDING_BASE_URL/_API_KEY/_MODEL`; without one, a TF-IDF
fallback runs and is labelled degraded in every result. See
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Strategy and design

- [Vision and product boundaries](docs/VISION.md)
- [Engineering principles](docs/PRINCIPLES.md) ([中文](docs/PRINCIPLES.zh-CN.md))
- [Evolution mechanisms and falsifiable experiments](docs/EVOLUTION.md)
- [Development as validation](docs/DEVELOPMENT_AS_VALIDATION.md)
- [Positioning and strategy summary](docs/POSITIONING.md)
- [First ecosystem health report (2026-12-18)](docs/reports/SkillsEco生态体检报告-20261218.md) ([HTML](docs/reports/SkillsEco生态体检报告-20261218.html))
- [Skills relationship network (2026-12-18)](docs/reports/skills-network-20261218.md) ([HTML graph](docs/reports/skills-network-20261218.html), [JSON](docs/reports/skills-network-20261218.json))
- [ljg is a chain: sequence layer (2026-12-19)](docs/reports/skills-network-20261219.md) ([HTML graph](docs/reports/skills-network-20261219.html), [JSON](docs/reports/skills-network-20261219.json))

## The problem

AI coding and agent users are accumulating skills, memories, and MCP tools, but there is no ecosystem management:

- **Context bloat**: Stuffing every skill and tool into the context collapses tool-selection accuracy (one study measured 43% → 14%). When everything gets in, nothing is selected.
- **Memory backlash**: Memory only grows and never retires; the more an agent remembers, the worse it performs.
- **Unmanaged skills**: Dozens of installed skills — duplicated, conflicting, never triggered, silently rotting — with no inventory and no evidence of which ones actually work.
- **Ad-hoc composition**: A simple task needs one skill; a complex task needs several skills composed, even solidified into a workflow. But composition selection, fulfillment accounting, and evolution have no closed loop.
- **Unauditable claims**: The ecosystem is full of "auto-composition" and "self-evolution" marketing with no third-party fulfillment record to check against. Claiming a niche is not occupying it.

## Positioning: the niche

SkillsEco treats a user's skills and memories as an **ecological population**, not a pile of files:

- Every skill has its own **niche**: which tasks it serves, what it complements, and how it has performed.
- **Duplication** = niche-overlap competition; **composition** = complementary niche coverage; **retirement** = niche loss; **a high-performing composition solidified into a workflow** = speciation.
- Skills, memory, and context are three states of the same thing: **a skill is solidified memory, memory is an unsolidified skill, and context is the working set a task activates from both.**
- So the product manages **activation selection**: when a task arrives, select a skill subset + memory subset within the context budget; record fulfillment afterwards; demote and retire low performers (memory and skills alike), promote high-performing memories into skills and skill compositions into workflows — one evolutionary chain.

In one line: **in an age of free variation, selection is the most expensive service.** Skill supply is already overabundant and perishable; what is scarce is selection pressure — who plays, who retires, and which compositions deserve to be inherited.

## Form

Skills are the procedure layer (how to do it), MCP is the tool layer (what to do it with), and agents own composition execution. SkillsEco is the **selection system** outside all three:

1. **Population registry**: Cross-host inventory of skills and memories (.claude / .agents / .codex and similar directories), detecting duplication, conflict, and niche overlap.
2. **Selector**: Activation selection by task and context budget — one skill for simple tasks, a composition for complex ones.
3. **Fulfillment ledger**: Records which composition succeeded on which task, at what review burden, and where negative transfer occurred. The ledger follows the person, not the host.
4. **Selection-pressure policy**: Demotion, retirement, promotion, and solidification driven by the fulfillment record. A ledger that records but never changes selection is an archive, not an evolutionary system.
5. **Auditability**: Every recommendation and judgment traces back to fulfillment records; negative results stay on the record.

Design principle (complex systems): design only three simple rules — contract matching, fulfillment accounting, and selection pressure — and do not design composition outcomes. Compositions and workflow species emerge from the real task stream, not from a static rule table; static rules inevitably fail when the task distribution drifts.

## Verified and falsified (founding evidence)

A round of research and experiments preceded this project; negative results are kept:

- **Falsified**: Processing skills into "contract assets" adds no increment (pre-registered first test: contract-processed arm in-scope quality 0.917 < progressive-disclosure arm 1.000, with heavier review burden). The increment is in selection and governance actions, not asset form.
- **Verified**: The skill increment is real under an equal-compute baseline (0.917 vs 0.667); raw dumping is harmful (the only negative-transfer event came from stuffing everything in).
- **Verified**: The pain is real and a pricing structure has formed — storing / installing / viewing is free, verification / policy / audit is paid; but cross-host fulfillment ledgers, composition-level credit assignment, and automatic retirement are unoccupied.
- **Unverified**: Whether external users will report task success/failure signals. This is the life-or-death line; the roadmap pre-registers abandonment signals for it.
- **Falsified (2026-12-18 controlled experiment)**: Unconditional ledger credit adds no increment — the with-ledger arm scored −0.125/task vs without, seed credit squeezed into unrelated tasks. Fix shipped: contextual credit (task_type/host_model labels, credit shrunk by context similarity, seed records discounted and expiring at 20 real runs or first regression) and an objective-vector ledger (Q/T/C/L/R reported as a vector, no blended score until weights are calibrated). Retest ran at 20 real records including a regression: contextual credit C-A=+0.40/task, C-B=+0.20/task (10 tasks, 2 blind judges; population had changed, selection quality not execution — direction positive, not proof).
- **Fixed (2026-12-18, solving as validation)**: cross-language contract silence (English-description skills invisible to Chinese tasks) repaired via overlay append; exploration gated by relevance so diversity protection cannot inject unrelated skills; maintenance-only meta skills registered but never selected.

## Roadmap

- **Days 0–14 (evidence)**: Prove selection pressure exists — selection with fulfillment memory vs. selection without, 10 real tasks, blind evaluation, pre-registered criteria; record context usage, activation hit rate, and memory-backlash events alongside.
- **Days 15–45 (first external signal)**: Acquire users with a health-check report; validate willingness to report success/failure signals. No signal, downgrade or stop.
- **Quarter (governance product)**: Automatic retirement / solidification behind an approval gate, anonymized composition-credit data, subscription validation.

Abandonment signals are written down in advance: composition selection fails to beat the baseline, external signals are zero at day 45, emergence hypotheses show no observable signal in 90 days, or activation selection reduces usage but also fulfillment — any trigger fires the pre-registered disposition; criteria are not revised after the fact.

## Sister projects

- [compute-recycling](https://github.com/Greatbeing/compute-recycling): Compute Recycling — sourcing, extraction, verification, and recycling-rate measurement for skill and code assets. Recycling governs what comes in; SkillsEco governs the ecosystem.
- AI-Knowledge-Bank: intelligence reuse and asset sedimentation.

## License

MIT
