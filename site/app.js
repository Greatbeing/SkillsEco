(() => {
  'use strict';

  const DATA = window.SKILLSECO_ECO || null;
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const STORAGE_KEY = 'skillseco-site-lang';
  const FAMILY_ORDER = ['core', 'writing-engines', 'ljg', 'remotion'];
  const FAMILY_COLORS = {
    core: '#6fb596',
    'writing-engines': '#d39b62',
    ljg: '#e5bf58',
    remotion: '#83b2ca',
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
  const HERO_PATH = ['verified-repair', 'tdd', 'fix_verification'];
  const QUICK_PICKS = ['verified-repair', 'luxun-writing', 'ljg-teach', 'remotion-create'];

  const I18N = {
    en: {
      'meta.title': 'SkillsEco - Every skill has a niche',
      'meta.desc': 'SkillsEco is a zero-dependency Python CLI that inventories your agent skills, selects what fits a task, and records what actually helped in an auditable ledger.',
      'meta.ogDesc': 'A fulfillment ledger and selection system for agent skills. Inventory the population, choose under budget, record what actually helped.',

      'nav.skip': 'Skip to content',
      'nav.primary': 'Primary',
      'nav.loop': 'The loop',
      'nav.map': 'Live map',
      'nav.evidence': 'Evidence',
      'nav.docs': 'Docs',
      'nav.githubAria': 'SkillsEco on GitHub',
      'nav.langToggleLabel': '中文',
      'nav.langToggleAria': 'Switch to Chinese',
      'nav.menuAria': 'Open navigation',
      'nav.menuClose': 'Close navigation',

      'copy.copyCmd': 'Copy command',
      'copy.copied': 'Copied',
      'copy.done': 'Copied to clipboard: ',
      'copy.failed': 'Copy failed. Select the command and copy it manually.',

      'hero.eyebrow': 'AI skill ecosystem management',
      'hero.h1a': 'Every skill',
      'hero.h1b1': 'has a ',
      'hero.h1b2': 'niche.',
      'hero.sub': 'SkillsEco inventories your agent skills, selects a composition that fits the task, and records what actually worked.',
      'hero.ctaPrimary': 'Install skillseco',
      'hero.ctaSecondary': 'Explore the real map',
      'hero.figTopLeft': 'A real skill population',
      'hero.figTopRight': 'Audit 2026-12-19',
      'hero.loading': 'Waking the map...',
      'hero.figNumbers': '90 skills / 345 relations / 7 layers',
      'hero.hint': 'Hover or tap a node to inspect it.',
      'hero.mapAria': 'Network map of 90 skills. The lineage path from tdd and fix_verification to verified-repair is highlighted in orange.',
      'hero.readoutLineage': 'bred from tdd + fix_verification',
      'hero.readoutStrong': 'lineage, strong evidence',

      'strip.aria': 'Audit numbers',
      'strip.1.label': 'skills in the first health audit',
      'strip.1.note': '60 active, 9 stopped, 1 meta',
      'strip.2.label': 'relations mapped across 90 skills',
      'strip.2.note': 'Network audit, 7 evidence layers',
      'strip.3.label': 'characters of active skill text',
      'strip.3.note': 'The bill if every skill goes into context at once',
      'strip.4.label': 'runtime dependencies',
      'strip.4.note': 'Python 3.10+, MIT licensed',
      'strip.foot': "From the project's own audits. A sample, not a benchmark.",

      'why.h2': 'A folder is not a system.',
      'why.p1': 'Installing skills is cheap. Knowing which ones still earn their context is not.',
      'why.p2': 'Every skill claims a niche. Some niches get crowded. Some skills quietly stop earning their keep.',
      'why.p3': 'SkillsEco treats your skill folders as a population: inventory it, select under a real budget, and put every outcome on the record.',
      'why.noteLabel': 'Why selection matters',
      'why.note': 'In a 2025 tool-selection study (RAG-MCP), retrieving a relevant subset scored 43.13% accuracy versus 13.62% when all tool descriptions were stuffed into context.',
      'why.noteSource': 'Source: arXiv:2505.03275',
      'why.imageAlt': 'Pressed ferns and fine roots on pale paper, crossed by a single vermilion thread.',
      'why.caption': 'A niche is a claim. Evidence is what occupies it.',

      'loop.h2a': 'From ‘I think this helps’',
      'loop.h2b': 'to ‘the ledger says it did.’',
      'loop.intro': 'Seven CLI commands. One evidence chain. Every policy change waits for a human.',
      'loop.s1.title': 'Inventory the population',
      'loop.s1.body': 'Walk every skill root, read each SKILL.md, measure real activation cost, and flag missing contracts, duplicates and crowded niches.',
      'loop.s1.f1': '70 skills, 0 duplicates in the first audit',
      'loop.s1.f2': 'Cost is full SKILL.md length, not just metadata',
      'loop.s2.title': 'Choose under pressure',
      'loop.s2.body': 'Rank candidates by task relevance within a context budget, reserve an exploration quota, and persist the selection as a run_id.',
      'loop.s2.f1': 'Budget is enforced in characters of real skill text',
      'loop.s2.f2': 'Embeddings optional; TF-IDF fallback is labelled degraded',
      'loop.s3.title': 'Put the outcome on the record',
      'loop.s3.body': 'Link what actually ran to the recommendation. Unknown, mismatched or duplicate run_ids are rejected. Outcomes are recorded by you or a host, never auto-captured.',
      'loop.s3.f1': 'Append-only JSONL ledger with a run_id evidence chain',
      'loop.s3.f2': 'No baseline means a linked success stays neutral',
      'loop.s4.title': 'Let evidence argue',
      'loop.s4.body': 'Read gains and regressions side by side. Promote, demote and retire stay proposals behind an approval gate, with cold-start protection under three runs.',
      'loop.s4.f1': 'Nothing is applied automatically',
      'loop.s4.f2': 'Q/T/C/L/R stay a vector, never blended into one score',
      'loop.alsoLabel': 'Also in the kit',
      'loop.network.body': 'Map seven relation layers, including sequence and lineage.',
      'loop.breed.body': 'Scaffold offspring from pairs with ledger-earned gain evidence.',
      'loop.quarantine.body': 'A lane inside policy: self-generated skills stay in exploration until they graduate.',
      'loop.proofSummary': 'Real policy output (3-skill demo, trimmed)',
      'loop.proofCaption': 'From the README. The approval gate is part of the output.',

      'net.h2a': 'See the ecosystem,',
      'net.h2b': 'including its gaps.',
      'net.intro': 'A real 90-skill audit, rendered from the JSON the CLI emits. Switch relation layers, pick a skill, and read what each edge is based on.',
      'net.point1Title': '26 skills are unlinked.',
      'net.point1Body': 'No recorded relation yet. That is a finding worth seeing, not a rendering bug.',
      'net.point2Title': '200 edges are competition.',
      'net.point2Body': 'Substitute edges dominate the count, so they are off by default. Turn them on to see role overlap.',
      'net.point3Title': 'Niche edges are a lexical proxy.',
      'net.point3Body': 'This run used TF-IDF fallback. Every weak signal is labelled, not dressed up as fact.',
      'net.jsonLink': 'Raw audit JSON',
      'net.reportLink': 'Generated network report',
      'net.panelTitle': 'Skill population explorer',
      'net.panelMeta': '90 nodes / 345 edges / audit 2026-12-19',
      'net.reset': 'Reset layers',
      'net.loading': 'Loading the real audit map...',
      'net.empty': 'No relation layers are on. Turn on a layer above to see edges.',
      'net.selectLabel': 'Jump to a skill',
      'net.selectPlaceholder': 'Choose a skill...',
      'net.layersLabel': 'Relation layers',
      'net.legendLabel': 'Skill families',
      'net.isolated': 'Unlinked',
      'net.status': '{edges} of {total} edges shown / {on} of {layers} layers on',
      'net.svgTitle': 'Skill population map: 90 nodes and 345 edges across seven relation layers.',
      'map.error': 'The audit data could not be loaded. Read the source report instead.',

      'family.core': 'Core',
      'family.writing-engines': 'Writing engines',
      'family.ljg': 'LJG',
      'family.remotion': 'Remotion',
      'status.active': 'Active',
      'status.stopped': 'Stopped',
      'status.meta': 'Meta',
      'role.write': 'write',
      'role.build': 'build',
      'role.frame': 'frame',
      'role.research': 'research',
      'role.verify': 'verify',
      'role.gate': 'gate',
      'role.analyze': 'analyze',
      'role.diagnose': 'diagnose',
      'role.visual': 'visual',
      'role.other': 'other',
      'evidence.strong': 'strong evidence',
      'evidence.medium': 'medium evidence',
      'evidence.weak': 'weak evidence',
      'chain.思考': 'thinking',
      'chain.阅读': 'reading',
      'chain.教学': 'teaching',
      'chain.表达': 'expression',
      'chain.商业': 'business',

      'detail.kicker': 'Read the map',
      'detail.kickerSelected': 'Selected skill',
      'detail.aside': 'Skill details',
      'detail.emptyTitle': 'Pick a skill to inspect.',
      'detail.emptyBody': 'Choose a node on the map or jump from the menu. Every relation shows its basis, so you can see what is measured and what is only declared.',
      'detail.quickPick': 'Start with',
      'detail.note': 'Weak and inferred signals are labelled. The map is a reading aid, not a verdict.',
      'detail.degree': 'Degree',
      'detail.betweenness': 'Betweenness',
      'detail.cost': 'Activation cost',
      'detail.chars': 'chars',
      'detail.community': 'Community',
      'detail.runs': 'Ledger runs',
      'detail.gains': 'Gains',
      'detail.regressions': 'Regressions',
      'detail.contract': 'Contract',
      'detail.complete': 'Complete',
      'detail.incomplete': 'Incomplete',
      'detail.parentsLabel': 'Parents',
      'detail.relations': 'Direct relations',
      'detail.noRelations': 'No relation in the enabled layers connects to this skill.',

      'ev.h2a': 'We kept the',
      'ev.h2b': 'results that',
      'ev.h2c': 'said no.',
      'ev.posterAlt': 'Pale mycelium threads branching over dark forest-green bark, with a single vermilion filament.',
      'ev.posterCaption': 'Illustration for the ecological metaphor. Evidence still has to come from the ledger.',
      'ev.intro': "A project about evidence should show its own failures. These results from the author's early experiments changed the roadmap.",
      'ev.row1.tag': 'Falsified',
      'ev.row1.title': 'Contract processing did not pay.',
      'ev.row1.body': 'Processing skills into contract assets scored below plain progressive disclosure, with a heavier review burden. That line was stopped.',
      'ev.row2.tag': 'Falsified, then repaired',
      'ev.row2.title': 'Unconditional ledger credit hurt.',
      'ev.row2.body': 'Seed credit reinforced itself. After discounting, expiry and real records, a 10-task retest turned positive (+0.500). Contextual credit still lost to simple global credit (-0.075), so the simple version stays.',
      'ev.row3.tag': 'Synthetic test',
      'ev.row3.title': 'Quarantine stopped the flood.',
      'ev.row3.body': '60 wide-trigger self-generated skills hijacked 3 of 10 tasks without quarantine and 0 of 10 with it. Synthetic evidence only; no general effect size is claimed.',
      'ev.foot': 'Historical experiments, reported by the author; not third-party benchmarks. Some raw data and scripts are not in this repository. Not claimed: memory population, in-host sensors, automatic policy application, or proven self-evolution.',
      'ev.link': 'Read the evidence in the README',

      'start.h2a': 'Give your skills',
      'start.h2b': 'a performance review.',
      'start.p': 'One install. One scan. Then the ledger starts telling you what actually helped.',
      'start.linkPyPI': 'PyPI package',
      'start.linkGitHub': 'GitHub source',
      'start.linkSkills': 'skills.sh listing',
      'start.linkDocs': 'Documentation',
      'start.cardTitle': 'Copy and run',
      'start.c1': 'Install from PyPI',
      'start.c2': 'First health check',
      'start.c3': 'One-shot, no install',
      'start.c4': 'Give your agent the wrapper skill',
      'start.cardFoot': 'Python 3.10+ / zero runtime dependencies / MIT',

      'foot.tagline': 'Skills should self-organize, continuously evolve, and emerge. Like an ecosystem.',
      'foot.blurb': 'A fulfillment ledger and selection system for agent skills. Zero runtime dependencies, built in the open.',
      'foot.product': 'Product',
      'foot.releases': 'Releases',
      'foot.issues': 'Issues',
      'foot.docs': 'Docs',
      'foot.architecture': 'Architecture',
      'foot.evolution': 'Evolution',
      'foot.reports': 'Experiment reports',
      'foot.elsewhere': 'Elsewhere',
      'foot.author': 'Author on GitHub',
      'foot.bottom': 'MIT licensed. Built in the open.',
      'foot.productNav': 'Product links',
      'foot.docsNav': 'Documentation links',
      'foot.elsewhereNav': 'Elsewhere links',
    },

    zh: {
      'meta.title': 'SkillsEco - 每种技能都有生态位',
      'meta.desc': 'SkillsEco 是一个零运行时依赖的 Python 命令行工具：盘点 Agent 技能，在上下文预算内完成选择，并把真正有效的技能记入可审计账本。',
      'meta.ogDesc': '面向 Agent 技能的履约账本与选择系统。盘点种群、在预算内选择、记录真正起作用的技能。',

      'nav.skip': '跳到正文',
      'nav.primary': '主导航',
      'nav.loop': '工作闭环',
      'nav.map': '真实图谱',
      'nav.evidence': '证据与负结果',
      'nav.docs': '文档',
      'nav.githubAria': '在 GitHub 查看 SkillsEco',
      'nav.langToggleLabel': 'EN',
      'nav.langToggleAria': '切换到英文',
      'nav.menuAria': '打开导航',
      'nav.menuClose': '关闭导航',

      'copy.copyCmd': '复制命令',
      'copy.copied': '已复制',
      'copy.done': '已复制到剪贴板：',
      'copy.failed': '复制失败，请手动选中命令复制。',

      'hero.eyebrow': 'Agent 技能生态管理',
      'hero.h1a': '每种技能',
      'hero.h1b1': '都有',
      'hero.h1b2': '生态位。',
      'hero.sub': 'SkillsEco 盘点你的 Agent 技能，在预算内选出一组适合当前任务的组合，并把真正起作用的技能记入账本。',
      'hero.ctaPrimary': '安装 skillseco',
      'hero.ctaSecondary': '查看真实关系图谱',
      'hero.figTopLeft': '一个真实的技能种群',
      'hero.figTopRight': '审计 2026-12-19',
      'hero.loading': '正在载入图谱...',
      'hero.figNumbers': '90 个技能 / 345 条关系 / 7 个关系层',
      'hero.hint': '悬停或点按节点查看详情。',
      'hero.mapAria': '90 个技能的关系网络图。tdd 与 fix_verification 指向 verified-repair 的血统路径以橙色高亮。',
      'hero.readoutLineage': '由 tdd + fix_verification 繁殖而来',
      'hero.readoutStrong': '血统关系，强证据',

      'strip.aria': '审计数据',
      'strip.1.label': '首次生态体检覆盖的技能',
      'strip.1.note': '60 启用 · 9 停用 · 1 元技能',
      'strip.2.label': '覆盖 90 个技能的关系记录',
      'strip.2.note': '关系网络审计 · 7 个证据层',
      'strip.3.label': '启用技能正文的总字符数',
      'strip.3.note': '所有启用技能一次塞入上下文的成本',
      'strip.4.label': '运行时依赖',
      'strip.4.note': 'Python 3.10+ · MIT 许可',
      'strip.foot': '数据来自项目自身的审计，是一个样本，不是基准测试。',

      'why.h2': '一个文件夹，不是一套系统。',
      'why.p1': '安装技能很便宜。知道哪些技能还配得上占用的上下文，才贵。',
      'why.p2': '每个技能都在认领一个生态位。有的生态位越来越挤，有的技能则悄悄不再产生收益。',
      'why.p3': 'SkillsEco 把你的技能文件夹当作一个种群：先盘点，再在真实的预算约束下选择，最后把每次结果记入账本。',
      'why.noteLabel': '为什么选择值得做',
      'why.note': '在 2025 年的一项工具选择研究（RAG-MCP）中，只检索相关工具子集时准确率为 43.13%，而把所有工具描述塞进上下文时只有 13.62%。',
      'why.noteSource': '来源：arXiv:2505.03275',
      'why.imageAlt': '浅色纸面上压着蕨叶与细根，一根朱红色线穿过其间。',
      'why.caption': '生态位是一种声称，证据才决定谁真正占得住它。',

      'loop.h2a': '从“我觉得这有用”',
      'loop.h2b': '到“账本说它确实有用”。',
      'loop.intro': '七个命令行入口，一条证据链；每一次策略变更，都要等人类点头。',
      'loop.s1.title': '盘点技能种群',
      'loop.s1.body': '遍历每个技能根目录，读取每份 SKILL.md，计量真实激活成本，标记缺失的契约、重复项与拥挤的生态位。',
      'loop.s1.f1': '首次体检：70 个技能，0 个重复',
      'loop.s1.f2': '成本按 SKILL.md 全文字符计，而不只是元数据',
      'loop.s2.title': '在预算压力下做选择',
      'loop.s2.body': '在上下文预算内按任务相关性给候选排序，预留探索配额，并把这次选择固化为 run_id。',
      'loop.s2.f1': '预算按真实技能正文字符数强制执行',
      'loop.s2.f2': '嵌入模型可选；TF-IDF 回退会被明确标为降级',
      'loop.s3.title': '把结果写进账本',
      'loop.s3.body': '把实际运行的技能关联回推荐结果。未知、不匹配或重复的 run_id 会被拒绝。结果由你或宿主记录，系统不会自动捕获。',
      'loop.s3.f1': '只追加的 JSONL 账本，带 run_id 证据链',
      'loop.s3.f2': '没有基线时，已关联的成功也只记为中性',
      'loop.s4.title': '让证据自己辩论',
      'loop.s4.body': '把增益与回退放在一起读。晋升、降级、退役都只是提案，必须经过审批门；运行不足三次的技能受冷启动保护。',
      'loop.s4.f1': '没有任何变更会自动生效',
      'loop.s4.f2': 'Q/T/C/L/R 保持向量，绝不混合成单一分数',
      'loop.alsoLabel': '工具箱里还有',
      'loop.network.body': '映射七类关系层，包括链序与血统。',
      'loop.breed.body': '从账本中确有增益证据的技能对里，搭建子代脚手架。',
      'loop.quarantine.body': 'policy 输出里的隔离通道：自生成技能先待在探索区，直到达标毕业。',
      'loop.proofSummary': '真实策略输出（3 技能演示，已截断）',
      'loop.proofCaption': '摘自 README。审批门本身就是输出的一部分。',

      'net.h2a': '看见整个生态，',
      'net.h2b': '也看见它的缺口。',
      'net.intro': '这是一次真实的 90 技能审计，直接用 CLI 输出的 JSON 渲染。切换关系层、点选技能，查看每条边究竟基于什么。',
      'net.point1Title': '26 个技能没有连上任何关系。',
      'net.point1Body': '目前没有记录到关系。这是值得被看见的审计发现，不是渲染错误。',
      'net.point2Title': '200 条边是角色竞争。',
      'net.point2Body': '替代关系在数量上占主导，所以默认关闭。打开它，就能看到同角色重叠。',
      'net.point3Title': '生态位边来自词面代理。',
      'net.point3Body': '本次运行使用了 TF-IDF 回退。每个弱信号都被如实标注，不会包装成事实。',
      'net.jsonLink': '原始审计 JSON',
      'net.reportLink': '生成的关系网络报告',
      'net.panelTitle': '技能种群探索器',
      'net.panelMeta': '90 个节点 / 345 条边 / 审计 2026-12-19',
      'net.reset': '重置关系层',
      'net.loading': '正在载入真实审计图谱...',
      'net.empty': '当前没有开启任何关系层。在上方打开一层即可查看连线。',
      'net.selectLabel': '跳转到技能',
      'net.selectPlaceholder': '选择一个技能...',
      'net.layersLabel': '关系层',
      'net.legendLabel': '技能家族',
      'net.isolated': '未连线',
      'net.status': '显示 {edges} / {total} 条边 / 已开启 {on} / {layers} 个关系层',
      'net.svgTitle': '技能种群图谱：90 个节点、345 条边，覆盖七个关系层。',
      'map.error': '审计数据加载失败。请直接阅读源报告。',

      'family.core': '核心',
      'family.writing-engines': '写作引擎',
      'family.ljg': 'LJG',
      'family.remotion': 'Remotion',
      'status.active': '启用',
      'status.stopped': '停用',
      'status.meta': '元技能',
      'role.write': '写作',
      'role.build': '构建',
      'role.frame': '框架',
      'role.research': '研究',
      'role.verify': '验证',
      'role.gate': '门禁',
      'role.analyze': '分析',
      'role.diagnose': '诊断',
      'role.visual': '视觉',
      'role.other': '其他',
      'evidence.strong': '强证据',
      'evidence.medium': '中等证据',
      'evidence.weak': '弱证据',
      'chain.思考': '思考',
      'chain.阅读': '阅读',
      'chain.教学': '教学',
      'chain.表达': '表达',
      'chain.商业': '商业',

      'detail.kicker': '读图',
      'detail.kickerSelected': '已选技能',
      'detail.aside': '技能详情',
      'detail.emptyTitle': '选一个技能查看。',
      'detail.emptyBody': '在图上点一个节点，或从菜单跳转。每条关系都会说明依据，让你分清哪些经过测量、哪些只是作者声明。',
      'detail.quickPick': '从这里开始',
      'detail.note': '弱信号与推断关系均已标注。图谱是阅读辅助，不是判决。',
      'detail.degree': '直接关系',
      'detail.betweenness': '介数中心性',
      'detail.cost': '激活成本',
      'detail.chars': '字符',
      'detail.community': '社区',
      'detail.runs': '账本运行',
      'detail.gains': '增益',
      'detail.regressions': '回退',
      'detail.contract': '契约',
      'detail.complete': '完整',
      'detail.incomplete': '缺失',
      'detail.parentsLabel': '亲本',
      'detail.relations': '直接关系',
      'detail.noRelations': '当前开启的关系层里，没有与该技能相连的边。',

      'ev.h2a': '我们保留了',
      'ev.h2b': '那些说',
      'ev.h2c': '“不”的结果。',
      'ev.posterAlt': '浅色菌丝在深绿树皮上分叉蔓延，其中一根是朱红色。',
      'ev.posterCaption': '生态隐喻的配图。证据仍然只能来自账本。',
      'ev.intro': '一个讲证据的项目，应该敢展示自己的失败。作者早期实验里的这些结果，直接改变了路线图。',
      'ev.row1.tag': '已被证伪',
      'ev.row1.title': '契约化加工没有带来回报。',
      'ev.row1.body': '把技能加工成契约资产后，得分反而低于朴素渐进披露，审核负担也更重。这条路线已停止。',
      'ev.row2.tag': '先被证伪，再被修正',
      'ev.row2.title': '无条件账本信用反而有害。',
      'ev.row2.body': '初始种子信用会自我强化。加入折扣、过期和真实记录后，10 任务复测转为正增益（+0.500）。语境信用仍然输给简单的全局信用（-0.075），所以保留简单版本。',
      'ev.row3.tag': '合成实验',
      'ev.row3.title': '隔离区拦住了洪水。',
      'ev.row3.body': '60 个宽触发条件的自生成技能，在没有隔离区时劫持了 10 个任务中的 3 个；开启隔离区后为 0 个。仅为合成证据，不主张普遍效应量。',
      'ev.foot': '以上为作者报告的历史实验，不是第三方基准。部分原始数据与脚本不在本仓库中。以下能力不在宣称范围内：记忆种群、宿主内传感器、策略自动生效、已被证实的自进化。',
      'ev.link': '在 README 阅读完整证据',

      'start.h2a': '给你的技能',
      'start.h2b': '做一次绩效复盘。',
      'start.p': '一次安装，一次扫描，然后让账本告诉你，究竟哪些技能真的帮上了忙。',
      'start.linkPyPI': 'PyPI 包',
      'start.linkGitHub': 'GitHub 源码',
      'start.linkSkills': 'skills.sh 收录页',
      'start.linkDocs': '项目文档',
      'start.cardTitle': '复制即用',
      'start.c1': '从 PyPI 安装',
      'start.c2': '首次生态体检',
      'start.c3': '免安装，一次运行',
      'start.c4': '给 Agent 安装包装技能',
      'start.cardFoot': 'Python 3.10+ / 零运行时依赖 / MIT',

      'foot.tagline': '技能应当自组织、持续演化并涌现。就像生态系统一样。',
      'foot.blurb': '面向 Agent 技能的履约账本与选择系统。零运行时依赖，公开构建。',
      'foot.product': '产品',
      'foot.releases': '版本发布',
      'foot.issues': '问题反馈',
      'foot.docs': '文档',
      'foot.architecture': '架构说明',
      'foot.evolution': '演化设计',
      'foot.reports': '实验报告',
      'foot.elsewhere': '其他入口',
      'foot.author': '作者 GitHub',
      'foot.bottom': 'MIT 许可，公开构建。',
      'foot.productNav': '产品链接',
      'foot.docsNav': '文档链接',
      'foot.elsewhereNav': '其他链接',
    },
  };

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const docEl = document.documentElement;

  const state = {
    lang: 'en',
    heroFocus: 'verified-repair',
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
    nodeEls: new Map(),
    edges: [],
    svg: null,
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
     Hero map
     ------------------------------------------------------------------------ */

  const HERO_PINNED_LABELS = {
    'verified-repair': { dx: -13.3, dy: -34, anchor: 'end' },
    'tdd': { dx: 19.5, dy: 28, anchor: 'start' },
    'fix_verification': { dx: -23, dy: 36, anchor: 'end' },
  };

  function nodeRadius(degree) {
    return degree > 0 ? 8 + Math.sqrt(degree) * 3.15 : 7.5;
  }

  function buildHeroMap() {
    const host = $('#hero-map');
    if (!host) return;
    const loading = host.querySelector('[data-map-loading]');
    if (!DATA) {
      if (loading) loading.textContent = t('map.error');
      return;
    }

    const W = 1000;
    const H = 1000;
    const byId = atlas.nodesById;

    const svg = svgEl('svg', {
      viewBox: '0 0 ' + W + ' ' + H,
      class: 'hero-map-svg',
      role: 'img',
      'aria-labelledby': 'hero-map-title',
    });
    const title = svgEl('title', { id: 'hero-map-title' });
    title.textContent = t('hero.mapAria');
    svg.appendChild(title);

    const edgesLayer = svgEl('g', { class: 'h-edges' });
    const nodesLayer = svgEl('g', { class: 'h-nodes' });
    svg.appendChild(edgesLayer);
    svg.appendChild(nodesLayer);

    const edgeObjects = DATA.edges.filter((edge) => edge.type !== 'substitute');
    const orderIndex = (type) => {
      const i = EDGE_ORDER.indexOf(type);
      return i === -1 ? 99 : i;
    };
    const sortedEdges = edgeObjects.slice().sort((a, b) => {
      const pa = a.type === 'lineage' ? 1 : 0;
      const pb = b.type === 'lineage' ? 1 : 0;
      if (pa !== pb) return pa - pb;
      return orderIndex(a.type) - orderIndex(b.type);
    });

    sortedEdges.forEach((edge) => {
      const s = byId.get(edge.s);
      const tNode = byId.get(edge.t);
      if (!s || !tNode) return;
      const line = svgEl('line', {
        x1: (s.x * W).toFixed(2),
        y1: ((1 - s.y) * H).toFixed(2),
        x2: (tNode.x * W).toFixed(2),
        y2: ((1 - tNode.y) * H).toFixed(2),
        class: 'h-edge' + (edge.type === 'lineage' ? ' is-path' : ''),
        'data-type': edge.type,
      });
      edgesLayer.appendChild(line);
      hero.edges.push({ el: line, s: edge.s, t: edge.t, type: edge.type, directed: edge.directed });
    });

    const sortedNodes = DATA.nodes.slice().sort((a, b) => {
      const pa = HERO_PATH.indexOf(a.id) !== -1 ? 1 : 0;
      const pb = HERO_PATH.indexOf(b.id) !== -1 ? 1 : 0;
      if (pa !== pb) return pa - pb;
      return (a.degree || 0) - (b.degree || 0);
    });

    sortedNodes.forEach((node) => {
      const x = node.x * W;
      const y = (1 - node.y) * H;
      const deg = node.degree || 0;
      const r = nodeRadius(deg);
      const isPath = HERO_PATH.indexOf(node.id) !== -1;
      const g = svgEl('g', {
        class: 'h-node' + (isPath ? ' is-path-node' : ''),
        'data-id': node.id,
        'data-family': node.family,
        'data-isolate': deg === 0 ? 'true' : 'false',
        transform: 'translate(' + x.toFixed(2) + ' ' + y.toFixed(2) + ')',
      });

      const halo = svgEl('circle', { class: 'h-halo', r: (r + 8).toFixed(2), cx: 0, cy: 0 });
      const dot = svgEl('circle', { class: 'h-dot', r: r.toFixed(2), cx: 0, cy: 0 });
      const text = svgEl('text', { class: 'h-label' });

      const pinned = HERO_PINNED_LABELS[node.id];
      let dx;
      let dy;
      let anchor;
      if (pinned) {
        dx = pinned.dx;
        dy = pinned.dy;
        anchor = pinned.anchor;
        g.classList.add('is-pinned');
      } else {
        anchor = x > 805 ? 'end' : 'start';
        dx = anchor === 'end' ? -(r + 7) : r + 7;
        dy = 7;
      }
      text.setAttribute('x', dx.toFixed(2));
      text.setAttribute('y', dy.toFixed(2));
      text.setAttribute('text-anchor', anchor);
      text.textContent = node.id;

      g.appendChild(halo);
      g.appendChild(dot);
      g.appendChild(text);
      nodesLayer.appendChild(g);
      hero.nodeEls.set(node.id, g);

      g.addEventListener('pointerenter', (event) => {
        if (event.pointerType === 'touch') return;
        setHeroFocus(node.id, false);
      });
      g.addEventListener('pointerleave', (event) => {
        if (event.pointerType === 'touch') return;
        setHeroFocus('verified-repair', true);
      });
      g.addEventListener('click', () => {
        setHeroFocus(node.id, false);
      });
    });

    hero.nodesById = byId;
    hero.svg = svg;
    svg.classList.toggle('is-default', !!state.heroDefault);
    if (loading) loading.remove();
    host.appendChild(svg);
  }

  function setHeroFocus(id, isDefault) {
    if (!DATA || !hero.svg || !hero.nodesById.has(id)) return;
    state.heroFocus = id;
    state.heroDefault = !!isDefault;
    hero.svg.classList.toggle('is-default', !!isDefault);
    hero.svg.classList.toggle('has-focus', !isDefault);

    const neighbors = new Set([id]);
    const edgeState = hero.edges.map((edge) => {
      const connected = edge.s === id || edge.t === id;
      if (connected) {
        if (edge.s !== id) neighbors.add(edge.s);
        if (edge.t !== id) neighbors.add(edge.t);
      }
      return { edge, connected };
    });

    edgeState.forEach(({ edge, connected }) => {
      edge.el.classList.toggle('is-lit', connected);
      edge.el.classList.toggle('is-muted', !connected);
    });

    hero.nodeEls.forEach((g, nodeId) => {
      const lit = neighbors.has(nodeId);
      g.classList.toggle('is-lit', lit);
      g.classList.toggle('is-muted', !lit);
    });

    renderHeroReadout();
  }

  function renderHeroReadout() {
    const host = $('#hero-readout');
    if (!host || !DATA) return;
    host.textContent = '';
    const id = state.heroFocus || 'verified-repair';
    const node = hero.nodesById.get(id) || atlas.nodesById.get(id);
    if (!node) return;

    const parts = [];
    parts.push({ text: node.id, cls: 'ro-name' });

    if (id === 'verified-repair' && state.heroDefault) {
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
        return '账本共现 ' + runs + ' 次：增益 ' + gains + ' / 回退 ' + regressions + ' / 中性 ' + neutrals + '，含种子 ' + seeds + '。';
      }
      return 'Ledger co-occurrence: ' + runs + ' ' + plural(runs, 'run') + ', ' +
        gains + ' ' + plural(gains, 'gain') + ', ' +
        regressions + ' ' + plural(regressions, 'regression') + ', ' +
        neutrals + ' neutral, ' + seeds + ' ' + plural(seeds, 'seed') + '. Sparse, not causal.';
    }

    if (edge.type === 'niche') {
      const sim = Number(d.similarity);
      const simText = Number.isFinite(sim) ? sim.toFixed(3) : 'n/a';
      if (zh) {
        return '触发描述相似度 ' + simText + '，来自 TF-IDF 词面代理' + (d.overlap ? '，标记为重叠' : '') + '。';
      }
      return 'Trigger-description similarity ' + simText + ' via TF-IDF lexical proxy' +
        (d.overlap ? ', flagged as overlap' : '') + '.';
    }

    if (edge.type === 'substitute') {
      const role = d.role || 'other';
      const sim = Number(d.similarity);
      const simText = Number.isFinite(sim) ? sim.toFixed(3) : 'n/a';
      if (zh) {
        const note = role === 'write' ? '由选择器强制判定' : '角色由名称推断';
        return '同角色 ' + role + '（' + note + '），相似度 ' + simText + '。';
      }
      const note = role === 'write' ? 'enforced by selector' : 'role inferred from name';
      return 'Same role "' + role + '" (' + note + '), similarity ' + simText + '.';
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
      return zh
        ? '由互补边派生的跨家族、跨角色捷径，不增加新的连通性。'
        : 'Derived shortcut across families and roles, sourced from a complement edge. Adds no new connectivity.';
    }

    if (edge.type === 'lineage') {
      return zh
        ? '亲本组合经账本证据达标后繁殖为子代；子代正文由作者重组。'
        : 'Bred from two parents after ledger evidence qualified the pair; body recombined by the author.';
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

    edgeList.forEach((edge) => {
      const s = atlas.nodesById.get(edge.s);
      const tNode = atlas.nodesById.get(edge.t);
      if (!s || !tNode) return;
      const line = svgEl('line', {
        x1: (s.x * W).toFixed(2),
        y1: ((1 - s.y) * H).toFixed(2),
        x2: (tNode.x * W).toFixed(2),
        y2: ((1 - tNode.y) * H).toFixed(2),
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

    const nodesSorted = DATA.nodes.slice().sort((a, b) => (a.degree || 0) - (b.degree || 0));
    nodesSorted.forEach((node) => {
      const x = node.x * W;
      const y = (1 - node.y) * H;
      const deg = node.degree || 0;
      const r = nodeRadius(deg);
      const hitR = Math.max(r + 11, 22);
      const g = svgEl('g', {
        class: 'a-node' + (deg >= 10 ? ' show-label' : ''),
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
    const heroTitle = $('#hero-map svg title');
    if (heroTitle) heroTitle.textContent = t('hero.mapAria');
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

    if (DATA && hero.svg) {
      setHeroFocus('verified-repair', true);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
