#!/usr/bin/env python3
"""诊断 007：选择器误差拆分（检索/排序/阈值/组合门槛）。

不改变产品逻辑：只复算并记录 shipped `select()` 的完整排名、分数边距、
阈值状态与失败类型。公共数据集可精确重建（Exp004 的 162 个 heldout
排名逐条校验一致）；owner 的 91 技能不可得，因此 Exp006 主集只对
目标技能可得的 15 题做近似复跑，其余用冻结记录做失败拆分。

用法:
  python3 experiments/diagnose_007.py \
      --core /path/superpowers --core /path/anthropics-skills \
      --distractors /path/claude-skills \
      --engines /path/writing-engines/engines \
      --out experiments/diagnostic_007.json
"""
import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skillseco.registry import _infer_family, scan  # noqa: E402
from skillseco.selector import TfidfEmbedder, select  # noqa: E402

SEED = 20261221
BODY_WEIGHT = 0.7
SHIPPED_THRESHOLD = max(0.08, 0.10) * BODY_WEIGHT  # select() 的 eff_threshold


def rank_order(scores, names):
    return sorted(range(len(names)), key=lambda i: (-scores[i], names[i]))


class TierIndex:
    """精确复刻 select() 的词面打分：metadata 与 body 各一套 TF-IDF。"""

    def __init__(self, pop):
        self.pop = pop
        self.names = [s.name for s in pop]
        meta_docs = [f"{s.name} {s.trigger_description} {' '.join(s.triggers)}"
                     for s in pop]
        self.meta = TfidfEmbedder(cross_lingual=True)
        self.meta_vecs = self.meta.embed(meta_docs)
        self.body = TfidfEmbedder(cross_lingual=True)
        self.body_vecs = self.body.embed([s.body or "" for s in pop])

    def score(self, task):
        qm = self.meta.embed_query(task)
        qb = self.body.embed_query(task)
        ms = [self.meta.cosine(qm, v) for v in self.meta_vecs]
        bs = [self.body.cosine(qb, v) for v in self.body_vecs]
        cs = [(1 - BODY_WEIGHT) * m + BODY_WEIGHT * b for m, b in zip(ms, bs)]
        return ms, bs, cs

    def ranks(self, scores):
        order = rank_order(scores, self.names)
        return {self.names[i]: r + 1 for r, i in enumerate(order)}


def band(rank):
    if rank == 1:
        return "1"
    if rank <= 4:
        return "2-4"
    if rank <= 10:
        return "5-10"
    if rank <= 20:
        return "11-20"
    if rank <= 50:
        return "21-50"
    return ">50"


def classify(gold, comp, gold_score, gold_rank, eff, top_raw, note):
    if not comp:
        if top_raw < eff:
            return "threshold_abstain"
        return "budget_or_other_empty"
    if comp[0] == gold:
        return "hit_top1"
    if gold in comp:
        return "hit_non_top1"
    if gold_score < eff:
        return "below_threshold"
    if gold_rank <= 4:
        return "gate_excluded"
    if gold_rank <= 20:
        return "ranking_near"
    return "retrieval_far"


def pct(x, n):
    return round(x / n, 3) if n else None


def median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return round((xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2), 4)


def orthogonal(rows):
    """候选可达性 × 绝对阈值 的正交拆分。"""
    counts = Counter()
    for r in rows:
        if r["selected"]:
            reach = "selected"
        elif r["rank_combined"] > 20:
            reach = "rank>20"
        elif r["rank_combined"] > 4:
            reach = "rank5-20"
        else:
            reach = "rank<=4"
        counts[f"{reach}/{'pass' if r['gold_passes_threshold'] else 'below_threshold'}"] += 1
    return dict(counts)


def budget_overflow(pop, rows, budget=32000):
    over = sorted(({"skill": s.name, "chars": s.chars}
                   for s in pop if s.chars > budget),
                  key=lambda x: -x["chars"])
    over_names = {o["skill"] for o in over}
    return {"budget_chars": budget, "skills_over_budget": over,
            "gold_tasks_blocked": sorted(
                {r["task_id"] for r in rows if r["gold"] in over_names})}


def summarize(rows):
    n = len(rows)
    if not n:
        return {"n": 0}
    out = {"n": n}
    for key, field in (("combined", "rank_combined"),
                       ("meta_only", "rank_meta"),
                       ("body_only", "rank_body")):
        ranks = [r[field] for r in rows]
        out[key] = {
            "recall@1": pct(sum(x <= 1 for x in ranks), n),
            "recall@4": pct(sum(x <= 4 for x in ranks), n),
            "recall@5": pct(sum(x <= 5 for x in ranks), n),
            "recall@10": pct(sum(x <= 10 for x in ranks), n),
            "recall@20": pct(sum(x <= 20 for x in ranks), n),
            "recall@50": pct(sum(x <= 50 for x in ranks), n),
            "median_rank": median(ranks),
            "bands": dict(Counter(band(x) for x in ranks)),
        }
    out["shipped_selection"] = {
        "exposure": pct(sum(r["selected"] for r in rows), n),
        "top1": pct(sum(r["top1_hit"] for r in rows), n),
        "empty": pct(sum(r["empty"] for r in rows), n),
    }
    out["failure_classes"] = dict(Counter(r["failure_class"] for r in rows))
    out["same_family_top1_on_miss"] = pct(
        sum(r["same_family_top1"] for r in rows
            if not r["selected"]), sum(not r["selected"] for r in rows))
    out["median_margin_hit"] = median(
        [r["margin_top1_gold"] for r in rows if r["selected"]])
    out["median_margin_miss_near20"] = median(
        [r["margin_top1_gold"] for r in rows
         if not r["selected"] and r["rank_combined"] <= 20])
    out["median_gold_score"] = median([r["score_gold"] for r in rows])
    out["median_top1_score"] = median([r["score_top1"] for r in rows])
    out["orthogonal"] = orthogonal(rows)
    out["threshold_diag"] = {
        "below_threshold": sum(not r["gold_passes_threshold"] for r in rows),
        "rank1_but_not_selected": sum(
            r["rank_combined"] == 1 and not r["selected"] for r in rows),
        "rank<=4_not_selected": sum(
            r["rank_combined"] <= 4 and not r["selected"] for r in rows),
        "rank<=4_below_threshold": sum(
            r["rank_combined"] <= 4 and not r["gold_passes_threshold"]
            for r in rows),
        "rank<=4_not_selected_score_in_[0.06,0.07)": sum(
            r["rank_combined"] <= 4 and not r["selected"]
            and 0.06 <= r["score_gold"] < 0.07 for r in rows),
    }
    return out


def build_available_rows(index, tasks, by_name, tier, fam):
    rows = []
    for t in tasks:
        if tier not in t["tiers"]:
            continue
        gold = t["gold"]
        if gold not in by_name:
            continue
        ms, bs, cs = index.score(t["task"])
        ranks_c = index.ranks(cs)
        ranks_m = index.ranks(ms)
        names = index.names
        top_i = rank_order(cs, names)[0]
        top_name = names[top_i]
        gold_i = names.index(gold)
        res = select(t["task"], index.pop,
                     embedder=TfidfEmbedder(cross_lingual=True),
                     use_fulfillment_memory=False,
                     body_aware=True, cross_lingual=True, seed=SEED,
                     extended_concepts=False, budget_chars=32000,
                     strip_wrapper=False, heading_normalize=False,
                     # 固定为 007 之前的基线配置，保证诊断可复现
                     body_weight=BODY_WEIGHT, coverage_weight=0.0,
                     body_floor_scale=BODY_WEIGHT,
                     heading_weight=0.0,
                     allow_oversize_single=False)
        comp = [c["skill"] for c in res["composition"]]
        selected = gold in comp
        top1_hit = bool(comp) and comp[0] == gold
        cls = classify(gold, comp, cs[gold_i], ranks_c[gold],
                       SHIPPED_THRESHOLD, max(cs), res.get("note", ""))
        rows.append({
            "tier": tier, "task_id": t["id"], "set": t["set"],
            "source": t["source"], "gold": gold, "n_pop": len(names),
            "picks": comp, "empty": not comp, "selected": selected,
            "top1_hit": top1_hit,
            "note": res.get("note", ""),
            "rank_combined": ranks_c[gold],
            "rank_meta": ranks_m[gold],
            "rank_body": index.ranks(bs)[gold],
            "score_gold": round(cs[gold_i], 4),
            "score_top1": round(cs[top_i], 4),
            "margin_top1_gold": round(cs[top_i] - cs[gold_i], 4),
            "top1": top_name,
            "same_family_top1": bool(
                fam.get(top_name) and fam.get(top_name) == fam.get(gold)
                and fam.get(top_name) != "core"),
            "gold_passes_threshold": cs[gold_i] >= SHIPPED_THRESHOLD,
            "failure_class": cls,
        })
    return rows


def validate_exp004(full_index, results_004):
    """逐条核对重建种群上的 Exp004 heldout 排名是否与冻结结果一致。"""
    names = full_index.names
    matched = total = 0
    for row in results_004["rows"]:
        if row["split"] != "heldout":
            continue
        ms, bs, cs = full_index.score(row["task"])
        order = rank_order(cs, names)
        gold_rank = order.index(names.index(row["skill"])) + 1
        # Exp004 A2 与 shipped 同为 cross_lingual 特征 + 0.3/0.7 组合；A0 词面不同，
        # 只校验 A2（以及相同特征下的 A1 排名）。
        for arm in ("A2",):
            total += 1
            if gold_rank == row["arms"][arm]["rank"]:
                matched += 1
    return {"matched": matched, "total": total}


def recorded_exp006_analysis(rows, fam):
    """对冻结的 Exp006 B 臂记录做失败拆分（无需重建种群）。"""
    prim = [r for r in rows if r["set"] == "primary"]
    out = {}
    for arm in ("A", "B"):
        for tier in ("91", "250", "524"):
            rs = [r for r in prim if r["arm"] == arm and r["tier"] == tier]
            n = len(rs)
            if not n:
                continue
            out[f"{arm}@{tier}"] = {
                "n": n,
                "exposure": pct(sum(r["gold_hit"] for r in rs), n),
                "top1": pct(sum(r["top1_hit"] for r in rs), n),
                "empty": sum(r["empty"] for r in rs),
                "wrong_picks": sum(
                    (not r["gold_hit"]) and (not r["empty"]) for r in rs),
            }
    b524 = [r for r in prim if r["arm"] == "B" and r["tier"] == "524"]
    misses = [r for r in b524 if not r["gold_hit"]]
    siblings = 0
    for r in misses:
        if r["picks"] and fam.get(r["picks"][0]) == fam.get(r["gold"]) \
                and fam.get(r["gold"]) != "core":
            siblings += 1
    out["B@524_miss_detail"] = {
        "n_miss": len(misses),
        "empty": sum(r["empty"] for r in misses),
        "wrong_pick": sum((not r["empty"]) for r in misses),
        "wrong_top1_same_family": siblings,
        "examples": tv(misses),
    }
    return out


def tv(misses):
    return [{"task_id": r["task_id"], "gold": r["gold"],
             "picks": r["picks"]} for r in misses]
    # 保留完整列表供报告引用


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", action="append", required=True)
    ap.add_argument("--distractors", required=True)
    ap.add_argument("--engines", required=True)
    ap.add_argument("--tasks", default=str(Path(__file__).with_name("tasks_006.jsonl")))
    ap.add_argument("--population", default=str(Path(__file__).with_name("population_006.json")))
    ap.add_argument("--results-006", default=str(Path(__file__).with_name("results_006.jsonl")))
    ap.add_argument("--results-004", default=str(Path(__file__).with_name("results_004.json")))
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    manifest = json.loads(Path(args.population).read_text(encoding="utf-8"))
    tasks = [json.loads(l) for l in
             Path(args.tasks).read_text(encoding="utf-8").splitlines()
             if l.strip()]
    frozen = [json.loads(l) for l in
              Path(args.results_006).read_text(encoding="utf-8").splitlines()
              if l.strip()]
    res4 = json.loads(Path(args.results_004).read_text(encoding="utf-8"))

    all_skills = scan(args.core + [args.distractors, args.engines])["skills"]
    active = [s for s in all_skills if s.status == "active"]
    by_name = {s.name: s for s in active}
    tier524_names = set(manifest["tiers"]["524"])
    fam = {n: _infer_family(n, tier524_names)
           for n in set(manifest["tiers"]["91"]) | tier524_names}
    full_index = TierIndex(active)
    validation = validate_exp004(full_index, res4)

    result = {
        "meta": {
            "seed": SEED, "body_weight": BODY_WEIGHT,
            "shipped_threshold": SHIPPED_THRESHOLD,
            "population_reconstructed": len(active),
            "own_population_missing": 91 - sum(
                1 for n in manifest["tiers"]["91"] if n in by_name),
            "note": "owner 的 91 技能不可得；公开 507 + writing-engines 17 = 524 可精确重建。",
        },
        "exp004_replication": validation,
        "tiers": {},
        "exp006_recorded": recorded_exp006_analysis(frozen, fam),
    }

    for tier in ("250", "524"):
        names = [n for n in manifest["tiers"][tier] if n in by_name]
        pop = [by_name[n] for n in names]
        index = TierIndex(pop)
        rows = build_available_rows(index, tasks, by_name, tier, fam)
        # 与冻结的 B 臂记录对照，量化缺 89 个 own 技能造成的偏差
        rec_map = {(r["tier"], r["task_id"]): r for r in frozen
                   if r["arm"] == "B"}
        agree = same_hit = same_top1 = n_cmp = 0
        agree_by_set = {}
        for st in ("primary", "secondary"):
            sub = [r for r in rows if r["set"] == st
                   and (tier, r["task_id"]) in rec_map]
            ag = sum(bool(rec_map[(tier, r["task_id"])]["gold_hit"])
                     == r["selected"] for r in sub)
            t1 = sum(rec_map[(tier, r["task_id"])]["top1_hit"]
                     == r["top1_hit"] for r in sub)
            agree_by_set[st] = {"cells": len(sub),
                               "gold_hit_agree": pct(ag, len(sub)),
                               "top1_agree": pct(t1, len(sub))}
        for r in rows:
            rec = rec_map.get((tier, r["task_id"]))
            if rec is None:
                continue
            n_cmp += 1
            if bool(rec["gold_hit"]) == r["selected"]:
                agree += 1
            if rec["gold_hit"]:
                same_hit += 1
            if rec["top1_hit"] == r["top1_hit"]:
                same_top1 += 1
        result["tiers"][tier] = {
            "n_pop": len(pop),
            "tasks_run": len(rows),
            "tasks_available_ids": [r["task_id"] for r in rows],
            "agreement_with_frozen_B": {
                "cells": n_cmp,
                "gold_hit_agree": pct(agree, n_cmp),
                "top1_agree": pct(same_top1, n_cmp),
                "by_set": agree_by_set,
            },
            "budget": budget_overflow(pop, rows),
            "rows": rows,
            "summary": {
                "all": summarize(rows),
                "by_source": {
                    src: summarize([r for r in rows if r["source"] == src])
                    for src in sorted({r["source"] for r in rows})
                },
                "by_set": {
                    st: summarize([r for r in rows if r["set"] == st])
                    for st in sorted({r["set"] for r in rows})
                },
            },
        }

    Path(args.out).write_text(
        json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    # 控制台摘要
    print("population", len(active), "exp004 replication", validation)
    for tier, block in result["tiers"].items():
        print(f"--- tier {tier}: n_pop={block['n_pop']} tasks={block['tasks_run']}")
        s = block["summary"]["all"]
        print("shipped", s["shipped_selection"], "classes", s["failure_classes"])
        for key in ("combined", "meta_only", "body_only"):
            print(key, {k: s[key][k] for k in
                        ("recall@1", "recall@4", "recall@10", "recall@20")})
    print("--- exp006 recorded")
    for k, v in result["exp006_recorded"].items():
        if k != "B@524_miss_detail":
            print(k, v)
    print("total written", args.out)


if __name__ == "__main__":
    main()
