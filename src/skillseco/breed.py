"""Speciation: breeding a proven composition into a new skill.

Until 2026-12-19 the ecosystem had registration, selection, fulfillment
accounting, selection-pressure proposals and a relationship network —
everything except reproduction. Compositions were assembled per task and
dissolved; the strongest complementary pair in the ledger never solidified
into a species. This module closes that ring, with three honest limits:

1. Eligibility is decided by ledger evidence, not taste: a pair may breed
   only after repeated co-occurrence gains with no co-occurrence
   regression. One lucky pairing is not heredity. Seed records never count.
2. Recombination is an authored act. This module judges eligibility,
   records lineage and renders a scaffold; a human or model still writes
   the offspring body. Nothing here claims automatic evolution.
3. An offspring must earn its niche against its parents (selection and
   execution tests, falsification lines pre-registered). A bred skill that
   never gets selected, or executes worse than its parents, is recorded
   as a failed speciation, not marketed as emergence.

Lineage is machine-readable (`parents:` frontmatter) so the selector can
apply subsumption: when an offspring is selected, its ancestors are not
co-selected — the genes are already in the room.

Consistency (v0.2): `pair_evidence(entries, min_gains)` computes `eligible`
from the caller's `min_gains`, so a pair's `eligible` flag always agrees
with `eligible_pairs(entries, min_gains)`. CLI `breed --parents` enforces
that same gate instead of rendering a scaffold for an unproven pair.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations

from .ledger import classify, is_seed

MIN_GAINS = 3  # repeated co-occurrence gains before a pair may breed


def entry_class(entry: dict) -> str:
    """Stored class, or classify on the fly for legacy rows."""
    cls = entry.get("class")
    if cls:
        return cls
    try:
        return classify(entry)
    except (KeyError, TypeError):
        return "neutral"


def pair_evidence(entries: list, min_gains: int = MIN_GAINS) -> list:
    """Co-occurrence evidence per skill pair, from real (non-seed) entries."""
    if min_gains < 1:
        raise ValueError("min_gains must be >= 1")
    gains, regressions, runs = Counter(), Counter(), Counter()
    ids = Counter(e.get('run_id') for e in entries if e.get('event_type') == 'evaluation')
    controls = {e['run_id']: e for e in entries if e.get('run_id') and
                ids[e['run_id']] == 1 and e.get('event_type') == 'evaluation' and not is_seed(e)}
    counted = set()
    for e in entries:
        if is_seed(e) or e.get("event_type") == "selection":
            continue
        comp = sorted(set(e.get("composition") or []))
        for pair in combinations(comp, 2):
            runs[pair] += 1
            cls = entry_class(e)
            base = controls.get(e.get('baseline_run_id'))
            if (cls == 'gain' and base and controls.get(e.get('run_id')) is e
                    and e.get('baseline_source') == 'linked_evaluation'
                    and base.get('outcome') == e.get('baseline_outcome')
                    and classify(e) == 'gain' and e.get('task') == base.get('task')
                    and e.get('host_model') and e['host_model'] == base.get('host_model')
                    and (e.get('environment') or {}).get('harness')
                    and e['environment']['harness'] == (base.get('environment') or {}).get('harness')
                    and not set(pair).issubset(base.get('composition') or [])
                    and (pair, e['task']) not in counted):
                counted.add((pair, e['task']))
                gains[pair] += 1
            elif cls == "regression":
                regressions[pair] += 1
    out = []
    for pair, n in runs.most_common():
        out.append({"pair": list(pair), "runs": n,
                    "gains": gains[pair], "regressions": regressions[pair],
                    "eligible": gains[pair] >= min_gains
                    and regressions[pair] == 0})
    return out


def eligible_pairs(entries: list, min_gains: int = MIN_GAINS) -> list:
    return [p for p in pair_evidence(entries, min_gains) if p["eligible"]]


def render_scaffold(name: str, parents: list, evidence: dict | None = None,
                    born: str = "") -> str:
    """Offspring SKILL.md scaffold with lineage frontmatter.

    The body is deliberately a checklist, not generated prose: which genes
    survive recombination is the author's judgment, and the scaffold forces
    that judgment to be explicit (inherited / dropped / new) so a later
    reader can audit what the offspring actually carries.
    """
    ev = evidence or {}
    lineage = (f"血统：{' × '.join(parents)} 物种形成子代"
               f"（SkillsEco {born}，账本 {ev.get('gains', '?')} 次共现 gain、"
               f"{ev.get('regressions', '?')} 次 regression）。")
    return f"""---
name: {name}
parents: {','.join(parents)}
description: TODO 一句话触发描述：适用任务、Use when...、不适用：用 <亲本或邻居>。{lineage}
---

# {name}

## 继承的基因（逐条写明来自哪个亲本、为什么保留）
- TODO

## 丢弃的基因（亲本有、子代不要的，以及丢弃理由）
- TODO

## 新性状（两个亲本都没有、组合后才出现的行为）
- TODO

## 生态位边界
- 子代主选的任务：
- 仍归亲本的任务：
- 证伪线：子代从不被选，或执行劣于亲本 → 物种形成失败，记 regression。
"""
