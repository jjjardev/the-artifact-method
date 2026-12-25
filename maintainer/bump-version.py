#!/usr/bin/env python3
"""bump-version.py: apply the single version line across the repo.

Usage: bump-version.py <X.Y.Z> [--date YYYY-MM-DD] [--dry-run]

One public version line (repo spec D4): the skill frontmatter, the Method
header, both driver VERSION constants, the Scribe/chat/template stamps,
README's self-hosted range, the CHANGELOG section rename, and this repo's own
contract headers (spec/spec.md and spec/decisions.md; already at the target
when an increment froze for it) move together. Frozen example trios are never
re-stamped (D37); selftest counts are not stamped anywhere (D5) - prose says
"selftest ok" and test output carries the numbers.

All expected stamps must be found before anything is written; a missing
stamp aborts with exit 2 and no partial edits. --dry-run prints the plan
and writes nothing.

Exit codes: 0 ok, 2 usage/stamp error.
"""
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8-sig")


def skill_version():
    m = re.search(r"(?m)^\s+version:\s*(\d+\.\d+\.\d+)\s*$", read("SKILL.md"))
    if not m:
        raise ValueError("cannot find skill version in SKILL.md frontmatter")
    return m.group(1)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    dry_run = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    date_str = date.today().isoformat()
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    _eq = [a for a in argv if a.startswith("--date=")]
    if _eq:
        date_str = _eq[0].split("=", 1)[1]
        argv = [a for a in argv if not a.startswith("--date=")]
    if "--date" in argv:
        i = argv.index("--date")
        if i + 1 >= len(argv):
            print("ERROR: --date needs YYYY-MM-DD", file=sys.stderr)
            return 2
        date_str = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    _unknown = [a for a in argv if a.startswith("--")]
    if _unknown:
        print(f"ERROR: unknown option {_unknown[0]}", file=sys.stderr)
        return 2
    if len(argv) != 1 or not SEMVER.match(argv[0]):
        print("usage: bump-version.py <X.Y.Z> [--date YYYY-MM-DD] [--dry-run]",
              file=sys.stderr)
        return 2
    new = argv[0]
    try:
        old = skill_version()
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if new == old:
        print(f"ERROR: already at {new}", file=sys.stderr)
        return 2

    # (relpath, [(pattern, replacement, label)]). Placeholders: {new} {date}.
    # Generic semver patterns where the file may lag the skill version (the
    # Method header and driver constants predate the one-line collapse).
    plan = [
        ("SKILL.md", [
            (r"(?m)^(\s+version:\s*)" + re.escape(old) + r"(\s*)$",
             r"\g<1>{new}\g<2>", "frontmatter"),
        ]),
        ("scripts/uitap.py", [
            (r'(?m)^VERSION = "\d+\.\d+\.\d+"$', 'VERSION = "{new}"', "driver VERSION"),
        ]),
        ("scripts/webtap.py", [
            (r'(?m)^VERSION = "\d+\.\d+\.\d+"$', 'VERSION = "{new}"', "driver VERSION"),
        ]),
        ("references/scribe-protocol.md", [
            (r"skill version " + re.escape(old), "skill version {new}", "draft header"),
        ]),
        ("assets/stage-0-1-chat.prompt.md", [
            (r"skill version " + re.escape(old), "skill version {new}", "draft header"),
        ]),
        ("references/spec-template.md", [
            (r"\| Skill version \| " + re.escape(old) + r" \|",
             "| Skill version | {new} |", "version row"),
        ]),
        ("README.md", [
            (r"through v" + re.escape(old) + r"\)", "through v{new})",
             "self-hosted range"),
        ]),
        # This repo's own contract headers are live stamps (D56/D61/D111),
        # unlike frozen target trios which keep their historical stamp (D37).
        ("spec/spec.md", [
            (r"\|\s*Skill version\s*\|\s*" + re.escape(old) + r"\s*\|",
             "| Skill version | {new} |", "contract version row"),
        ]),
        ("spec/decisions.md", [
            (r"(?m)^Skill version:\s*" + re.escape(old) + r"\s*$",
             "Skill version: {new}", "decisions version header"),
        ]),
        ("The_Artifact_Method.md", [
            (r"(?m)^\*\*Version:\*\* \d+\.\d+\.\d+$", "**Version:** {new}",
             "header version"),
            (r"(?m)^\*\*Date:\*\* .*$", "**Date:** {date}", "header date"),
            (r"through `v" + re.escape(old) + r"`", "through `v{new}`",
             "ledger releases"),
            (r"`v0\.6\.0`\u2013`v" + re.escape(old) + r"`",
             "`v0.6.0`\u2013`v{new}`", "ledger tags range"),
        ]),
        ("CHANGELOG.md", [
            (r"(?m)^## \[Unreleased\]\n",
             "## [Unreleased]\n\n## [{new}] - {date}\n", "changelog rename"),
            (r"(?m)^\[Unreleased\]: .*compare/v[\d.]+...HEAD$",
             "[Unreleased]: https://github.com/jjjardev/the-artifact-method/compare/v{new}...HEAD\n"
             "[{new}]: https://github.com/jjjardev/the-artifact-method/compare/v{old}...v{new}",
             "changelog compare defs"),
        ]),
    ]

    # Multi-occurrence rewrites: absolute doc links carry the version tag.
    multi = [
        (rel, r"/v" + re.escape(old) + r"/", "/v{new}/", "absolute doc links")
        for rel in ("README.md", "examples/README.md")
    ]
    fmt = {"new": new, "old": old, "date": date_str}
    # A contract frozen for an increment may already carry the target version
    # in its headers (D111): accepting that stamp is not a missed-bump drift.
    pre_stamped = {("spec/spec.md", "contract version row"),
                   ("spec/decisions.md", "decisions version header")}
    planned = {}
    problems = []
    for rel, subs in plan:
        try:
            text = read(rel)
        except OSError as exc:
            problems.append(f"{rel}: cannot read ({exc})")
            continue
        for pat, repl, label in subs:
            repl_f = repl.format(**fmt)
            text2, n = re.subn(pat, repl_f, text, count=1)
            if n != 1 and (rel, label) in pre_stamped:
                current, m = re.subn(pat.replace(re.escape(old), re.escape(new)),
                                     repl_f, text, count=1)
                if m == 1:
                    text = current
                    continue
            if n != 1:
                problems.append(f"{rel}: {label}: expected 1 match, found {n}")
            else:
                text = text2
        planned[rel] = text
    for rel, pat, repl, label in multi:
        if rel not in planned:
            continue
        planned[rel], n = re.subn(pat, repl.format(**fmt), planned[rel])
        if n < 1:
            problems.append(f"{rel}: {label}: expected at least 1 match, found {n}")
    if problems:
        print("ERROR: stamp plan incomplete, nothing written:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 2
    print(f"bump {old} -> {new} (date {date_str})")
    for rel, _subs in plan:
        print(f"  {'would update' if dry_run else 'updated'}: {rel}")
    if dry_run:
        print("dry run: no files written")
        return 0
    for rel, text in planned.items():
        (ROOT / rel).write_text(text, encoding="utf-8")
    print("done: run the pre-push sweep (RELEASE.md section 2)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
