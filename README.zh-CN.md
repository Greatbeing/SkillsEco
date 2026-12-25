<div align="center">

<img src="https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/site/favicon.svg" width="64" height="64" alt="SkillsEco">

# SkillsEco

**Agent 调用了哪个技能？更新后哪里变差了？修复经得住复测吗？**

盘点同名技能，追踪宿主调用，逐项比较新旧版本。<br>
数据保存在本地，Python 3.10+，零运行时依赖。

[![tests](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/tests.svg)](https://github.com/Greatbeing/SkillsEco/actions/workflows/tests.yml)
[![PyPI](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/pypi.svg)](https://pypi.org/project/skillseco/)
[![downloads](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/downloads.svg)](https://pypistats.org/packages/skillseco)
[![Python](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/python.svg)](https://pypi.org/project/skillseco/)
[![License](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/license.svg)](LICENSE)

[English](README.md) | **中文**

[安装](#安装) · [快速开始](#快速开始) · [在线网页](https://greatbeing.github.io/SkillsEco/) · [文档](docs/)<br>
[PyPI 包](https://pypi.org/project/skillseco/) · [skills.sh 上的 Agent Skill](https://www.skills.sh/greatbeing/skillseco/skillseco) · [容器镜像](https://github.com/Greatbeing/SkillsEco/pkgs/container/skillseco) · [Releases](https://github.com/Greatbeing/SkillsEco/releases)

</div>

## 两版都通过了 2/3，用例却退化了一个

| 离线样例 | 原版 | 候选版 | 修复后 |
|:---|:---:|:---:|:---:|
| 去掉首尾空格 | 通过 | **失败** | 通过 |
| 英文字母小写 | 通过 | 通过 | 通过 |
| `Straße` → `strasse` | 失败 | 通过 | 通过 |

**0.3.1**，从 PyPI 安装：

```bash
pip install skillseco==0.3.1
skillseco doctor --demo --html review.html
skillseco doctor
skillseco trace
```

打开 `review.html` 查看逐项结果。演示用合成输入在临时目录实际运行脚本：两个版本的 `SKILL.md` 完全相同，差异出在配套脚本。`doctor` 只读盘点，`trace` 在接入事件前为空。

> **边界说明。** `organize` 默认只记录提案。`bench` 在临时目录执行本地脚本，不是安全沙箱——只执行可信脚本。宿主 `hook` 适配器已通过合成事件测试，尚未完成生产宿主认证。
>
> [接入宿主、版本对照与复测](docs/EVIDENCE.md) · [治理规则](docs/ORGANIZE.md)

## 安装

| 渠道 | 命令 |
|:---|:---|
| **PyPI** | `pip install skillseco` |
| **免安装运行** | `uvx --from skillseco skillseco scan` |
| **容器** | `docker run --rm ghcr.io/greatbeing/skillseco:0.3.1 doctor --demo` |
| **Agent Skill** | `npx skills add Greatbeing/SkillsEco --skill skillseco` |

也可以直接从 GitHub 运行 CLI，无需安装：

```bash
uvx --from git+https://github.com/Greatbeing/SkillsEco skillseco scan
```

开发用：`git clone` 仓库后执行 `pip install -e .`。

## 快速开始

零依赖，Python ≥ 3.10。从 PyPI 安装并跑出第一次体检：

```bash
pip install skillseco
skillseco scan        # 盘点技能种群 + 生态位重叠
skillseco policy      # 晋升 / 降级 / 退役提案（审批门控，不自动执行）
```

默认扫描 `~/.claude/skills`、`~/.agents/skills`、`~/.codex/skills`（及 `~/workspace/custom-skills`）；`--roots` 可指向任意目录。账本在 `~/.skillseco/ledger.jsonl`。

## 为什么

agent 用户在囤积技能、记忆和 MCP 工具，却没有任何生态管理：

- **上下文膨胀。** 把每个技能描述都塞进上下文会摧毁选择准确率（RAG-MCP 实测：检索子集 43.13% vs 全量塞入 13.62%）。什么都进，等于什么都没选。
- **技能失管。** 几十个技能装着——重复、冲突、从不触发、悄悄腐烂——没有盘点，也没有哪个真的有用的证据。
- **组合靠拍脑袋。** 复杂任务需要多技能组合，但选择、履约记账、演化没有闭环。
- **主张不可审计。** 「自动组合」「自进化」营销满天飞，没有履约记录可查。声称占了一个生态位，不等于真的占了。

> **没有反馈的选择不是价值，回路才是。**

我们自己的预注册实验（见下）证伪了「选择器即产品」：单次任务上原生发现不输甚至胜过选择器，评估占实验总成本约 92%（实验 005）。但同一批实验也测到回路的第一个正信号：全局账本信用胜无账本选择（B−A = +0.521）。

所以 SkillsEco 构建整条回路——选择 → 履约 → 信用 → 自组织——评估摊薄（账本 + 隔离区 + 履约捕获）是让反馈便宜的机制，选择器是可审计的入口，负选择（`audit`：重复、过期、契约不完整）是否决权一侧。完整评估（含未证部分与回路命题的证伪线）见 [docs/SELECTION_LOOP.md](docs/SELECTION_LOOP.md)。

## 回路

技能是固化的记忆，记忆是未固化的技能，上下文是任务从两者中激活的工作集。SkillsEco 管理**激活选择**——位于技能（程序层）、MCP（工具层）、agent（执行层）之外的那一层：

```text
种群       ──scan──▶    登记表 · 生态位、重叠、激活成本
任务       ──select──▶  预算内组合 + 探索配额
执行       ──record──▶  履约账本 · append-only，run_id 关联
账本       ──policy──▶  晋升 / 降级 / 退役 / 隔离提案
够格组合   ──breed───▶  带血统的子代技能
```

只设计三条简单规则，不设计结果：**契约匹配、履约记账、选择压力。** 组合与工作流物种从真实任务流中涌现，不来自静态规则表——任务分布一漂移，静态规则必死。种群演化三规则：变异免费、选择记账、繁殖有门槛退役有审批。见 [docs/PRINCIPLES.zh-CN.md](docs/PRINCIPLES.zh-CN.md) 与 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 核心特性

### 盘点与验证

- **`doctor`**——只读盘点同名技能包，比较 manifest、脚本、引用与资源。区分别名、跳转存根、路由索引、完全相同的副本、仅 CRLF 差异、manifest 差异、仅资源差异及不可读条目；跳转存根与路由索引属于布局指针，不计入待复核数。未传 `--paths` 时本地路径不会进入 JSON。
- **`trace` · `hook`**——检查宿主观测事件、自报结果与更正，不把文件加载当成调用，也不把任务成功当成实测贡献。可选的 Claude Code `PostToolUse` 适配器记录 `Read` 与 `Skill` 调用，不保存提示词、原始路径、参数或工具输出；同一 hook 入口也接受任意适配器输出的规范化宿主事件（`event_type`、`run_id`、`source`、`skill`、`payload`）。捕获去重使用带校验的 run_id 侧车索引（JSONL 仍是事实源）。
- **`bench`**——对可信、自包含的 Python 技能脚本做配对检查。单一总通过率会掩盖退化；`--previous` 在接受修复前校验基线版本、用例集与运行环境。可选 `--cache` 在技能 bundle、用例集与运行环境完全一致时复用每个版本的用例状态（`--record` 时禁用；命中行标记 `cached: true`）。

### 选择与记账

- **种群登记**（`scan`）——跨宿主盘点技能目录；重复与生态位重叠检测；契约沉默的技能（描述缺失/含糊）被点名，而不是被悄悄排错名次。记录内容 `sha256`/`mtime`（跨根内容漂移，跳转存根单独归类而不计入漂移）、标记严格 YAML 转义可疑项；支持 `--ignore` 路径 glob、`--prompt-clip`（宿主索引实际显示的描述前缀）、`--host-snapshot` 宿主加载可见性，并记录声明的 `platforms`/`loadable_on_host`，不悄悄删掉技能。CLI 扫描复用持久化快照，按扫描目录与文件 stat 身份校验，内容或目录变化即失效。
- **选择器**（`select`）——按任务与上下文预算做激活选择，带探索配额：未证明的技能能获得试用机会，但劫持不了真实任务。语义排序走任意 OpenAI 兼容 embedding 端点；TF-IDF 降级在每个结果里明示，绝不冒充语义，并带 body-aware 评分（实验 003）与中英跨语言词面修复（实验 004），各有开关回基线。Embedding 向量以 float64 二进制缓存（旧 JSON 缓存自动迁移），稠密相似度结果按 active 种群指纹缓存。
- **使用记录种子导入**（`import-usage`）——把宿主使用记录（如 Hermes `.usage.json`）幂等导入为半权重 **seed** 记录，用于冷启动排序；使用次数绝不当作实测结果，也永不计入 policy/quarantine/breed 阈值。
- **履约账本**（`record`、`report`）——哪个组合跑了什么任务、结果 `success` / `partial` / `failure` / `negative_transfer`、审查负担、耗时。增益/回归双报；目标向量 Q/T/C/L/R 分开报，权重校准前绝不合成单一分数。
- **证据链**——选择事件 append-only 且带唯一 `run_id`；记账关联到对应选择，未知/不匹配/重复的 run_id 被拒绝；baseline 必须指向同任务的已记录评估。任务成功与实测增益严格分开。

### 治理与演化

- **选择压力策略**（`policy`）——账本驱动的晋升/降级/退役提案，冷启动保护（少于 3 次运行永不降级退役），以及自生成技能的**隔离区**：无账本证据者只走探索试用，毕业门槛 ≥3 次运行、≥0.8 成功率、0 回归。所有动作都是审批门后的提案——什么都不自动执行。
- **负选择**（`audit`）——名称冲突、生态位近重复、过期无账本证据、契约不完整，全部是审批门后的提案。选择真正挣钱的是否决权一侧。
- **履约捕获**（`capture`、`capture-sync`、`capture-report`）——opt-in 捕获事件闭环进账本评估（默认 dry-run、run_id 必须匹配已记录选择、幂等）；完整性报告点名卡在 load 无 outcome 的条目。`record`/`capture`/`capture-sync` 可选 `--auto-baseline`，把同任务最近一条非种子评估作为已记录基线并标注 `baseline_inferred`——绝不伪造基线。这是摊薄机制本身：评估成为工作的副产品。
- **缺口发现**（`gap`）——只读、有证据支撑的缺失技能报告：边界文本指向不存在/非 active 技能、工作流 sequence 缺步骤、lineage 缺父技能、宿主使用记录里高频但缺失/非 active 的技能（`--usage`），以及账本里空选择的需求。每条缺口都带证据、严重度和建议的检索 query/验收条件；绝不自动安装或生成技能（见 [docs/GAP.md](docs/GAP.md)）。
- **自组织**（`organize`、`recall`、`hub`）——信用分层、audit 提案、毒性冷层与 hub 渲染。`organize` 默认 shadow；`--apply` 需要 30 天 L1 复核门（带日期、去重、限定策略范围的裁决）。`hub --tree-dir DIR` 写出两级索引：≤1024 字节的根描述只列分片标签，分片文件合起来恰好包含每个索引技能一次，种群增长不再撑大常驻描述。
- **关系网络**（`network`）——七层边（complement / niche / substitute / cross_ref / bridge / lineage / sequence），JSON 或力导向 HTML 页；前端用 Barnes-Hut 四叉树（每帧 O(n log n)）替代全对斥力。
- **物种形成**（`breed`）——账本证据够格繁殖的组合对，以及带血统的子代技能脚手架。
- **包装技能**（`skills/skillseco/SKILL.md`）——放进 agent 的技能目录，agent 就知道何时体检、任务前选择、任务后记账。
- **技能体检**（`checkup`）——一份只读健康报告：七维评分（契约/重复/过期/信用/生态位覆盖/毒性/证据供给）、问题清单、缺的 3 个动作。毒性检测器未武装时分数封顶，「无嫌疑」永不读作「干净」。见 `docs/CHECKUP.md`。

## 使用示例

```bash
# 为任务选组合（默认预算：32,000 字符完整 SKILL.md 激活成本）
skillseco select "deep research on social-media pain points" --task-type research

# 记录真实发生的结果
skillseco record "that task" --composition deep-research \
  --outcome success --review-burden 2 --task-type research --elapsed-min 30

skillseco report     # 增益/回归双报
skillseco import-usage ~/AppData/Local/hermes/skills/.usage.json --dry-run  # 仅种子冷启动
skillseco gap --usage ~/AppData/Local/hermes/skills/.usage.json --format md  # 只读技能缺口报告
skillseco network --format html --out network.html
skillseco breed      # 证据够格物种形成的组合对
```

真实输出（节选，3 技能演示种群；你的 scan 会长得多）：

```json
$ skillseco policy
{
  "quarantine": { "quarantined": [], "graduated": [],
    "bar": { "min_runs": 3, "min_success_rate": 0.8, "max_regressions": 0 } },
  "actions": [
    { "action": "niche_overlap", "a": "alpha-research", "b": "beta-research",
      "similarity": 0.612,
      "reason": "near-duplicate trigger descriptions: merge or differentiate" }
  ],
  "approval_gate": "all actions are proposals; nothing is applied automatically"
}
```

作者真实种群（2026-12-18 体检报告，在该机上 `scan` / `report` / `policy` 可复现）：

| 快照 | 数值 |
|:---|:---|
| 技能 | 70——60 active · 9 stopped · 1 meta |
| 契约完整 | 70 / 70 |
| 重复 | 0 |
| 账本 | 28 条——22 gain · 1 regression · 5 neutral |

完整报告见 [docs/reports/](docs/reports/)。

语义选择可选：把 `SKILLSECO_EMBEDDING_BASE_URL`、`SKILLSECO_EMBEDDING_API_KEY`、`SKILLSECO_EMBEDDING_MODEL` 指向任意 OpenAI 兼容端点。不设则跑 TF-IDF 并明示降级。

## 实验与证据——包括证伪自己设计的部分

> 负结果留在账上。**以下历史数字出自作者自己的受控实验；部分原始数据与脚本不在本仓库，第三方不可复现。** 它们是立项依据，不是 benchmark。

- **已证伪：** 把技能加工成「契约资产」没有增量（预注册首测：契约加工 0.917 < 渐进披露 1.000，审查负担更重）。增量在选择与治理，不在资产形态。该线已停。
- **该测试中成立：** 等算力基线下技能增量真实（0.917 vs 0.667）；裸转储有害——唯一的负迁移事件来自全量塞入。
- **先证伪、后修复：** 无条件账本信用 −0.125/任务（种子信用自我强化）。种子降权过期 + 真实记账后，10 任务复测账本信用转正（B−A = +0.500/任务）——但语境信用**没有**赢过全局信用（C−B = −0.075/任务）。保留简单的全局信用，不宣称语境增量。测的是选择质量盲评，非执行结果；n=10。
- **隔离区洪水实验（合成）：** 60 个自生成技能无隔离劫持 3/10 任务，有隔离 0/10。仅合成证据，不宣称通用效应量。
- **Body-aware 检索（实验 002/003，预注册）：** 507 技能公开数据集上，仅元数据对 body-only 任务 hit@5 仅 0.025；元数据+正文组合一阶段评分留出集达 0.575。元数据候选重排被证伪为错误架构。
- **跨语言修复（实验 004，预注册）：** 中英混合种群里，英文任务给中文技能打精确 0 分，英文虚词却因稀有拿最高 IDF、任意英文技能都能赢。停用词/词干卫生 + 冻结的中英概念词典使留出集跨语言 hit@5 0.148 → 0.852（524 技能；任务为作者构造，是上界），同语言控制组不降。
- **选择器调参在留出集被证伪（实验 007–012，预注册）：** 五轮调参 in-sample 曝光达 1.000，但 40 道新留出题（gold 与调参集不重叠、92 技能种群）上调参版 0.775 vs 调参前 0.750 vs 仅元数据 0.750，未过预注册 0.85 线。调参默认已退回，旋钮保留为 opt-in。推荐不是价值，否决权一侧才是（`skillseco audit`：重复、过期、契约不完整）。见 [experiments/EXPERIMENT_012_RESULTS.md](experiments/EXPERIMENT_012_RESULTS.md)。
- **选择价值被证伪（实验 001/005/006/012，预注册）：** 选择价值未被证明（实验 001）；原生发现读到 gold 19/20 胜选择器 14/20，评估占总成本约 92%（实验 005）；种群 91/250/524 三档原生暴露始终领先、无交叉点，规模保险命题按预注册撤回（实验 006）；调参默认随后在留出集失败（实验 012，见上）。定位结论，2026-12-22 拍板并同日修正：单次选择被证伪，产品是选择 → 反馈 → 自组织整条回路，评估摊薄是其机制——不是只卖评估摊薄，也不是只卖选择器。见 [docs/SELECTION_LOOP.md](docs/SELECTION_LOOP.md)。
- **信用密度模拟（实验 013，合成，预注册）：** 合成履约历史下，账本 N=200 时信用改变 5.9% 的选择、曝光 +0.013（CI 不含 0），但增益 N≈25 即饱和、到 400 不再增长。回路的选择腿真实、微小、平坦；真实 ≥200 条测试仍是裁决。见 [experiments/EXPERIMENT_013_RESULTS.md](experiments/EXPERIMENT_013_RESULTS.md)。
- **英文拒答修复（实验 014，预注册）：** EN 离题拒答曾 0.50 vs ZH 1.00。拉丁查询 idf 加权覆盖门（`latin_min_coverage=0.35`，新默认）把新鲜集 EN 拒答提到 0.95，代价 1 道留出题。否决权双语对称。见 [experiments/EXPERIMENT_014_RESULTS.md](experiments/EXPERIMENT_014_RESULTS.md)。
- **Hub 目录压缩（实验 015，预注册）：** 两级 hub 靠家族折叠（`ljg-*(26)`）把 92 技能种群的常驻目录压到 980 字节（原生平铺 20,498 字符的 4.8%）；仅名字本身就 1,578 字节、超 1024 预算，家族折叠是必要档位。触发质量用预注册代理测不出（中文任务对英文技能名），当时未宣称——需要活模型测试（实验 016）。见 [experiments/EXPERIMENT_015_RESULTS.md](experiments/EXPERIMENT_015_RESULTS.md)。
- **非均匀 hub 预算（实验 016，预注册，活模型）：** 同样 1024 常驻字节，非均匀花预算——家族成员词+不透明名字的 gloss、描述性名字不花——触发段选对率从均匀折叠的 0.425 提到 **0.700**，补回与原生平铺（0.925，32 倍字节）差距约 55%。单模型（gemini-2.5-flash）、每臂单次批量、40 道留出题；`skillseco hub --nonuniform` 以 opt-in 交付。均匀压缩丢触发精度，主因是折叠抹掉身份。见 [experiments/EXPERIMENT_016_RESULTS.md](experiments/EXPERIMENT_016_RESULTS.md)。
- **自组织以自动执行结构被证伪（实验 017，预注册，合成）：** 自动执行 audit/policy 提案（retire/demote=移除）干净 regime D−B **−0.126**、污染 −0.082，结构价值记**零**。机制：policy 阈值对基率盲（≥3 次运行、失败率 ≥50% 触发，而任务流里几乎每个常被选技能都积累失败多数）；每轮砍约 23/92 个技能、误杀 7.54/40 个留出 gold，100% replicate 触发。audit 确实找出了注入的克隆，被 retire/demote 滥杀盖过。**审批门是承重墙，自动执行 policy 提案被排除。** 见 [experiments/EXPERIMENT_017_RESULTS.md](experiments/EXPERIMENT_017_RESULTS.md)。
- **猎毒冷层：方向对、判据未过（实验 018/019，预注册，合成）：** 重构架构（猎毒不猎庸；demote=可逆冷层、永不移除）检出精确率 1.0（实验 018）/剥离后 0.923（实验 019）、干净 regime 零伤害，但效用 D−B +0.0206/+0.0231 未过预注册 +0.025 线——**结构价值继续记零**。失败模式从误杀转漏检：召回仅 8.6%→9.4%，长尾毒性技能证据量不够越过后验线。剥离被证伪为召回杠杆；瓶颈是证据供给（真实账本 baseline 覆盖率 2.4%），不是估计量。如实报告：毒性 regime 里焦土清洗效用最高（+0.109），代价曝光 −0.119、干净效用 −0.046。见 [experiments/EXPERIMENT_018_RESULTS.md](experiments/EXPERIMENT_018_RESULTS.md) 与 [experiments/EXPERIMENT_019_RESULTS.md](experiments/EXPERIMENT_019_RESULTS.md)。
- **未验证：** 外部用户是否会回传履约信号。这是项目生死线（2026-12-18 起 45 天），放弃信号已预注册在 [docs/EVOLUTION.md](docs/EVOLUTION.md)。

## 状态

- **v0.3.1 已交付**——证据回路端到端跑通：`doctor` 盘点、`trace` 宿主事件、`bench` 退化复测、`checkup` 种群体检，加上登记、选择、账本、策略、audit、capture/capture-sync/capture-report、网络、繁殖、隔离区、`organize`、`hub`、`gap` 缺口发现、`import-usage` 种子导入与 CLI。227 个测试，CI 覆盖 ubuntu + windows × Python 3.10–3.13。
- **尚未实现——且任何地方都不宣称**——记忆种群、宿主内传感器（捕获是 opt-in 且 agent 自报、如实标注；无因果证明）、策略自动执行。
- **田野盲区检查（2026-12-21 案例）**——内容漂移哈希、严格 YAML 转义检查、加载器可见性快照、60 字描述截断、`.archive`/路径忽略、平台可用性与使用记录种子导入已落入 `scan`/`import-usage`；见[田野案例](docs/reports/田野案例-技能生态管理五个月-20261221.md)。
- **已知局限**——重叠/网络计算是 O(n²) 纯 Python（几百个技能在 embedding 已缓存时约几秒）；全量扫描仍需遍历根目录树；选择质量取决于技能描述质量。

## 文档

- **基础**——[愿景与产品边界](docs/VISION.md) · [定位与战略](docs/POSITIONING.md) · [工程原则](docs/PRINCIPLES.zh-CN.md)（[English](docs/PRINCIPLES.md)）
- **设计**——[架构](docs/ARCHITECTURE.md) · [演化机制与可证伪实验](docs/EVOLUTION.md) · [选择回路](docs/SELECTION_LOOP.md)
- **指南**——[接入宿主、版本对照与复测](docs/EVIDENCE.md) · [治理规则](docs/ORGANIZE.md) · [分发渠道](docs/DISTRIBUTION.md) · [自动记账协议](docs/AUTO_RECORD.zh-CN.md)（[English](docs/AUTO_RECORD.md)）
- **验证**——[开发即验证](docs/DEVELOPMENT_AS_VALIDATION.md) · [报告：体检、关系网络、物种形成、隔离区](docs/reports/)
- **田野案例**——[技能生态管理五个月（外部运行记录，2026-12-21）](docs/reports/田野案例-技能生态管理五个月-20261221.md)

## 姊妹项目

- [compute-recycling](https://github.com/Greatbeing/compute-recycling)——技能与代码资产的溯源、提取、验证与回收率度量。回收管进来什么，SkillsEco 管生态。
- AI-Knowledge-Bank——智能复用与资产沉淀。

## 贡献

欢迎 issue 与 PR。两条家规，因为本项目存在的理由就是可审计：

1. **主张要有记录。** 文档里的功能或效应数字必须能追溯到测试、账本记录或 `docs/reports/` 的实验报告；负结果保留，不删除。
2. **提案永远是提案。** 任何退役、降级、改写用户技能的动作不得绕过审批门。

提交前跑测试：`PYTHONPATH=src python -m unittest discover -s tests`。如果你在自己的种群上用了 SkillsEco，最有价值的贡献是一个履约信号：开 issue 说说体检发现了什么、账本判断与现实是否一致。

## 许可证

MIT——见 [LICENSE](LICENSE)。
