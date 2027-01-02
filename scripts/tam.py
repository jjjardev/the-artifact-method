#!/usr/bin/env python3
"""tam.py: single entry point for the TAM vNext spec and evidence tooling.

Subcommands:
  tam check                     Validate structure, ids, links, budgets, deltas
  tam context <feature|change>  Print core + target + delta + relevant decisions
  tam merge <change>            Apply an open delta atomically and archive it
  tam verify [--affected|--full] [--release]
                                Run linked checks and write .tam/evidence.json
  tam status                    Show current change, blockers, Learn, metrics
  tam start <change> [--tier quick|normal|careful] [--owner NAME]
                                Scaffold a delta and record the Frame event
  tam approve <rule-id...> [--scope] [--acceptance] [--release]
                                Record a human check or owner gate approval
  tam learn <continue|change|stop> --outcome TEXT
                                Record the post-release outcome decision

Exit codes: 0 ok, 1 violation, 2 usage error.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tamlib.actions import (  # noqa: E402
    ActionError, approve_items, record_learn, start_change)
from tamlib.check import run_check  # noqa: E402
from tamlib.config import ConfigError, load_config  # noqa: E402
from tamlib.context import ContextError, build_context  # noqa: E402
from tamlib.merge import MergeError, merge_change  # noqa: E402
from tamlib.metrics import MetricsError, append_event, read_events  # noqa: E402
from tamlib.status import status_lines  # noqa: E402
from tamlib.verify import run_verify  # noqa: E402


def build_parser():
    parser = argparse.ArgumentParser(
        prog="tam",
        description="TAM vNext: validate, read context, verify, and merge spec deltas.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="Validate the project spec and open deltas.")
    context = sub.add_parser("context", help="Print minimal context for a feature or change.")
    context.add_argument("target", help="feature name or open change id")
    merge = sub.add_parser("merge", help="Apply an open delta atomically and archive it.")
    merge.add_argument("change", help="open change id")
    verify = sub.add_parser("verify", help="Run linked checks and write evidence.")
    group = verify.add_mutually_exclusive_group()
    group.add_argument("--affected", action="store_true",
                       help="check rules touched by open deltas plus core invariants")
    group.add_argument("--full", action="store_true", help="check every live rule")
    verify.add_argument("--release", action="store_true",
                        help="release check: requires --full, clean tree, fresh runs, approvals")
    verify.add_argument("--tokens", type=int, default=None,
                        help="optional token count for metrics (non-negative integer)")
    verify.add_argument("--human-minutes", type=int, default=None,
                        help="optional human minutes for metrics")
    verify.add_argument("--review-rounds", type=int, default=None,
                        help="optional review round count for metrics")
    sub.add_parser("status", help="Show current change, blockers, Learn, and metrics.")
    start = sub.add_parser("start", help="Scaffold a change delta and record Frame.")
    start.add_argument("change", help="new change id")
    start.add_argument("--tier", choices=["quick", "normal", "careful"], default=None)
    start.add_argument("--owner", default=None, help="owner name (default: owner)")
    start.add_argument("--downgrade-reason", default=None,
                       help="recorded reason for downgrading a careful risk trigger")
    approve = sub.add_parser("approve", help="Record human check or owner approval.")
    approve.add_argument("rule_ids", nargs="*", help="human rule ids to approve")
    approve.add_argument("--scope", action="store_true", help="owner scope approval")
    approve.add_argument("--acceptance", action="store_true", help="owner acceptance approval")
    approve.add_argument("--release", action="store_true", help="owner release approval")
    learn = sub.add_parser("learn", help="Record the post-release outcome decision.")
    learn.add_argument("decision", choices=["continue", "change", "stop"])
    learn.add_argument("--outcome", required=True, help="measured outcome or honest not metered")
    return parser


def _cmd_check():
    result = run_check(Path.cwd())
    for warning in result["warnings"]:
        print(f"WARN: {warning}")
    if not result["ok"]:
        errors = result["errors"]
        print(f"tam check: FAIL ({len(errors)} error(s))")
        for err in errors:
            print(f"  - {err}")
        return 1
    s = result["summary"]
    print(f"tam check: ok ({s['rules']} rules, {s['features']} features, "
          f"{s['decisions']} decisions, {s['flows']} flows, "
          f"{s['open_changes']} open change(s))")
    deltas = result.get("deltas") or {}
    if deltas:
        try:
            config = load_config(Path.cwd())
            latest = max(sorted(deltas), key=lambda cid: (
                Path(deltas[cid].path).stat().st_mtime_ns, cid))
            events = read_events(Path.cwd(), config)
            last_for_change = [e for e in events if e.get("change") == latest]
            if not last_for_change or last_for_change[-1].get("stage") != "prove":
                append_event(Path.cwd(), config, latest, deltas[latest].tier, "prove")
        except (ConfigError, MetricsError, OSError):
            pass
    return 0


def _cmd_context(target):
    try:
        text = build_context(Path.cwd(), target)
    except ContextError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    sys.stdout.write(text)
    return 0


def _cmd_merge(change):
    try:
        result = merge_change(Path.cwd(), change)
    except MergeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    try:
        config = load_config(Path.cwd())
        append_event(Path.cwd(), config, result["change"], result["tier"], "build")
    except (ConfigError, MetricsError):
        pass
    print(f"tam merge: merged {result['change']} "
          f"({result['added']} added, {result['modified']} modified, "
          f"{result['removed']} removed; archived to spec/history/)")
    return 0


def _cmd_verify(args):
    for name, value in (("--tokens", args.tokens),
                        ("--human-minutes", args.human_minutes),
                        ("--review-rounds", args.review_rounds)):
        if value is not None and value < 0:
            print(f"ERROR: {name} must be a non-negative integer", file=sys.stderr)
            return 2
    if args.release and not args.full:
        print("ERROR: --release requires --full", file=sys.stderr)
        return 2
    mode = "affected" if args.affected else "full"
    result = run_verify(Path.cwd(), mode=mode, release=args.release,
                        tokens=args.tokens, human_minutes=args.human_minutes,
                        review_rounds=args.review_rounds)
    lines = result.get("lines") or []
    stream = sys.stdout if result["exit"] in (0, 1) else sys.stderr
    for line in lines:
        print(line, file=stream)
    return result["exit"]


def _cmd_status():
    for line in status_lines(Path.cwd()):
        print(line)
    return 0


def _cmd_start(args):
    try:
        result = start_change(Path.cwd(), args.change, tier=args.tier,
                              owner=args.owner,
                              downgrade_reason=args.downgrade_reason)
    except ActionError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"tam start: created {result['path']} "
          f"(tier {result['tier']}; proposed {result['proposed']})")
    return 0


def _cmd_approve(args):
    gates = [g for g, flag in (("scope", args.scope),
                               ("acceptance", args.acceptance),
                               ("release", args.release)) if flag]
    if not args.rule_ids and not gates:
        print("ERROR: pass rule ids and/or --scope/--acceptance/--release",
              file=sys.stderr)
        return 2
    try:
        result = approve_items(Path.cwd(), args.rule_ids, gates)
    except ActionError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"tam approve: recorded {len(result['rules'])} rule(s)"
          + (f", gates {', '.join(result['gates'])}" if result["gates"] else ""))
    return 0


def _cmd_learn(args):
    try:
        result = record_learn(Path.cwd(), args.decision, args.outcome)
    except ActionError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"tam learn: recorded {args.decision} for {result['change']}")
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "check":
        return _cmd_check()
    if args.cmd == "context":
        return _cmd_context(args.target)
    if args.cmd == "merge":
        return _cmd_merge(args.change)
    if args.cmd == "verify":
        return _cmd_verify(args)
    if args.cmd == "status":
        return _cmd_status()
    if args.cmd == "start":
        return _cmd_start(args)
    if args.cmd == "approve":
        return _cmd_approve(args)
    if args.cmd == "learn":
        return _cmd_learn(args)
    parser.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
