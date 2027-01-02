#!/usr/bin/env python3
"""Live worked-reference check: ac-runner + real webtap flows end-to-end.

Serves examples/worked-reference/app/ on an ephemeral port, copies the
spec trio + flows into a temp workspace with flow URLs rewritten to that
port, then runs scripts/ac-runner.py run and asserts every AC verdict is
PASS with verifiable evidence. Exercises the AC runner, the web driver,
and the example project together (example rot fails CI loudly).

Run: python3 tests/worked_reference_smoke.py  (needs playwright + chromium)
Exit: 0 = all pass, 1 = failure (details on stderr).
"""
import functools
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "legacy" / "archive" / "examples" / "worked-reference"
PLACEHOLDER = "http://127.0.0.1:8765"


def main():
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(SRC / "app"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    failures = []
    try:
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "worked-reference"
            shutil.copytree(SRC, work)
            for flow in sorted((work / "flows").glob("*.json")):
                text = flow.read_text(encoding="utf-8")
                flow.write_text(text.replace(PLACEHOLDER, f"http://127.0.0.1:{port}"),
                                encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "ac-runner.py"), "run",
                 str(work / "spec"), "--json"],
                cwd=td, capture_output=True, text=True, timeout=300, check=False)
            if proc.returncode != 0:
                failures.append(f"ac-runner exit {proc.returncode}:\n"
                                f"{proc.stdout}\n{proc.stderr}")
            else:
                try:
                    payload = json.loads(proc.stdout)
                except json.JSONDecodeError as exc:
                    failures.append(f"ac-runner --json unparseable: {exc}\n{proc.stdout}")
                    payload = {}
                verdicts = {r["ac"]: r["verdict"] for r in payload.get("results", [])}
                if verdicts != {"AC-1": "PASS", "AC-2": "PASS", "AC-3": "PASS"}:
                    failures.append(f"verdicts wrong: {verdicts}")
                for r in payload.get("results", []):
                    ev = r.get("evidence") or ""
                    if not Path(ev, "index.json").is_file():
                        failures.append(f"{r['ac']} evidence missing index.json: {ev}")
    finally:
        server.shutdown()
        server.server_close()
    if failures:
        for f in failures:
            print(f"SMOKE FAIL: {f}", file=sys.stderr)
        return 1
    print("worked reference smoke ok (ac-runner: AC-1..AC-3 PASS with evidence)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
