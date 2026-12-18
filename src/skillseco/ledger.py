"""Fulfillment ledger: the hereditary record of the ecosystem.

Every task run records which composition was activated, the outcome, and
the review burden. Gains and regressions are reported side by side —
research on skill libraries found hundreds of regressions hiding behind
aggregate gains, and no library with zero regressions. A ledger that
only reports gains is marketing, not accounting.

The ledger follows the person, not the host: plain JSONL, no server.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

OUTCOMES = ("success", "partial", "failure", "negative_transfer")
_RANK = {"negative_transfer": 0, "failure": 1, "partial": 2, "success": 3}
# Signed fulfillment value per run, split equally across the composition
# (equal-split credit; Shapley-style marginal credit is the planned upgrade).
_VALUE = {"success": 1.0, "partial": 0.3, "failure": -0.5, "negative_transfer": -1.0}


def classify(entry: dict) -> str:
    """gain | regression | neutral, against the recorded baseline if present."""
    outcome = entry["outcome"]
    baseline = entry.get("baseline_outcome")
    if baseline in _RANK:
        if _RANK[outcome] > _RANK[baseline]:
            return "gain"
        if _RANK[outcome] < _RANK[baseline]:
            return "regression"
        return "neutral"
    if outcome == "success":
        return "gain"
    if outcome == "negative_transfer":
        return "regression"
    return "neutral"


class Ledger:
    def __init__(self, path):
        self.path = Path(path).expanduser()

    def record(self, task: str, composition: list, outcome: str,
               review_burden: float | None = None, baseline_outcome: str | None = None,
               context_chars: int | None = None, note: str = "",
               exploration: bool = False) -> dict:
        if outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {OUTCOMES}, got {outcome!r}")
        if baseline_outcome is not None and baseline_outcome not in OUTCOMES:
            raise ValueError(f"baseline_outcome must be one of {OUTCOMES}")
        if review_burden is not None and not (0 <= review_burden <= 5):
            raise ValueError("review_burden is a 0-5 scale")
        if not task or not composition:
            raise ValueError("task and composition are required")
        ts = datetime.now(timezone.utc).isoformat()
        entry = {
            "id": hashlib.sha256(f"{ts}|{task}|{composition}".encode()).hexdigest()[:12],
            "ts": ts, "task": task, "composition": list(composition),
            "outcome": outcome, "baseline_outcome": baseline_outcome,
            "review_burden": review_burden, "context_chars": context_chars,
            "exploration": exploration, "note": note,
        }
        entry["class"] = classify(entry)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def entries(self) -> list:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines() if line.strip()]

    def report(self) -> dict:
        """Dual gain/regression report plus per-skill and per-composition credit."""
        entries = self.entries()
        per_skill = defaultdict(lambda: {"runs": 0, "success": 0, "failure": 0,
                                         "negative_transfer": 0, "gains": 0,
                                         "regressions": 0, "credit": 0.0,
                                         "review_burden_sum": 0.0, "review_burden_n": 0})
        per_combo = defaultdict(lambda: {"runs": 0, "success": 0, "gains": 0, "regressions": 0})
        gains = regressions = neutral = 0
        for e in entries:
            cls = e.get("class") or classify(e)
            gains += cls == "gain"
            regressions += cls == "regression"
            neutral += cls == "neutral"
            combo = tuple(e["composition"])
            pc = per_combo[combo]
            pc["runs"] += 1
            pc["success"] += e["outcome"] == "success"
            pc["gains"] += cls == "gain"
            pc["regressions"] += cls == "regression"
            share = _VALUE[e["outcome"]] / max(1, len(combo))
            for name in combo:
                ps = per_skill[name]
                ps["runs"] += 1
                ps["success"] += e["outcome"] == "success"
                ps["failure"] += e["outcome"] == "failure"
                ps["negative_transfer"] += e["outcome"] == "negative_transfer"
                ps["gains"] += cls == "gain"
                ps["regressions"] += cls == "regression"
                ps["credit"] += share
                if e.get("review_burden") is not None:
                    ps["review_burden_sum"] += e["review_burden"]
                    ps["review_burden_n"] += 1
        for ps in per_skill.values():
            ps["credit"] = round(ps["credit"], 3)
            ps["success_rate"] = round(ps["success"] / ps["runs"], 3) if ps["runs"] else None
            ps["avg_review_burden"] = (round(ps["review_burden_sum"] / ps["review_burden_n"], 2)
                                       if ps["review_burden_n"] else None)
            del ps["review_burden_sum"], ps["review_burden_n"]
        n = len(entries)
        return {
            "runs": n,
            "gains": gains, "regressions": regressions, "neutral": neutral,
            "gain_rate": round(gains / n, 3) if n else None,
            "regression_rate": round(regressions / n, 3) if n else None,
            "net": gains - regressions,
            "per_skill": dict(per_skill),
            "per_composition": [{"composition": list(k), **v} for k, v in
                                sorted(per_combo.items(), key=lambda kv: -kv[1]["runs"])],
        }
