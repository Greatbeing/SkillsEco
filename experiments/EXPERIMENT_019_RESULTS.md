# Exp019 结果：剥离只挪动一点，判据仍未过，结构价值继续记零

日期：2026-12-22。预注册 `EXPERIMENT_019_PREREGISTRATION.md`
（结果前提交 78f4150）。与 Exp018 完全同构（同 seed/DGP/毒性集/
16 配对 rep × 5 臂 × 3 regime），唯一变量：臂 D 毒性判定换
周期内剥离 `peel_toxicity`（活系统同代码路径）。原始数据
`results_019.json`。

## 判据裁决

| 判据 | 线 | 结果 | 裁决 |
|---|---|---|---|
| 1 猎毒效用 | toxic D−B ≥ +0.025 | **+0.0231** [0.0112, 0.0351]（Exp018 +0.0206） | **未过**（差 0.0019） |
| 1 检出精确率 | ≥ 0.7 | **0.923**（13 冷层 12 真毒性，1 误报 find-skills） | 过 |
| 2 召回改善 | > 0.086，目标 ≥ 0.25 | **0.094** | **未过目标**（仅微升） |
| 3 干净非劣效 | clean D−B 效用/曝光 ≥ −0.01 | 0.000 / 0.000 | 过 |
| 4 分离 | toxic \|D−C\| ≥ 0.01 | +0.0227 | 过 |

按预注册：**结构价值继续记零**。剥离机制假设基本被证伪为
召回杠杆——它确实多抓了 2 个毒性（verified-repair、
fix_verification 各 1/16，Exp018 只抓 code-review/tdd），
效用 +0.0206→+0.0231，但召回 8.6%→9.4% 离 25% 目标很远。
瓶颈不是 rate_without 污染，是长尾毒性运行数本身太少：
4 epoch × 50 抽样下多数毒性技能证据量不过后验线，
对比再干净也变不出样本。按预注册承诺，不再以估计量
微调为由重测同一判据；下一杠杆只有证据供给。

注：clean regime D 冷层均值 0.06（16 rep 中 1 次误冷），
效用/曝光零影响——冷层可逆的代价结构成立，但精确率
从 1.0 降到 0.923 是剥离的真实成本，如实记账。

## 各 regime 效用

| regime | A 对照 | B 信用 | C +audit | D 剥离猎毒 | E 旧 policy |
|---|---|---|---|---|---|
| clean | 0.533 | 0.533 | 0.533 | 0.533 | 0.488 |
| polluted | 0.533 | 0.531 | 0.531 | 0.531 | 0.484 |
| toxic | 0.367 | 0.364 | 0.365 | **0.387** | 0.473 |

E 焦土清洗 toxic 效用仍最高（E−B +0.109），代价曝光
−0.119、clean −0.046 不变。猎毒要赢效用，召回仍是生死线，
而召回的解不在估计量，在证据量与证据质量。

## 同批活系统交付（工程验收）

- **剥离入活系统**：`organize` 周期用 peel_toxicity，
  提案带 peel_round；构造例验证头部毒性掩盖长尾时
  单轮只抓头部、剥离抓两个（tests/test_organize.py）。
- **baseline 默认字段**：capture outcome 事件
  `--baseline-outcome/--baseline-run-id`；completeness 报告
  baseline 覆盖率 + missing run_ids；organize 周期报告
  baseline 覆盖率、missing 数、毒性武装度（中位对比运行数、
  达 min runs 技能数）。缺失可见可计数，不伪造。
- **30 天 shadow 放行线**：shadow 提案落盘
  `organize-shadow.jsonl`（adjudication 待人工裁决）；
  放行判据 ≥10 已裁决且精确率 ≥0.5，沉默不等于通过
  （`shadow_release_gate`）。周期运行说明入 docs/ORGANIZE.md
  （shadow 先行，cron 示例）。
- **真实 shadow 首轮（2026-12-22）**：82 技能、8 direct、
  0 冷层（正确沉默）、1 条 L2 提案已入 shadow 日志；
  baseline 覆盖率 2.4%（41/42 missing）、武装度中位
  运行数 2.0、仅 3 技能达 min runs——毒性层无弹药的
  量化现状。gate：已裁决 0/10，未放行。
- 168 测试全过（164 + 剥离 2 + shadow/gate 1 + baseline 1）。

## 下一步（证据供给，不再调估计量）

1. shadow 周期运行 + 提案裁决攒到 10 条，30 天 gate 裁决
   L1 自动化是否放行。
2. baseline 覆盖率从 2.4% 往上提：记录环节默认填 baseline，
   覆盖率进每周期报告追踪。
3. 账本向 200 条攒（capture 已接自动记账）；证据量上来后
   再谈结构价值复测，判据线不变。
