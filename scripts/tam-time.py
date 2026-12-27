#!/usr/bin/env python3
"""tam-time.py: append per-gate elapsed time without logging command arguments.

Usage: tam-time.py LOG --gate-id ID -- CMD...
       tam-time.py selftest

LOG parent directories are created. ID must match [A-Za-z0-9._:/-]+.
One JSON line per run is appended: {"gate", "elapsed_s", "exit"}.
Child stdout/stderr stream through and the child exit code is propagated.
Stdlib only; no new dependency (D250/D253).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

GATE_ID_RE = re.compile(r"^[A-Za-z0-9._:/-]+$")


def parse_cli(argv):
    if len(argv) < 2:
        raise ValueError("usage: tam-time.py LOG --gate-id ID -- CMD...")
    log_path = argv[0]
    i = 1
    gate = None
    if argv[i] == "--gate-id":
        if i + 1 >= len(argv):
            raise ValueError("--gate-id needs a value")
        gate = argv[i + 1]
        i += 2
    elif argv[i].startswith("--gate-id="):
        gate = argv[i].split("=", 1)[1]
        i += 1
    else:
        raise ValueError("missing --gate-id")
    if not gate or not GATE_ID_RE.match(gate):
        raise ValueError("invalid gate id")
    if i >= len(argv) or argv[i] != "--":
        raise ValueError("missing -- before command")
    cmd = argv[i + 1:]
    if not cmd:
        raise ValueError("missing command after --")
    return log_path, gate, cmd


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv and argv[0] in ("selftest", "--selftest"):
        if len(argv) > 1:
            print("ERROR: selftest takes no arguments", file=sys.stderr)
            return 2
        return selftest()
    try:
        log_path, gate, cmd = parse_cli(argv)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, check=False)
    except OSError as exc:
        print(f"ERROR: cannot run command: {exc}", file=sys.stderr)
        return 2
    elapsed = round(time.monotonic() - started, 3)
    code = proc.returncode if proc.returncode >= 0 else 128 + abs(proc.returncode)
    try:
        parent = os.path.dirname(os.path.abspath(log_path))
        os.makedirs(parent, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"gate": gate, "elapsed_s": elapsed, "exit": code}) + "\n")
    except OSError as exc:
        print(f"ERROR: cannot write timing log: {exc}", file=sys.stderr)
        return 2
    return code


def selftest():
    checks = 0
    failures = []

    def check(cond, label):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(label)

    script = os.path.abspath(__file__)
    with tempfile.TemporaryDirectory() as td:
        log_path = os.path.join(td, "deep", "evidence", "gate-times.log")
        proc = subprocess.run(
            [sys.executable, script, log_path, "--gate-id", "gate_a", "--",
             sys.executable, "-c", "print('out-line'); import sys; "
             "sys.stderr.write('err-line\\n'); sys.exit(3)"],
            capture_output=True, text=True, check=False)
        check(proc.returncode == 3, "child exit code propagated")
        check("out-line" in proc.stdout, "child stdout streamed")
        check("err-line" in proc.stderr, "child stderr streamed")
        check(os.path.isfile(log_path), "log parent directories created")
        lines = []
        if os.path.isfile(log_path):
            lines = [json.loads(x) for x in
                     open(log_path, encoding="utf-8").read().splitlines() if x.strip()]
        check(len(lines) == 1 and set(lines[0]) == {"gate", "elapsed_s", "exit"}
              and lines[0]["gate"] == "gate_a" and lines[0]["exit"] == 3
              and isinstance(lines[0]["elapsed_s"], (int, float)),
              "log line schema gate/elapsed_s/exit")
        probe_arg = "redact-probe-xyz"
        subprocess.run(
            [sys.executable, script, log_path, "--gate-id", "gate_b", "--",
             sys.executable, "-c", "import sys; sys.exit(0)", probe_arg],
            capture_output=True, text=True, check=False)
        body = open(log_path, encoding="utf-8").read()
        check(probe_arg not in body and body.count("\n") == 2,
              "command arguments omitted from log")
        bad_cases = (
            [log_path, "--", sys.executable, "-c", "pass"],
            [log_path, "--gate-id", "bad id", "--", sys.executable, "-c", "pass"],
            [log_path, "--gate-id", "gate_c", sys.executable, "-c", "pass"],
            [log_path, "--gate-id", "gate_d", "--"],
        )
        before = len(body.splitlines())
        for bad in bad_cases:
            rc = subprocess.run([sys.executable, script] + bad,
                                capture_output=True, text=True, check=False).returncode
            check(rc == 2, f"CLI rejects malformed invocation {bad[:3]!r}")
        after = len(open(log_path, encoding="utf-8").read().splitlines())
        check(after == before, "rejected CLI calls write no log line")
    if failures:
        print("selftest FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(f"selftest ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
