# 自动记账协议

[English](AUTO_RECORD.md)

状态：**2026-12-19 生效**（他已批准）。这份协议让演化规则二「选择记账」
在实际上成立。靠想起来才记的账本是成功样本集；分母是诚实的基础设施。

## 协议

1. **谁记**：Muse 在完成实质任务后自己记，不等提醒，不在聊天里逐条汇报。
2. **记什么**：只记真正激活了技能组合的任务（research/review/build/write/
   visual/ops）。纯闲聊、简单问答、定时任务例行交付不记，不灌水。
3. **怎么记**：`skillseco record` 带全字段——task 一句话、--composition
   实际用的技能、--outcome 如实四选一（success/partial/failure/
   negative_transfer）、--task-type 语境标签（实际必填，账本校验取值）、
   --host-model、--elapsed-min、--review-burden 按实际返工估、失败或负迁移
   必须写 --risk-note。**失败与 regression 与成功同等优先，不许只记好的。**
4. **不记什么**：不记工作保密内容、不记凭据；task 脱敏到任务类型层面。
5. **何时汇报**：静默积累，只在两个时点出声——(a) 复测触发（真实 ≥20 条
   且含 regression，2026-12-18 已达，下一个触发是标注缺口补齐后的语境信用
   复测）；(b) 每周进化复盘报一行进度。不新增定时任务。
6. **他可随时叫停**：一句「停记账」即停；outcome 有异议以他的裁决为准，
   以追加更正改账，不改历史。

## 语境标注（2026-12-19 新增）

早期记录在 task_type 存在之前记的，或记成了技能生态位而非任务语境。
历史不编辑：更正写进账本旁的 `ledger-annotations.json`
（`{entry_id: {task_type, reason}}`），读取时应用，原标签保留为
`task_type_original`。补记真实但未记账的任务必须在 note 里明说，
组合是推断而非实录的也要明说。

## 验收

真实记录持续增长且含 regression，或如实报告为什么没增（任务量不足/
口径太严）。不为凑数降低记账标准。
