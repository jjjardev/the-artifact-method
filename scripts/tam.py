#!/usr/bin/env python3
"""tam.py: single entry point for the TAM vNext spec and evidence tooling.

Subcommands:
  tam init [--stack python-cli|web|flutter]  Scaffold a project starter
  tam check [--legacy DIR]                   Validate spec/deltas or legacy spec
  tam context <feature|change>               Minimal relevant spec context
  tam start <change> [--tier ...]            Scaffold a delta and record Frame
  tam merge <change>                         Apply a delta atomically and archive
  tam verify [--affected|--full] [--release] Run checks and write evidence
  tam approve ...                            Record human checks and owner gates
  tam ship [--dry-run]                       Run release command after verify
  tam learn <continue|change|stop> --outcome Record the post-ship decision
  tam status                                 Current change, blockers, metrics
  tam report [--out FILE]                    Optional generated run report
  tam migrate OLD --out DIR                  Draft spec + coverage map from v0.x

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
from tamlib.context import ContextError, build_context  # noqa: E402
from tamlib.initcmd import InitError, STACKS, init_project  # noqa: E402
from tamlib.legacy import check_legacy  # noqa: E402
from tamlib.merge import MergeError, merge_change  # noqa: E402
from tamlib.migrate import MigrateError, migrate_spec  # noqa: E402
from tamlib.report import build_report  # noqa: E402
from tamlib.ship import ShipError, ship_project  # noqa: E402
from tamlib.status import status_lines  # noqa: E402
from tamlib.verify import run_verify  # noqa: E402

VERSION = "1.0.0-rc.1"


def build_parser():
    parser = argparse.ArgumentParser(
        prog="tam",
        description="TAM vNext: validate, read context, verify, ship, and migrate specs.")
    parser.add_argument("--version", action="version", version=f"tam {VERSION}")
    sub = parser.add_subparsers(dest="cmd", required=True)
    init = sub.add_parser("init", help="Scaffold a project starter in the current directory.")
    init.add_argument("--stack", choices=list(STACKS), default="python-cli")
    check = sub.add_parser("check", help="Validate the project spec and open deltas.")
    check.add_argument("--legacy", metavar="DIR",
                       help="delegate a legacy v0.x spec directory to the legacy verifiers")
    context = sub.add_parser("context", help="Print minimal context for a feature or change.")
    context.add_argument("target", help="feature name or open change id")
    start = sub.add_parser("start", help="Scaffold a change delta and record Frame.")
    start.add_argument("change", help="new change id")
    start.add_argument("--tier", choices=["quick", "normal", "careful"], default=None)
    start.add_argument("--owner", default=None, help="owner name (default: owner)")
    start.add_argument("--downgrade-reason", default=None,
                       help="recorded reason for downgrading a careful risk trigger")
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
    approve = sub.add_parser("approve", help="Record human check or owner approval.")
    approve.add_argument("rule_ids", nargs="*", help="human rule ids to approve")
    approve.add_argument("--scope", action="store_true", help="owner scope approval")
    approve.add_argument("--acceptance", action="store_true", help="owner acceptance approval")
    approve.add_argument("--release", action="store_true", help="owner release approval")
    approve.add_argument("--security-review", action="store_true",
                         help="adversarial security review approval for risky changes")
    approve.add_argument("--by", default="owner", help="approver name (default: owner)")
    ship = sub.add_parser("ship", help="Run the release command after passing full verify.")
    ship.add_argument("--dry-run", action="store_true", help="print the command only")
    learn = sub.add_parser("learn", help="Record the post-release outcome decision.")
    learn.add_argument("decision", choices=["continue", "change", "stop"])
    learn.add_argument("--outcome", required=True, help="measured outcome or honest not metered")
    sub.add_parser("status", help="Show current change, blockers, Learn, and metrics.")
    report = sub.add_parser("report", help="Generate the single optional run report.")
    report.add_argument("--out", default=None, metavar="FILE",
                        help="write the report to FILE instead of stdout")
    migrate = sub.add_parser("migrate", help="Draft a vNext spec and coverage map from v0.x.")
    migrate.add_argument("old_spec_dir", help="legacy spec directory (contains spec.md)")
    migrate.add_argument("--out", required=True, metavar="DIR", help="new spec directory")
    return parser


def _legacy_target_for_cwd(root):
    if (root / "spec.md").is_file() and (root / "decisions.md").is_file():
        return root
    candidate = root / "spec"
    if (candidate / "spec.md").is_file() and (candidate / "decisions.md").is_file():
        return candidate
    return None


def _cmd_check(args):
    cwd = Path.cwd()
    if args.legacy:
        return check_legacy(args.legacy)
    if not (cwd / "tam.toml").is_file():
        legacy = _legacy_target_for_cwd(cwd)
        if legacy is not None:
            return check_legacy(legacy)
    result = run_check(cwd)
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
    lines, code = status_lines(Path.cwd())
    for line in lines:
        print(line)
    return code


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
                               ("release", args.release),
                               ("security-review", args.security_review)) if flag]
    if not args.rule_ids and not gates:
        print("ERROR: pass rule ids and/or approval flags", file=sys.stderr)
        return 2
    try:
        result = approve_items(Path.cwd(), args.rule_ids, gates, by=args.by)
    except ActionError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"tam approve: recorded {len(result['rules'])} rule(s)"
          + (f", gates {', '.join(result['gates'])}" if result["gates"] else "")
          + f", by {args.by}")
    return 0


def _cmd_learn(args):
    try:
        result = record_learn(Path.cwd(), args.decision, args.outcome)
    except ActionError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"tam learn: recorded {args.decision} for {result['change']}")
    return 0


def _cmd_init(args):
    try:
        result = init_project(Path.cwd(), args.stack)
    except InitError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"tam init: scaffolded {result['stack']} project {result['project']!r}")
    if not result["validated"]:
        print("tam init: flutter starter files generated; validate locally with flutter test")
    return 0


def _cmd_ship(args):
    try:
        result = ship_project(Path.cwd(), dry_run=args.dry_run)
    except ShipError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if result["ran"]:
        print(f"tam ship: release command succeeded for {result['change']}")
    return 0


def _cmd_report(args):
    text, errors = build_report(Path.cwd())
    if text is None:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    if args.out:
        target = Path(args.out)
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        except OSError as exc:
            print(f"ERROR: cannot write report: {exc}", file=sys.stderr)
            return 1
        print(f"tam report: wrote {target}")
    else:
        sys.stdout.write(text)
    return 0


def _cmd_migrate(args):
    try:
        result = migrate_spec(args.old_spec_dir, args.out)
    except MigrateError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    s = result["summary"]
    print(f"tam migrate: wrote {result['out']} ({s['rules']} candidate rules; "
          f"ACs {s['ac_total']}, normative {s['normative_total']}; "
          f"mapped {s['mapped']}, merged {s['merged']}, "
          f"needs-review {s['needs_review']}; "
          f"legacy decisions manual-review {s['legacy_decisions_total']})")
    return 0


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "check":
        return _cmd_check(args)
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
    if args.cmd == "init":
        return _cmd_init(args)
    if args.cmd == "ship":
        return _cmd_ship(args)
    if args.cmd == "report":
        return _cmd_report(args)
    if args.cmd == "migrate":
        return _cmd_migrate(args)
    parser.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
