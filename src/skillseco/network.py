"""Skills relationship network: the ecosystem as a multilayer graph.

A population list says what exists; a network says how it hangs together.
Seven relation layers, each with its own evidence standard — they are NOT
interchangeable, and every edge carries its evidence grade so a declared
boundary is never mistaken for a measured one:

1. complement  — co-occurrence in a ledger composition that gained.
   Measured, but sparse: only pairs that actually ran together appear,
   and some recorded compositions are selection tests, not executions.
2. niche       — trigger-description similarity (adjacent / overlap).
   Lexical under the TF-IDF fallback: a proxy for niche proximity,
   not proof of competition. Template boilerplate is stripped first
   (see registry._strip_template_boilerplate).
3. substitute  — same role: candidates to replace one another.
   Role is name-inferred, so this layer is weak except for the write
   layer, where the selector enforces one-text-one-voice by design.
4. cross_ref   — author-declared boundaries parsed from descriptions:
   "不适用：…（用 X）" redirects and plain name mentions. Strong as a
   declaration, unmeasured as behaviour.
5. lineage     — parent -> offspring from speciation (breed.py): declared
   in frontmatter, backed by the ledger evidence that made the pair
   eligible. The only directed heredity layer.
6. sequence    — directed workflow order inside a skill family (the ljg
   chains): A's output artifact is B's input type, verified against
   each SKILL.md input/output contract. Inferred pipeline order, not
   measured co-execution; explicit borrows (ljg-classic) grade strong.
7. bridge      — derived: union edges crossing both family and role,
   the Pathfinder "Related:" position — connectors between clusters.
   Derived layers inherit the weakest evidence of their source edge.

Sequence edges count toward connectivity: a pipeline step is a
real connection, unlike substitute competition.
Metrics (degree, betweenness, communities) are computed on the union
graph. Stopped/meta skills stay in the graph as nodes: a stopped line
is part of the ecosystem's history, and its isolation is information.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict, deque
from itertools import combinations

from .ledger import classify, is_seed
from .registry import _pair_similarities

EDGE_TYPES = ("complement", "niche", "substitute", "cross_ref", "bridge", "lineage", "sequence")
NICHE_ADJACENT = 0.15     # below this, lexical similarity is noise-level
NICHE_OVERLAP = 0.45      # same threshold as registry.niche_overlaps
SUBSTITUTE_MIN_SIM = 0.10


def family_of(name: str) -> str:
    """Source lineage, coarser than role: who arrived together."""
    if name.startswith("ljg-"):
        return "ljg"
    if name.startswith("remotion-"):
        return "remotion"
    if name.endswith("-writing") or name == "cangjie":
        return "writing-engines"
    return "core"


def _evidence_complement(real_gains: int, total_gains: int) -> str:
    if real_gains >= 3:
        return "strong"
    if real_gains == 2 or total_gains >= 3:
        return "medium"
    return "weak"


def complement_edges(skills, entries) -> list:
    names = {s.name for s in skills}
    agg = {}
    for e in entries:
        comp = sorted({c for c in e.get("composition") or [] if c in names})
        cls = e.get("class") or classify(e)
        for a, b in combinations(comp, 2):
            d = agg.setdefault((a, b), {"runs": 0, "gains": 0, "real_gains": 0,
                                         "regressions": 0, "neutrals": 0,
                                         "seeds": 0, "tasks": []})
            d["runs"] += 1
            d["seeds"] += 1 if is_seed(e) else 0
            if cls == "gain":
                d["gains"] += 1
                d["real_gains"] += 0 if is_seed(e) else 1
            elif cls == "regression":
                d["regressions"] += 1
            else:
                d["neutrals"] += 1
            if len(d["tasks"]) < 3:
                d["tasks"].append(e.get("task", ""))
    out = []
    for (a, b), d in sorted(agg.items()):
        out.append({
            "source": a, "target": b, "type": "complement", "directed": False,
            "weight": d["gains"] - d["regressions"],
            "evidence": _evidence_complement(d["real_gains"], d["gains"]),
            "basis": (f"账本共现 {d['runs']} 次（gain {d['gains']} / "
                      f"regression {d['regressions']} / neutral {d['neutrals']}"
                      + (f"，含种子 {d['seeds']}" if d["seeds"] else "") + "）"),
            "detail": d,
        })
    return out


def niche_edges(skills, embedder, min_similarity: float = NICHE_ADJACENT) -> list:
    lexical = "tfidf" in embedder.name
    out = []
    for p in _pair_similarities(skills, embedder):
        if p["similarity"] < min_similarity:
            break
        overlap = p["similarity"] >= NICHE_OVERLAP
        out.append({
            "source": p["a"], "target": p["b"], "type": "niche",
            "directed": False, "weight": p["similarity"],
            "evidence": "weak" if lexical else "medium",
            "basis": (f"触发描述相似度 {p['similarity']:.3f}"
                      + ("（生态位重叠）" if overlap else "（生态位相邻）")
                      + ("，TF-IDF 词面代理" if lexical else "，语义 embedding")),
            "detail": {"similarity": p["similarity"], "overlap": overlap},
        })
    return out


def substitute_edges(skills, similarities: dict) -> list:
    """Same-role replacement candidates. Write-layer pairs are substitutes
    by selector design (one text, one voice) even at low similarity;
    other roles need niche proximity too, or the layer is pure noise
    (build x build alone would emit 153 uninformative pairs)."""
    active = [s for s in skills if s.status == "active" and s.role != "other"]
    out = []
    for a, b in combinations(sorted(active, key=lambda s: s.name), 2):
        if a.role != b.role:
            continue
        sim = similarities.get((a.name, b.name), 0.0)
        if a.role != "write" and sim < SUBSTITUTE_MIN_SIM:
            continue
        out.append({
            "source": a.name, "target": b.name, "type": "substitute",
            "directed": False, "weight": round(sim, 3),
            "evidence": "medium" if a.role == "write" else "weak",
            "basis": (f"同 role={a.role}"
                      + ("，选择器一文一声强制替代" if a.role == "write"
                         else "（role 为名称推断）")
                      + f"，相似度 {sim:.3f}"),
            "detail": {"role": a.role, "similarity": round(sim, 3)},
        })
    return out


def cross_ref_edges(skills) -> list:
    """Declared boundaries: 不适用 redirects (directed) + name mentions."""
    names = {s.name for s in skills}
    out, seen = [], set()
    for s in skills:
        text = s.trigger_description or ""
        redirect_zone = ""
        m = re.search(r"不适用[:：](.*)", text, re.S)
        if m:
            redirect_zone = m.group(1)
        for n in sorted(names):
            if n == s.name:
                continue
            if n in redirect_zone:
                kind, ev = "redirect", "strong"
                basis = "作者声明边界：不适用时改用对方（声明证据，未实测）"
            elif n in text:
                kind, ev = "mention", "medium"
                basis = "触发描述中点名对方（声明关联，未实测）"
            else:
                continue
            if (s.name, n, kind) in seen:
                continue
            seen.add((s.name, n, kind))
            out.append({
                "source": s.name, "target": n, "type": "cross_ref",
                "directed": True, "weight": 1,
                "evidence": ev, "basis": basis,
                "detail": {"kind": kind},
            })
    return out


def lineage_edges(skills) -> list:
    """Parent -> offspring heredity edges from `parents:` frontmatter."""
    names = {s.name for s in skills}
    out = []
    for s in skills:
        for par in getattr(s, "parents", None) or []:
            if par in names:
                out.append({
                    "source": par, "target": s.name, "type": "lineage",
                    "directed": True, "weight": 1, "evidence": "strong",
                    "basis": "物种形成血统：亲本组合经账本证据达标后杂交为子代",
                    "detail": {"kind": "speciation"},
                })
    return out


# ljg chains: not 26 parallel skills but pipelines. Each link verified
# against the SKILL.md contracts (2026-12-19): source output artifact
# type == target input type. (chain, source, target, basis, evidence)
SEQUENCE_LINKS = [
    # 思考链: drill -> generators -> motif -> verified mechanism -> article
    ("思考", "ljg-think", "ljg-rank", "think 钻到本质根，rank 把领域砍到生成器", "medium"),
    ("思考", "ljg-rank", "ljg-structure", "rank 的生成器是 structure 找母题的原料", "medium"),
    ("思考", "ljg-structure", "ljg-mechanism", "structure 的母题因果交 mechanism 联网风洞验证", "medium"),
    ("思考", "ljg-mechanism", "ljg-writes", "mechanism 的机制+边界是 writes 的观点输入", "medium"),
    ("思考", "ljg-constraint", "ljg-mechanism", "constraint 框出解空间，mechanism 解释空间内行为怎样发生", "weak"),
    ("思考", "ljg-structure", "ljg-analogy", "structure 抽出的关系是 analogy 结构映射的输入", "medium"),
    ("思考", "ljg-roundtable", "ljg-writes", "roundtable 散场笔记是 writes 的观点原料", "weak"),
    ("思考", "ljg-relationship", "ljg-think", "relationship 照出结构后，think 纵向深钻", "weak"),
    # 阅读链: text/book/paper -> Q-A chain / map -> cast
    ("阅读", "ljg-read", "ljg-qa", "read 讲透的文本交 qa 抽 Q-A 推理链", "medium"),
    ("阅读", "ljg-book", "ljg-qa", "book 整书解读交 qa 复现作者推理", "medium"),
    ("阅读", "ljg-paper", "ljg-qa", "paper 结论来路交 qa 抽问答链", "medium"),
    ("阅读", "ljg-read", "ljg-map", "read 的概念关系交 map 画形式化地图", "weak"),
    ("阅读", "ljg-blind", "ljg-book", "blind 挑出补盲区的书章，book 整书解读", "weak"),
    # 概念/教学链: word -> noun -> anatomy -> explainable -> experience
    ("教学", "ljg-word", "ljg-is", "word 的词义内核交 is 写成可用理解", "weak"),
    ("教学", "ljg-is", "ljg-learn", "is 站稳的概念交 learn 八维解剖", "weak"),
    ("教学", "ljg-learn", "ljg-explain", "learn 的顿悟压缩交 explain 讲到能用", "weak"),
    ("教学", "ljg-explain", "ljg-teach", "explain 讲清后 teach 用体验局面复测迁移", "medium"),
    ("教学", "ljg-analogy", "ljg-explain", "analogy 的类比是 explain 接通情境的载体", "weak"),
    # 表达链: article -> cast / present / map; declared borrows into classic
    ("表达", "ljg-writes", "ljg-card", "writes 的文章交 card 铸成 PNG", "strong"),
    ("表达", "ljg-writes", "ljg-present", "writes 的讲稿交 present 制成演讲 HTML", "medium"),
    ("表达", "ljg-writes", "ljg-map", "writes 的文稿交 map 画知识地图", "weak"),
    ("表达", "ljg-qa", "ljg-card", "qa 的问答链交 card 铸图", "weak"),
    ("表达", "ljg-explain", "ljg-classic", "classic 明文借用 explain 的直白中文与理解标准", "strong"),
    ("表达", "ljg-writes", "ljg-classic", "classic 明文借用 writes 的条件—机制—结果", "strong"),
    # 商业链: canvas -> investment judgement
    ("商业", "ljg-business-model", "ljg-invest", "business-model 画布是 invest 判断秩序机器的输入", "weak"),
]


def sequence_edges(skills) -> list:
    """Directed pipeline-order edges (ljg chains). Only links whose both
    ends are in the population; ljg-push is meta shipping, not a chain
    step, and is deliberately absent."""
    names = {s.name for s in skills}
    out = []
    for chain, a, b, basis, ev in SEQUENCE_LINKS:
        if a in names and b in names:
            out.append({
                "source": a, "target": b, "type": "sequence",
                "directed": True, "weight": 1, "evidence": ev,
                "basis": f"{chain}链先后：{basis}（输入/产出契约核实，未实测连跑）",
                "detail": {"chain": chain},
            })
    return out


def bridge_edges(skills, base_edges) -> list:
    """Derived layer: base edges crossing family AND role — the
    connectors that keep clusters from becoming islands."""
    by_name = {s.name: s for s in skills}
    rank = {"weak": 0, "medium": 1, "strong": 2}
    best = {}
    for e in base_edges:
        a, b = by_name.get(e["source"]), by_name.get(e["target"])
        if not a or not b:
            continue
        if family_of(a.name) == family_of(b.name) or a.role == b.role:
            continue
        key = tuple(sorted((a.name, b.name)))
        cur = best.get(key)
        if cur is None or rank[e["evidence"]] > rank[cur["evidence"]]:
            best[key] = e
    out = []
    for (a, b), e in sorted(best.items()):
        sa, sb = by_name[a], by_name[b]
        out.append({
            "source": a, "target": b, "type": "bridge", "directed": False,
            "weight": 1,
            # Derived: never stronger than its source, capped at medium.
            "evidence": "medium" if e["evidence"] == "strong" else e["evidence"],
            "basis": (f"跨家族（{family_of(a)}↔{family_of(b)}）跨 role"
                      f"（{sa.role}↔{sb.role}）连接，源于 {e['type']} 边"),
            "detail": {"via": e["type"],
                       "families": [family_of(a), family_of(b)],
                       "roles": [sa.role, sb.role],
                       **({"warning": "源共现含 regression，该桥接可能是噪声注入而非互补"}
                          if e["type"] == "complement"
                          and e["detail"].get("regressions") else {})},
        })
    return out


def _union_adjacency(skills, edges) -> dict:
    """Connectivity for metrics: complement + niche + cross_ref only.
    Substitute is competition, not connection — including the write
    clique (153 pairs) would make every style engine a trivial hub.
    Bridge is derived and must not double-count its source edge."""
    adj = {s.name: set() for s in skills}
    for e in edges:
        if e["type"] in ("bridge", "substitute"):
            continue
        if e["source"] in adj and e["target"] in adj:
            adj[e["source"]].add(e["target"])
            adj[e["target"]].add(e["source"])
    return adj


def _betweenness(adj: dict) -> dict:
    """Brandes' algorithm, unweighted, normalized to [0,1]."""
    cb = {v: 0.0 for v in adj}
    for s in adj:
        stack, pred = [], {v: [] for v in adj}
        sigma = dict.fromkeys(adj, 0.0)
        sigma[s] = 1.0
        dist = dict.fromkeys(adj, -1)
        dist[s] = 0
        q = deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in adj[v]:
                if dist[w] < 0:
                    dist[w] = dist[v] + 1
                    q.append(w)
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta = dict.fromkeys(adj, 0.0)
        while stack:
            w = stack.pop()
            for v in pred[w]:
                if sigma[w]:
                    delta[v] += (sigma[v] / sigma[w]) * (1.0 + delta[w])
            if w != s:
                cb[w] += delta[w]
    n = len(adj)
    norm = (n - 1) * (n - 2) if n > 2 else 1
    return {v: round(c / norm, 4) for v, c in cb.items()}


def _communities(adj: dict) -> dict:
    """Deterministic label propagation (sorted order, majority neighbour
    label, ties to smallest label). Communities are descriptive, not
    ground truth — they shift as edges are added."""
    label = {v: v for v in adj}
    for _ in range(50):
        changed = False
        for v in sorted(adj):
            if not adj[v]:
                continue
            counts = Counter(label[u] for u in adj[v])
            best = min(counts, key=lambda k: (-counts[k], k))
            if counts[best] > counts[label[v]] and best != label[v]:
                label[v] = best
                changed = True
        if not changed:
            break
    groups = defaultdict(list)
    for v, lab in label.items():
        groups[lab].append(v)
    ordered = sorted(groups.values(), key=lambda g: (-len(g), sorted(g)[0]))
    return {v: i for i, g in enumerate(ordered) for v in g}


def build_network(skills, entries, embedder,
                  min_similarity: float = NICHE_ADJACENT) -> dict:
    pairs = _pair_similarities(skills, embedder)
    similarities = {(p["a"], p["b"]): p["similarity"] for p in pairs}
    similarities.update({(b, a): v for (a, b), v in list(similarities.items())})

    comp = complement_edges(skills, entries)
    niche = niche_edges(skills, embedder, min_similarity)
    subs = substitute_edges(skills, similarities)
    xref = cross_ref_edges(skills)
    lineage = lineage_edges(skills)
    sequence = sequence_edges(skills)
    bridge = bridge_edges(skills, comp + niche + xref)
    edges = comp + niche + subs + xref + bridge + lineage + sequence

    adj = _union_adjacency(skills, edges)
    between = _betweenness(adj)
    community = _communities(adj)

    ledger_stats = defaultdict(lambda: {"runs": 0, "gains": 0, "regressions": 0})
    names = {s.name for s in skills}
    for e in entries:
        cls = e.get("class") or classify(e)
        for c in {x for x in e.get("composition") or [] if x in names}:
            ledger_stats[c]["runs"] += 1
            if cls == "gain":
                ledger_stats[c]["gains"] += 1
            elif cls == "regression":
                ledger_stats[c]["regressions"] += 1

    nodes = []
    for s in skills:
        nodes.append({
            "name": s.name, "role": s.role, "status": s.status,
            "family": family_of(s.name),
            "activation_cost": s.activation_cost,
            "contract_complete": s.contract_complete,
            "parents": list(getattr(s, "parents", None) or []),
            "degree": len(adj[s.name]),
            "betweenness": between[s.name],
            "community": community[s.name],
            "ledger": dict(ledger_stats[s.name]),
        })

    layer_counts = Counter(e["type"] for e in edges)
    evidence_counts = Counter(e["evidence"] for e in edges)
    isolated = sorted(n["name"] for n in nodes if n["degree"] == 0)
    hubs = sorted(nodes, key=lambda n: (-n["degree"], -n["betweenness"],
                                        n["name"]))[:10]
    brokers = sorted(nodes, key=lambda n: (-n["betweenness"], n["name"]))[:10]
    comm_sizes = Counter(community.values())

    return {
        "summary": {
            "nodes": len(nodes),
            "active": sum(n["status"] == "active" for n in nodes),
            "stopped": sum(n["status"] == "stopped" for n in nodes),
            "meta": sum(n["status"] == "meta" for n in nodes),
            "edges": len(edges),
            "edges_by_type": {t: layer_counts.get(t, 0) for t in EDGE_TYPES},
            "edges_by_evidence": {k: evidence_counts.get(k, 0)
                                  for k in ("strong", "medium", "weak")},
            "families": dict(Counter(n["family"] for n in nodes)),
            "roles": dict(Counter(n["role"] for n in nodes)),
            "communities": len(comm_sizes),
            "community_sizes": sorted(comm_sizes.values(), reverse=True),
            "isolated": isolated,
            "embedder": embedder.name,
            "min_similarity": min_similarity,
            "ledger_entries": len(entries),
            "sequence_chains": dict(Counter(e["detail"]["chain"] for e in sequence)),
        },
        "hubs": [{"name": n["name"], "degree": n["degree"],
                  "betweenness": n["betweenness"], "family": n["family"],
                  "role": n["role"]} for n in hubs],
        "brokers": [{"name": n["name"], "betweenness": n["betweenness"],
                     "degree": n["degree"], "family": n["family"],
                     "role": n["role"]} for n in brokers],
        "nodes": nodes,
        "edges": edges,
        "caveats": [
            "complement 边来自账本共现：稀疏且含选择测试记录，不等于执行增益已被对照验证。",
            "niche 边在 TF-IDF 降级下是词面相似代理，弱证据；真 embedding 接入后应重算。",
            "substitute 的 role 为名称推断（write 层除外，一文一声是选择器强制规则）。",
            "cross_ref 是作者声明的边界，强声明、未实测行为。",
            "bridge 是派生层（跨家族跨 role 的已有边），不独立增加连通性，证据不强于源边。",
            "度/中介/社区只算 complement+niche+cross_ref：替代是竞争不是连接，写作团（153 对）不计入枢纽度。",
            "社区划分是描述性的标签传播结果，随边增减而变，不是生态位真值。",
            "lineage 是物种形成血统边（亲本→子代），资格由账本共现证据判定，子代正文为作者重组。",
            "sequence 是 ljg 链式先后边：按各 SKILL.md 输入/产出契约核实的流水线顺序（产出物即下一步输入），未实测连跑；classic 两条为明文借用。",
        ],
    }


def render_html(network: dict, title: str = "SkillsEco 技能关系网络") -> str:
    """Self-contained force-directed page (vanilla canvas, no CDN):
    filter by relation layer, search, click a node for its relations."""
    data = json.dumps(network, ensure_ascii=False)
    return _HTML_TEMPLATE.replace("__TITLE__", title).replace("__DATA__", data)


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
body{margin:0;background:#0d1117;color:#e6edf3;font-family:system-ui,"PingFang SC","Microsoft YaHei",sans-serif}
header{padding:16px 20px 8px}h1{margin:0 0 6px;font-size:22px}
.sub{color:#9da7b3;font-size:13px;line-height:1.6;max-width:1100px}
#bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;padding:8px 20px}
button,input{background:#161b22;color:#e6edf3;border:1px solid #30363d;border-radius:8px;padding:6px 12px;font-size:13px;cursor:pointer}
button.on{border-color:#58a6ff;color:#58a6ff}
#wrap{display:flex;gap:0}#cv{flex:1;min-width:0}
#panel{width:320px;border-left:1px solid #21262d;padding:14px;font-size:13px;line-height:1.7;overflow:auto;max-height:calc(100vh - 150px)}
#panel h2{font-size:16px;margin:0 0 6px}.rel{margin:4px 0;color:#c9d1d9}
.tag{display:inline-block;padding:0 7px;border-radius:9px;border:1px solid #30363d;font-size:11px;margin-right:4px}
footer{padding:10px 20px;color:#9da7b3;font-size:12px;line-height:1.7}
@media(max-width:760px){#wrap{flex-direction:column}#panel{width:auto;border-left:none;border-top:1px solid #21262d;max-height:none}}
</style></head><body>
<header><h1>__TITLE__</h1><div class="sub" id="stats"></div></header>
<div id="bar"></div>
<div id="wrap"><canvas id="cv"></canvas><div id="panel">点击节点查看它的关系。拖动可平移，滚轮缩放。</div></div>
<footer id="caveats"></footer>
<script>
const NET=__DATA__;
const FAM={ljg:"#58a6ff",remotion:"#bc8cff","writing-engines":"#f0883e",core:"#3fb950"};
const ET={complement:["互补组合","#3fb950"],niche:["生态位相邻","#d29922"],substitute:["替代竞争","#f85149"],cross_ref:["交叉引用","#58a6ff"],bridge:["桥接","#ff7bce"],lineage:["血统","#bc8cff"],sequence:["链式先后","#79c0ff"]};
const show={complement:1,niche:1,substitute:0,cross_ref:1,bridge:1,lineage:1,sequence:1};
const s=NET.summary;
document.getElementById("stats").textContent=
 `${s.nodes} 个技能（active ${s.active} / stopped ${s.stopped} / meta ${s.meta}）· ${s.edges} 条关系边 · `+
 Object.entries(s.edges_by_type).map(([k,v])=>ET[k][0]+" "+v).join(" / ")+
 ` · 社区 ${s.communities} 个 · 孤立节点 ${s.isolated.length} 个 · 相似度引擎 ${s.embedder}`;
document.getElementById("caveats").innerHTML="<b>证据强弱（诚实标注）</b><br>"+NET.caveats.map(c=>"· "+c).join("<br>")+
 "<br>复现：skillseco network --format html --out network.html";
const bar=document.getElementById("bar");
for(const t in ET){const b=document.createElement("button");b.textContent=ET[t][0];b.className=show[t]?"on":"";
 b.onclick=()=>{show[t]=!show[t];b.className=show[t]?"on":"";};bar.appendChild(b);}
const inp=document.createElement("input");inp.placeholder="搜索技能名…";bar.appendChild(inp);
const cv=document.getElementById("cv"),ctx=cv.getContext("2d");
let W,H,scale=1,ox=0,oy=0,drag=null,selected=null,hover=null;
const nodes=NET.nodes.map((n,i)=>({...n,x:Math.cos(i*2.399)*260+(Math.random()-.5)*60,
 y:Math.sin(i*2.399)*260+(Math.random()-.5)*60,vx:0,vy:0,
 r:4+Math.min(10,n.degree*0.55)}));
const byName={};nodes.forEach(n=>byName[n.name]=n);
const edges=NET.edges.filter(e=>byName[e.source]&&byName[e.target]);
function resize(){W=cv.width=cv.clientWidth*devicePixelRatio;H=cv.height=Math.max(420,(innerHeight-190))*devicePixelRatio;
 cv.style.height=(H/devicePixelRatio)+"px";}
addEventListener("resize",resize);resize();
function tick(){
 for(const n of nodes){n.vx*=0.82;n.vy*=0.82;}
 for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
  const a=nodes[i],b=nodes[j];let dx=a.x-b.x,dy=a.y-b.y,d2=dx*dx+dy*dy+40;
  const f=2600/d2;dx*=f;dy*=f;a.vx+=dx;a.vy+=dy;b.vx-=dx;b.vy-=dy;}
 for(const e of edges){if(!show[e.type])continue;const a=byName[e.source],b=byName[e.target];
  const dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy)||1,L=e.type==="substitute"?70:130;
  const f=(d-L)*0.008*(e.type==="complement"?2.2:1);
  a.vx+=dx/d*f;a.vy+=dy/d*f;b.vx-=dx/d*f;b.vy-=dy/d*f;}
 for(const n of nodes){n.vx+=-n.x*0.0016;n.vy+=-n.y*0.0016;n.x+=n.vx;n.y+=n.vy;}
 draw();requestAnimationFrame(tick);}
function draw(){
 ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,W,H);
 ctx.translate(W/2+ox*devicePixelRatio,H/2+oy*devicePixelRatio);ctx.scale(scale*devicePixelRatio,scale*devicePixelRatio);
 const q=inp.value.trim().toLowerCase();
 for(const e of edges){if(!show[e.type])continue;const a=byName[e.source],b=byName[e.target];
  const hot=selected&&(e.source===selected||e.target===selected);
  ctx.strokeStyle=ET[e.type][1];ctx.globalAlpha=hot?0.95:(selected?0.05:0.28);
  ctx.lineWidth=hot?1.8:(e.type==="complement"?1.4:0.8);
  ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();
  if(e.directed){const ang=Math.atan2(b.y-a.y,b.x-a.x);
   ctx.beginPath();ctx.moveTo(b.x-Math.cos(ang)*(b.r+3),b.y-Math.sin(ang)*(b.r+3));
   ctx.lineTo(b.x-Math.cos(ang-0.42)*(b.r+10),b.y-Math.sin(ang-0.42)*(b.r+10));
   ctx.lineTo(b.x-Math.cos(ang+0.42)*(b.r+10),b.y-Math.sin(ang+0.42)*(b.r+10));
   ctx.fillStyle=ET[e.type][1];ctx.fill();}}
 ctx.globalAlpha=1;
 for(const n of nodes){
  const dim=(q&&!n.name.toLowerCase().includes(q))||(selected&&n.name!==selected&&
    !edges.some(e=>show[e.type]&&((e.source===selected&&e.target===n.name)||(e.target===selected&&e.source===n.name))));
  ctx.globalAlpha=dim?0.25:1;
  ctx.fillStyle=n.status!=="active"?"#6e7681":(FAM[n.family]||"#e6edf3");
  ctx.beginPath();ctx.arc(n.x,n.y,n.r,0,7);ctx.fill();
  if(n.name===selected||n.name===hover){ctx.strokeStyle="#fff";ctx.lineWidth=1.6;ctx.stroke();}
  if(n.degree>=6||n.name===selected||n.name===hover||(q&&n.name.toLowerCase().includes(q))){
   ctx.fillStyle="#e6edf3";ctx.font="11px system-ui";ctx.textAlign="center";
   ctx.fillText(n.name,n.x,n.y-n.r-4);}}
 ctx.globalAlpha=1;}
function pick(ev){const r=cv.getBoundingClientRect();
 const x=((ev.clientX-r.left)-r.width/2-ox)/scale,y=((ev.clientY-r.top)-r.height/2-oy)/scale;
 let best=null,bd=1e9;for(const n of nodes){const d=Math.hypot(n.x-x,n.y-y);
  if(d<Math.max(n.r,9)&&d<bd){bd=d;best=n;}}return best;}
cv.addEventListener("mousemove",ev=>{hover=(pick(ev)||{}).name||null;
 if(drag){ox+=ev.movementX;oy+=ev.movementY;}});
cv.addEventListener("mousedown",ev=>{drag=1;});
addEventListener("mouseup",()=>drag=null);
cv.addEventListener("wheel",ev=>{ev.preventDefault();scale*=ev.deltaY<0?1.1:0.9;},{passive:false});
cv.addEventListener("click",ev=>{const n=pick(ev);selected=n?n.name:null;panel(n);});
inp.addEventListener("input",()=>{const n=nodes.find(n=>n.name.toLowerCase()===inp.value.trim().toLowerCase());
 if(n){selected=n.name;panel(n);}});
function panel(n){const p=document.getElementById("panel");
 if(!n){p.textContent="点击节点查看它的关系。拖动可平移，滚轮缩放。";return;}
 const rels=edges.filter(e=>e.source===n.name||e.target===n.name);
 let h=`<h2>${n.name}</h2><span class="tag">${n.family}</span><span class="tag">role ${n.role}</span>`+
  `<span class="tag">${n.status}</span><span class="tag">社区 ${n.community}</span><br>`+
  `度 ${n.degree} · 中介中心性 ${n.betweenness} · 激活成本 ${n.activation_cost} 字符<br>`+
  `账本：运行 ${n.ledger.runs} / gain ${n.ledger.gains} / regression ${n.ledger.regressions}<hr>`;
 for(const t in ET){const rs=rels.filter(e=>e.type===t);if(!rs.length)continue;
  h+=`<b style="color:${ET[t][1]}">${ET[t][0]}（${rs.length}）</b>`;
  for(const e of rs){const other=e.source===n.name?e.target:e.source;
   const dir=e.directed?(e.source===n.name?" → ":" ← "):" — ";
   h+=`<div class="rel">${dir}${other} <span class="tag">${e.evidence}</span><br><small>${e.basis}</small></div>`;}}
 p.innerHTML=h;}
tick();
</script></body></html>
"""
