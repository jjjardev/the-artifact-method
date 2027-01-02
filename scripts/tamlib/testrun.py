"""Run evidence-linked tests for pytest, unittest, or a command template.

The command template runner gets one raw test node in `{node}` and must exit
zero only when that test ran and passed (skipped or zero-collected tests must
exit non-zero in the project's runner).
"""
import re
import shlex
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path


def _base_command(config):
    runner = config["tests"]["runner"]
    command = config["tests"]["command"].strip() or config["commands"]["test"].strip()
    return runner, command


def _unittest_target(node):
    path_part, sep, name = node.partition("::")
    if path_part.endswith(".py"):
        path_part = path_part[:-3]
    module = path_part.strip("/").replace("/", ".")
    if not module:
        raise ValueError("empty unittest module path")
    if sep:
        name = name.strip()
        if not name:
            raise ValueError("empty unittest node name")
        if not name.startswith(module + "."):
            name = module + "." + name
        return name
    return module


def _run(argv, cwd, timeout_s):
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                              timeout=timeout_s, check=False)
        return proc, round(time.monotonic() - started, 3), None
    except subprocess.TimeoutExpired:
        return None, round(time.monotonic() - started, 3), f"timeout after {timeout_s}s"
    except OSError as exc:
        return None, round(time.monotonic() - started, 3), f"cannot run command: {exc}"


def _junit_result(xml_path, rc):
    if not xml_path.is_file():
        return False, f"test command failed (exit {rc})" if rc else "no junit report"
    try:
        root = ET.parse(xml_path).getroot()
    except (ET.ParseError, OSError) as exc:
        return False, f"cannot parse junit report: {exc}"
    cases = root.findall(".//testcase")
    skipped = root.findall(".//testcase/skipped")
    failures = root.findall(".//testcase/failure") + root.findall(".//testcase/error")
    if not cases:
        return False, "zero tests collected"
    if skipped:
        return False, f"skipped test(s) ({len(skipped)})"
    if failures:
        return False, f"test failure(s) ({len(failures)})"
    if rc != 0:
        return False, f"test command failed (exit {rc})"
    return True, None


def run_test_node(root, config, node):
    root = Path(root)
    runner, base = _base_command(config)
    if not base:
        return {"status": "fail", "command": None, "duration_s": 0.0,
                "error": "no test command configured in tam.toml"}
    timeout_s = config["tests"]["timeout_s"]
    try:
        base_argv = shlex.split(base)
    except ValueError as exc:
        return {"status": "fail", "command": base, "duration_s": 0.0,
                "error": f"invalid test command: {exc}"}
    if runner == "pytest":
        with tempfile.TemporaryDirectory() as td:
            xml_path = Path(td) / "junit.xml"
            argv = base_argv + [node, f"--junitxml={xml_path}"]
            proc, duration, err = _run(argv, root, timeout_s)
            command = shlex.join(argv)
            if err:
                return {"status": "fail", "command": command,
                        "duration_s": duration, "error": err}
            ok, reason = _junit_result(xml_path, proc.returncode)
            return {"status": "pass" if ok else "fail", "command": command,
                    "duration_s": duration, "error": reason}
    if runner == "unittest":
        try:
            target = _unittest_target(node)
        except ValueError as exc:
            return {"status": "fail", "command": None, "duration_s": 0.0,
                    "error": str(exc)}
        argv = base_argv + [target]
        proc, duration, err = _run(argv, root, timeout_s)
        command = shlex.join(argv)
        if err:
            return {"status": "fail", "command": command,
                    "duration_s": duration, "error": err}
        out = (proc.stdout or "") + (proc.stderr or "")
        m = re.search(r"Ran (\d+) tests?", out)
        if not m:
            return {"status": "fail", "command": command, "duration_s": duration,
                    "error": f"unittest failed (exit {proc.returncode})"}
        if int(m.group(1)) == 0:
            return {"status": "fail", "command": command, "duration_s": duration,
                    "error": "zero tests collected"}
        if proc.returncode != 0 or re.search(r"\bFAILED\b", out):
            return {"status": "fail", "command": command, "duration_s": duration,
                    "error": f"test failed (exit {proc.returncode})"}
        if re.search(r"skipped=", out) or re.search(r"\.\.\. skipped\b", out):
            return {"status": "fail", "command": command, "duration_s": duration,
                    "error": "skipped test(s)"}
        if re.search(r"expected failures=", out) \
                or re.search(r"unexpected successes=", out):
            return {"status": "fail", "command": command, "duration_s": duration,
                    "error": "expected-failure or unexpected-success outcome"}
        if "OK" not in out:
            return {"status": "fail", "command": command, "duration_s": duration,
                    "error": "unittest did not report OK"}
        return {"status": "pass", "command": command, "duration_s": duration,
                "error": None}
    if "{node}" not in base:
        return {"status": "fail", "command": base, "duration_s": 0.0,
                "error": "command runner template must contain {node}"}
    argv = [token.replace("{node}", node) for token in base_argv]
    proc, duration, err = _run(argv, root, timeout_s)
    command = shlex.join(argv)
    if err:
        return {"status": "fail", "command": command, "duration_s": duration,
                "error": err}
    if proc.returncode == 0:
        return {"status": "pass", "command": command, "duration_s": duration,
                "error": None}
    tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
    return {"status": "fail", "command": command, "duration_s": duration,
            "error": f"test command failed (exit {proc.returncode})"
                     + (f": {tail[-1][:160]}" if tail else "")}
