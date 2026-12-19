"""SkillsEco CLI: scan / select / record / report / policy / network / breed.

Policy output includes the RSI quarantine lane: self-generated skills
without ledger evidence, held to exploration-only trials.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .breed import eligible_pairs, pair_evidence, render_scaffold
from .ledger import Ledger
from .network import build_network, render_html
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
    meta = set(config.get("meta") or [])
    if getattr(args, "meta", None):
        meta |= {s.strip() for s in args.meta.split(",") if s.strip()}
    return {
        "roots": args.roots or config.get("roots") or DEFAULT_ROOTS,
        "overlay": args.overlay or config.get("overlay"),
        "stopped": stopped,
        "meta": meta,
        "ledger": args.ledger or config.get("ledger") or DEFAULT_LEDGER,
    }


def _registry(settings):
    overlay = load_overlay(settings["overlay"])
    return scan(settings["roots"], overlay=overlay, stopped=settings["stopped"],
                meta=settings.get("meta"))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="skillseco",
                                description="AI skills ecosystem management")
    p.add_argument("--config", help="population config JSON "
                                     "(default ~/.skillseco/config.json if present)")
    p.add_argument("--roots", nargs="*", help="skill directories to scan")
    p.add_argument("--overlay", help="trigger-description overlay JSON")
    p.add_argument("--stopped", help="comma-separated stopped-line skill names "
                                      "(added to any configured stopped list)")
    p.add_argument("--meta", help="comma-separated maintenance-only skill names "
                                  "(registered, never selected; added to config list)")
    p.add_argument("--ledger", help="ledger JSONL path")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("scan", help="population registry + niche overlaps")
    ps = sub.add_parser("select", help="activation selection for a task")
    ps.add_argument("task")
    ps.add_argument("--budget-chars", type=int, default=4000)
    ps.add_argument("--exploration-rate", type=float, default=0.1)
    ps.add_argument("--seed", type=int, default=None)
    ps.add_argument("--task-type", default=None,
                    help="context label for credit shrinkage (research/build/review/write/visual/ops)")
    ps.add_argument("--host-model", default=None)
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
    pr.add_argument("--exploration", action="store_true")
    pr.add_argument("--model", default=None)
    pr.add_argument("--harness", default=None)
    pr.add_argument("--evaluation-source", default="manual",
                    help="manual, test, validator, or another named evaluator")
    pr.add_argument("--note", default="")
    pr.add_argument("--task-type", default=None)
    pr.add_argument("--host-model", default=None)
    pr.add_argument("--elapsed-min", type=float, default=None,
                    help="T: person-minutes spent")
    pr.add_argument("--context-chars", type=int, default=None,
                    help="C: context chars activated")
    pr.add_argument("--risk-note", default="",
                    help="R: realized risk, recorded after the fact")
    pr.add_argument("--seed", action="store_true",
                    help="mark as seed record (credit discounted, expires)")
    sub.add_parser("report", help="gain/regression dual report")
    sub.add_parser("policy", help="selection-pressure proposals")
    pn = sub.add_parser("network", help="skills relationship network "
                                        "(complement/niche/substitute/"
                                        "cross_ref/bridge layers)")
    pn.add_argument("--format", choices=["json", "html"], default="json")
    pn.add_argument("--out", help="write to file instead of stdout")
    pn.add_argument("--min-similarity", type=float, default=0.15,
                    help="niche-adjacency similarity floor")

    pb = sub.add_parser("breed", help="speciation: pairs eligible to breed "
                                      "into an offspring skill, or render an "
                                      "offspring scaffold with lineage")
    pb.add_argument("--parents", help="comma-separated parent pair; renders "
                                      "the offspring scaffold instead of listing")
    pb.add_argument("--name", help="offspring skill name (with --parents)")
    pb.add_argument("--min-gains", type=int, default=3)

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
            task_type=args.task_type,
            host_model=args.host_model,
            elapsed_min=args.elapsed_min,
            risk_note=args.risk_note,
            seed=args.seed,
        )
        print(json.dumps(entry, ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "report":
        print(json.dumps(ledger.report(), ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "breed":
        entries = ledger.entries()
        if args.parents:
            parents = [x.strip() for x in args.parents.split(",") if x.strip()]
            ev = next((e for e in pair_evidence(entries)
                       if e["pair"] == sorted(parents)), None)
            print(render_scaffold(args.name or "offspring", parents, ev))
        else:
            print(json.dumps({"eligible": eligible_pairs(entries, args.min_gains),
                              "all_pairs": pair_evidence(entries)},
                             ensure_ascii=False, indent=2))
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
        stats = ledger.contextual_credit(args.task_type, args.host_model)
        result = select(args.task, reg["skills"], ledger_stats=stats,
                        evidence_stats=ledger.report()["per_skill"],
                        budget_chars=args.budget_chars,
                        exploration_rate=args.exploration_rate, seed=args.seed,
                        task_type=args.task_type, host_model=args.host_model)
        if args.no_record:
            result["run_id"] = None
            result["selection_persisted"] = False
        else:
            environment = {k: v for k, v in {
                "model": args.model, "harness": args.harness
            }.items() if v}
            event = ledger.record_selection(args.task, result,
                                            environment=environment)
            result["run_id"] = event["run_id"]
            result["selection_persisted"] = True
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.cmd == "policy":
        embedder = default_embedder()
        overlaps = niche_overlaps(reg["skills"], embedder)
        print(json.dumps(evaluate(reg["skills"], ledger.report(), overlaps),
                         ensure_ascii=False, indent=2))
    elif args.cmd == "network":
        net = build_network(reg["skills"], ledger.entries(),
                            default_embedder(),
                            min_similarity=args.min_similarity)
        text = (render_html(net) if args.format == "html"
                else json.dumps(net, ensure_ascii=False, indent=2))
        if args.out:
            Path(args.out).expanduser().write_text(text)
            print(json.dumps({"written": args.out, **net["summary"]},
                             ensure_ascii=False, indent=2))
        else:
            print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
