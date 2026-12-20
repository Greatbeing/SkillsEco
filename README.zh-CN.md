# SkillsEco

[English](README.md) | **中文**

**核心理念：skills 应该像生态系统一样自组织、持续演化和涌现。**

**AI 技能生态体系管理 —— 每一个 skill 都有自己的生态位。**

> 状态：**v0.2 MVP（2026-12-19）**。最小闭环已跑通并补上证据链：种群登记、选择器、履约账本（selection 事件 + `run_id` 关联实际执行）、选择压策略、关系网络（七层边）、繁殖/物种形成、CLI、测试。v0.2 修复了 v0.1 评审发现的编码、证据链、XSS、种子门槛、血统/隔离区一致性、成本口径与可移植性问题，详见 [docs/MVP_V0.2.zh-CN.md](docs/MVP_V0.2.zh-CN.md)。记忆种群、宿主内传感器、冲突检测、策略自动执行**尚未实现**；除下文可对账实验外，不宣称通用效果数字。宣称的每一件，都要有履约记录可对账——这正是本项目立身之本。

## 快速开始

零依赖，Python ≥ 3.10。

```bash
pip install -e .
skillseco --version
skillseco scan        # 默认扫描 ~/.claude/skills、~/.agents/skills、~/.codex/skills、~/.config/opencode/skills、~/workspace/custom-skills
# 也可重复指定根目录：skillseco --roots <dir1> --roots <dir2> scan

# 1) 选择：默认把本次推荐写成 selection 事件并输出 run_id
skillseco select "深度调研社交媒体痛点" --task-type research
# 2) 实际执行后凭 run_id 记账：未给 task 时沿用选择时的任务文本
skillseco record --run-id <run_id> --composition social-research \
  --outcome success --baseline-run-id <baseline_run_id> --review-burden 2 \
  --elapsed-min 30 --harness claude-code
# 无 run_id 的手工记账（标记 legacy_unlinked；种子记录永不计入门槛）
skillseco record "该任务" --composition deep-research --outcome success \
  --task-type research --seed
skillseco report      # gain/regression 双报 + 证据链对账
skillseco policy      # 固化/降级/退役提案 + RSI 隔离区队列（审批闸后）
skillseco network     # 技能关系网络：互补/相邻/替代/交叉引用/桥接/血统/链式先后七层
skillseco network --format html --out network.html  # 力导向可视化页
skillseco breed       # 物种形成：账本证据达标、可杂交的亲本对
skillseco breed --parents a,b --name offspring  # 已达标亲本才有子代脚手架
```

持久配置在 `~/.skillseco/config.json`（`roots` / `overlay` / `stopped` / `meta` / `ledger`），格式见 `examples/config.example.json`；`--overlay` 可声明触发描述修复、role/family 与可选 `sequences`（链式先后），个人技能分类不再硬编码在源码里。
`record` 默认校验组合里的技能名已在扫描种群中，防幽灵技能；确需记录种群外技能时加 `--allow-unknown`。

证据链（`run_id`）：正常 `select` 会把本次推荐写成 selection 事件并返回 `run_id`（确需不记时用 `select --no-record`）；实际执行后用 `record --run-id <run_id>` 把**实际执行**的组合关联到该推荐，未知 run_id、任务不匹配、同一 run 重复评估都会被拒绝。linked 成功但无基线只是任务成功、不是实测增益（记为 `neutral`）：linked 记录的基线标签必须用 `--baseline-run-id` 指向同任务的已记录评估，自报的 `--baseline-outcome`（`reported_claim`）只接受于 legacy 无关联记录；这类记录保持可读，并在报告中单独计为 unlinked 证据。

语义选择走任意 OpenAI 兼容 embedding 端点（`SKILLSECO_EMBEDDING_BASE_URL/_API_KEY/_MODEL`）；未配置时 TF-IDF 降级运行，结果中明示。见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

### Google Gemini embedding 配置示例

Google Gemini 提供 OpenAI 兼容的 `/embeddings` 层；本机配置使用纯文本模型 `gemini-embedding-001`（3072 维）。在 PowerShell 设置用户级变量（重新打开终端生效；API key 复用已有的 `GEMINI_API_KEY`，不要把 key 写进仓库）：

```powershell
[Environment]::SetEnvironmentVariable('SKILLSECO_EMBEDDING_BASE_URL', 'https://generativelanguage.googleapis.com/v1beta/openai', 'User')
[Environment]::SetEnvironmentVariable('SKILLSECO_EMBEDDING_MODEL', 'gemini-embedding-001', 'User')
[Environment]::SetEnvironmentVariable('SKILLSECO_EMBEDDING_API_KEY', $env:GEMINI_API_KEY, 'User')
```

- 生效判据：`skillseco select ...` 输出的 `"embedder"` 是 `openai-compatible-embeddings`；若仍是 `tfidf-fallback (lexical, degraded)`，说明新终端没有读到变量，或 `BASE_URL`/`MODEL` 为空。
- 首轮会为全部活跃技能建立嵌入缓存：`select` 嵌入全部活跃技能元数据（本机当前 265 条）+ 1 条查询；`scan` / `policy` / `network` 首轮另嵌入这些技能的触发描述做 niche 相似度。缓存位于 `~/.skillseco/cache/embeddings-<端点+模型哈希>.json`，键是文本 SHA-256，不存明文；之后重复任务只嵌入未命中缓存的新文本。每批完成后立即落盘，429 中断后可续跑。本机 `select` 冷启动约 3.6 分钟（265 条元数据 + 查询）；`scan`/`policy`/`network` 再嵌入 265 条触发描述约 3.2 分钟，合计约 6.9 分钟，缓存 38.8 MB / 561 条向量。
- 稠密向量校准（2026-12-19 实测）：`gemini-embedding-001` 的原始余弦有很高的共同基线（本机 265 技能上，无关任务/技能也可达 0.41–0.77），直接套 TF-IDF 的 `0.08` 阈值会把几乎所有技能判为相关。`select` 因此先对候选技能向量做总体均值中心化再算 cosine，输出 `"score_calibration": "centered-cosine"`，相关阈值 `0.20`；`scan` / `policy` 的生态位重叠阈值 `0.60`；`network` 的相邻阈值 `0.40`、重叠 `0.60`、同角色替代 `0.25`。`network --min-similarity` 不传时按 embedder 自动取校准值。
- 校准证据与残差：31 个真实中文任务（含 8 个明显无匹配任务）中，7 个无匹配任务正确返回空；`JSON 排序`与`TDD 修 bug`仍被 `external-api-quirk-db` 以 `0.209` / `0.262` 误配，这是当前 embedding 排序的已知残差，不应视为通用准确率。阈值是模型/种群特定的；换 embedding 模型或种群大幅变化后必须重新校准。
- 性能（本机热缓存）：单次 `select` 约 0.4–0.8 秒；`scan` 约 34.6 秒、`network` 约 39.9 秒、`policy` 约 50 秒（265 技能两两相似度是 O(n²)，当前纯 Python 计算）。
- 隐私与费用：任务文本与技能触发描述会发送到 Google 端点；隐私敏感时换本地 OpenAI 兼容端点。免费层额度与限流以 Google AI Studio 当前页面为准（作者本机 2026-12-19 实测 `gemini-embedding-001` 的免费层按输入条数计，报 `embed_content_free_tier_requests` 1000 条/天；日额度在太平洋时间零点重置，即冬令时 UTC 08:00 / 夏令时 UTC 07:00）。429 优先遵循 `Retry-After` 或响应里的 `retryDelay`；若要求等待超过 65 秒会快速失败并给出错误，不静默回退。
- 可选微调：`SKILLSECO_EMBEDDING_BATCH_SIZE`（默认 32）、`SKILLSECO_EMBEDDING_TIMEOUT`（默认 60 秒）、`SKILLSECO_CACHE_DIR`（默认 `~/.skillseco/cache`）。

## 战略与设计

- [产品愿景与边界](docs/VISION.md)
- [工程设计原则](docs/PRINCIPLES.zh-CN.md) ([English](docs/PRINCIPLES.md))
- [自动记账协议（2026-12-19 生效）](docs/AUTO_RECORD.zh-CN.md) ([English](docs/AUTO_RECORD.md))
- [生态机制与可证伪实验](docs/EVOLUTION.md)
- [产品定位与战略摘要](docs/POSITIONING.md)
- [首份生态体检报告（2026-12-18）](docs/reports/SkillsEco生态体检报告-20261218.md)（[HTML](docs/reports/SkillsEco生态体检报告-20261218.html)）
- [技能关系网络（2026-12-18）](docs/reports/skills-network-20261218.md)（[HTML 图](docs/reports/skills-network-20261218.html)、[JSON](docs/reports/skills-network-20261218.json)）
- [ljg 是一条链：sequence 层（2026-12-19）](docs/reports/skills-network-20261219.md)（[HTML 图](docs/reports/skills-network-20261219.html)、[JSON](docs/reports/skills-network-20261219.json)）

## 问题

AI 编程与 Agent 用户正在囤积技能（skills）、记忆与 MCP 工具，但没有生态管理：

- **上下文膨胀**：技能与工具全量塞入上下文，工具选择准确率随之崩塌（RAG-MCP 测得：检索子集工具选择准确率 43.13%，全量工具描述塞入仅 13.62%）。什么都进，等于什么都没选。
- **记忆反噬**（假设，本项目尚未实测）：记忆只进不出、没有退役机制，记得越多表现可能越差。
- **技能无管理**：装了几十个技能，重复、冲突、从未触发、悄悄腐烂，无人盘点；不知道哪些真的有效。
- **组合靠临场**：简单任务一个 skill 就够，复杂任务需要多 skill 组合乃至固化为工作流，但组合选择、履约记账与进化没有闭环。
- **宣称不可对账**：生态里大量「自动组合 / 自我进化」的宣传没有第三方履约记录可核。宣传占位 ≠ 格子被占。

## 定位：生态位

SkillsEco 把用户的技能与记忆看作一个**生态种群**，而不是一堆文件：

- 每一个 skill 都有自己的**生态位**（niche）：它在什么任务上、与谁互补、履约如何。
- **重复** = 生态位重叠竞争；**组合** = 生态位互补覆盖；**退役** = 生态位丢失；**高履约组合固化为工作流** = 物种形成。
- 技能、记忆、上下文是同一种东西的三种状态：**技能是固化的记忆，记忆是未固化的技能，上下文是两者被任务激活的工作集。**
- 因此产品管的是**激活的选择**：任务进来，在上下文预算内选技能子集（记忆子集尚未实现）；履约后记账；低履约技能降级退役、技能组合固化为工作流——同一条进化链（记忆晋升为设计，未建成）。

一句话：**变异免费的时代，选择是最贵的服务。** 技能的供给已经过剩且易腐，稀缺的是选择压——谁该上场、谁该退场、哪种组合值得遗传。

## 形态

skill 是规程层（怎么做），MCP 是工具层（用什么做），Agent 占编组执行。SkillsEco 是之外的**选择系统**：

1. **种群登记**：跨宿主盘点技能（.claude / .agents / .codex 等目录），识别重复与生态位重叠。记忆盘点与冲突检测尚未实现。
2. **选择器**：按任务与上下文预算做激活选择——简单任务单技能，复杂任务多技能组合。
3. **履约记账**：记录每次组合在什么任务上成功、审查负担多少、哪里负迁移。账本随人走，不随宿主走。
4. **选择压策略**：据履约记录自动降级、退役、晋升与固化。只记账不改变选择的账本是档案馆，不是进化系统。
5. **可对账**：每条建议与判定都能回溯到履约记录；负结果保留在案。

设计原则（复杂性系统）：只设计三条简单规则——契约匹配、履约记账、选择压力——不设计组合结果。组合与工作流物种由真实任务流涌现，不由静态规则表写死；静态规则必然在任务分布漂移面前露馅。

## 已验证与已证伪（立项依据）

立项前做过一轮研究与实验，负结果同样保留（**口径说明：以下数字出自早期作者报告 `docs/reports/`，原始数据与脚本未随仓库发布，第三方目前无法复算；v0.2 未重跑这些对照实验，仅作为历史立项依据引用**）：

- **已证伪**：把技能加工成「契约资产」不产生增量（预注册首测：契约加工臂界内质量 0.917 < 渐进披露臂 1.000，审查负担更重）。增量在选择与治理动作，不在资产形态。
- **已验证**：技能增量在等算力对照下真实存在（0.917 vs 0.667）；裸转储有害（唯一负迁移来自全量塞入）。
- **调研支持**：社交痛点调研显示痛点真实且付费结构已形成——存 / 装 / 看免费，验证 / 策略 / 审计收费；但跨宿主的履约账本、组合级信用分配与自动退役无人占。
- **未验证**：外部用户是否愿意回传任务成败信号。这是生死线，路线中预注册了放弃信号。
- **已证伪（2026-12-18 对照实验）**：无条件账本信用无增量——有账本臂比无账本臂低 0.125 分/任务，种子信用挤进不相关任务。修正已落地：语境信用（task_type/host_model 标签、信用按语境相似度收缩、种子记录降权并在真实记账达 20 条或首条 regression 时到期）与目标函数五元向量记账（Q/T/C/L/R 报向量，权重标定前不合成单一分）。复测已于真实记录达 22 条含 regression 时运行：账本信用本样本转正（B−A=+0.500/任务），但语境信用未赢全局信用（C−B=−0.075/任务，证伪线②触发——保留简单全局信用，语境增量不宣称；10 任务 2 盲评，选择质量非执行结果）。
  - **v0.2 实现口径**：选择器只在调用方显式传入语境信用时才调整分数（`select` 默认不花任何信用；CLI `select` 传 `task_type`/`host_model` 语境信用，无语境标签时权重为 0，不退回无条件全局信用）；该实现是否带来增量需靠后续真实账本复测，当前不宣称。以上实验数字均来自作者报告，原始数据/脚本未入库，v0.2 未重跑。
- **已修复（2026-12-18，解决过程即验证）**：跨语言契约沉默（英文描述技能对中文任务不可见）以 overlay 追加修复；探索配额加相关性门，多样性保护不再注入无关技能；维护专用 meta 技能登记但永不被选中。

## 路线

- **0–14 天（证据期）——大部已跑**：对照实验与三臂复测已完成（结果见上）；真实记账、体检报告、关系网络、第一次物种形成已交付。仍未完成：记忆反噬事件记录与外部履约信号。
- **15–45 天（第一个外部信号）**：体检报告形态获客，验证外部用户回传成败信号的意愿；拿不到信号则降级或停。
- **季度（治理产品化）**：自动退役 / 固化带批准闸、脱敏组合信用数据、订阅验证。

放弃信号预先写死：组合选择不赢基线、外部信号 45 天为零、涌现假设 90 天全无观测信号、激活选择降占用也降履约——任一触发，按预注册处置，不事后改判据。

## 姊妹项目

- [compute-recycling](https://github.com/Greatbeing/compute-recycling)：算力回收——技能与代码资产的来源、提取、验证与回收率计量。回收管进来，SkillsEco 管生态。
- AI-Knowledge-Bank：智能复用与资产沉淀。

## License

MIT
