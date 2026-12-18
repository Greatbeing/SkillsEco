# SkillsEco 技能关系网络（2026-12-18）

88 个技能（active 78 / stopped 9 / meta 1），312 条关系边，五层关系、证据分级。
数据：[skills-network-20261218.json](skills-network-20261218.json) ·
可视化：[skills-network-20261218.html](skills-network-20261218.html)（力导向图，可按层过滤、搜索、点节点看关系）·
复现：`skillseco network [--format html --out network.html]`

## 五层关系

| 层 | 边数 | 证据 | 说明 |
|---|---|---|---|
| 互补组合 complement | 16 | 强 1 / 中 2 / 弱 13 | 账本共现 gain；最强 tdd×fix_verification（8 次全 gain） |
| 生态位相邻 niche | 25 | 弱（TF-IDF 词面代理） | 相似度 ≥0.15；重叠（≥0.45）0 对，最近 remotion-create×remotion-studio 0.433 |
| 替代竞争 substitute | 199 | 中（write 153）/ 弱 46 | 同 role；写作层一文一声为选择器强制规则，其余 role 为名称推断 |
| 交叉引用 cross_ref | 68 | 强声明 50 / 中 18 | 「不适用：用 X」重定向 50 + 点名提及 18；声明证据，未实测 |
| 桥接 bridge | 4 | 派生，不强于源边 | 跨家族跨 role 连接：cangjie↔deep-research、deep-research↔sanlian-writing、ljg-teach↔remotion-elements（源共现含 regression，疑噪声）、remotion-create↔teach |

## 结构读数

- **枢纽**：luxun-writing（度 13，靠声明边界边）、sanlian-writing / zhexuan-writing（11）、ljg-teach（9）。
- **中间人**（中介中心性）：ljg-teach 0.066、remotion-elements 0.039、sanlian-writing 0.030、deep-research 0.026——跨簇连接靠这几个，删了图就断成岛。
- **社区** 43 个，最大 18（写作引擎声明边团）、其次 8/7/6。
- **孤立节点 34 个**：9 个 stopped/meta 是预期（量化线已停、ljg-push 元技能），其余 25 个 active 技能与任何技能无声明或实测关系——ljg 认知层占大头（analogy/card/classic/mechanism/present/qa/relationship/roundtable 等）。

## 诚实结论

关系网络目前**主要由声明边撑着**：交叉引用 68 条来自作者写的边界，实测互补只有 16 对且 13 对是单次弱证据。种群从 44 扩到 88 只用了两天，关系证据没跟上扩张速度——这正是账本要补的：每跑一个真实组合，互补层就多一条实测边。孤立的 25 个 active 技能不是没用，是还没被任何任务证明过与谁互补、与谁竞争。

证据口径：complement 含选择测试记录（非全执行）；niche 在 TF-IDF 降级下是词面代理；substitute 的 role 为名称推断（write 除外）；cross_ref 强声明未实测；bridge 为派生层。度/中介/社区只算 complement+niche+cross_ref，替代竞争不计连接。
