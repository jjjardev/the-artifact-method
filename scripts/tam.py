#!/usr/bin/env python3
"""tam.py: single entry point for the TAM vNext spec and evidence tooling.

Subcommands:
  tam check                     Validate structure, ids, links, budgets, deltas
  tam context <feature|change>  Print core + target + delta + relevant decisions
  tam merge <change>            Apply an open delta atomically and archive it

Exit codes: 0 ok, 1 violation, 2 usage error.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from tamlib.check import run_check  # noqa: E402
from tamlib.context import ContextError, build_context  # noqa: E402
from tamlib.merge import MergeError, merge_change  # noqa: E402


def build_parser():
    parser = argparse.ArgumentParser(
        prog="tam",
        description="TAM vNext: validate, read context, and merge spec deltas.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="Validate the project spec and open deltas.")
    context = sub.add_parser("context", help="Print minimal context for a feature or change.")
    context.add_argument("target", help="feature name or open change id")
    merge = sub.add_parser("merge", help="Apply an open delta atomically and archive it.")
    merge.add_argument("change", help="open change id")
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


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "check":
        return _cmd_check()
    if args.cmd == "context":
        return _cmd_context(args.target)
    if args.cmd == "merge":
        return _cmd_merge(args.change)
    parser.print_usage(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
