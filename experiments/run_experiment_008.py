#!/usr/bin/env python3
"""优化 008：markdown 标题重排消融。

在 007 的 73 题重建基准上对比：
  B0  = 007 之前基线（body .7 / coverage 0 / floor .7 / heading 0）
  B1  = 007 候选默认（coverage .1 / floor .6 / heading 0）
  H15/H30/H45 = B1 + heading_weight .15/.30/.45（heading_top_k=40）
并记录 20 EN + 10 ZH 离题查询的误选代价。

注意：73 题已用于诊断，属 in-sample；权重最终应固定在 calibration split，
再用新题集验证。`install_embed_cache` 仅在本脚本过程中缓存向量，不改变结果。

用法:
  python3 experiments/run_experiment_008.py \
      --core /path/superpowers --core /path/anthropics-skills \
      --distractors /path/claude-skills \
      --engines /path/writing-engines/engines \
      --out experiments/results_008.json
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

ARMS = {
    "B0": {"body_weight": 0.7, "coverage_weight": 0.0,
           "body_floor_scale": 0.7, "heading_weight": 0.0,
           "extended_concepts": False},
    "B1": {"body_weight": 0.7, "coverage_weight": 0.1,
           "body_floor_scale": 0.6, "heading_weight": 0.0,
           "extended_concepts": False},
    "H15": {"body_weight": 0.7, "coverage_weight": 0.1,
            "body_floor_scale": 0.6, "heading_weight": 0.15,
            "heading_top_k": 40, "heading_min_score": 0.0,
            "extended_concepts": False},
    "H15g03": {"body_weight": 0.7, "coverage_weight": 0.1,
               "body_floor_scale": 0.6, "heading_weight": 0.15,
               "heading_top_k": 40, "heading_min_score": 0.3,
               "extended_concepts": False},
    "H22g03": {"body_weight": 0.7, "coverage_weight": 0.1,
               "body_floor_scale": 0.6, "heading_weight": 0.22,
               "heading_top_k": 40, "heading_min_score": 0.3,
               "extended_concepts": False},
    "H30g03": {"body_weight": 0.7, "coverage_weight": 0.1,
               "body_floor_scale": 0.6, "heading_weight": 0.30,
               "heading_top_k": 40, "heading_min_score": 0.3,
               "extended_concepts": False},
    "H15g05": {"body_weight": 0.7, "coverage_weight": 0.1,
               "body_floor_scale": 0.6, "heading_weight": 0.15,
               "heading_top_k": 40, "heading_min_score": 0.5,
               "extended_concepts": False},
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
                       "note": "in-sample 73 diagnostic tasks; heading weight must "
                               "be frozen on calibration before a heldout claim."},
              "tiers": {}, "negatives": {}}
    for tier in ("250", "524"):
        names = [n for n in manifest["tiers"][tier] if n in by_name]
        pop = [by_name[n] for n in names]
        avail = [t for t in tasks if tier in t["tiers"] and t["gold"] in by_name]
        rows_by_arm = {}
        for arm, kw in ARMS.items():
            rows = []
            for t in avail:
                r = select(t["task"], pop,
                           embedder=TfidfEmbedder(cross_lingual=True),
                           use_fulfillment_memory=False, body_aware=True,
                           cross_lingual=True, seed=SEED,
                           allow_oversize_single=False, budget_chars=32000,
                           heading_raw_query=False, strip_wrapper=False,
                           heading_normalize=False, **kw)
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
                cross_lingual=True, seed=SEED,
                allow_oversize_single=False, budget_chars=32000,
                heading_raw_query=False, strip_wrapper=False,
                heading_normalize=False, **kw)["composition"])
                for q in NEG_EN)
            zh_sel = sum(bool(select(
                q, pop, embedder=TfidfEmbedder(cross_lingual=True),
                use_fulfillment_memory=False, body_aware=True,
                cross_lingual=True, seed=SEED,
                allow_oversize_single=False, budget_chars=32000,
                heading_raw_query=False, strip_wrapper=False,
                heading_normalize=False, **kw)["composition"])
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
