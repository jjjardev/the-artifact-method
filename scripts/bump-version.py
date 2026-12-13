#!/usr/bin/env python3
"""bump-version.py: apply the RELEASE.md §1 version-stamp edits mechanically.

Usage: bump-version.py <X.Y.Z> [--date YYYY-MM-DD] [--dry-run]

Updates every stamp the release ceremony lists by hand (skill frontmatter
and body mentions, scribe/chat/template/example/brand stamps, README
reference + range, Method header/ledger ranges and driver mirrors, and the
CHANGELOG [Unreleased] rename). The reference version derives from the
skill version: ref 1.<minor+1>.<patch> (skill 0.6.17 <-> reference 1.7.17).
Driver mirrors are read live from scripts/uitap.py / scripts/webtap.py
VERSION constants, so bump driver VERSIONs first if a driver changed.

All expected old stamps must be found before anything is written; a
missing stamp aborts with exit 2 and no partial edits. --dry-run prints the
plan and writes nothing. Selftest counts are NOT touched here (update the
Method ledger when counts change; prompt_sync_check.py enforces them).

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


def driver_version(name):
    m = re.search(r'(?m)^VERSION = "(\d+\.\d+\.\d+)"$', read(f"scripts/{name}.py"))
    if not m:
        raise ValueError(f"cannot find VERSION in scripts/{name}.py")
    return m.group(1)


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
    _unknown = [a for a in argv if a.startswith("--") and a != "--dry-run"]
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
        uitap_v, webtap_v = driver_version("uitap"), driver_version("webtap")
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if new == old:
        print(f"ERROR: already at {new}", file=sys.stderr)
        return 2
    _maj, minor, patch = new.split(".")
    ref_new = f"1.{int(minor) + 1}.{patch}"
    _omaj, ominor, opatch = old.split(".")
    ref_old = f"1.{int(ominor) + 1}.{opatch}"

    # (relpath, [(old_regex, replacement, count_description)]). Replacement
    # strings use {new}/{ref}/{date}/{uitap}/{webtap} placeholders.
    plan_spec = [
        ("SKILL.md", [
            (r"(?m)^(\s+version:\s*)" + re.escape(old) + r"(\s*)$", r"\g<1>{new}\g<2>", "frontmatter"),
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
        ("examples/minimal-spec/spec.md", [
            (r"\| Skill version \| " + re.escape(old) + r" \|",
             "| Skill version | {new} |", "version row"),
        ]),
        ("examples/minimal-spec/decisions.md", [
            (r"(?m)^Skill version: " + re.escape(old) + r"$",
             "Skill version: {new}", "version line"),
        ]),
        ("brand/logo-spec/spec.md", [
            (r"\| Skill version \| " + re.escape(old) + r" \|",
             "| Skill version | {new} |", "version row"),
        ]),
        ("brand/logo-spec/decisions.md", [
            (r"(?m)^Skill version: " + re.escape(old) + r"$",
             "Skill version: {new}", "version line"),
        ]),
        ("examples/worked-reference/spec/spec.md", [
            (r"\| Skill version \| " + re.escape(old) + r" \|",
             "| Skill version | {new} |", "version row"),
        ]),
        ("examples/worked-reference/spec/decisions.md", [
            (r"(?m)^Skill version: " + re.escape(old) + r"$",
             "Skill version: {new}", "version line"),
        ]),
        ("README.md", [
            (r"\(v" + re.escape(ref_old) + r"\)", "(v{ref})", "reference version"),
            (r"through v" + re.escape(old) + r"\)", "through v{new})", "self-hosted range"),
        ]),
        ("The_Artifact_Method.md", [
            (r"(?m)^\*\*Version:\*\* " + re.escape(ref_old) + r"$",
             "**Version:** {ref}", "header version"),
            (r"(?m)^\*\*Date:\*\* .*$", "**Date:** {date}", "header date"),
            (r"skill " + re.escape(old) + r" \(uitap\.py [\d.]+, webtap\.py [\d.]+\)",
             "skill {new} (uitap.py {uitap}, webtap.py {webtap})", "header tooling"),
            (r"through `v" + re.escape(old) + r"`", "through `v{new}`", "ledger releases"),
            (r"`v0\.6\.0`\u2013`v" + re.escape(old) + r"`",
             "`v0.6.0`\u2013`v{new}`", "ledger tags range"),
            (r"respectively at v" + re.escape(old) + r";",
             "respectively at v{new};", "ledger counts tag"),
            (r"`uitap\.py` [\d.]+ and `webtap\.py` [\d.]+",
             "`uitap.py` {uitap} and `webtap.py` {webtap}", "ledger driver mirrors"),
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

    fmt = {"new": new, "old": old, "ref": ref_new, "date": date_str,
           "uitap": uitap_v, "webtap": webtap_v}
    planned = {}  # relpath -> new text
    problems = []
    for rel, subs in plan_spec:
        try:
            text = read(rel)
        except OSError as exc:
            problems.append(f"{rel}: cannot read ({exc})")
            continue
        for pat, repl, label in subs:
            repl_f = repl.format(**fmt)
            # Use a lambda so backreferences in repl survive formatting.
            def _sub(m, r=repl_f):
                return r
            text2, n = re.subn(pat, _sub, text, count=1) \
                if "\\g<" not in repl_f else re.subn(pat, repl_f, text, count=1)
            if n != 1:
                problems.append(f"{rel}: {label}: expected 1 match, found {n}")
            else:
                text = text2
        planned[rel] = text
    if problems:
        print("ERROR: stamp plan incomplete, nothing written:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 2
    print(f"bump skill {old} -> {new} (reference {ref_old} -> {ref_new}, "
          f"uitap {uitap_v}, webtap {webtap_v}, date {date_str})")
    for rel, _subs in plan_spec:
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
