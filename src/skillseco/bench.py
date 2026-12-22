"""Paired black-box checks for explicitly trusted, local Python skill scripts."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
from secrets import token_hex

from .capture import CaptureLog
from .evidence import bundle, digest, doctor, trace
from .registry import _parse_frontmatter


def _copy(root, dest, files):
    for name in files:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, target)
        if digest(target.read_bytes()) != files[name]:
            raise ValueError(
                "skill changed during evaluation; retry from a fixed revision"
            )


def _execute(root, files, case, timeout, log, skill, run_id):
    with tempfile.TemporaryDirectory() as work:
        _copy(root, Path(work), files)
        env = {
            k: os.environ[k]
            for k in ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "LANG")
            if k in os.environ
        }
        start = time.monotonic()
        proc = subprocess.Popen(
            [sys.executable, "-I", "-B", "-X", "utf8", "scripts/run.py"],
            cwd=work,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        try:
            output, _ = proc.communicate(case["input"].encode(), timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            status = "timeout"
        else:
            if proc.returncode:
                status = "error"
            else:
                actual = output.replace(b"\r\n", b"\n")
                status = (
                    "pass"
                    if actual == case["expected"].replace("\r\n", "\n").encode()
                    else "mismatch"
                )
        elapsed = round((time.monotonic() - start) * 1000)
        if log and log.enabled:
            host = {"harness": "paired-python", "model": sys.version.split()[0]}
            log.record(
                "skill_invoked",
                run_id,
                "observed",
                skill=skill,
                host=host,
                payload={
                    "case_hash": digest(json.dumps(case, sort_keys=True).encode())
                },
            )
            log.record(
                "outcome_reported",
                run_id,
                "observed",
                host=host,
                payload={
                    "outcome": "success" if status == "pass" else "failure",
                    "check": status,
                    "elapsed_ms": elapsed,
                },
            )
        return {"status": status, "ms": elapsed, "run_id": run_id}


def compare(before, after, cases, log=None, timeout=10, previous=None):
    if not isinstance(cases, list) or not cases or timeout <= 0:
        raise ValueError("provide a nonempty JSON case array and a positive timeout")
    ids = set()
    for case in cases:
        if (
            not isinstance(case, dict)
            or not all(
                isinstance(case.get(k), str) for k in ("id", "input", "expected")
            )
            or not case["id"].strip()
            or case["id"] in ids
        ):
            raise ValueError(
                "cases require distinct nonempty id, input and expected strings"
            )
        ids.add(case["id"])
    versions, sources = {}, {}
    for side, root in [("before", before), ("after", after)]:
        manifest = root / "SKILL.md"
        name = (
            _parse_frontmatter(manifest.read_text(encoding="utf-8-sig"))
            .get("name", "")
            .strip()
            .strip("\"'")
        )
        version, files = bundle(manifest)
        if not name or "scripts/run.py" not in files:
            raise ValueError("each skill needs a frontmatter name and scripts/run.py")
        versions[side] = dict(
            name=name, bundle=version, version_hash=files["SKILL.md"][:16]
        )
        sources[side] = root, files
    if versions["before"]["name"] != versions["after"]["name"]:
        raise ValueError("skill names differ")
    suite = digest(json.dumps(cases, sort_keys=True).encode())
    context = dict(
        schema="skillseco.bench/1",
        skill=versions["before"]["name"],
        suite=suite,
        python=sys.version.split()[0],
        platform=sys.platform,
        timeout_s=timeout,
    )
    prior = {}
    if previous is not None:
        if not isinstance(previous, dict) or any(
            previous.get(k) != v for k, v in context.items()
        ):
            raise ValueError("previous suite, skill or runner context differs")
        try:
            if previous["versions"]["before"] != versions["before"]:
                raise ValueError("previous baseline bundle differs")
            prior = {r["id"]: r["before"]["status"] for r in previous["cases"]}
            failed = {
                r["id"] for r in previous["cases"] if r["after"]["status"] != "pass"
            }
            if set(prior) != ids or len(previous["cases"]) != len(ids):
                raise ValueError("previous case IDs differ")
        except (KeyError, TypeError) as exc:
            raise ValueError("malformed previous report") from exc
    batch = token_hex(8)
    results = []
    for i, case in enumerate(cases):
        row = {"id": case["id"]}
        order = ("before", "after") if i % 2 == 0 else ("after", "before")
        for side in order:
            run_id = f"{batch}-{i}-{side}"
            row[side] = _execute(
                *sources[side], case, timeout, log, versions[side], run_id
            )
        a, b = row["before"]["status"], row["after"]["status"]
        if a == "pass":
            row["change"] = "stable_pass" if b == "pass" else "regression"
        elif a in ("timeout", "error") or b in ("timeout", "error"):
            row["change"] = "inconclusive"
        else:
            row["change"] = "gain" if b == "pass" else "stable_failure"
        results.append(row)
    counts = Counter(r["change"] for r in results)
    verdict = (
        "regression"
        if counts["regression"]
        else "inconclusive"
        if counts["inconclusive"]
        else "failures_remain"
        if counts["stable_failure"]
        else "all_pass"
    )
    follow_up = None
    if prior:
        drift = sorted(
            r["id"] for r in results if r["before"]["status"] != prior[r["id"]]
        )
        passing = {r["id"] for r in results if r["after"]["status"] == "pass"}
        if drift:
            verdict = "inconclusive"
        follow_up = dict(
            baseline_drift=drift,
            resolved=[] if drift else sorted(failed & passing),
            still_failing=sorted(failed - passing),
            newly_failing=sorted(ids - failed - passing),
        )
    return dict(
        context,
        versions=versions,
        follow_up=follow_up,
        recorded=bool(log and log.enabled),
        verdict=verdict,
        counts=dict(counts),
        cases=results,
        retest=[r["id"] for r in results if r["change"] not in ("stable_pass", "gain")],
    )


def demo():
    """Synthetic fixtures. All results come from the same runner used in CI."""
    cases = [
        dict(id="spaces", input="  tea  ", expected="tea\n"),
        dict(id="case", input="Tea", expected="tea\n"),
        dict(id="unicode", input="Straße", expected="strasse\n"),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        log = CaptureLog(root / "events.jsonl", enabled=True)
        old, new, fixed = [
            root / d / "normalize" for d in ("global", "project", "fixed")
        ]
        for folder, op in [
            (old, "strip().lower()"),
            (new, "casefold()"),
            (fixed, "strip().casefold()"),
        ]:
            (folder / "scripts").mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                "---\nname: normalize\ndescription: Normalize text.\n---\n",
                encoding="utf8",
            )
            (folder / "scripts/run.py").write_text(
                f"import sys\nprint(sys.stdin.read().{op})\n", encoding="utf8"
            )
        trial = compare(old, new, cases, log)
        repair = compare(old, fixed, cases, log, previous=trial)
        events = log.events()
        return dict(
            schema="skillseco.demo/1",
            synthetic=True,
            inventory=doctor([old.parent, new.parent], events),
            trial=trial,
            repair=repair,
            trace=trace(events, trial["cases"][0]["after"]["run_id"]),
        )
