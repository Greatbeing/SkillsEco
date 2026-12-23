"""Fulfillment ledger: the hereditary record of the ecosystem.

Every task run records which composition was actually activated, the
outcome, and the review burden. Gains and regressions are reported side
by side — a ledger that only reports gains is marketing, not accounting.

Evidence integrity (v0.2):
- `record_selection` persists what the selector *recommended* and returns a
  `run_id` (written by `skillseco select` by default).
- `record` persists what was *actually executed*; with `run_id` the record is
  linked to its selection event, and recommended vs actual composition stay
  distinguishable. Without `run_id` the record is explicitly unlinked.
- A linked success without any baseline is task success, not measured
  incremental gain, and is classified neutral. Unlinked legacy records keep
  their historical classification.
- Selection events never inflate fulfillment counts in the report.

The ledger follows the person, not the host: plain UTF-8 JSONL, no server.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .io_utils import read_text

OUTCOMES = ("success", "partial", "failure", "negative_transfer")
_RANK = {"negative_transfer": 0, "failure": 1, "partial": 2, "success": 3}
# Signed fulfillment value per run, split equally across the composition
# (equal-split credit; Shapley-style marginal credit is the planned upgrade).
_VALUE = {"success": 1.0, "partial": 0.3, "failure": -0.5, "negative_transfer": -1.0}
SCHEMA_VERSION = 2

# Contextual credit (frozen after a controlled experiment: global seed credit
# squeezed into unrelated tasks). Credit is a conditional quantity, not an
# intrinsic skill property. Same task_type spends at full value, adjacent
# types at half, unrelated types at zero; unknown context is discounted,
# never treated as all-context evidence. Weights are pre-registered.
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
    the first regression (pre-registered disposition)."""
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


@contextlib.contextmanager
def _locked(lock_path: Path):
    """Advisory cross-process lock for appends (Windows and POSIX)."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(lock_path, "a+b")
    try:
        handle.seek(0)
        if handle.read(1) == b"":
            handle.write(b"\0")
            handle.flush()
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        handle.close()


def _blank_stats() -> dict:
    return {"runs": 0, "success": 0, "failure": 0, "negative_transfer": 0,
            "gains": 0, "regressions": 0, "credit": 0.0,
            "review_burden_sum": 0.0, "review_burden_n": 0}


def _accumulate(ps: dict, e: dict, cls: str, share: float) -> None:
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


def _finalize(ps: dict) -> dict:
    ps["credit"] = round(ps["credit"], 3)
    ps["success_rate"] = round(ps["success"] / ps["runs"], 3) if ps["runs"] else None
    ps["avg_review_burden"] = (round(ps["review_burden_sum"] / ps["review_burden_n"], 2)
                               if ps["review_burden_n"] else None)
    del ps["review_burden_sum"], ps["review_burden_n"]
    return ps


class Ledger:
    def __init__(self, path, annotations_path=None):
        self.path = Path(path).expanduser()
        # Context annotations live beside the ledger: old entries are never
        # edited; a later, better task_type label is recorded as an annotation
        # {entry_id: {task_type, reason}} and applied on read.
        self.annotations_path = (Path(annotations_path).expanduser()
                                 if annotations_path else
                                 self.path.with_name("ledger-annotations.json"))
        self._corrupt_lines = []
        self._annotation_warning = None
        self._rows_memo = None  # (stamp, raw rows, corrupt lines) for repeat reads

    # ------------------------------------------------------------------ write
    def _append(self, entry: dict) -> dict:
        """Append one complete JSONL event; never rewrite historical records."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(entry, ensure_ascii=False) + "\n"
        lock_path = self.path.with_name(self.path.name + ".lock")
        with _locked(lock_path):
            with self.path.open("a", encoding="utf-8", newline="\n") as f:
                f.write(line)
                f.flush()
                os.fsync(f.fileno())
        return entry

    def record_selection(self, task: str, selection: dict,
                         environment: dict | None = None,
                         task_type: str | None = None,
                         host_model: str | None = None) -> dict:
        """Persist exactly what the selector recommended and return its run_id."""
        if not isinstance(task, str) or not task.strip():
            raise ValueError("task is required")
        if not isinstance(selection, dict):
            raise ValueError("selection must be a dictionary")
        composition = selection.get("composition", [])
        if not isinstance(composition, list):
            raise ValueError("selection composition must be a list")
        run_id = uuid.uuid4().hex[:16]
        entry = {
            "schema_version": SCHEMA_VERSION,
            "event_type": "selection",
            "run_id": run_id,
            "id": run_id,
            "ts": datetime.now(timezone.utc).isoformat(),
            "task": task,
            "task_type": task_type if task_type is not None else selection.get("task_type"),
            "host_model": host_model if host_model is not None else selection.get("host_model"),
            "recommended_composition": [
                item.get("skill") if isinstance(item, dict) else str(item)
                for item in composition
            ],
            "selection": selection,
            "environment": environment or {},
        }
        return self._append(entry)

    def record(self, task: str | None = None, composition: list | None = None,
               outcome: str | None = None, review_burden: float | None = None,
               baseline_outcome: str | None = None,
               context_chars: int | None = None, note: str = "",
               exploration: bool = False, task_type: str | None = None,
               host_model: str | None = None, elapsed_min: float | None = None,
               risk_note: str = "", seed: bool = False,
               run_id: str | None = None, baseline_run_id: str | None = None,
               environment: dict | None = None,
               evaluation_source: str = "manual",
               harness: str | None = None,
               usage: dict | None = None) -> dict:
        """Record one actual fulfillment run.

        Objective-vector fields (report the vector, never a blended U):
        Q=outcome/baseline, T=elapsed_min (person-minutes), C=context_chars,
        L=review_burden, R=risk_note (realized risk only).

        `composition` is the ACTUAL executed composition. With `run_id` the
        record is linked to a selection event and must match its task and
        context; omitting `run_id` creates a legacy-unlinked record that is
        labelled as such.
        """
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
        if not isinstance(composition, (list, tuple)) or not composition:
            raise ValueError("composition must be a non-empty list of skill names")
        names = []
        for name in composition:
            if not isinstance(name, str) or not name.strip():
                raise ValueError("composition must contain non-empty skill names")
            name = name.strip()
            if name not in names:
                names.append(name)
        if seed and run_id:
            raise ValueError("seed records cannot link to a selection run")
        if run_id and baseline_outcome is not None and not baseline_run_id:
            # PR #1 evidence-integrity rule, kept in the v0.2 merge: a linked
            # run may only claim a baseline that points at a recorded
            # evaluation. A self-reported baseline_outcome (reported_claim)
            # remains available to legacy unlinked records only, so it can
            # never support an incremental-gain claim on a linked run.
            raise ValueError(
                "baseline_outcome requires baseline_run_id for linked runs")

        selection = None
        if run_id:
            selection = self._selection_for(run_id)
            if any(e.get("run_id") == run_id for e in self.evaluations()):
                raise ValueError(f"run_id already has an evaluation: {run_id}")
            if task is None:
                task = selection["task"]
            elif task != selection["task"]:
                raise ValueError("task does not match the referenced selection run")
            sel_task_type = selection.get("task_type")
            if task_type is None:
                task_type = sel_task_type
            elif sel_task_type is not None and task_type != sel_task_type:
                raise ValueError("task_type conflicts with the referenced selection run")
            sel_host = (selection.get("host_model")
                        or (selection.get("environment") or {}).get("host_model"))
            if host_model is None:
                host_model = sel_host
            elif sel_host is not None and host_model != sel_host:
                raise ValueError("host_model conflicts with the referenced selection run")
            if harness is None:
                harness = (selection.get("environment") or {}).get("harness")

        if not isinstance(task, str) or not task.strip():
            raise ValueError("task is required")
        if task_type is not None and task_type not in TASK_TYPES:
            raise ValueError(f"task_type must be one of {TASK_TYPES}")

        baseline_source = None
        if baseline_run_id:
            matches = [e for e in self.evaluations()
                       if e.get("run_id") == baseline_run_id]
            if len(matches) != 1:
                raise ValueError(
                    f"baseline_run_id must reference one recorded evaluation: {baseline_run_id}")
            baseline = matches[0]
            if baseline.get("task") != task:
                raise ValueError("baseline task must match the evaluated task")
            if baseline_outcome is not None and baseline_outcome != baseline.get("outcome"):
                raise ValueError("baseline_outcome conflicts with the referenced baseline_run_id")
            baseline_outcome = baseline.get("outcome")
            baseline_source = "linked_evaluation"
        elif baseline_outcome is not None:
            baseline_source = "reported_claim"

        ts = datetime.now(timezone.utc).isoformat()
        record_id = hashlib.sha256(
            f"{ts}|{task}|{names}|{uuid.uuid4().hex}".encode("utf-8")).hexdigest()[:16]
        env = dict(environment or {})
        if harness:
            env["harness"] = harness
        entry = {
            "schema_version": SCHEMA_VERSION,
            "event_type": "evaluation",
            "id": record_id,
            "run_id": run_id,
            "ts": ts,
            "task": task,
            "recommended_composition": (
                selection["recommended_composition"] if selection else None),
            "composition": names,
            "actual_composition": names,
            "followed_recommendation": (
                set(names) == set(selection["recommended_composition"])
                if selection else None),
            "outcome": outcome,
            "baseline_outcome": baseline_outcome,
            "baseline_run_id": baseline_run_id,
            "baseline_source": baseline_source,
            "review_burden": review_burden,
            "context_chars": context_chars,
            "exploration": bool(exploration),
            "note": note,
            "task_type": task_type,
            "host_model": host_model,
            "elapsed_min": elapsed_min,
            "risk_note": risk_note,
            "seed": bool(seed),
            "linkage": "linked" if run_id else "legacy_unlinked",
            "environment": env,
            "evaluation_source": evaluation_source,
        }
        if usage:
            # Host usage counters imported as a seed (use is not measured gain).
            entry["usage"] = dict(usage)
        entry["class"] = classify(entry)
        # A linked success without a baseline is task success, not measured
        # incremental gain; legacy unlinked records keep historical semantics.
        if run_id and baseline_source is None and outcome == "success":
            entry["class"] = "neutral"
        return self._append(entry)

    # ------------------------------------------------------------------- read
    def _read_rows(self) -> list:
        self._corrupt_lines = []
        if not self.path.exists():
            return []
        try:
            st = self.path.stat()
            stamp = (st.st_size, st.st_mtime_ns)
        except OSError as exc:
            self._corrupt_lines.append({"line": 0, "error": f"unreadable: {exc}"})
            return []
        memo = self._rows_memo
        if memo is not None and memo[0] == stamp:
            self._corrupt_lines = list(memo[2])
            return memo[1]
        try:
            raw = self.path.read_bytes()
        except OSError as exc:
            self._corrupt_lines.append({"line": 0, "error": f"unreadable: {exc}"})
            return []
        text = raw.decode("utf-8-sig", errors="replace")
        rows = []
        for lineno, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                self._corrupt_lines.append({"line": lineno, "error": str(exc)[:120]})
                continue
            if isinstance(obj, dict):
                rows.append(obj)
            else:
                self._corrupt_lines.append({"line": lineno, "error": "not a JSON object"})
        self._rows_memo = (stamp, rows, list(self._corrupt_lines))
        return rows

    def annotations(self) -> dict:
        if not self.annotations_path.exists():
            return {}
        try:
            data = json.loads(read_text(self.annotations_path))
        except (OSError, ValueError) as exc:
            self._annotation_warning = f"ignored unreadable annotations {self.annotations_path}: {exc}"
            return {}
        return data if isinstance(data, dict) else {}

    def entries(self) -> list:
        """All ledger events (selection, evaluation, legacy) in file order,
        with valid annotations applied to evaluation records."""
        rows = self._read_rows()
        self._annotation_warning = None
        ann = self.annotations()
        out = []
        for e in rows:
            item = dict(e)
            if item.get("event_type") == "selection":
                out.append(item)
                continue
            a = ann.get(item.get("id"))
            if isinstance(a, dict) and a.get("task_type") in TASK_TYPES:
                item["task_type_original"] = item.get("task_type")
                item["task_type"] = a["task_type"]
                item["task_type_annotated"] = a.get("reason", "")
            out.append(item)
        return out

    def evaluations(self) -> list:
        """Outcome records (new evaluations and legacy records); selections excluded."""
        return [e for e in self.entries()
                if e.get("event_type", "evaluation") == "evaluation" and "outcome" in e]

    def _selection_for(self, run_id: str) -> dict:
        matches = [e for e in self.entries()
                   if e.get("event_type") == "selection" and e.get("run_id") == run_id]
        if not matches:
            raise ValueError(f"unknown run_id: {run_id}")
        if len(matches) > 1:
            raise ValueError(f"ambiguous run_id: {run_id}")
        return matches[0]

    # --------------------------------------------------------------- analysis
    def infer_baseline(self, task: str | None, exclude_run_id: str | None = None):
        """Latest non-seed recorded evaluation of the same task, if any.

        Opt-in baseline suggestion helper: returns {"run_id", "outcome"} or
        None. It only points at a genuinely recorded evaluation of the same
        task; it never invents an outcome."""
        if not isinstance(task, str) or not task.strip():
            return None
        candidates = [
            e for e in self.evaluations()
            if not is_seed(e)
            and e.get("task") == task
            and e.get("outcome") in OUTCOMES
            and isinstance(e.get("run_id"), str) and e.get("run_id")
            and e.get("run_id") != exclude_run_id
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda e: e.get("ts", ""))
        chosen = candidates[-1]
        return {"run_id": chosen["run_id"], "outcome": chosen["outcome"]}

    def contextual_credit(self, task_type: str | None = None,
                          host_model: str | None = None) -> dict:
        """Per-skill credit shrunk by context similarity and seed decay.

        This is what the selector spends when contextual credit is requested;
        global credit (task_type=None, host_model=None) remains for accounting
        only and was falsified as an unconditional selection signal."""
        entries = self.evaluations()
        sw = seed_weight(entries)
        out = {}
        for e in entries:
            w = context_weight(e, task_type, host_model)
            seed = is_seed(e)
            if seed:
                w *= sw
            share = _VALUE[e["outcome"]] / max(1, len(e["composition"])) * w
            for name in e["composition"]:
                slot = out.setdefault(name, {"credit": 0.0, "runs": 0,
                                             "real_runs": 0, "contextual_runs": 0.0})
                slot["credit"] += share
                slot["runs"] += 1
                if not seed:
                    slot["real_runs"] += 1
                slot["contextual_runs"] += w
        for slot in out.values():
            slot["credit"] = round(slot["credit"], 3)
            slot["contextual_runs"] = round(slot["contextual_runs"], 3)
        return out

    def report(self) -> dict:
        """Dual gain/regression report plus per-skill and per-composition
        credit. `evidence` blocks exclude seed records; top-level per-skill
        counts include them for accounting."""
        all_rows = self.entries()
        entries = [e for e in all_rows
                   if e.get("event_type", "evaluation") == "evaluation"
                   and "outcome" in e]
        per_skill_all = defaultdict(_blank_stats)
        per_skill_ev = defaultdict(_blank_stats)
        per_combo_all = defaultdict(lambda: {"runs": 0, "success": 0, "gains": 0, "regressions": 0})
        per_combo_ev = defaultdict(lambda: {"runs": 0, "success": 0, "gains": 0, "regressions": 0})
        gains = regressions = neutral = 0
        linked = followed = success_without_baseline = 0
        sw = seed_weight(entries)
        for e in entries:
            cls = e.get("class") or classify(e)
            seed = is_seed(e)
            gains += cls == "gain"
            regressions += cls == "regression"
            neutral += cls == "neutral"
            if e.get("linkage") == "linked":
                linked += 1
                followed += bool(e.get("followed_recommendation"))
                if e.get("outcome") == "success" and not e.get("baseline_source"):
                    success_without_baseline += 1
            combo = tuple(e.get("actual_composition", e["composition"]))
            share = _VALUE[e["outcome"]] / max(1, len(combo))
            if seed:
                share *= sw  # seed credit is discounted in accounting too
            for stats, s_share in ((per_combo_all[combo], share),):
                stats["runs"] += 1
                stats["success"] += e["outcome"] == "success"
                stats["gains"] += cls == "gain"
                stats["regressions"] += cls == "regression"
            for name in combo:
                _accumulate(per_skill_all[name], e, cls, share)
                if not seed:
                    _accumulate(per_skill_ev[name], e, cls,
                                _VALUE[e["outcome"]] / max(1, len(combo)))
            if not seed:
                ce = per_combo_ev[combo]
                ce["runs"] += 1
                ce["success"] += e["outcome"] == "success"
                ce["gains"] += cls == "gain"
                ce["regressions"] += cls == "regression"
        per_skill = {}
        for name, stats in per_skill_all.items():
            _finalize(stats)
            stats["evidence"] = (_finalize(per_skill_ev[name])
                                 if name in per_skill_ev else _finalize(_blank_stats()))
            per_skill[name] = stats
        for name, stats in per_skill_ev.items():
            if name not in per_skill:
                per_skill[name] = {**_finalize(_blank_stats()),
                                   "evidence": _finalize(stats)}
        per_composition = []
        for combo in sorted(per_combo_all, key=lambda k: (-per_combo_all[k]["runs"], k)):
            item = {"composition": list(combo), **per_combo_all[combo],
                    "evidence": dict(per_combo_ev[combo])}
            per_composition.append(item)

        n = len(entries)
        selection_events = sum(e.get("event_type") == "selection" for e in all_rows)
        real = [e for e in entries if not is_seed(e)]
        seed_runs = n - len(real)
        baseline_linked = sum(e.get("baseline_source") == "linked_evaluation" for e in entries)
        baseline_claimed = sum(e.get("baseline_source") == "reported_claim" for e in entries)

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
            "schema_version": SCHEMA_VERSION,
            "objective_vector": objective,
            "evidence_progress": {
                "total_runs": n, "seed_runs": seed_runs,
                "real_runs": len(real), "target_real_runs": SEED_EXPIRY_REAL_RUNS,
                "real_runs_remaining": max(0, SEED_EXPIRY_REAL_RUNS - len(real)),
                "has_regression": regressions > 0,
                "seed_weight": sw,
                "retest_ready": len(real) >= SEED_EXPIRY_REAL_RUNS and regressions > 0,
            },
            "runs": n,
            "linked_runs": linked,
            "unlinked_runs": n - linked,
            "followed_runs": followed,
            "selection_events": selection_events,
            "linked_success_without_baseline": success_without_baseline,
            "baseline_linked_runs": baseline_linked,
            "baseline_claimed_runs": baseline_claimed,
            "corrupt_lines": len(self._corrupt_lines),
            "gains": gains, "regressions": regressions, "neutral": neutral,
            "gain_rate": round(gains / n, 3) if n else None,
            "regression_rate": round(regressions / n, 3) if n else None,
            "net": gains - regressions,
            "per_skill": per_skill,
            "per_composition": per_composition,
            **({"annotation_warning": self._annotation_warning}
               if self._annotation_warning else {}),
        }
