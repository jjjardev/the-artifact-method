#!/usr/bin/env python3
"""bump-version.py: apply the small set of live version stamps.

Usage: bump-version.py <X.Y.Z[-pre]> [--date YYYY-MM-DD] [--dry-run]

Stamps: SKILL.md frontmatter version, scripts/tam.py VERSION, driver VERSION
constants (uitap.py/webtap.py), and the CHANGELOG section/link rename. Frozen
legacy docs/examples are never re-stamped. All patterns must match before
anything is written; --dry-run prints the plan and writes nothing.

Exit codes: 0 ok, 2 usage/stamp error.
"""
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?$")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8-sig")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    dry_run = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    date_str = date.today().isoformat()
    i = 0
    while i < len(argv):
        if argv[i] == "--date":
            if i + 1 >= len(argv):
                print("ERROR: --date needs YYYY-MM-DD", file=sys.stderr)
                return 2
            date_str = argv[i + 1]
            argv = argv[:i] + argv[i + 2:]
        elif argv[i].startswith("--date="):
            date_str = argv[i].split("=", 1)[1]
            argv = argv[:i] + argv[i + 1:]
        elif argv[i].startswith("--"):
            print(f"ERROR: unknown option {argv[i]}", file=sys.stderr)
            return 2
        else:
            i += 1
    if len(argv) != 1 or not VERSION_RE.match(argv[0]):
        print("usage: bump-version.py <X.Y.Z[-pre]> [--date YYYY-MM-DD] [--dry-run]",
              file=sys.stderr)
        return 2
    new = argv[0]
    try:
        old = re.search(r"(?m)^\s+version:\s*(\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?)\s*$",
                        read("SKILL.md")).group(1)
    except (OSError, AttributeError):
        print("ERROR: cannot read SKILL.md version", file=sys.stderr)
        return 2
    if new == old:
        print(f"ERROR: already at {new}", file=sys.stderr)
        return 2
    plan = [
        ("SKILL.md", [
            (r"(?m)^(\s+version:\s*)" + re.escape(old) + r"(\s*)$",
             r"\g<1>{new}\g<2>", "frontmatter"),
        ]),
        ("scripts/tam.py", [
            (r'(?m)^VERSION = "' + re.escape(old) + r'"$', 'VERSION = "{new}"',
             "tam VERSION"),
        ]),
        ("scripts/uitap.py", [
            (r'(?m)^VERSION = "' + re.escape(old) + r'"$', 'VERSION = "{new}"',
             "uitap VERSION"),
        ]),
        ("scripts/webtap.py", [
            (r'(?m)^VERSION = "' + re.escape(old) + r'"$', 'VERSION = "{new}"',
             "webtap VERSION"),
        ]),
        ("CHANGELOG.md", [
            (r"(?m)^## \[Unreleased\]\n", "## [Unreleased]\n\n## [{new}] - {date}\n",
             "changelog section"),
            (r"(?m)^\[Unreleased\]: .*$",
             "[Unreleased]: https://github.com/jjjardev/the-artifact-method/compare/v{new}...HEAD\n"
             "[{new}]: https://github.com/jjjardev/the-artifact-method/compare/v{old}...v{new}",
             "changelog links"),
        ]),
    ]
    fmt = {"new": new, "old": old, "date": date_str}
    planned = {}
    problems = []
    for rel, subs in plan:
        try:
            text = read(rel)
        except OSError as exc:
            problems.append(f"{rel}: cannot read ({exc})")
            continue
        for pat, repl, label in subs:
            text, n = re.subn(pat, repl.format(**fmt), text, count=1)
            if n != 1:
                pat_new = pat.replace(re.escape(old), re.escape(new))
                text2, n2 = re.subn(pat_new, repl.format(**fmt), text, count=1)
                if n2 == 1:
                    text = text2
                else:
                    problems.append(f"{rel}: {label}: expected 1 match, found {n}")
        planned[rel] = text
    if problems:
        print("ERROR: stamp plan incomplete, nothing written:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 2
    print(f"bump {old} -> {new} (date {date_str})")
    for rel in planned:
        print(f"  {'would update' if dry_run else 'updated'}: {rel}")
    if dry_run:
        print("dry run: no files written")
        return 0
    for rel, text in planned.items():
        (ROOT / rel).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
