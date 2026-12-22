# Distribution and launch playbook

Updated 2026-12-21. Goal: put SkillsEco in front of agent-skill users where they already look — without spamming communities or violating their self-promotion rules.

## Live channels

- [PyPI: skillseco](https://pypi.org/project/skillseco/) — `pip install skillseco`, `uvx --from skillseco skillseco scan`
- [GitHub: Greatbeing/SkillsEco](https://github.com/Greatbeing/SkillsEco) — releases, issues, topics, discussions
- [GHCR: ghcr.io/greatbeing/skillseco](https://github.com/Greatbeing/SkillsEco/pkgs/container/skillseco) — container image (`0.3.0`+), built and published by `.github/workflows/container.yml`
- [Live site: greatbeing.github.io/SkillsEco](https://greatbeing.github.io/SkillsEco/) — bilingual field guide with the real 90-node / 345-edge map from the 2026-12-19 audit; deployed by `.github/workflows/pages.yml` (verified 2026-12-21)
- Agent wrapper skill — `npx skills add Greatbeing/SkillsEco --skill skillseco`
  - Indexed automatically at https://www.skills.sh/greatbeing/skillseco/skillseco (verified 2026-12-21)
  - Local install smoke-tested in a temp project: `.claude/skills/skillseco/SKILL.md` received the PyPI install instructions
- PyPI metadata (0.2.2+) — homepage, repository, issues, changelog, keywords, author

## Directory eligibility (verified 2026-12-21)

Do not submit to a list that has not opened its gate yet. Recheck the rules at submission time.

| Directory | Current rule | SkillsEco status | Earliest action |
| --- | --- | --- | --- |
| [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) | Repo ≥14 days old or ≥100 stars; one resource per recommendation; web UI issue form only (not PR, not `gh` CLI) | Created 2026-12-18, 2 stars | 2027-01-01, or after 100 stars |
| [heilcheng/awesome-agent-skills](https://github.com/heilcheng/awesome-agent-skills) | Public repo with `SKILL.md`, ≥20 stars and >14 days old; one-line PR append | Below both thresholds | 2027-01-01, or after 20 stars |
| [travisvn/awesome-claude-skills](https://github.com/travisvn/awesome-claude-skills) | "Social proof" required in CONTRIBUTING; last push 2026-04-28 | Not ready | Later, if still active |
| [0xNyk/awesome-hermes-agent](https://github.com/0xNyk/awesome-hermes-agent) | Hermes Agent / agentskills.io ecosystem only | Not Hermes-specific yet | Skip unless a Hermes integration exists |
| [conda-forge staged-recipes](https://github.com/conda-forge/staged-recipes) | Valid recipe; maintainer becomes feedstock maintainer | Pure-Python, no deps | Optional after initial launch |

Other directories (skills.sh submission, SkillsMP, agent-skill indexes) should be checked for active submission rules before spending time on them. Never buy installs, stars, or votes.

## Launch sequence

1. **D0 — package and wrapper ready**: release 0.2.2; confirm `pip install skillseco`, `uvx --from skillseco skillseco --version`, and `npx skills add Greatbeing/SkillsEco --skill skillseco` work.
2. **D0/D1 — launch posts**: Hacker News Show HN, relevant agent/Claude/Codex communities, X/Twitter, and Chinese communities (V2EX 分享创造, 知乎, 小红书, 掘金/即刻). Read each community's self-promotion rules first; stagger posts instead of blasting all channels at once.
3. **D1–D7 — conversations**: answer issues and comments; ship small fixes that respondents ask for; publish one technical follow-up (for example, "negative results from building SkillsEco") only if there is a real audience question.
4. **D14+ — directories**: submit to awesome lists once age/star gates are met. Use one neutral description, not a sales pitch.
5. **D30 — review**: check PyPI downloads, GitHub traffic/stars, skills.sh install signals, and the number of external fulfillment records/issues. Downloads are lagging indicators; the real life-or-death signal is whether external users contribute fulfillment feedback.

## Ready-to-post copy

Keep claims tied to the current release: v0.2.2, 114 tests, CI on Ubuntu + Windows with Python 3.10–3.13, zero runtime dependencies.

### Hacker News — Show HN

**Title:** `Show HN: SkillsEco – a fulfillment ledger for AI agent skills`

**URL:** `https://github.com/Greatbeing/SkillsEco`

**Body:**

```text
I built SkillsEco after my skills directory grew to 70 skills and I could no longer tell which ones actually helped.

It scans skill directories across Claude, Codex, and agents hosts, flags overlapping descriptions, selects a composition for a task within a context budget, and records outcomes in an append-only ledger keyed by run_id. Policy proposals (promote/demote/retire/quarantine) sit behind an approval gate; nothing is applied automatically.

Install: pip install skillseco (zero deps, Python 3.10+), then skillseco scan.
Agent wrapper: npx skills add Greatbeing/SkillsEco --skill skillseco
Live 90-node map and field guide: https://greatbeing.github.io/SkillsEco/

What is implemented: registry scan, budgeted selection (OpenAI-compatible embeddings with labelled TF-IDF fallback), run_id-linked ledger, gain/regression report, approval-gated policy, relationship network, and speciation scaffolding.

What is not: no in-host sensors (outcomes are user-recorded), no auto-apply, no memory population management. Early small-sample results are in the README along with experiments that falsified my own design assumptions; they are not benchmarks.

I would especially value feedback on whether recording fulfillment outcomes changes how people choose skills.
```

### Reddit / agent communities

Use a version of this in communities that explicitly allow project sharing. Check each subreddit's rules and disclose that you are the author.

**Title:** `I built a fulfillment ledger for my 70 agent skills because I couldn't tell which ones actually helped (open source CLI)`

**Body:**

```text
My skills directory hit 70 entries across Claude Code, Codex, and other agent tools. The health check found 0 duplicates and 70/70 contract-complete descriptions, but the bigger issue was tracking outcomes: which composition actually ran, did it help, and did it hurt?

I built SkillsEco to close that loop:
- `skillseco scan` inventories installed skills and niche overlap
- `skillseco select "task"` picks a composition within a context budget (with an exploration quota)
- `skillseco record ...` writes an append-only outcome record keyed to its run_id
- `skillseco report` / `policy` show gain/regression and approval-gated proposals

`pip install skillseco` (zero deps, Python 3.10+). Repo: https://github.com/Greatbeing/SkillsEco
Live map and field guide: https://greatbeing.github.io/SkillsEco/

Caveats: outcomes are entered manually or through a host integration; nothing retires automatically; it is early (v0.2.2), and the README includes negative experiments and limits, not just wins. If you already have a large skills folder, `skillseco scan` is the 30-second starting point. I am mainly looking for feedback on whether the ledger fields match what you would actually record.
```

### X / Twitter thread

```text
Your agent skills folder is a population. SkillsEco treats it like one.

scan -> inventory and niche overlaps
select -> composition within a context budget
record -> append-only fulfillment ledger
policy -> approval-gated promote/demote/retire proposals

Open source, zero deps:
pip install skillseco
```

```text
The key constraint: no silent auto-governance.

Every policy action is a proposal. Skills with <3 runs are never demoted or retired. Outcomes must link to a selection via run_id; unknown or duplicate run_ids are rejected.

https://github.com/Greatbeing/SkillsEco
Live map: https://greatbeing.github.io/SkillsEco/
```

### V2EX 分享创造

**标题：** `SkillsEco：给 AI agent 技能做体检、选择和履约记账的开源 CLI`

```text
最近整理自己的 agent 技能目录，发现有 70 个 skills（Claude Code / Codex / Agents 都算上）。装了很多，却说不清哪些真的有用、哪些在抢同一个生态位、哪些该退役。

于是写了个开源 CLI：SkillsEco（Python ≥3.10，零依赖）。

主要命令：
- `skillseco scan`：盘点技能、检测描述重叠和契约缺失
- `skillseco select "任务"`：按上下文预算选组合，带探索配额
- `skillseco record`：用 run_id 关联真实结果，append-only 账本
- `skillseco report` / `policy`：增益与回归报告；晋升/降级/退役只是提案，必须人工确认
- `skillseco network`：技能关系网络
- `skillseco breed`：对有证据的组合生成子代脚手架

安装：
  pip install skillseco

给 agent 装上配套技能：
  npx skills add Greatbeing/SkillsEco --skill skillseco

仓库（MIT）：https://github.com/Greatbeing/SkillsEco
在线图谱与介绍页：https://greatbeing.github.io/SkillsEco/

说明：项目还很早期（v0.2.2），结果靠用户或宿主集成记录，不会自动嗅探执行；policy 不会自动执行。README 里保留了被证伪的自有设计和已知局限。欢迎试用后拍砖，尤其想知道：你实际愿意记录哪些履约字段？
```

### 知乎 / 掘金文章草稿

**标题：** `装了 70 个 AI 技能后，我做了一个「技能履约账本」`

**开头与结构：**

```text
技能越多，agent 越强吗？我把自己的 70 个 agent skills 做了一次体检，发现真正难的不是安装，而是知道：哪些技能在解决同一类任务、哪些从没被触发、哪些组合真的带来了增益。

我写了一个开源 CLI SkillsEco，把「技能种群」当成一个可记账的生态系统：

1. scan：盘点技能目录，检测重复与生态位重叠
2. select：按任务和上下文预算选择组合，保留探索配额
3. record：把实际执行结果写进 append-only 账本，用 run_id 关联选择
4. report / policy：增益/回归报告，以及需要人工审批的晋升、降级、退役提案

它目前不做什么：不会自动窥探执行过程，不会自动退役技能，也不宣称已经实现“自进化”。README 里同样记录了几项被我们自己证伪的设计假设。

安装：`pip install skillseco`（Python ≥3.10，零依赖）
仓库：https://github.com/Greatbeing/SkillsEco
在线图谱与介绍页：https://greatbeing.github.io/SkillsEco/

项目还很早期，欢迎试用后反馈：你希望账本记录哪些真实履约信号？
```

### 小红书短帖

```text
AI 技能装了一堆，怎么知道哪些真的有用？

我给自己 70 个 Agent Skills 做了次体检，又写了一个零依赖的开源 CLI：SkillsEco。

· scan：盘点技能 + 发现重叠
· select：按任务和上下文预算选技能
· record / report：记录真实结果，算增益和回归
· policy：晋升/退役只是提案，不自动执行

pip install skillseco
GitHub：Greatbeing/SkillsEco

早期项目，结果靠用户记录，不自动采集；欢迎试用反馈。

#AI工具 #AgentSkills #ClaudeCode #Codex #开源 #效率工具
```

### Newsletter pitch

```text
Hi — SkillsEco is a zero-dependency Python 3.10+ CLI that audits AI agent skills and records whether they actually helped. It scans skill directories, selects a task composition within a context budget, records outcomes in an append-only run_id-linked ledger, and returns approval-gated promote/demote/retire proposals.

PyPI: https://pypi.org/project/skillseco/
GitHub: https://github.com/Greatbeing/SkillsEco
Site: https://greatbeing.github.io/SkillsEco/

It is early (v0.2.2), MIT licensed, tests on Python 3.10–3.13 (Ubuntu + Windows), and documents its negative experiments and limitations alongside the features.
```

### Awesome-list blurb (for later, once eligible)

```text
- [SkillsEco](https://github.com/Greatbeing/SkillsEco) — Audit, select, and record outcomes for agent skills with an append-only fulfillment ledger.
```
