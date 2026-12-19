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

# Contextual credit (frozen 2026-12-18 after the controlled experiment:
# global seed credit squeezed into unrelated tasks, B-A=-0.125/task).
# Credit is a conditional quantity, not an intrinsic skill property.
# Same task_type spends at full value, adjacent types at half, unrelated
# types at zero; unknown context is discounted, never treated as
# all-context evidence. Weights are pre-registered; do not tune post hoc.
ADJACENT_TASK_TYPES = {
    "research": {"review", "write"},
    "review": {"research", "build"},
    "build": {"review", "ops"},
    "write": {"research", "visual"},
    "visual": {"write"},
    "ops": {"build", "review"},
}
UNKNOWN_CONTEXT_WEIGHT = 0.25
TASK_TYPES = ("research", "build", "review", "write", "visual", "ops")
SEED_WEIGHT = 0.5        # seed records count at half from day one
SEED_EXPIRED_WEIGHT = 0.1  # tie-break level once real evidence exists
SEED_EXPIRY_REAL_RUNS = 20


def is_seed(entry: dict) -> bool:
    return bool(entry.get("seed")) or str(entry.get("note", "")).startswith("seeded")


def seed_weight(entries: list) -> float:
    """Seed credit decays once real evidence exists: >=20 real runs or
    the first regression (pre-registered disposition, 2026-12-18)."""
    real = [e for e in entries if not is_seed(e)]
    if len(real) >= SEED_EXPIRY_REAL_RUNS:
        return SEED_EXPIRED_WEIGHT
    if any((e.get("class") or classify(e)) == "regression" for e in entries):
        return SEED_EXPIRED_WEIGHT
    return SEED_WEIGHT


def context_weight(entry: dict, task_type: str | None = None,
                   host_model: str | None = None) -> float:
    if task_type is None:
        w = 1.0
    else:
        et = entry.get("task_type")
        if not et:
            w = UNKNOWN_CONTEXT_WEIGHT
        elif et == task_type:
            w = 1.0
        elif et in ADJACENT_TASK_TYPES.get(task_type, set()):
            w = 0.5
        else:
            w = 0.0
    if host_model is not None:
        eh = entry.get("host_model")
        if not eh:
            w *= 0.75
        elif eh != host_model:
            w *= 0.5
    return w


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
    def __init__(self, path, annotations_path=None):
        self.path = Path(path).expanduser()
        # Context annotations live beside the ledger, append-only in spirit:
        # old entries are never edited; a later, better task_type label is
        # recorded as an annotation {entry_id: {task_type, reason}} and
        # applied on read (auto-record protocol, effective 2026-12-19).
        self.annotations_path = (Path(annotations_path).expanduser()
                                 if annotations_path else
                                 self.path.with_name("ledger-annotations.json"))

    def record(self, task: str, composition: list, outcome: str,
               review_burden: float | None = None, baseline_outcome: str | None = None,
               context_chars: int | None = None, note: str = "",
               exploration: bool = False, task_type: str | None = None,
               host_model: str | None = None, elapsed_min: float | None = None,
               risk_note: str = "", seed: bool = False) -> dict:
        """Record one fulfillment run.

        Objective-vector fields (report the vector, never a blended U
        until weights are calibrated on real runs): Q=outcome/baseline,
        T=elapsed_min (person-minutes), C=context_chars,
        L=review_burden (cognitive-burden proxy), R=risk_note
        (realized risk only, no ex-ante scoring)."""
        if outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {OUTCOMES}, got {outcome!r}")
        if baseline_outcome is not None and baseline_outcome not in OUTCOMES:
            raise ValueError(f"baseline_outcome must be one of {OUTCOMES}")
        if review_burden is not None and not (0 <= review_burden <= 5):
            raise ValueError("review_burden is a 0-5 scale")
        if elapsed_min is not None and elapsed_min < 0:
            raise ValueError("elapsed_min must be >= 0")
        if context_chars is not None and context_chars < 0:
            raise ValueError("context_chars must be >= 0")
        if not task or not composition:
            raise ValueError("task and composition are required")
        if task_type is not None and task_type not in TASK_TYPES:
            raise ValueError(f"task_type must be one of {TASK_TYPES}")
        ts = datetime.now(timezone.utc).isoformat()
        entry = {
            "id": hashlib.sha256(f"{ts}|{task}|{composition}".encode()).hexdigest()[:12],
            "ts": ts, "task": task, "composition": list(composition),
            "outcome": outcome, "baseline_outcome": baseline_outcome,
            "review_burden": review_burden, "context_chars": context_chars,
            "exploration": exploration, "note": note,
            "task_type": task_type, "host_model": host_model,
            "elapsed_min": elapsed_min, "risk_note": risk_note,
            "seed": bool(seed),
        }
        entry["class"] = classify(entry)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def annotations(self) -> dict:
        if not self.annotations_path.exists():
            return {}
        data = json.loads(self.annotations_path.read_text())
        return data if isinstance(data, dict) else {}

    def entries(self) -> list:
        if not self.path.exists():
            return []
        rows = [json.loads(line) for line in self.path.read_text().splitlines() if line.strip()]
        ann = self.annotations()
        for e in rows:
            a = ann.get(e.get("id"))
            if a and a.get("task_type") in TASK_TYPES:
                e["task_type_original"] = e.get("task_type")
                e["task_type"] = a["task_type"]
                e["task_type_annotated"] = a.get("reason", "")
        return rows

    def contextual_credit(self, task_type: str | None = None,
                          host_model: str | None = None) -> dict:
        """Per-skill credit shrunk by context similarity and seed decay.

        This is what the selector spends. Global credit (report) remains
        for accounting; spending it unconditionally was falsified."""
        entries = self.entries()
        sw = seed_weight(entries)
        out = {}
        for e in entries:
            w = context_weight(e, task_type, host_model)
            if is_seed(e):
                w *= sw
            share = _VALUE[e["outcome"]] / max(1, len(e["composition"])) * w
            for name in e["composition"]:
                slot = out.setdefault(name, {"credit": 0.0, "runs": 0,
                                             "contextual_runs": 0.0})
                slot["credit"] += share
                slot["runs"] += 1
                slot["contextual_runs"] += w
        for slot in out.values():
            slot["credit"] = round(slot["credit"], 3)
            slot["contextual_runs"] = round(slot["contextual_runs"], 3)
        return out

    def report(self) -> dict:
        """Dual gain/regression report plus per-skill and per-composition credit."""
        entries = self.entries()
        per_skill = defaultdict(lambda: {"runs": 0, "success": 0, "failure": 0,
                                         "negative_transfer": 0, "gains": 0,
                                         "regressions": 0, "credit": 0.0,
                                         "review_burden_sum": 0.0, "review_burden_n": 0})
        per_combo = defaultdict(lambda: {"runs": 0, "success": 0, "gains": 0, "regressions": 0})
        gains = regressions = neutral = 0
        sw = seed_weight(entries)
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
            if is_seed(e):
                share *= sw  # seed credit is discounted in accounting too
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
        real = [e for e in entries if not is_seed(e)]
        def _agg(key):
            vals = [e[key] for e in entries if e.get(key) is not None]
            return {"n": len(vals),
                    "mean": round(sum(vals) / len(vals), 2) if vals else None,
                    "total": round(sum(vals), 2) if vals else None}
        objective = {
            "Q_outcome_value": {"mean": round(sum(_VALUE[e["outcome"]] for e in entries) / n, 3) if n else None,
                                "gains": gains, "regressions": regressions},
            "T_elapsed_min": _agg("elapsed_min"),
            "C_context_chars": _agg("context_chars"),
            "L_review_burden": _agg("review_burden"),
            "R_risk": {"risk_notes": sum(1 for e in entries if e.get("risk_note")),
                       "negative_transfer": sum(1 for e in entries if e["outcome"] == "negative_transfer")},
            "note": "report the vector; no blended U until weights are calibrated",
        }
        return {
            "objective_vector": objective,
            "evidence_progress": {
                "total_runs": n, "seed_runs": n - len(real),
                "real_runs": len(real), "target_real_runs": SEED_EXPIRY_REAL_RUNS,
                "real_runs_remaining": max(0, SEED_EXPIRY_REAL_RUNS - len(real)),
                "has_regression": regressions > 0,
                "seed_weight": sw,
                "retest_ready": len(real) >= SEED_EXPIRY_REAL_RUNS and regressions > 0,
            },
            "runs": n,
            "gains": gains, "regressions": regressions, "neutral": neutral,
            "gain_rate": round(gains / n, 3) if n else None,
            "regression_rate": round(regressions / n, 3) if n else None,
            "net": gains - regressions,
            "per_skill": dict(per_skill),
            "per_composition": [{"composition": list(k), **v} for k, v in
                                sorted(per_combo.items(), key=lambda kv: -kv[1]["runs"])],
        }
