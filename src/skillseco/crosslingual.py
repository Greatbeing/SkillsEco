"""Cross-lingual lexical repair for the TF-IDF fallback (Exp 004).

Diagnosis (docs/EXPERIMENT_004.md): in a mixed Chinese/English
population, TF-IDF feature spaces are disjoint across languages, so a
Chinese skill scores exactly 0 for an English task; English function
words are rare in such a corpus, so IDF promotes grammar (`with`,
`for`, `from`) into the strongest signal and any English skill wins;
hyphenated names (`acheng-writing`) never yield `writing`, and there
is no stemming (`write` != `writing`).

This module is the candidate repair, measured before it is wired into
the selector: stopword removal, hyphen/underscore splitting, light
suffix stemming, and query expansion through a small frozen zh<->en
concept dictionary of generic skill-domain vocabulary. Deterministic,
offline, no model. It does not translate; it only bridges the
vocabulary a skill population actually uses to describe itself.
"""
from __future__ import annotations

import re
from collections import Counter

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "for", "with", "in",
    "on", "your", "you", "this", "that", "how", "what", "when",
    "use", "using", "used", "whenever", "before", "after", "into",
    "from", "by", "at", "as", "is", "are", "be", "will", "can",
    "should", "must", "any", "all", "each", "other", "than", "then",
    "such", "only", "also", "more", "most", "about", "over", "under",
    "between", "through", "per", "via", "if", "it", "its", "their",
    "they", "them", "we", "our", "i", "me", "my", "do", "does",
    "not", "no", "yes", "one", "two", "first", "new", "want",
    "need", "help", "please", "make", "get", "like", "just",
}


_WRAPPER_RE = re.compile(
    r"^\s*(?:please\s+)?help\s+me\s+with\s+the\s+following\s*[:：]\s*",
    re.I)


def strip_prompt_wrapper(text: str) -> str:
    """Remove a leading conversational prompt wrapper such as
    'Help me with the following: ...'. Generic instruction framing is not
    task content and must not dominate lexical matching."""
    return _WRAPPER_RE.sub("", text, count=1).strip() or text


def stem(word: str) -> str:
    """Light suffix stemming: write/writing/writes -> writ,
    debugging -> debug, creating -> creat. Not Porter; just enough
    that task verbs meet description verbs."""
    w = word
    if len(w) <= 3:
        return w
    stripped = False
    if w.endswith("ing") and len(w) > 5:
        w, stripped = w[:-3], True
    elif w.endswith("ed") and len(w) > 4:
        w, stripped = w[:-2], True
    elif w.endswith("es") and len(w) > 4:
        w = w[:-2]
    elif w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    if stripped and len(w) >= 2 and w[-1] == w[-2] and w[-1] not in "aeiou":
        w = w[:-1]
    if w.endswith("e") and len(w) > 3:
        w = w[:-1]
    return w


def content_features(text: str) -> list:
    """Stopword-filtered features (no all-stopword fallback)."""
    text = text.lower().replace("-", " ").replace("_", " ")
    words = [stem(w) for w in re.findall(r"[a-z][a-z0-9]{2,}", text)
             if w not in STOPWORDS]
    han = re.findall(r"[\u4e00-\u9fff]", text)
    bigrams = ["".join(han[i:i + 2]) for i in range(len(han) - 1)]
    return words + bigrams


def features(text: str) -> list:
    """Hygiene features: split hyphen/underscore, drop stopwords,
    stem English tokens, CJK bigrams as before."""
    out = content_features(text)
    if out:
        return out
    # All-stopword text (e.g. a literal heading like "When not to"): keep
    # short raw tokens so such headings remain matchable rather than scoring
    # zero against every query.
    return re.findall(r"[a-z][a-z0-9]+", text.lower())


# Frozen bilingual concept dictionary (Experiment 004): generic
# skill-domain vocabulary, not task phrases. Each concept is
# (Chinese terms, English terms). Chinese terms of length >= 2 also
# supply the bigrams used when expanding an English query.
CONCEPTS = [
    (["写", "写作", "撰写", "写文"], ["write", "writing", "draft", "compose", "author"]),
    (["文章", "文稿"], ["article", "essay", "piece"]),
    (["文档", "文件"], ["document", "documentation", "docs", "file"]),
    (["报告", "简报", "汇报"], ["report", "memo", "brief"]),
    (["计划", "规划", "方案"], ["plan", "planning", "roadmap"]),
    (["代码", "编程"], ["code", "coding", "implementation"]),
    (["测试", "测评"], ["test", "testing"]),
    (["调试", "排错", "诊断"], ["debug", "debugging", "diagnose", "troubleshooting"]),
    (["修复", "修好"], ["fix", "bugfix", "repair"]),
    (["错误", "故障", "失败", "异常"], ["bug", "error", "failure", "unexpected"]),
    (["审查", "评审", "复查", "审核"], ["review", "reviewing", "audit"]),
    (["设计"], ["design", "designing"]),
    (["数据"], ["data", "dataset"]),
    (["表格", "电子表格"], ["spreadsheet", "excel", "xlsx", "sheet"]),
    (["演示", "幻灯片", "演示文稿"], ["presentation", "slides", "deck", "pptx"]),
    (["图片", "图像", "海报", "视觉"], ["image", "poster", "visual", "png"]),
    (["艺术", "生成艺术"], ["art", "artistic", "generative", "algorithmic"]),
    (["品牌", "配色", "字体"], ["brand", "branding", "typography", "colors", "palette", "font"]),
    (["沟通", "内部沟通"], ["communication", "comms", "internal"]),
    (["会议", "纪要"], ["meeting", "minutes"]),
    (["研究", "调研", "调查"], ["research", "investigate"]),
    (["分析", "评估", "判断"], ["analyze", "analysis", "assess", "evaluate", "judge"]),
    (["翻译"], ["translate", "translation"]),
    (["学习", "教程", "课程", "指南"], ["learn", "learning", "tutorial", "course", "guide"]),
    (["部署", "发布", "上线"], ["deploy", "deployment", "release", "publish"]),
    (["合并", "整合"], ["merge", "merging", "integrate", "integration", "combine"]),
    (["分支"], ["branch"]),
    (["验证", "核实", "确认", "检查"], ["verify", "verification", "validate", "check", "confirm"]),
    (["完成", "收尾", "结束"], ["complete", "completion", "finish", "finishing"]),
    (["创意", "创造", "创作"], ["creative", "creating", "create", "creation"]),
    (["头脑风暴", "构思", "想法"], ["brainstorm", "brainstorming", "ideate", "ideas"]),
    (["并行", "同时", "并发"], ["parallel", "concurrent", "simultaneously"]),
    (["子代理", "代理", "派发"], ["subagent", "agent", "agents", "dispatch", "dispatching"]),
    (["隔离", "工作区"], ["isolation", "isolated", "worktree", "workspace"]),
    (["技能"], ["skill", "skills"]),
    (["创建", "新建", "开发", "构建"], ["create", "creating", "build", "building", "develop"]),
    (["编辑", "修改", "更新"], ["edit", "editing", "modify", "update", "manipulate"]),
    (["读取", "提取", "解析"], ["read", "extract", "extraction", "parse"]),
    (["网页", "网站", "前端", "界面"], ["web", "frontend", "website", "interface", "ui", "page"]),
    (["应用", "程序"], ["app", "application", "webapp", "program"]),
    (["服务器", "接口", "协议"], ["server", "api", "mcp", "protocol"]),
    (["工具"], ["tool", "tools"]),
    (["安全", "密钥", "凭据"], ["security", "secret", "secrets", "credentials", "key"]),
    (["性能", "优化"], ["performance", "optimize"]),
    (["迁移"], ["migration", "migrate"]),
    (["重构"], ["refactor", "refactoring"]),
    (["功能", "特性"], ["feature", "functionality"]),
    (["需求", "规格", "说明书"], ["spec", "specification", "requirements"]),
    (["任务"], ["task", "tasks"]),
    (["执行", "实施", "动手"], ["execute", "executing", "implement", "implementation"]),
    (["独立", "互不依赖"], ["independent", "separately", "dependencies"]),
    (["反馈", "意见"], ["feedback"]),
    (["回应", "回复", "回答"], ["respond", "response", "reply", "answer"]),
    (["疑问", "提问", "澄清"], ["question", "questions", "clarifying"]),
    (["对话", "会话", "聊天"], ["conversation", "session", "chat"]),
    (["产品"], ["product"]),
    (["用户"], ["user", "users"]),
    (["模板"], ["template"]),
    (["风格", "文风", "语气"], ["style", "voice", "tone"]),
    (["动画", "动图", "表情"], ["animation", "gif", "animated"]),
    (["财务", "金融"], ["financial", "finance", "modeling"]),
    (["公式"], ["formula", "formulas"]),
    (["图表"], ["chart", "charts", "graph"]),
    (["文本", "文字"], ["text"]),
    (["转换", "格式"], ["convert", "conversion", "format", "formatting"]),
    (["润色", "改写", "重写"], ["polish", "revise", "rewrite", "rewriting"]),
    (["摘要", "总结", "概括"], ["summarize", "summary"]),
    (["观点", "论证", "逻辑"], ["argument", "viewpoint", "opinion", "reasoning", "logical"]),
    # Writing-style vocabulary (the EN->ZH direction's gold population).
    (["杂文", "短评", "批评", "批判"], ["essay", "critique", "criticism", "commentary", "sharp", "satirical"]),
    (["散文", "小品"], ["prose", "essay"]),
    (["小说", "故事", "叙事"], ["novel", "fiction", "story", "narrative", "storytelling", "tale"]),
    (["公文", "通知", "请示", "正式"], ["official", "notice", "formal", "bureaucratic", "memo"]),
    (["特稿", "人物", "报道", "采访"], ["profile", "feature", "journalism", "reportage", "portrait", "interviews"]),
    (["武侠", "江湖", "门派"], ["wuxia", "martial", "swordsmen", "sects", "jianghu"]),
    (["脱口秀", "段子", "幽默"], ["comedy", "standup", "humorous", "joke", "jokes", "funny"]),
    (["评论", "议论"], ["commentary", "comment", "opinion", "editorial"]),
    (["抒情", "温柔"], ["lyrical", "gentle", "emotional"]),
    (["日常", "生活", "普通人"], ["everyday", "daily", "ordinary", "life"]),
    (["草木", "吃食", "闲适", "风物"], ["plants", "food", "leisurely", "gentle", "scenery"]),
    (["苦难", "命运", "承受"], ["suffering", "hardship", "fate", "enduring"]),
    (["讽刺", "犀利"], ["satire", "satirical", "irony", "biting"]),
    (["哲理", "思考", "豁达"], ["philosophical", "reflection", "thinking", "serene", "detached"]),
    (["凡尔赛", "炫耀", "抱怨"], ["humblebrag", "showing", "complaining", "modest"]),
    (["爆款", "宣传", "传播"], ["viral", "publicity", "propaganda", "share"]),
    (["体制内", "机关", "政府"], ["institutional", "bureaucratic", "government", "department"]),
    (["城市", "观察"], ["city", "urban", "observation"]),
    (["白话", "简洁", "克制"], ["vernacular", "plain", "concise", "restrained", "spare", "spoken"]),
    (["华丽", "绮丽", "感官"], ["ornate", "lush", "elegant", "sensory"]),
    (["爱情", "爱"], ["love", "romance"]),
    (["权威", "社论"], ["authoritative", "editorial", "state-media"]),
    (["战略", "矛盾"], ["strategic", "contradiction", "strategy"]),
    (["温暖", "活人感"], ["warm", "human", "touch"]),
    (["村庄", "乡村", "北方"], ["village", "rural", "northern"]),
    (["家庭", "几十年"], ["family", "decades"]),
]


def _zh_bigrams(term: str) -> list:
    han = re.findall(r"[\u4e00-\u9fff]", term)
    return ["".join(han[i:i + 2]) for i in range(len(han) - 1)]


# Experiment 009 additions: generic task vocabulary missing from the frozen
# Experiment 004 dictionary (error/trigger/advice/draft/interactive/component
# concepts, plus the aesthetic term 旷达). Kept separate so the frozen
# Experiment 004 expansion remains bit-reproducible with extended=False.
CONCEPTS_EXTRA = [
    (["出错", "错", "不对", "故障", "错误"],
     ["wrong", "error", "bug", "issue", "problem", "failure"]),
    (["触发", "激活"],
     ["trigger", "triggers", "triggering", "fire", "activate", "activation"]),
    (["开始", "启动", "开启"], ["start", "starting", "begin", "initiate"]),
    (["调用", "使用"], ["invoke", "invocation", "call"]),
    (["建议", "提议"],
     ["advice", "recommendation", "recommendations", "proposal", "suggest"]),
    (["说法", "声称", "断言", "表述"],
     ["claim", "claims", "statement", "assertion"]),
    (["行动", "采取措施", "行动前"], ["action", "act", "actionable"]),
    (["稿", "草稿", "初稿", "稿件"], ["draft", "manuscript"]),
    (["交互", "互动", "可交互"], ["interactive", "interactivity"]),
    (["组件", "构件", "部件"],
     ["component", "components", "widget", "module"]),
    (["现代"], ["modern", "contemporary"]),
    (["技术"], ["technology", "technologies", "technical"]),
    (["旷达"], ["serene", "detached", "philosophical", "reflective"]),
    # Lower-weight tail terms: enough to lift a matching style engine without
    # diluting other style queries below the relevance floor.
    (["吃喝", "游记"], ["food", "scenery"], 0.6),
    (["民国", "旧上海", "旧时", "旗袍"], ["shanghai"]),
    (["色彩", "色调"], ["ornate", "lush", "sensory", "color"]),
]


def expand_query(text: str, weight: float = 1.0,
                 extended: bool = False) -> Counter:
    """Hygiene feature counts for a query, plus cross-lingual concept
    expansion: Chinese concept present -> add its English terms;
    English concept present -> add its Chinese bigrams. Expanded
    terms enter with `weight` count (fractional counts are fine for
    the TF-IDF vectorizer's 1+log(count) scaling). `extended` adds
    CONCEPTS_EXTRA (Experiment 009); False restores the frozen 004 map."""
    counts = Counter(features(text))
    stems = set(counts)
    concepts = CONCEPTS + CONCEPTS_EXTRA if extended else CONCEPTS
    for entry in concepts:
        if len(entry) == 3:
            zh_terms, en_terms, cw = entry
        else:
            zh_terms, en_terms = entry
            cw = 1.0
        en_stems = [stem(w) for w in en_terms if w not in STOPWORDS]
        if any(z in text for z in zh_terms):
            for s in en_stems:
                counts[s] += weight * cw
        if any(s in stems for s in en_stems):
            for z in zh_terms:
                for bg in _zh_bigrams(z):
                    counts[bg] += weight * cw
    return counts
