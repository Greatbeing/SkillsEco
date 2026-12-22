"""Population registry: cross-host inventory of skills.

Scans skill directories (each skill = a folder containing SKILL.md with
optional YAML frontmatter), builds a machine-readable registry, fills in
missing trigger descriptions from the skill body or an overlay file, and
detects niche overlap between skills.

A skill whose contract is not machine-readable cannot be selected
reliably — the founding MVP measured exactly that failure (keyword
selection picked nothing for Chinese tasks against English descriptions,
and several skills had no description at all). The registry therefore
records *where* each trigger description came from, so contract silence
is visible instead of silent.

Everything here is UTF-8. Personal taxonomies (roles, families, sequence
chains, contract repairs) belong in an overlay file, not in this module;
the built-in role/family heuristics only use generic naming conventions.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .dense import center_vectors, dot
from .io_utils import read_text

# Role order for sequencing a composition:
# frame -> research -> analyze -> build/write -> visual -> verify -> gate.
# Style engines ("write") are substitutes for one another: the selector
# keeps only the best "write" member.
ROLE_ORDER = {"frame": 0, "research": 1, "analyze": 2, "build": 3, "write": 4,
              "visual": 5, "verify": 6, "gate": 7, "other": 3}
ROLES = tuple(ROLE_ORDER)
# Legacy overlay/frontmatter role names from earlier taxonomies. Old user
# configs must keep working: aliases map onto the current role set instead
# of failing the whole scan (Experiment 001 found `diagnose` breaking
# `select` out of the box for the existing user config).
ROLE_ALIASES = {
    "diagnose": "analyze", "diagnosis": "analyze", "debug": "analyze",
    "debugging": "analyze", "investigate": "research",
    "planning": "frame", "plan": "frame", "writing": "write",
    "coding": "build", "implement": "build", "review": "verify",
    "testing": "verify", "design": "visual",
}


def _normalize_role(raw: str) -> str:
    """Map a declared role onto ROLES, or '' if unknown."""
    raw = (raw or "").strip().lower()
    if raw in ROLE_ORDER:
        return raw
    return ROLE_ALIASES.get(raw, "")
STATUSES = ("active", "stopped", "retired", "meta")

# Generic name heuristics only. Library-specific roles belong in the
# overlay file (`examples/trigger-overlay.json` is the author's own).
ROLE_HINTS = [
    ("frame", ("grill", "spec", "teach", "plan", "brainstorm", "questionnaire",
               "requirements", "规划", "计划", "教学", "头脑风暴")),
    ("research", ("research", "search", "investigat", "survey", "literature",
                  "调研", "研究", "检索")),
    ("analyze", ("analy", "distill", "decompos", "deconstruct", "diagnos",
                 "分析", "拆解", "诊断")),
    ("verify", ("verif", "review", "audit", "postmortem", "lint", "checker",
                "reviewer", "检查", "审查", "审计", "验证")),
    ("gate", ("gate", "preflight", "guard", "compliance", "approval",
              "审批", "预检", "合规", "守卫")),
    ("write", ("writing", "writer", "writes", "prose", "copywrit",
               "写作", "文案", "撰写")),
    ("visual", ("visual", "image", "diagram", "design", "graphic", "chart",
                "视觉", "图像", "设计", "图表")),
    ("build", ("build", "create", "implement", "deploy", "refactor", "tdd",
               "motion", "develop", "开发", "构建", "实现", "部署")),
]


@dataclass
class Skill:
    name: str
    path: str
    description: str = ""
    trigger_description: str = ""
    triggers: list = field(default_factory=list)
    role: str = "other"
    family: str = "core"
    status: str = "active"  # active | stopped | retired | meta (maintenance-only, never selected)
    description_source: str = "missing"  # frontmatter | derived | overlay | overlay_append | missing
    chars: int = 0  # total SKILL.md characters (what activation loads)
    parents: list = field(default_factory=list)  # speciation lineage, if bred
    origin: str = "unknown"  # curated | external | bred | self-generated | unknown (RSI quarantine lane)
    body: str = ""  # SKILL.md body after frontmatter; body-aware retrieval
    # index (Experiment 003). Never serialized: to_dict drops it.

    @property
    def contract_complete(self) -> bool:
        """Machine-readable contract: a real description plus trigger terms."""
        return bool(self.trigger_description) and bool(self.triggers)

    @property
    def metadata_cost(self) -> int:
        """Characters a selector reads to score this skill (name + trigger contract)."""
        return len(self.trigger_description) + len(self.name)

    @property
    def activation_cost(self) -> int:
        """Estimated context cost of activating this skill: the full SKILL.md
        character count when known (the text actually loaded into context),
        falling back to metadata length for synthetic Skill objects."""
        return self.chars or self.metadata_cost

    def to_dict(self) -> dict:
        d = asdict(self)
        d.pop("body", None)
        d["contract_complete"] = self.contract_complete
        d["metadata_cost"] = self.metadata_cost
        d["activation_cost"] = self.activation_cost
        return d


def _parse_frontmatter(text: str) -> dict:
    """Minimal YAML-subset parser: `key: value` plus folded/literal blocks."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    block = text[3:end]
    out, key, buf = {}, None, []
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if m and not line.startswith((" ", "\t")):
            if key is not None:
                out[key] = _clean_scalar(" ".join(buf))
            key, buf = m.group(1), []
            val = m.group(2).strip()
            if val not in (">-", ">", "|", "|-", "", ">+", "|+"):
                buf.append(val)
        elif key is not None and line.strip():
            buf.append(line.strip())
    if key is not None:
        out[key] = _clean_scalar(" ".join(buf))
    return out


def _clean_scalar(value: str) -> str:
    v = " ".join(value.split()).strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1].strip()
    return v


def _derive_description(text: str) -> str:
    """First real paragraph of the body (skipping frontmatter and headings)."""
    body = re.sub(r"^---.*?^---\s*", "", text, count=1, flags=re.S | re.M)
    for para in re.split(r"\n\s*\n", body):
        p = " ".join(para.split())
        if p and not p.startswith("#") and len(p) > 30:
            return p[:400]
    return ""


def _extract_triggers(name: str, description: str) -> list:
    words = re.findall(r"[a-z][a-z0-9_-]{2,}", (name + " " + description).lower())
    han = re.findall(r"[\u4e00-\u9fff]{2,}", description)
    seen, out = set(), []
    for w in words + han:
        if w not in seen:
            seen.add(w)
            out.append(w)
    return out[:24]


def _infer_role(name: str) -> str:
    low = name.lower()
    return next((r for r, hints in ROLE_HINTS if any(h in low for h in hints)), "other")


def _infer_family(name: str, all_names: set) -> str:
    """Generic naming-convention grouping: shared hyphen prefix (ljg-*, azure-*)
    or the conventional `*-writing` style-engine suffix."""
    if name.endswith("-writing"):
        return "writing-engines"
    if "-" in name:
        prefix = name.split("-", 1)[0]
        if prefix and sum(1 for n in all_names if n.split("-", 1)[0] == prefix) >= 2:
            return prefix
    return "core"


def _split_names(value) -> list:
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple)) else str(value).replace("\n", ",").split(",")
    out = []
    for x in items:
        s = str(x).strip().strip("\"'")
        if s and s not in out:
            out.append(s)
    return out


def _overlay_string(ov: dict, key: str, name: str) -> str:
    value = ov.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"overlay field {key!r} for {name!r} must be a string")
    return value.strip()


def scan(roots, overlay: dict | None = None, stopped: set | None = None,
         meta: set | None = None) -> dict:
    """Scan skill roots. Returns {skills, duplicates, summary, warnings, encoding_errors}.

    overlay: {skill_name: {trigger_description, trigger_description_append,
    triggers, role, family, status, origin, parents}} — the contract-repair
    layer. It fills or extends machine-readable trigger descriptions and
    declares taxonomy without editing the source skills. Append mode repairs
    cross-language contract silence while keeping the original contract.

    meta: maintenance-only skills (e.g. a skill that syncs the skill repo):
    registered and counted, never selected for a task.
    """
    overlay = overlay or {}
    stopped = set(stopped or ())
    meta = set(meta or ())
    parsed, duplicates, seen = [], [], {}
    warnings, encoding_errors = [], []
    for root in roots:
        root_path = Path(root).expanduser()
        if not root_path.exists():
            continue
        for f in sorted(root_path.rglob("SKILL.md")):
            try:
                raw = f.read_bytes()
            except OSError as exc:
                warnings.append(f"cannot read {f}: {exc}")
                continue
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                encoding_errors.append(str(f))
                text = raw.decode("utf-8", errors="replace")
            fm = _parse_frontmatter(text)
            name = (fm.get("name") or f.parent.name).strip().strip("\"'")
            if not name:
                warnings.append(f"skill without a name skipped: {f}")
                continue
            if name in seen:
                duplicates.append({"name": name, "kept": seen[name], "ignored": str(f)})
                continue
            seen[name] = str(f)
            parsed.append((name, f, text, fm))

    names = {name for name, _, _, _ in parsed}
    skills = []
    for name, f, text, fm in parsed:
        ov = overlay.get(name, {})
        if not isinstance(ov, dict):
            raise ValueError(f"overlay entry for {name!r} must be a JSON object")
        desc = str(fm.get("description") or "").strip()
        source = "frontmatter" if desc else "missing"
        if not desc:
            desc = _derive_description(text)
            source = "derived" if desc else "missing"
        trigger_override = _overlay_string(ov, "trigger_description", name)
        trigger_append = _overlay_string(ov, "trigger_description_append", name)
        trigger_desc = trigger_override or desc
        if trigger_override:
            source = "overlay"
        if trigger_append:
            trigger_desc = (trigger_desc + " " + trigger_append).strip()
            if source == "frontmatter":
                source = "overlay_append"
        triggers = _extract_triggers(name, trigger_desc)
        ov_triggers = ov.get("triggers") or []
        if not isinstance(ov_triggers, list):
            raise ValueError(f"overlay field 'triggers' for {name!r} must be a list")
        for trig in ov_triggers:
            trig = str(trig).strip()
            if trig and trig not in triggers:
                triggers.append(trig)

        role_raw = _overlay_string(ov, "role", name).lower()
        fm_role = str(fm.get("role") or "").strip().lower()
        # Declared roles are taxonomy hints, not safety controls: a legacy
        # alias maps onto the current set and an unknown value warns and
        # falls back to inference. Neither may break the whole scan --
        # config drift must degrade visibly, not fail selection outright.
        if role_raw:
            role = _normalize_role(role_raw)
            if not role:
                warnings.append(
                    f"{name}: unknown overlay role {role_raw!r} "
                    f"(expected one of {ROLES}); inferred instead")
                role = _infer_role(name)
            elif role != role_raw:
                warnings.append(
                    f"{name}: legacy overlay role {role_raw!r} mapped to {role!r}")
        elif fm_role:
            role = _normalize_role(fm_role)
            if not role:
                warnings.append(f"{name}: unknown frontmatter role {fm_role!r}; inferred instead")
                role = _infer_role(name)
        else:
            role = _infer_role(name)

        family = (_overlay_string(ov, "family", name)
                  or str(fm.get("family") or "").strip()
                  or _infer_family(name, names))

        status = _overlay_string(ov, "status", name) or (
            "meta" if name in meta else "stopped" if name in stopped else "active")
        if status not in STATUSES:
            warnings.append(
                f"{name}: unknown status {status!r} "
                f"(expected one of {STATUSES}); treated as stopped "
                "(fail-safe: never selected until fixed)")
            status = "stopped"

        parents = _split_names(ov.get("parents")) if ov.get("parents") is not None else _split_names(fm.get("parents"))
        origin = str(ov.get("origin") or fm.get("origin") or fm.get("provenance")
                     or "unknown").strip().strip("\"'").lower() or "unknown"
        skills.append(Skill(
            name=name, path=str(f), description=desc,
            trigger_description=trigger_desc, triggers=triggers,
            role=role, family=family, status=status,
            description_source=source, chars=len(text),
            parents=parents, origin=origin,
            body=text[text.find("\n---", 3) + 4:] if text.startswith("---")
            and text.find("\n---", 3) != -1 else text,
        ))

    summary = {
        "total": len(skills),
        "active": sum(s.status == "active" for s in skills),
        "stopped": sum(s.status == "stopped" for s in skills),
        "retired": sum(s.status == "retired" for s in skills),
        "meta": sum(s.status == "meta" for s in skills),
        "contract_complete": sum(s.contract_complete for s in skills),
        "contract_silent": [s.name for s in skills if not s.contract_complete],
        "origins": {o: sum(s.origin == o for s in skills)
                    for o in sorted({s.origin for s in skills})},
        "families": {f: sum(s.family == f for s in skills)
                     for f in sorted({s.family for s in skills})},
        "description_sources": {src: sum(s.description_source == src for s in skills)
                                for src in ("frontmatter", "derived", "overlay",
                                            "overlay_append", "missing")},
        "overlay_unused": sorted(set(overlay) - names),
    }
    return {"skills": skills, "duplicates": duplicates, "summary": summary,
            "warnings": warnings, "encoding_errors": encoding_errors}


def load_overlay(path) -> dict:
    """Load the contract-repair overlay. Legacy flat `{skill: {...}}` files and
    sectioned files (`{"skills": {...}, "sequences": [...]}`) both work."""
    if not path:
        return {}
    data = json.loads(read_text(path))
    if not isinstance(data, dict):
        raise ValueError(f"overlay must be a JSON object: {path}")
    reserved = {"skills", "sequences", "boilerplate"}
    entries = {k: v for k, v in data.items()
               if not k.startswith("_") and k not in reserved and isinstance(v, dict)}
    nested = data.get("skills")
    if isinstance(nested, dict):
        entries.update({k: v for k, v in nested.items()
                        if not k.startswith("_") and isinstance(v, dict)})
    return entries


def load_sequences(path) -> list:
    """Load directed sequence links declared by an overlay/config file.

    Each link is a dict with chain, from, to, basis, evidence. Legacy
    5-tuples/lists (chain, from, to, basis, evidence) are accepted too.
    """
    if not path:
        return []
    data = json.loads(read_text(path))
    if not isinstance(data, dict):
        raise ValueError(f"overlay must be a JSON object: {path}")
    seqs = data.get("sequences")
    if seqs is None:
        return []
    if not isinstance(seqs, list):
        raise ValueError(f"overlay 'sequences' must be a list: {path}")
    out = []
    for idx, item in enumerate(seqs):
        if isinstance(item, (list, tuple)) and len(item) == 5:
            chain, a, b, basis, ev = item
        elif isinstance(item, dict):
            chain = item.get("chain", "sequence")
            a = item.get("from") or item.get("source")
            b = item.get("to") or item.get("target")
            basis = item.get("basis", "")
            ev = item.get("evidence", "weak")
        else:
            raise ValueError(f"sequences[{idx}] must be an object or 5-item list")
        if not a or not b:
            raise ValueError(f"sequences[{idx}] needs both 'from' and 'to'")
        ev = str(ev).strip().lower()
        if ev not in ("weak", "medium", "strong"):
            raise ValueError(f"sequences[{idx}] evidence must be weak/medium/strong, got {ev!r}")
        out.append({"chain": str(chain), "from": str(a).strip(), "to": str(b).strip(),
                    "basis": str(basis), "evidence": ev})
    return out


_TEMPLATE_BOILERPLATE = [
    # Shared writing-engine contract template: every engine repeats
    # "10 atoms + composition rules + style fingerprint / three usages /
    # not-applicable: <same cross-reference list>". That shared scaffolding
    # inflated niche similarity although the engines discriminated cleanly —
    # a false positive. Niche similarity must measure the niche, not the
    # template it was written in.
    re.compile(r"核心是\s*\d+\s*个原子操作\s*\+\s*组合规则\s*\+\s*风格指纹"),
    re.compile(r"三个用法[:：]"),
    re.compile(r"②[^③]*?原子"),
    re.compile(r"③[^不]*?手法"),
    re.compile(r"不适用[:：].*$", re.S),
    # English twin of the 不适用 tail: "NOT FOR <sibling's domain>" names
    # the neighbour's niche, so mirrored pairs (create vs studio) scored
    # as duplicates precisely because they were differentiated.
    re.compile(r"\bNOT\s+FOR\b.*$", re.S | re.I),
]


def _strip_template_boilerplate(text: str) -> str:
    for pat in _TEMPLATE_BOILERPLATE:
        text = pat.sub("", text)
    return text


def pair_similarities(skills, embedder) -> list:
    """All active-pair trigger similarities, descending."""
    active = [s for s in skills if s.status == "active"]
    if len(active) < 2:
        return []
    vecs = embedder.embed([_strip_template_boilerplate(s.trigger_description)
                           for s in active])
    if getattr(embedder, "center_embeddings", False):
        vecs, _ = center_vectors(vecs)
    out = []
    if getattr(embedder, "dense_vectors", False):
        # Dense vectors: hoist norms out of the O(n^2) pair loop.
        norms = [math.sqrt(dot(v, v)) or 1.0 for v in vecs]
        for i in range(len(active)):
            vi, ni = vecs[i], norms[i]
            for j in range(i + 1, len(active)):
                sim = dot(vi, vecs[j]) / (ni * norms[j])
                out.append({"a": active[i].name, "b": active[j].name,
                            "similarity": round(sim, 3)})
    else:
        for i in range(len(active)):
            for j in range(i + 1, len(active)):
                out.append({"a": active[i].name, "b": active[j].name,
                            "similarity": round(embedder.cosine(vecs[i], vecs[j]), 3)})
    return sorted(out, key=lambda x: (-x["similarity"], x["a"], x["b"]))


# Backward-compatible alias.
_pair_similarities = pair_similarities


def niche_overlaps(skills, embedder, threshold: float | None = None) -> list:
    """Pairs of active skills whose trigger descriptions are near-duplicates:
    niche-overlap competition, a merge-or-differentiate candidate.

    The default follows the embedder's calibrated threshold (TF-IDF 0.45,
    centered dense 0.60); an explicit threshold always wins."""
    if threshold is None:
        threshold = getattr(embedder, "niche_overlap", 0.45)
    return [p for p in pair_similarities(skills, embedder)
            if p["similarity"] >= threshold]


def nearest_niche_pairs(skills, embedder, top_n: int = 5) -> list:
    """Closest active pairs regardless of threshold. An empty overlap list
    under a degraded lexical embedder is not a clean bill of health; the
    nearest pairs show how close the population came to the threshold."""
    return pair_similarities(skills, embedder)[:top_n]
