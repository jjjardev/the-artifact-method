#!/usr/bin/env python3
"""Regression checks for make_release's per-step sweep evidence parsing.

Each sweep step is judged from its own `=== name (exit N) ===` block: a
missing/duplicate block, a non-zero exit, or a missing expected line must
fail - a sibling step's output can never satisfy another step (discovery
T-01). Stdlib only, no tag or network needed.

Run: python3 tests/make_release_check.py
Exit: 0 ok, 1 failure.
"""
import importlib.util
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "make_release", ROOT / "maintainer" / "make_release.py")
mr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mr)

checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def log(*blocks):
    return "\n".join(f"=== {name} (exit {code}) ===\n{body}\n"
                     for name, code, body in blocks)


NAMES = ["uitap selftest", "webtap selftest"]
GOOD = log(("uitap selftest", 0, "selftest ok (156 checks)"),
           ("webtap selftest", 0, "selftest ok (287 checks)"))

ok, problems = mr.parse_sweep_log(GOOD, NAMES)
check(ok == NAMES and not problems, "clean log passes both steps")

# The aliasing regression: a block present but empty must fail, even though a
# sibling step printed the same-shaped success line.
ok, problems = mr.parse_sweep_log(
    log(("uitap selftest", 0, ""), ("webtap selftest", 0, "selftest ok (287 checks)")),
    NAMES)
check("uitap selftest" not in ok and any("uitap selftest" in p for p in problems),
      "empty block is not credited by a sibling's output")

ok, problems = mr.parse_sweep_log(
    log(("uitap selftest", 1, "boom"), ("webtap selftest", 0, "selftest ok (287 checks)")),
    NAMES)
check(any("uitap selftest: exit 1" in p for p in problems), "non-zero step fails")

ok, problems = mr.parse_sweep_log(
    log(("webtap selftest", 0, "selftest ok (287 checks)")), NAMES)
check(any("missing step" in p for p in problems), "missing block fails")

ok, problems = mr.parse_sweep_log(
    GOOD + "\n=== stray step (exit 0) ===\nhello\n", NAMES)
check(any("unknown step" in p for p in problems), "unknown block fails")

# Invariant: a duplicated step block fails even if the later copy is clean (S3/TQ-19).
DUP = log(("uitap selftest", 1, "boom"),
          ("uitap selftest", 0, "selftest ok (156 checks)"),
          ("webtap selftest", 0, "selftest ok (287 checks)"))
ok, problems = mr.parse_sweep_log(DUP, NAMES)
check("uitap selftest" not in ok and any("duplicated" in p for p in problems),
      "duplicated earlier failing block is not masked")

# Contract: every SWEEP step has an expected-result pattern (TQ-20)
# with empty or garbage output (TQ-20).
check(set(mr.STEP_RESULT) == {n for n, _ in mr.SWEEP},
      "STEP_RESULT covers every SWEEP step")

# The post-build denylist rejects repo-only and credential files.
check(mr.denied_shipped(["SKILL.md", "scripts/uitap.py"]) == [],
      "denylist passes the real payload")
for bad in ("HANDOFF.md", ".webtap/state.json", "outbound_data/vault.db",
            "evidence/sweep.log", "sub/.env.local"):
    check(mr.denied_shipped(["SKILL.md", bad]) == [bad],
          f"denylist rejects {bad}")

# Contract: evidence zip rebuilds are byte-identical with fixed timestamps/order/mode (D261).
with tempfile.TemporaryDirectory() as _td:
    _ev = Path(_td) / "ev"
    _ev.mkdir()
    for _n, _b in (("SELFTEST.txt", b"selftest\n"), ("TEST_NOTES.md", b"notes\n"),
                   ("SHA256SUMS", b"abc  SKILL.md\n")):
        (_ev / _n).write_bytes(_b)
    _z1 = Path(_td) / "a.zip"
    _z2 = Path(_td) / "b.zip"
    mr.build_evidence_zip(_ev, _z1)
    mr.build_evidence_zip(_ev, _z2)
    check(_z1.read_bytes() == _z2.read_bytes(),
          "evidence zip rebuilds are byte-identical")
    with zipfile.ZipFile(_z1) as _zf:
        _infos = _zf.infolist()
        check([i.filename for i in _infos] == ["SELFTEST.txt", "TEST_NOTES.md", "SHA256SUMS"]
              and all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in _infos)
              and all(i.external_attr == (0o600 << 16) for i in _infos),
              "evidence zip fixed order/timestamps/mode")

if failures:
    print("make_release check FAILED:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print(f"make_release check ok ({checks} checks)")
