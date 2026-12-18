"""SkillsEco CLI: scan / select / record / report / policy."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .ledger import Ledger
from .policy import evaluate
from .registry import load_overlay, nearest_niche_pairs, niche_overlaps, scan
from .selector import default_embedder, select

DEFAULT_ROOTS = ["~/.claude/skills", "~/.agents/skills", "~/.codex/skills",
                 "~/workspace/custom-skills"]
DEFAULT_CONFIG = "~/.skillseco/config.json"
DEFAULT_LEDGER = "~/.skillseco/ledger.jsonl"


def load_config(path=None) -> dict:
    """Persistent population config: {roots, overlay, stopped, ledger}.

    Stopped/retired status is a standing decision about a population, not a
    per-invocation flag: without a config home, every scan that forgets
    --stopped silently resurrects stopped skills into selection."""
    p = Path(path or DEFAULT_CONFIG).expanduser()
    if not p.exists():
        return {}
    data = json.loads(p.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"config must be a JSON object: {p}")
    return data


def resolve_settings(args, config: dict) -> dict:
    """CLI flags override config, except stopped which unions: a flag can
    stop more skills, never silently un-stop a configured one."""
    stopped = set(config.get("stopped") or [])
    if getattr(args, "stopped", None):
        stopped |= {s.strip() for s in args.stopped.split(",") if s.strip()}
    return {
        "roots": args.roots or config.get("roots") or DEFAULT_ROOTS,
        "overlay": args.overlay or config.get("overlay"),
        "stopped": stopped,
        "ledger": args.ledger or config.get("ledger") or DEFAULT_LEDGER,
    }


def _registry(settings):
    overlay = load_overlay(settings["overlay"])
    return scan(settings["roots"], overlay=overlay, stopped=settings["stopped"])


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="skillseco",
                                description="AI skills ecosystem management")
    p.add_argument("--config", help="population config JSON "
                                     "(default ~/.skillseco/config.json if present)")
    p.add_argument("--roots", nargs="*", help="skill directories to scan")
    p.add_argument("--overlay", help="trigger-description overlay JSON")
    p.add_argument("--stopped", help="comma-separated stopped-line skill names "
                                      "(added to any configured stopped list)")
    p.add_argument("--ledger", help="ledger JSONL path")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="population registry + niche overlaps")
    ps = sub.add_parser("select", help="activation selection for a task")
    ps.add_argument("task")
    ps.add_argument("--budget-chars", type=int, default=4000)
    ps.add_argument("--exploration-rate", type=float, default=0.1)
    ps.add_argument("--seed", type=int, default=None)
    ps.add_argument("--model", default=None, help="model identifier for this selection run")
    ps.add_argument("--harness", default=None, help="Agent/Harness identifier and version")
    ps.add_argument("--no-record", action="store_true",
                    help="do not persist this selection event in the ledger")
    pr = sub.add_parser("record", help="record an actual fulfillment outcome")
    pr.add_argument("task")
    pr.add_argument("--composition", required=True, help="comma-separated skill names")
    pr.add_argument("--outcome", required=True,
                    choices=["success", "partial", "failure", "negative_transfer"])
    pr.add_argument("--baseline-outcome", default=None)
    pr.add_argument("--baseline-run-id", default=None)
    pr.add_argument("--run-id", default=None,
                    help="run_id returned by select; links actual execution to recommendation")
    pr.add_argument("--review-burden", type=float, default=None)
    pr.add_argument("--context-chars", type=int, default=None)
    pr.add_argument("--exploration", action="store_true")
    pr.add_argument("--model", default=None)
    pr.add_argument("--harness", default=None)
    pr.add_argument("--evaluation-source", default="manual",
                    help="manual, test, validator, or another named evaluator")
    pr.add_argument("--note", default="")
    sub.add_parser("report", help="gain/regression dual report")
    sub.add_parser("policy", help="selection-pressure proposals")

    args = p.parse_args(argv)
    settings = resolve_settings(args, load_config(args.config))
    ledger = Ledger(Path(settings["ledger"]).expanduser())

    if args.cmd == "record":
        actual = [name.strip() for name in args.composition.split(",") if name.strip()]
        environment = {k: v for k, v in {
            "model": args.model, "harness": args.harness
        }.items() if v}
        entry = ledger.record(
            args.task, actual, args.outcome,
            review_burden=args.review_burden,
            baseline_outcome=args.baseline_outcome,
            context_chars=args.context_chars,
            note=args.note,
            exploration=args.exploration,
            run_id=args.run_id,
            baseline_run_id=args.baseline_run_id,
            environment=environment,
            evaluation_source=args.evaluation_source,
        )
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "report":
        print(json.dumps(ledger.report(), ensure_ascii=False, indent=2))
        return 0

    reg = _registry(settings)
    if args.cmd == "scan":
        embedder = default_embedder()
        print(json.dumps({
            "summary": reg["summary"], "duplicates": reg["duplicates"],
            "skills": [s.to_dict() for s in reg["skills"]],
            "niche_overlaps": niche_overlaps(reg["skills"], embedder),
            "nearest_niche_pairs": nearest_niche_pairs(reg["skills"], embedder),
            "embedder": embedder.name,
        }, ensure_ascii=False, indent=2))
    elif args.cmd == "select":
        stats = ledger.report()["per_skill"]
        result = select(args.task, reg["skills"], ledger_stats=stats,
                        budget_chars=args.budget_chars,
                        exploration_rate=args.exploration_rate, seed=args.seed)
        if not args.no_record:
            environment = {k: v for k, v in {
                "model": args.model, "harness": args.harness
            }.items() if v}
            event = ledger.record_selection(args.task, result, environment=environment)
            result["run_id"] = event["run_id"]
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.cmd == "policy":
        embedder = default_embedder()
        overlaps = niche_overlaps(reg["skills"], embedder)
        print(json.dumps(evaluate(reg["skills"], ledger.report(), overlaps),
                         ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
