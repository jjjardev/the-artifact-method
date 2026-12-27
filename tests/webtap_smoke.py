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
<div style="height:3000px"></div><p>ATBOTTOM</p>
</body></html>"""

SEEN_POSTS = []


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
        elif self.path == "/setcookie":
            self._send(200, b"set", extra={"Set-Cookie": "smoke=abc123; Path=/"})
        elif self.path == "/whoami":
            self._send(200, ("COOKIE:" + (self.headers.get("Cookie") or "")).encode())
        else:
            self._send(404, b"nope")

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        SEEN_POSTS.append((self.path, dict(self.headers), body))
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
            {"cmd": "goto", "url": base + "/setcookie"},
            {"cmd": "http", "url": base + "/whoami", "expect_status": 200,
             "expect_body": "smoke=abc123"},
            {"cmd": "goto", "url": base + "/"},
            {"cmd": "scroll", "direction": "down", "pixels": 2000},
            {"cmd": "wait", "label": "ATBOTTOM"},
            {"cmd": "swipe", "direction": "up", "distance": 300},
            {"cmd": "assert", "label": "ATBOTTOM", "text_contains": "ATBOTTOM"},
        ]
        with tempfile.TemporaryDirectory() as td:
            flow_path = Path(td) / "flow.json"
            flow_path.write_text(json.dumps(flow), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(WEBTAP), "flow", str(flow_path)],
                cwd=td, capture_output=True, text=True, timeout=300, check=False)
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
                    if (receipt(11).get("http") or {}).get("status") != 302:
                        failures.append("step 11 http status was not recorded as 302")
                    _void_posts = [p for p in SEEN_POSTS if p[0] == "/void"]
                    if not any({k.lower(): v for k, v in p[1].items()}.get("x-trace") == "t1"
                               for p in _void_posts):
                        failures.append("server never saw x-trace header on /void POST")
                    if not any(p[2] == b"a=1&b=2" for p in _void_posts):
                        failures.append(f"server never saw form a=1&b=2 (got {[p[2] for p in _void_posts]})")
                    _evidence_text = ""
                    for _f in root.rglob("*"):
                        if _f.is_file() and _f.suffix in (".json", ".md"):
                            _evidence_text += _f.read_text(encoding="utf-8", errors="ignore")
                    if "tok123" in _evidence_text:
                        failures.append("csrf token leaked into evidence receipts/notes")
                    try:
                        index = json.loads((root / "index.json").read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError) as exc:
                        failures.append(f"index.json unreadable: {exc}")
                        index = {}
                    if index.get("passed") != len(flow) or index.get("failed") != 0:
                        failures.append(f"index.json verdict wrong: passed="
                                        f"{index.get('passed')} failed={index.get('failed')}")
                    try:
                        notes = (root / "TEST_NOTES.md").read_text(encoding="utf-8")
                    except OSError as exc:
                        failures.append(f"TEST_NOTES.md unreadable: {exc}")
                        notes = ""
                    if f"passed {len(flow)}/{len(flow)} steps" not in notes:
                        failures.append("TEST_NOTES.md does not record the passing verdict")
                    try:
                        last = json.loads(
                            (Path(td) / ".webtap" / "last.json").read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError) as exc:
                        failures.append(f"last.json unreadable: {exc}")
                        last = {}
                    # Later gotos overwrite last.json, so the hash-route proof
                    # is step 1's receipt (the goto step), not the final URL.
                    if "#/dashboard?tab=1" not in json.dumps(receipt(1)):
                        failures.append("hash route mangled in step 1 receipt")
                    if not last.get("url"):
                        failures.append(f"last.json has no url: {last}")
            # Contract: pooled-browser serve runs two sequential flows in one browser
            # with fresh contexts and no process-level state leak (D255/D264).
            serve_dir = Path(td) / "serve"
            serve_dir.mkdir()
            s1 = serve_dir / "s1.json"
            s2 = serve_dir / "s2.json"
            s1.write_text(json.dumps([
                {"cmd": "goto", "url": base + "/setcookie"},
                {"cmd": "wait", "label": "set"},
            ]), encoding="utf-8")
            s2.write_text(json.dumps([
                {"cmd": "goto", "url": base + "/"},
                {"cmd": "http", "url": base + "/whoami", "expect_status": 200,
                 "expect_body": "smoke=abc123"},
            ]), encoding="utf-8")
            reqs = "".join(json.dumps({"argv": ["flow", str(p)]}) + "\n"
                           for p in (s1, s2))
            sproc = subprocess.run(
                [sys.executable, str(WEBTAP), "serve"], cwd=serve_dir, input=reqs,
                capture_output=True, text=True, timeout=300, check=False)
            if sproc.returncode != 0:
                failures.append(f"serve exited {sproc.returncode}: {sproc.stderr}")
            else:
                try:
                    responses = [json.loads(ln) for ln in sproc.stdout.splitlines() if ln.strip()]
                except json.JSONDecodeError as exc:
                    responses = []
                    failures.append(f"serve stdout not JSON lines: {exc}\n{sproc.stdout[:300]}")
                if len(responses) != 2 or any(r.get("exit") != 0 for r in responses):
                    failures.append(f"serve responses wrong: {responses!r}")
                else:
                    import re as _re
                    evs = []
                    for r in responses:
                        m = _re.search(r"\|\s*evidence:\s*(\S+)", r.get("stdout", ""))
                        if m:
                            evs.append(m.group(1))
                    if len(evs) != 2 or evs[0] == evs[1] \
                            or not all((serve_dir / e).is_dir() for e in evs):
                        failures.append(f"serve evidence dirs not separate: {evs}")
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
    print("webtap smoke ok (dialog scoping, http 419/200/302, hash route, "
          "server-side form/header, cookie round-trip, token redaction in evidence)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
