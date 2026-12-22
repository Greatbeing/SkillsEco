#!/usr/bin/env python3
"""Regenerate the local README badges from live project data.

The SVGs live in .github/badges/ and are committed by the
"Update README badges" workflow. Serving them from the repository
keeps badge rendering independent of third-party badge caches.

Zero dependencies: standard library only.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
BADGES_DIR = ROOT / ".github" / "badges"
DEFAULT_REPO = "Greatbeing/SkillsEco"
PACKAGE = "skillseco"

# Brand palette, mirrored from site/styles.css.
INK = "#0f2119"
CREAM = "#eef0e6"
ACCENT = "#ef532d"
ACCENT_DEEP = "#b9381c"
FAM_RESEARCH = "#3b6b55"
FAM_WRITING = "#7d5229"
FAM_BUILD = "#3f6477"
MUTED = "#52675c"

HEIGHT = 24
FONT_SIZE = 11
LABEL_PADDING = 11
VALUE_PADDING = 11


def _char_width(char: str) -> float:
    """Approximate DejaVu Sans bold advance width at 11px."""
    if char in "il.,:;|!'`":
        return 3.8
    if char in "fjrtI/()[]-":
        return 4.8
    if char in "mwMW":
        return 9.8
    if char == " ":
        return 3.8
    if char.isupper():
        return 7.8
    if char.isdigit():
        return 7.2
    return 6.5


def _text_width(text: str) -> float:
    return sum(_char_width(c) for c in text)


def render_badge(
    label: str,
    value: str,
    value_bg: str,
    *,
    value_fg: str = CREAM,
    label_bg: str = INK,
    label_fg: str = CREAM,
) -> str:
    """Return a flat, rounded SVG badge with a subtle top-light gradient."""
    label_w = max(22, round(_text_width(label) + 2 * LABEL_PADDING))
    value_w = max(22, round(_text_width(value) + 2 * VALUE_PADDING))
    total = label_w + value_w
    alt = escape(f"{label}: {value}")
    label_x = label_w / 2
    value_x = label_w + value_w / 2
    font = "'DejaVu Sans',Verdana,Geneva,sans-serif"

    def text(x: float, y: float, fill: str, opacity: str, content: str) -> str:
        return (
            f'    <text x="{x:g}" y="{y:g}" fill="{fill}" fill-opacity="{opacity}" '
            f'text-anchor="middle">{escape(content)}</text>'
        )

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total}" height="{HEIGHT}" '
        f'viewBox="0 0 {total} {HEIGHT}" role="img" aria-label="{alt}">',
        f"  <title>{alt}</title>",
        "  <defs>",
        '    <clipPath id="frame">'
        f'<rect width="{total}" height="{HEIGHT}" rx="4"/></clipPath>',
        '    <linearGradient id="gloss" x2="0" y2="100%">',
        '      <stop offset="0" stop-color="#ffffff" stop-opacity=".14"/>',
        '      <stop offset="1" stop-color="#000000" stop-opacity=".10"/>',
        "    </linearGradient>",
        "  </defs>",
        '  <g clip-path="url(#frame)">',
        f'    <rect width="{label_w}" height="{HEIGHT}" fill="{label_bg}"/>',
        f'    <rect x="{label_w}" width="{value_w}" height="{HEIGHT}" fill="{value_bg}"/>',
        f'    <rect width="{total}" height="{HEIGHT}" fill="url(#gloss)"/>',
        "  </g>",
        f'  <g font-family="{font}" font-size="{FONT_SIZE}" font-weight="600">',
        text(label_x, 16.5, "#000000", ".35", label),
        text(label_x, 15.5, label_fg, "1", label),
        text(value_x, 16.5, "#000000", ".35", value),
        text(value_x, 15.5, value_fg, "1", value),
        "  </g>",
        "</svg>",
        "",
    ]
    return "\n".join(lines)


def format_count(number: int) -> str:
    return f"{number:,}"


def tests_badge_state(conclusion: str | None) -> tuple[str, str, str]:
    """Map a workflow conclusion to (value, background, foreground)."""
    if conclusion == "success":
        return "passing", FAM_RESEARCH, CREAM
    if conclusion in {"failure", "timed_out", "startup_failure"}:
        return "failing", ACCENT_DEEP, CREAM
    return conclusion or "unknown", MUTED, CREAM


def _request_json(url: str, *, token: str | None = None) -> object:
    headers = {
        "User-Agent": "SkillsEco-badge-updater",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = error
            if attempt < 2:
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"request failed: {url}: {last_error}")


def fetch_badges(repo: str, *, token: str | None = None) -> dict[str, str]:
    pypi = _request_json(f"https://pypi.org/pypi/{PACKAGE}/json")
    version = pypi["info"]["version"]  # type: ignore[index]

    stats = _request_json(f"https://pypistats.org/api/packages/{PACKAGE}/recent")
    downloads = int(stats["data"]["last_month"])  # type: ignore[index]

    runs = _request_json(
        f"https://api.github.com/repos/{repo}/actions/workflows/tests.yml/runs"
        "?branch=main&status=completed&per_page=1",
        token=token,
    )
    workflow_runs = runs.get("workflow_runs", [])  # type: ignore[union-attr]
    if not workflow_runs:
        raise RuntimeError("no completed tests.yml run found for main")
    test_value, test_bg, test_fg = tests_badge_state(workflow_runs[0].get("conclusion"))

    return {
        "tests.svg": render_badge("tests", test_value, test_bg, value_fg=test_fg),
        "pypi.svg": render_badge("pypi", f"v{version}", ACCENT, value_fg=INK),
        "downloads.svg": render_badge("downloads/mo", format_count(downloads), FAM_RESEARCH),
        "python.svg": render_badge("python", "3.10+", FAM_BUILD),
        "license.svg": render_badge("license", "MIT", FAM_WRITING),
    }


def write_badges(badges: dict[str, str], directory: Path = BADGES_DIR) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    changed: list[Path] = []
    for name, content in badges.items():
        path = directory / name
        if path.exists() and path.read_text(encoding="utf-8") == content:
            continue
        path.write_text(content, encoding="utf-8", newline="\n")
        changed.append(path)
    return changed


def main() -> int:
    repo = os.environ.get("GITHUB_REPOSITORY") or DEFAULT_REPO
    token = os.environ.get("GITHUB_TOKEN") or None
    try:
        badges = fetch_badges(repo, token=token)
    except Exception as error:  # noqa: BLE001 - report and fail visibly
        print(f"badge refresh failed: {error}", file=sys.stderr)
        return 1
    changed = write_badges(badges)
    if changed:
        for path in changed:
            print(f"updated {path.relative_to(ROOT).as_posix()}")
    else:
        print("badges already up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
