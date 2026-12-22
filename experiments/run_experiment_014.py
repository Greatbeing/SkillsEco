#!/usr/bin/env python3
"""Exp014: EN refusal diagnosis + repair validation.
Pre-registered in EXPERIMENT_013_014_PREREGISTRATION.md.
Fresh negatives written before any repair parameter was chosen."""
import json, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco.registry import scan
from skillseco.selector import TfidfEmbedder, select

HERE = Path(__file__).parent
POP = [s for s in scan([str(Path.home()/"workspace/custom-skills")])["skills"]
       if s.status == "active"]
HOLD = [json.loads(l) for l in (HERE/"tasks_012_holdout.jsonl").read_text().splitlines() if l.strip()]
EMB = TfidfEmbedder(cross_lingual=True)

DIAG_EN = ["Book a flight to Tokyo next Friday morning",
 "What is the weather forecast for tomorrow",
 "Order a pizza with extra cheese for delivery",
 "Translate this hotel reservation confirmation",
 "Find the nearest pharmacy that is still open",
 "Set a reminder to water the plants on Sunday",
 "How many calories are in a bowl of ramen",
 "Reserve a table for two at an Italian restaurant",
 "Track my package that shipped yesterday",
 "Play some jazz music in the living room"]
DIAG_ZH = ["帮我订一张明天去上海的高铁票","明天会下雨吗要不要带伞",
 "附近哪家火锅店评分最高","帮我叫一辆去机场的车","这件外套有大一号的吗",
 "提醒我下午三点开会","一碗牛肉面大概多少卡路里","帮我查一下快递到哪了",
 "订两张周末的电影票","客厅的灯帮我关一下"]
# Fresh validation negatives (written 2026-12-22, before repair choice)
FRESH_EN = ["What time does the grocery store close tonight",
 "How do I get to the airport by bus",
 "Is it going to snow this weekend",
 "Call a taxi for me please",
 "What is the exchange rate for euros today",
 "Find a plumber near my apartment",
 "How long should I boil an egg",
 "Book two seats for the evening movie",
 "What is the score of last night's game",
 "Turn off the bedroom lights",
 "Order flowers for my mother's birthday",
 "How far is the beach from here",
 "Check if my train is delayed",
 "What movies are playing nearby",
 "Reserve a parking spot downtown",
 "How much does a haircut cost here",
 "Find the cheapest gas station around",
 "What is my step count today",
 "Set an alarm for six thirty",
 "Where can I buy a birthday cake"]
FRESH_ZH = ["楼下超市几点关门","去机场坐几路公交车","周末会下雪吗",
 "帮我叫一辆出租车","今天欧元汇率多少","附近有没有靠谱的水管工",
 "鸡蛋要煮几分钟","订两张晚上的电影票","昨晚比赛比分多少",
 "把卧室灯关了","给妈妈订一束生日花","海边离这里多远",
 "查一下我的火车晚点没有","附近影院在放什么电影","订一个市中心停车位",
 "这里剪头发多少钱","找一家最便宜的加油站","我今天走了多少步",
 "定一个六点半的闹钟","哪里能买到生日蛋糕"]

def run(q, **kw):
    r = select(q, POP, embedder=EMB, cross_lingual=True, seed=20261222, **kw)
    comp = r["composition"]
    return comp, (comp[0].get("score") if comp else None), r

def refusal(qs, **kw):
    rows = []
    for q in qs:
        comp, score, _ = run(q, **kw)
        rows.append({"q": q, "refused": not comp,
                     "pick": comp[0]["skill"] if comp else None,
                     "top_score": score})
    return rows

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "diagnose":
    for label, qs in (("DIAG_EN", DIAG_EN), ("DIAG_ZH", DIAG_ZH)):
        rows = refusal(qs)
        print(label, "refused", sum(r["refused"] for r in rows), "/", len(rows))
        for r in rows:
            print("  ", r["refused"], r["pick"], r["top_score"], r["q"][:50])
    scores = []
    for t in HOLD:
        comp, score, _ = run(t["task"])
        scores.append((score, t["gold"] in [c["skill"] for c in comp], t["id"]))
    scores.sort(key=lambda x: (x[0] is None, x[0]))
    print("holdout top scores (lowest 12):", scores[:12])
    print("holdout median top score",
          statistics.median(s for s,_,_ in scores if s is not None))

def _one(args):
    kind, q, gold, kw = args
    comp, score, _ = run(q, **kw)
    return kind, q, gold, [c["skill"] for c in comp]

def validate():
    from multiprocessing import Pool
    jobs = []
    for arm, kw in (("base", {}), ("gate02", {"latin_min_coverage": 0.2})):
        for q in FRESH_EN: jobs.append((arm+"_en", q, None, kw))
        for q in FRESH_ZH: jobs.append((arm+"_zh", q, None, kw))
        for t in HOLD: jobs.append((arm+"_hold", t["task"], t["gold"], kw))
    with Pool(8) as pool:
        res = pool.map(_one, jobs)
    out = {}
    for arm in ("base", "gate02"):
        en = [r for r in res if r[0] == arm+"_en"]
        zh = [r for r in res if r[0] == arm+"_zh"]
        hold = [r for r in res if r[0] == arm+"_hold"]
        out[arm] = {
            "fresh_en_refusal": round(sum(not r[3] for r in en)/len(en), 3),
            "fresh_zh_refusal": round(sum(not r[3] for r in zh)/len(zh), 3),
            "holdout_exposure": round(sum(r[2] in r[3] for r in hold)/len(hold), 3),
            "holdout_empty": sum(not r[3] for r in hold),
            "en_false_picks": [(r[1], r[3]) for r in en if r[3]],
            "zh_false_picks": [(r[1], r[3]) for r in zh if r[3]],
        }
        print(arm, json.dumps(out[arm], ensure_ascii=False))
    (HERE/"results_014.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "validate":
    validate()

# Second fresh sets, written after gate parameter (0.35 idf-weighted)
# was chosen on FRESH/DIAG; these are the untouched validation.
FRESH2_EN = ["What is the temperature outside right now",
 "Order a large pepperoni pizza for tonight",
 "How do I renew my driver's license",
 "Find a dentist open on Saturdays",
 "What time is sunrise tomorrow",
 "Book a hotel room near the beach",
 "How much is a taxi to downtown",
 "Check the traffic on the highway",
 "Reserve a table for four at noon",
 "What is the nearest subway station",
 "Order groceries for delivery tomorrow",
 "How long is the flight to London",
 "Find a gym with a swimming pool",
 "What movies start after eight tonight",
 "Call the pharmacy about my prescription",
 "How do I get a refund for this ticket",
 "Book a haircut appointment for Friday",
 "What is the weather in Paris this week",
 "Find parking near the stadium",
 "Order a birthday cake for Saturday"]
FRESH2_ZH = ["现在外面多少度","订一个大号披萨今晚吃","驾照怎么换证",
 "找一家周六开门的牙科","明天几点日出","订一间海边的酒店",
 "打车到市中心多少钱","查一下高速堵不堵","订中午四个人位置",
 "最近的地铁站在哪","订明天的生鲜配送","飞伦敦要多久",
 "找一家有泳池的健身房","今晚八点后有什么电影","给药店打电话问处方",
 "这张票怎么退","约周五剪头发","巴黎这周天气怎么样",
 "找体育场附近停车场","订周六的生日蛋糕"]

def validate2():
    from multiprocessing import Pool
    jobs = []
    for arm, kw in (("base", {}), ("gate035", {"latin_min_coverage": 0.35})):
        for q in FRESH2_EN: jobs.append((arm+"_en", q, None, kw))
        for q in FRESH2_ZH: jobs.append((arm+"_zh", q, None, kw))
        for t in HOLD: jobs.append((arm+"_hold", t["task"], t["gold"], kw))
    with Pool(8) as pool:
        res = pool.map(_one, jobs)
    out = {}
    for arm in ("base", "gate035"):
        en=[r for r in res if r[0]==arm+"_en"]; zh=[r for r in res if r[0]==arm+"_zh"]
        hold=[r for r in res if r[0]==arm+"_hold"]
        out[arm]={"fresh2_en_refusal":round(sum(not r[3] for r in en)/len(en),3),
          "fresh2_zh_refusal":round(sum(not r[3] for r in zh)/len(zh),3),
          "holdout_exposure":round(sum(r[2] in r[3] for r in hold)/len(hold),3),
          "holdout_empty":sum(not r[3] for r in hold),
          "en_false_picks":[(r[1],r[3]) for r in en if r[3]]}
        print(arm, json.dumps(out[arm], ensure_ascii=False))
    (HERE/"results_014b.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))

if __name__ == "__main__" and len(sys.argv)>1 and sys.argv[1]=="validate2":
    validate2()
