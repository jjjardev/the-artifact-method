#!/usr/bin/env python3
"""Tests for legacy check delegation and mechanical migration coverage."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAM = ROOT / "scripts" / "tam.py"
checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run_tam(cwd, *args):
    return subprocess.run([sys.executable, str(TAM), *args], cwd=cwd,
                          capture_output=True, text=True, check=False)


OLD_SPEC = """# Old App — Normative Specification

## 1. Goals and Non-Goals

- G-1. Works offline. (D1)
- NG-1. No sync in v1. (D2)

## 3. Normative Behavior

3.1. The app MUST save notes. (D3)
3.2. The app MUST show an error on bad input. (D4)
3.3. The app MUST save notes. (D3)

## 7. Acceptance Criteria

- AC-1. Saving works. (D3)
- AC-2. Error shows. (D4)
- AC-3. Legacy waiver. (D5)
- AC-4. Manual check. (D6)
"""


def main():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        legacy_proj = base / "legacy-proj"
        shutil.copytree(ROOT / "legacy" / "archive" / "examples" / "minimal-spec",
                        legacy_proj / "spec")
        p = run_tam(legacy_proj, "check")
        check(p.returncode == 0 and "result: PASS" in p.stdout,
              "tam check auto-detects a legacy spec dir and delegates")
        p = run_tam(base, "check", "--legacy", str(legacy_proj / "spec"))
        check(p.returncode == 0 and "result: PASS" in p.stdout,
              "tam check --legacy delegates explicitly")
        p = run_tam(base, "check", "--legacy", str(base / "missing"))
        check(p.returncode == 2, "tam check --legacy missing dir exits 2")

        old = base / "old" / "spec"
        write(old / "spec.md", OLD_SPEC)
        write(old / "decisions.md", "# Decisions\n\n- D1 [DECIDED] offline — source: seed\n")
        write(base / "old" / "flows" / "ac4.json",
              json.dumps([{"cmd": "goto", "url": "http://127.0.0.1/"}]) + "\n")
        mapping = {"tool": "ac-mapping/1", "driver": "webtap", "cases": [
            {"ac": "AC-1", "kind": "manual",
             "reason": "test tests/test_alpha.py::AlphaTests.test_save"},
            {"ac": "AC-2", "kind": "manual", "reason": "manual visual check by owner"},
            {"ac": "AC-3", "kind": "waived", "waiver_decision": "D5", "reason": "deferred"},
            {"ac": "AC-4", "kind": "flow", "flow": "../flows/ac4.json"},
        ]}
        write(old / "acceptance-flows.json", json.dumps(mapping))
        old_spec_bytes = (old / "spec.md").read_bytes()
        old_map_bytes = (old / "acceptance-flows.json").read_bytes()

        proj = base / "new-proj"
        write(proj / "tam.toml", "[project]\nname = \"alpha\"\n")
        write(proj / "tests" / "test_alpha.py", "def test_placeholder():\n    pass\n")
        out = proj / "spec"
        p = run_tam(proj, "migrate", str(old), "--out", str(out))
        check(p.returncode == 0 and "tam migrate: wrote" in p.stdout,
              "tam migrate succeeds")
        coverage_path = out / "migration-coverage.json"
        check(coverage_path.is_file(), "migration coverage map written")
        cov = json.loads(coverage_path.read_text(encoding="utf-8"))
        entries = cov["entries"]
        ac_entries = [e for e in entries if e["kind"] == "ac"]
        rule_entries = [e for e in entries if e["kind"] == "rule"]
        check(cov["tool"] == "tam-migration/1" and cov["summary"]["ac_total"] == 4
              and len(ac_entries) == 4 and len(rule_entries) == 5,
              "coverage map accounts every old AC and normative line")
        check(cov["summary"]["total"] == len(entries)
              and cov["summary"]["mapped"] + cov["summary"]["merged"]
              + cov["summary"]["needs_review"] == len(entries),
              "coverage summary reconciles every entry")
        ac1 = next(e for e in ac_entries if e["source_id"] == "AC-1")
        check(ac1["status"] == "mapped" and ac1["evidence"].startswith("test tests/test_alpha.py"),
              "test-looking manual reason maps to a test link")
        ac3 = next(e for e in ac_entries if e["source_id"] == "AC-3")
        check(ac3["status"] == "mapped" and ac3["evidence"].startswith("waived D5"),
              "legacy waiver maps to waived evidence")
        ac4 = next(e for e in ac_entries if e["source_id"] == "AC-4")
        check(ac4["status"] == "needs-review"
              and (out / "flows" / "ac4.json").is_file(),
              "legacy flow copied and flagged needs-review")
        merged = [e for e in entries if e["status"] == "merged"]
        check(len(merged) == 1 and merged[0]["source_id"] == "3.3",
              "duplicate normative text lands as merged")
        check((old / "spec.md").read_bytes() == old_spec_bytes
              and (old / "acceptance-flows.json").read_bytes() == old_map_bytes,
              "migration is non-destructive")
        check((out / "core.md").is_file() and (out / "features" / "migrated.md").is_file()
              and (out / "decisions.md").is_file(),
              "migration writes the new spec layout")
        migrated_rules = (out / "features" / "migrated.md").read_text(encoding="utf-8")
        check("[migrated.ac-1]" in migrated_rules
              and "check: test tests/test_alpha.py::AlphaTests.test_save" in migrated_rules,
              "candidate rule carries the mapped test link")
        p = run_tam(proj, "check")
        check(p.returncode == 0 and "tam check: ok" in p.stdout,
              "migrated draft passes tam check")
        p = run_tam(proj, "context", "migrated")
        check(p.returncode == 0 and "Feature: migrated" in p.stdout,
              "migrated feature is readable through tam context")

        p = run_tam(proj, "migrate", str(old), "--out", str(out))
        check(p.returncode == 1 and "not empty" in p.stdout + p.stderr,
              "migrate refuses a non-empty output directory")
        inside = old / "nested-out"
        p = run_tam(proj, "migrate", str(old), "--out", str(inside))
        check(p.returncode == 1 and "inside the legacy spec" in p.stdout + p.stderr,
              "migrate refuses output inside the source directory")
        p = run_tam(proj, "migrate", str(base / "missing"), "--out", str(base / "x"))
        check(p.returncode == 1 and "not found" in p.stdout + p.stderr,
              "migrate missing source exits 1")
        p = run_tam(proj, "migrate", str(old))
        check(p.returncode == 2, "migrate requires --out")

    if failures:
        print("tam migrate tests FAILED:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print(f"tam migrate tests ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
