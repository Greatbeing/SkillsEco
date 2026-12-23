"""UTF-8 text helpers.

The ledger follows the person, not the host: every text file SkillsEco
reads or writes names UTF-8 explicitly instead of relying on the host
locale (Windows defaults to a legacy ANSI code page such as cp936).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ENCODING = "utf-8"


def default_cache_dir() -> Path:
    raw = (os.environ.get("SKILLSECO_CACHE_DIR") or "").strip()
    return Path(raw).expanduser() if raw else Path.home() / ".skillseco" / "cache"


def read_text(path, *, errors: str = "strict") -> str:
    """Read a UTF-8 text file, accepting a leading BOM."""
    return Path(path).expanduser().read_text(encoding="utf-8-sig", errors=errors)


def write_text(path, text: str, *, newline: str | None = "\n") -> Path:
    """Write UTF-8 text, creating parent directories, with LF newlines."""
    p = Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding=ENCODING, newline=newline)
    return p


def configure_stdio() -> None:
    """Emit UTF-8 on pipes/files regardless of the host code page.

    Attached consoles keep Python's native Unicode console I/O, so Chinese
    text renders correctly in terminals while captured output (pipes,
    redirects, editor tasks) stays valid UTF-8.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream is None or stream.isatty():
                continue
            if (stream.encoding or "").lower() not in ("utf-8", "utf8"):
                stream.reconfigure(encoding=ENCODING, errors="replace")
        except (AttributeError, OSError, ValueError):
            pass
