# 自动记账协议

[English](AUTO_RECORD.md)

状态：**2026-12-19 生效**（他已批准）；v0.2 补充证据链流程。这份协议让演化规则二「选择记账」在实际上成立。靠想起来才记的账本是成功样本集；分母是诚实的基础设施。

## 协议

1. **谁记**：Muse 在完成实质任务后自己记，不等提醒，不在聊天里逐条汇报。
2. **记什么**：只记真正激活了技能组合的任务（research/review/build/write/
   visual/ops）。纯闲聊、简单问答、定时任务例行交付不记，不灌水。
3. **怎么记（v0.2 两步）**：
   - 先 `skillseco select "<task>" --task-type <标签>`：默认把本次**推荐**写成
     selection 事件并输出 `run_id`（不想落盘加 `--no-record`）。selection 事件
     不计入履约次数。
   - 执行后用 `skillseco record --run-id <run_id> --composition <实际技能> ...`
     记账：账本把**实际执行**关联到该推荐（`linkage: linked`），并自动继承
     task / task-type / host-model；`--composition` 必须写实际用的技能，不抄推荐。
   - 字段：`--outcome` 如实四选一（success/partial/failure/negative_transfer）、
     `--task-type` 语境标签（账本校验取值）、`--host-model`、`--elapsed-min`、
     `--review-burden` 按实际返工估、`--harness` 执行宿主、失败或负迁移必须写
     `--risk-note`。有同任务的已记录对照（另一条 evaluation）时，用
     `--baseline-run-id <其 run_id>` 关联基线。linked 记录（带 `--run-id`）的
     基线标签必须有此关联，自报的 `--baseline-outcome`（`reported_claim`）
     在 linked 记录上会被拒绝，只接受于 legacy 无关联记录。
   - **失败与 regression 与成功同等优先，不许只记好的。**
4. **不记什么**：不记工作保密内容、不记凭据；task 脱敏到任务类型层面。
5. **何时汇报**：静默积累，只在两个时点出声——(a) 复测触发（真实 ≥20 条
   且含 regression；下一个触发是标注缺口补齐后的语境信用复测）；(b) 每周进化
   复盘报一行进度。不新增定时任务。
6. **他可随时叫停**：一句「停记账」即停；outcome 有异议以他的裁决为准，
   以追加更正改账，不改历史。

## 证据链规则（v0.2）

- **linked**：`record --run-id` 成功关联 selection 事件。任务文本、task_type、
  host_model 必须与选择时一致，否则拒收；一个 `run_id` 只能评估一次。
- **linked 成功但无基线**：记为 `neutral`（任务成功 ≠ 相对基线有增量），
  在 report 的 `linked_success_without_baseline` 单列；仍产生排名信用。
- **legacy_unlinked**：未带 `run_id` 的手工/旧记录，保留历史分类口径，但在
  report 中与 linked 分开计数（`linked_runs` / `unlinked_runs`）。
- **种子记录**（`--seed`）：用于冷启动排名信用（半权、可到期），
  **永不计入**晋升/降级/退役/隔离区毕业门槛，也不能与 `run_id` 同用。
- **幽灵技能**：`record` 默认校验 `--composition` 里的技能名在扫描种群内，
  否则拒收；确需记录种群外技能显式加 `--allow-unknown`。
- **坏行**：账本读取跳过损坏 JSON 行并在 report 的 `corrupt_lines` 计数，
  不因单行损坏丢整本账；追加写入带跨进程锁与 fsync。

## 语境标注（2026-12-19 新增）

早期记录在 task_type 存在之前记的，或记成了技能生态位而非任务语境。
历史不编辑：更正写进账本旁的 `ledger-annotations.json`
（`{entry_id: {task_type, reason}}`），读取时应用，原标签保留为
`task_type_original`。补记真实但未记账的任务必须在 note 里明说，
组合是推断而非实录的也要明说。

## 验收

真实记录持续增长且含 regression，或如实报告为什么没增（任务量不足/
口径太严）。不为凑数降低记账标准。
