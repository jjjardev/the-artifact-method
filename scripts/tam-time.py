#!/usr/bin/env python3
"""tam-time.py: append per-gate elapsed time without logging command arguments.

Usage: tam-time.py LOG --gate-id ID [--tokens N] [--requests N] -- CMD...
       tam-time.py report LOG [--json]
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
import math
import statistics
import tempfile
import time

GATE_ID_RE = re.compile(r"^[A-Za-z0-9._:/-]+$")


def parse_cli(argv):
    if len(argv) < 2:
        raise ValueError("usage: tam-time.py LOG --gate-id ID -- CMD...")
    log_path = argv[0]
    i = 1
    gate = None
    tokens = None
    requests = None
    while i < len(argv) and argv[i] != "--":
        tok = argv[i]
        if tok.startswith("--gate-id=") or tok == "--gate-id":
            if tok == "--gate-id":
                if i + 1 >= len(argv):
                    raise ValueError("--gate-id needs a value")
                gate = argv[i + 1]
                i += 2
            else:
                gate = tok.split("=", 1)[1]
                i += 1
        elif tok.startswith("--tokens=") or tok == "--tokens":
            val = argv[i + 1] if tok == "--tokens" and i + 1 < len(argv) else (
                tok.split("=", 1)[1] if "=" in tok else None)
            try:
                tokens = int(val)
            except (TypeError, ValueError):
                raise ValueError("--tokens needs a non-negative integer")
            if tokens < 0:
                raise ValueError("--tokens needs a non-negative integer")
            i += 2 if tok == "--tokens" else 1
        elif tok.startswith("--requests=") or tok == "--requests":
            val = argv[i + 1] if tok == "--requests" and i + 1 < len(argv) else (
                tok.split("=", 1)[1] if "=" in tok else None)
            try:
                requests = int(val)
            except (TypeError, ValueError):
                raise ValueError("--requests needs a non-negative integer")
            if requests < 0:
                raise ValueError("--requests needs a non-negative integer")
            i += 2 if tok == "--requests" else 1
        else:
            raise ValueError(f"unknown option {tok}")
    if not gate or not GATE_ID_RE.match(gate):
        raise ValueError("invalid gate id")
    if i >= len(argv) or argv[i] != "--":
        raise ValueError("missing -- before command")
    cmd = argv[i + 1:]
    if not cmd:
        raise ValueError("missing command after --")
    return log_path, gate, cmd, tokens, requests


def summarize(lines):
    by_gate = {}
    skipped = 0
    entries = 0
    metered = False
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise ValueError
            gate = obj["gate"]
            elapsed = obj["elapsed_s"]
            code = obj["exit"]
            if not isinstance(gate, str) or not gate:
                raise ValueError
            if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) \
                    or not math.isfinite(float(elapsed)) or elapsed < 0:
                raise ValueError
            if not isinstance(code, int) or isinstance(code, bool):
                raise ValueError
            for _k in ("tokens", "requests"):
                if _k in obj and (not isinstance(obj[_k], int) or isinstance(obj[_k], bool) or obj[_k] < 0):
                    raise ValueError
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            skipped += 1
            continue
        entries += 1
        metered = "tokens" in obj or "requests" in obj
        by_gate.setdefault(gate, []).append((float(elapsed), code, obj.get("tokens"), obj.get("requests"), metered))
    gates = []
    for gate in sorted(by_gate):
        rows = by_gate[gate]
        vals = sorted(v for v, _c, _t, _r, _m in rows)
        n = len(vals)
        p95_idx = min(n - 1, max(0, math.ceil(0.95 * n) - 1))
        passes = sum(1 for _v, c, _t, _r, _m in rows if c == 0)
        gates.append({"gate": gate, "count": n,
                      "min_s": vals[0], "median_s": round(statistics.median(vals), 4),
                      "p95_s": vals[p95_idx], "max_s": vals[-1],
                      "pass_rate": round(passes / n, 4),
                      "tokens_total": sum(t or 0 for _v, _c, t, _r, _m in rows),
                      "requests_total": sum(r or 0 for _v, _c, _t, r, _m in rows),
                      "metered_entries": sum(1 for _v, _c, _t, _r, m in rows if m)})
    return entries, skipped, gates


def report(log_path, as_json):
    try:
        with open(log_path, encoding="utf-8") as fh:
            lines = fh.readlines()
    except OSError as exc:
        print(f"ERROR: cannot read timing log {log_path!r}: {exc}", file=sys.stderr)
        return 2
    entries, skipped, gates = summarize(lines)
    if skipped:
        print(f"warning: skipped {skipped} malformed line(s)", file=sys.stderr)
    if as_json:
        print(json.dumps({"tool": "tam-time-report/1", "log": log_path,
                          "entries": entries, "skipped": skipped, "gates": gates},
                         ensure_ascii=False, indent=2))
        return 0
    print("| gate | count | min_s | median_s | p95_s | max_s | pass_rate |")
    print("|---|---|---|---|---|---|---|")
    def _md_cell(value):
        return (" ".join(str(value).splitlines()).replace("\\", "\\\\")
                .replace("|", "\\|"))
    for g in gates:
        print(f"| {_md_cell(g['gate'])} | {g['count']} | {g['min_s']} | {g['median_s']} "
              f"| {g['p95_s']} | {g['max_s']} | {g['pass_rate']} |")
    return 0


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
    if argv and argv[0] == "report":
        rest = argv[1:]
        as_json = "--json" in rest
        rest = [a for a in rest if a != "--json"]
        if len(rest) != 1:
            print("ERROR: usage: tam-time.py report LOG [--json]", file=sys.stderr)
            return 2
        return report(rest[0], as_json)
    try:
        log_path, gate, cmd, tokens, requests = parse_cli(argv)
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
        rec = {"gate": gate, "elapsed_s": elapsed, "exit": code}
        if tokens is not None:
            rec["tokens"] = tokens
        if requests is not None:
            rec["requests"] = requests
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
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
        # Contract: report aggregation, JSON schema, malformed skip, zero/unreadable (D259/D264).
        rlog = os.path.join(td, "report.log")
        rows = [
            {"gate": "b", "elapsed_s": 2.0, "exit": 0},
            {"gate": "a", "elapsed_s": 1.0, "exit": 0},
            {"gate": "a", "elapsed_s": 3.0, "exit": 1},
            {"gate": "a", "elapsed_s": 2.0, "exit": 0},
        ]
        with open(rlog, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
            fh.write("not json\n")
        rp = subprocess.run([sys.executable, script, "report", rlog, "--json"],
                            capture_output=True, text=True, check=False)
        rj = json.loads(rp.stdout) if rp.returncode == 0 else {}
        gates = {g["gate"]: g for g in rj.get("gates", [])}
        check(rp.returncode == 0 and rj.get("tool") == "tam-time-report/1"
              and rj.get("entries") == 4 and rj.get("skipped") == 1
              and "skipped 1 malformed" in rp.stderr,
              "report json schema and malformed skip")
        ga = gates.get("a", {})
        check(ga.get("count") == 3 and ga.get("median_s") == 2.0
              and ga.get("p95_s") == 3.0 and ga.get("pass_rate") == 0.6667,
              "report median/p95/pass_rate formulas")
        empty = os.path.join(td, "empty.log")
        open(empty, "w", encoding="utf-8").write("bad\n")
        rep_e = subprocess.run([sys.executable, script, "report", empty, "--json"],
                               capture_output=True, text=True, check=False)
        check(rep_e.returncode == 0 and json.loads(rep_e.stdout)["gates"] == [],
              "report zero valid lines exits 0 empty gates")
        rep_m = subprocess.run([sys.executable, script, "report", os.path.join(td, "nope")],
                               capture_output=True, text=True, check=False)
        rep_u = subprocess.run([sys.executable, script, "report", td],
                               capture_output=True, text=True, check=False)
        check(rep_m.returncode == 2 and rep_u.returncode == 2,
              "report missing/unreadable log exits 2")
        _mtlog = os.path.join(td, "meter.log")
        _m = subprocess.run([sys.executable, script, _mtlog, "--gate-id", "m",
                             "--tokens", "120", "--requests", "3", "--",
                             sys.executable, "-c", "pass"],
                            capture_output=True, text=True, check=False)
        _ml = json.loads(open(_mtlog, encoding="utf-8").read().splitlines()[0])
        _mrep = subprocess.run([sys.executable, script, "report", _mtlog, "--json"],
                               capture_output=True, text=True, check=False)
        _mj = json.loads(_mrep.stdout) if _mrep.returncode == 0 else {}
        _mg = (_mj.get("gates") or [{}])[0]
        _mbad = subprocess.run([sys.executable, script, _mtlog, "--gate-id", "m",
                                "--tokens", "-1", "--", sys.executable, "-c", "pass"],
                               capture_output=True, text=True, check=False)
        check(_m.returncode == 0 and _ml.get("tokens") == 120
              and _ml.get("requests") == 3 and _mg.get("tokens_total") == 120
              and _mg.get("requests_total") == 3 and _mg.get("metered_entries") == 1
              and _mbad.returncode == 2,
              "tokens/requests flags logged, aggregated, rejected when invalid")
        badnum = os.path.join(td, "badnum.log")
        with open(badnum, "w", encoding="utf-8") as fh:
            fh.write('{"gate":"g","elapsed_s":NaN,"exit":0}\n')
            fh.write('{"gate":"g|pipe","elapsed_s":1.0,"exit":0}\n')
            fh.write('{"gate":"h","elapsed_s":-1,"exit":0}\n')
            fh.write('{"gate":"i","elapsed_s":true,"exit":0}\n')
        rp2 = subprocess.run([sys.executable, script, "report", badnum],
                             capture_output=True, text=True, check=False)
        check(rp2.returncode == 0 and "skipped 3 malformed" in rp2.stderr
              and "g\\|pipe" in rp2.stdout,
              "report rejects invalid elapsed and escapes pipe cells")
    if failures:
        print("selftest FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 2
    print(f"selftest ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
