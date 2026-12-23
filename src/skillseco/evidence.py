"""Read-only inventory and per-run evidence. A load is never an invocation."""

import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

from .capture import derive_runs, skill_version_hash
from .registry import scan

_REDIRECT_REF = re.compile(r"`([^`\r\n]+?SKILL\.md)`")
_ROUTER_ENTRY = re.compile(r"^\s*SKILL\.md:\s*`([^`\r\n]+?SKILL\.md)`\s*$", re.M)
_REDIRECT_MAX_LINES = 25
_REDIRECT_MAX_BYTES = 4096
_ROUTER_MIN_ENTRIES = 3


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _redirect_target(path):
    """Resolve a short forwarding SKILL.md to the manifest it points at.

    Some hosts (e.g. a skill router) generate tiny stub manifests whose body
    only tells the agent to read the real SKILL.md elsewhere. Such a stub is
    a deliberate pointer, not a competing copy to review.
    """
    try:
        if path.stat().st_size > _REDIRECT_MAX_BYTES:
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if len(text.splitlines()) > _REDIRECT_MAX_LINES:
        return None
    body = re.sub(r"^---.*?^---\s*", "", text, count=1, flags=re.S | re.M).strip()
    if not body or len(body.splitlines()) > 8 or "\n#" in "\n" + body:
        return None
    for raw in _REDIRECT_REF.findall(body):
        candidate = Path(raw.strip()).expanduser()
        if not candidate.is_absolute():
            candidate = path.parent / candidate
        try:
            if candidate.is_file():
                return candidate.resolve()
        except OSError:
            continue
    return None


def _is_router(path):
    """True for a generated index manifest listing sibling `.skills/*/SKILL.md`."""
    nested = path.parent / ".skills"
    if not nested.is_dir():
        return False
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    refs = _ROUTER_ENTRY.findall(text)
    if len(refs) < _ROUTER_MIN_ENTRIES:
        return False
    nested_key = os.path.normcase(os.path.abspath(nested))
    hits = 0
    for raw in refs:
        candidate = Path(raw.strip()).expanduser()
        if not candidate.is_absolute():
            candidate = path.parent / candidate
        try:
            parent_key = os.path.normcase(os.path.abspath(candidate.parent.parent))
            if (
                candidate.name == "SKILL.md"
                and parent_key == nested_key
                and candidate.is_file()
            ):
                hits += 1
        except OSError:
            continue
    return hits >= _ROUTER_MIN_ENTRIES


def _same_manifest(path, resolved):
    try:
        return path.resolve() == resolved
    except OSError:
        return False


def bundle(path):
    """Fingerprint the manifest and standard resource directories, without following links."""
    root = path.parent
    parts = {"SKILL.md": digest(path.read_bytes())}
    for name in ("scripts", "references", "assets"):
        directory = root / name
        if directory.is_symlink():
            raise ValueError(f"linked resource directory: {name}")
        if not directory.exists():
            continue
        for file in directory.rglob("*"):
            if "__pycache__" in file.parts or file.suffix == ".pyc":
                continue
            if file.is_symlink():
                raise ValueError(f"linked resource: {file.name}")
            if file.is_file():
                h = hashlib.sha256()
                with file.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(65536), b""):
                        h.update(chunk)
                parts[file.relative_to(root).as_posix()] = h.hexdigest()
    return digest(json.dumps(parts, sort_keys=True).encode()), parts


def _compare(a, b):
    if a.samefile(b) and a.parent.samefile(b.parent):
        return "alias", [], []
    target_a, target_b = _redirect_target(a), _redirect_target(b)
    if (
        (target_a and _same_manifest(b, target_a))
        or (target_b and _same_manifest(a, target_b))
        or (target_a and target_b and target_a == target_b)
    ):
        return "redirect", [], []
    if _is_router(a) and _is_router(b):
        return "router", [], []
    ha, left = bundle(a)
    hb, right = bundle(b)
    changed = sorted(
        k for k in left.keys() | right.keys() if left.get(k) != right.get(k)
    )
    if not changed:
        return "identical", [], [ha, hb]
    if changed == ["SKILL.md"] and a.read_bytes().replace(
        b"\r\n", b"\n"
    ) == b.read_bytes().replace(b"\r\n", b"\n"):
        return "line_endings", changed, [ha, hb]
    return ("manifest" if "SKILL.md" in changed else "resources"), changed, [ha, hb]


def doctor(roots, events, *, paths=False, cache_dir=None):
    reg = scan(roots, cache_dir=cache_dir)
    history = defaultdict(Counter)
    for e in events:
        skill = e.get("skill") or {}
        if (
            e["source"] == "observed"
            and skill.get("name")
            and skill.get("version_hash")
            and e["event_type"] in ("skill_loaded", "skill_invoked")
        ):
            history[skill["name"], skill["version_hash"], skill.get("bundle")][
                e["event_type"]
            ] += 1
    comparisons = []
    for pair in reg["duplicates"]:
        name = pair["name"]
        a, b = Path(pair["kept"]), Path(pair["ignored"])
        try:
            kind, changed, bundles = _compare(a, b)
            versions = [skill_version_hash(p) for p in (a, b)]
            evidence = [dict(history[name, v, None]) for v in versions]
        except (OSError, ValueError):
            kind, changed, versions, evidence, bundles = "unreadable", [], [], [], []
        row = dict(
            name=name,
            kind=kind,
            changed=changed,
            manifest_versions=versions,
            observed_by_manifest=evidence,
            bundle_versions=bundles,
            observed_by_bundle=[
                dict(history[name, v, h]) for v, h in zip(versions, bundles)
            ],
            runtime_path="unknown",
        )
        if paths:
            row["paths"] = [str(a), str(b)]
        comparisons.append(row)
    summary = Counter(r["kind"] for r in comparisons)
    return dict(
        schema="skillseco.doctor/1",
        unique_names=len(reg["skills"]),
        duplicate_names=len({r["name"] for r in comparisons}),
        comparisons=len(comparisons),
        counts=dict(summary),
        review=summary["manifest"] + summary["resources"] + summary["unreadable"],
        scan_warnings=len(reg["warnings"]),
        encoding_errors=len(reg["encoding_errors"]),
        missing_roots=sum(not Path(r).expanduser().is_dir() for r in roots),
        details=comparisons,
    )


def trace(events, run_id=None):
    selected = [e for e in events if run_id is None or e["run_id"] == run_id]
    if run_id and not selected:
        raise ValueError("run not found")
    timelines = defaultdict(list)
    for e in selected:
        skill = e.get("skill") or {}
        host = e.get("host") or {}
        timelines[e["run_id"]].append(
            dict(
                ts=e["ts"],
                event=e["event_type"],
                source=e["source"],
                skill=skill.get("name"),
                manifest=skill.get("version_hash"),
                bundle=skill.get("bundle"),
                harness=host.get("harness"),
                model=host.get("model"),
                case_hash=(e.get("payload") or {}).get("case_hash"),
                check=(e.get("payload") or {}).get("check"),
            )
        )
    rows = []
    for rid, run in derive_runs(selected).items():
        timeline = timelines[rid]
        invoked = sorted(
            {
                t["skill"]
                for t in timeline
                if t["event"] == "skill_invoked"
                and t["source"] == "observed"
                and t["skill"]
            }
        )
        rows.append(
            dict(
                run_id=rid,
                observed_invocations=invoked,
                recommended=run["recommended"],
                outcome=run["outcome"],
                outcome_source=run["outcome_source"],
                contribution="unknown",
                timeline=timeline,
            )
        )
    return dict(schema="skillseco.trace/1", runs=rows)


def post_tool_use(log, event):
    """Accept Claude Code PostToolUse on stdin. Persist no prompts, paths or tool responses."""
    if not isinstance(event, dict) or event.get("hook_event_name") != "PostToolUse":
        raise ValueError("expected a PostToolUse event")
    tool = event.get("tool_name")
    args = event.get("tool_input")
    if tool not in ("Skill", "Read") or not isinstance(args, dict) or not log.enabled:
        return {"recorded": False}
    if not event.get("tool_use_id") or not event.get("session_id"):
        raise ValueError("missing host event identity")
    if tool == "Read":
        path = Path(args.get("file_path") or "")
        if path.name != "SKILL.md" or not path.is_absolute():
            return {"recorded": False}
        # Host read may have been partial. The digest describes the file at hook time.
        from .registry import _parse_frontmatter

        raw = path.read_bytes()
        name = (
            _parse_frontmatter(raw.decode("utf-8-sig")).get("name") or path.parent.name
        )
        skill = {"name": name.strip().strip("\"'"), "version_hash": digest(raw)[:16]}
        kind = "skill_loaded"
    else:
        name = args.get("skill")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("missing skill name")
        skill, kind = {"name": name}, "skill_invoked"
    rid = digest(json.dumps([event["session_id"], event["tool_use_id"]]).encode())[:20]
    from .ledger import _locked

    with _locked(log.path.with_suffix(".hook.lock")):
        if log.has_run_id(rid):
            return {"recorded": False, "duplicate": True}
        log.record(kind, rid, "observed", skill=skill, host={"harness": "claude-code"})
    return {"recorded": True, "run_id": rid, "event": kind}


def ingest_host_event(log, event):
    """Record a normalized host capture event (any harness adapter).

    Schema: {event_type, run_id, source?, skill? or skill_name?, task?,
    task_type?, host?, payload?}. The same capture log, redaction and opt-in
    rules apply; this is only the transport-neutral entry point."""
    from .capture import EVENT_TYPES, SOURCES

    if not isinstance(event, dict):
        raise ValueError("host event must be a JSON object")
    event_type = event.get("event_type")
    run_id = event.get("run_id")
    source = event.get("source", "observed")
    if event_type not in EVENT_TYPES:
        raise ValueError(f"event_type must be one of {EVENT_TYPES}")
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}")
    if not isinstance(run_id, str) or not run_id:
        raise ValueError("run_id is required")
    skill = event.get("skill")
    if skill is None and event.get("skill_name"):
        skill = {"name": event["skill_name"]}
    if skill is not None and not isinstance(skill, dict):
        raise ValueError("skill must be an object")
    payload = event.get("payload") or {}
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    host = event.get("host") if isinstance(event.get("host"), dict) else None
    if not log.enabled:
        return {"recorded": False, "reason": "opted out"}
    entry = log.record(
        event_type, run_id, source, skill=skill,
        task=event.get("task"), task_type=event.get("task_type"),
        host=host, payload=payload)
    return {"recorded": entry is not None,
            "run_id": run_id, "event": event_type}
