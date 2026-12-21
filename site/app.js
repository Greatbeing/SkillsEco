(() => {
  'use strict';

  const DATA = window.SKILLSECO_ECO || null;
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const STORAGE_KEY = 'skillseco-site-lang';
  const FAMILY_ORDER = ['research', 'writing', 'design', 'build'];
  const FAMILY_COLORS = {
    research: '#6fb596',
    writing: '#d39b62',
    design: '#e5bf58',
    build: '#83b2ca',
  };
  const LAYER_COLORS = {
    complement: '#ff7853',
    niche: '#b9c6ae',
    sequence: '#62b797',
    cross_ref: '#8ea9bb',
    lineage: '#ffd066',
    bridge: '#e3b59d',
    substitute: '#d99a80',
  };
  const EDGE_ORDER = ['niche', 'cross_ref', 'sequence', 'bridge', 'complement', 'substitute', 'lineage'];
  const EDGE_DETAIL_ORDER = ['lineage', 'complement', 'sequence', 'bridge', 'cross_ref', 'niche', 'substitute'];
  const DEFAULT_LAYERS = ['complement', 'niche', 'sequence', 'cross_ref', 'lineage', 'bridge'];
  const HERO_PATH = ['evidence-brief', 'source-map', 'claim-verify'];
  const QUICK_PICKS = ['evidence-brief', 'survey-synthesis', 'moodboard', 'test-harness'];

  const I18N = {
  "en": {
    "meta.title": "SkillsEco - Every skill has a niche",
    "meta.desc": "SkillsEco is a zero-dependency Python CLI that treats agent skills as a population: choose under a real context budget, record what actually helped in an auditable ledger, and lay the evidence out as an evolution network.",
    "meta.ogDesc": "A population view of agent skills: choose under budget, keep an auditable ledger of what helped, and map the evidence as an evolution network.",
    "nav.skip": "Skip to content",
    "nav.primary": "Primary",
    "nav.loop": "The loop",
    "nav.map": "Evolution network",
    "nav.evidence": "Evidence",
    "nav.docs": "Docs",
    "nav.githubAria": "SkillsEco on GitHub",
    "nav.langToggleLabel": "中文",
    "nav.langToggleAria": "Switch to Chinese",
    "nav.menuAria": "Open navigation",
    "nav.menuClose": "Close navigation",
    "copy.copyCmd": "Copy command",
    "copy.copied": "Copied",
    "copy.done": "Copied to clipboard: ",
    "copy.failed": "Copy failed. Select the command and copy it manually.",
    "hero.eyebrow": "Agent skill ecology · auditable ledger",
    "hero.h1a": "Every skill",
    "hero.h1b1": "has a ",
    "hero.h1b2": "niche.",
    "hero.sub": "Agent skills compete for one finite context window. SkillsEco treats your library as a population: choose under a real budget, record what actually helped, and map the evidence as an evolution network.",
    "hero.ctaPrimary": "Install skillseco",
    "hero.ctaSecondary": "Explore the evolution network",
    "hero.figTopLeft": "Skill evolution network · 3D",
    "hero.figTopRight": "Synthetic demo population",
    "hero.loading": "Charting the evolution network...",
    "hero.figNumbers": "48 skills / 269 relations / 7 layers",
    "hero.hint": "Drag to orbit · hover or tap a node to inspect",
    "hero.mapAria": "Interactive 3D evolution network of a synthetic demo population: 48 skills and 269 relations. The lineage path from source-map and claim-verify to evidence-brief is highlighted in vermilion. Arrow keys orbit the view; the explorer below selects individual skills.",
    "hero.readoutLineage": "bred from source-map + claim-verify",
    "hero.readoutStrong": "lineage, strong evidence",
    "hero.plateTag": "Fig. 01 / Evolution network",
    "hero.controls": "3D view controls",
    "hero.pause": "Pause rotation",
    "hero.play": "Resume rotation",
    "hero.resetView": "Reset view",
    "strip.aria": "Demo population at a glance",
    "strip.1.label": "skills in the synthetic demo population",
    "strip.1.note": "42 active, 5 stopped, 1 meta",
    "strip.2.label": "relations, each with a stated basis",
    "strip.2.note": "Seven layers, each graded by evidence",
    "strip.3.label": "characters if all 42 active skills load at once",
    "strip.3.note": "The context bill of this demo population",
    "strip.4.label": "runtime dependencies",
    "strip.4.note": "Python 3.10+ · MIT licensed",
    "strip.foot": "Illustrative synthetic data built for this page, not a real audit or benchmark.",
    "why.h2": "A folder is not a system.",
    "why.p1": "Installing a skill takes seconds. Knowing whether it still earns its place in the context window is the hard part.",
    "why.p2": "Every skill claims a niche. Some niches get crowded. Some skills quietly stop earning their place while others carry work you never see.",
    "why.p3": "SkillsEco treats your skill library as a population: inventory it, choose under a real budget, and put every outcome on the record, gains and regressions alike.",
    "why.noteLabel": "Why selection matters",
    "why.note": "In a 2025 tool-selection study (RAG-MCP), retrieving a relevant subset raised accuracy to 43.13%, versus 13.62% when every tool description was loaded into context.",
    "why.noteSource": "Source: arXiv:2505.03275",
    "why.imageAlt": "Pressed ferns and fine roots on pale paper, crossed by a single vermilion thread.",
    "why.caption": "A niche is a claim. Evidence decides who holds it.",
    "loop.h2a": "From “I think this helps”",
    "loop.h2b": "to “the ledger says it did.”",
    "loop.intro": "Seven commands. One evidence chain. Every change to your skill library stays a proposal until a human approves it.",
    "loop.s1.title": "Inventory the population",
    "loop.s1.body": "Walk every skill root, read each SKILL.md, measure its real activation cost, and flag missing contracts, duplicates and crowded niches.",
    "loop.s1.f1": "Builds a registry of niches, duplicates and contract gaps",
    "loop.s1.f2": "Cost is the full SKILL.md length, not metadata",
    "loop.s2.title": "Choose under pressure",
    "loop.s2.body": "Rank candidates by task relevance inside a hard character budget, reserve an exploration quota, and persist the choice as a run_id.",
    "loop.s2.f1": "Budget is enforced in characters of real skill text",
    "loop.s2.f2": "Embeddings optional; TF-IDF fallback is labelled degraded",
    "loop.s3.title": "Put the outcome on record",
    "loop.s3.body": "Link what actually ran back to the recommendation. Unknown, mismatched or duplicate run_ids are rejected. Outcomes come from you or the host, never captured automatically.",
    "loop.s3.f1": "Append-only JSONL ledger with a run_id evidence chain",
    "loop.s3.f2": "No baseline means a linked success stays neutral",
    "loop.s4.title": "Let the evidence argue",
    "loop.s4.body": "Read gains and regressions side by side. Promote, demote and retire stay proposals behind an approval gate, with cold-start protection for skills under three runs.",
    "loop.s4.f1": "Nothing is applied automatically",
    "loop.s4.f2": "Q/T/C/L/R stay a vector, never blended into one score",
    "loop.alsoLabel": "Also in the kit",
    "loop.network.body": "Map seven relation layers, from ledger-earned complement to lineage.",
    "loop.breed.body": "Scaffold offspring from pairs whose ledger evidence has earned it.",
    "loop.quarantine.body": "A lane inside policy: self-generated skills stay in exploration until 3 runs, 80% success and 0 regressions.",
    "loop.proofSummary": "Real policy output (3-skill demo, trimmed)",
    "loop.proofCaption": "From the README. The approval gate is part of the output.",
    "net.h2a": "See the evolution network,",
    "net.h2b": "gaps and all.",
    "net.intro": "Rendered straight from the JSON the CLI emits. This is a synthetic demo population of 48 skills, built for this page: switch the seven relation layers, pick any skill, and read the basis and strength behind every edge.",
    "net.point1Title": "Every edge says why.",
    "net.point1Body": "Every edge carries its basis and an evidence grade, so declared, derived and weak signals never pass as measured fact.",
    "net.point2Title": "Weak signals stay weak.",
    "net.point2Body": "Niche edges here use illustrative lexical scores shaped like the TF-IDF fallback. A real offline run is labelled degraded; neither is passed off as measured competition.",
    "net.point3Title": "Gaps are part of the map.",
    "net.point3Body": "4 of 48 skills have no recorded relation yet, and 45 substitute edges are off by default. Turn them on to see role competition.",
    "net.jsonLink": "How the network is built",
    "net.reportLink": "Generate a map from your own skills",
    "net.panelTitle": "Evolution network explorer",
    "net.panelMeta": "48 nodes / 269 edges / synthetic demo",
    "net.reset": "Reset layers",
    "net.loading": "Loading the demo population...",
    "net.empty": "No relation layers are on. Turn on a layer above to see edges.",
    "net.selectLabel": "Jump to a skill",
    "net.selectPlaceholder": "Choose a skill...",
    "net.layersLabel": "Relation layers",
    "net.legendLabel": "Skill families",
    "net.isolated": "Unlinked",
    "net.status": "{edges} of {total} edges shown / {on} of {layers} layers on",
    "net.svgTitle": "Skill evolution network explorer: 48 nodes and 269 edges across seven relation layers.",
    "map.error": "The demo data could not be loaded. Read the project docs instead.",
    "family.research": "Research",
    "family.writing": "Writing",
    "family.design": "Design",
    "family.build": "Build",
    "status.active": "Active",
    "status.stopped": "Stopped",
    "status.meta": "Meta",
    "role.write": "write",
    "role.build": "build",
    "role.frame": "frame",
    "role.research": "research",
    "role.verify": "verify",
    "role.gate": "gate",
    "role.analyze": "analyze",
    "role.diagnose": "diagnose",
    "role.visual": "visual",
    "role.other": "other",
    "evidence.strong": "strong evidence",
    "evidence.medium": "medium evidence",
    "evidence.weak": "weak evidence",
    "chain.discover": "discover",
    "chain.draft": "draft",
    "chain.launch": "launch",
    "chain.visual": "visual",
    "chain.report": "report",
    "chain.ship": "ship",
    "detail.kicker": "Node dossier",
    "detail.kickerSelected": "Selected skill",
    "detail.aside": "Skill details",
    "detail.emptyTitle": "Pick a skill to inspect.",
    "detail.emptyBody": "Choose a node on the map or jump from the menu. Every relation shows its basis and evidence strength, so you can tell what is measured from what is only declared.",
    "detail.quickPick": "Start with",
    "detail.note": "Weak and inferred signals are labelled. The explorer is a reading aid, not a verdict.",
    "detail.degree": "Degree",
    "detail.betweenness": "Betweenness",
    "detail.cost": "Activation cost",
    "detail.chars": "chars",
    "detail.community": "Community",
    "detail.runs": "Ledger runs",
    "detail.gains": "Gains",
    "detail.regressions": "Regressions",
    "detail.contract": "Contract",
    "detail.complete": "Complete",
    "detail.incomplete": "Incomplete",
    "detail.parentsLabel": "Parents",
    "detail.relations": "Direct relations",
    "detail.noRelations": "No relation in the enabled layers connects to this skill.",
    "ev.h2a": "We kept the",
    "ev.h2b": "results that",
    "ev.h2c": "said no.",
    "ev.posterAlt": "Pale mycelium threads branching over dark forest-green bark, with a single vermilion filament.",
    "ev.posterCaption": "Illustration for the ecological metaphor. Evidence still has to come from the ledger.",
    "ev.intro": "A project that asks you to trust a ledger should show its own failed experiments first. These results from the author's early tests changed the roadmap.",
    "ev.row1.tag": "Falsified",
    "ev.row1.title": "Contract processing did not pay.",
    "ev.row1.body": "Packing skills into contract assets scored below plain progressive disclosure, with a heavier review burden. That line was stopped.",
    "ev.row2.tag": "Falsified, then repaired",
    "ev.row2.title": "Unconditional ledger credit hurt.",
    "ev.row2.body": "Seed credit reinforced itself. After discounting, expiry and real records, a 10-task retest turned positive (+0.500). Contextual credit still lost to simple global credit (-0.075), so the simple version stays.",
    "ev.row3.tag": "Synthetic test",
    "ev.row3.title": "Quarantine stopped the flood.",
    "ev.row3.body": "60 wide-trigger self-generated skills hijacked 3 of 10 tasks without quarantine and 0 of 10 with it. Synthetic evidence only; no general effect size is claimed.",
    "ev.foot": "Historical experiments, reported by the author; not third-party benchmarks. Some raw data and scripts are not in this repository. Not claimed: memory population, in-host sensors, automatic policy application, or proven self-evolution.",
    "ev.link": "Read the evidence in the README",
    "start.h2a": "Give your skills",
    "start.h2b": "a performance review.",
    "start.p": "One install, one scan. After that, every recorded outcome feeds the next choice.",
    "start.linkPyPI": "PyPI package",
    "start.linkGitHub": "GitHub source",
    "start.linkSkills": "skills.sh listing",
    "start.linkDocs": "Documentation",
    "start.cardTitle": "Copy and run",
    "start.c1": "Install from PyPI",
    "start.c2": "First health check",
    "start.c3": "One-shot, no install",
    "start.c4": "Give your agent the wrapper skill",
    "start.cardFoot": "Python 3.10+ / zero runtime dependencies / MIT",
    "foot.tagline": "Skills compete for context. Evidence decides who stays.",
    "foot.blurb": "SkillsEco is a zero-dependency Python CLI for agent skills: a fulfillment ledger, budgeted selection and an evolution network in one tool. MIT licensed, built in the open.",
    "foot.product": "Product",
    "foot.releases": "Releases",
    "foot.issues": "Issues",
    "foot.docs": "Docs",
    "foot.architecture": "Architecture",
    "foot.evolution": "Evolution",
    "foot.principles": "Principles",
    "foot.elsewhere": "Elsewhere",
    "foot.author": "Author on GitHub",
    "foot.bottom": "MIT licensed. Built in the open.",
    "foot.productNav": "Product links",
    "foot.docsNav": "Documentation links",
    "foot.elsewhereNav": "Elsewhere links",
    "why.kicker": "01 / The problem",
    "loop.kicker": "02 / The loop",
    "net.kicker": "03 / Evolution network",
    "ev.kicker": "04 / Evidence",
    "start.kicker": "05 / Get started"
  },
  "zh": {
    "meta.title": "SkillsEco - 每种技能都有生态位",
    "meta.desc": "SkillsEco 是一个零运行时依赖的 Python 命令行工具，把 Agent 技能当作一个种群来经营：在真实上下文预算内选择，把真正有效的结果记入可审计账本，并用进化网络呈现证据。",
    "meta.ogDesc": "用种群视角看 Agent 技能：在预算内选择，用可审计账本记下真正起作用的技能，并用进化网络读出证据。",
    "nav.skip": "跳到正文",
    "nav.primary": "主导航",
    "nav.loop": "工作闭环",
    "nav.map": "技能进化网络",
    "nav.evidence": "证据与负结果",
    "nav.docs": "文档",
    "nav.githubAria": "在 GitHub 查看 SkillsEco",
    "nav.langToggleLabel": "EN",
    "nav.langToggleAria": "切换到英文",
    "nav.menuAria": "打开导航",
    "nav.menuClose": "关闭导航",
    "copy.copyCmd": "复制命令",
    "copy.copied": "已复制",
    "copy.done": "已复制到剪贴板：",
    "copy.failed": "复制失败，请手动选中命令复制。",
    "hero.eyebrow": "Agent 技能生态 · 可审计的账本",
    "hero.h1a": "每种技能",
    "hero.h1b1": "都有",
    "hero.h1b2": "生态位。",
    "hero.sub": "Agent 的技能都在争抢同一扇有限的上下文窗口。SkillsEco 把你的技能库当作一个种群：在真实预算内选择，把真正有效的记入账本，再用进化网络呈现证据。",
    "hero.ctaPrimary": "安装 skillseco",
    "hero.ctaSecondary": "探索技能进化网络",
    "hero.figTopLeft": "技能进化网络 · 三维",
    "hero.figTopRight": "合成演示种群",
    "hero.loading": "正在绘制进化网络...",
    "hero.figNumbers": "48 个技能 / 269 条关系 / 7 类关系层",
    "hero.hint": "拖动旋转 · 悬停或点按节点查看",
    "hero.mapAria": "合成演示种群的三维进化网络：48 个技能、269 条关系。source-map 与 claim-verify 指向 evidence-brief 的血统路径以朱红色高亮。方向键可旋转视角，下方探索器可选择单个技能。",
    "hero.readoutLineage": "血统源自 source-map + claim-verify",
    "hero.readoutStrong": "血统关系，强证据",
    "hero.plateTag": "图 01 / 技能进化网络",
    "hero.controls": "三维视图控制",
    "hero.pause": "暂停旋转",
    "hero.play": "继续旋转",
    "hero.resetView": "重置视角",
    "strip.aria": "演示种群一览",
    "strip.1.label": "合成演示种群里的技能数",
    "strip.1.note": "42 启用 · 5 停用 · 1 元技能",
    "strip.2.label": "映射出的关系数，每条都有依据",
    "strip.2.note": "七类关系层，各自标明证据强度",
    "strip.3.label": "全部 42 个启用技能一次载入的字符数",
    "strip.3.note": "这份演示种群的上下文账单",
    "strip.4.label": "运行时依赖",
    "strip.4.note": "Python 3.10+ · MIT 许可",
    "strip.foot": "为本页手工构造的合成演示数据，不是真实审计，也不是基准测试。",
    "why.h2": "一个文件夹，不是一套系统。",
    "why.p1": "安装一个技能只要几秒。难的是知道它今天是否还配得上占用的上下文。",
    "why.p2": "每个技能都在认领一个生态位。有的生态位越来越挤；有的技能悄悄失去了留下的理由，有的却默默扛着你从没看见的工作。",
    "why.p3": "SkillsEco 把你的技能库当作一个种群：先盘点，再在真实预算内选择，把每一次结果都记入账本，增益和回退都不漏。",
    "why.noteLabel": "为什么选择值得做",
    "why.note": "在 2025 年的一项工具选择研究（RAG-MCP）中，只检索相关工具子集就把准确率提高到 43.13%，而把所有工具描述都塞进上下文时只有 13.62%。",
    "why.noteSource": "来源：arXiv:2505.03275",
    "why.imageAlt": "浅色纸面上压着蕨叶与细根，一根朱红色线穿过其间。",
    "why.caption": "生态位是一种声称，证据决定谁占得住它。",
    "loop.h2a": "从“我觉得这有用”",
    "loop.h2b": "到“账本说它确实有用”。",
    "loop.intro": "七个命令，一条证据链。对技能库的每一次改动都先作为提案，等待人类批准。",
    "loop.s1.title": "盘点技能种群",
    "loop.s1.body": "遍历每个技能根目录，读取每份 SKILL.md，计量真实激活成本，标出缺失的契约、重复项和拥挤的生态位。",
    "loop.s1.f1": "生成种群登记：生态位、重复项与契约缺口",
    "loop.s1.f2": "成本按 SKILL.md 全文计，不只是元数据",
    "loop.s2.title": "在预算压力下选择",
    "loop.s2.body": "在硬性字符预算内按任务相关性给候选排序，预留探索配额，并把这次选择固化为 run_id。",
    "loop.s2.f1": "预算按真实技能正文字符数强制执行",
    "loop.s2.f2": "嵌入模型可选；TF-IDF 回退会被明确标为降级",
    "loop.s3.title": "把结果写进账本",
    "loop.s3.body": "把实际运行的技能关联回推荐结果。未知、不匹配或重复的 run_id 会被拒绝。结果由你或宿主提供，系统不会自动捕获。",
    "loop.s3.f1": "只追加的 JSONL 账本，带 run_id 证据链",
    "loop.s3.f2": "没有基线时，已关联的成功也只记为中性",
    "loop.s4.title": "让证据自己辩论",
    "loop.s4.body": "把增益与回退放在一起读。晋升、降级、退役都只是提案，必须经过审批门；运行不足三次的技能受冷启动保护。",
    "loop.s4.f1": "没有任何变更会自动生效",
    "loop.s4.f2": "Q/T/C/L/R 保持向量，不混成单一分数",
    "loop.alsoLabel": "工具箱里还有",
    "loop.network.body": "映射七类关系层，从账本里挣来的互补到血统。",
    "loop.breed.body": "从账本证据达标的技能对里，搭建子代脚手架。",
    "loop.quarantine.body": "policy 里的隔离通道：自生成技能先留在探索区，达到 3 次运行、80% 成功率、0 回退才毕业。",
    "loop.proofSummary": "真实 policy 输出（3 技能演示，已截断）",
    "loop.proofCaption": "摘自 README。审批门本身就是输出的一部分。",
    "net.h2a": "看见进化网络，",
    "net.h2b": "也看见它的缺口。",
    "net.intro": "直接由 CLI 输出的 JSON 渲染。这是为页面构造的 48 技能合成演示种群：切换七类关系层，点选任意技能，逐条查看每条边的依据与证据强度。",
    "net.point1Title": "每条边都交代依据。",
    "net.point1Body": "每条边都带着依据与证据强度：声明的、派生的、弱信号，不会冒充实测事实。",
    "net.point2Title": "弱信号不装强。",
    "net.point2Body": "这里的生态位边使用示意的词面分数，形状与 TF-IDF 回退一致。真实离线运行会被标为降级；两者都不会冒充实测竞争。",
    "net.point3Title": "缺口也是图的一部分。",
    "net.point3Body": "48 个技能里有 4 个尚无关系记录；45 条替代边默认关闭，打开即可看到同角色竞争。",
    "net.jsonLink": "网络是怎么构建的",
    "net.reportLink": "用自己的技能生成网络",
    "net.panelTitle": "技能进化网络探索器",
    "net.panelMeta": "48 个节点 / 269 条边 / 合成演示",
    "net.reset": "重置关系层",
    "net.loading": "正在载入演示种群...",
    "net.empty": "当前没有开启任何关系层。在上方打开一层即可查看连线。",
    "net.selectLabel": "跳转到技能",
    "net.selectPlaceholder": "选择一个技能...",
    "net.layersLabel": "关系层",
    "net.legendLabel": "技能家族",
    "net.isolated": "未连线",
    "net.status": "显示 {edges} / {total} 条边 / 已开启 {on} / {layers} 个关系层",
    "net.svgTitle": "技能进化网络探索器：48 个节点、269 条边，覆盖七类关系层。",
    "map.error": "演示数据加载失败，请改读项目文档。",
    "family.research": "研究",
    "family.writing": "写作",
    "family.design": "设计",
    "family.build": "构建",
    "status.active": "启用",
    "status.stopped": "停用",
    "status.meta": "元技能",
    "role.write": "写作",
    "role.build": "构建",
    "role.frame": "框架",
    "role.research": "研究",
    "role.verify": "验证",
    "role.gate": "门禁",
    "role.analyze": "分析",
    "role.diagnose": "诊断",
    "role.visual": "视觉",
    "role.other": "其他",
    "evidence.strong": "强证据",
    "evidence.medium": "中等证据",
    "evidence.weak": "弱证据",
    "chain.discover": "发现",
    "chain.draft": "起草",
    "chain.launch": "发布",
    "chain.visual": "视觉",
    "chain.report": "汇报",
    "chain.ship": "交付",
    "detail.kicker": "节点档案",
    "detail.kickerSelected": "已选技能",
    "detail.aside": "技能详情",
    "detail.emptyTitle": "选一个技能查看。",
    "detail.emptyBody": "在图上点一个节点，或从菜单跳转。每条关系都会显示依据与证据强度，让你分清哪些经过测量、哪些只是作者声明。",
    "detail.quickPick": "从这里开始",
    "detail.note": "弱信号与推断关系都会明示。探索器是阅读辅助，不是判决。",
    "detail.degree": "直接关系",
    "detail.betweenness": "介数中心性",
    "detail.cost": "激活成本",
    "detail.chars": "字符",
    "detail.community": "社区",
    "detail.runs": "账本运行",
    "detail.gains": "增益",
    "detail.regressions": "回退",
    "detail.contract": "契约",
    "detail.complete": "完整",
    "detail.incomplete": "缺失",
    "detail.parentsLabel": "亲本",
    "detail.relations": "直接关系",
    "detail.noRelations": "当前开启的关系层里，没有与该技能相连的边。",
    "ev.h2a": "我们保留了",
    "ev.h2b": "那些说",
    "ev.h2c": "“不”的结果。",
    "ev.posterAlt": "浅色菌丝在深绿树皮上分叉蔓延，其中一根是朱红色。",
    "ev.posterCaption": "生态隐喻的配图。证据仍然只能来自账本。",
    "ev.intro": "一个要你相信账本的项目，应该先敢公开自己失败的实验。作者早期实验里的这些结果，直接改变了路线图。",
    "ev.row1.tag": "已被证伪",
    "ev.row1.title": "契约化加工没有带来回报。",
    "ev.row1.body": "把技能加工成契约资产后，得分反而低于朴素的渐进披露，审核负担也更重。这条路线已停止。",
    "ev.row2.tag": "先被证伪，再被修正",
    "ev.row2.title": "无条件账本信用反而有害。",
    "ev.row2.body": "初始种子信用会自我强化。加入折扣、过期和真实记录后，10 任务复测转为正增益（+0.500）。语境信用仍然输给简单的全局信用（-0.075），所以保留简单版本。",
    "ev.row3.tag": "合成实验",
    "ev.row3.title": "隔离区拦住了洪水。",
    "ev.row3.body": "60 个宽触发条件的自生成技能，在没有隔离区时劫持了 10 个任务中的 3 个；开启隔离区后为 0 个。仅为合成证据，不主张普遍效应量。",
    "ev.foot": "以上为作者报告的历史实验，不是第三方基准。部分原始数据与脚本不在本仓库中。以下能力不在宣称范围内：记忆种群、宿主内传感器、策略自动生效、已被证实的自进化。",
    "ev.link": "在 README 阅读完整证据",
    "start.h2a": "给你的技能",
    "start.h2b": "做一次绩效复盘。",
    "start.p": "一次安装，一次扫描。此后每一个被记录的真实结果，都会参与下一次选择。",
    "start.linkPyPI": "PyPI 包",
    "start.linkGitHub": "GitHub 源码",
    "start.linkSkills": "skills.sh 收录页",
    "start.linkDocs": "项目文档",
    "start.cardTitle": "复制即用",
    "start.c1": "从 PyPI 安装",
    "start.c2": "首次生态体检",
    "start.c3": "免安装，一次运行",
    "start.c4": "给 Agent 安装包装技能",
    "start.cardFoot": "Python 3.10+ / 零运行时依赖 / MIT",
    "foot.tagline": "技能争夺上下文，证据决定去留。",
    "foot.blurb": "SkillsEco 是面向 Agent 技能的零依赖 Python 命令行工具：把履约账本、预算内选择与进化网络装进一个工具。MIT 许可，公开构建。",
    "foot.product": "产品",
    "foot.releases": "版本发布",
    "foot.issues": "问题反馈",
    "foot.docs": "文档",
    "foot.architecture": "架构说明",
    "foot.evolution": "演化设计",
    "foot.principles": "设计原则",
    "foot.elsewhere": "其他入口",
    "foot.author": "作者 GitHub",
    "foot.bottom": "MIT 许可，公开构建。",
    "foot.productNav": "产品链接",
    "foot.docsNav": "文档链接",
    "foot.elsewhereNav": "其他链接",
    "why.kicker": "01 / 问题",
    "loop.kicker": "02 / 闭环",
    "net.kicker": "03 / 技能进化网络",
    "ev.kicker": "04 / 证据与负结果",
    "start.kicker": "05 / 开始使用"
  }
};
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const docEl = document.documentElement;

  const state = {
    lang: 'en',
    heroFocus: 'evidence-brief',
    heroDefault: true,
    activeLayers: new Set(DEFAULT_LAYERS),
    selectedId: null,
    hoverId: null,
  };

  const atlas = {
    nodesById: new Map(),
    layersById: new Map(),
    nodeEls: new Map(),
    edges: [],
    svg: null,
    built: false,
  };

  const hero = {
    nodesById: new Map(),
    nodes: [],
    edges: [],
    canvas: null,
    ctx: null,
    raf: 0,
    reduced: false,
  };

  let menuOpen = false;

  /* ------------------------------------------------------------------------
     Helpers
     ------------------------------------------------------------------------ */

  const langKey = () => (state.lang === 'zh' ? 'zh' : 'en');
  const t = (key) => {
    const table = I18N[state.lang] || I18N.en;
    if (Object.prototype.hasOwnProperty.call(table, key)) return table[key];
    if (Object.prototype.hasOwnProperty.call(I18N.en, key)) return I18N.en[key];
    return key;
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
  }

  function svgEl(tag, attrs) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach((key) => node.setAttribute(key, String(attrs[key])));
    }
    return node;
  }

  function familyLabel(id) {
    return t('family.' + id);
  }

  function statusLabel(id) {
    return t('status.' + id);
  }

  function roleLabel(id) {
    return t('role.' + id);
  }

  function evidenceLabel(id) {
    return t('evidence.' + id);
  }

  function layerLabel(id) {
    const layer = atlas.layersById.get(id);
    if (layer && layer.label) return layer.label[langKey()] || layer.label.en || id;
    return id;
  }

  function chainLabel(chain) {
    if (!chain) return '';
    const key = 'chain.' + chain;
    const table = I18N[state.lang] || I18N.en;
    return table[key] || I18N.en[key] || chain;
  }

  function plural(n, singular, pluralForm) {
    return n === 1 ? singular : (pluralForm || singular + 's');
  }

  function announce(message) {
    const live = $('#live-region');
    if (!live) return;
    live.textContent = '';
    window.setTimeout(() => {
      live.textContent = message;
    }, 30);
  }

  function detectLang() {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (saved === 'en' || saved === 'zh') return saved;
    } catch (err) {
      /* storage unavailable */
    }
    const nav = (navigator.language || 'en').toLowerCase();
    return nav.indexOf('zh') === 0 ? 'zh' : 'en';
  }

  /* ------------------------------------------------------------------------
     Language and static translations
     ------------------------------------------------------------------------ */

  function applyTranslations() {
    $$('[data-i18n]').forEach((node) => {
      const key = node.getAttribute('data-i18n');
      node.textContent = t(key);
    });
    $$('[data-i18n-aria]').forEach((node) => {
      const key = node.getAttribute('data-i18n-aria');
      node.setAttribute('aria-label', t(key));
    });
    $$('[data-i18n-alt]').forEach((node) => {
      const key = node.getAttribute('data-i18n-alt');
      node.setAttribute('alt', t(key));
    });

    docEl.lang = state.lang === 'zh' ? 'zh-CN' : 'en';
    document.title = t('meta.title');

    const desc = $('meta[name="description"]');
    if (desc) desc.setAttribute('content', t('meta.desc'));
    const ogTitle = $('meta[property="og:title"]');
    if (ogTitle) ogTitle.setAttribute('content', t('meta.title'));
    const ogDesc = $('meta[property="og:description"]');
    if (ogDesc) ogDesc.setAttribute('content', t('meta.ogDesc'));

    const nav = $('.nav-links');
    if (nav) nav.setAttribute('aria-label', t('nav.primary'));

    $$('.copy-btn').forEach((btn) => {
      const cmd = btn.getAttribute('data-copy') || '';
      btn.setAttribute('aria-label', t('copy.copyCmd') + ': ' + cmd);
      btn.setAttribute('title', t('copy.copyCmd'));
    });

    syncMenuButton();
  }

  function setLanguage(next, persist) {
    const target = next === 'zh' ? 'zh' : 'en';
    if (target === state.lang && persist === false) return;
    state.lang = target;
    if (persist !== false) {
      try {
        window.localStorage.setItem(STORAGE_KEY, state.lang);
      } catch (err) {
        /* storage unavailable */
      }
    }
    resetCopyButtons();
    applyTranslations();
    renderDynamic();
  }

  /* ------------------------------------------------------------------------
     Header and mobile navigation
     ------------------------------------------------------------------------ */

  function syncMenuButton() {
    const btn = $('#nav-toggle');
    const nav = $('#primary-nav');
    const icon = $('#nav-toggle-icon');
    if (!btn || !nav) return;
    nav.classList.toggle('is-open', menuOpen);
    btn.setAttribute('aria-expanded', menuOpen ? 'true' : 'false');
    btn.setAttribute('aria-label', menuOpen ? t('nav.menuClose') : t('nav.menuAria'));
    if (icon) icon.setAttribute('href', menuOpen ? '#i-x' : '#i-list');
  }

  function setMenu(open) {
    menuOpen = !!open;
    syncMenuButton();
  }

  function initHeader() {
    const btn = $('#nav-toggle');
    const nav = $('#primary-nav');
    if (btn && nav) {
      btn.addEventListener('click', () => setMenu(!menuOpen));
      $$('a', nav).forEach((link) => {
        link.addEventListener('click', () => setMenu(false));
      });
    }
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && menuOpen) {
        setMenu(false);
        if (btn) btn.focus();
      }
    });
    document.addEventListener('click', (event) => {
      if (!menuOpen) return;
      const header = $('.site-header');
      if (header && !header.contains(event.target)) setMenu(false);
    });
    window.addEventListener('resize', () => {
      if (window.innerWidth > 900 && menuOpen) setMenu(false);
    });
    const langBtn = $('#lang-toggle');
    if (langBtn) {
      langBtn.addEventListener('click', () => {
        setLanguage(state.lang === 'zh' ? 'en' : 'zh', true);
      });
    }
  }

  /* ------------------------------------------------------------------------
     Copy buttons
     ------------------------------------------------------------------------ */

  function resetCopyButtons() {
    $$('.copy-btn').forEach((btn) => {
      if (btn._copyTimer) {
        window.clearTimeout(btn._copyTimer);
        btn._copyTimer = null;
      }
      setCopyIcon(btn, false);
      const label = btn.querySelector('.copy-label');
      const idleKey = btn.getAttribute('data-copy-idle');
      if (label && idleKey) label.textContent = t(idleKey);
    });
  }

  function setCopyIcon(btn, copied) {
    const use = btn.querySelector('use');
    if (use) {
      if (!use.dataset.orig) use.dataset.orig = use.getAttribute('href') || '#i-copy';
      use.setAttribute('href', copied ? '#i-check' : use.dataset.orig);
    }
    btn.classList.toggle('is-copied', copied);
  }

  async function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (err) {
        /* fall through to legacy path */
      }
    }
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.top = '-1000px';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    let ok = false;
    try {
      ok = document.execCommand('copy');
    } catch (err) {
      ok = false;
    }
    area.remove();
    return ok;
  }

  function initCopyButtons() {
    $$('.copy-btn').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const text = btn.getAttribute('data-copy') || '';
        const ok = await copyText(text);
        if (!ok) {
          announce(t('copy.failed'));
          return;
        }
        announce(t('copy.done') + text);
        const label = btn.querySelector('.copy-label');
        const idleKey = btn.getAttribute('data-copy-idle');
        const doneKey = btn.getAttribute('data-copy-done') || 'copy.copied';
        if (label && idleKey) label.textContent = t(doneKey);
        setCopyIcon(btn, true);
        if (btn._copyTimer) window.clearTimeout(btn._copyTimer);
        btn._copyTimer = window.setTimeout(() => {
          setCopyIcon(btn, false);
          if (label && idleKey) label.textContent = t(idleKey);
          btn._copyTimer = null;
        }, 1800);
      });
    });
  }

  /* ------------------------------------------------------------------------
     Reveal on scroll
     ------------------------------------------------------------------------ */

  function initReveal() {
    const targets = $$('[data-reveal]');
    if (!targets.length) return;
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduce || !('IntersectionObserver' in window)) {
      targets.forEach((node) => node.classList.add('is-visible'));
      return;
    }
    docEl.classList.add('reveal-ready');
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -7% 0px', threshold: 0.06 });
    targets.forEach((node) => observer.observe(node));
  }

  /* ------------------------------------------------------------------------
     Hero: 3D evolution network
     ------------------------------------------------------------------------ */

  const HERO_START_YAW = 1.05;
  const HERO_START_PITCH = 0.27;
  const HERO_CAM = 2.9;
  const HERO_FIT_RADIUS = 0.74;
  const HERO_FIT_FRACTION = 0.64;
  const HERO_GRATICULE_R = 0.8;
  const HERO_DIAL_R = 0.88;
  const HERO_TAU = Math.PI * 2;
  const HERO_LABELS = ['survey-synthesis', 'launch-post', 'chart-kit', 'test-harness'];
  const HERO_EDGE_STYLE = {
    complement: { color: '#ff8a66', alpha: 0.74, width: 1.5 },
    niche: { color: '#bcc9b0', alpha: 0.5, width: 1.1 },
    sequence: { color: '#74c6a6', alpha: 0.62, width: 1.3 },
    cross_ref: { color: '#9bb5c7', alpha: 0.58, width: 1.2 },
    bridge: { color: '#e3b59d', alpha: 0.74, width: 1.5 },
    lineage: { color: '#ff6a43', alpha: 1, width: 2.4 },
  };
  const HERO_ARC = {
    lineage: 0.34,
    bridge: 0.3,
    cross_ref: 0.22,
    complement: 0.18,
    niche: 0.16,
    sequence: 0.1,
  };

  function clampNumber(value, lo, hi) {
    return Math.max(lo, Math.min(hi, value));
  }

  function heroNoise(text) {
    let hash = 2166136261;
    for (let i = 0; i < text.length; i += 1) {
      hash ^= text.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    return ((hash >>> 0) % 1000) / 1000;
  }

  function heroRgba(hex, alpha) {
    const value = String(hex || '').replace('#', '');
    if (value.length !== 6) return 'rgba(162, 184, 170, ' + alpha + ')';
    const r = parseInt(value.slice(0, 2), 16);
    const g = parseInt(value.slice(2, 4), 16);
    const b = parseInt(value.slice(4, 6), 16);
    return 'rgba(' + r + ', ' + g + ', ' + b + ', ' + alpha + ')';
  }

  function buildHeroPositions() {
    const map = new Map();
    const external = window.SKILLSECO_HERO_3D || {};
    DATA.nodes.forEach((node) => {
      const p = external[node.id];
      if (Array.isArray(p) && p.length === 3 && p.every((v) => typeof v === 'number' && isFinite(v))) {
        map.set(node.id, [p[0], p[1], p[2]]);
        return;
      }
      // Deterministic fallback ring derived from the demo layout if the 3D table is missing.
      const angle = heroNoise(node.id) * Math.PI * 2;
      const radius = 0.22 + Math.abs(node.y - 0.5) * 0.74;
      map.set(node.id, [
        (node.x - 0.5) * 1.1 + Math.cos(angle) * radius * 0.5,
        (0.5 - node.y) * 1.2,
        Math.sin(angle) * radius,
      ]);
    });
    return map;
  }

  function heroEdgeStyle(type) {
    return HERO_EDGE_STYLE[type] || HERO_EDGE_STYLE.niche;
  }

  function buildHeroMap() {
    const host = $('#hero-map');
    if (!host) return;
    const loading = host.querySelector('[data-map-loading]');
    if (!DATA) {
      if (loading) loading.textContent = t('map.error');
      return;
    }

    const positions = buildHeroPositions();
    hero.nodesById = atlas.nodesById;
    hero.nodes = DATA.nodes.map((node) => {
      const p = positions.get(node.id) || [0, 0, 0];
      return {
        id: node.id,
        node: node,
        x: p[0],
        y: p[1],
        z: p[2],
        family: node.family,
        degree: node.degree || 0,
        isolate: !node.degree,
        phase: heroNoise(node.id) * HERO_TAU,
      };
    });
    hero.indexById = new Map();
    hero.nodes.forEach((n, i) => hero.indexById.set(n.id, i));
    hero.edges = [];
    DATA.edges.forEach((edge) => {
      if (edge.type === 'substitute') return; // off by default in the explorer too
      const s = hero.indexById.get(edge.s);
      const tIdx = hero.indexById.get(edge.t);
      if (s === undefined || tIdx === undefined) return;
      hero.edges.push({
        s: s,
        t: tIdx,
        type: edge.type,
        directed: !!edge.directed,
        w: Number(edge.w) || 0,
        evidence: edge.evidence || '',
      });
    });
    hero.pathIndices = HERO_PATH
      .map((id) => hero.indexById.get(id))
      .filter((i) => i !== undefined);
    hero.pathSet = new Set(hero.pathIndices);

    const canvas = document.createElement('canvas');
    canvas.className = 'hero-canvas';
    canvas.setAttribute('role', 'img');
    canvas.setAttribute('aria-label', t('hero.mapAria'));
    canvas.tabIndex = 0;
    host.appendChild(canvas);

    const top = el('div', 'hero-plate-top');
    const tag = el('span', 'hero-plate-tag');
    const tagDot = el('i', 'hero-live-dot');
    tagDot.setAttribute('aria-hidden', 'true');
    const tagText = el('span', '', t('hero.plateTag'));
    tag.appendChild(tagDot);
    tag.appendChild(tagText);

    const controls = el('div', 'hero-controls');
    controls.setAttribute('role', 'group');
    controls.setAttribute('aria-label', t('hero.controls'));

    const pauseBtn = el('button', 'hero-ctl');
    pauseBtn.type = 'button';
    pauseBtn.id = 'hero-pause';
    const pauseIcon = svgEl('svg', { class: 'icon', width: 15, height: 15, 'aria-hidden': 'true' });
    const pauseUse = svgEl('use', { href: '#i-pause' });
    pauseIcon.appendChild(pauseUse);
    pauseBtn.appendChild(pauseIcon);

    const resetBtn = el('button', 'hero-ctl');
    resetBtn.type = 'button';
    resetBtn.id = 'hero-reset';
    const resetIcon = svgEl('svg', { class: 'icon', width: 15, height: 15, 'aria-hidden': 'true' });
    resetIcon.appendChild(svgEl('use', { href: '#i-reset' }));
    resetBtn.appendChild(resetIcon);

    controls.appendChild(pauseBtn);
    controls.appendChild(resetBtn);
    top.appendChild(tag);
    top.appendChild(controls);
    host.appendChild(top);

    const foot = el('div', 'hero-plate-foot');
    const readout = el('p', 'hero-readout');
    readout.id = 'hero-readout';
    readout.setAttribute('aria-live', 'polite');
    const legend = el('div', 'hero-legend');
    legend.setAttribute('aria-hidden', 'true');
    foot.appendChild(readout);
    foot.appendChild(legend);
    host.appendChild(foot);

    hero.host = host;
    hero.canvas = canvas;
    hero.ctx = canvas.getContext('2d');
    hero.top = top;
    hero.foot = foot;
    hero.tagText = tagText;
    hero.tagDot = tagDot;
    hero.controls = controls;
    hero.pauseBtn = pauseBtn;
    hero.pauseUse = pauseUse;
    hero.pauseIcon = pauseIcon;
    hero.resetBtn = resetBtn;
    hero.readout = readout;
    hero.legend = legend;

    hero.yaw = HERO_START_YAW;
    hero.pitch = HERO_START_PITCH;
    hero.velYaw = 0;
    hero.velPitch = 0;
    hero.time = 0;
    hero.lastTs = 0;
    hero.resumeAt = 0;
    hero.raf = 0;
    hero.dragging = false;
    hero.dragMoved = false;
    hero.pointerId = null;
    hero.pointerStartX = 0;
    hero.pointerStartY = 0;
    hero.pointerLastX = 0;
    hero.pointerLastY = 0;
    hero.pointerLastT = 0;
    hero.hoverId = null;
    hero.pinnedId = null;
    hero.userPaused = false;
    hero.inView = true;
    hero.projected = [];
    hero.width = 0;
    hero.height = 0;
    hero.safeTop = 0;
    hero.safeBottom = 0;
    hero.dpr = 1;
    hero.reduced = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
    hero.intro = hero.reduced ? 1 : 0;

    state.heroFocus = 'evidence-brief';
    state.heroDefault = true;

    if (loading) loading.remove();

    wireHeroControls();
    wireHeroPointer();
    wireHeroKeyboard();
    syncHeroChrome();
    renderHeroReadout();
    sizeHeroCanvas();
    drawHero();

    if ('ResizeObserver' in window) {
      hero.resizeObserver = new ResizeObserver(() => {
        sizeHeroCanvas();
        drawHero();
      });
      hero.resizeObserver.observe(host);
    } else {
      window.addEventListener('resize', () => {
        sizeHeroCanvas();
        drawHero();
      });
    }

    if ('IntersectionObserver' in window) {
      hero.viewObserver = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          hero.inView = entry.isIntersecting;
        });
        syncHeroLoop();
      }, { threshold: 0.01 });
      hero.viewObserver.observe(host);
    }

    if (window.matchMedia) {
      const query = window.matchMedia('(prefers-reduced-motion: reduce)');
      if (query.addEventListener) {
        query.addEventListener('change', (event) => {
          hero.reduced = event.matches;
          hero.intro = 1;
          hero.velYaw = 0;
          hero.velPitch = 0;
          syncHeroChrome();
          syncHeroLoop();
          if (hero.reduced) drawHero();
        });
      }
    }
    document.addEventListener('visibilitychange', syncHeroLoop);

    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => {
        if (hero.canvas) drawHero();
      });
    }

    syncHeroLoop();
  }

  function renderHeroLegend() {
    const legend = hero.legend;
    if (!legend || !DATA) return;
    legend.textContent = '';
    FAMILY_ORDER.forEach((family) => {
      const count = DATA.nodes.filter((node) => node.family === family).length;
      if (!count) return;
      const item = el('span', 'hl-item');
      const dot = el('i', 'hl-dot');
      dot.style.background = FAMILY_COLORS[family] || '#a2b8aa';
      item.appendChild(dot);
      item.appendChild(document.createTextNode(familyLabel(family) + ' ' + count));
      legend.appendChild(item);
    });
    const isolated = DATA.summary && typeof DATA.summary.isolated === 'number'
      ? DATA.summary.isolated
      : DATA.nodes.filter((node) => !node.degree).length;
    const item = el('span', 'hl-item');
    const hollow = el('i', 'hl-dot is-hollow');
    item.appendChild(hollow);
    item.appendChild(document.createTextNode(t('net.isolated') + ' ' + isolated));
    legend.appendChild(item);
  }

  function measureHeroChrome() {
    if (!hero.host) return;
    const topH = hero.top ? hero.top.offsetTop + hero.top.offsetHeight : 0;
    const bottomH = hero.foot ? hero.host.clientHeight - hero.foot.offsetTop : 0;
    hero.safeTop = Math.max(0, topH + 6);
    hero.safeBottom = Math.max(0, bottomH + 6);
  }

  function syncHeroChrome() {
    if (!hero.canvas) return;
    const paused = hero.reduced || hero.userPaused;
    hero.canvas.setAttribute('aria-label', t('hero.mapAria'));
    if (hero.tagText) hero.tagText.textContent = t('hero.plateTag');
    if (hero.controls) hero.controls.setAttribute('aria-label', t('hero.controls'));
    if (hero.tagDot) hero.tagDot.classList.toggle('is-paused', paused);
    if (hero.pauseBtn) {
      const label = t(paused ? 'hero.play' : 'hero.pause');
      hero.pauseBtn.hidden = hero.reduced;
      hero.pauseBtn.setAttribute('aria-label', label);
      hero.pauseBtn.setAttribute('title', label);
      hero.pauseBtn.setAttribute('aria-pressed', hero.userPaused ? 'true' : 'false');
      if (hero.pauseUse) hero.pauseUse.setAttribute('href', paused ? '#i-play' : '#i-pause');
    }
    if (hero.resetBtn) {
      const label = t('hero.resetView');
      hero.resetBtn.setAttribute('aria-label', label);
      hero.resetBtn.setAttribute('title', label);
    }
    renderHeroLegend();
    measureHeroChrome();
  }

  function heroMotionAllowed() {
    return !!(hero.canvas && !hero.reduced && !hero.userPaused && hero.inView && !document.hidden);
  }

  function syncHeroLoop() {
    if (!hero.canvas) return;
    const shouldRun = heroMotionAllowed();
    if (shouldRun && !hero.raf) {
      hero.lastTs = 0;
      hero.raf = window.requestAnimationFrame(heroFrame);
    } else if (!shouldRun && hero.raf) {
      window.cancelAnimationFrame(hero.raf);
      hero.raf = 0;
    }
  }

  function heroFrame(ts) {
    if (!heroMotionAllowed()) {
      hero.raf = 0;
      return;
    }
    if (!hero.lastTs) hero.lastTs = ts;
    const dt = Math.min(0.05, Math.max(0, (ts - hero.lastTs) / 1000));
    hero.lastTs = ts;
    hero.time += dt;
    if (hero.intro < 1) hero.intro = Math.min(1, hero.intro + dt / 1.65);
    if (!hero.dragging) {
      if (Math.abs(hero.velYaw) > 0.002 || Math.abs(hero.velPitch) > 0.002) {
        hero.yaw += hero.velYaw * dt;
        hero.pitch = clampNumber(hero.pitch + hero.velPitch * dt, -1.05, 1.05);
        const damping = Math.exp(-dt * 4.4);
        hero.velYaw *= damping;
        hero.velPitch *= damping;
      } else {
        hero.velYaw = 0;
        hero.velPitch = 0;
      }
      if (!hero.hoverId && !hero.pinnedId && hero.time >= hero.resumeAt) {
        hero.yaw += 0.082 * dt;
      }
    }
    drawHero();
    hero.raf = window.requestAnimationFrame(heroFrame);
  }

  function sizeHeroCanvas() {
    if (!hero.host || !hero.canvas || !hero.ctx) return;
    const rect = hero.host.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) return;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    hero.width = rect.width;
    hero.height = rect.height;
    hero.dpr = dpr;
    const bw = Math.max(1, Math.round(rect.width * dpr));
    const bh = Math.max(1, Math.round(rect.height * dpr));
    if (hero.canvas.width !== bw || hero.canvas.height !== bh) {
      hero.canvas.width = bw;
      hero.canvas.height = bh;
    }
    hero.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    measureHeroChrome();
  }

  function heroPointerPos(event) {
    const rect = hero.canvas.getBoundingClientRect();
    return { x: event.clientX - rect.left, y: event.clientY - rect.top };
  }

  function heroHit(pos) {
    let best = null;
    let bestScore = Infinity;
    hero.projected.forEach((p) => {
      const tol = Math.max(p.r + 9, 15);
      const d = Math.hypot(pos.x - p.x, pos.y - p.y);
      if (d > tol) return;
      const score = d / tol + (1 - (p.depth || 0)) * 0.22;
      if (score < bestScore) {
        bestScore = score;
        best = p;
      }
    });
    return best;
  }

  function applyHeroFocus() {
    const focusId = hero.hoverId || hero.pinnedId || 'evidence-brief';
    const isDefault = !hero.hoverId && !hero.pinnedId;
    if (!hero.nodesById.has(focusId)) return;
    if (state.heroFocus === focusId && state.heroDefault === isDefault) return;
    state.heroFocus = focusId;
    state.heroDefault = isDefault;
    renderHeroReadout();
    measureHeroChrome();
    if (!hero.raf) drawHero();
  }

  function setHeroHover(id) {
    if (hero.hoverId === id) return;
    if (id === null && hero.hoverId !== null) {
      hero.resumeAt = Math.max(hero.resumeAt, hero.time + 0.9);
    }
    hero.hoverId = id;
    if (hero.canvas && !hero.dragging) hero.canvas.style.cursor = id ? 'pointer' : 'grab';
    applyHeroFocus();
  }

  function resetHeroView() {
    hero.yaw = HERO_START_YAW;
    hero.pitch = HERO_START_PITCH;
    hero.intro = 1;
    hero.velYaw = 0;
    hero.velPitch = 0;
    hero.pinnedId = null;
    hero.hoverId = null;
    hero.resumeAt = hero.time + 0.7;
    if (hero.canvas) hero.canvas.style.cursor = 'grab';
    applyHeroFocus();
    drawHero();
    syncHeroLoop();
  }

  function wireHeroControls() {
    if (!hero.pauseBtn || !hero.resetBtn) return;
    hero.pauseBtn.addEventListener('click', () => {
      if (hero.reduced) return;
      hero.userPaused = !hero.userPaused;
      if (hero.userPaused) hero.intro = 1;
      hero.lastTs = 0;
      hero.resumeAt = hero.time + 0.2;
      syncHeroChrome();
      syncHeroLoop();
      if (hero.userPaused) drawHero();
    });
    hero.resetBtn.addEventListener('click', resetHeroView);
  }

  function wireHeroKeyboard() {
    const canvas = hero.canvas;
    if (!canvas) return;
    canvas.addEventListener('keydown', (event) => {
      let handled = true;
      if (event.key === 'ArrowLeft') hero.yaw -= 0.14;
      else if (event.key === 'ArrowRight') hero.yaw += 0.14;
      else if (event.key === 'ArrowUp') hero.pitch = clampNumber(hero.pitch + 0.06, -1.05, 1.05);
      else if (event.key === 'ArrowDown') hero.pitch = clampNumber(hero.pitch - 0.06, -1.05, 1.05);
      else handled = false;
      if (!handled) return;
      event.preventDefault();
      hero.velYaw = 0;
      hero.velPitch = 0;
      hero.resumeAt = hero.time + 2.4;
      if (!hero.raf) drawHero();
    });
  }

  function wireHeroPointer() {
    const canvas = hero.canvas;
    if (!canvas) return;

    canvas.addEventListener('pointerdown', (event) => {
      if (event.pointerType === 'mouse' && event.button !== 0) return;
      const pos = heroPointerPos(event);
      hero.pointerId = event.pointerId;
      hero.dragging = true;
      hero.dragMoved = false;
      hero.pointerStartX = pos.x;
      hero.pointerStartY = pos.y;
      hero.pointerLastX = pos.x;
      hero.pointerLastY = pos.y;
      hero.pointerLastT = performance.now();
      hero.velYaw = 0;
      hero.velPitch = 0;
      canvas.classList.add('is-dragging');
      canvas.style.cursor = 'grabbing';
      try {
        canvas.setPointerCapture(event.pointerId);
      } catch (err) {
        /* pointer capture unavailable */
      }
    });

    canvas.addEventListener('pointermove', (event) => {
      const pos = heroPointerPos(event);
      if (hero.dragging) {
        const dx = pos.x - hero.pointerLastX;
        const dy = pos.y - hero.pointerLastY;
        if (Math.hypot(pos.x - hero.pointerStartX, pos.y - hero.pointerStartY) > 5) {
          hero.dragMoved = true;
        }
        if (hero.dragMoved) {
          const yawDelta = dx * 0.0072;
          const pitchDelta = dy * 0.0052;
          hero.yaw += yawDelta;
          hero.pitch = clampNumber(hero.pitch + pitchDelta, -1.05, 1.05);
          const now = performance.now();
          const dt = Math.max(8, now - hero.pointerLastT) / 1000;
          hero.velYaw = clampNumber(yawDelta / dt, -6, 6);
          hero.velPitch = clampNumber(pitchDelta / dt, -4, 4);
          hero.pointerLastX = pos.x;
          hero.pointerLastY = pos.y;
          hero.pointerLastT = now;
          if (!hero.raf) drawHero();
        }
        return;
      }
      if (event.pointerType === 'touch') return;
      const hit = heroHit(pos);
      setHeroHover(hit ? hit.id : null);
    });

    canvas.addEventListener('pointerleave', () => {
      if (hero.dragging || hero.pointerId !== null) return;
      setHeroHover(null);
    });

    const finishDrag = (event) => {
      if (!hero.dragging) return;
      if (hero.pointerId !== null && event.pointerId !== hero.pointerId) return;
      const pos = heroPointerPos(event);
      hero.dragging = false;
      hero.pointerId = null;
      canvas.classList.remove('is-dragging');
      try {
        canvas.releasePointerCapture(event.pointerId);
      } catch (err) {
        /* pointer capture already released */
      }
      hero.resumeAt = hero.time + 1.8;

      if (hero.dragMoved) {
        if (performance.now() - hero.pointerLastT > 90) {
          hero.velYaw = 0;
          hero.velPitch = 0;
        }
        if (event.pointerType === 'touch') {
          hero.velYaw = 0;
          hero.velPitch = 0;
          hero.resumeAt = hero.time + 2.6;
        }
        canvas.style.cursor = 'grab';
        if (event.pointerType !== 'touch' && !hero.reduced) {
          const hit = heroHit(pos);
          setHeroHover(hit ? hit.id : null);
        }
        if (!hero.raf) drawHero();
      } else {
        hero.velYaw = 0;
        hero.velPitch = 0;
        const hit = heroHit(pos);
        if (hit) {
          hero.pinnedId = hero.pinnedId === hit.id ? null : hit.id;
        } else {
          hero.pinnedId = null;
        }
        if (event.pointerType === 'touch') {
          hero.hoverId = null;
          canvas.style.cursor = 'grab';
        } else {
          hero.hoverId = hit ? hit.id : null;
          canvas.style.cursor = hit ? 'pointer' : 'grab';
        }
        hero.resumeAt = hero.time + (hero.pinnedId ? 0.4 : 1.4);
        applyHeroFocus();
        if (!hero.raf) drawHero();
      }
      syncHeroLoop();
    };

    canvas.addEventListener('pointerup', finishDrag);
    canvas.addEventListener('pointercancel', () => {
      if (!hero.dragging) return;
      hero.dragging = false;
      hero.pointerId = null;
      hero.velYaw = 0;
      hero.velPitch = 0;
      canvas.classList.remove('is-dragging');
      canvas.style.cursor = 'grab';
      syncHeroLoop();
    });
  }

  function drawHero() {
    if (!hero.ctx || !hero.width || !hero.height || !hero.nodes.length) return;
    const ctx = hero.ctx;
    const W = hero.width;
    const H = hero.height;
    const reduced = hero.reduced;
    const time = reduced ? 0 : hero.time;
    const intro = reduced ? 1 : (typeof hero.intro === 'number' ? hero.intro : 1);
    const introEase = (delay) => {
      if (intro >= 1) return 1;
      const local = clampNumber((intro * 1.45 - delay) / 0.55, 0, 1);
      return 1 - Math.pow(1 - local, 3);
    };
    const chromeAppear = introEase(0.02);
    const labelAppear = clampNumber((intro - 0.58) / 0.34, 0, 1);
    const sweepAppear = clampNumber((intro - 0.3) / 0.5, 0, 1);
    const safeTop = Math.min(hero.safeTop || 0, H * 0.3);
    const safeBottom = Math.min(hero.safeBottom || 0, H * 0.36);
    const areaH = Math.max(80, H - safeTop - safeBottom);
    const minDim = Math.min(W, areaH);
    const focal = HERO_FIT_FRACTION * minDim * (HERO_CAM - HERO_FIT_RADIUS) / HERO_FIT_RADIUS;
    const originX = W * 0.5;
    const originY = safeTop + areaH * 0.5;
    const S = clampNumber(minDim / 470, 0.62, 1.22);
    const compact = W < 440;
    const yaw = hero.yaw;
    const pitch = clampNumber(hero.pitch + (reduced ? 0 : Math.sin(time * 0.21) * 0.032), -1.05, 1.05);
    const roll = reduced ? 0 : Math.sin(time * 0.13) * 0.042;
    const cosY = Math.cos(yaw);
    const sinY = Math.sin(yaw);
    const cosP = Math.cos(pitch);
    const sinP = Math.sin(pitch);
    const cosR = Math.cos(roll);
    const sinR = Math.sin(roll);

    const project = (x, y, z) => {
      const x1 = x * cosY + z * sinY;
      const z1 = -x * sinY + z * cosY;
      const y2 = y * cosP - z1 * sinP;
      const z2 = y * sinP + z1 * cosP;
      const xr = x1 * cosR - y2 * sinR;
      const yr = y2 * cosR + x1 * sinR;
      const den = HERO_CAM + z2;
      return {
        x: originX + (xr / den) * focal,
        y: originY - (yr / den) * focal,
        z: z2,
        depth: clampNumber((z2 + HERO_FIT_RADIUS) / (2 * HERO_FIT_RADIUS), 0, 1),
      };
    };

    ctx.clearRect(0, 0, W, H);
    ctx.save();
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.globalAlpha = chromeAppear;

    /* Graticule sphere: a quiet armillary around the population */
    const drawLoop = (fn, steps) => {
      ctx.beginPath();
      for (let i = 0; i <= steps; i += 1) {
        const p = fn((i / steps) * HERO_TAU);
        if (i === 0) ctx.moveTo(p.x, p.y);
        else ctx.lineTo(p.x, p.y);
      }
      ctx.closePath();
      ctx.stroke();
    };
    const GR = HERO_GRATICULE_R;
    ctx.lineWidth = 1;
    ctx.strokeStyle = 'rgba(238, 240, 230, 0.06)';
    [-0.48, -0.16, 0.16, 0.48].forEach((latY) => {
      const r = Math.sqrt(Math.max(0, GR * GR - latY * latY));
      drawLoop((a) => project(Math.cos(a) * r, latY, Math.sin(a) * r), 84);
    });
    ctx.strokeStyle = 'rgba(238, 240, 230, 0.05)';
    for (let m = 0; m < 6; m += 1) {
      const ang = (m / 6) * Math.PI;
      const c = Math.cos(ang);
      const s = Math.sin(ang);
      drawLoop((a) => project(c * GR * Math.cos(a), GR * Math.sin(a), s * GR * Math.cos(a)), 84);
    }

    /* Graduated orbit dial */
    const DR = HERO_DIAL_R;
    ctx.strokeStyle = 'rgba(238, 240, 230, 0.17)';
    ctx.lineWidth = 1;
    drawLoop((a) => project(Math.cos(a) * DR, 0, Math.sin(a) * DR), 108);
    ctx.strokeStyle = 'rgba(238, 240, 230, 0.22)';
    drawLoop((a) => project(Math.cos(a) * (DR + 0.036), 0, Math.sin(a) * (DR + 0.036)), 108);
    for (let i = 0; i < 72; i += 1) {
      const a = (i / 72) * HERO_TAU;
      const major = i % 6 === 0;
      const inR = DR - (major ? 0.056 : 0.026);
      const outR = DR + 0.012;
      const p0 = project(Math.cos(a) * inR, 0, Math.sin(a) * inR);
      const p1 = project(Math.cos(a) * outR, 0, Math.sin(a) * outR);
      ctx.strokeStyle = major ? 'rgba(238, 240, 230, 0.36)' : 'rgba(238, 240, 230, 0.16)';
      ctx.lineWidth = major ? 1.2 : 1;
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      ctx.lineTo(p1.x, p1.y);
      ctx.stroke();
    }

    /* Slow scan highlights travelling around two tilted rings */
    const drawSweep = (radius, start, arc, color, alpha, width) => {
      const path = () => {
        ctx.beginPath();
        for (let i = 0; i <= 14; i += 1) {
          const a = start + arc * (i / 14);
          const sp = project(Math.cos(a) * radius, 0, Math.sin(a) * radius);
          if (i === 0) ctx.moveTo(sp.x, sp.y);
          else ctx.lineTo(sp.x, sp.y);
        }
      };
      ctx.save();
      ctx.strokeStyle = color;
      ctx.globalAlpha = 0.16 * alpha * sweepAppear;
      ctx.lineWidth = width * 3.4;
      path();
      ctx.stroke();
      ctx.globalAlpha = 0.72 * alpha * sweepAppear;
      ctx.lineWidth = width;
      path();
      ctx.stroke();
      const tip = project(Math.cos(start + arc) * radius, 0, Math.sin(start + arc) * radius);
      ctx.globalAlpha = 0.85 * alpha * sweepAppear;
      ctx.fillStyle = '#ffd8c8';
      ctx.beginPath();
      ctx.arc(tip.x, tip.y, 1.9, 0, HERO_TAU);
      ctx.fill();
      ctx.restore();
    };
    const sweepStart = (reduced ? 0.35 : time * 0.3) % HERO_TAU;
    drawSweep(DR, sweepStart, 0.62, '#ff8a66', 1, 1.6);
    const sweep2 = HERO_TAU - ((reduced ? 2.1 : time * 0.19 + 2.1) % HERO_TAU);
    drawSweep(DR - 0.055, sweep2, 0.4, '#8fd0b5', 0.5, 1.1);
    ctx.globalAlpha = 1;

    /* Animated 3D node positions: intro radial emergence + slow breathing */
    const animPos = hero.nodes.map((n, i) => {
      const delay = ((i * 0.61803398875) % 1) * 0.4;
      const ap = introEase(delay);
      const fly = 0.4 + 0.6 * ap;
      const breath = 1 + (reduced ? 0 : 0.024 * Math.sin(time * 0.5 + n.phase));
      const bob = reduced ? 0 : 0.016 * Math.sin(time * 0.36 + n.phase * 1.31);
      return { x: n.x * fly * breath, y: n.y * fly * breath + bob, z: n.z * fly * breath, appear: ap };
    });

    /* Project nodes */
    const projected = new Array(hero.nodes.length);
    hero.nodes.forEach((n, i) => {
      const a3 = animPos[i];
      const p = project(a3.x, a3.y, a3.z);
      const base = n.isolate ? 2.5 : 3.9 + Math.sqrt(n.degree) * 1.0;
      p.r = Math.max(1.7, base * S * (0.6 + 0.6 * p.depth) * (0.35 + 0.65 * a3.appear));
      p.appear = a3.appear;
      p.id = n.id;
      projected[i] = p;
    });
    hero.projected = projected.map((p) => ({
      id: p.id,
      x: p.x,
      y: p.y,
      r: p.r,
      depth: p.depth,
    }));

    /* Focus, neighbourhood and curved 3D edge list */
    const focusId = hero.hoverId || hero.pinnedId || 'evidence-brief';
    const focusIndex = hero.indexById.has(focusId) ? hero.indexById.get(focusId) : -1;
    const explicit = !!(hero.hoverId || hero.pinnedId);
    const neighbor = new Uint8Array(hero.nodes.length);
    if (focusIndex >= 0) neighbor[focusIndex] = 1;
    const edgeItems = hero.edges.map((edge) => {
      const a3 = animPos[edge.s];
      const b3 = animPos[edge.t];
      const a = projected[edge.s];
      const b = projected[edge.t];
      const dx = b3.x - a3.x;
      const dy = b3.y - a3.y;
      const dz = b3.z - a3.z;
      const len = Math.hypot(dx, dy, dz) || 1e-4;
      let ux = a3.y * b3.z - a3.z * b3.y;
      let uy = a3.z * b3.x - a3.x * b3.z;
      let uz = a3.x * b3.y - a3.y * b3.x;
      let ul = Math.hypot(ux, uy, uz);
      if (ul < len * 0.08) {
        ux = -dz;
        uy = 0;
        uz = dx;
        ul = Math.hypot(ux, uy, uz) || 1;
      }
      const bow = (HERO_ARC[edge.type] || 0.12) * len;
      const c3 = {
        x: (a3.x + b3.x) * 0.5 + (ux / ul) * bow,
        y: (a3.y + b3.y) * 0.5 + (uy / ul) * bow,
        z: (a3.z + b3.z) * 0.5 + (uz / ul) * bow,
      };
      const c2 = project(c3.x, c3.y, c3.z);
      const connected = focusIndex >= 0 && (edge.s === focusIndex || edge.t === focusIndex);
      if (connected) {
        neighbor[edge.s] = 1;
        neighbor[edge.t] = 1;
      }
      return {
        edge: edge,
        a: a,
        b: b,
        a3: a3,
        b3: b3,
        c3: c3,
        c2: c2,
        dep: (a.depth + 2 * c2.depth + b.depth) / 4,
        connected: connected,
        appear: Math.min(a.appear, b.appear),
      };
    });
    edgeItems.sort((u, v) => u.dep - v.dep);

    const traceEdge = (item) => {
      ctx.beginPath();
      ctx.moveTo(item.a.x, item.a.y);
      ctx.quadraticCurveTo(item.c2.x, item.c2.y, item.b.x, item.b.y);
    };
    const curvePoint = (item, u) => {
      const iu = 1 - u;
      const bx = iu * iu * item.a3.x + 2 * iu * u * item.c3.x + u * u * item.b3.x;
      const by = iu * iu * item.a3.y + 2 * iu * u * item.c3.y + u * u * item.b3.y;
      const bz = iu * iu * item.a3.z + 2 * iu * u * item.c3.z + u * u * item.b3.z;
      const p = project(bx, by, bz);
      return { x: p.x, y: p.y, depth: p.depth };
    };
    const strokeEdge = (item) => {
      const style = heroEdgeStyle(item.edge.type);
      let alpha = style.alpha * (0.34 + 0.66 * item.dep);
      let width = style.width * (0.68 + 0.55 * item.dep) * clampNumber(S, 0.85, 1.15);
      let color = style.color;
      if (explicit && !item.connected) {
        alpha *= 0.18;
      } else if (explicit && item.connected) {
        alpha = Math.min(1, alpha * 1.35 + 0.2);
        width += 0.55;
      }
      if (item.edge.type === 'lineage') {
        if (explicit && !item.connected) {
          alpha = 0.14;
        } else if (explicit && item.connected) {
          alpha = 1;
          color = '#ff7c58';
          width = 2.7 * clampNumber(S, 0.85, 1.12);
        } else {
          alpha = 0.68 + 0.32 * item.dep;
          color = '#ff6a43';
          width = 2.4 * clampNumber(S, 0.85, 1.12);
        }
      }
      ctx.globalAlpha = clampNumber(alpha * item.appear, 0, 1);
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      traceEdge(item);
      ctx.stroke();
    };

    /* Far-to-near curved edges; dim paths first, illuminated ones on top */
    edgeItems.forEach((item) => {
      if (!item.connected) strokeEdge(item);
    });
    edgeItems.forEach((item) => {
      if (!item.connected || item.edge.type !== 'lineage') strokeEdge(item);
    });

    /* Vermilion glow under the lineage path */
    edgeItems.forEach((item) => {
      if (item.edge.type !== 'lineage' || (explicit && !item.connected)) return;
      const strong = !explicit || item.connected;
      ctx.save();
      ctx.strokeStyle = '#ff5f36';
      ctx.lineCap = 'round';
      ctx.globalAlpha = (strong ? 0.11 : 0.045) * item.appear;
      ctx.lineWidth = 15 * S;
      traceEdge(item);
      ctx.stroke();
      ctx.globalAlpha = (strong ? 0.17 : 0.06) * item.appear;
      ctx.lineWidth = 7 * S;
      traceEdge(item);
      ctx.stroke();
      ctx.restore();
    });

    edgeItems.forEach((item) => {
      if (item.connected && item.edge.type === 'lineage') strokeEdge(item);
    });
    ctx.globalAlpha = 1;

    const flowAppear = clampNumber((intro - 0.5) / 0.4, 0, 1);

    /* Ambient evidence packets drifting along strong complement arcs */
    if (!reduced && flowAppear > 0.01 && !explicit) {
      edgeItems.forEach((item, order) => {
        if (item.edge.type !== 'complement' || (item.edge.w || 0) < 3) return;
        const u = (time * 0.085 + order * 0.137) % 1;
        const pp = curvePoint(item, u);
        const fade = Math.sin(Math.PI * u);
        if (fade < 0.04) return;
        ctx.save();
        ctx.globalAlpha = (0.12 + 0.46 * fade) * item.appear * flowAppear;
        ctx.fillStyle = '#ffd2c1';
        ctx.beginPath();
        ctx.arc(pp.x, pp.y, (0.9 + 0.8 * fade) * Math.max(0.8, S), 0, HERO_TAU);
        ctx.fill();
        ctx.restore();
      });
    }

    /* Flow particles along connected lineage edges */
    if (!reduced && flowAppear > 0.01) {
      edgeItems.forEach((item, order) => {
        if (!item.connected || item.edge.type !== 'lineage') return;
        for (let k = 0; k < 3; k += 1) {
          const u = (time * 0.26 + k / 3 + order * 0.17) % 1;
          const fade = Math.sin(Math.PI * u);
          const pp = curvePoint(item, u);
          const trail = curvePoint(item, Math.max(0, u - 0.06));
          const baseA = (0.72 + 0.28 * Math.min(intro, 1)) * flowAppear * item.appear;
          ctx.save();
          ctx.globalAlpha = (0.22 + 0.18 * fade) * baseA;
          ctx.strokeStyle = '#ffc2ae';
          ctx.lineWidth = Math.max(1, 1.6 * S);
          ctx.beginPath();
          ctx.moveTo(trail.x, trail.y);
          ctx.lineTo(pp.x, pp.y);
          ctx.stroke();
          ctx.globalAlpha = (0.25 + 0.75 * fade) * baseA;
          ctx.fillStyle = '#ffe9e0';
          ctx.beginPath();
          ctx.arc(pp.x, pp.y, (1.15 + 1.2 * fade) * Math.max(0.8, S), 0, HERO_TAU);
          ctx.fill();
          ctx.restore();
        }
      });
    }

    /* Nodes, far to near */
    const nodeOrder = projected.map((_, i) => i).sort((a, b) => projected[a].z - projected[b].z);
    nodeOrder.forEach((i) => {
      const p = projected[i];
      const n = hero.nodes[i];
      const isFocus = i === focusIndex;
      const isPath = hero.pathSet.has(i);
      const linked = neighbor[i] === 1;
      let alpha = 0.36 + 0.64 * p.depth;
      if (explicit) {
        if (!linked) alpha *= 0.2;
        else if (!isFocus) alpha = Math.min(1, alpha * 1.15 + 0.14);
        else alpha = 1;
      } else if (isPath) {
        alpha = 1;
      }
      alpha *= p.appear;
      const r = p.r;

      if (!explicit && !n.isolate && n.degree >= 10) {
        const fc = FAMILY_COLORS[n.family] || '#a2b8aa';
        const haloR = r + 14 * S;
        const grad = ctx.createRadialGradient(p.x, p.y, r * 0.4, p.x, p.y, haloR);
        grad.addColorStop(0, heroRgba(fc, 0.2));
        grad.addColorStop(1, heroRgba(fc, 0));
        ctx.save();
        ctx.globalAlpha = p.appear;
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(p.x, p.y, haloR, 0, HERO_TAU);
        ctx.fill();
        ctx.restore();
      }

      if (isFocus || (isPath && !explicit)) {
        const haloR = r + (isFocus ? 19 : 13) * S;
        const grad = ctx.createRadialGradient(p.x, p.y, r * 0.5, p.x, p.y, haloR);
        grad.addColorStop(0, isFocus ? 'rgba(255, 104, 64, 0.36)' : 'rgba(255, 104, 64, 0.2)');
        grad.addColorStop(1, 'rgba(255, 104, 64, 0)');
        ctx.save();
        ctx.globalAlpha = (explicit && !linked ? 0.25 : 1) * p.appear;
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(p.x, p.y, haloR, 0, HERO_TAU);
        ctx.fill();
        ctx.restore();
      }

      ctx.save();
      if (n.isolate) {
        ctx.globalAlpha = clampNumber(alpha * 0.9, 0, 1);
        ctx.fillStyle = 'rgba(10, 23, 17, 0.72)';
        ctx.beginPath();
        ctx.arc(p.x, p.y, Math.max(1.9, r * 0.92), 0, HERO_TAU);
        ctx.fill();
        ctx.strokeStyle = '#b9cabc';
        ctx.lineWidth = Math.max(1, 1.05 * S);
        ctx.stroke();
      } else {
        ctx.globalAlpha = clampNumber(alpha, 0, 1);
        ctx.fillStyle = FAMILY_COLORS[n.family] || '#a2b8aa';
        ctx.beginPath();
        ctx.arc(p.x, p.y, r, 0, HERO_TAU);
        ctx.fill();
        ctx.globalAlpha = clampNumber(alpha * 0.9, 0, 1);
        ctx.strokeStyle = 'rgba(7, 19, 14, 0.92)';
        ctx.lineWidth = Math.max(1, 1.05 * S);
        ctx.stroke();
      }
      ctx.restore();

      if (isPath || isFocus) {
        const ringR = r + (isFocus ? 5.6 : 4.4) * S;
        const mutedRing = explicit && !isFocus && !linked;
        ctx.save();
        ctx.globalAlpha = (isFocus ? 1 : (mutedRing ? 0.16 : 0.86)) * p.appear;
        ctx.strokeStyle = '#ff7a55';
        ctx.lineWidth = (isFocus ? 1.9 : 1.5) * Math.max(0.85, S);
        ctx.beginPath();
        ctx.arc(p.x, p.y, ringR, 0, HERO_TAU);
        ctx.stroke();
        if (isFocus) {
          ctx.globalAlpha = 0.5 * p.appear;
          ctx.lineWidth = Math.max(1, 1.0 * S);
          ctx.beginPath();
          ctx.arc(p.x, p.y, ringR + 4.6 * S, 0, HERO_TAU);
          ctx.stroke();
        }
        ctx.restore();
      }

      if (!reduced && isFocus) {
        const phase = (time * 0.42) % 1;
        ctx.save();
        ctx.globalAlpha = (1 - phase) * 0.5 * p.appear;
        ctx.strokeStyle = '#ff8a66';
        ctx.lineWidth = 1.2 * Math.max(0.85, S);
        ctx.beginPath();
        ctx.arc(p.x, p.y, r + (7 + phase * 24) * S, 0, HERO_TAU);
        ctx.stroke();
        ctx.restore();
      }
    });

    /* Labels: lineage path + family hubs by default; focus and neighbours when inspecting */
    const mono = '"IBM Plex Mono", "Cascadia Mono", Consolas, monospace';
    const labelSize = clampNumber(10.4 * S, 9.4, 12.6);
    const labelFont = '500 ' + labelSize.toFixed(1) + 'px ' + mono;
    const labelBoxes = [];
    const placeLabel = (index, dirX, dirY, accent, soft) => {
      const p = projected[index];
      const text = hero.nodes[index].id;
      ctx.font = labelFont;
      const tw = ctx.measureText(text).width;
      const halfW = tw / 2 + 3;
      const halfH = labelSize * 0.62;
      const marginX = 9;
      const minY = safeTop + halfH + 2;
      const maxY = H - safeBottom - halfH - 2;
      const baseAng = Math.atan2(dirY, dirX);
      const tries = [0, 0.42, -0.42, 0.85, -0.85, 1.3, -1.3, Math.PI];
      let chosen = null;
      for (let ti = 0; ti < tries.length; ti += 1) {
        const ang = baseAng + tries[ti];
        const ux = Math.cos(ang);
        const uy = Math.sin(ang);
        const dist = p.r + (13 + ti * 2.4) * S;
        let cx = p.x + ux * (dist + halfW * Math.abs(ux));
        let cy = p.y + uy * (dist + halfH * 1.25 * Math.abs(uy));
        cx = clampNumber(cx, marginX + halfW, W - marginX - halfW);
        cy = clampNumber(cy, minY, maxY);
        const box = { l: cx - halfW, r: cx + halfW, t: cy - halfH, b: cy + halfH };
        const clash = labelBoxes.some((b) => !(box.r < b.l || box.l > b.r || box.b < b.t || box.t > b.b));
        if (!clash) {
          chosen = { cx: cx, cy: cy, box: box };
          break;
        }
        if (ti === tries.length - 1) {
          if (soft) return false;
          chosen = { cx: cx, cy: cy, box: box };
        }
      }
      labelBoxes.push(chosen.box);
      const box = chosen.box;

      const ex = clampNumber(p.x, box.l, box.r);
      const ey = clampNumber(p.y, box.t, box.b);
      const ldx = ex - p.x;
      const ldy = ey - p.y;
      const dl = Math.hypot(ldx, ldy) || 1;
      if (dl > p.r + 7 * S) {
        ctx.save();
        ctx.globalAlpha = (accent ? 0.72 : 0.4) * labelAppear;
        ctx.strokeStyle = accent ? '#ff7a55' : '#d9e0d4';
        ctx.lineWidth = Math.max(1, 0.95 * Math.max(0.85, S));
        ctx.beginPath();
        ctx.moveTo(p.x + (ldx / dl) * (p.r + 3.2 * S), p.y + (ldy / dl) * (p.r + 3.2 * S));
        ctx.lineTo(ex, ey);
        ctx.stroke();
        ctx.restore();
      }

      ctx.save();
      ctx.font = labelFont;
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.lineJoin = 'round';
      ctx.globalAlpha = labelAppear * (accent ? 1 : 0.92);
      ctx.lineWidth = Math.max(3, 3.4 * Math.max(0.85, S));
      ctx.strokeStyle = 'rgba(6, 16, 12, 0.92)';
      ctx.strokeText(text, chosen.cx, chosen.cy);
      ctx.fillStyle = accent ? '#ffc0ac' : '#eef0e6';
      ctx.fillText(text, chosen.cx, chosen.cy);
      ctx.restore();
      return true;
    };
    const labelDir = (index, cx, cy) => {
      const p = projected[index];
      let ux = p.x - cx;
      let uy = p.y - cy;
      const len = Math.hypot(ux, uy);
      if (len < 3) {
        ux = 0.7;
        uy = -0.71;
      } else {
        ux /= len;
        uy /= len;
      }
      if (p.x < W * 0.27) ux = -Math.abs(ux) - 0.5;
      else if (p.x > W * 0.73) ux = Math.abs(ux) + 0.5;
      if (p.y < originY - areaH * 0.22) uy = -Math.abs(uy) - 0.35;
      else if (p.y > originY + areaH * 0.24) uy = Math.abs(uy) + 0.35;
      return [ux, uy];
    };

    if (labelAppear > 0.01 && hero.pathIndices.length) {
      const pathIdx = hero.pathIndices.slice();
      let pcx = 0;
      let pcy = 0;
      pathIdx.forEach((i) => {
        pcx += projected[i].x;
        pcy += projected[i].y;
      });
      pcx /= pathIdx.length;
      pcy /= pathIdx.length;

      if (!explicit) {
        // lineage path labels first: they always win placement, hubs stay soft
        const ordered = pathIdx.slice().sort((a, b) => (
          (b === focusIndex ? 1 : 0) - (a === focusIndex ? 1 : 0)
        ));
        ordered.forEach((i) => {
          const dir = labelDir(i, pcx, pcy);
          placeLabel(i, dir[0], dir[1], i === focusIndex || !explicit, false);
        });
        const hubs = HERO_LABELS
          .map((id) => hero.indexById.get(id))
          .filter((i) => i !== undefined && !hero.pathSet.has(i))
          .slice(0, compact ? 1 : HERO_LABELS.length);
        hubs.sort((a, b) => projected[b].depth - projected[a].depth);
        hubs.forEach((i) => {
          const dir = labelDir(i, originX, originY);
          placeLabel(i, dir[0], dir[1], false, true);
        });
      } else {
        const focusIsPath = hero.pathSet.has(focusIndex);
        if (focusIndex >= 0 && !focusIsPath) {
          const dir = labelDir(focusIndex, originX, originY);
          placeLabel(focusIndex, dir[0], dir[1], true, false);
        }
        const linkedPath = pathIdx.slice()
          .filter((i) => neighbor[i] === 1 && i !== focusIndex)
          .sort((a, b) => (
            (b === focusIndex ? 1 : 0) - (a === focusIndex ? 1 : 0)
          ));
        linkedPath.forEach((i) => {
          const dir = labelDir(i, pcx, pcy);
          placeLabel(i, dir[0], dir[1], true, false);
        });
        if (focusIndex >= 0 && focusIsPath) {
          const dir = labelDir(focusIndex, pcx, pcy);
          placeLabel(focusIndex, dir[0], dir[1], true, false);
        }
        const nbrs = [];
        neighbor.forEach((on, i) => {
          if (!on || i === focusIndex || hero.pathSet.has(i)) return;
          nbrs.push(i);
        });
        nbrs.sort((a, b) => (hero.nodes[b].degree - hero.nodes[a].degree) || (projected[b].depth - projected[a].depth));
        nbrs.slice(0, compact ? 4 : 7).forEach((i) => {
          const dir = labelDir(i, originX, originY);
          placeLabel(i, dir[0], dir[1], false, true);
        });
      }
    }

    ctx.restore();
  }


  function renderHeroReadout() {
    const host = hero.readout || $('#hero-readout');
    if (!host || !DATA) return;
    host.textContent = '';
    const id = state.heroFocus || 'evidence-brief';
    const node = hero.nodesById.get(id) || atlas.nodesById.get(id);
    if (!node) return;

    const parts = [];
    parts.push({ text: node.id, cls: 'ro-name' });

    if (id === 'evidence-brief' && state.heroDefault) {
      parts.push({ text: t('hero.readoutLineage'), cls: 'ro-accent' });
      parts.push({ text: t('hero.readoutStrong') });
    } else {
      parts.push({ text: familyLabel(node.family) });
      parts.push({ text: statusLabel(node.status) });
      if (node.parents && node.parents.length) {
        parts.push({ text: t('detail.parentsLabel') + ': ' + node.parents.join(' + ') });
      }
      if (state.lang === 'zh') {
        parts.push({ text: node.degree + ' 个直接关系' });
        parts.push({ text: '账本 ' + node.runs + ' 次运行，' + node.gains + ' 增益，' + node.regressions + ' 回退' });
      } else {
        parts.push({ text: 'degree ' + node.degree });
        parts.push({
          text: node.runs + ' ' + plural(node.runs, 'run') + ', ' +
            node.gains + ' ' + plural(node.gains, 'gain') + ', ' +
            node.regressions + ' ' + plural(node.regressions, 'regression'),
        });
      }
    }

    const fragment = document.createDocumentFragment();
    parts.forEach((part, index) => {
      if (index > 0) fragment.appendChild(el('span', 'ro-sep', '/'));
      fragment.appendChild(el('span', part.cls || '', part.text));
    });
    host.appendChild(fragment);
  }

  /* ------------------------------------------------------------------------
     Edge basis copy
     ------------------------------------------------------------------------ */

  function edgeBasis(edge) {
    const d = edge.detail || {};
    const zh = state.lang === 'zh';

    if (edge.type === 'complement') {
      const runs = d.runs || 0;
      const gains = d.gains || 0;
      const regressions = d.regressions || 0;
      const neutrals = d.neutrals || 0;
      const seeds = d.seeds || 0;
      if (zh) {
        return '合成账本共现 ' + runs + ' 次：增益 ' + gains + ' / 回退 ' + regressions + ' / 中性 ' + neutrals + '，含种子 ' + seeds + '。';
      }
      return 'Synthetic ledger co-occurrence: ' + runs + ' ' + plural(runs, 'run') + ', ' +
        gains + ' ' + plural(gains, 'gain') + ', ' +
        regressions + ' ' + plural(regressions, 'regression') + ', ' +
        neutrals + ' neutral, ' + seeds + ' ' + plural(seeds, 'seed') + '. Sparse, not causal.';
    }

    if (edge.type === 'niche') {
      const sim = Number(d.similarity);
      const simText = Number.isFinite(sim) ? sim.toFixed(3) : 'n/a';
      if (zh) {
        return '触发描述相似度 ' + simText + '（演示用示意词面分数）' + (d.overlap ? '，标记为重叠' : '') + '。只作弱提示。';
      }
      return 'Trigger-description similarity ' + simText + ' (illustrative lexical score in this demo)' +
        (d.overlap ? ', flagged as overlap' : '') + '. A weak hint only.';
    }

    if (edge.type === 'substitute') {
      const role = d.role || 'other';
      const sim = Number(d.similarity);
      const simText = Number.isFinite(sim) ? sim.toFixed(3) : 'n/a';
      if (zh) {
        const note = role === 'write' ? '由选择器强制判定' : '角色由名称推断';
        return '同角色 ' + role + '（' + note + '），相似度 ' + simText + '（示意）。';
      }
      const note = role === 'write' ? 'enforced by selector' : 'role inferred from name';
      return 'Same role "' + role + '" (' + note + '), similarity ' + simText + ' (illustrative).';
    }

    if (edge.type === 'cross_ref') {
      if (d.kind === 'redirect') {
        return zh
          ? '作者声明的边界：不适用时改用对方。属于声明，未经实测。'
          : 'Author-declared redirect: use the other skill when this one does not apply. Declared, not measured.';
      }
      return zh
        ? '触发描述中点名对方。属于声明，未经实测。'
        : 'The trigger description names the other skill. Declared, not measured.';
    }

    if (edge.type === 'bridge') {
      const viaLabel = d.via && atlas.layersById.has(d.via) ? layerLabel(d.via) : (zh ? '互补' : 'Complement');
      return zh
        ? '由' + viaLabel + '边派生的跨家族、跨角色捷径；证据不强于源边，也不增加新的连通性。'
        : 'Derived shortcut across families and roles, sourced from a ' + viaLabel.toLowerCase() + ' edge. No stronger than its source, and adds no new connectivity.';
    }

    if (edge.type === 'lineage') {
      return zh
        ? '亲本组合在账本里共现并累计三次增益后取得繁殖资格；子代正文由作者重组。'
        : 'Bred from two parents after ledger co-occurrence earned the pair three recorded gains; body recombined by the author.';
    }

    if (edge.type === 'sequence') {
      const chain = chainLabel(d.chain);
      if (zh) {
        return '“' + chain + '”链中的阶段先后：产出与输入契约相容，尚未端到端连跑实测。';
      }
      return 'Stage order in the "' + chain + '" chain: output and input contracts line up. Contract-checked, not yet tested end to end.';
    }

    return '';
  }

  /* ------------------------------------------------------------------------
     Atlas
     ------------------------------------------------------------------------ */

  function nodeRadius(degree) {
    return degree > 0 ? 8 + Math.sqrt(degree) * 3.15 : 7.5;
  }

  function buildAtlas() {
    const host = $('#atlas-graph');
    const select = $('#skill-select');
    const reset = $('#layer-reset');
    if (!host) return;

    const loading = host.querySelector('[data-map-loading]');
    if (!DATA) {
      if (loading) loading.textContent = t('map.error');
      if (select) select.disabled = true;
      if (reset) reset.disabled = true;
      return;
    }

    const W = 1000;
    const H = 1000;
    const svg = svgEl('svg', {
      viewBox: '0 0 ' + W + ' ' + H,
      class: 'atlas-svg',
      role: 'img',
      'aria-labelledby': 'atlas-svg-title',
    });
    const title = svgEl('title', { id: 'atlas-svg-title' });
    title.textContent = t('net.svgTitle');
    svg.appendChild(title);

    const defs = svgEl('defs');
    const marker = svgEl('marker', {
      id: 'atlas-arrow',
      viewBox: '0 0 10 10',
      refX: '8.5',
      refY: '5',
      markerWidth: '5.5',
      markerHeight: '5.5',
      orient: 'auto-start-reverse',
    });
    marker.appendChild(svgEl('path', { d: 'M 0 0 L 10 5 L 0 10 z', fill: '#ffd066' }));
    defs.appendChild(marker);
    svg.appendChild(defs);

    const edgesLayer = svgEl('g', { class: 'a-edges' });
    const nodesLayer = svgEl('g', { class: 'a-nodes' });
    svg.appendChild(edgesLayer);
    svg.appendChild(nodesLayer);

    const edgeList = DATA.edges.slice().sort((a, b) => {
      const order = ['niche', 'cross_ref', 'sequence', 'bridge', 'complement', 'substitute', 'lineage'];
      const ia = order.indexOf(a.type);
      const ib = order.indexOf(b.type);
      return (ia === -1 ? 99 : ia) - (ib === -1 ? 99 : ib);
    });

    const bowByType = {
      lineage: 0.15,
      bridge: 0.125,
      cross_ref: 0.095,
      complement: 0.085,
      sequence: 0.07,
      niche: 0.065,
      substitute: 0.045,
    };
    edgeList.forEach((edge) => {
      const s = atlas.nodesById.get(edge.s);
      const tNode = atlas.nodesById.get(edge.t);
      if (!s || !tNode) return;
      const x1 = s.x * W;
      const y1 = (1 - s.y) * H;
      const x2 = tNode.x * W;
      const y2 = (1 - tNode.y) * H;
      const dx = x2 - x1;
      const dy = y2 - y1;
      const len = Math.hypot(dx, dy) || 1;
      const crossFamily = s.family !== tNode.family;
      const bow = (bowByType[edge.type] || 0.07) * (crossFamily ? 1.3 : 1);
      const sign = heroNoise(edge.s + '|' + edge.t + '|' + edge.type) > 0.5 ? 1 : -1;
      const qx = (x1 + x2) / 2 - (dy / len) * len * bow * sign;
      const qy = (y1 + y2) / 2 + (dx / len) * len * bow * sign;
      const line = svgEl('path', {
        d: 'M ' + x1.toFixed(2) + ' ' + y1.toFixed(2) + ' Q ' + qx.toFixed(2) + ' ' + qy.toFixed(2) + ' ' + x2.toFixed(2) + ' ' + y2.toFixed(2),
        class: 'a-edge',
        'data-s': edge.s,
        'data-t': edge.t,
        'data-type': edge.type,
      });
      if (edge.directed && edge.type === 'lineage') {
        line.setAttribute('marker-end', 'url(#atlas-arrow)');
      }
      edgesLayer.appendChild(line);
      atlas.edges.push({ el: line, data: edge });
    });

    const compactLabels = (window.innerWidth || 1000) < 720;
    const compactLabelIds = new Set(
      DATA.nodes.slice()
        .sort((a, b) => (b.degree || 0) - (a.degree || 0))
        .slice(0, compactLabels ? 8 : 0)
        .map((n) => n.id)
    );
    const nodesSorted = DATA.nodes.slice().sort((a, b) => (a.degree || 0) - (b.degree || 0));
    nodesSorted.forEach((node) => {
      const x = node.x * W;
      const y = (1 - node.y) * H;
      const deg = node.degree || 0;
      const r = nodeRadius(deg);
      const hitR = Math.max(r + 11, 22);
      const showLabel = compactLabels ? compactLabelIds.has(node.id) : deg >= 8;
      const g = svgEl('g', {
        class: 'a-node' + (showLabel ? ' show-label' : ''),
        'data-id': node.id,
        'data-family': node.family,
        'data-isolate': deg === 0 ? 'true' : 'false',
        transform: 'translate(' + x.toFixed(2) + ' ' + y.toFixed(2) + ')',
      });
      g.appendChild(svgEl('circle', { class: 'node-neighbor-ring', r: (r + 5.5).toFixed(2), cx: 0, cy: 0 }));
      g.appendChild(svgEl('circle', { class: 'node-ring', r: (r + 6.5).toFixed(2), cx: 0, cy: 0 }));
      g.appendChild(svgEl('circle', { class: 'node-dot', r: r.toFixed(2), cx: 0, cy: 0 }));
      g.appendChild(svgEl('circle', { class: 'hit', r: hitR.toFixed(2), cx: 0, cy: 0 }));

      const label = svgEl('text', { class: 'node-label' });
      const anchor = x > 790 ? 'end' : 'start';
      const dx = anchor === 'end' ? -(r + 6) : r + 6;
      label.setAttribute('x', dx.toFixed(2));
      label.setAttribute('y', '7');
      label.setAttribute('text-anchor', anchor);
      label.textContent = node.id;
      g.appendChild(label);

      nodesLayer.appendChild(g);
      atlas.nodeEls.set(node.id, g);
    });

    const pointers = () => {
      svg.addEventListener('pointerover', (event) => {
        if (event.pointerType === 'touch') return;
        const g = event.target && event.target.closest ? event.target.closest('.a-node') : null;
        const id = g ? g.getAttribute('data-id') : null;
        if (id === state.hoverId) return;
        state.hoverId = id;
        applyGraphState();
      });
      svg.addEventListener('pointerleave', () => {
        if (state.hoverId) {
          state.hoverId = null;
          applyGraphState();
        }
      });
      svg.addEventListener('click', (event) => {
        const g = event.target && event.target.closest ? event.target.closest('.a-node') : null;
        if (g) selectSkill(g.getAttribute('data-id'));
      });
    };
    pointers();

    atlas.svg = svg;
    atlas.built = true;
    if (loading) loading.remove();
    host.insertBefore(svg, host.firstChild);

    if (reset) {
      reset.addEventListener('click', () => {
        state.activeLayers = new Set(DEFAULT_LAYERS);
        state.hoverId = null;
        updateLayerPills();
        applyGraphState();
        renderAtlasDetail();
      });
    }

    if (select) {
      select.addEventListener('change', () => {
        const value = select.value;
        if (!value) {
          state.selectedId = null;
          state.hoverId = null;
          applyGraphState();
          renderAtlasDetail();
          return;
        }
        selectSkill(value);
      });
    }
  }

  function renderLayers() {
    const bar = $('#layer-bar');
    if (!bar || !DATA) return;
    bar.textContent = '';
    DATA.layers.forEach((layer) => {
      const active = state.activeLayers.has(layer.id);
      const btn = el('button', 'layer-pill');
      btn.type = 'button';
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
      btn.setAttribute('data-layer', layer.id);
      btn.style.setProperty('--lc', LAYER_COLORS[layer.id] || '#a2b8aa');
      const dot = el('span', 'lp-dot');
      dot.setAttribute('aria-hidden', 'true');
      const label = el('span', 'lp-label', layer.label[langKey()] || layer.label.en || layer.id);
      const count = el('span', 'lp-count', String(layer.count));
      btn.appendChild(dot);
      btn.appendChild(label);
      btn.appendChild(count);
      const desc = layer.desc ? (layer.desc[langKey()] || layer.desc.en || '') : '';
      btn.title = desc;
      btn.addEventListener('click', () => {
        if (state.activeLayers.has(layer.id)) {
          state.activeLayers.delete(layer.id);
        } else {
          state.activeLayers.add(layer.id);
        }
        updateLayerPills();
        applyGraphState();
        renderAtlasDetail();
      });
      bar.appendChild(btn);
    });
  }

  function updateLayerPills() {
    $$('#layer-bar .layer-pill').forEach((btn) => {
      const id = btn.getAttribute('data-layer');
      btn.setAttribute('aria-pressed', state.activeLayers.has(id) ? 'true' : 'false');
    });
  }

  function renderSkillOptions() {
    const select = $('#skill-select');
    if (!select || !DATA) return;
    const current = state.selectedId || '';
    select.textContent = '';
    const placeholder = el('option', '', t('net.selectPlaceholder'));
    placeholder.value = '';
    select.appendChild(placeholder);

    FAMILY_ORDER.forEach((family) => {
      const list = DATA.nodes.filter((node) => node.family === family).sort((a, b) => a.id.localeCompare(b.id));
      if (!list.length) return;
      const group = document.createElement('optgroup');
      group.label = familyLabel(family) + ' (' + list.length + ')';
      list.forEach((node) => {
        const option = el('option', '', node.id);
        option.value = node.id;
        group.appendChild(option);
      });
      select.appendChild(group);
    });
    select.value = current;
  }

  function renderLegend() {
    const legend = $('#atlas-legend');
    if (!legend || !DATA) return;
    legend.textContent = '';
    FAMILY_ORDER.forEach((family) => {
      const count = DATA.nodes.filter((node) => node.family === family).length;
      if (!count) return;
      const item = el('span', 'legend-item');
      const dot = el('span', 'legend-dot');
      dot.style.background = FAMILY_COLORS[family] || '#a2b8aa';
      dot.setAttribute('aria-hidden', 'true');
      item.appendChild(dot);
      item.appendChild(document.createTextNode(familyLabel(family) + ' ' + count));
      legend.appendChild(item);
    });
    const isolated = DATA.summary && typeof DATA.summary.isolated === 'number'
      ? DATA.summary.isolated
      : DATA.nodes.filter((node) => !node.degree).length;
    const item = el('span', 'legend-item');
    const dot = el('span', 'legend-dot hollow');
    dot.setAttribute('aria-hidden', 'true');
    item.appendChild(dot);
    item.appendChild(document.createTextNode(t('net.isolated') + ' ' + isolated));
    legend.appendChild(item);
  }

  function rectOverlap(a, b) {
    const w = Math.min(a.r, b.r) - Math.max(a.l, b.l);
    const h = Math.min(a.b, b.b) - Math.max(a.t, b.t);
    return w > 0 && h > 0 ? w * h : 0;
  }

  function layoutAtlasLabels(focus, neighbors) {
    if (!DATA) return;
    const order = [];
    if (focus && atlas.nodeEls.has(focus)) order.push(focus);
    const rest = [];
    atlas.nodeEls.forEach((g, id) => {
      if (id === focus) return;
      if (focus && neighbors.has(id)) rest.push({ id: id, rank: 0 });
      else if (g.classList.contains('show-label')) rest.push({ id: id, rank: 1 });
    });
    rest.sort((a, b) => (
      a.rank - b.rank
      || (atlas.nodesById.get(b.id).degree || 0) - (atlas.nodesById.get(a.id).degree || 0)
    ));
    rest.forEach((item) => order.push(item.id));
    if (!order.length) return;

    const nodes = DATA.nodes.map((node) => ({
      id: node.id,
      x: node.x * 1000,
      y: (1 - node.y) * 1000,
      r: nodeRadius(node.degree || 0),
    }));
    const placed = [];
    const TOP = 18;
    const BOTTOM = 16;
    const PAD = 3.5;

    order.forEach((id) => {
      const g = atlas.nodeEls.get(id);
      const node = atlas.nodesById.get(id);
      if (!g || !node) return;
      const label = g.querySelector('.node-label');
      if (!label) return;
      const cx = node.x * 1000;
      const cy = (1 - node.y) * 1000;
      const r = nodeRadius(node.degree || 0);
      const width = id.length * 13.2 + 6;
      const pref = cx > 770 ? -1 : 1;
      const minL = 5;
      const maxR = 995;
      const candidates = [];
      [r + 11, r + 29, r + 52, r + 80, r + 112].forEach((dist, ti) => {
        [6, -17, 29, -39, 51, -60, 73, -82].forEach((dy, si) => {
          [pref, -pref].forEach((side, fi) => {
            const anchor = side < 0 ? 'end' : 'start';
            let dx = side * dist;
            let left = cx + dx + (anchor === 'end' ? -width : 0);
            let shift = 0;
            if (left < minL) shift = minL - left;
            else if (left + width > maxR) shift = maxR - (left + width);
            dx += shift;
            candidates.push({
              dx: dx,
              dy: dy,
              anchor: anchor,
              rank: ti * 16 + si * 2 + fi + (shift ? 10 : 0),
            });
          });
        });
      });
      let best = null;
      candidates.forEach((cand) => {
        const lx = cx + cand.dx;
        const ly = cy + cand.dy;
        const left = lx + (cand.anchor === 'end' ? -width : 0);
        const box = { l: left, r: left + width, t: ly - TOP, b: ly + BOTTOM };
        const padded = { l: box.l - PAD, r: box.r + PAD, t: box.t - PAD, b: box.b + PAD };
        let score = cand.rank * 1.2;
        const out = Math.max(0, 0 - padded.l) + Math.max(0, padded.r - 1000)
          + Math.max(0, 0 - padded.t) + Math.max(0, padded.b - 1000);
        if (out > 0) score += 1e7 + out * 1000;
        placed.forEach((p) => {
          const ov = rectOverlap(padded, p.box);
          if (ov > 0) score += 1e5 + ov * 5;
        });
        nodes.forEach((n) => {
          const nbox = { l: n.x - n.r - 1.5, r: n.x + n.r + 1.5, t: n.y - n.r - 1.5, b: n.y + n.r + 1.5 };
          const ov = rectOverlap(padded, nbox);
          if (!ov) return;
          const weight = n.id === focus ? 3.2 : n.id === id ? 2.4 : 1.2;
          score += 24 + ov * weight;
        });
        if (!best || score < best.score) best = { cand: cand, box: box, padded: padded, score: score };
      });
      const chosen = best.cand;
      label.setAttribute('x', chosen.dx.toFixed(2));
      label.setAttribute('y', chosen.dy.toFixed(2));
      label.setAttribute('text-anchor', chosen.anchor);
      placed.push({ id: id, box: best.padded });
    });
  }

  function applyGraphState() {
    if (!DATA) return;
    const empty = $('#atlas-empty');
    if (empty) empty.hidden = state.activeLayers.size !== 0;

    const focus = state.selectedId || state.hoverId;
    const neighbors = new Set();

    if (focus) {
      DATA.edges.forEach((edge) => {
        if (!state.activeLayers.has(edge.type)) return;
        if (edge.s === focus) neighbors.add(edge.t);
        else if (edge.t === focus) neighbors.add(edge.s);
      });
    }

    atlas.edges.forEach(({ el: line, data: edge }) => {
      const visible = state.activeLayers.has(edge.type);
      line.style.display = visible ? '' : 'none';
      line.classList.remove('is-lit', 'is-muted');
      if (!visible || !focus) return;
      const connected = edge.s === focus || edge.t === focus;
      line.classList.add(connected ? 'is-lit' : 'is-muted');
    });

    atlas.nodeEls.forEach((g, id) => {
      const isSelected = id === state.selectedId;
      const isHovered = id === state.hoverId;
      const isNeighbor = !!focus && id !== focus && neighbors.has(id);
      g.classList.toggle('is-selected', isSelected);
      g.classList.toggle('is-hovered', isHovered);
      g.classList.toggle('is-neighbor', isNeighbor);
      g.classList.toggle('is-muted', !!focus && id !== focus && !isNeighbor);
    });

    layoutAtlasLabels(focus, neighbors);
    updateAtlasStatus();
  }

  function updateAtlasStatus() {
    const status = $('#atlas-status');
    if (!status) return;
    if (!DATA) {
      status.textContent = '';
      return;
    }
    let shown = 0;
    DATA.edges.forEach((edge) => {
      if (state.activeLayers.has(edge.type)) shown += 1;
    });
    status.textContent = t('net.status')
      .replace('{edges}', String(shown))
      .replace('{total}', String(DATA.edges.length))
      .replace('{on}', String(state.activeLayers.size))
      .replace('{layers}', String(DATA.layers.length));
  }

  function selectSkill(id) {
    if (!DATA || !atlas.nodesById.has(id)) return;
    state.selectedId = id;
    const select = $('#skill-select');
    if (select) select.value = id;
    applyGraphState();
    renderAtlasDetail();
  }

  function addStat(container, key, value) {
    const cell = el('div', 'detail-stat');
    cell.appendChild(el('span', 'k', key));
    cell.appendChild(el('span', 'v', value));
    container.appendChild(cell);
  }

  function renderAtlasDetail() {
    const host = $('#atlas-detail');
    if (!host) return;
    host.textContent = '';
    const relHost = $('#atlas-relations');
    if (relHost) relHost.textContent = '';

    if (!DATA) {
      host.appendChild(el('p', 'detail-empty', t('map.error')));
      return;
    }

    const node = state.selectedId ? atlas.nodesById.get(state.selectedId) : null;
    if (!node) {
      host.appendChild(el('p', 'detail-kicker', t('detail.kicker')));
      host.appendChild(el('h4', 'detail-title', t('detail.emptyTitle')));
      host.appendChild(el('p', 'detail-empty', t('detail.emptyBody')));

      const picksLabel = el('p', 'detail-section-title quick-pick-title', t('detail.quickPick'));
      host.appendChild(picksLabel);
      const picks = el('div', 'quick-picks');
      QUICK_PICKS.forEach((id) => {
        if (!atlas.nodesById.has(id)) return;
        const btn = el('button', 'quick-pick', id);
        btn.type = 'button';
        btn.addEventListener('click', () => selectSkill(id));
        picks.appendChild(btn);
      });
      host.appendChild(picks);

      host.appendChild(el('p', 'detail-note', t('detail.note')));
      return;
    }

    host.appendChild(el('p', 'detail-kicker', t('detail.kickerSelected')));
    host.appendChild(el('h4', 'detail-title', node.id));

    const chips = el('div', 'detail-chips');
    const familyChip = el('span', 'chip');
    const famDot = el('span', 'dot');
    famDot.style.background = FAMILY_COLORS[node.family] || '#a2b8aa';
    familyChip.appendChild(famDot);
    familyChip.appendChild(document.createTextNode(familyLabel(node.family)));
    chips.appendChild(familyChip);
    chips.appendChild(el('span', 'chip' + (node.status === 'active' ? '' : ' accent'), statusLabel(node.status)));
    chips.appendChild(el('span', 'chip', roleLabel(node.role)));
    host.appendChild(chips);

    const stats = el('div', 'detail-stats');
    addStat(stats, t('detail.degree'), String(node.degree || 0));
    addStat(stats, t('detail.betweenness'), Number(node.betweenness || 0).toFixed(3));
    addStat(
      stats,
      t('detail.cost'),
      Number(node.cost || 0).toLocaleString(state.lang === 'zh' ? 'zh-CN' : 'en-US') + ' ' + t('detail.chars')
    );
    addStat(stats, t('detail.community'), '#' + node.community);
    addStat(stats, t('detail.runs'), String(node.runs || 0));
    addStat(stats, t('detail.gains'), String(node.gains || 0));
    addStat(stats, t('detail.regressions'), String(node.regressions || 0));
    addStat(stats, t('detail.contract'), node.complete ? t('detail.complete') : t('detail.incomplete'));
    host.appendChild(stats);

    if (node.parents && node.parents.length) {
      const parents = el('p', 'detail-parents');
      parents.appendChild(el('b', '', t('detail.parentsLabel') + ': '));
      parents.appendChild(document.createTextNode(node.parents.join(' + ')));
      host.appendChild(parents);
    }

    const edges = DATA.edges.filter((edge) => (
      state.activeLayers.has(edge.type) && (edge.s === node.id || edge.t === node.id)
    ));
    edges.sort((a, b) => EDGE_DETAIL_ORDER.indexOf(a.type) - EDGE_DETAIL_ORDER.indexOf(b.type));

    if (!relHost) return;
    relHost.appendChild(el('p', 'detail-section-title', t('detail.relations') + ' (' + edges.length + ')'));

    if (!edges.length) {
      relHost.appendChild(el('p', 'detail-empty-state', t('detail.noRelations')));
    } else {
      const list = el('ul', 'detail-edges');
      edges.forEach((edge) => {
        const item = el('li');
        const outgoing = edge.s === node.id;
        const otherId = outgoing ? edge.t : edge.s;
        let arrow = '·';
        if (edge.directed) arrow = outgoing ? '→' : '←';
        const dir = el('span', 'edir', arrow);
        dir.setAttribute('aria-hidden', 'true');

        const body = el('span');
        const btn = el('button', '', otherId);
        btn.type = 'button';
        btn.addEventListener('click', () => selectSkill(otherId));
        const metaText = layerLabel(edge.type) + ' · ' + evidenceLabel(edge.evidence) + ' · ' + edgeBasis(edge);
        const meta = el('span', 'emeta', metaText);
        body.appendChild(btn);
        body.appendChild(meta);
        item.appendChild(dir);
        item.appendChild(body);
        list.appendChild(item);
      });
      relHost.appendChild(list);
    }

    relHost.appendChild(el('p', 'detail-note', t('detail.note')));
  }

  /* ------------------------------------------------------------------------
     Dynamic rerender on language change
     ------------------------------------------------------------------------ */

  function updateMapTitles() {
    if (hero.canvas) syncHeroChrome();
    const atlasTitle = $('#atlas-svg-title');
    if (atlasTitle) atlasTitle.textContent = t('net.svgTitle');
  }

  function renderDynamic() {
    updateMapTitles();
    renderHeroReadout();
    if (!DATA) {
      const heroLoading = $('#hero-map [data-map-loading]');
      if (heroLoading) heroLoading.textContent = t('map.error');
      const atlasLoading = $('#atlas-graph [data-map-loading]');
      if (atlasLoading) atlasLoading.textContent = t('map.error');
      const detail = $('#atlas-detail');
      if (detail) {
        detail.textContent = '';
        detail.appendChild(el('p', 'detail-empty', t('map.error')));
      }
      const relations = $('#atlas-relations');
      if (relations) relations.textContent = '';
      return;
    }
    renderLayers();
    renderSkillOptions();
    renderLegend();
    applyGraphState();
    renderAtlasDetail();
    if (hero.canvas) {
      measureHeroChrome();
      drawHero();
    }
  }

  /* ------------------------------------------------------------------------
     Init
     ------------------------------------------------------------------------ */

  function init() {
    state.lang = detectLang();

    if (DATA) {
      DATA.nodes.forEach((node) => atlas.nodesById.set(node.id, node));
      DATA.layers.forEach((layer) => atlas.layersById.set(layer.id, layer));
    }

    applyTranslations();
    initHeader();
    initCopyButtons();
    initReveal();

    if (DATA) {
      buildHeroMap();
      buildAtlas();
    } else {
      const atlasDetail = $('#atlas-detail');
      if (atlasDetail) {
        atlasDetail.textContent = '';
        atlasDetail.appendChild(el('p', 'detail-empty', t('map.error')));
      }
      const select = $('#skill-select');
      if (select) select.disabled = true;
      const reset = $('#layer-reset');
      if (reset) reset.disabled = true;
    }

    renderDynamic();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
