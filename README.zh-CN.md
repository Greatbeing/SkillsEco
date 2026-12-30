<div align="center">

<img src="https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/site/favicon.svg" width="72" height="72" alt="SkillsEco">

# SkillsEco

**你的 skills 应该形成一个生态系统——自组织、持续演化、涌现。**

每一个 skill 都占据自己的生态位：重复的在同一生态位上竞争，组合覆盖互补的生态位，
被证据证明的组合繁育成新物种，过期的 skill 退役。SkillsEco 装上生态系统必需、
而一个技能文件夹所没有的三样东西：**契约、记账、选择压。**

[![tests](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/tests.svg)](https://github.com/Greatbeing/SkillsEco/actions/workflows/tests.yml)
[![PyPI](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/pypi.svg)](https://pypi.org/project/skillseco/)
[![downloads](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/downloads.svg)](https://pypistats.org/packages/skillseco)
[![Python](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/python.svg)](https://pypi.org/project/skillseco/)
[![License](https://raw.githubusercontent.com/Greatbeing/SkillsEco/main/.github/badges/license.svg)](LICENSE)

[English](README.md) | **中文**

[快速开始](#快速开始) · [为什么是生态系统](#为什么是生态系统) · [如何工作](#如何工作) · [证据](#证据) · [文档](docs/) · [在线站点](https://greatbeing.github.io/SkillsEco/)

</div>

---

## 快速开始

零运行时依赖，Python 3.10+，只用本地文件——没有任何数据离开你的机器。

```bash
pip install skillseco
skillseco checkup     # 对整个技能种群的一份只读体检报告
skillseco scan        # 盘点、生态位、重叠、激活成本
skillseco policy      # 晋升 / 降级 / 退役提案——审批门把关，永不自动执行
```

不想安装也可以临时运行：

```bash
uvx --from skillseco skillseco checkup
```

其他渠道：[容器镜像](https://github.com/Greatbeing/SkillsEco/pkgs/container/skillseco) ·
[skills.sh 上的 agent skill](https://www.skills.sh/greatbeing/skillseco/skillseco)（`npx skills add Greatbeing/SkillsEco --skill skillseco`）·
[Releases](https://github.com/Greatbeing/SkillsEco/releases)

默认扫描 `~/.claude/skills`、`~/.agents/skills`、`~/.codex/skills`（及
`~/workspace/custom-skills`），可用 `--roots` 指向任意目录。账本位于
`~/.skillseco/ledger.jsonl`。

## 为什么是生态系统

Agent 用户正在以早期代码库堆文件的速度堆 skills：装了几十个，重复、冲突、
从不触发、悄悄腐烂——而且没有证据说明哪个真的有用。把所有描述塞进上下文会让
选择准确率崩塌（RAG-MCP 实测：检索子集的工具选择准确率 43.13%，全塞只有
13.62%）。什么都进得来，就等于什么都没被选中。

文件夹只能生长，生态系统才能适应——但前提是三个机制存在：

| 机制 | 在自然界 | 在 SkillsEco |
|:---|:---|:---|
| **契约** | 生态位由生物需要什么、提供什么来定义 | 每个 skill 声明触发条件、边界与成本；契约沉默的技能被点名，而不是被悄悄排错序 |
| **记账** | 适应度由结果衡量，不由宣称衡量 | 只追加的履约账本记录哪个组合在什么任务上运行、结果如何——增益与回归并排呈现 |
| **选择压** | 环境晋升、降级、淘汰 | 账本信用驱动晋升 / 降级 / 退役 / 隔离提案；被证明的组合繁育带血统的子代 |

那句话——*skills 应该像生态系统一样自组织、持续演化和涌现*——是整个设计的
全部。每个词都对应一个机制：

- **生态系统，不是库存清单。** 一个 skill 的价值不是它自身的属性，而是它与
  生态位、邻居和环境之间的关系——环境就是你的任务流、模型、宿主和预算。同一个
  skill 在一个种群里不可或缺，在另一个种群里可能有毒。所以 SkillsEco 管理的是
  关系：谁与谁重叠、谁与谁互补、谁依赖谁、哪些生态位还空着。
- **自组织，不是中央规划。** 没有策展人决定最终结构。秩序来自局部规则的反复
  作用——契约匹配、履约记账、选择压——信用分层、冷层、hub 索引都是从账本里
  长出来的，不是从某个人的分类表里排出来的。设计规则，不预制结果。
- **持续演化，不是一次性优化。** 变异不断进入（新技能、新版本、繁育的子代），
  选择在每个任务上记账，遗传把血统与信用带过代际。环境一漂移——换了模型、
  任务结构变了——昨天的适应度就过期，种群重新适应，而不是悄悄腐烂。演化是
  时间维度，不是版本号。
- **涌现，不是拼装。** 工作流物种——一个能可靠解决一类任务的组合——是系统的
  属性，任何单个 skill 都不具备，也无法从零件预测。组合是非线性的：互补、
  冲突、负迁移都会发生。所以涌现是一个要测量的主张，带预注册指标和证伪线，
  不是躲在后面的隐喻。

> **没有反馈的选择不是价值——回路才是。**
> 单次挑选是噪声；跨任务累积的选择压才是适应。

三条设计规则，不设计结果：**变异免费**（新技能可以进）、**选择记账**
（每次激活与结果都入账）、**繁殖有门槛、退役有审批**（任何东西都不会在你
不知情时被删）。组合与工作流物种从你的真实任务流中涌现，而不是来自静态规则表
——任务分布一漂移，静态规则就失效。

## 如何工作

```text
种群       ──scan────▶  注册表 · 生态位、重叠、激活成本
任务       ──select──▶  预算内的组合 + 探索配额
执行       ──record──▶  履约账本 · 只追加、run_id 关联
账本       ──policy──▶  晋升 / 降级 / 退役 / 隔离提案
被证明的对 ──breed───▶  带血统的子代技能
```

技能是固化的记忆，记忆是未固化的技能，上下文是任务从两者中激活的工作集。
SkillsEco 管理**激活选择**——技能（规程）、MCP（工具）、Agent（执行）之外的
那一层——并把选择、履约、种群结构连成闭环。

```bash
# 为任务选择组合（默认预算：32,000 字符激活量）
skillseco select "deep research on social-media pain points" --task-type research

# 记录实际发生了什么
skillseco record "that task" --composition deep-research \
  --outcome success --review-burden 2 --task-type research --elapsed-min 30

skillseco report     # 增益 / 回归双报告
skillseco audit      # 否决侧：重复、过期、契约破损
skillseco breed      # 账本证据够格繁育的组合对
```

## 你能得到什么

**看见你的种群**

- `checkup`——一份只读体检报告：七维评分（契约 / 重复 / 过期 / 信用 /
  生态位覆盖 / 毒性 / 证据供给）、问题清单、前三项修复建议。
- `scan` / `doctor`——跨宿主盘点；同名技能包按清单、脚本、资产逐项比对；
  生态位重叠与内容漂移被点名，而不是被猜测。
- `network`——关系图谱：互补 / 生态位 / 替代 / 交叉引用 / 桥接 / 血统 /
  序列七层边，输出 JSON 或可交互 HTML。
- `gap`——有证据支撑的缺失技能报告：指向不存在技能的引用、缺失的工作流步骤、
  账本里的空选择需求。不会自动安装任何东西。

**闭合回路**

- `select`——按任务与上下文预算做激活选择，带探索配额，未被证明的技能有
  试用机会但劫持不了真实任务。语义排序可接任意 OpenAI 兼容 embedding 端点；
  TF-IDF 回退会自报降级。
- `record` / `capture`——履约记账。选择与结果由 `run_id` 关联；未知、不匹配、
  重复的记录被拒绝。捕获是 opt-in 且默认 dry-run，让评估成为工作的副产品，
  而不是另一张账单。
- `trace` / `hook`——查看宿主事件，但不把文件加载当调用、不把任务成功当
  实测贡献。
- `bench`——对可信技能脚本做配对检查：修复弄坏已有用例时，即使总通过率
  把它藏起来，也能被抓出来。

**治理与进化**

- `policy` / `audit`——选择压提案：晋升、降级、退役、合并重复、修复契约。
  冷启动保护：运行少于 3 次的技能永不降级或退役。**每个动作都是审批门后的提案。**
- 隔离区——无账本证据的自生成技能只有探索试用；毕业门槛 ≥3 次运行、
  ≥0.8 成功率、0 回归。合成洪水测试中，60 个自生成技能无隔离时劫持
  3/10 任务，有隔离时 0/10。
- `organize` / `recall` / `hub`——信用分层、可逆的毒性冷层（降级 ≠ 删除）、
  两级 hub 索引让种群增长不撑大常驻描述。`organize` 默认 shadow。
- `breed`——账本证据够格的组合对繁育，子代脚手架带血统记录。
- 包装技能（`skills/skillseco/SKILL.md`）——放进 agent 的技能目录，agent 就
  知道何时体检、任务前选择、任务后记账。

## 证据

这个项目吃自己的药：预注册实验，负结果留档。核心发现，包括证伪了我们自己
设计的那些：

| 被检验的主张 | 结果 | 后果 |
|:---|:---|:---|
| 选择器在单次任务上胜过原生发现 | **证伪**——原生读到 gold 19/20，选择器 14/20（Exp 005）；种群 91/250/524 无交叉点（Exp 006） | 选择器是回路入口，不是产品；我们不宣称推荐更准 |
| 把选择器调得更准能修复 | **证伪**——样本内曝光 1.000，留出集只剩 0.775，未过 0.85 线（Exp 012） | 调参默认已退回，旋钮保持 opt-in |
| 账本信用改善后续选择 | **首个正信号**——全局信用胜无账本选择（B−A = +0.521，n=12，判的是选择质量） | 保留全局信用；语境信用两次无增量，已关闭 |
| 评估很便宜 | **证伪**——评估占实验总成本约 92%（Exp 005） | 捕获让评估成为工作副产品；摊薄是机制 |
| 自动执行治理提案是安全的 | **证伪**——自动退役/降级比仅信用低 −0.126；每轮误杀约 23/92 个技能（Exp 017） | **审批门是承重墙。**提案就是提案 |
| 毒性冷层有效 | **方向对、未过线**——精确率 1.0、干净种群零伤害，效用 +0.0206 对 +0.025 线（Exp 018/019） | 证据供给长起来之前，结构价值记零 |

完整记录——方法、原始数字、证伪线、未验证项——见
[docs/SELECTION_LOOP.md](docs/SELECTION_LOOP.md) 与 [experiments/](experiments/)。
历史数字来自作者的受控实验，是立项依据，不是基准跑分。悬而未决的问题是外部
用户是否愿意回传履约信号——这是项目的生死线，放弃信号已预注册在
[docs/EVOLUTION.md](docs/EVOLUTION.md)。

## 状态

- **v0.3.3 已发布**——gap 报告带证据覆盖分母与 verdict；零缺口结论明说未覆盖范围，不再读成无缺口。v0.3.2——回路端到端跑通：注册表、选择器、账本、policy、audit、
  capture、隔离区、organize、hub、gap、network、breed、checkup、doctor、
  trace、bench。240 个测试，CI 覆盖 Ubuntu + Windows × Python 3.10–3.13。
- **不宣称**——记忆种群、宿主内传感器（捕获是 opt-in、agent 自报，并如此标注）、
  自动执行 policy、涌现智能。生态是设计；涌现必须自己挣证据。
- **已知限制**——重叠/网络计算是 O(n²) 纯 Python（几百个技能需数秒）；
  选择质量取决于描述质量。

## 文档

- **根基**——[愿景](docs/VISION.md) · [定位](docs/POSITIONING.md) · [原则](docs/PRINCIPLES.md)（[中文](docs/PRINCIPLES.zh-CN.md)）
- **设计**——[架构](docs/ARCHITECTURE.md) · [进化机制](docs/EVOLUTION.md) · [选择回路](docs/SELECTION_LOOP.md)
- **指南**——[证据与宿主适配](docs/EVIDENCE.md) · [治理门](docs/ORGANIZE.md) · [自动记账协议](docs/AUTO_RECORD.md)（[中文](docs/AUTO_RECORD.zh-CN.md)）· [分发](docs/DISTRIBUTION.md)
- **田野记录**——[技能生态管理五个月](docs/reports/田野案例-技能生态管理五个月-20261221.md) · [体检报告](docs/reports/)

## 姊妹项目

- [compute-recycling](https://github.com/Greatbeing/compute-recycling)——技能与代码
  资产的来源、提取、验证与回收率计量。回收管进来的东西；SkillsEco 管生态系统。
- AI-Knowledge-Bank——智能复用与资产沉淀。

## 参与贡献

欢迎 issue 与 PR。两条家规，因为这个项目存在的理由就是可审计：

1. **主张需要记录。** 文档里的功能或效果数字必须能追溯到测试、账本记录或实验
   报告；负结果保留，不删除。
2. **提案就是提案。** 任何退役、降级、改写用户技能的动作都不得绕过审批门。

提交前跑测试：`PYTHONPATH=src python -m unittest discover -s tests`。
如果你在自己的种群上用 SkillsEco，最有价值的贡献是一个履约信号：开一个 issue，
说说体检发现了什么、账本的判断与现实是否一致。

## 许可证

MIT——见 [LICENSE](LICENSE)。
