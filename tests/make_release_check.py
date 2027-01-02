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
import io
import re
import tarfile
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
check(bool(mr.VERSION_RE.match("1.0.0-rc.1"))
      and bool(mr.VERSION_RE.match("1.2.3"))
      and not mr.VERSION_RE.match("1.0.0-"),
      "release version regex accepts semver prerelease")
check(all((ROOT / f).is_file() for f in mr.ATTESTED_FILES),
      "ATTESTED_FILES all exist on disk")
_rc_args = mr.release_create_args("1.0.0-rc.1", "T", "/tmp/n.md", "/tmp/s.zip", "/tmp/e.zip")
check("--prerelease" in _rc_args and "--latest=false" in _rc_args,
      "prerelease publish command uses prerelease and non-latest flags")
check("jjjardev/the-artifact-method" in _rc_args
      and "jjjjardev/the-artifact-method" not in _rc_args,
      "publish target slug matches the repository owner")
_stable_args = mr.release_create_args("1.0.0", "T", "/tmp/n.md", "/tmp/s.zip", "/tmp/e.zip")
check("--prerelease" not in _stable_args,
      "stable publish command has no prerelease flag")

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

# Contract: deterministic skill zip preserves tar files/modes/symlinks; RELEASE markers match SWEEP.
with tempfile.TemporaryDirectory() as _td:
    _tar_buf = io.BytesIO()
    with tarfile.open(fileobj=_tar_buf, mode="w") as _tf:
        _d = b"#!/bin/sh\necho hi\n"
        _i = tarfile.TarInfo("bin/run.sh")
        _i.size = len(_d); _i.mode = 0o755
        _tf.addfile(_i, io.BytesIO(_d))
        _i2 = tarfile.TarInfo("link.md")
        _i2.type = tarfile.SYMTYPE; _i2.linkname = "target.md"
        _tf.addfile(_i2)
    _z1 = Path(_td) / "s1.zip"; _z2 = Path(_td) / "s2.zip"
    _m1 = mr.build_skill_zip_from_tar(_tar_buf.getvalue(), _z1)
    mr.build_skill_zip_from_tar(_tar_buf.getvalue(), _z2)
    check(_z1.read_bytes() == _z2.read_bytes(), "skill zip rebuilds byte-identical")
    with zipfile.ZipFile(_z1) as _zf:
        _infos = {i.filename: i for i in _zf.infolist()}
        check(sorted(_m1) == ["bin/run.sh", "link.md"]
              and _zf.read("the-artifact-method/bin/run.sh") == b"#!/bin/sh\necho hi\n"
              and (_infos["the-artifact-method/bin/run.sh"].external_attr >> 16) == 0o100755
              and _zf.read("the-artifact-method/link.md") == b"target.md"
              and (_infos["the-artifact-method/link.md"].external_attr >> 16) == 0o120777,
              "skill zip preserves files/modes/symlinks")
_release = (ROOT / "RELEASE.md").read_text(encoding="utf-8")
_markers = re.findall(r"(?m)^# step: (.+)$", _release)
check(_markers == [n for n, _ in mr.SWEEP],
      "RELEASE.md # step markers match SWEEP names in order")

if failures:
    print("make_release check FAILED:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print(f"make_release check ok ({checks} checks)")
