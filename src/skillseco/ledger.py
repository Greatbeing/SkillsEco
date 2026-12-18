"""Fulfillment ledger: auditable selection-to-outcome evidence.

JSONL remains local and portable. New records distinguish selection events
from evaluation events; legacy outcome records remain readable.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

OUTCOMES = ("success", "partial", "failure", "negative_transfer")
_RANK = {"negative_transfer": 0, "failure": 1, "partial": 2, "success": 3}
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

    def _append(self, entry: dict) -> dict:
        """Append one complete JSONL event; never rewrite historical records."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n"
        with self.path.open("a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
        return entry

    def record_selection(self, task: str, selection: dict,
                         environment: dict | None = None) -> dict:
        """Persist exactly what the selector recommended and return its run_id."""
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task is required")
        if not isinstance(selection, dict):
            raise ValueError("selection must be a dictionary")
        composition = selection.get("composition", [])
        if not isinstance(composition, list):
            raise ValueError("selection composition must be a list")
        run_id = uuid.uuid4().hex
        ts = datetime.now(timezone.utc).isoformat()
        entry = {
            "event_type": "selection",
            "run_id": run_id,
            "id": run_id,
            "ts": ts,
            "task": task,
            "recommended_composition": [
                item["skill"] if isinstance(item, dict) else str(item)
                for item in composition
            ],
            "selection": selection,
            "environment": environment or {},
        }
        return self._append(entry)

    def _selection_for(self, run_id: str) -> dict:
        matches = [e for e in self.entries()
                   if e.get("event_type") == "selection" and e.get("run_id") == run_id]
        if not matches:
            raise ValueError(f"unknown run_id: {run_id}")
        if len(matches) > 1:
            raise ValueError(f"ambiguous run_id: {run_id}")
        return matches[0]

    def record(self, task: str, composition: list, outcome: str,
               review_burden: float | None = None, baseline_outcome: str | None = None,
               context_chars: int | None = None, note: str = "",
               exploration: bool = False, run_id: str | None = None,
               baseline_run_id: str | None = None,
               environment: dict | None = None,
               evaluation_source: str = "manual") -> dict:
        """Record actual execution; linked records must reference a selection event.

        composition is the ACTUAL executed composition, not the recommendation.
        Omitting run_id is supported for legacy/manual records and is labelled
        unlinked so it cannot be mistaken for a complete evidence chain.
        """
        if outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {OUTCOMES}, got {outcome!r}")
        if baseline_outcome is not None and baseline_outcome not in OUTCOMES:
            raise ValueError(f"baseline_outcome must be one of {OUTCOMES}")
        if review_burden is not None and not (0 <= review_burden <= 5):
            raise ValueError("review_burden is a 0-5 scale")
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task is required")
        if not isinstance(composition, list) or any(not isinstance(x, str) or not x for x in composition):
            raise ValueError("composition must be a list of non-empty skill names")

        selection = None
        if run_id and baseline_outcome is not None and not baseline_run_id:
            raise ValueError("baseline_outcome requires baseline_run_id for linked runs")
        if run_id:
            selection = self._selection_for(run_id)
            if selection["task"] != task:
                raise ValueError("task does not match the referenced selection run")
            if any(e.get("event_type", "evaluation") == "evaluation"
                   and e.get("run_id") == run_id for e in self.entries()):
                raise ValueError(f"run_id already has an evaluation: {run_id}")

        baseline_record = None
        if baseline_run_id:
            baseline = [e for e in self.entries()
                        if e.get("event_type", "evaluation") == "evaluation"
                        and e.get("run_id") == baseline_run_id]
            if len(baseline) != 1:
                raise ValueError(f"baseline_run_id must reference one recorded evaluation: {baseline_run_id}")
            baseline_record = baseline[0]
            if baseline_record["task"] != task:
                raise ValueError("baseline task must match the evaluated task")
            if baseline_outcome is not None and baseline_outcome != baseline_record["outcome"]:
                raise ValueError("baseline_outcome conflicts with the referenced baseline_run_id")
            baseline_outcome = baseline_record["outcome"]

        ts = datetime.now(timezone.utc).isoformat()
        record_id = hashlib.sha256(f"{ts}|{task}|{composition}|{uuid.uuid4().hex}".encode()).hexdigest()[:16]
        entry = {
            "event_type": "evaluation",
            "id": record_id,
            "run_id": run_id,
            "ts": ts,
            "task": task,
            "recommended_composition": (
                selection["recommended_composition"] if selection else None
            ),
            "composition": list(composition),
            "actual_composition": list(composition),
            "outcome": outcome,
            "baseline_outcome": baseline_outcome,
            "baseline_run_id": baseline_run_id,
            "review_burden": review_burden,
            "context_chars": context_chars,
            "exploration": exploration,
            "selection_environment": selection.get("environment", {}) if selection else {},
            "environment": environment or {},
            "evaluation_source": evaluation_source,
            "linkage": "linked" if run_id else "legacy_unlinked",
            "note": note,
        }
        entry["class"] = classify(entry)
        # Preserve historical classification for legacy records, but never
        # call a linked success an incremental gain without a linked baseline.
        if run_id and not baseline_run_id and outcome == "success":
            entry["class"] = "neutral"
        return self._append(entry)

    def entries(self) -> list:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()
                if line.strip()]

    def evaluations(self) -> list:
        """Return outcome records, including legacy records, but not selections."""
        return [e for e in self.entries()
                if e.get("event_type", "evaluation") == "evaluation" and "outcome" in e]

    def report(self) -> dict:
        """Outcome report; selection events never inflate fulfillment counts."""
        entries = self.evaluations()
        per_skill = defaultdict(lambda: {"runs": 0, "success": 0, "failure": 0,
                                         "negative_transfer": 0, "gains": 0,
                                         "regressions": 0, "credit": 0.0,
                                         "review_burden_sum": 0.0, "review_burden_n": 0})
        per_combo = defaultdict(lambda: {"runs": 0, "success": 0, "gains": 0, "regressions": 0})
        gains = regressions = neutral = 0
        linked = sum(e.get("linkage") == "linked" for e in entries)
        for e in entries:
            cls = e.get("class") or classify(e)
            gains += cls == "gain"
            regressions += cls == "regression"
            neutral += cls == "neutral"
            combo = tuple(e.get("actual_composition", e["composition"]))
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
            "linked_runs": linked,
            "unlinked_runs": n - linked,
            "selection_events": sum(e.get("event_type") == "selection" for e in self.entries()),
            "gains": gains, "regressions": regressions, "neutral": neutral,
            "gain_rate": round(gains / n, 3) if n else None,
            "regression_rate": round(regressions / n, 3) if n else None,
            "net": gains - regressions,
            "per_skill": dict(per_skill),
            "per_composition": [{"composition": list(k), **v} for k, v in
                                sorted(per_combo.items(), key=lambda kv: -kv[1]["runs"])],
        }
