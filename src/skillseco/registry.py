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

import fnmatch
import hashlib
import json
import math
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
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
    sha256: str = ""  # SKILL.md content hash for cross-root drift detection
    mtime: str = ""  # SKILL.md mtime in UTC ISO-8601
    yaml_ok: bool = True  # False when a double-quoted scalar has an invalid YAML escape
    loader_visible: bool | None = None  # host loader snapshot saw this name
    platforms: list = field(default_factory=list)
    loadable_on_host: bool | None = None  # None when the skill declares no platforms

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


def _frontmatter_block(text: str) -> str:
    if not text.startswith("---"):
        return ""
    end = text.find("\n---", 3)
    return text[3:end] if end != -1 else ""


# YAML double-quoted scalar escapes (YAML 1.2): \0 \a \b \t \n \v \f \r \e
# \" \/ \\ \N \_ \L \P \x \u \U and escaped space. A Windows path with single
# backslashes inside double quotes is invalid for a strict YAML loader.
_YAML_ESCAPES = set("0abtnvfre \"/\\N_LPxuU")


def _yaml_escape_suspect(block: str) -> bool:
    """True when a double-quoted scalar contains an invalid YAML escape.

    Zero-dependency targeted check for the field-recorded host-loader failure
    (a lenient parser accepts it while strict yaml.safe_load rejects the skill).
    """
    for match in re.finditer(r'"(?:[^"\\]|\\.)*"', block):
        inner = match.group(0)[1:-1]
        i = 0
        while i < len(inner):
            if inner[i] == "\\":
                if i + 1 >= len(inner) or inner[i + 1] not in _YAML_ESCAPES:
                    return True
                i += 2
            else:
                i += 1
    return False


def load_host_snapshot(path) -> set:
    """Names a host loader reported as loaded (list, object, or lines)."""
    text = read_text(Path(path).expanduser())
    try:
        data = json.loads(text)
    except ValueError:
        return {line.strip() for line in text.splitlines() if line.strip()}
    items = data
    if isinstance(data, dict):
        items = data.get("skills", data.get("names", []))
        if isinstance(items, dict):
            items = list(items.keys())
    names = set()
    if isinstance(items, list):
        for item in items:
            if isinstance(item, str) and item.strip():
                names.add(item.strip())
            elif isinstance(item, dict):
                for key in ("skill_name", "frontmatter_name", "name"):
                    value = item.get(key)
                    if isinstance(value, str) and value.strip():
                        names.add(value.strip())
    return names


_PLATFORM_ALIASES = {
    "windows": {"windows", "win32", "win", "nt"},
    "macos": {"macos", "mac", "darwin", "osx"},
    "linux": {"linux", "gnu/linux"},
}


def _host_platform() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def _parse_platforms(fm: dict) -> list:
    raw = fm.get("platforms", fm.get("platform"))
    if raw is None:
        return []
    text = str(raw).strip()
    if not text:
        return []
    if "[" in text:
        end = text.find("]", text.find("["))
        text = text[text.find("[") + 1:end] if end != -1 else text[text.find("[") + 1:]
    text = text.replace("\r", " ").replace("\n", " ")
    out = []
    for part in re.split(r"[,，\s]+", text):
        token = part.strip().strip("\"'").lower()
        if token.startswith("-"):
            token = token[1:].strip()
        if not token or ":" in token:
            continue
        if token not in out:
            out.append(token)
    return out


def _loadable_on_host(platforms: list) -> bool | None:
    if not platforms:
        return None
    declared = set(platforms)
    known = set().union(*_PLATFORM_ALIASES.values())
    if not (declared & known):
        return None
    return bool(declared & _PLATFORM_ALIASES[_host_platform()])


_REDIRECT_REF = re.compile(r"`([^`\r\n]+?SKILL\.md)`")


def _forwarded_target(path: Path, text: str):
    """Resolved SKILL.md target of a short forwarding stub, or None."""
    if len(text.splitlines()) > 25 or len(text.encode("utf-8")) > 4096:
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


def _is_forwarded_pair(a_path: Path, a_text: str, b_path: Path, b_text: str) -> bool:
    a_target, b_target = _forwarded_target(a_path, a_text), _forwarded_target(b_path, b_text)
    if a_target is None and b_target is None:
        return False
    try:
        a_real, b_real = a_path.resolve(), b_path.resolve()
    except OSError:
        return False
    return ((a_target is not None and a_target == b_real)
            or (b_target is not None and b_target == a_real)
            or (a_target is not None and a_target == b_target))


def _walk_skill_files(root_path: Path) -> tuple:
    """Deterministic SKILL.md paths plus scanned-directory mtimes under root.

    os.scandir with cached DirEntry types avoids pathlib.rglob's per-entry
    path construction; on the local Magpie junction layout it is ~2x faster
    and returns the same sorted set.
    """
    found, dirs, stack = [], {}, [str(root_path)]
    while stack:
        directory = stack.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    try:
                        if entry.is_dir(follow_symlinks=True):
                            stack.append(entry.path)
                        elif entry.name == "SKILL.md" and entry.is_file(follow_symlinks=True):
                            found.append(Path(entry.path))
                    except OSError:
                        continue
            dirs[directory] = os.stat(directory).st_mtime_ns
        except OSError:
            continue
    found.sort()
    return found, dirs


def _iter_skill_files(root_path: Path) -> list:
    return _walk_skill_files(root_path)[0]


SCAN_CACHE_VERSION = "scan-v1"


def _scan_cache_path(cache_dir, roots, ignore):
    payload = json.dumps([
        SCAN_CACHE_VERSION, os.getcwd(),
        [str(Path(r).expanduser()) for r in roots], list(ignore),
    ], ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
    return Path(cache_dir).expanduser() / f"scan-{digest}.json"


def _stat_matches(path, mtime_ns, ctime_ns, size):
    try:
        st = os.stat(path)
    except OSError:
        return False
    return (st.st_mtime_ns == mtime_ns and st.st_ctime_ns == ctime_ns
            and st.st_size == size)


def _load_scan_cache(cache_path: Path):
    """Return cached (parsed, duplicates, warnings, encoding_errors,
    ignored_skills) if every recorded directory/file still has the same
    stat identity, else None (caller performs a full scan)."""
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not (isinstance(data, dict) and data.get("version") == SCAN_CACHE_VERSION):
        return None
    try:
        for root, existed, mtime_ns in data["root_states"]:
            p = Path(root)
            if existed:
                if not p.exists() or p.stat().st_mtime_ns != mtime_ns:
                    return None
            elif p.exists():
                return None
        for directory, mtime_ns in data["dirs"]:
            if os.stat(directory).st_mtime_ns != mtime_ns:
                return None
        for real, mtime_ns, ctime_ns, size in data["files"]:
            if not _stat_matches(real, mtime_ns, ctime_ns, size):
                return None
        info = data["file_info"]
        parsed = []
        for name, path, real in data["parsed"]:
            entry = info[real]
            parsed.append((name, Path(path), entry["text"], entry["fm"],
                           entry["sha"], entry["mtime"], entry["yaml_ok"]))
        duplicates = data["duplicates"]
        ignored = int(data.get("ignored_skills", 0))
    except (KeyError, TypeError, ValueError, OSError):
        return None
    return parsed, duplicates, [], [], ignored


def _save_scan_cache(cache_path: Path, root_states, dirs, files,
                     file_info, parsed_refs, duplicates, ignored_skills):
    tmp = None
    try:
        payload = {
            "version": SCAN_CACHE_VERSION,
            "root_states": root_states,
            "dirs": [[d, m] for d, m in dirs.items()],
            "files": files,
            "file_info": file_info,
            "parsed": parsed_refs,
            "duplicates": duplicates,
            "ignored_skills": ignored_skills,
        }
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_path.with_name(f"{cache_path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False,
                                  separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, cache_path)
    except OSError:
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass


def scan(roots, overlay: dict | None = None, stopped: set | None = None,
         meta: set | None = None, ignore: list | None = None,
         prompt_clip: int | None = None,
         host_names: set | None = None, cache_dir=None) -> dict:
    """Scan skill roots. Returns {skills, duplicates, summary, warnings, encoding_errors}.

    overlay: {skill_name: {trigger_description, trigger_description_append,
    triggers, role, family, status, origin, parents}} — the contract-repair
    layer. It fills or extends machine-readable trigger descriptions and
    declares taxonomy without editing the source skills. Append mode repairs
    cross-language contract silence while keeping the original contract.

    meta: maintenance-only skills (e.g. a skill that syncs the skill repo):
    registered and counted, never selected for a task.

    Field-report additions: sha256/mtime per SKILL.md (content drift is no
    longer hidden), yaml_ok escape check, optional ignore globs matched on path
    segments, prompt_clip for the N-char description prefix a host index shows,
    and optional host_names for loader visibility. Platform-declared skills keep
    their registry entry and are marked loadable_on_host.
    """
    overlay = overlay or {}
    stopped = set(stopped or ())
    meta = set(meta or ())
    ignore = [str(p) for p in (ignore or []) if str(p)]
    clip = max(1, int(prompt_clip)) if prompt_clip is not None else None
    parsed = None
    cache_path = _scan_cache_path(cache_dir, roots, ignore) if cache_dir else None
    if cache_path is not None:
        cached_scan = _load_scan_cache(cache_path)
        if cached_scan is not None:
            parsed, duplicates, warnings, encoding_errors, ignored_skills = cached_scan
    if parsed is None:
        parsed, duplicates, seen = [], [], {}
        warnings, encoding_errors = [], []
        ignored_skills = 0
        read_cache = {}
        root_states, dirs_seen, files_seen, file_info = [], {}, [], {}
        parsed_refs = []
        for root in roots:
            root_path = Path(root).expanduser()
            try:
                root_stat = root_path.stat()
                root_states.append([str(root_path), True, root_stat.st_mtime_ns])
                root_exists = True
            except OSError:
                root_states.append([str(root_path), False, None])
                root_exists = False
            if not root_exists:
                continue
            skill_files, root_dirs = _walk_skill_files(root_path)
            dirs_seen.update(root_dirs)
            for f in skill_files:
                if ignore:
                    rel_parts = f.relative_to(root_path).parts[:-1]
                    if any(fnmatch.fnmatch(part, pat)
                           for part in rel_parts for pat in ignore):
                        ignored_skills += 1
                        continue
                try:
                    real = os.path.realpath(f)
                except OSError:
                    real = str(f)
                cached = read_cache.get(real)
                if cached is None:
                    try:
                        raw = f.read_bytes()
                        file_stat = f.stat()
                    except OSError as exc:
                        warnings.append(f"cannot read {f}: {exc}")
                        continue
                    try:
                        text = raw.decode("utf-8-sig")
                    except UnicodeDecodeError:
                        encoding_errors.append(str(f))
                        text = raw.decode("utf-8", errors="replace")
                    fm = _parse_frontmatter(text)
                    sha = hashlib.sha256(raw).hexdigest()
                    mtime = datetime.fromtimestamp(
                        file_stat.st_mtime, tz=timezone.utc).isoformat()
                    yaml_ok = not _yaml_escape_suspect(_frontmatter_block(text))
                    cached = (text, fm, sha, mtime, yaml_ok)
                    read_cache[real] = cached
                    files_seen.append([real, file_stat.st_mtime_ns,
                                       file_stat.st_ctime_ns, file_stat.st_size])
                    file_info[real] = {"text": text, "fm": fm, "sha": sha,
                                       "mtime": mtime, "yaml_ok": yaml_ok}
                text, fm, sha, mtime, yaml_ok = cached
                name = (fm.get("name") or f.parent.name).strip().strip("\"'")
                if not name:
                    warnings.append(f"skill without a name skipped: {f}")
                    continue
                if name in seen:
                    kept_path, kept_sha, kept_text = seen[name]
                    same_content = kept_sha == sha
                    forwarded = (not same_content and _is_forwarded_pair(
                        Path(kept_path), kept_text, f, text))
                    duplicates.append({
                        "name": name, "kept": kept_path, "ignored": str(f),
                        "kept_sha256": kept_sha, "ignored_sha256": sha,
                        "same_content": same_content,
                        "redirect_stub": forwarded,
                    })
                    continue
                seen[name] = (str(f), sha, text)
                parsed.append((name, f, text, fm, sha, mtime, yaml_ok))
                parsed_refs.append([name, str(f), real])
        if (cache_path is not None and not warnings and not encoding_errors
                and files_seen):
            _save_scan_cache(cache_path, root_states, dirs_seen, files_seen,
                             file_info, parsed_refs, duplicates, ignored_skills)

    names = {name for name, *_ in parsed}
    skills = []
    for name, f, text, fm, sha, mtime, yaml_ok in parsed:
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
        if clip is not None:
            trigger_desc = trigger_desc[:clip].strip()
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
        platforms = _parse_platforms(fm)
        skills.append(Skill(
            name=name, path=str(f), description=desc,
            trigger_description=trigger_desc, triggers=triggers,
            role=role, family=family, status=status,
            description_source=source, chars=len(text),
            parents=parents, origin=origin,
            body=text[text.find("\n---", 3) + 4:] if text.startswith("---")
            and text.find("\n---", 3) != -1 else text,
            sha256=sha, mtime=mtime, yaml_ok=yaml_ok,
            loader_visible=((name in host_names) if host_names is not None else None),
            platforms=platforms, loadable_on_host=_loadable_on_host(platforms),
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
        "content_drift": sorted({d["name"] for d in duplicates
                                 if not d["same_content"]
                                 and not d.get("redirect_stub")}),
        "yaml_suspect": [s.name for s in skills if not s.yaml_ok],
        "loader_hidden": ([s.name for s in skills if s.loader_visible is False]
                          if host_names is not None else None),
        "prompt_clip": clip,
        "ignored_skills": ignored_skills,
        "unloadable_on_host": [s.name for s in skills
                               if s.loadable_on_host is False],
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


PAIR_CACHE_VERSION = "pair-v1"


def _pair_cache_file(embedder, active, texts):
    """Derived pair-similarity cache path, or None when the embedder has no
    content-addressed cache directory (custom/TF-IDF embedders skip it)."""
    marker = getattr(embedder, "cache_path", None)
    if marker is None:
        return None
    signature = json.dumps([
        PAIR_CACHE_VERSION, embedder.name,
        bool(getattr(embedder, "center_embeddings", False)),
        getattr(embedder, "model", ""), getattr(embedder, "base_url", ""),
        [[s.name, t] for s, t in zip(active, texts)],
    ], ensure_ascii=False, separators=(",", ":"))
    digest = hashlib.sha256(signature.encode("utf-8")).hexdigest()[:16]
    return Path(marker).with_name(f"pairs-{digest}.json")


def _load_pair_cache(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not (isinstance(data, dict) and data.get("version") == 1
            and isinstance(data.get("pairs"), list)):
        return None
    out = []
    for item in data["pairs"]:
        if not (isinstance(item, (list, tuple)) and len(item) == 3
                and isinstance(item[0], str) and isinstance(item[1], str)):
            return None
        similarity = item[2]
        if isinstance(similarity, bool) or not isinstance(similarity, (int, float)):
            return None
        out.append({"a": item[0], "b": item[1], "similarity": float(similarity)})
    return out


def _save_pair_cache(path, pairs) -> None:
    tmp = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps({
            "version": 1,
            "pairs": [[p["a"], p["b"], p["similarity"]] for p in pairs],
        }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        if tmp is not None:
            try:
                tmp.unlink()
            except OSError:
                pass


def pair_similarities(skills, embedder) -> list:
    """All active-pair trigger similarities, descending."""
    active = [s for s in skills if s.status == "active"]
    if len(active) < 2:
        return []
    texts = [_strip_template_boilerplate(s.trigger_description)
             for s in active]
    cache_file = _pair_cache_file(embedder, active, texts)
    if cache_file is not None:
        cached = _load_pair_cache(cache_file)
        if cached is not None:
            return cached
    vecs = embedder.embed(texts)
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
    result = sorted(out, key=lambda x: (-x["similarity"], x["a"], x["b"]))
    if cache_file is not None:
        _save_pair_cache(cache_file, result)
    return result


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
