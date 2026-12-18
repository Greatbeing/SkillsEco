"""SkillsEco CLI: scan / select / record / report / policy."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .ledger import Ledger
from .policy import evaluate
from .registry import load_overlay, niche_overlaps, scan
from .selector import default_embedder, select

DEFAULT_ROOTS = ["~/.claude/skills", "~/.agents/skills", "~/.codex/skills",
                 "~/workspace/custom-skills"]


def _registry(args):
    overlay = load_overlay(args.overlay)
    stopped = set(args.stopped.split(",")) if args.stopped else set()
    return scan(args.roots or DEFAULT_ROOTS, overlay=overlay, stopped=stopped)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="skillseco",
                                description="AI skills ecosystem management")
    p.add_argument("--roots", nargs="*", help="skill directories to scan")
    p.add_argument("--overlay", help="trigger-description overlay JSON")
    p.add_argument("--stopped", help="comma-separated stopped-line skill names")
    p.add_argument("--ledger", default="~/.skillseco/ledger.jsonl")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="population registry + niche overlaps")
    ps = sub.add_parser("select", help="activation selection for a task")
    ps.add_argument("task")
    ps.add_argument("--budget-chars", type=int, default=4000)
    ps.add_argument("--exploration-rate", type=float, default=0.1)
    ps.add_argument("--seed", type=int, default=None)
    pr = sub.add_parser("record", help="record a fulfillment outcome")
    pr.add_argument("task")
    pr.add_argument("--composition", required=True, help="comma-separated skill names")
    pr.add_argument("--outcome", required=True,
                    choices=["success", "partial", "failure", "negative_transfer"])
    pr.add_argument("--baseline-outcome", default=None)
    pr.add_argument("--review-burden", type=float, default=None)
    pr.add_argument("--note", default="")
    sub.add_parser("report", help="gain/regression dual report")
    sub.add_parser("policy", help="selection-pressure proposals")

    args = p.parse_args(argv)
    ledger = Ledger(Path(args.ledger).expanduser())

    if args.cmd == "record":
        entry = ledger.record(args.task, args.composition.split(","), args.outcome,
                              review_burden=args.review_burden,
                              baseline_outcome=args.baseline_outcome, note=args.note)
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "report":
        print(json.dumps(ledger.report(), ensure_ascii=False, indent=2))
        return 0

    reg = _registry(args)
    if args.cmd == "scan":
        embedder = default_embedder()
        print(json.dumps({
            "summary": reg["summary"], "duplicates": reg["duplicates"],
            "skills": [s.to_dict() for s in reg["skills"]],
            "niche_overlaps": niche_overlaps(reg["skills"], embedder),
            "embedder": embedder.name,
        }, ensure_ascii=False, indent=2))
    elif args.cmd == "select":
        stats = ledger.report()["per_skill"]
        result = select(args.task, reg["skills"], ledger_stats=stats,
                        budget_chars=args.budget_chars,
                        exploration_rate=args.exploration_rate, seed=args.seed)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.cmd == "policy":
        embedder = default_embedder()
        overlaps = niche_overlaps(reg["skills"], embedder)
        print(json.dumps(evaluate(reg["skills"], ledger.report(), overlaps),
                         ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
