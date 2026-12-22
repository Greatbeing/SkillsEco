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


def sync_to_ledger(events: list, ledger, apply: bool = False) -> dict:
    """Close the loop: capture events -> ledger evaluations.

    Conservative gates, all reported, nothing silent:
    - only runs with a reported/corrected outcome sync (load is
      never fulfillment);
    - only runs whose ``run_id`` matches a ledger selection event
      sync (no legacy-unlinked fabrication from capture alone);
    - already-evaluated runs are skipped (idempotent re-sync);
    - ``apply=False`` (default) is a dry run: report what would
      sync, write nothing.
    """
    runs = derive_runs(events)
    selection_ids = {e.get("run_id") for e in ledger.entries()
                     if e.get("event_type") == "selection"}
    evaluated_ids = {e.get("run_id") for e in ledger.evaluations()}
    result = {"applied": apply, "synced": [], "would_sync": [],
              "skipped_no_outcome": [], "skipped_no_selection": [],
              "skipped_already_evaluated": [],
              "skipped_no_composition": []}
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
        if not apply:
            result["would_sync"].append(run_id)
            continue
        ledger.record(**kw)
        evaluated_ids.add(run_id)
        result["synced"].append(run_id)
    result["completeness"] = completeness(events)
    return result
