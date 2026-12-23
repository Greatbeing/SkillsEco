"""Low-friction fulfillment capture adapter (roadmap P2, prototype).

The ledger records what an agent *reports*: a selection event and,
later, an outcome. Nothing observes what the host actually loaded,
which skill version ran, or whether the reported composition matches
reality; capture depends on the agent remembering two CLI calls.

This adapter is the event layer between a host and the ledger:

- Events are append-only JSONL, chained by ``run_id`` (the selection
  event's id, as today).
- Every event declares its epistemic source: ``observed`` (host saw
  it), ``reported`` (agent/user said it), or ``inferred`` (derived).
  The three are never silently merged.
- A recommendation, a load, or an invocation is **not** fulfillment.
  Only ``outcome_reported`` (or a later ``correction`` superseding
  it) can produce a ledger evaluation; ``derive_runs`` enforces this
  structurally, not by convention.
- Skill identity includes a content hash of SKILL.md, so "the skill"
  means a version, not a name that drifts.
- Privacy by default: task text is stored as a hash + length, secret
  -looking fields are dropped recursively, and capture is opt-in:
  a bare ``CaptureLog(path)`` writes nothing until the caller passes
  ``enabled=True`` or sets ``SKILLSECO_CAPTURE=on`` (the CLI passes
  ``enabled=True`` because invoking it is the opt-in, unless the
  environment says ``off``). Disabled capture writes nothing.

What this prototype does not do: emit events by itself. A host (or
the agent, honestly labelled ``reported``) must call it. See
docs/P2_FULFILLMENT_CAPTURE.md for the host decision this leaves open.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

EVENT_TYPES = ("selection_recommended", "skill_loaded",
               "skill_invoked", "outcome_reported", "correction")
SOURCES = ("observed", "reported", "inferred")
OUTCOMES = ("success", "partial", "failure", "negative_transfer")
_SECRET_KEY = re.compile(r"(token|password|passwd|secret|api[_-]?key|"
                         r"credential|authorization|cookie)", re.I)


def skill_version_hash(path) -> str:
    """Content identity of a skill: sha256 of its SKILL.md bytes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def _redact(value):
    if isinstance(value, dict):
        return {k: _redact(v) for k, v in value.items()
                if not _SECRET_KEY.search(str(k))}
    if isinstance(value, list):
        return [_redact(v) for v in value]
    return value


class CaptureLog:
    """Append-only capture event log with opt-out and redaction."""

    def __init__(self, path, enabled: bool | None = None,
                 include_task_text: bool = False):
        self.path = Path(path).expanduser()
        if enabled is None:
            # Conservative default (P2 decision 2): opt-in per
            # population. Only an explicit on/1/true enables.
            enabled = os.environ.get("SKILLSECO_CAPTURE", "").lower() \
                in ("on", "1", "true", "yes")
        self.enabled = enabled
        self.include_task_text = include_task_text

    def record(self, event_type: str, run_id: str, source: str,
               skill: dict | None = None, task: str | None = None,
               task_type: str | None = None, host: dict | None = None,
               payload: dict | None = None) -> dict | None:
        """Append one event; returns it, or None when opted out."""
        if event_type not in EVENT_TYPES:
            raise ValueError(f"event_type must be one of {EVENT_TYPES}")
        if source not in SOURCES:
            raise ValueError(f"source must be one of {SOURCES}")
        if not run_id:
            raise ValueError("run_id is required (the chain anchor)")
        if event_type == "outcome_reported":
            outcome = (payload or {}).get("outcome")
            if outcome not in OUTCOMES:
                raise ValueError(f"outcome must be one of {OUTCOMES}")
        if not self.enabled:
            return None
        entry = {
            "event_id": uuid.uuid4().hex[:16],
            "event_type": event_type,
            "run_id": run_id,
            "ts": datetime.now(timezone.utc).isoformat(),
            "source": source,
            "skill": _redact(skill) if skill else None,
            "task_type": task_type,
            "host": _redact(host) if host else None,
            "payload": _redact(payload) if payload else {},
        }
        if task is not None:
            entry["task_hash"] = hashlib.sha256(
                task.encode("utf-8")).hexdigest()[:16]
            entry["task_chars"] = len(task)
            if self.include_task_text:
                entry["task"] = task
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        return entry

    def events(self) -> list:
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue  # one corrupt line never sinks the log
        return out

    def _index_paths(self):
        return (self.path.with_name(self.path.name + ".ids"),
                self.path.with_name(self.path.name + ".ids.stamp"))

    @staticmethod
    def _run_ids_from_lines(lines) -> list:
        out = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            rid = obj.get("run_id") if isinstance(obj, dict) else None
            if isinstance(rid, str) and rid:
                out.append(rid)
        return out

    @staticmethod
    def _write_id_stamp(path, log_stat, ids_bytes) -> None:
        tmp = None
        try:
            tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
            tmp.write_text(json.dumps({
                "size": log_stat.st_size,
                "mtime_ns": log_stat.st_mtime_ns,
                "ino": log_stat.st_ino,
                "ids_size": len(ids_bytes),
                "ids_sha256": hashlib.sha256(ids_bytes).hexdigest(),
            }), encoding="utf-8")
            os.replace(tmp, path)
        except OSError:
            if tmp is not None:
                try:
                    tmp.unlink()
                except OSError:
                    pass

    def _write_ids_file(self, ids_path, raw: bytes) -> None:
        tmp = ids_path.with_name(f"{ids_path.name}.{os.getpid()}.tmp")
        tmp.write_bytes(raw)
        os.replace(tmp, ids_path)

    def _rebuild_id_index(self) -> None:
        ids_path, stamp_path = self._index_paths()
        try:
            st = self.path.stat()
        except OSError:
            return
        seen, ids = set(), []
        for event in self.events():
            rid = event.get("run_id")
            if isinstance(rid, str) and rid and rid not in seen:
                seen.add(rid)
                ids.append(rid)
        raw = "".join(rid + "\n" for rid in ids).encode("utf-8")
        try:
            self._write_ids_file(ids_path, raw)
            self._write_id_stamp(stamp_path, st, raw)
        except OSError:
            pass

    def _sync_id_index(self) -> None:
        """Keep a compact run_id sidecar in step with the append-only JSONL.

        Append-only growth is indexed incrementally; missing/corrupt/truncated
        sidecars fall back to a full rebuild. The JSONL remains the source of
        truth and is never modified."""
        ids_path, stamp_path = self._index_paths()
        if not self.path.exists():
            return
        try:
            st = self.path.stat()
        except OSError:
            return
        stamp = None
        try:
            data = json.loads(stamp_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                stamp = data
        except (OSError, ValueError):
            pass
        if stamp and ids_path.exists():
            old_size = stamp.get("size")
            if (isinstance(old_size, int) and old_size == st.st_size
                    and stamp.get("mtime_ns") == st.st_mtime_ns):
                return
            if (isinstance(old_size, int) and 0 <= old_size < st.st_size
                    and (stamp.get("ino") is None or stamp.get("ino") == st.st_ino)):
                try:
                    with self.path.open("rb") as handle:
                        handle.seek(old_size)
                        raw_tail = handle.read()
                    end = raw_tail.rfind(b"\n")
                    if end != -1:
                        chunk = raw_tail[:end + 1]
                        new_ids = self._run_ids_from_lines(
                            chunk.decode("utf-8", "replace").splitlines())
                        old_ids = ids_path.read_bytes()
                        added = "".join(rid + "\n" for rid in new_ids).encode("utf-8")
                        raw_ids = old_ids + added
                        self._write_ids_file(ids_path, raw_ids)
                        self._write_id_stamp(stamp_path, st, raw_ids)
                        return
                except OSError:
                    pass
        self._rebuild_id_index()

    def _ids_are_current(self, ids_raw: bytes) -> bool:
        ids_path, stamp_path = self._index_paths()
        try:
            st = self.path.stat()
            stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return (isinstance(stamp, dict)
                and stamp.get("size") == st.st_size
                and stamp.get("mtime_ns") == st.st_mtime_ns
                and stamp.get("ids_size") == len(ids_raw)
                and stamp.get("ids_sha256") == hashlib.sha256(ids_raw).hexdigest())

    def has_run_id(self, run_id: str) -> bool:
        """O(1)-sidecar duplicate check (falls back to the JSONL if needed)."""
        if not isinstance(run_id, str) or not run_id:
            return False
        self._sync_id_index()
        ids_path, _ = self._index_paths()
        try:
            raw = ids_path.read_bytes()
            if not self._ids_are_current(raw):
                self._rebuild_id_index()
                raw = ids_path.read_bytes()
        except OSError:
            return any(e.get("run_id") == run_id for e in self.events())
        text = "\n" + raw.decode("utf-8", "replace") + "\n"
        return ("\n" + run_id + "\n") in text


def derive_runs(events: list) -> dict:
    """Group events by run_id into run summaries.

    Fulfillment comes only from outcome_reported/correction. Loaded
    or invoked skills form an *inferred* actual composition, kept
    separate from any *reported* composition; a correction
    supersedes the outcome it targets while the original stays in
    the event stream.
    """
    runs = {}
    for e in events:
        run = runs.setdefault(e["run_id"], {
            "run_id": e["run_id"], "recommended": [],
            "loaded": [], "invoked": [],
            "inferred_composition": [], "reported_composition": None,
            "outcome": None, "outcome_source": None,
            "baseline_outcome": None, "baseline_run_id": None,
            "corrected": False, "events": 0})
        run["events"] += 1
        kind = e["event_type"]
        payload = e.get("payload") or {}
        if kind == "selection_recommended":
            run["recommended"] = payload.get("composition", [])
        elif kind in ("skill_loaded", "skill_invoked"):
            name = (e.get("skill") or {}).get("name")
            if name:
                run["loaded" if kind == "skill_loaded"
                    else "invoked"].append(name)
                if name not in run["inferred_composition"]:
                    run["inferred_composition"].append(name)
        elif kind == "outcome_reported":
            run["outcome"] = payload.get("outcome")
            run["outcome_source"] = e["source"]
            # Baseline is a default field (Exp019): absent baseline is
            # recorded as missing, never silently treated as measured.
            run["baseline_outcome"] = payload.get("baseline_outcome")
            run["baseline_run_id"] = payload.get("baseline_run_id")
            if payload.get("composition") is not None:
                run["reported_composition"] = payload["composition"]
        elif kind == "correction":
            if payload.get("outcome") in OUTCOMES:
                run["outcome"] = payload["outcome"]
                run["outcome_source"] = e["source"]
                run["corrected"] = True
            if payload.get("composition") is not None:
                run["reported_composition"] = payload["composition"]
                run["corrected"] = True
    for run in runs.values():
        run["fulfillment_known"] = run["outcome"] is not None
    return runs


def ledger_kwargs(run: dict) -> dict | None:
    """Ledger.record kwargs for a derived run, or None.

    Returns None when no outcome was reported: a load event must
    never be converted into a fulfillment record. Composition
    prefers the reported actual composition; the inferred one is
    used only when nothing was reported, and is labelled as such
    via evaluation_source.
    """
    if not run.get("fulfillment_known"):
        return None
    composition = run.get("reported_composition") \
        or run.get("inferred_composition") or []
    if not composition:
        return None
    kw = {
        "composition": composition,
        "outcome": run["outcome"],
        "run_id": run["run_id"],
        "evaluation_source": ("capture-reported"
                              if run.get("reported_composition")
                              else "capture-inferred-composition"),
    }
    # Linked baseline passes through; a bare reported baseline_outcome
    # without a recorded baseline run stays a claim in the capture log
    # (ledger rejects it for linked runs) and counts as missing there.
    if run.get("baseline_run_id"):
        kw["baseline_run_id"] = run["baseline_run_id"]
        if run.get("baseline_outcome"):
            kw["baseline_outcome"] = run["baseline_outcome"]
    return kw


def completeness(events: list) -> dict:
    """Capture-completeness metrics over derived runs.

    The denominator-honesty measure for P2: how many runs have a full
    selection -> load/invoke -> outcome chain, how many stall at load
    (the forgotten-record gap, now visible instead of silent), and
    how often the actual composition diverged from the recommendation.
    """
    runs = derive_runs(events)
    full = [r for r in runs.values() if r["recommended"]
            and (r["loaded"] or r["invoked"]) and r["fulfillment_known"]]
    stalled = [r for r in runs.values()
               if (r["loaded"] or r["invoked"])
               and not r["fulfillment_known"]]
    known = [r for r in runs.values() if r["fulfillment_known"]]
    diverged = []
    for r in known:
        actual = r["reported_composition"] or r["inferred_composition"]
        if r["recommended"] and actual \
                and set(actual) != set(r["recommended"]):
            diverged.append(r)
    n = len(runs)
    with_baseline = [r for r in known
                     if r.get("baseline_outcome") or r.get("baseline_run_id")]
    return {
        "runs": n,
        "baseline_coverage": (round(len(with_baseline) / len(known), 4)
                              if known else None),
        "baseline_missing_run_ids": sorted(
            r["run_id"] for r in known
            if not (r.get("baseline_outcome") or r.get("baseline_run_id"))),
        "full_chain": len(full),
        "full_chain_rate": round(len(full) / n, 4) if n else None,
        "outcome_known": len(known),
        "load_without_outcome": len(stalled),
        "load_without_outcome_run_ids": sorted(
            r["run_id"] for r in stalled),
        "corrected": sum(1 for r in runs.values() if r["corrected"]),
        "diverged_from_recommendation": len(diverged),
        "divergence_rate": (round(len(diverged) / len(known), 4)
                            if known else None),
    }


def sync_to_ledger(events: list, ledger, apply: bool = False,
                   auto_baseline: bool = False) -> dict:
    """Close the loop: capture events -> ledger evaluations.

    Conservative gates, all reported, nothing silent:
    - only runs with a reported/corrected outcome sync (load is
      never fulfillment);
    - only runs whose ``run_id`` matches a ledger selection event
      sync (no legacy-unlinked fabrication from capture alone);
    - already-evaluated runs are skipped (idempotent re-sync);
    - ``apply=False`` (default) is a dry run: report what would
      sync, write nothing.
    - ``auto_baseline=True`` is opt-in: when an outcome event has no
      baseline and the same task has a prior non-seed evaluation, link
      the latest one as baseline_run_id (marked environment.baseline_inferred).
    """
    runs = derive_runs(events)
    selection_rows = [e for e in ledger.entries()
                      if e.get("event_type") == "selection"]
    selection_ids = {e.get("run_id") for e in selection_rows}
    selection_tasks = {e.get("run_id"): e.get("task") for e in selection_rows}
    evaluated_ids = {e.get("run_id") for e in ledger.evaluations()}
    result = {"applied": apply, "synced": [], "would_sync": [],
              "skipped_no_outcome": [], "skipped_no_selection": [],
              "skipped_already_evaluated": [],
              "skipped_no_composition": [], "baseline_inferred": []}
    for run_id in sorted(runs):
        kw = ledger_kwargs(runs[run_id])
        if kw is None:
            key = ("skipped_no_composition"
                   if runs[run_id]["fulfillment_known"]
                   else "skipped_no_outcome")
            result[key].append(run_id)
            continue
        if run_id in evaluated_ids:
            result["skipped_already_evaluated"].append(run_id)
            continue
        if run_id not in selection_ids:
            result["skipped_no_selection"].append(run_id)
            continue
        if auto_baseline and "baseline_run_id" not in kw:
            candidate = ledger.infer_baseline(
                selection_tasks.get(run_id), exclude_run_id=run_id)
            if candidate:
                kw["baseline_run_id"] = candidate["run_id"]
                kw["environment"] = {"baseline_inferred": True}
                result["baseline_inferred"].append(run_id)
        if not apply:
            result["would_sync"].append(run_id)
            continue
        ledger.record(**kw)
        evaluated_ids.add(run_id)
        result["synced"].append(run_id)
    result["completeness"] = completeness(events)
    return result
