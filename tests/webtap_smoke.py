#!/usr/bin/env python3
"""Live webtap smoke fixture (committed regression harness).

Spins a stdlib HTTP server on an ephemeral port and drives the real
webtap.py through a flow covering the paths unit selftests cannot:
per-step dialog accept scoping (a following confirm must dismiss),
prompt() submitted with its page default under dialog accept, raw
`http` CSRF-less POST -> 419 vs token-headered -> 200, unfollowed
redirects, and hash-route preservation in the session state.

Run:  python3 tests/webtap_smoke.py     (needs playwright + chromium)
Exit: 0 = all assertions passed, 1 = failure (details on stderr).
"""
import json
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEBTAP = ROOT / "scripts" / "webtap.py"

PAGE = b"""<!doctype html><html><body>
<h1>Payroll</h1>
<button onclick="if (confirm('Void this payslip?')) {
  fetch('/void', {method:'POST', headers:{'x-csrf-token':'tok123'}})
    .then(r => r.text())
    .then(t => document.body.insertAdjacentHTML('beforeend', '<p>' + t + '</p>'));
}">Void payslip</button>
<button onclick="if (confirm('Delete everything?')) {
  document.body.insertAdjacentHTML('beforeend', '<p>DELETED</p>');
} else {
  document.body.insertAdjacentHTML('beforeend', '<p>DISMISSED</p>');
}">Delete all</button>
<button onclick="const v = prompt('Enter name', 'bob');
  document.body.insertAdjacentHTML('beforeend', '<p>PROMPT:' + v + '</p>');">Prompt name</button>
</body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body=b"", ctype="text/plain", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE, "text/html")
        elif self.path == "/redir":
            self._send(302, b"", extra={"Location": "/target"})
        else:
            self._send(404, b"nope")

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        if self.path == "/void":
            if self.headers.get("x-csrf-token") == "tok123":
                self._send(200, b"VOIDED")
            else:
                self._send(419, b"PAGE EXPIRED")
        else:
            self._send(404, b"nope")


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    failures = []
    try:
        flow = [
            {"cmd": "goto", "url": base + "/#/dashboard?tab=1"},
            {"cmd": "wait", "label": "Void payslip"},
            {"cmd": "tap", "label": "Void payslip", "dialog": "accept"},
            {"cmd": "wait", "label": "VOIDED"},
            {"cmd": "tap", "label": "Delete all"},
            {"cmd": "wait", "label": "DISMISSED"},
            {"cmd": "tap", "label": "Prompt name", "dialog": "accept"},
            {"cmd": "wait", "label": "PROMPT:bob"},
            {"cmd": "http", "url": base + "/void", "method": "POST",
             "expect_status": 419},
            {"cmd": "http", "url": base + "/void", "method": "POST",
             "header": ["x-csrf-token: tok123", "x-trace: t1"],
             "form": ["a=1", "b=2"],
             "expect_status": 200, "expect_body": "VOIDED"},
            {"cmd": "http", "url": base + "/redir", "expect_status": 302},
            {"cmd": "swipe", "direction": "down", "distance": 300},
            {"cmd": "assert", "label": "Void payslip", "text_contains": "Void"},
        ]
        with tempfile.TemporaryDirectory() as td:
            flow_path = Path(td) / "flow.json"
            flow_path.write_text(json.dumps(flow), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(WEBTAP), "flow", str(flow_path)],
                cwd=td, capture_output=True, text=True, timeout=300)
            if proc.returncode != 0:
                failures.append(f"flow exit {proc.returncode}:\n"
                                f"{proc.stdout}\n{proc.stderr}")
            else:
                evidence = sorted((Path(td) / ".webtap" / "evidence").glob("flow-*"))
                if not evidence:
                    failures.append("no evidence dir produced")
                else:
                    root = evidence[-1]

                    def receipt(step):
                        try:
                            return json.loads(
                                (root / f"step-{step:02d}" / "receipt.json")
                                .read_text(encoding="utf-8"))
                        except (OSError, json.JSONDecodeError) as exc:
                            failures.append(f"step {step} receipt unreadable: {exc}")
                            return {}

                    if (receipt(3).get("dialog") or {}).get("action") != "accept":
                        failures.append("step 3 dialog was not accepted")
                    if (receipt(5).get("dialog") or {}).get("action") != "dismiss":
                        failures.append("step 5 dialog was not dismissed (scoping broken)")
                    prompt_dialog = receipt(7).get("dialog") or {}
                    if prompt_dialog.get("action") != "accept" \
                            or prompt_dialog.get("type") != "prompt":
                        failures.append("step 7 prompt was not accepted as prompt")
                    if receipt(10).get("dialog") is not None:
                        failures.append("step 10 receipt leaked a stale dialog record")
                    if (receipt(9).get("http") or {}).get("status") != 419:
                        failures.append("step 9 http status was not recorded as 419")
                    index = json.loads((root / "index.json").read_text(encoding="utf-8"))
                    if index.get("passed") != len(flow) or index.get("failed") != 0:
                        failures.append(f"index.json verdict wrong: passed="
                                        f"{index.get('passed')} failed={index.get('failed')}")
                    notes = (root / "TEST_NOTES.md").read_text(encoding="utf-8")
                    if "passed 13/13 steps" not in notes:
                        failures.append("TEST_NOTES.md does not record the passing verdict")
                    last = json.loads(
                        (Path(td) / ".webtap" / "last.json").read_text(encoding="utf-8"))
                    if "#/dashboard?tab=1" not in last.get("url", ""):
                        failures.append(f"hash route mangled in last.json: {last}")
            print(proc.stdout, end="")
            if proc.stderr:
                print(proc.stderr, end="", file=sys.stderr)
    finally:
        server.shutdown()
        server.server_close()
    if failures:
        for f in failures:
            print(f"SMOKE FAIL: {f}", file=sys.stderr)
        return 1
    print("webtap smoke ok (dialog scoping, http 419/200/302, hash route)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
