#!/usr/bin/env python3
"""Tests for TAM vNext Phase 2: verify, multi-rule flows, metrics, status."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from tamlib import spec  # noqa: E402
TAM = ROOT / "scripts" / "tam.py"
checks = 0
failures = []
_counter = [0]

BASE_CONFIG = """[project]
name = "demo"

[commands]
test = "python3 -m unittest -q"
lint = ""
release = "python3 -c pass"

[tests]
runner = "unittest"
"""

UNITTEST_INIT = ""
UNITTEST_OK = """import unittest

class T(unittest.TestCase):
    def test_ok(self):
        self.assertTrue(True)
"""
UNITTEST_FAIL = """import unittest

class T(unittest.TestCase):
    def test_bad(self):
        self.assertTrue(False)
"""
UNITTEST_SKIP = """import unittest

class T(unittest.TestCase):
    @unittest.skip("nope")
    def test_skip(self):
        pass
"""
UNITTEST_EMPTY = """import unittest

class T(unittest.TestCase):
    pass
"""
UNITTEST_EXPECTED_FAILURE = """import unittest

class T(unittest.TestCase):
    @unittest.expectedFailure
    def test_expected(self):
        self.assertTrue(False)
"""

FAKE_DRIVER = """import contextlib
import io
import json
import os
import sys
from pathlib import Path


def run_flow(path):
    root = Path.cwd()
    counter = root / ".tam" / "fake-runs"
    counter.parent.mkdir(parents=True, exist_ok=True)
    with counter.open("a", encoding="utf-8") as fh:
        fh.write(path + "\\n")
    number = len(counter.read_text(encoding="utf-8").splitlines())
    ev = root / ".tam" / "fake-evidence" / f"run-{number}"
    ev.mkdir(parents=True, exist_ok=True)
    steps = json.loads(Path(path).read_text(encoding="utf-8"))
    ran = []
    passed = 0
    failed = 0
    for idx, step in enumerate(steps, 1):
        code = 1 if step.get("fail") else 0
        entry = {"step": idx, "cmd": step.get("cmd", "wait"),
                 "exit": code, "duration_s": 0.01}
        if code:
            entry["error"] = "boom"
            failed = 1
            ran.append(entry)
            break
        ran.append(entry)
        passed += 1
    index = {"passed": passed, "failed": failed,
             "steps_total": len(steps), "steps": ran}
    (ev / "index.json").write_text(json.dumps(index), encoding="utf-8")
    print(("flow passed" if not failed else "flow FAILED") + f" | evidence: {ev}")
    return 1 if failed else 0


if len(sys.argv) > 1 and sys.argv[1] == "serve":
    for line in sys.stdin:
        req = json.loads(line)
        path = req.get("argv", ["", ""])[-1]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = run_flow(path)
        sys.stdout.write(json.dumps({"exit": rc, "stdout": buf.getvalue(),
                                     "stderr": ""}) + "\\n")
        sys.stdout.flush()
    sys.exit(0)
sys.exit(run_flow(sys.argv[-1]))
"""

FAKE_PYTEST = """import sys
from pathlib import Path

args = sys.argv[1:]
xml = None
node = None
for a in args:
    if a.startswith("--junitxml="):
        xml = a.split("=", 1)[1]
    elif not a.startswith("-"):
        node = a
node = node or ""
kind = "pass"
if "fail" in node:
    kind = "fail"
elif "skip" in node:
    kind = "skip"
elif "zero" in node:
    kind = "zero"
if kind == "zero":
    body = '<testsuites><testsuite tests="0" failures="0" errors="0" skipped="0"></testsuite></testsuites>'
    rc = 0
elif kind == "fail":
    body = '<testsuite tests="1" failures="1"><testcase name="t"><failure>bad</failure></testcase></testsuite>'
    rc = 1
elif kind == "skip":
    body = '<testsuite tests="1" skipped="1"><testcase name="t"><skipped/></testcase></testsuite>'
    rc = 0
else:
    body = '<testsuite tests="1"><testcase name="t"></testcase></testsuite>'
    rc = 0
Path(xml).write_text(body, encoding="utf-8")
sys.exit(rc)
"""

COMMAND_RUNNER = """import sys
node = sys.argv[1]
if "fail" in node:
    print("runner failed")
    sys.exit(1)
print("runner passed")
sys.exit(0)
"""


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def write(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def rule(rid, text, evidence):
    return f"- [{rid}] {text}\n  check: {evidence}\n"


def delta(cid="change", tier="normal", extra="", added="", modified="",
          removed="", why="Change reason."):
    header = [f"# Change: {cid}", f"change: {cid}", f"tier: {tier}",
              "owner: owner"]
    if tier in ("normal", "careful"):
        header += ["user: user", "outcome: outcome", "stop: stop",
                   "riskiest_unknown: unknown", "test_author: reviewer"]
    if tier == "careful":
        risk = "Threat model: local storage."
    else:
        risk = "Low."
    if "base:" not in extra:
        header.append("base: {BASE}")
    if extra:
        header.append(extra)
    body = "\n".join(header)
    secs = [("Why", why), ("Tier", tier), ("Risk", risk), ("ADDED", added),
            ("MODIFIED", modified), ("REMOVED", removed),
            ("Out of scope", "No sync.")]
    for name, value in secs:
        body += f"\n\n## {name}\n{value}"
    return body + "\n"


def stamp_base(root, text):
    return text.replace("{BASE}", spec.compute_live_hash(root))


def run_tam(root, *args):
    return subprocess.run([sys.executable, str(TAM), *args], cwd=root,
                          capture_output=True, text=True, check=False)


def out_of(proc):
    return proc.stdout + proc.stderr


def base_project(td, config=None, core=None, features=None, rules_core=None,
                 rules_reader=None, extra_files=None, changes=None,
                 flows=None):
    _counter[0] += 1
    root = Path(td) / f"v{_counter[0]}"
    root.mkdir(parents=True)
    write(root, "tam.toml", BASE_CONFIG if config is None else config)
    core_text = core if core is not None else (
        "# Core\n\n" + (rules_core if rules_core is not None else
                        rule("core.ok", "Core works.", "test tests/test_core.py")))
    write(root, "spec/core.md", core_text)
    feature_text = features if features is not None else (
        "# Feature: reader\n\n"
        + (rules_reader if rules_reader is not None else
           rule("reader.back", "Back clears state.", "test tests/test_reader.py")))
    if feature_text is not None:
        write(root, "spec/features/reader.md", feature_text)
    write(root, "spec/decisions.md", "# Decisions\n\n- [dec.a] Decision a.\n")
    write(root, "tests/__init__.py", UNITTEST_INIT)
    write(root, "tests/test_core.py", UNITTEST_OK)
    write(root, "tests/test_reader.py", UNITTEST_OK)
    write(root, "tests/test_fail.py", UNITTEST_FAIL)
    write(root, "tests/test_skip.py", UNITTEST_SKIP)
    write(root, "tests/test_empty.py", UNITTEST_EMPTY)
    write(root, "tests/test_expected_fail.py", UNITTEST_EXPECTED_FAILURE)
    write(root, "tests/pass.py", "pass_code = 1\n")
    write(root, "tests/fail.py", "pass_code = 1\n")
    write(root, "tests/skip.py", "pass_code = 1\n")
    write(root, "tests/zero.py", "pass_code = 1\n")
    write(root, ".gitignore", ".tam/\n__pycache__/\n")
    for rel, text in (extra_files or {}).items():
        write(root, rel, text)
    for name, steps in (flows or {}).items():
        write(root, f"spec/flows/{name}", json.dumps(steps))
    base_hash = spec.compute_live_hash(root)
    for cid, text in (changes or {}).items():
        write(root, f"spec/changes/{cid}.md", text.replace("{BASE}", base_hash))
    return root


def git_init(root):
    cmds = [["git", "init", "-q"],
            ["git", "-C", str(root), "add", "-A"],
            ["git", "-C", str(root), "-c", "user.email=t@t",
             "-c", "user.name=t", "commit", "-q", "-m", "init"]]
    for cmd in cmds:
        subprocess.run(cmd, cwd=root, capture_output=True, check=False)


def git_commit(root, message):
    subprocess.run(["git", "-C", str(root), "add", "-A"],
                   capture_output=True, text=True, check=False)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "-q", "-m", message],
                   capture_output=True, text=True, check=False)


def evidence(root):
    return json.loads((root / ".tam" / "evidence.json").read_text(encoding="utf-8"))


def status_map(payload):
    return {r["id"]: r["status"] for r in payload["rules"]}


def main():
    with tempfile.TemporaryDirectory() as td:
        root = base_project(td)
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 0 and "tam verify: PASS" in p.stdout,
              "unittest test rules verify pass")
        ev = evidence(root)
        check(ev["tool"] == "tam-evidence/1" and ev["mode"] == "full"
              and "commit" in ev and len(ev["rules"]) == 2
              and all(r["status"] == "pass" and r["command"]
                      and isinstance(r["duration_s"], (int, float))
                      for r in ev["rules"]),
              "evidence records commit, per-rule status, command, duration")
        check(all(r["kind"] == "test" for r in ev["rules"]),
              "test rules recorded as test kind")
        check(((root / ".tam/evidence.json").stat().st_mode & 0o777) == 0o600
              and ((root / ".tam/metrics.jsonl").stat().st_mode & 0o777) == 0o600,
              "evidence and metrics files are owner-only 0600")

        root = base_project(
            td, rules_core=rule("core.ok", "Core works.", "test tests/test_fail.py"))
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 1 and "fail" in p.stdout, "unittest failure fails verify")
        ev = evidence(root)
        check(status_map(ev).get("core.ok") == "fail"
              and any("rule core.ok: fail" in b for b in ev["blockers"]),
              "failing rule recorded in evidence blockers")
        p = run_tam(root, "status")
        check("open blockers: 1" in p.stdout and "core.ok" in p.stdout,
              "status shows open blockers from evidence")

        root = base_project(
            td, rules_core=rule("core.ok", "Core works.", "test tests/test_skip.py"))
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 1 and "skipped" in p.stdout, "skipped unittest fails verify")

        root = base_project(
            td, rules_core=rule("core.ok", "Core works.", "test tests/test_empty.py"))
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 1 and "zero tests collected" in p.stdout,
              "zero-collected unittest fails verify")

        root = base_project(
            td, rules_core=rule("core.ok", "Core works.",
                                "test tests/test_expected_fail.py"))
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 1 and "expected-failure" in p.stdout,
              "unittest expected failure is not a pass")

    with tempfile.TemporaryDirectory() as td:
        pytest_config = BASE_CONFIG.replace(
            "[tests]\nrunner = \"unittest\"",
            "[tests]\nrunner = \"pytest\"\ncommand = \"python3 tools/fake_pytest.py\"")
        rules = ("# Core\n\n"
                 + rule("core.pass", "Passes.", "test tests/pass.py")
                 + "\n" + rule("core.fail", "Fails.", "test tests/fail.py")
                 + "\n" + rule("core.skip", "Skipped.", "test tests/skip.py")
                 + "\n" + rule("core.zero", "Zero.", "test tests/zero.py"))
        root = base_project(td, config=pytest_config, core=rules,
                            extra_files={"tools/fake_pytest.py": FAKE_PYTEST})
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        sm = status_map(ev)
        check(p.returncode == 1
              and sm.get("core.pass") == "pass" and sm.get("core.fail") == "fail"
              and sm.get("core.skip") == "fail" and sm.get("core.zero") == "fail",
              "pytest adapter: pass/fail/skipped/zero-collected")
        errors = {r["id"]: r["error"] for r in ev["rules"]}
        check("skipped" in (errors["core.skip"] or "")
              and "zero tests" in (errors["core.zero"] or ""),
              "pytest adapter reports skipped and zero-collected reasons")

        cmd_config = BASE_CONFIG.replace(
            "[tests]\nrunner = \"unittest\"",
            "[tests]\nrunner = \"command\"\ncommand = \"python3 tools/runner.py {node}\"")
        rules = ("# Core\n\n"
                 + rule("core.pass", "Passes.", "test tests/pass.py")
                 + "\n" + rule("core.fail", "Fails.", "test tests/fail.py"))
        root = base_project(td, config=cmd_config, core=rules,
                            extra_files={"tools/runner.py": COMMAND_RUNNER})
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        sm = status_map(ev)
        check(p.returncode == 1
              and sm.get("core.pass") == "pass" and sm.get("core.fail") == "fail",
              "command template runner pass/fail")

        bad_cmd_config = BASE_CONFIG.replace(
            "[tests]\nrunner = \"unittest\"",
            "[tests]\nrunner = \"command\"\ncommand = \"python3 tools/runner.py\"")
        root = base_project(td, config=bad_cmd_config,
                            extra_files={"tools/runner.py": COMMAND_RUNNER})
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 1 and "{node}" in out_of(p),
              "command template missing {node} fails")

    with tempfile.TemporaryDirectory() as td:
        flow_config = BASE_CONFIG + """
[flows]
driver = "webtap"
driver_path = "tools/fake_driver.py"
"""
        flow_rules_core = (
            "# Core\n\n"
            + rule("core.ok", "Core works.", "test tests/test_core.py")
            + "\n" + rule("core.flow", "Flow proves core.", "flow spec/flows/shared.json"))
        flow_rules_reader = (
            "# Feature: reader\n\n"
            + rule("reader.back", "Back works.", "test tests/test_reader.py")
            + "\n" + rule("reader.flow", "Flow proves reader.", "flow spec/flows/shared.json"))
        shared = [{"cmd": "wait", "label": "One", "rules": ["core.flow"]},
                  {"cmd": "wait", "label": "Two", "rules": ["reader.flow"]}]
        root = base_project(
            td, config=flow_config, rules_core=flow_rules_core,
            rules_reader=flow_rules_reader,
            extra_files={"tools/fake_driver.py": FAKE_DRIVER},
            flows={"shared.json": shared})
        git_init(root)
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        check(p.returncode == 0
              and status_map(ev) == {"core.ok": "pass", "core.flow": "pass",
                                     "reader.back": "pass", "reader.flow": "pass"},
              "shared flow with two rules passes both rules")
        runs_file = root / ".tam" / "fake-runs"
        check(len(runs_file.read_text(encoding="utf-8").splitlines()) == 1,
              "flow executed once per verify")
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        flow_rows = [r for r in ev["rules"] if r["kind"] == "flow"]
        check(p.returncode == 0 and all(r["cached"] for r in flow_rows)
              and len(runs_file.read_text(encoding="utf-8").splitlines()) == 1,
              "flow cache hits on unchanged rerun")
        ev_dir = root / flow_rows[0]["evidence"]
        (ev_dir / "index.json").unlink()
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        flow_rows = [r for r in ev["rules"] if r["kind"] == "flow"]
        check(p.returncode == 0 and not any(r["cached"] for r in flow_rows)
              and len(runs_file.read_text(encoding="utf-8").splitlines()) == 2,
              "cache miss reruns when cached evidence index is missing")
        cache_path = root / ".tam/cache/flows.json"
        cache_data = json.loads(cache_path.read_text(encoding="utf-8"))
        for entry in cache_data["entries"].values():
            entry["steps"] = "malformed"
        cache_path.write_text(json.dumps(cache_data), encoding="utf-8")
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        flow_rows = [r for r in ev["rules"] if r["kind"] == "flow"]
        check(p.returncode == 0 and not any(r["cached"] for r in flow_rows)
              and len(runs_file.read_text(encoding="utf-8").splitlines()) == 3,
              "malformed cached steps are ignored and rerun")

        broken_serve = FAKE_DRIVER.replace(
            'if len(sys.argv) > 1 and sys.argv[1] == "serve":\n    for line in sys.stdin:',
            'if len(sys.argv) > 1 and sys.argv[1] == "serve":\n'
            '    sys.stdout.write("not json\\n")\n    sys.stdout.flush()\n'
            '    sys.exit(0)\n    for line in sys.stdin:')
        solo_rules = ("# Core\n\n"
                      + rule("core.solo", "Solo flow.", "flow spec/flows/solo.json"))
        root = base_project(td, config=flow_config, core=solo_rules, features="",
                            extra_files={"tools/fake_driver.py": broken_serve},
                            flows={"solo.json": [
                                {"cmd": "wait", "rules": ["core.solo"]}]})
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 0 and status_map(evidence(root))["core.solo"] == "pass",
              "flow serve failure falls back to one-shot run")

        partial = [{"cmd": "wait", "label": "One", "rules": ["core.partial"]},
                   {"cmd": "wait", "label": "Two", "rules": ["reader.partial"],
                    "fail": True}]
        partial_core = ("# Core\n\n"
                        + rule("core.partial", "Core part.", "flow spec/flows/partial.json"))
        partial_reader = ("# Feature: reader\n\n"
                          + rule("reader.partial", "Reader part.",
                                 "flow spec/flows/partial.json"))
        root = base_project(td, config=flow_config, rules_core=partial_core,
                            rules_reader=partial_reader,
                            extra_files={"tools/fake_driver.py": FAKE_DRIVER},
                            flows={"partial.json": partial})
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        check(p.returncode == 1
              and status_map(ev) == {"core.partial": "pass",
                                     "reader.partial": "fail"},
              "multi-rule flow: earlier rule passes when later rule step fails")

        root = base_project(
            td, config=flow_config, rules_core=flow_rules_core,
            rules_reader=flow_rules_reader,
            extra_files={"tools/fake_driver.py": FAKE_DRIVER},
            flows={"shared.json": shared})
        git_init(root)
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 0, "cache warmup verify passes")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 1 and "approval:" in p.stdout,
              "release fails on missing owner approvals")
        p = run_tam(root, "approve", "--scope", "--acceptance", "--release")
        check(p.returncode == 0, "owner gates recorded")
        p = run_tam(root, "verify", "--full", "--release")
        ev = evidence(root)
        flow_rows = [r for r in ev["rules"] if r["kind"] == "flow"]
        check(p.returncode == 0 and ev["release"] is True
              and ev["cache"]["disabled"] is True
              and all(not r["cached"] for r in flow_rows)
              and len((root / ".tam" / "fake-runs").read_text(
                  encoding="utf-8").splitlines()) == 3,
              "release ignores flow cache and forces fresh runs")

        p = run_tam(root, "verify", "--release")
        check(p.returncode == 2 and "--release requires --full" in out_of(p),
              "release without explicit --full is usage error")
        nodriver_cfg = BASE_CONFIG + "\n[flows]\ndriver = \"\"\n"
        root2 = base_project(td, config=nodriver_cfg, rules_core=flow_rules_core,
                             rules_reader=flow_rules_reader,
                             flows={"shared.json": shared})
        p = run_tam(root2, "verify", "--full")
        check(p.returncode == 1 and "flow driver is not configured" in out_of(p),
              "missing flow driver fails flow rules")
        write(root, "dirty.txt", "dirty\n")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 1 and "clean git tree" in out_of(p),
              "release refuses dirty tree")

    with tempfile.TemporaryDirectory() as td:
        root = base_project(td)
        write(root, "spec/changes/quick.md",
              stamp_base(root, delta("quick", tier="quick", why="Small.")))
        git_init(root)
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 0, "quick delta verify full passes")
        p = run_tam(root, "approve", "--scope", "--acceptance", "--release")
        check(p.returncode == 0, "gates approved in quick project")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 0, "quick delta release passes with approvals")

        pending = ("# Core\n\n" + rule("core.ok", "Core works.", "test tests/test_core.py")
                   + "\n" + rule("core.feel", "Feels good.", "human owner"))
        root = base_project(td, core=pending)
        git_init(root)
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        check(p.returncode == 0 and status_map(ev)["core.feel"] == "pending"
              and any(r["id"] == "core.feel" for r in ev["rules"]),
              "normal verify exits 0 with pending human check")
        p = run_tam(root, "status")
        check("pending human checks: core.feel" in p.stdout,
              "status reports pending human check")
        p = run_tam(root, "approve", "core.ok")
        check(p.returncode == 1 and "not a human check" in out_of(p),
              "approving a test rule is refused")
        p = run_tam(root, "approve", "ghost.rule")
        check(p.returncode == 1 and "unknown rule id" in out_of(p),
              "approving unknown rule is refused")
        p = run_tam(root, "approve")
        check(p.returncode == 2, "approve without targets is usage error")
        p = run_tam(root, "approve", "--scope", "--acceptance", "--release")
        check(p.returncode == 0, "owner gates approved with human pending")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 1 and "pending human" in p.stdout,
              "release fails while a human check is pending")
        p = run_tam(root, "approve", "core.feel")
        check(p.returncode == 0, "human rule approval recorded")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 0 and status_map(evidence(root))["core.feel"] == "pass",
              "release passes after human check and gates approved")
        write(root, "spec/core.md", pending.replace(
            "Feels good.", "Feels great."))
        subprocess.run(["git", "-C", str(root), "add", "-A"],
                       capture_output=True, check=False)
        subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t",
                        "-c", "user.name=t", "commit", "-q", "-m", "edit rule"],
                       capture_output=True, check=False)
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 1 and "pending human" in p.stdout,
              "editing an approved human rule invalidates its approval")
        check("approval:scope missing or stale" in p.stdout
              or "approval:release missing or stale" in p.stdout,
              "editing the spec invalidates owner gate approvals")

        waived_core = ("# Core\n\n"
                       + rule("core.ok", "Core works.", "test tests/test_core.py")
                       + "\n" + rule("core.later", "Later thing.", "waived deferred to v2"))
        root = base_project(td, core=waived_core)
        git_init(root)
        p = run_tam(root, "approve", "--scope", "--acceptance", "--release")
        check(p.returncode == 0, "gates approved for waived release")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 0, "waived rule passes release when other gates met")

    with tempfile.TemporaryDirectory() as td:
        affected_config = BASE_CONFIG
        rules_core = ("# Core\n\n"
                      + rule("core.ok", "Core works.", "test tests/test_core.py"))
        rules_reader = ("# Feature: reader\n\n"
                        + rule("reader.back", "Back works.", "test tests/test_reader.py"))
        settings = ("# Feature: settings\n\n"
                    + rule("settings.theme", "Theme works.", "test tests/test_fail.py"))
        change = delta("touch-reader",
                       modified=rule("reader.back", "Back works better.",
                                     "test tests/test_reader.py"))
        root = base_project(td, config=affected_config, rules_core=rules_core,
                            rules_reader=rules_reader)
        write(root, "spec/features/settings.md", settings)
        write(root, "spec/changes/touch-reader.md", stamp_base(root, change))
        p = run_tam(root, "verify", "--affected")
        ev = evidence(root)
        check(p.returncode == 0
              and set(status_map(ev)) == {"core.ok", "reader.back"},
              "affected selects delta rules plus core invariants")
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 1 and status_map(evidence(root))["settings.theme"] == "fail",
              "full includes unrelated failing feature rule")
        p = run_tam(root, "verify", "--affected")
        check(p.returncode == 0, "affected reverify passes")
        p = run_tam(root, "status")
        check("verify evidence is partial: affected" in p.stdout
              and "pending human checks: unknown" in p.stdout,
              "status refuses to call affected evidence green")

    with tempfile.TemporaryDirectory() as td:
        struct_cfg = BASE_CONFIG.replace(
            "[tests]\nrunner = \"unittest\"",
            "[tests]\nrunner = \"unittest\"\n\n[structure]\nmax_lines = 5")
        big = "x = 1\n" * 10
        root = base_project(td, config=struct_cfg,
                            extra_files={"src/big.py": big})
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        check(p.returncode == 1 and "structure:" in p.stdout
              and ev["structure"]["checked"] is True
              and ev["structure"]["files_over_limit"],
              "structure max_lines gate fails normal verify")
        root = base_project(td, config=struct_cfg,
                            extra_files={"src/big.py": big,
                                         ".agents/skills/x/big.py": big},
                            changes={"quick": delta("quick", tier="quick",
                                                    why="Small fix.")})
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        check(p.returncode == 0 and ev["structure"]["checked"] is False,
              "structure gate is off for quick tier")
        p = run_tam(root, "merge", "quick")
        check(p.returncode == 0, "quick delta merges")
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        check(p.returncode == 1 and ev["structure"]["checked"] is True
              and any("src/big.py" in f["file"] for f in ev["structure"]["files_over_limit"]),
              "post-merge full verify restores normal structure gate")
        root = base_project(td, extra_files={
            ".agents/skills/the-artifact-method/scripts/webtap.py": "x = 1\n" * 900})
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 0 and evidence(root)["structure"]["checked"] is True,
              "structure gate skips dot-directories like .agents")

        lint_cfg = BASE_CONFIG.replace(
            "lint = \"\"",
            "lint = \"python3 -c \\\"import sys; sys.exit(1)\\\"\"")
        root = base_project(td, config=lint_cfg)
        p = run_tam(root, "verify", "--full")
        ev = evidence(root)
        check(p.returncode == 1 and "lint command failed" in p.stdout
              and ev["structure"]["lint_exit"] == 1,
              "structure lint command failure fails verify")
        lint_ok_cfg = BASE_CONFIG.replace("lint = \"\"", "lint = \"python3 -c pass\"")
        root = base_project(td, config=lint_ok_cfg)
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 0 and evidence(root)["structure"]["lint_exit"] == 0,
              "structure lint command success passes verify")

    with tempfile.TemporaryDirectory() as td:
        risk_cfg = BASE_CONFIG + "\n[risk]\nflags = [\"auth\"]\n"
        root = base_project(td, config=risk_cfg)
        p = run_tam(root, "start", "auth-work")
        check(p.returncode == 0 and "tier careful" in p.stdout,
              "start proposes careful when risk flags present")
        created = (root / "spec/changes/auth-work.md").read_text(encoding="utf-8")
        check("tier: careful" in created and "base: " in created
              and "change: auth-work" in created,
              "start scaffolds delta with base hash")
        metrics_lines = (root / ".tam/metrics.jsonl").read_text(
            encoding="utf-8").splitlines()
        frame = json.loads(metrics_lines[0])
        check(frame["change"] == "auth-work" and frame["tier"] == "careful"
              and frame["stage"] == "frame" and frame["timestamp"],
              "start records Frame metric with timestamp")
        p = run_tam(root, "start", "auth-work")
        check(p.returncode == 1 and "already exists" in out_of(p),
              "start refuses duplicate change")
        root2 = base_project(td, config=risk_cfg)
        p = run_tam(root2, "start", "downgraded", "--tier", "normal")
        check(p.returncode == 1 and "downgrade-reason" in out_of(p),
              "downgrade without reason is refused at start")
        p = run_tam(root2, "start", "downgraded", "--tier", "normal",
                    "--downgrade-reason", "owner accepts risk")
        check(p.returncode == 0, "downgrade with reason is recorded")
        content = (root2 / "spec/changes/downgraded.md").read_text(encoding="utf-8")
        check("downgrade_reason: owner accepts risk" in content,
              "downgrade reason recorded in delta")
        p = run_tam(root2, "start", "another")
        check(p.returncode == 1 and "open change already exists" in out_of(p),
              "start refuses a second open change")
        root3 = base_project(td, config=risk_cfg)
        p = run_tam(root3, "start", "../escape")
        check(p.returncode == 1, "start path traversal rejected")
        check_root = base_project(td, config=risk_cfg)
        write(check_root, "spec/changes/manual.md",
              stamp_base(check_root, delta("manual", tier="normal", why="Manual.")))
        p = run_tam(check_root, "check")
        check(p.returncode == 1 and "downgrade_reason" in p.stdout,
              "check enforces downgrade reason for risky deltas")
        write(check_root, "spec/changes/manual.md",
              stamp_base(check_root, delta("manual", tier="normal", why="Manual.",
                                          extra="downgrade_reason: owner accepts risk")))
        p = run_tam(check_root, "check")
        check(p.returncode == 0, "downgrade with recorded reason passes check")
        check_root2 = base_project(td, config=risk_cfg)
        write(check_root2, "spec/changes/auth-clear.md",
              stamp_base(check_root2, delta("auth-clear", tier="careful")))
        p = run_tam(check_root2, "check")
        check(p.returncode == 0, "careful tier passes risk-flag check")

        root = base_project(td)
        p = run_tam(root, "start", "plain")
        check(p.returncode == 0 and "tier normal" in p.stdout,
              "start proposes normal without risk flags")
        p = run_tam(root, "start", "plain2", "--tier", "bogus")
        check(p.returncode == 2, "start invalid tier is usage error")

        risky_quick = base_project(td, config=risk_cfg)
        write(risky_quick, "spec/changes/risky-quick.md",
              stamp_base(risky_quick, delta(
                  "risky-quick", tier="quick",
                  extra="downgrade_reason: owner accepts risk",
                  why="Small but risky auth copy fix.")))
        git_init(risky_quick)
        p = run_tam(risky_quick, "approve", "--scope", "--acceptance", "--release")
        check(p.returncode == 0, "gates approved for risky quick change")
        p = run_tam(risky_quick, "verify", "--full", "--release")
        check(p.returncode == 1 and "approval:security-review missing or stale" in p.stdout,
              "risky downgrade requires a recorded security review")
        p = run_tam(risky_quick, "approve", "--security-review", "--by", "reviewer")
        check(p.returncode == 0, "security review approval recorded")
        p = run_tam(risky_quick, "verify", "--full", "--release")
        check(p.returncode == 0, "risky quick change releases after security review")

    with tempfile.TemporaryDirectory() as td:
        root = base_project(td)
        p = run_tam(root, "status")
        check(p.returncode == 0 and "current change: none" in p.stdout
              and "pending Learn decision: none" in p.stdout
              and "tokens=not metered" in p.stdout
              and "open blockers: unknown (no verify evidence)" in p.stdout
              and "pending human checks: unknown" in p.stdout,
              "status shows no change, unknown evidence, not metered metrics")
        p = run_tam(root, "verify", "--full", "--tokens", "120",
                    "--human-minutes", "5", "--review-rounds", "2")
        check(p.returncode == 0, "verify with optional metric flags passes")
        lines = (root / ".tam/metrics.jsonl").read_text(
            encoding="utf-8").splitlines()
        last = json.loads(lines[-1])
        check(last["stage"] == "verify" and last["tokens"] == 120
              and last["human_minutes"] == 5 and last["review_rounds"] == 2
              and "blockers" in last and last["timestamp"],
              "verify records verify metric with supplied optional fields")
        p = run_tam(root, "status")
        check("tokens=120" in p.stdout and "human_minutes=5" in p.stdout
              and "review_rounds=2" in p.stdout,
              "status summarizes metrics")
        p = run_tam(root, "verify", "--full", "--tokens", "-1")
        check(p.returncode == 2, "negative metric flag rejected as usage error")
        p = run_tam(root, "verify", "--affected", "--full")
        check(p.returncode == 2, "affected and full are mutually exclusive")
        p = run_tam(root, "verify", "--full")
        verify_events = [json.loads(x) for x in (root / ".tam/metrics.jsonl").read_text(
            encoding="utf-8").splitlines() if json.loads(x)["stage"] == "verify"]
        check(len(verify_events) == 1,
              "repeated verify does not append duplicate stage transition")
        write(root, "spec/features/reader.md",
              "# Feature: reader\n\n" + rule("reader.back", "Back changed.",
                                              "test tests/test_reader.py"))
        p = run_tam(root, "status")
        check(p.returncode == 0 and "verify evidence is stale" in p.stdout,
              "status marks evidence stale after spec changes")

        with (root / ".tam/metrics.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"change": "release-1", "tier": "normal",
                                 "stage": "ship", "timestamp": "2026-01-01T00:00:00Z"}) + "\n")
            fh.write(json.dumps({"change": "release-1", "tier": "normal",
                                 "stage": "verify", "timestamp": "2026-01-01T00:01:00Z"}) + "\n")
        p = run_tam(root, "status")
        check("pending Learn decision: release-1" in p.stdout,
              "status shows pending Learn decision after ship despite later verify")
        p = run_tam(root, "learn", "continue", "--outcome", "not metered")
        check(p.returncode == 0, "learn records outcome decision")
        p = run_tam(root, "status")
        check("pending Learn decision: none" in p.stdout,
              "learn clears pending Learn decision")
        last = json.loads((root / ".tam/metrics.jsonl").read_text(
            encoding="utf-8").splitlines()[-1])
        check(last["stage"] == "learn" and last["decision"] == "continue"
              and last["outcome"] == "not metered"
              and last["change"] == "release-1",
              "learn metric records decision and outcome")
        p = run_tam(root, "learn", "bogus", "--outcome", "x")
        check(p.returncode == 2, "learn invalid decision is usage error")
        p = run_tam(root, "learn", "stop")
        check(p.returncode == 2, "learn missing outcome is usage error")
        p = run_tam(root, "learn", "stop", "--outcome", "")
        check(p.returncode == 1, "learn empty outcome rejected")

        state_stale = base_project(td)
        p = run_tam(state_stale, "verify", "--full")
        check(p.returncode == 0, "state-stale project verify passes")
        cfg_path = state_stale / "tam.toml"
        cfg_path.write_text(cfg_path.read_text(encoding="utf-8").replace(
            'name = "demo"', 'name = "renamed"'), encoding="utf-8")
        p = run_tam(state_stale, "status")
        check("verify evidence is stale" in p.stdout,
              "status marks evidence stale when project files change")

        secret = "ghp_" + "A" * 24
        with (state_stale / ".tam/metrics.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"change": "release-1", "tier": "normal",
                                 "stage": "learn", "timestamp": "2026-01-02T00:00:00Z",
                                 "decision": "continue", "outcome": secret}) + "\n")
        p = run_tam(state_stale, "report")
        check(p.returncode == 0 and secret not in p.stdout
              and "[REDACTED]" in p.stdout,
              "tam report redacts known token patterns")

        fresh = base_project(td)
        p = run_tam(fresh, "learn", "continue", "--outcome", "x")
        check(p.returncode == 1 and "requires a recorded ship" in out_of(p),
              "learn before ship is rejected")
        empty = Path(td) / "empty-status"
        empty.mkdir()
        p = run_tam(empty, "status")
        check(p.returncode == 1, "status missing config exits nonzero")
        bad_spec = base_project(td)
        write(bad_spec, "spec/core.md", "# Core\n\n- [bad] no check\n")
        p = run_tam(bad_spec, "status")
        check(p.returncode == 1 and "open blockers:" in p.stdout,
              "status spec errors exit nonzero and surface blockers")

        check_pure = base_project(td)
        write(check_pure, "spec/changes/pure.md",
              stamp_base(check_pure, delta("pure", tier="quick", why="Small.")))
        p1 = run_tam(check_pure, "check")
        exists_after_first = (check_pure / ".tam" / "metrics.jsonl").exists()
        p2 = run_tam(check_pure, "check")
        check(p1.returncode == 0 and p2.returncode == 0
              and not exists_after_first and p1.stdout == p2.stdout,
              "tam check is read-only and idempotent")

    with tempfile.TemporaryDirectory() as td:
        mutate = ("import unittest\nfrom pathlib import Path\n\n"
                  "class T(unittest.TestCase):\n"
                  "    def test_mutate(self):\n"
                  "        Path('mutated.txt').write_text('x')\n")
        root = base_project(
            td, rules_core=rule("core.ok", "Core works.", "test tests/test_mutate.py"),
            extra_files={"tests/test_mutate.py": mutate})
        git_init(root)
        p = run_tam(root, "approve", "--scope", "--acceptance", "--release")
        check(p.returncode == 0, "gates approved before mutation release")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 1 and "working tree changed during verify" in p.stdout,
              "release fails when tests mutate the tree during verify")
        check("clean_tree" in evidence(root) and evidence(root)["clean_tree"] is False,
              "post-run dirty tree recorded in evidence")

        root = base_project(td)
        git_init(root)
        (root / ".tam").mkdir(exist_ok=True)
        (root / ".tam" / "approvals.json").write_text("{corrupt", encoding="utf-8")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 1 and "approvals" in p.stdout,
              "corrupt approvals store fails release")

    with tempfile.TemporaryDirectory() as td:
        root = base_project(
            td, changes={"add-note": delta(
                "add-note", added=rule("notes.one", "One note.", "test tests/test_core.py"))},
            extra_files={"tests/test_core.py": "import unittest\n\n"
                         "class T(unittest.TestCase):\n"
                         "    def test_ok(self):\n        self.assertTrue(True)\n"})
        git_init(root)
        p = run_tam(root, "merge", "add-note")
        check(p.returncode == 0, "delta merges before live-edit approval test")
        git_commit(root, "merge")
        p = run_tam(root, "approve", "--scope", "--acceptance", "--release", "--by", "owner")
        check(p.returncode == 0, "gates approved after merge")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 0, "release passes with approvals bound to live spec")
        core_path = root / "spec/core.md"
        core_path.write_text(core_path.read_text(encoding="utf-8").replace(
            "Core works.", "Core still works."), encoding="utf-8")
        git_commit(root, "edit live rule")
        p = run_tam(root, "verify", "--full", "--release")
        check(p.returncode == 1 and "missing or stale" in p.stdout,
              "editing live spec after merge invalidates owner gates")

    with tempfile.TemporaryDirectory() as td:
        root = base_project(
            td, rules_reader=rule("reader.feel", "Feels good.", "human owner"))
        p = run_tam(root, "check")
        check(p.returncode == 0, "human rule check passes")
        p = run_tam(root, "approve", "reader.feel")
        check(p.returncode == 0, "open-delta human rule approved")
        p = run_tam(root, "verify", "--full")
        check(p.returncode == 0 and status_map(evidence(root))["reader.feel"] == "pass",
              "approved human rule passes verify")
        p = run_tam(root, "context", "reader")
        check(p.returncode == 0, "context still works after metrics writes")

    if failures:
        print("tam verify tests FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(f"tam verify tests ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
