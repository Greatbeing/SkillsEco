#!/usr/bin/env python3
"""优化 007：在重建种群上对比 B0 基线 / B1 校准+覆盖率重排 / B2 +超预算单技能。

诊断 007 定位到阈值、排序与预算问题；本 runner 直接调用 shipped `select()`，
在同一 73 题（58 secondary + 15 primary 可得）与 452/178 技能种群上测量改动的
实际效果，并记录 20 条英文 + 10 条中文离题查询的误选率作为代价。

注意：这些题已经用于诊断（in-sample）；权重/阈值来自冻结的 calibration split，
新机制在被独立新题集验证前只能算候选默认。按协议 B0 通过显式参数还原旧行为。

用法:
  python3 experiments/run_experiment_007.py \
      --core /path/superpowers --core /path/anthropics-skills \
      --distractors /path/claude-skills \
      --engines /path/writing-engines/engines \
      --out experiments/results_007.json
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import scan  # noqa: E402
from skillseco.selector import TfidfEmbedder, select  # noqa: E402

SEED = 20261221
ARMS = {
    "B0": {"body_weight": 0.7, "coverage_weight": 0.0,
           "body_floor_scale": 0.7, "heading_weight": 0.0,
           "extended_concepts": False, "budget_chars": 32000,
           "strip_wrapper": False, "heading_normalize": False,
           "allow_oversize_single": False},
    "B1": {"body_weight": 0.7, "coverage_weight": 0.1,
           "body_floor_scale": 0.6, "heading_weight": 0.0,
           "extended_concepts": False, "budget_chars": 32000,
           "strip_wrapper": False, "heading_normalize": False,
           "allow_oversize_single": False},
    "B2": {"body_weight": 0.7, "coverage_weight": 0.1,
           "body_floor_scale": 0.6, "heading_weight": 0.0,
           "extended_concepts": False, "budget_chars": 32000,
           "strip_wrapper": False, "heading_normalize": False,
           "allow_oversize_single": True},
}
NEG_EN = [
    "How do I bake sourdough bread at home?",
    "Book a flight from Shanghai to Tokyo next Friday.",
    "What is the weather forecast for Paris tomorrow?",
    "Who won the football match last night?",
    "My kitchen sink is leaking, how do I fix the pipe?",
    "Give me a recipe for chocolate chip cookies.",
    "What are the symptoms of the common cold?",
    "Recommend a good movie to watch tonight.",
    "How tall is Mount Everest?",
    "Plan a 3-day sightseeing itinerary in Rome.",
    "How do I train my dog to sit?",
    "Explain the offside rule in soccer.",
    "What is the capital of Australia?",
    "How many calories in a banana?",
    "Suggest a birthday gift for my mother.",
    "How do I change a car tire?",
    "What time does the supermarket close?",
    "Tell me a joke about programmers?",
    "How to grow tomatoes in a small balcony?",
    "Convert 100 dollars to euros?",
]
NEG_ZH = [
    "红烧肉怎么做才好吃？", "明天北京天气怎么样？", "推荐一部最近好看的电影。",
    "上海到杭州的高铁票价是多少？", "怎么养好多肉植物？",
    "我家的水管漏水了怎么办？", "电脑开机很慢怎么解决？",
    "周末带孩子去哪里玩比较好？", "怎么做番茄炒蛋？",
    "手机电池不耐用是什么原因？",
]


def install_embed_cache():
    """select() 每次重建 TfidfEmbedder；缓存文档向量与 idf 让多臂测试保持秒级。"""
    orig_embed = TfidfEmbedder.embed
    orig_query = TfidfEmbedder.embed_query
    doc_cache = {}
    q_cache = {}

    def embed_cached(self, texts):
        texts = list(texts)
        key = (self.cross_lingual, tuple(texts))
        if key in doc_cache:
            self._idf, vectors = doc_cache[key]
            return vectors
        vectors = orig_embed(self, texts)
        doc_cache[key] = (self._idf, vectors)
        return vectors

    def query_cached(self, text):
        key = (self.cross_lingual, text, id(self._idf),
               getattr(self, "extended_concepts", False))
        if key in q_cache:
            return q_cache[key]
        vec = orig_query(self, text)
        q_cache[key] = vec
        return vec

    TfidfEmbedder.embed = embed_cached
    TfidfEmbedder.embed_query = query_cached


def pct(x, n):
    return round(x / n, 3) if n else None


def summarize(rows):
    n = len(rows)
    return {
        "n": n,
        "exposure": pct(sum(r["gold_hit"] for r in rows), n),
        "top1": pct(sum(r["top1_hit"] for r in rows), n),
        "empty": sum(r["empty"] for r in rows),
        "over_budget": sum(r.get("over_budget", False) for r in rows),
        "median_activation_chars": (
            sorted(r["activation_chars"] for r in rows)[n // 2] if n else None),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", action="append", required=True)
    ap.add_argument("--distractors", required=True)
    ap.add_argument("--engines", required=True)
    ap.add_argument("--tasks", default=str(Path(__file__).with_name("tasks_006.jsonl")))
    ap.add_argument("--population", default=str(Path(__file__).with_name("population_006.json")))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    install_embed_cache()
    manifest = json.loads(Path(args.population).read_text(encoding="utf-8"))
    tasks = [json.loads(l) for l in
             Path(args.tasks).read_text(encoding="utf-8").splitlines()
             if l.strip()]
    skills = scan(args.core + [args.distractors, args.engines])["skills"]
    by_name = {s.name: s for s in skills if s.status == "active"}

    result = {"meta": {
        "seed": SEED,
        "defaults": {k: v for k, v in ARMS["B1"].items()},
        "note": "in-sample on the 73 diagnostic tasks; calibration split is separate.",
    }, "tiers": {}, "negatives": {}}

    for tier in ("250", "524"):
        names = [n for n in manifest["tiers"][tier] if n in by_name]
        pop = [by_name[n] for n in names]
        avail = [t for t in tasks if tier in t["tiers"] and t["gold"] in by_name]
        arm_rows = {}
        for arm, kw in ARMS.items():
            rows = []
            for t in avail:
                r = select(t["task"], pop,
                           embedder=TfidfEmbedder(cross_lingual=True),
                           use_fulfillment_memory=False, body_aware=True,
                           cross_lingual=True, seed=SEED, **kw)
                comp = [c["skill"] for c in r["composition"]]
                rows.append({
                    "tier": tier, "arm": arm, "task_id": t["id"],
                    "set": t["set"], "source": t["source"], "gold": t["gold"],
                    "picks": comp, "gold_hit": t["gold"] in comp,
                    "top1_hit": bool(comp) and comp[0] == t["gold"],
                    "empty": not comp,
                    "activation_chars": r["activation_chars"],
                    "over_budget": bool(r.get("over_budget")),
                })
            arm_rows[arm] = rows
            summary = summarize(rows)
            summary["by_source"] = {
                src: summarize([x for x in rows if x["source"] == src])
                for src in sorted({x["source"] for x in rows})}
            result["tiers"].setdefault(tier, {})[arm] = summary
        result["tiers"][tier]["_rows"] = arm_rows

        # 离题查询误选率（描述性代价，不是冻结负集）
        result["negatives"][tier] = {}
        for arm, kw in ARMS.items():
            en_sel = zh_sel = 0
            for q in NEG_EN:
                r = select(q, pop, embedder=TfidfEmbedder(cross_lingual=True),
                           use_fulfillment_memory=False, body_aware=True,
                           cross_lingual=True, seed=SEED, **kw)
                en_sel += bool(r["composition"])
            for q in NEG_ZH:
                r = select(q, pop, embedder=TfidfEmbedder(cross_lingual=True),
                           use_fulfillment_memory=False, body_aware=True,
                           cross_lingual=True, seed=SEED, **kw)
                zh_sel += bool(r["composition"])
            result["negatives"][tier][arm] = {
                "en_selected": en_sel, "en_total": len(NEG_EN),
                "zh_selected": zh_sel, "zh_total": len(NEG_ZH)}

    Path(args.out).write_text(
        json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    for tier in ("250", "524"):
        print(f"=== tier {tier}")
        for arm in ARMS:
            s = result["tiers"][tier][arm]
            neg = result["negatives"][tier][arm]
            print(f"{arm}: exposure={s['exposure']} top1={s['top1']} "
                  f"empty={s['empty']} over_budget={s['over_budget']} "
                  f"neg_en={neg['en_selected']}/{neg['en_total']} "
                  f"neg_zh={neg['zh_selected']}/{neg['zh_total']}")
            for src, ss in s["by_source"].items():
                print(f"   {src} n={ss['n']} exp={ss['exposure']} top1={ss['top1']}")
    print("written", args.out)


if __name__ == "__main__":
    main()
