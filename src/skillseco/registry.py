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
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Role order for sequencing a composition:
# frame -> research -> analyze -> build/write -> visual -> verify -> gate.
# The writing layer needs its own roles (2026-12-18 writing-engines test):
# 17 style engines + cangjie all landed in "other", so a decompose-then-write
# task could not form an analyze+write composition. Style engines are
# substitutes for one another (one text, one voice), unlike research skills
# which complement; the selector keeps only the best "write" member.
ROLE_ORDER = {"frame": 0, "research": 1, "analyze": 2, "build": 3, "write": 4,
              "visual": 5, "verify": 6, "gate": 7, "other": 3}
ROLE_HINTS = [
    ("frame", ["grill", "spec", "teach", "active-learning", "find-skills", "planning"]),
    ("research", ["research", "borrowing", "monid", "scrapling", "search"]),
    ("analyze", ["cangjie"]),
    ("verify", ["verification", "verified-repair", "review", "diagnosing", "checker", "postmortem", "analyzer", "reviewer", "audit"]),
    ("gate", ["gate", "breaker", "preflight", "coach", "guard"]),
    ("write", ["-writing", "ljg-writes"]),
    ("visual", ["ljg-card"]),
    ("build", ["tdd", "anatomy", "motion", "remotion", "reelcue", "create", "build"]),
]


@dataclass
class Skill:
    name: str
    path: str
    description: str = ""
    trigger_description: str = ""
    triggers: list = field(default_factory=list)
    role: str = "other"
    status: str = "active"  # active | stopped | retired | meta (maintenance-only, never selected)
    description_source: str = "missing"  # frontmatter | derived | overlay | missing
    chars: int = 0
    parents: list = field(default_factory=list)  # speciation lineage, if bred
    origin: str = "unknown"  # curated | external | bred | self-generated | unknown (RSI quarantine lane)

    @property
    def contract_complete(self) -> bool:
        """Machine-readable contract: a real description plus trigger terms."""
        return bool(self.trigger_description) and bool(self.triggers)

    @property
    def activation_cost(self) -> int:
        """Estimated context cost of activating this skill (chars of its
        trigger description — what a selector must spend to consider it)."""
        return len(self.trigger_description) + len(self.name)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["contract_complete"] = self.contract_complete
        d["activation_cost"] = self.activation_cost
        return d


def _parse_frontmatter(text: str) -> dict:
    """Minimal YAML-subset parser: `key: value` plus folded blocks (>-, >)."""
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
                out[key] = " ".join(buf).strip()
            key, buf = m.group(1), []
            val = m.group(2).strip()
            if val not in (">-", ">", "|-", "|", ""):
                buf.append(val.strip("\"'"))
        elif key is not None and line.strip():
            buf.append(line.strip())
    if key is not None:
        out[key] = " ".join(buf).strip()
    return out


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
    return next((r for r, hints in ROLE_HINTS if any(h in name for h in hints)), "other")


def scan(roots, overlay: dict | None = None, stopped: set | None = None,
         meta: set | None = None) -> dict:
    """Scan skill roots. Returns {skills: [...], duplicates: [...], summary: {...}}.

    overlay: {skill_name: {trigger_description, trigger_description_append,
    triggers, role, status}} — the contract-repair layer: fills or extends
    machine-readable trigger descriptions without editing the source skills.
    Append mode repairs cross-language contract silence (e.g. an English
    description invisible to Chinese tasks under lexical selection) while
    keeping the original contract intact.
    meta: maintenance-only skills (e.g. a skill that syncs the skill repo):
    registered and counted, never selected for a task.
    """
    overlay = overlay or {}
    stopped = stopped or set()
    meta = meta or set()
    skills, duplicates, seen = [], [], {}
    for root in roots:
        root = Path(root).expanduser()
        if not root.exists():
            continue
        for f in sorted(root.rglob("SKILL.md")):
            text = f.read_text(errors="ignore")
            fm = _parse_frontmatter(text)
            name = (fm.get("name") or f.parent.name).strip().strip("\"'")
            if name in seen:
                duplicates.append({"name": name, "kept": seen[name], "ignored": str(f)})
                continue
            seen[name] = str(f)
            desc = (fm.get("description") or "").strip()
            source = "frontmatter" if desc else "missing"
            if not desc:
                desc = _derive_description(text)
                source = "derived" if desc else "missing"
            ov = overlay.get(name, {})
            trigger_desc = ov.get("trigger_description") or desc
            if ov.get("trigger_description"):
                source = "overlay"
            if ov.get("trigger_description_append"):
                trigger_desc = (trigger_desc + " " +
                                ov["trigger_description_append"]).strip()
                if source == "frontmatter":
                    source = "overlay_append"
            triggers = _extract_triggers(name, trigger_desc)
            for trig in ov.get("triggers") or []:
                if trig not in triggers:
                    triggers.append(trig)
            status = ov.get("status") or ("meta" if name in meta else
                                          "stopped" if name in stopped else "active")
            skills.append(Skill(
                name=name, path=str(f), description=desc,
                trigger_description=trigger_desc, triggers=triggers,
                role=ov.get("role") or _infer_role(name),
                status=status, description_source=source, chars=len(text),
                parents=[x.strip() for x in str(
                    ov.get("parents") or fm.get("parents") or "").split(",")
                    if x.strip()],
                origin=str(ov.get("origin") or fm.get("origin")
                           or fm.get("provenance") or "unknown").strip().lower(),
            ))
    summary = {
        "total": len(skills),
        "active": sum(s.status == "active" for s in skills),
        "stopped": sum(s.status == "stopped" for s in skills),
        "meta": sum(s.status == "meta" for s in skills),
        "contract_complete": sum(s.contract_complete for s in skills),
        "contract_silent": [s.name for s in skills if not s.contract_complete],
        "origins": {o: sum(s.origin == o for s in skills)
                    for o in sorted({s.origin for s in skills})},
        "description_sources": {src: sum(s.description_source == src for s in skills)
                                for src in ("frontmatter", "derived", "overlay", "overlay_append", "missing")},
    }
    return {"skills": skills, "duplicates": duplicates, "summary": summary}


def load_overlay(path) -> dict:
    if not path:
        return {}
    data = json.loads(Path(path).expanduser().read_text())
    return {k: v for k, v in data.items() if not k.startswith("_")}


_TEMPLATE_BOILERPLATE = [
    # Writing-engine contract template (2026-12-18): every engine repeats
    # "10 atoms + composition rules + style fingerprint / three usages /
    # not-applicable: <same cross-reference list>". That shared scaffolding
    # inflated luxun x zhangailing to 0.56 (overlap threshold 0.45) although
    # selection discriminated them cleanly — a false positive. Niche
    # similarity must measure the niche, not the template it was written in.
    re.compile(r"核心是\s*\d+\s*个原子操作\s*\+\s*组合规则\s*\+\s*风格指纹"),
    re.compile(r"三个用法[:：]"),
    re.compile(r"②[^③]*?原子"),
    re.compile(r"③[^不]*?手法"),
    re.compile(r"不适用[:：].*$", re.S),
]


def _strip_template_boilerplate(text: str) -> str:
    for pat in _TEMPLATE_BOILERPLATE:
        text = pat.sub("", text)
    return text


def _pair_similarities(skills, embedder) -> list:
    active = [s for s in skills if s.status == "active"]
    if len(active) < 2:
        return []
    vecs = embedder.embed([_strip_template_boilerplate(s.trigger_description)
                           for s in active])
    out = []
    for i in range(len(active)):
        for j in range(i + 1, len(active)):
            out.append({"a": active[i].name, "b": active[j].name,
                        "similarity": round(embedder.cosine(vecs[i], vecs[j]), 3)})
    return sorted(out, key=lambda x: -x["similarity"])


def niche_overlaps(skills, embedder, threshold: float = 0.45) -> list:
    """Pairs of active skills whose trigger descriptions are near-duplicates:
    niche-overlap competition, a merge-or-differentiate candidate."""
    return [p for p in _pair_similarities(skills, embedder)
            if p["similarity"] >= threshold]


def nearest_niche_pairs(skills, embedder, top_n: int = 5) -> list:
    """Closest active pairs regardless of threshold. An empty overlap list
    under a degraded lexical embedder is not a clean bill of health; the
    nearest pairs show how close the population came to the threshold."""
    return _pair_similarities(skills, embedder)[:top_n]
