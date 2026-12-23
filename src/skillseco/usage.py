"""Import a host usage record as seed records (cold start).

A host usage file (e.g. Hermes ``skills/.usage.json``) says which skills were
used and how often — usage, not measured outcome. Imported entries are
therefore **seed** records: half-weight cold-start ranking credit, never
counted toward policy / quarantine / breed thresholds (see ``ledger.is_seed``)
and excluded from every ``evidence`` block. A usage count is not evidence
that a skill helped; the ledger keeps that distinction.

Idempotent: a skill that already has a ``usage-import`` record is skipped,
so re-running the command after new usage never duplicates seed credit.
"""
from __future__ import annotations

import json
from pathlib import Path

from .io_utils import read_text

USAGE_IMPORT_SOURCE = "usage-import"
USAGE_TASK_PREFIX = "usage import"


def load_usage(path) -> dict:
    """Load a usage JSON object: {skill_name: {use_count, view_count, ...}}."""
    p = Path(path).expanduser()
    data = json.loads(read_text(p))
    if not isinstance(data, dict):
        raise ValueError(f"usage file must be a JSON object: {p}")
    return data


def _as_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def select_rows(usage: dict, min_uses: int = 1) -> list:
    """[(name, use_count, stats)] for entries with use_count >= min_uses,
    sorted by use_count descending then name."""
    rows = []
    for name, stats in usage.items():
        if not isinstance(stats, dict):
            continue
        use_count = _as_int(stats.get("use_count"))
        if use_count >= max(1, int(min_uses)):
            rows.append((str(name), use_count, stats))
    rows.sort(key=lambda row: (-row[1], row[0]))
    return rows


def usage_note(name: str, stats: dict) -> str:
    """Human-readable note stored on the seed record (raw counters kept)."""
    return (f"usage.json seed: use_count={_as_int(stats.get('use_count'))} "
            f"view_count={_as_int(stats.get('view_count'))} "
            f"state={stats.get('state') or 'unknown'} "
            f"last_used_at={stats.get('last_used_at') or 'unknown'} "
            f"(usage is not a measured outcome)")


def usage_payload(stats: dict) -> dict:
    """The subset of host usage counters stored on the seed entry."""
    return {
        "use_count": _as_int(stats.get("use_count")),
        "view_count": _as_int(stats.get("view_count")),
        "state": stats.get("state"),
        "last_used_at": stats.get("last_used_at"),
    }
