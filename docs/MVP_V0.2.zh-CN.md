# SkillsEco v0.2 MVP：评审缺陷修复与本机使用说明

日期：2026-12-19。基线：`main` @ `f3a076c`（v0.1）；开发分支 `mvp-v0.2`；版本 `0.2.0`。

## 结论

v0.2 MVP 已落地并安装到本机（editable 指向 `C:\Users\Administrator\Documents\Default Project\SkillsEco`），目标是把 v0.1 评审中**能被证据确认的缺陷**修掉，并形成可长期本机运行的最小闭环：

```
select（默认落 selection 事件，输出 run_id）
   → 实际执行
   → record --run-id（校验任务/语境一致、防幽灵技能、防重复评估）
   → report / policy / breed（只用非 seed 证据过门槛）
```

自动化测试 108 条全部通过（`python -m pytest -q`；`python -m unittest discover -s tests -v` 同样通过）。本机真实 skill roots 的扫描、选择、记账、报告、策略、网络 HTML 已跑通（见下）。

## 修了什么（评审缺陷 → v0.2 改动 → 证据）

| 评审发现（v0.1） | v0.2 改动 | 验证 |
|---|---|---|
| Windows 默认 cp936 下读 UTF-8 文件崩溃/乱码 | 新增 `io_utils.py`：`read_text`（UTF-8-sig）、`write_text`（UTF-8、LF）；所有模块读写显式 UTF-8；`configure_stdio()` 对非 tty 输出流重配 UTF-8 | `tests/test_encoding.py`（含仓库 examples 在本机 cp936 下读取、坏字节不崩溃并进 `encoding_errors`）；CLI 实跑中文正常 |
| HTML 图谱可被 `</script>`/标题注入 | `render_html` 标题 `html.escape`；嵌入 JSON 转义 `<`/`>`/`&`/U+2028/U+2029；前端全部改用 DOM `textContent`，无 `innerHTML` | `test_render_html_escapes_script_injection_and_title`、CLI 端到端含恶意 task；本机输出 `</script>` 仅 1 个（自身闭合）、0 个外链 |
| 证据链没有闭环（只有结果，无“推荐→执行”关联） | 账本 schema v2：`record_selection` 写 `event_type="selection"` 事件并生成 `run_id`；`record(run_id=..., baseline_run_id=...)` 校验任务文本 / `task_type` / `host_model` 与选择一致，拒绝重复评估；`baseline_run_id` 必须指向同任务的已记录评估；linked 成功但无基线归 `neutral`；旧记录 `legacy_unlinked` 分开计数；坏行跳过并计数；追加写加跨进程锁 + `fsync` | `tests/test_evidence_chain.py`（22 条：8 账本 + 4 种子门槛 + 10 CLI E2E）；本机实跑 select→record→report：`linked_runs=1`、`baseline_claimed_runs=1`、`gains=1` |
| `select` 默认花全局信用，与“无条件信用已证伪”矛盾 | `selector.select` 默认不花信用（`credit_mode: none`）；只有显式传入语境信用才 ±0.05 封顶调整；CLI 传 `ledger.contextual_credit(task_type, host_model)` | `test_selector_advanced.py`、CLI E2E 断言 `credit_mode=none` |
| 种子记录混入门槛、冷启动保护与“重复 regression”文案矛盾 | 所有门槛（policy 晋升/降级/退役、quarantine 毕业、breed 资格）只读非 seed `evidence` 块；`>=2 regressions` 覆盖冷启动保护；`thresholds.seed_policy` 明示 seeds 永不计入门槛 | `SeedThresholdTest`（4 条）、隔离区毕业测试 |
| `activation_cost` 只算元数据，预算严重低估 | `Skill.metadata_cost = len(trigger_description)+len(name)`；`activation_cost = len(SKILL.md 全文)`（无正文合成技能回退元数据）；结果分别报 `metadata_chars` / `activation_chars`，预算按后者硬截断 | `SelectorCostTest`、`test_selector_budget.py`、CLI 真实技能（`activation_chars` > `metadata_chars`） |
| 个人技能名（ljg/cangjie/luxun…）硬编码在源码 | role 推断仅保留通用命名启发式，个人/库特定 role、family 走 overlay；`family_of` 通用规则（`*-writing`、连字符前缀、否则 `core`），overlay `family` 优先；`network.SEQUENCE_LINKS` 删除，改由 overlay `sequences` 经 `load_sequences` 注入；HTML 家族配色动态生成 | `test_writing_layer_roles_inferred`、`test_family_of`、`test_sequence_ljg_chain_directed`、`test_example_overlay_declares_sequences`；源码检索无个人技能名残留 |
| 多代血统只压制直接父辈 | `ancestors()` BFS 遍历整条祖先链，后代选中即压制所有祖先（有环安全） | `TransitiveSubsumptionTest`（3 条） |
| 隔离区统计只看顶层计数，seed 混入 | `quarantine_report` / `selector` 读嵌套 `evidence`（非 seed）；纯自生成种群无 eligible 时，探索配额仍可给出 `quarantine_trial` 自举 | `test_quarantine_graduation_ignores_seeds`、`SeedUnderSamplingTest` |
| `breed --min-gains` 与 `eligible` 不一致；`--parents` 不校验资格 | `pair_evidence(entries, min_gains)` 与 `eligible_pairs` 同源；`breed --parents` 必须命中 `eligible` 才渲染脚手架，校验 `--name` | `test_breed.py`、`test_breed_cli_enforces_eligibility` |
| `record` 可写幽灵技能 | 默认先扫描种群校验 `--composition` 技能名，未知则退出码 2；`--allow-unknown` 显式放行 | `test_ghost_skill_rejected_unless_allowed` |
| `--roots nargs="*"` 吞掉后续子命令；`network`/`breed` 等异常裸栈 | `--roots` 改 `action="append"`（可重复）；CLI 统一友好报错退出码 2；`python -m skillseco` 可用 | `test_roots_flag_repeatable` 等 |
| 规模问题：300 技能网络 4 万+ 边、8.5MB HTML | 七层每层确定性上限 `DEFAULT_MAX_EDGES`（complement 5000 / niche 4000 / substitute 2000 / cross_ref 5000 / bridge 3000 / lineage 3000 / sequence 1000），按权重保留最高者，截断数写 `summary.edges_truncated` 并加 caveat | `test_edge_caps_and_truncation_reported`；本机 266 节点：TF-IDF 749 边 / Google embedding 校准后 771 边，HTML 284KB |
| 示例 overlay 含非法 role `diagnose`，缺 sequences | `diagnosing-bugs.role` 改 `analyze`；`cangjie.family` 改 `writing-engines`；加入 25 条作者声明的 `sequences` | `test_example_overlay_declares_sequences` |
| 网络模块遇到 selection 事件崩溃（v0.2 自查发现） | `network` 只吃 `event_type != "selection"` 且有 `outcome` 的评估记录；CLI 只传 `ledger.evaluations()` | `test_network_ignores_selection_events_in_ledger` |
| 嵌入客户端无测试覆盖；Google OpenAI 兼容端点省略首条 `index`、64 条批次超时、免费层 429 需等待 | 补测响应校验（缺字段/数量不符/重复 index/布尔或空向量/维度不一致）、磁盘缓存（哈希键、不存明文）、维度变化护栏、未配置时回退 TF-IDF 并标注；默认批 32 / 超时 60 秒，兼容省略的 `index=0`，429 遵循 `Retry-After`/Google `retryDelay`（要求等待 >65 秒快速失败），每批完成即落盘，CLI 对嵌入错误友好报错不裸栈 | `tests/test_embedder.py`（11 条）、`test_embedding_error_is_reported_without_traceback` |
| 真实稠密 embedding 的原始余弦基线高（本机无关任务/技能可达 0.41–0.77），旧 TF-IDF 阈值 0.08/0.15/0.45 失效，会把几乎所有技能判为相关 | 新增 `dense.py`：选择器/注册表先减总体均值再算 cosine；`select` 输出 `score_calibration=centered-cosine`，相关阈值 0.20；`scan`/`policy` 生态位重叠 0.60；`network` 相邻 0.40 / 重叠 0.60 / 同角色替代 0.25；`network --min-similarity` 默认按 embedder 校准 | `DenseCalibrationTest`（3 条）、`test_dense_pair_similarity_is_centered`、`test_dense_network_uses_calibrated_thresholds`、`test_dense_embedder_declares_calibrated_thresholds`；31 任务 + 34,980 对校准 |

## 本机实测（2026-12-19）

- 扫描真实 roots（`~/.claude/skills`、`~/.agents/skills`、`~/.codex/skills`、`~/.config/opencode/skills`、`~/workspace/custom-skills`）：`total=266`、`active=265`、`meta=1`、`duplicates=160`（嵌套副本按名字去重，先到先得）、`encoding_errors=0`、`overlay_unused=11`（本机不存在的示例 overlay 键，仅提示）；耗时约 4 秒。
- （配置前 TF-IDF 降级）`select "深度调研社交媒体痛点并写一份报告" --task-type research --seed 7`（临时账本）：生成 `run_id=c299d28c15eb4812`，`selection_persisted=true`，`activation_chars=2998`、`metadata_chars=375`、`budget_chars=32000`；`embedder=tfidf-fallback (lexical, degraded)`（本机未配置 embedding 端点）。
- （Google 真实 embedding，2026-12-19）同一任务：`embedder=openai-compatible-embeddings`、`score_calibration=centered-cosine`、`complexity=simple`、`composition=[last30days 0.226]`、`activation_chars=31662`；热缓存进程 4.4 秒。31 个真实任务复跑共 16.98 秒：7/8 明显无匹配任务返回空；`JSON 排序`误配 `external-api-quirk-db` 0.209，`TDD 修 bug` 顶项也是 `external-api-quirk-db` 0.262，属已知残差。
- `record --run-id ... --composition ljg-invest --outcome success --baseline-outcome partial --elapsed-min 12 --review-burden 2 --harness opencode`：`linkage=linked`、`class=gain`、`followed_recommendation=true`；`report`：`runs=1`、`selection_events=1`、`linked_runs=1`、`baseline_claimed_runs=1`、`corrupt_lines=0`。
- （配置前 TF-IDF）`policy`（约 3.2 秒）：31 条 `niche_overlap` 提案（TF-IDF 词面相似代理，弱证据）；`quarantine.quarantined=0`；`actions` 不含晋升/退役（无足够非 seed 证据）。
- （Google embedding）`scan` 34.6 秒：266 技能、31 对生态位重叠，最近对 `bench-design-taste × bench-font-aesthetics` 0.781；`policy` 50.1 秒：31 条 `niche_overlap` 提案、隔离区 0；`network` 39.9 秒：266 节点、771 边（complement 0 / niche 232 / substitute 274 / cross_ref 202 / bridge 49 / lineage 0 / sequence 14）、无截断；HTML 284KB、无外链、`innerHTML` 0 次。
- （配置前 TF-IDF）`network`：266 节点、749 边（complement 0 / niche 198 / substitute 279 / cross_ref 202 / bridge 56 / lineage 0 / sequence 14）、无截断；HTML 283KB，单文件无外链，仅 1 个 `</script>`（自身），`innerHTML` 出现 0 次。

## 本机配置与使用

已创建 `~/.skillseco/config.json`（此前不存在，未覆盖任何文件）：

- `roots`：上列五个默认根（`~/workspace/custom-skills` 目前不存在，缺失根不告警，便于以后新建）；
- `overlay`：指向本项目 `examples/trigger-overlay.json`（绝对路径）；其中未命中本机技能的键会在 `scan` 的 `overlay_unused` 里列出，不影响使用；换机器或移动项目时改这一行即可；
- `ledger`：`~/.skillseco/ledger.jsonl`（首次 `record` 时自动创建）；
- `stopped: []`、`meta: []`（`meta` 还可由 overlay 指定；本机扫描因 overlay 中 `ljg-push` 的 `status: meta` 而 `meta=1`）。

日常闭环（详见 README.zh-CN.md）：

```powershell
skillseco select "<任务文本>" --task-type research   # 记下输出的 run_id
# 实际执行……
skillseco record --run-id <run_id> --composition <实际用到的技能> --outcome success|partial|failure|negative_transfer `
  --baseline-outcome <自报基线> --review-burden 2 --elapsed-min 30 --harness opencode
skillseco report
skillseco policy
skillseco network --format html --out network.html
skillseco breed
```

文字语义选择要启用真实 embedding：设置 `SKILLSECO_EMBEDDING_BASE_URL`、`SKILLSECO_EMBEDDING_MODEL`、`SKILLSECO_EMBEDDING_API_KEY`（任意 OpenAI 兼容 `/embeddings` 端点；注意任务文本与技能触发描述会发往该端点，隐私敏感时用本地端点）。Google Gemini 的具体配置、免费层额度与重试行为见 `README.zh-CN.md` 的 “Google Gemini embedding 配置示例”。未设置时代码自动用 TF-IDF 降级并在结果中标注 `tfidf-fallback (lexical, degraded)`。真实稠密向量的阈值不是通用的：换模型或种群大幅变化后要按 `docs/ARCHITECTURE.md` 的校准口径重测。

## 诚实边界与已知限制

- **历史实验数字未重跑**：`README` 与 `docs/reports/` 里的 0.917 / 1.000 / −0.125 / +0.500 等均来自作者早期报告，原始数据与脚本不在仓库，v0.2 无法复算；文档已标注为“历史立项依据、第三方不可复现”。
- **TF-IDF 降级（仅未配置 embedding 或显式 `--embedder tfidf` 时）**：选择器是词面匹配（本机实测示例任务仅命中一个弱相关技能 `ljg-invest`，分数 0.118），这属于降级质量，不代表语义选择效果。`policy` 的 niche_overlap 提案同理只是词面相似提示。
- **稠密校准的残差**：中心化 + 0.20 相关阈值在 31 个任务上把 7/8 明显无匹配任务判空，但 `JSON 排序`/`TDD` 仍误配 `external-api-quirk-db`（0.209/0.262）。这是 embedding 语义排序的局限，不是“已解决”；阈值对模型与种群敏感，换模型/大改种群必须重新校准。Google 原始余弦在 265 技能上无关对也可达 0.41–0.77，不能直接套 TF-IDF 阈值。
- **未实现**：记忆种群、宿主内传感器、冲突检测、Shapley 边际信用、策略自动执行（仍只出提案）、跨用户脱敏数据、浏览器端大图（>几百节点）布局性能。
- **overlay 是作者示例**：`examples/trigger-overlay.json` 中的 role/family/trigger 修复与 25 条 `sequences` 是作者声明（契约核实、未实测连跑）；本机只有 7 条 overlay 描述修复和 14 条 sequence 边实际命中。要让本机其他技能获得正确 role/family，请在 overlay 里补充（不要改源码）。
- **性能**：`record` 默认要扫描 roots 校验技能名（本机约 4 秒）；`select` 热缓存约 0.4–0.8 秒；`scan` 约 34.6 秒、`network` 约 39.9 秒、`policy` 约 50 秒（265 技能两两相似度 O(n²) 纯 Python）。真实账本增长后若嫌慢，可加缓存/索引或向量化，这是下一步优化点。
- **账本口径**：linked 成功但没写 `--baseline-outcome` 且没有 `--baseline-run-id` 时记为 `neutral`（不冒充已测增益）；`--baseline-outcome` 是自报基线（`reported_claim`，合并 PR #1 规则后只接受于 legacy 无关联记录，linked 记录上拒绝），只有 `--baseline-run-id` 才是已记录对照（`linked_evaluation`）。`record` 目前不强制失败/负迁移必须带 `--risk-note`（协议要求，代码未硬校验）。
- **git 状态**：所有改动在 `mvp-v0.2` 分支，未推送远端；请审阅后决定是否合并/推送。

## 下一步迭代建议（按优先级）

1. ~~配置真实 embedding 端点~~（已完成 Google Gemini；下一步用同一批真实任务对比“TF-IDF 降级 vs 语义端点”的选择质量，并记录残差）。
2. 用 `select → record --run-id` 累积非 seed 真实记录（目标 ≥20 条且含 regression，才触发第一次真正的账本复测）；先不要用 `--seed` 凑门槛。
3. 账本满 3 条非 seed 共现记录后看 `breed`；满 5 条同任务评估后再用 `--baseline-run-id` 建立真实对照。
4. 给本机实际在用但未进 overlay 的技能补 `role` / `family` / 触发描述（看 `scan` 的 `overlay_unused` 与 `summary.roles` 分布）。
5. 若确认流程顺手再考虑：扫描/校验结果缓存、`record` 自动带上 `select` 的 run 信息（如把 run_id 写入环境变量）、Shapley 边际信用、`--risk-note` 硬校验。
