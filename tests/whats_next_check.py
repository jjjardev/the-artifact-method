#!/usr/bin/env python3
"""Assert the shipped 'What's next?' decision table matches its contract.

Repo spec §2, §3.58, §3.59, AC-27, AC-29 (D115, D118, D119, D131): exactly
15 canonical checkpoint IDs in order and exactly 7 column headers, with
`alternatives` the sole cell allowed blank. Stdlib only; run from anywhere:

    python3 tests/whats_next_check.py
    python3 tests/whats_next_check.py --selftest

Exit: 0 ok, 1 failure, 2 usage error.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "references" / "whats-next.md"

EXPECTED_HEADERS = [
    "checkpoint", "next step", "alternatives", "exact brief",
    "gate or receipt", "command", "decision citation",
]
EXPECTED_IDS = [
    "0", "1", "2", "3", "4", "5", "6", "6b", "7", "8", "9",
    "phase-gate-0", "phase-gate-1", "phase-gate-2", "phase-gate-3",
]
ALTERNATIVES_COL = EXPECTED_HEADERS.index("alternatives")


def cells(line):
    """Split a markdown row into trimmed cell values, dropping outer pipes."""
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_table(text):
    """Return the first canonical decision table as (headers, rows)."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        head = cells(line)
        if head != EXPECTED_HEADERS:
            continue
        # The separator row is markdown syntax, not data.
        if i + 1 >= len(lines) or not set(cells(lines[i + 1])) <= {"---", ":---", "---:"}:
            continue
        rows = []
        for row_line in lines[i + 2:]:
            if not row_line.strip().startswith("|"):
                break
            rows.append(cells(row_line))
        return head, rows
    raise ValueError("canonical decision table with 7 headers not found")


def problems(headers, rows):
    """Check header order, exact ID set/order and required cells (AC-27)."""
    out = []
    if headers != EXPECTED_HEADERS:
        out.append(f"headers mismatch: {headers}")
    ids = [r[0] for r in rows if r]
    if ids != EXPECTED_IDS:
        out.append(f"checkpoint IDs mismatch: {ids}")
    if len(set(ids)) != len(ids):
        out.append("duplicate checkpoint ID")
    for row in rows:
        if len(row) != len(EXPECTED_HEADERS):
            out.append(f"column count mismatch in row {row[0] if row else '?'}: {len(row)}")
            continue
        for col, value in enumerate(row):
            # Only `alternatives` may be blank (D131); command cells use
            # `n/a - manual gate` where no mechanical receipt exists (D106).
            if col != ALTERNATIVES_COL and not value:
                out.append(f"blank required cell '{EXPECTED_HEADERS[col]}' in row {row[0]}")
    return out


def valid_table():
    """Build a well-formed fixture so selftest does not depend on the shipped table."""
    lines = ["| " + " | ".join(EXPECTED_HEADERS) + " |",
             "|" + "|".join(["---"] * len(EXPECTED_HEADERS)) + "|"]
    for cid in EXPECTED_IDS:
        row = [cid] + [f"cell-{i}" for i in range(1, len(EXPECTED_HEADERS))]
        row[ALTERNATIVES_COL] = ""
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def selftest():
    """Use explicit check() + exit 1 so -O cannot strip the assertions."""
    failures = []

    def check(cond, label):
        if not cond:
            failures.append(label)

    h, r = parse_table(valid_table())
    check(not problems(h, r), "valid table rejected")

    # Wrong headers are not even recognized as the canonical table (AC-27).
    try:
        parse_table(valid_table().replace("| checkpoint |", "| phase |", 1))
    except ValueError:
        check(True, "wrong headers")
    else:
        check(False, "wrong headers accepted")

    _, r = parse_table(valid_table().replace("phase-gate-3", "phase-gate-9"))
    check(bool(problems(EXPECTED_HEADERS, r)), "wrong checkpoint ID accepted")

    _, r = parse_table(valid_table().replace("cell-4", "", 1))
    check(bool(problems(EXPECTED_HEADERS, r)), "blank required cell accepted")

    _, r = parse_table(valid_table().replace("phase-gate-3", "1"))
    check(bool(problems(EXPECTED_HEADERS, r)), "duplicate ID accepted")

    bad_sep = valid_table().replace("|---|", "| ---NOT |", 1)
    try:
        parse_table(bad_sep)
    except ValueError:
        pass
    else:
        check(False, "missing separator row accepted")
    check(True, "separator-row check")

    cols = valid_table().replace("cell-6 |", "", 1)
    check(bool(problems(EXPECTED_HEADERS, parse_table(cols)[1])),
          "column-count mismatch accepted")

    if failures:
        print("selftest FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("selftest ok (7 checks)")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    if argv and any(a not in ("--selftest", "-h", "--help") for a in argv):
        print(f"ERROR: unexpected argument(s): {' '.join(argv)}", file=sys.stderr)
        return 2
    if "--selftest" in argv:
        return selftest()
    try:
        h, r = parse_table(TABLE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"whats-next check FAILED: {exc}")
        return 1
    found = problems(h, r)
    if found:
        print("whats-next check FAILED:")
        for p in found:
            print(f"  - {p}")
        return 1
    print(f"whats-next check ok ({len(EXPECTED_IDS)} checkpoints, "
          f"{len(EXPECTED_HEADERS)} columns)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
