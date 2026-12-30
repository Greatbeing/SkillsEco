"""SkillsEco CLI: scan / select / record / report / policy / network / breed.

v0.2 evidence integrity: `select` persists its recommendation as a
selection event and prints a `run_id`; `record --run-id` links the actual
executed composition and outcome to that recommendation. `record` also
validates composition names against the scanned population (ghost skills
need --allow-unknown). `breed --parents` enforces the same eligibility
gate as `breed` listing. All text I/O is explicit UTF-8.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .breed import MIN_GAINS, eligible_pairs, pair_evidence, render_scaffold
from .capture import (EVENT_TYPES, SOURCES, CaptureLog, completeness,
                      skill_version_hash, sync_to_ledger)
from .io_utils import configure_stdio, default_cache_dir, read_text, write_text
from .ledger import Ledger, OUTCOMES
from .hub import direct_by_credit, render_hub
from .checkup import checkup as population_checkup, render_markdown
from .gap import analyze_gaps, render_markdown as render_gap_markdown
from .negative import audit as negative_audit
from .organize import default_state_path, organize_cycle, recall as organize_recall
from .network import build_network, render_html
from .policy import evaluate
from .registry import (load_host_snapshot, load_overlay, load_sequences,
                       niche_overlaps, pair_similarities, scan)
from .selector import (DEFAULT_BUDGET_CHARS, EmbeddingError, default_embedder,
                       select)
from .usage import (USAGE_IMPORT_SOURCE, USAGE_TASK_PREFIX, load_usage,
                    select_rows, usage_note, usage_payload)

DEFAULT_ROOTS = ["~/.claude/skills", "~/.agents/skills", "~/.codex/skills",
                 "~/.config/opencode/skills", "~/workspace/custom-skills"]
DEFAULT_CONFIG = "~/.skillseco/config.json"
DEFAULT_LEDGER = "~/.skillseco/ledger.jsonl"


class _CliError(Exception):
    """User-facing command error (printed as `error: ...`, exit code 2)."""


def load_config(path=None) -> dict:
    """Persistent population config: {roots, overlay, stopped, meta, ledger}.

    Stopped/retired status is a standing decision about a population, not a
    per-invocation flag: without a config home, every scan that forgets
    --stopped silently resurrects stopped skills into selection.
    """
    p = Path(path or DEFAULT_CONFIG).expanduser()
    if not p.exists():
        return {}
    data = json.loads(read_text(p))
    if not isinstance(data, dict):
        raise ValueError(f"config must be a JSON object: {p}")
    return data


def _names(value) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        items = value.replace("\n", ",").split(",")
    else:
        try:
            items = list(value)
        except TypeError:
            items = [value]
    out = []
    for item in items:
        for piece in str(item).replace("\n", ",").split(","):
            s = piece.strip()
            if s and s not in out:
                out.append(s)
    return out


def resolve_settings(args, config: dict) -> dict:
    """CLI flags override config, except stopped/meta which union: a flag
    can stop more skills, never silently un-stop a configured one."""
    stopped = set(_names(config.get("stopped"))) | set(_names(getattr(args, "stopped", None)))
    meta = set(_names(config.get("meta"))) | set(_names(getattr(args, "meta", None)))
    roots = getattr(args, "roots", None) or config.get("roots") or DEFAULT_ROOTS
    if isinstance(roots, str):
        roots = [roots]
    configured_ignore = config.get("ignore") or []
    if isinstance(configured_ignore, str):
        configured_ignore = [configured_ignore]
    ignore = ([str(p) for p in configured_ignore if str(p)]
              + [str(p) for p in (getattr(args, "ignore", None) or []) if str(p)])
    prompt_clip = getattr(args, "prompt_clip", None)
    if prompt_clip is None:
        prompt_clip = config.get("prompt_clip")
    host_snapshot = (getattr(args, "host_snapshot", None)
                     or config.get("host_snapshot"))
    return {
        "roots": [str(r) for r in roots],
        "overlay": getattr(args, "overlay", None) or config.get("overlay"),
        "stopped": stopped,
        "meta": meta,
        "ledger": getattr(args, "ledger", None) or config.get("ledger") or DEFAULT_LEDGER,
        "ignore": ignore,
        "prompt_clip": prompt_clip,
        "host_snapshot": host_snapshot,
    }


def _registry(settings):
    overlay = load_overlay(settings["overlay"])
    host = settings.get("host_snapshot")
    host_names = load_host_snapshot(host) if host else None
    return scan(settings["roots"], overlay=overlay, stopped=settings["stopped"],
                meta=settings.get("meta"), ignore=settings.get("ignore") or None,
                prompt_clip=settings.get("prompt_clip"), host_names=host_names,
                cache_dir=default_cache_dir())


def _split_csv(value) -> list:
    return [x.strip() for x in str(value or "").split(",") if x.strip()]


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="skillseco",
                                description="AI skills ecosystem management")
    p.add_argument("--version", action="version", version=f"skillseco {__version__}")
    p.add_argument("--config", help="population config JSON "
                                    "(default ~/.skillseco/config.json if present)")
    p.add_argument("--roots", action="append", metavar="DIR",
                   help="skill directory to scan; repeat for multiple roots")
    p.add_argument("--overlay", help="trigger-description overlay JSON")
    p.add_argument("--stopped", help="comma-separated stopped-line skill names "
                                     "(added to any configured stopped list)")
    p.add_argument("--meta", help="comma-separated maintenance-only skill names "
                                  "(registered, never selected; added to config list)")
    p.add_argument("--ledger", help="ledger JSONL path")
    p.add_argument("--prompt-clip", type=int, metavar="N",
                   help="score/overlap on the first N chars of the description "
                        "(the prefix a host prompt index actually shows; "
                        "Hermes clips to 60)")
    p.add_argument("--ignore", action="append", metavar="GLOB",
                   help="skip path segments matching GLOB, e.g. .archive "
                        "(repeatable; added to any configured ignore list)")
    p.add_argument("--host-snapshot", metavar="PATH",
                   help="host loader snapshot (names it reported as loaded); "
                        "sets loader_visible for each scanned skill")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="population registry + niche overlaps")

    ps = sub.add_parser("select", help="activation selection for a task "
                                       "(records a selection event unless --no-record)")
    ps.add_argument("task")
    ps.add_argument("--budget-chars", type=int, default=DEFAULT_BUDGET_CHARS,
                    help="context budget in characters of full SKILL.md activation "
                         f"(default {DEFAULT_BUDGET_CHARS})")
    ps.add_argument("--exploration-rate", type=float, default=0.1)
    ps.add_argument("--seed", type=int, default=None)
    ps.add_argument("--task-type", default=None,
                    help="context label for credit shrinkage "
                         "(research/build/review/write/visual/ops)")
    ps.add_argument("--host-model", default=None)
    ps.add_argument("--no-record", action="store_true",
                    help="do not persist a selection event / run_id")
    ps.add_argument("--no-body-aware", action="store_true",
                    help="metadata-only scoring (pre-Experiment-003 baseline); "
                         "default is body-aware combined scoring on the "
                         "TF-IDF path")
    ps.add_argument("--no-cross-lingual", action="store_true",
                    help="pre-Experiment-004 TF-IDF features (no stopword "
                         "removal / stemming / zh-en query expansion)")
    ps.add_argument("--no-memory", action="store_true",
                    help="ablation (Experiment 001 arm B): ignore fulfillment "
                         "memory (ledger credit + under-sampling); quarantine "
                         "and all other controls stay on")
    ps.add_argument("--body-weight", type=float, default=None,
                    help="body weight in combined TF-IDF scoring (default 0.7)")
    ps.add_argument("--coverage-weight", type=float, default=None,
                    help="query-coverage rerank weight (default 0.1; "
                         "0 disables the rerank)")
    ps.add_argument("--body-floor-scale", type=float, default=None,
                    help="body-aware relevance-floor scale (default 0.6; "
                         "0.7 restores the pre-007 threshold)")
    ps.add_argument("--min-score", type=float, default=None,
                    help="explicit final relevance floor in score space")
    ps.add_argument("--allow-oversize", action="store_true",
                    help="if nothing fits the budget, return the best relevant "
                         "single skill marked over_budget instead of empty")
    ps.add_argument("--heading-weight", type=float, default=None,
                    help="markdown-heading rerank weight in body scoring "
                         "(default 0.30; Experiment 008)")
    ps.add_argument("--heading-min-score", type=float, default=None,
                    help="minimum heading cosine that earns the heading "
                         "bonus (default 0.3)")

    pr = sub.add_parser("record", help="record an executed fulfillment outcome")
    pr.add_argument("task", nargs="?", default=None,
                    help="task text (optional when --run-id supplies it)")
    pr.add_argument("--composition", required=True,
                    help="comma-separated ACTUAL executed skill names")
    pr.add_argument("--outcome", required=True, choices=list(OUTCOMES))
    pr.add_argument("--baseline-outcome", default=None, choices=list(OUTCOMES))
    pr.add_argument("--run-id", default=None,
                    help="selection run_id from `select`; links recommendation to execution")
    pr.add_argument("--baseline-run-id", default=None,
                    help="run_id of a recorded linked evaluation used as the baseline")
    pr.add_argument("--auto-baseline", action="store_true",
                    help="opt-in: if baseline is absent, link the latest "
                         "same-task non-seed evaluation (marked inferred)")
    pr.add_argument("--review-burden", type=float, default=None)
    pr.add_argument("--note", default="")
    pr.add_argument("--task-type", default=None)
    pr.add_argument("--host-model", default=None)
    pr.add_argument("--elapsed-min", type=float, default=None,
                    help="T: person-minutes spent")
    pr.add_argument("--context-chars", type=int, default=None,
                    help="C: context chars activated")
    pr.add_argument("--risk-note", default="",
                    help="R: realized risk, recorded after the fact")
    pr.add_argument("--harness", default=None,
                    help="which host agent executed the run (claude-code/codex/opencode/...)")
    pr.add_argument("--evaluation-source", default="manual",
                    help="who judged the outcome (default: manual)")
    pr.add_argument("--seed", action="store_true",
                    help="mark as seed record (credit discounted, never counts toward thresholds)")
    pr.add_argument("--allow-unknown", action="store_true",
                    help="skip validation of composition skill names against the registry")

    pc = sub.add_parser("capture", help="append a fulfillment-capture event "
                        "(P2 adapter; load != fulfillment)")
    pc.add_argument("--event", required=True, choices=list(EVENT_TYPES))
    pc.add_argument("--run-id", required=True)
    pc.add_argument("--source", required=True, choices=list(SOURCES),
                    help="observed (host saw it) / reported / inferred")
    pc.add_argument("--skill", default=None)
    pc.add_argument("--skill-path", default=None,
                    help="SKILL.md path; records its content version hash")
    pc.add_argument("--outcome", default=None, choices=list(OUTCOMES))
    pc.add_argument("--baseline-outcome", default=None, choices=list(OUTCOMES),
                    help="default field for outcome events: what happened "
                         "without the skill(s); missing baseline is "
                         "counted, toxicity evidence needs it (Exp019)")
    pc.add_argument("--baseline-run-id", default=None,
                    help="recorded baseline evaluation run_id (linked)")
    pc.add_argument("--auto-baseline", action="store_true",
                    help="opt-in: link the latest same-task non-seed evaluation "
                         "as baseline when the outcome event has none")
    pc.add_argument("--composition", default=None,
                    help="comma-separated actual/recommended skill names")
    pc.add_argument("--task-type", default=None)
    pc.add_argument("--host-model", default=None)
    pc.add_argument("--harness", default=None)
    pc.add_argument("--note", default="")

    pcs = sub.add_parser("capture-sync", help="sync capture events into "
                         "ledger evaluations (dry-run unless --apply)")
    pcs.add_argument("--apply", action="store_true",
                     help="actually write ledger evaluations "
                          "(default: dry-run report only)")
    pcs.add_argument("--auto-baseline", action="store_true",
                     help="opt-in: link the latest same-task non-seed evaluation "
                          "as baseline when an outcome has none")
    sub.add_parser("capture-report", help="capture completeness: "
                   "full-chain rate, stalled loads, divergence")

    sub.add_parser("report", help="gain/regression dual report + evidence linkage")

    pu = sub.add_parser("import-usage",
                        help="import a host usage record (e.g. Hermes "
                             ".usage.json) as seed records (cold-start credit, "
                             "never policy/quarantine/breed evidence)")
    pu.add_argument("path", help="usage JSON: {skill_name: {use_count, ...}}")
    pu.add_argument("--min-uses", type=int, default=1,
                    help="only import skills with use_count >= N (default 1)")
    pu.add_argument("--dry-run", action="store_true",
                    help="print what would be imported; write nothing")

    po = sub.add_parser("organize", help="self-organization cycle: credit tiers "
                        "+ audit proposals + toxicity cold layer + hub render "
                        "(L1 reversible; L2 approval gate)")
    po.add_argument("--state", default=None,
                    help="organize state JSON (default beside the ledger)")
    mode = po.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true', help='apply reversible L1 changes only after the review gate passes')
    mode.add_argument("--shadow", action="store_true",
                    help="proposals only, write no state (precision lane)")
    po.add_argument("--hub-out", default=None,
                    help="also write the rendered hub SKILL.md here")
    po.add_argument("--direct-top-k", type=int, default=8)

    prec = sub.add_parser("recall", help="recall a skill from the cold layer")
    prec.add_argument("name")
    prec.add_argument("--state", default=None)

    sub.add_parser("policy", help="selection-pressure proposals")
    sub.add_parser("audit", help="negative selection: duplicates, stale, "
                                 "incomplete contracts (proposals only)")

    pk = sub.add_parser("checkup", help="population health checkup: "
                        "7-dimension score + issue list + top-3 fixes "
                        "(read-only)")
    pk.add_argument("--format", choices=["json", "md"], default="json")
    pk.add_argument("--out", help="write report here instead of stdout")

    pg = sub.add_parser("gap", help="evidence-grounded missing-skill gaps "
                        "(read-only; suggestions only, nothing installed)")
    pg.add_argument("--usage", help="host usage JSON (e.g. Hermes .usage.json) "
                    "for demand-gap evidence")
    pg.add_argument("--min-uses", type=int, default=2,
                    help="minimum host use_count for usage-derived gaps (default 2)")
    pg.add_argument("--format", choices=["json", "md"], default="json")
    pg.add_argument("--out", help="write report here instead of stdout")

    ph = sub.add_parser("hub", help="generate hub skill: directory compression "
                        "(1024B budget, tiered, credit-pinned direct skills)")
    ph.add_argument("--out", default=None, help="write SKILL.md here (default stdout)")
    ph.add_argument("--tree-dir", default=None,
                    help="write a two-level hub tree (SKILL.md + shards/) here")
    ph.add_argument("--direct-top-k", type=int, default=8)
    ph.add_argument("--nonuniform", action="store_true",
                    help="non-uniform budget: fold families, gloss opaque names (Exp016)")
    pn = sub.add_parser("network", help="skills relationship network "
                                        "(complement/niche/substitute/"
                                        "cross_ref/bridge/lineage/sequence layers)")
    pn.add_argument("--format", choices=["json", "html"], default="json")
    pn.add_argument("--out", help="write to file instead of stdout")
    pn.add_argument("--min-similarity", type=float, default=None,
                    help="niche-adjacency similarity floor "
                         "(default: embedder-calibrated; TF-IDF 0.15, dense 0.40)")
    pn.add_argument("--max-edges", type=int, default=None,
                    help="override the per-layer edge cap (default built into network.py)")

    pb = sub.add_parser("breed", help="speciation: pairs eligible to breed "
                                      "into an offspring skill, or render an "
                                      "offspring scaffold with lineage")
    pb.add_argument("--parents", help="comma-separated parent pair; renders "
                                      "the offspring scaffold instead of listing")
    pb.add_argument("--name", help="offspring skill name (with --parents)")
    pb.add_argument("--min-gains", type=int, default=MIN_GAINS)
    pd = sub.add_parser('doctor', help='inspect duplicate manifests, scripts and assets offline')
    pd.add_argument('--paths', action='store_true', help='include local paths in the JSON report')
    pd.add_argument('--demo', action='store_true', help='run isolated synthetic checks')
    pd.add_argument('--html', help='new offline demo report file')
    pt = sub.add_parser('trace', help='inspect capture timelines without task bodies')
    pt.add_argument('--run-id')
    pt.add_argument('--bench', action='store_true', help='read the separate offline check log')
    sub.add_parser('hook', help='consume a Claude Code PostToolUse JSON event on stdin (opt in with SKILLSECO_CAPTURE=on)')
    check = sub.add_parser('bench', help='compare two trusted Python skill scripts on the same fixtures')
    check.add_argument('before', type=Path)
    check.add_argument('after', type=Path)
    check.add_argument('cases', type=Path)
    check.add_argument('--trust-scripts', action='store_true', required=True, help='execute local code; no sandbox')
    check.add_argument('--record', action='store_true', help='append trace events locally')
    check.add_argument('--cache', action='store_true',
                       help='reuse per-revision case statuses when bundle, suite '
                            'and runner context match (opt-in; disabled with --record)')
    check.add_argument('--timeout', type=int, default=10)
    check.add_argument('--html', help='new offline report file')
    check.add_argument('--save', type=Path, help='save machine-readable result to a new file')
    check.add_argument('--previous', type=Path, help='verify a repair against a saved result')
    return p


def _run(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        settings = resolve_settings(args, load_config(args.config))
    except (ValueError, OSError) as exc:
        raise _CliError(str(exc)) from exc
    ledger = Ledger(Path(settings["ledger"]).expanduser())

    if args.cmd in ('doctor', 'bench', 'trace', 'hook'):
        from . import bench, evidence, review
        import os
        testing = args.cmd == 'bench' or getattr(args, 'bench', False)
        path = ledger.path.with_name('bench-events.jsonl' if testing else 'capture-events.jsonl')
        log = CaptureLog(path)
        code = 0
        if args.cmd == 'hook':
            if log.enabled:
                payload = json.loads(
                    sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer")
                    else sys.stdin.read())
                if isinstance(payload, dict) and "hook_event_name" in payload:
                    evidence.post_tool_use(log, payload)
                else:
                    print(json.dumps(evidence.ingest_host_event(log, payload),
                                     ensure_ascii=False))
            return 0
        if args.cmd == 'trace':
            data = evidence.trace(log.events(), args.run_id)
        elif args.cmd == 'doctor':
            if args.html and not args.demo:
                raise ValueError('--html requires --demo for doctor')
            data = (bench.demo() if args.demo else
                    evidence.doctor(settings['roots'], log.events(),
                                    paths=args.paths,
                                    cache_dir=default_cache_dir()))
        else:
            cases = json.loads(args.cases.read_text(encoding='utf-8-sig'))
            log.enabled = args.record and os.environ.get('SKILLSECO_CAPTURE','').lower() not in ('off','0','false','no')
            previous = None
            if args.previous:
                previous = json.loads(args.previous.read_text(encoding='utf-8-sig'))
                if not isinstance(previous, dict):
                    raise ValueError('invalid prior benchmark report')
            if args.save and args.save.exists():
                raise ValueError('choose a new --save file')
            cache_dir = (default_cache_dir()
                         if args.cache and not args.record else None)
            data = bench.compare(args.before, args.after, cases, log,
                                 args.timeout, previous, cache_dir=cache_dir)
            if args.save:
                with args.save.open('x', encoding='utf8') as handle:
                    json.dump(data, handle, indent=2)
            code = 0 if data['verdict'] == 'all_pass' else 1
        if getattr(args, 'html', None):
            with Path(args.html).expanduser().open('x', encoding='utf8') as handle:
                handle.write(review.report(data))
        print(json.dumps(data, indent=2, ensure_ascii=True))
        return code

    if args.cmd == "import-usage":
        usage = load_usage(args.path)
        rows = select_rows(usage, args.min_uses)
        already = {name for e in ledger.evaluations()
                   if e.get("evaluation_source") == USAGE_IMPORT_SOURCE
                   for name in (e.get("composition") or [])}
        todo = [row for row in rows if row[0] not in already]
        imported = 0
        if not args.dry_run:
            for name, _use_count, stats in todo:
                ledger.record(
                    f"{USAGE_TASK_PREFIX}: {name}", [name], "success",
                    note=usage_note(name, stats), seed=True,
                    evaluation_source=USAGE_IMPORT_SOURCE,
                    environment={"source": "usage.json"},
                    usage=usage_payload(stats))
                imported += 1
        print(json.dumps({
            "path": str(Path(args.path).expanduser()),
            "usage_entries": len(usage),
            "min_uses": args.min_uses,
            "candidates": len(rows),
            "skipped_existing": len(rows) - len(todo),
            "imported": imported,
            "dry_run": bool(args.dry_run),
            "would_import": len(todo) if args.dry_run else 0,
            "top": [{"skill": name, "use_count": count}
                    for name, count, _st in todo[:5]],
        }, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "record":
        composition = _split_csv(args.composition)
        if not composition:
            raise _CliError("--composition needs at least one skill name")
        if not args.allow_unknown:
            reg = _registry(settings)
            known = {s.name for s in reg["skills"]}
            unknown = sorted(set(composition) - known)
            if unknown:
                raise _CliError(
                    "unknown skill(s) in composition: " + ", ".join(unknown)
                    + " (not in scanned roots; fix the name, add the root, or pass "
                      "--allow-unknown to record an out-of-registry skill)")
        baseline_run_id = args.baseline_run_id
        environment = None
        if (args.auto_baseline and not baseline_run_id
                and not args.baseline_outcome):
            task_lookup = args.task
            if task_lookup is None and args.run_id:
                task_lookup = next(
                    (e.get("task") for e in ledger.entries()
                     if e.get("event_type") == "selection"
                     and e.get("run_id") == args.run_id), None)
            candidate = ledger.infer_baseline(task_lookup, exclude_run_id=args.run_id)
            if candidate:
                baseline_run_id = candidate["run_id"]
                environment = {"baseline_inferred": True}
        try:
            entry = ledger.record(
                args.task, composition, args.outcome,
                review_burden=args.review_burden,
                baseline_outcome=args.baseline_outcome,
                context_chars=args.context_chars, note=args.note,
                task_type=args.task_type, host_model=args.host_model,
                elapsed_min=args.elapsed_min, risk_note=args.risk_note,
                seed=args.seed, run_id=args.run_id,
                baseline_run_id=baseline_run_id,
                harness=args.harness, evaluation_source=args.evaluation_source,
                environment=environment)
        except ValueError as exc:
            raise _CliError(str(exc)) from exc
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "capture":
        # Invoking the CLI is the opt-in; SKILLSECO_CAPTURE=off
        # still wins (CaptureLog env check via enabled=None would
        # require =on, so resolve explicitly here).
        import os
        env = os.environ.get("SKILLSECO_CAPTURE", "").lower()
        log = CaptureLog(Path(settings["ledger"]).expanduser()
                         .with_name("capture-events.jsonl"),
                         enabled=env not in ("off", "0", "false", "no"))
        skill = None
        if args.skill:
            skill = {"name": args.skill}
            if args.skill_path:
                try:
                    skill["version_hash"] = skill_version_hash(
                        Path(args.skill_path).expanduser())
                except OSError as exc:
                    raise _CliError(str(exc)) from exc
        payload = {}
        if args.outcome:
            payload["outcome"] = args.outcome
        if args.baseline_outcome:
            payload["baseline_outcome"] = args.baseline_outcome
        if args.baseline_run_id:
            payload["baseline_run_id"] = args.baseline_run_id
        if args.auto_baseline and args.event == "outcome_reported" \
                and not args.baseline_run_id and not args.baseline_outcome:
            selection = next(
                (e for e in ledger.entries()
                 if e.get("event_type") == "selection"
                 and e.get("run_id") == args.run_id), None)
            if selection is not None:
                candidate = ledger.infer_baseline(
                    selection.get("task"), exclude_run_id=args.run_id)
                if candidate:
                    payload["baseline_run_id"] = candidate["run_id"]
                    payload["baseline_inferred"] = True
        if args.composition:
            payload["composition"] = _split_csv(args.composition)
        if args.note:
            payload["note"] = args.note
        host = {k: v for k, v in (("model", args.host_model),
                                  ("harness", args.harness)) if v}
        try:
            entry = log.record(args.event, args.run_id, args.source,
                               skill=skill, task_type=args.task_type,
                               host=host or None, payload=payload)
        except ValueError as exc:
            raise _CliError(str(exc)) from exc
        print(json.dumps(entry if entry is not None
                         else {"captured": False, "reason": "opted out"},
                         ensure_ascii=False, indent=2))
        return 0

    if args.cmd in ("capture-sync", "capture-report"):
        log = CaptureLog(Path(settings["ledger"]).expanduser()
                         .with_name("capture-events.jsonl"),
                         enabled=False)  # read-only path
        events = log.events()
        out = (sync_to_ledger(events, ledger, apply=args.apply,
                              auto_baseline=args.auto_baseline)
               if args.cmd == "capture-sync" else completeness(events))
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "recall":
        state_path = (Path(args.state).expanduser() if args.state
                      else default_state_path(ledger.path))
        try:
            print(json.dumps(organize_recall(state_path, args.name),
                             ensure_ascii=False, indent=2))
        except ValueError as exc:
            raise _CliError(str(exc)) from exc
        return 0

    if args.cmd == "report":
        print(json.dumps(ledger.report(), ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "breed":
        entries = ledger.evaluations()
        if args.parents:
            parents = sorted(dict.fromkeys(_split_csv(args.parents)))
            if len(parents) != 2:
                raise _CliError("--parents needs exactly two distinct skill names")
            name = (args.name or "offspring").strip()
            if not name or any(c.isspace() or c == "," for c in name):
                raise _CliError("--name must be a single skill name without spaces or commas")
            ev = next((e for e in pair_evidence(entries, args.min_gains)
                       if e["pair"] == parents), None)
            if not ev or not ev["eligible"]:
                detail = ("no non-seed co-occurrence evidence for this pair"
                          if ev is None else
                          f"{ev['gains']} gain / {ev['regressions']} regression "
                          f"in {ev['runs']} runs (need >={args.min_gains} gains, 0 regressions)")
                raise _CliError(
                    f"parents not eligible to breed: {', '.join(parents)} — {detail}")
            print(render_scaffold(name, parents, ev))
        else:
            print(json.dumps({"min_gains": args.min_gains,
                              "eligible": eligible_pairs(entries, args.min_gains),
                              "all_pairs": pair_evidence(entries, args.min_gains)},
                             ensure_ascii=False, indent=2))
        return 0

    reg = _registry(settings)
    if args.cmd == "scan":
        embedder = default_embedder()
        pairs = pair_similarities(reg["skills"], embedder)
        overlap_floor = getattr(embedder, "niche_overlap", 0.45)
        print(json.dumps({
            "roots": settings["roots"],
            "summary": reg["summary"],
            "duplicates": reg["duplicates"],
            "warnings": reg["warnings"],
            "encoding_errors": reg["encoding_errors"],
            "skills": [s.to_dict() for s in reg["skills"]],
            "niche_overlaps": [p for p in pairs
                               if p["similarity"] >= overlap_floor],
            "nearest_niche_pairs": pairs[:5],
            "embedder": embedder.name,
        }, ensure_ascii=False, indent=2))
    elif args.cmd == "select":
        stats = ledger.contextual_credit(args.task_type, args.host_model)
        sel_kw = {}
        if args.body_weight is not None:
            sel_kw["body_weight"] = args.body_weight
        if args.coverage_weight is not None:
            sel_kw["coverage_weight"] = args.coverage_weight
        if args.body_floor_scale is not None:
            sel_kw["body_floor_scale"] = args.body_floor_scale
        if args.min_score is not None:
            sel_kw["min_score"] = args.min_score
        if args.heading_weight is not None:
            sel_kw["heading_weight"] = args.heading_weight
        if args.heading_min_score is not None:
            sel_kw["heading_min_score"] = args.heading_min_score
        result = select(args.task, reg["skills"], ledger_stats=stats,
                        evidence_stats=ledger.report()["per_skill"],
                        budget_chars=args.budget_chars,
                        exploration_rate=args.exploration_rate, seed=args.seed,
                        task_type=args.task_type, host_model=args.host_model,
                        use_fulfillment_memory=not args.no_memory,
                        body_aware=not args.no_body_aware,
                        cross_lingual=not args.no_cross_lingual,
                        allow_oversize_single=args.allow_oversize,
                        **sel_kw)
        if args.no_record:
            result["run_id"] = None
            result["selection_persisted"] = False
        else:
            event = ledger.record_selection(
                args.task, result, task_type=args.task_type,
                host_model=args.host_model,
                environment={"harness": "cli", "skillseco_version": __version__})
            result["run_id"] = event["run_id"]
            result["selection_persisted"] = True
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.cmd == "policy":
        embedder = default_embedder()
        overlaps = niche_overlaps(reg["skills"], embedder)
        print(json.dumps(evaluate(reg["skills"], ledger.report(), overlaps),
                         ensure_ascii=False, indent=2))
    elif args.cmd == "audit":
        print(json.dumps(negative_audit(
            reg["skills"], ledger.report(), reg["duplicates"],
            embedder=default_embedder()), ensure_ascii=False, indent=2))
    elif args.cmd == "checkup":
        result = population_checkup(
            reg["skills"], ledger, reg["duplicates"],
            embedder=default_embedder())
        text = (render_markdown(result) if args.format == "md"
                else json.dumps(result, ensure_ascii=False, indent=2))
        if args.out:
            out = write_text(Path(args.out).expanduser(), text)
            print(json.dumps({"written": str(out),
                              "overall_score": result["overall_score"],
                              "grade": result["grade"],
                              "issues": len(result["issues"])},
                             ensure_ascii=False, indent=2))
        else:
            print(text)
    elif args.cmd == "gap":
        usage = load_usage(args.usage) if args.usage else None
        result = analyze_gaps(
            reg["skills"], ledger=ledger, usage=usage,
            sequences=load_sequences(settings["overlay"]),
            min_uses=args.min_uses)
        text = (render_gap_markdown(result) if args.format == "md"
                else json.dumps(result, ensure_ascii=False, indent=2))
        if args.out:
            out = write_text(Path(args.out).expanduser(), text)
            print(json.dumps({
                "written": str(out),
                "gaps": result["summary"]["gaps"],
                "by_kind": result["summary"]["by_kind"],
                "by_severity": result["summary"]["by_severity"],
                "verdict": result["summary"].get("verdict"),
            }, ensure_ascii=False, indent=2))
        else:
            print(text)
    elif args.cmd == "hub":
        # Same global credit organize spends (ledger report, equal-split
        # over each evaluation's composition). Hand-rolling it here read
        # a nonexistent "skills" field and pinned nobody (2026-12-22).
        credit = {n: s.get("credit", 0.0) for n, s in
                  ledger.report().get("per_skill", {}).items()}
        active = [sk for sk in reg["skills"] if sk.status == "active"]
        direct = direct_by_credit(active, credit, args.direct_top_k)
        if args.tree_dir:
            from .hub import render_hub_tree
            if args.out:
                raise ValueError("use either --out or --tree-dir, not both")
            files, info = render_hub_tree(active, direct=direct)
            root = Path(args.tree_dir).expanduser()
            for rel, content in files.items():
                write_text(root / rel, content)
            print(json.dumps({
                "written": str(root), "files": len(files), **info,
            }, ensure_ascii=False, indent=2))
        else:
            text = render_hub(active, direct=direct, nonuniform=args.nonuniform)
            if args.out:
                write_text(Path(args.out).expanduser(), text)
                print(json.dumps({"written": args.out, "bytes": len(text.encode())}))
            else:
                print(text)
    elif args.cmd == "organize":
        cap_log = CaptureLog(Path(settings["ledger"]).expanduser()
                             .with_name("capture-events.jsonl"), enabled=False)
        result = organize_cycle(
            reg["skills"], ledger,
            state_path=args.state, capture_events=cap_log.events(),
            embedder=default_embedder(), duplicates=reg["duplicates"],
            apply=args.apply, direct_top_k=args.direct_top_k)
        hub_text = result.pop("hub_text")
        if args.hub_out:
            write_text(Path(args.hub_out).expanduser(), hub_text)
            result["hub_written"] = args.hub_out
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.cmd == "network":
        sequences = load_sequences(settings["overlay"])
        net = build_network(reg["skills"], ledger.evaluations(),
                            default_embedder(),
                            min_similarity=args.min_similarity,
                            sequences=sequences, max_edges=args.max_edges)
        text = (render_html(net) if args.format == "html"
                else json.dumps(net, ensure_ascii=False, indent=2))
        if args.out:
            out = write_text(args.out, text)
            print(json.dumps({"written": str(out), **net["summary"]},
                             ensure_ascii=False, indent=2))
        else:
            print(text)
    return 0


def main(argv=None) -> int:
    configure_stdio()
    try:
        return _run(argv)
    except _CliError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except EmbeddingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
