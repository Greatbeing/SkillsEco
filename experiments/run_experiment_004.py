#!/usr/bin/env python3
"""Experiment 004 runner: cross-lingual lexical repair vs baseline.

Protocol: docs/EXPERIMENT_004.md (preregistered). Dataset is
downloaded read-only data, never installed/executed:

  git clone --depth 1 https://github.com/obra/superpowers
  git clone --depth 1 https://github.com/anthropics/skills
  git clone --depth 1 https://github.com/alirezarezvani/claude-skills
  git clone --depth 1 https://github.com/Greatbeing/writing-engines

Usage: python3 experiments/run_experiment_004.py \
    --core /path/superpowers --core /path/anthropics-skills \
    --distractors /path/claude-skills \
    --engines /path/writing-engines/engines \
    --out experiments/results_004.json
"""
import argparse
import json
import math
import random
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from skillseco import crosslingual  # noqa: E402
from skillseco.registry import scan  # noqa: E402
from skillseco.selector import TfidfEmbedder  # noqa: E402

SEED = 20261221
BODY_WEIGHT = 0.7
FLOOR = 0.07  # shipped scaled relevance floor (0.10 * 0.7)


class Index:
    """TF-IDF over a feature function; query may supply raw counts
    (for fractional expansion weights)."""

    def __init__(self, docs, feature_fn):
        self.feature_fn = feature_fn
        counters = [Counter(feature_fn(d)) for d in docs]
        df = Counter()
        for c in counters:
            df.update(c.keys())
        n = max(1, len(docs))
        self.idf = {t: math.log((n + 1) / (c + 1)) + 1.0
                    for t, c in df.items()}
        self.vecs = [self._vec(c) for c in counters]

    def _vec(self, counts):
        vec = {t: (1 + math.log(c)) * self.idf.get(t, 1.0)
               for t, c in counts.items() if c > 0}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    def scores(self, query_counts):
        q = self._vec(query_counts)
        return [sum(v * vec.get(t, 0.0) for t, v in q.items())
                for vec in self.vecs]


def arm_indexes(pop, arm):
    meta = [f"{s.name} {s.trigger_description} {' '.join(s.triggers)}"
            for s in pop]
    bodies = [s.body for s in pop]
    fn = (TfidfEmbedder._features if arm == "A0"
          else crosslingual.features)
    return Index(meta, fn), Index(bodies, fn)


def query_counts(task, arm, weight):
    if arm == "A0":
        return Counter(TfidfEmbedder._features(task))
    if arm == "A1":
        return Counter(crosslingual.features(task))
    return crosslingual.expand_query(task, weight)


def metrics(rows):
    if not rows:
        return {"n": 0}
    return {
        "n": len(rows),
        "hit@1": round(statistics.mean(r["rank"] == 1 for r in rows), 3),
        "hit@5": round(statistics.mean(r["rank"] <= 5 for r in rows), 3),
        "mrr@10": round(statistics.mean(
            1 / r["rank"] if r["rank"] <= 10 else 0 for r in rows), 3),
        "false_top1": round(statistics.mean(r["rank"] != 1 for r in rows), 3),
        "abstain": round(statistics.mean(
            r["top_score"] < FLOOR for r in rows), 3),
        "wrong_lang_top1": round(statistics.mean(
            r["wrong_lang"] for r in rows), 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", action="append", required=True)
    ap.add_argument("--distractors", required=True)
    ap.add_argument("--engines", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    core = scan(args.core)["skills"]
    engines = scan([args.engines])["skills"]
    pop = scan(args.core + [args.distractors, args.engines])["skills"]
    pop = [s for s in pop if s.status == "active"]
    names = [s.name for s in pop]
    engine_names = {s.name for s in engines}
    han_desc = {s.name: len(re.findall(r"[\u4e00-\u9fff]",
                                       s.trigger_description)) > 20
                for s in pop}

    def split_of(skill_names, seed):
        ordered = sorted(skill_names)
        random.Random(seed).shuffle(ordered)
        return {n: ("calibration" if i < len(ordered) // 2 else "heldout")
                for i, n in enumerate(ordered)}

    core_split = split_of([s.name for s in core], SEED)
    engine_split = split_of(sorted(engine_names), SEED + 1)

    tasks = []
    tasks_path = Path(__file__).with_name("tasks_004.jsonl")
    for line in tasks_path.read_text(encoding="utf-8").splitlines():
        t = json.loads(line)
        split_map = engine_split if t["skill"] in engine_names else core_split
        tasks.append({**t, "split": split_map[t["skill"]]})
    # Same-language English controls: Exp 002 construction.
    for s in core:
        desc = re.split(r"(?<=[.!?])\s", s.trigger_description.strip())[0]
        desc = re.sub(re.escape(s.name), "", desc, flags=re.I).strip()
        if len(desc.split()) >= 4:
            tasks.append({"kind": "en_control", "skill": s.name,
                          "task": desc, "split": core_split[s.name]})

    indexes = {arm: arm_indexes(pop, arm) for arm in ("A0", "A1", "A2")}

    def run(task, arm, weight=1.0):
        meta_idx, body_idx = indexes[arm]
        qc = query_counts(task["task"], arm, weight)
        ms = meta_idx.scores(qc)
        bs = body_idx.scores(qc)
        combined = [(1 - BODY_WEIGHT) * m + BODY_WEIGHT * b
                    for m, b in zip(ms, bs)]
        order = sorted(range(len(names)),
                       key=lambda i: (-combined[i], names[i]))
        gold = names.index(task["skill"])
        rank = order.index(gold) + 1
        top = order[0]
        gold_zh = task["skill"] in engine_names
        family_rank = min((order.index(i) + 1 for i in range(len(names))
                           if names[i] in engine_names), default=None)
        return {"rank": rank, "top1": names[top],
                "top_score": round(combined[top], 4),
                "wrong_lang": han_desc[names[top]] != gold_zh,
                "family_rank": family_rank}

    # Calibration: choose expansion weight on pooled cross-lingual hit@5.
    cal_cross = [t for t in tasks if t["split"] == "calibration"
                 and t["kind"] in ("zh_en", "en_zh")]
    cal_by_weight = {}
    for w in (0.5, 1.0):
        rs = [run(t, "A2", w) for t in cal_cross]
        cal_by_weight[w] = statistics.mean(r["rank"] <= 5 for r in rs)
    weight = max(sorted(cal_by_weight), key=lambda w: cal_by_weight[w])

    rows = []
    for t in tasks:
        rows.append({**t, "arms": {arm: run(t, arm, weight)
                                   for arm in ("A0", "A1", "A2")}})

    def group(split, kinds):
        return [r for r in rows if r["split"] == split
                and r["kind"] in kinds]

    summary = {}
    for split in ("calibration", "heldout"):
        for label, kinds in [
                ("zh_en", ("zh_en",)), ("en_zh", ("en_zh",)),
                ("cross_pooled", ("zh_en", "en_zh")),
                ("en_control", ("en_control",)),
                ("zh_control", ("zh_control",)),
                ("control_pooled", ("en_control", "zh_control"))]:
            sub = group(split, kinds)
            summary[f"{split}/{label}"] = {
                arm: metrics([r["arms"][arm] for r in sub])
                for arm in ("A0", "A1", "A2")}
            if label == "en_zh":
                for arm in ("A0", "A1", "A2"):
                    fam = [r["arms"][arm]["family_rank"] for r in sub]
                    summary[f"{split}/{label}"][arm]["family_hit@5"] = \
                        round(statistics.mean(f <= 5 for f in fam), 3)

    out = {"seed": SEED, "population": len(pop),
           "core_skills": len(core), "engines": len(engine_names),
           "chosen_weight": weight,
           "calibration_cross_hit5_by_weight": {
               str(k): round(v, 3) for k, v in cal_by_weight.items()},
           "summary": summary, "rows": rows}
    Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False),
                              encoding="utf-8")
    print(json.dumps({k: out[k] for k in
                      ("population", "core_skills", "engines",
                       "chosen_weight",
                       "calibration_cross_hit5_by_weight", "summary")},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
