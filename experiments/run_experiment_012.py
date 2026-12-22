#!/usr/bin/env python3
"""Exp012: holdout validation of the Exp007-011 tuned selector.

Criteria pre-registered in EXPERIMENT_012_PREREGISTRATION.md (committed
before this runner existed). Population = owner's custom-skills (92).
Gold skills are disjoint from tasks_006 golds (the tuning set).
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import scan  # noqa: E402
from skillseco.selector import TfidfEmbedder, select  # noqa: E402

SEED = 20261222
NEG_EN = ["Book a flight to Tokyo next Friday morning",
          "What is the weather forecast for tomorrow",
          "Order a pizza with extra cheese for delivery",
          "Translate this hotel reservation confirmation",
          "Find the nearest pharmacy that is still open",
          "Set a reminder to water the plants on Sunday",
          "How many calories are in a bowl of ramen",
          "Reserve a table for two at an Italian restaurant",
          "Track my package that shipped yesterday",
          "Play some jazz music in the living room"]
NEG_ZH = ["帮我订一张明天去上海的高铁票",
          "明天会下雨吗要不要带伞",
          "附近哪家火锅店评分最高",
          "帮我叫一辆去机场的车",
          "这件外套有大一号的吗",
          "提醒我下午三点开会",
          "一碗牛肉面大概多少卡路里",
          "帮我查一下快递到哪了",
          "订两张周末的电影票",
          "客厅的灯帮我关一下"]

ARMS = {
    "TUNED": {},
    "BASE": {"heading_weight": 0.0, "budget_chars": 32000,
             "strip_wrapper": False, "heading_normalize": False,
             "heading_raw_query": False, "extended_concepts": False},
    "NATIVE_PROXY": {"body_aware": False, "heading_weight": 0.0,
                     "strip_wrapper": False, "heading_normalize": False,
                     "heading_raw_query": False, "extended_concepts": False},
}


def run_arm(name, kw, tasks, pop):
    rows = []
    for t in tasks:
        r = select(t["task"], pop, embedder=TfidfEmbedder(cross_lingual=True),
                   use_fulfillment_memory=False, cross_lingual=True,
                   seed=SEED, **{"body_aware": True, **kw})
        comp = [c["skill"] for c in r["composition"]]
        rows.append({"id": t["id"], "gold": t["gold"], "lang": t["lang"],
                     "picks": comp, "hit": t["gold"] in comp,
                     "top1": bool(comp) and comp[0] == t["gold"],
                     "empty": not comp,
                     "activation_chars": r["activation_chars"]})
    neg = {}
    for label, qs in (("en", NEG_EN), ("zh", NEG_ZH)):
        refused = 0
        for q in qs:
            r = select(q, pop, embedder=TfidfEmbedder(cross_lingual=True),
                       use_fulfillment_memory=False, cross_lingual=True,
                       seed=SEED, **{"body_aware": True, **kw})
            refused += 0 if r["composition"] else 1
        neg[label] = {"refused": refused, "total": len(qs)}
    summary = {
        "n": len(rows),
        "exposure": round(sum(r["hit"] for r in rows) / len(rows), 3),
        "top1": round(sum(r["top1"] for r in rows) / len(rows), 3),
        "empty": sum(r["empty"] for r in rows),
        "median_activation_chars": int(statistics.median(
            r["activation_chars"] for r in rows)),
        "negatives": neg,
        "refusal_rate": round(
            (neg["en"]["refused"] + neg["zh"]["refused"]) / 20, 3),
    }
    return summary, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--population", required=True,
                    help="path to custom-skills root")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    here = Path(__file__).parent
    tasks = [json.loads(l) for l in
             (here / "tasks_012_holdout.jsonl").read_text(
                 encoding="utf-8").splitlines() if l.strip()]
    tuning_golds = {json.loads(l)["gold"] for l in
                    (here / "tasks_006.jsonl").read_text(
                        encoding="utf-8").splitlines() if l.strip()}
    overlap = {t["gold"] for t in tasks} & tuning_golds
    assert not overlap, f"holdout golds overlap tuning set: {overlap}"
    pop = [s for s in scan([args.population])["skills"]
           if s.status == "active"]
    names = {s.name for s in pop}
    missing = {t["gold"] for t in tasks} - names
    assert not missing, f"golds not in population: {missing}"
    native_listing = sum(len(s.name) + len(s.description or "")
                         for s in pop)
    result = {"meta": {"seed": SEED, "population_size": len(pop),
                       "native_listing_chars": native_listing,
                       "preregistration":
                           "EXPERIMENT_012_PREREGISTRATION.md"},
              "arms": {}, "rows": {}}
    for name, kw in ARMS.items():
        summary, rows = run_arm(name, kw, tasks, pop)
        summary["net_saving_vs_native_listing"] = (
            native_listing - summary["median_activation_chars"])
        result["arms"][name] = summary
        result["rows"][name] = rows
        print(name, json.dumps(summary, ensure_ascii=False))
    print("native_listing_chars", native_listing, "population", len(pop))
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False,
                                          indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
