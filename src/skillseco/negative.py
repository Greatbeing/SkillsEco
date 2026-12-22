"""Negative selection: the veto side of the ecosystem.

Exp005/006 showed recommending the right skill is worth little where
native discovery is cheap; Exp012 confirmed tuned recommendation does
not clear its pre-registered bar on holdout. What stays valuable is
saying no: duplicates that split a niche, stale skills nobody has
fulfilled, contracts too incomplete to audit. This module audits a
population for those three and returns proposals behind the same
approval gate as policy.py — it never mutates anything.
"""
from __future__ import annotations

import os
import time

from .registry import niche_overlaps

STALE_DAYS = 180  # no file change and no ledger evidence in this window


def audit(skills: list, ledger_report: dict | None = None,
          duplicates: list | None = None, embedder=None,
          stale_days: int = STALE_DAYS, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    per_skill = (ledger_report or {}).get("per_skill", {}) or {}
    findings = []

    for dup in duplicates or []:
        findings.append({
            "kind": "name_conflict", "skill": dup.get("name"),
            "kept": dup.get("kept"), "ignored": dup.get("ignored"),
            "proposal": "rename or remove one copy; the registry "
                        "silently keeps the first"})

    if embedder is not None:
        for ov in niche_overlaps(skills, embedder):
            findings.append({
                "kind": "niche_duplicate", **ov,
                "proposal": "merge or differentiate trigger descriptions"})

    for s in skills:
        if s.status != "active":
            continue
        if not s.contract_complete:
            findings.append({
                "kind": "incomplete_contract", "skill": s.name,
                "description_source": s.description_source,
                "proposal": "add trigger description + terms, or retire; "
                            "an unauditable contract cannot be selected "
                            "or vetoed on evidence"})
        ev = per_skill.get(s.name) or {}
        runs = (ev.get("evidence") or ev).get("runs", 0)
        try:
            age_days = (now - os.path.getmtime(s.path)) / 86400
        except OSError:
            age_days = None
        if age_days is not None and age_days > stale_days and runs == 0:
            findings.append({
                "kind": "stale_no_evidence", "skill": s.name,
                "age_days": round(age_days),
                "proposal": "retire candidate: untouched and never "
                            "fulfilled in the ledger window"})

    by_kind: dict = {}
    for f in findings:
        by_kind[f["kind"]] = by_kind.get(f["kind"], 0) + 1
    return {
        "population": sum(1 for s in skills if s.status == "active"),
        "findings": findings,
        "by_kind": by_kind,
        "approval_gate": "all findings are proposals; nothing is "
                         "applied automatically",
        "thresholds": {"stale_days": stale_days,
                       "stale_requires": "0 ledger runs"},
    }
