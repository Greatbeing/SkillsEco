#!/usr/bin/env python3
"""优化 011：查询包装词剥离 + 标题编号归一 + 短查询原始标题重排。

在 73 题重建基准上对比：
  A010 = 010 默认（budget 40000，strip_wrapper=False，heading_normalize=False，raw=False）
  N    = 包装词剥离 + 标题编号归一
  NR   = N + 短查询原始查询标题重排（heading_raw_query=True, max_features=6）
并记录 20 EN + 10 ZH 离题查询误选。

用法:
  python3 experiments/run_experiment_011.py \
      --core /path/superpowers --core /path/anthropics-skills \
      --distractors /path/claude-skills \
      --engines /path/writing-engines/engines \
      --out experiments/results_011.json
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_experiment_007 import (  # noqa: E402
    NEG_EN, NEG_ZH, SEED, install_embed_cache, summarize)
from skillseco.registry import scan  # noqa: E402
from skillseco.selector import TfidfEmbedder, select  # noqa: E402

BASE = {"body_weight": 0.7, "coverage_weight": 0.1,
        "body_floor_scale": 0.6, "heading_weight": 0.30,
        "heading_top_k": 120, "heading_min_score": 0.3,
        "extended_concepts": True, "budget_chars": 40000,
        "heading_raw_query": False, "allow_oversize_single": False}
ARMS = {
    "A010": {**BASE, "strip_wrapper": False, "heading_normalize": False},
    "N": {**BASE, "strip_wrapper": True, "heading_normalize": True},
    "NR": {**BASE, "strip_wrapper": True, "heading_normalize": True,
           "heading_raw_query": True},
    "NR250": {**BASE, "strip_wrapper": True, "heading_normalize": True,
              "heading_raw_query": True, "heading_top_k": 250},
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

    result = {"meta": {"seed": SEED,
                       "note": "in-sample 73 diagnostic tasks; historical "
                               "experiments pin wrapper/heading flags off."},
              "tiers": {}, "negatives": {}}
    for tier in ("250", "524"):
        pop = [by_name[n] for n in manifest["tiers"][tier] if n in by_name]
        avail = [t for t in tasks if tier in t["tiers"] and t["gold"] in by_name]
        rows_by_arm = {}
        for arm, kw in ARMS.items():
            rows = []
            for t in avail:
                r = select(t["task"], pop,
                           embedder=TfidfEmbedder(cross_lingual=True),
                           use_fulfillment_memory=False, body_aware=True,
                           cross_lingual=True, seed=SEED, **kw)
                comp = [c["skill"] for c in r["composition"]]
                rows.append({
                    "task_id": t["id"], "source": t["source"],
                    "gold": t["gold"], "picks": comp,
                    "gold_hit": t["gold"] in comp,
                    "top1_hit": bool(comp) and comp[0] == t["gold"],
                    "empty": not comp,
                    "activation_chars": r["activation_chars"],
                })
            summary = summarize(rows)
            summary["by_source"] = {
                src: summarize([x for x in rows if x["source"] == src])
                for src in sorted({x["source"] for x in rows})}
            result["tiers"].setdefault(tier, {})[arm] = summary
            rows_by_arm[arm] = rows
        result["tiers"][tier]["_rows"] = rows_by_arm

        result["negatives"][tier] = {}
        for arm, kw in ARMS.items():
            en_sel = sum(bool(select(
                q, pop, embedder=TfidfEmbedder(cross_lingual=True),
                use_fulfillment_memory=False, body_aware=True,
                cross_lingual=True, seed=SEED, **kw)["composition"])
                for q in NEG_EN)
            zh_sel = sum(bool(select(
                q, pop, embedder=TfidfEmbedder(cross_lingual=True),
                use_fulfillment_memory=False, body_aware=True,
                cross_lingual=True, seed=SEED, **kw)["composition"])
                for q in NEG_ZH)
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
                  f"empty={s['empty']} neg_en={neg['en_selected']}/{neg['en_total']} "
                  f"neg_zh={neg['zh_selected']}/{neg['zh_total']}")
            for src, ss in s["by_source"].items():
                print(f"   {src} n={ss['n']} exp={ss['exposure']} top1={ss['top1']}")
    print("written", args.out)


if __name__ == "__main__":
    main()
