"""Evidence-grounded skill-gap discovery (read-only).

A gap is a capability the population's own evidence points at but cannot
currently supply. Signals are intentionally explicit and inspectable:

- missing_reference: an active skill's boundary text points at a skill name
  that does not exist (e.g. "不适用：……（用 foo-writing）");
- inactive_reference: the pointed-at skill exists in the registry but is not
  active (stopped / retired / meta);
- missing_sequence_step: an overlay sequence chain references a skill absent
  from the active population;
- missing_lineage_parent: a skill declares a parent not in the active set;
- used_skill_absent / used_skill_inactive: a host usage record reports real
  usage of a skill that is absent or not active here;
- unmet_demand: a recorded selection event returned an empty composition
  (the selector's own "no skill fits" signal).

This module never installs, generates, edits or promotes anything. Every gap
carries evidence, a severity and an actionable suggestion; acquisition stays
behind the approval gate. Topology-only "holes" without demand evidence are
deliberately not reported as gaps.
"""
from __future__ import annotations

import hashlib
import re

GAP_SCHEMA = "skillseco.gap/1"
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
_REF_TOKEN = re.compile(r"[a-z][a-z0-9_-]{2,}")
_REDIRECT_ZONE = re.compile(r"(?:不适用|NOT\s+FOR)\s*[:：]?\s*(.*)", re.S | re.I)
# Explicit target cues only. Ordinary hyphenated prose words ("logged-in",
# "multi-step", "YYYY-MM-DD") are not skill references.
_TARGET_PATTERNS = (
    re.compile(r"(?:用|使用|改用|转用|转至|\buse)\s*`?([a-z][a-z0-9_-]{2,})`?(?![.\w])", re.I),
    re.compile(r"(?:→|->)\s*/?`?([a-z][a-z0-9_-]{2,})`?(?![.\w])", re.I),
    re.compile(r"[（(]\s*`?([a-z][a-z0-9_-]{2,})`?\s*[）)]", re.I),
    re.compile(r"(?:^|[\s（(])/([a-z][a-z0-9_-]{2,})(?![.\w])", re.I),
)


def _skill_name_map(skills):
    all_names = {s.name.casefold(): s.name for s in skills}
    active = {s.name.casefold(): s.name for s in skills if s.status == "active"}
    return all_names, active


def _gap(kind, subject, severity, title, detail, evidence, suggestion):
    return {
        "kind": kind,
        "subject": subject,
        "severity": severity,
        "title": title,
        "detail": detail,
        "evidence": evidence,
        "suggestion": suggestion,
    }


def _redirect_targets(text: str) -> list:
    zone_match = _REDIRECT_ZONE.search(text or "")
    if not zone_match:
        return []
    zone = zone_match.group(1)
    found = []
    for pattern in _TARGET_PATTERNS:
        for token in pattern.findall(zone):
            # Require an explicit skill-name shape (hyphen/underscore) so
            # ordinary prose words never become fake gaps.
            if not ("-" in token or "_" in token):
                continue
            if token.isupper():
                continue
            low = token.lower()
            if low not in found:
                found.append(low)
    return found


def _missing_reference_gaps(skills, all_names, active_names):
    refs = {}
    for s in skills:
        if s.status != "active":
            continue
        text = s.trigger_description or s.description or ""
        for token in _redirect_targets(text):
            if token in active_names:
                continue
            slot = refs.setdefault(token, {"by": [], "occurrences": 0})
            if s.name not in slot["by"]:
                slot["by"].append(s.name)
            slot["occurrences"] += 1
    gaps = []
    for token, info in sorted(refs.items()):
        referenced_by = sorted(info["by"])
        if token in all_names:
            canonical = all_names[token]
            gaps.append(_gap(
                "inactive_reference", canonical, "medium",
                f"边界引用指向非 active 技能：{canonical}",
                f"{len(referenced_by)} 个 active 技能在“不适用”边界里要求改用 "
                f"{canonical}，但该技能当前不是 active。",
                {"target": canonical, "referenced_by": referenced_by,
                 "occurrences": info["occurrences"]},
                {"action": "reactivate_or_update_boundary",
                 "query": canonical,
                 "acceptance": "目标技能恢复 active，或引用它的边界文本改为 active 替代项"},
            ))
        else:
            gaps.append(_gap(
                "missing_reference", token, "high",
                f"边界引用指向不存在的技能：{token}",
                f"{len(referenced_by)} 个 active 技能的“不适用”边界要求改用 "
                f"{token}，但注册表里没有这个技能。",
                {"target": token, "referenced_by": referenced_by,
                 "occurrences": info["occurrences"]},
                {"action": "search_or_author",
                 "query": token.replace("-", " ").replace("_", " "),
                 "acceptance": f"存在名为 {token} 的 active 技能，或边界文本改指向已存在的技能"},
            ))
    return gaps


def _sequence_gaps(skills, sequences, all_names, active_names):
    missing = {}
    for seq in sequences or []:
        if not isinstance(seq, dict):
            continue
        chain = str(seq.get("chain") or "sequence")
        for side in ("from", "to"):
            name = seq.get(side)
            if not isinstance(name, str) or not name:
                continue
            key = name.casefold()
            if key in active_names:
                continue
            slot = missing.setdefault(key, {"name": name, "chains": set(),
                                            "links": 0, "from": 0, "to": 0})
            slot["chains"].add(chain)
            slot["links"] += 1
            slot["from" if side == "from" else "to"] += 1
    gaps = []
    for key, info in sorted(missing.items()):
        name = info["name"]
        chains = sorted(info["chains"])
        if key in all_names:
            canonical = all_names[key]
            gaps.append(_gap(
                "inactive_sequence_step", canonical, "medium",
                f"工作流链引用非 active 技能：{canonical}",
                f"overlay 的 sequence 链（{', '.join(chains)}）引用了非 active 技能 "
                f"{canonical}。",
                {"target": canonical, "chains": chains, "links": info["links"]},
                {"action": "reactivate_or_update_sequence",
                 "query": canonical,
                 "acceptance": "目标技能恢复 active，或 sequence 链更新为有效步骤"},
            ))
        else:
            gaps.append(_gap(
                "missing_sequence_step", name, "high",
                f"工作流链缺少步骤技能：{name}",
                f"overlay 的 sequence 链（{', '.join(chains)}）引用了不存在的技能 "
                f"{name}（{info['links']} 条链接）。",
                {"target": name, "chains": chains, "links": info["links"],
                 "as_source": info["from"], "as_target": info["to"]},
                {"action": "search_or_author_or_update_sequence",
                 "query": name.replace("-", " ").replace("_", " "),
                 "acceptance": f"存在名为 {name} 的 active 技能，或 sequence 链移除/替换该步骤"},
            ))
    return gaps


def _lineage_gaps(skills, all_names, active_names):
    missing = {}
    for s in skills:
        if s.status != "active":
            continue
        for parent in getattr(s, "parents", None) or []:
            if not isinstance(parent, str) or parent.casefold() in active_names:
                continue
            slot = missing.setdefault(parent.casefold(), {"name": parent, "children": []})
            if s.name not in slot["children"]:
                slot["children"].append(s.name)
    gaps = []
    for key, info in sorted(missing.items()):
        name = info["name"]
        children = sorted(info["children"])
        canonical = all_names.get(key, name)
        kind = "inactive_lineage_parent" if key in all_names else "missing_lineage_parent"
        gaps.append(_gap(
            kind, canonical, "low",
            f"血统父技能不在 active 种群：{canonical}",
            f"{len(children)} 个 active 技能声明父技能 {canonical}，但它当前不可选。",
            {"target": canonical, "children": children},
            {"action": "review_lineage_or_restore_parent",
             "query": canonical,
             "acceptance": "父技能恢复 active，或子技能 lineage 声明更新"},
        ))
    return gaps


def _usage_gaps(usage, all_names, active_names, min_uses):
    if not isinstance(usage, dict):
        return []
    gaps = []
    for name, stats in sorted(usage.items()):
        if not isinstance(stats, dict):
            continue
        state = stats.get("state") or "active"
        if state != "active":
            continue  # archived/stale usage is intentional history, not a gap
        try:
            use_count = int(stats.get("use_count") or 0)
        except (TypeError, ValueError):
            use_count = 0
        if use_count < max(1, int(min_uses)):
            continue
        key = str(name).casefold()
        if key in active_names:
            continue
        severity = "high" if use_count >= 10 else "medium"
        if key in all_names:
            canonical = all_names[key]
            gaps.append(_gap(
                "used_skill_inactive", canonical, severity,
                f"常用技能不在 active：{canonical}",
                f"宿主使用记录显示 {canonical} 被使用 {use_count} 次，但它当前不是 active。",
                {"target": canonical, "use_count": use_count, "state": state,
                 "last_used_at": stats.get("last_used_at")},
                {"action": "review_reactivation",
                 "query": canonical,
                 "acceptance": "确认是否恢复 active；若有意停用则无需动作"},
            ))
        else:
            gaps.append(_gap(
                "used_skill_absent", str(name), severity,
                f"高频使用但当前缺失的技能：{name}",
                f"宿主使用记录显示 {name} 被使用 {use_count} 次（state={state}），"
                "当前注册表没有这个 active 技能。",
                {"target": str(name), "use_count": use_count, "state": state,
                 "last_used_at": stats.get("last_used_at")},
                {"action": "search_or_restore",
                 "query": str(name).replace("-", " ").replace("_", " "),
                 "acceptance": f"存在名为 {name} 的 active 技能，或确认该技能已归档不再需要"},
            ))
    return gaps


def _unmet_demand_gaps(ledger):
    if ledger is None:
        return []
    try:
        rows = ledger.entries()
    except (OSError, ValueError):
        return []
    grouped = {}
    for e in rows:
        if e.get("event_type") != "selection":
            continue
        if e.get("recommended_composition"):
            continue
        task = e.get("task")
        if not isinstance(task, str) or not task.strip():
            continue
        key = task.strip()
        slot = grouped.setdefault(key, {"count": 0, "run_ids": [],
                                         "nearest": None, "note": ""})
        slot["count"] += 1
        if len(slot["run_ids"]) < 3:
            slot["run_ids"].append(e.get("run_id"))
        selection = e.get("selection") or {}
        if isinstance(selection, dict):
            if not slot["nearest"] and selection.get("nearest"):
                slot["nearest"] = selection["nearest"]
            if not slot["note"] and selection.get("note"):
                slot["note"] = str(selection["note"])[:240]
    gaps = []
    for task, info in sorted(grouped.items(), key=lambda kv: (-kv[1]["count"], kv[0])):
        excerpt = " ".join(task.split())[:160]
        digest = hashlib.sha256(task.encode("utf-8")).hexdigest()[:12]
        gaps.append(_gap(
            "unmet_demand", excerpt, "medium" if info["count"] >= 2 else "low",
            f"未被现有技能覆盖的任务需求（{info['count']} 次空选择）",
            f"选择器对任务「{excerpt}」返回空组合（run 示例："
            f"{', '.join(str(r) for r in info['run_ids'])}）。",
            {"task_hash": digest, "task_excerpt": excerpt,
             "empty_selections": info["count"], "run_ids": info["run_ids"],
             "nearest": info["nearest"], "note": info["note"]},
            {"action": "search_or_author",
             "query": excerpt,
             "acceptance": "存在能对该任务通过相关性门限并进入组合的技能，或记录为有意无技能任务"},
        ))
    return gaps


def _coverage(skills, ledger, usage, sequences) -> dict:
    """How much evidence each signal actually had to work with.

    A zero-gap result is only as strong as its coverage: references are
    visible only inside explicit boundary ("不适用 / NOT FOR") zones,
    unmet demand only in recorded selection events, and usage/sequence
    signals only when that evidence is supplied. Report the denominator
    next to the conclusion so "0 gaps" never reads as "no gaps exist".
    """
    active = [s for s in skills if s.status == "active"]
    with_zone = 0
    with_targets = 0
    with_parents = 0
    for s in active:
        text = s.trigger_description or s.description or ""
        if _REDIRECT_ZONE.search(text):
            with_zone += 1
            if _redirect_targets(text):
                with_targets += 1
        if getattr(s, "parents", None):
            with_parents += 1
    selection_events = None
    empty_selections = None
    if ledger is not None:
        try:
            rows = ledger.entries()
        except (OSError, ValueError):
            rows = None
        if rows is not None:
            selection_events = sum(
                1 for e in rows if e.get("event_type") == "selection")
            empty_selections = sum(
                1 for e in rows
                if e.get("event_type") == "selection"
                and not e.get("recommended_composition")
                and isinstance(e.get("task"), str) and e["task"].strip())
    seq_links = len(sequences) if isinstance(sequences, list) else 0
    return {
        "reference": {
            "active_skills": len(active),
            "with_boundary_zone": with_zone,
            "with_redirect_targets": with_targets,
            "coverage_pct": (round(100 * with_zone / len(active))
                             if active else 0),
        },
        "lineage": {
            "active_skills": len(active),
            "with_declared_parents": with_parents,
        },
        "ledger": {
            "supplied": ledger is not None,
            "selection_events": selection_events,
            "empty_selections": empty_selections,
        },
        "usage": {
            "supplied": isinstance(usage, dict),
            "entries": len(usage) if isinstance(usage, dict) else 0,
        },
        "sequences": {
            "supplied": seq_links > 0,
            "links": seq_links,
        },
    }


def _verdict(gap_count: int, coverage: dict) -> str:
    ref = coverage["reference"]
    missing = []
    if not coverage["usage"]["supplied"]:
        missing.append("usage evidence not supplied")
    if not coverage["sequences"]["supplied"]:
        missing.append("no sequence links supplied")
    if not coverage["ledger"]["supplied"]:
        missing.append("ledger not supplied")
    elif not coverage["ledger"]["selection_events"]:
        missing.append("no selection events recorded")
    base = (
        f"{gap_count} gap(s) within {ref['coverage_pct']}% reference "
        f"coverage ({ref['with_boundary_zone']}/{ref['active_skills']} "
        "active skills declare a boundary zone)")
    if missing:
        base += "; " + "; ".join(missing)
    if gap_count == 0:
        base += (" — absence of gaps outside this evidence is unknown, "
                 "not established")
    return base


def analyze_gaps(skills, *, ledger=None, usage=None, sequences=None,
                 min_uses: int = 2) -> dict:
    """Return evidence-grounded gap hypotheses. Read-only by construction."""
    all_names, active_names = _skill_name_map(skills)
    gaps = []
    gaps += _missing_reference_gaps(skills, all_names, active_names)
    gaps += _sequence_gaps(skills, sequences, all_names, active_names)
    gaps += _lineage_gaps(skills, all_names, active_names)
    gaps += _usage_gaps(usage, all_names, active_names, min_uses)
    gaps += _unmet_demand_gaps(ledger)
    gaps.sort(key=lambda g: (SEVERITY_ORDER.get(g["severity"], 9),
                             g["kind"], g["subject"]))
    by_kind, by_severity = {}, {}
    for gap in gaps:
        by_kind[gap["kind"]] = by_kind.get(gap["kind"], 0) + 1
        by_severity[gap["severity"]] = by_severity.get(gap["severity"], 0) + 1
    coverage = _coverage(skills, ledger, usage, sequences)
    return {
        "schema": GAP_SCHEMA,
        "summary": {
            "registry_skills": len(skills),
            "active_skills": sum(1 for s in skills if s.status == "active"),
            "gaps": len(gaps),
            "by_kind": by_kind,
            "by_severity": by_severity,
            "min_uses": max(1, int(min_uses)),
            "usage_supplied": coverage["usage"]["supplied"],
            "ledger_supplied": coverage["ledger"]["supplied"],
            # An empty list is not supplied evidence (the CLI passes []
            # when no overlay declares sequences).
            "sequences_supplied": coverage["sequences"]["supplied"],
            "coverage": coverage,
            "verdict": _verdict(len(gaps), coverage),
        },
        "gaps": gaps,
        "approval_gate": (
            "read-only diagnosis: no skill is searched, installed, generated "
            "or activated automatically; suggestions require human approval"),
    }


def render_markdown(result: dict) -> str:
    s = result.get("summary", {})
    lines = [
        "# Skill gaps / 技能缺口",
        "",
        f"Active skills: {s.get('active_skills', 0)} / "
        f"registry {s.get('registry_skills', 0)} · gaps: {s.get('gaps', 0)}",
        "",
    ]
    if s.get("verdict"):
        lines += [f"Coverage: {s['verdict']}.", ""]
    if not result.get("gaps"):
        lines += ["No evidence-backed gaps found within the coverage "
                  "above.", ""]
    for gap in result.get("gaps", []):
        lines += [
            f"## [{gap['severity']}] {gap['title']}",
            "",
            f"- kind: `{gap['kind']}` · subject: `{gap['subject']}`",
            f"- {gap['detail']}",
            f"- suggestion: `{gap['suggestion'].get('action')}` — "
            f"query: `{gap['suggestion'].get('query')}`",
            f"- acceptance: {gap['suggestion'].get('acceptance')}",
            "",
        ]
    lines += [f"> {result.get('approval_gate', '')}", ""]
    return "\n".join(lines)
