#!/usr/bin/env python3
"""优化 009：标题候选池 40→120 与扩展跨语言概念词表的消融。

在 73 题重建基准上对比：
  A008 = 008 默认（heading_top_k=40, extended_concepts=False）
  K    = 仅标题候选池 120
  C    = 仅扩展概念词表（crosslingual.CONCEPTS_EXTRA）
  CK   = 两者同时（009 新默认）
另记录 20 EN + 10 ZH 离题查询误选。

注意：73 题为 in-sample；历史冻结实验（006/007/008/diagnose）已显式固定旧参数
以保持可复现。本脚本仅用本地 TF-IDF，无外部服务。

用法:
  python3 experiments/run_experiment_009.py \
      --core /path/superpowers --core /path/anthropics-skills \
      --distractors /path/claude-skills \
      --engines /path/writing-engines/engines \
      --out experiments/results_009.json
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
        "heading_min_score": 0.3, "heading_raw_query": False,
        "budget_chars": 32000, "strip_wrapper": False,
        "heading_normalize": False, "allow_oversize_single": False}
ARMS = {
    "A008": {**BASE, "heading_top_k": 40, "extended_concepts": False},
    "K": {**BASE, "heading_top_k": 120, "extended_concepts": False},
    "C": {**BASE, "heading_top_k": 40, "extended_concepts": True},
    "CK": {**BASE, "heading_top_k": 120, "extended_concepts": True},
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
                               "experiments pin extended_concepts=False."},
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
