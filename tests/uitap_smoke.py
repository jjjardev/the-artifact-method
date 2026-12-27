#!/usr/bin/env python3
"""Live-path uitap smoke fixture through a stateful fake adb (Tier 1).

Drives the real scripts/uitap.py against tests/fake_adb.py: dump parsing,
selector matching, IME-hide ordering, tap-centre math, %s text typing,
notifications census, flow receipts — every subprocess path, with zero
device and zero emulator cost. A --live mode is reserved for a physical
device/emulator run of the same flow (same assertions, real backend);
without it (the CI default) the fake backend is used.

Run: python3 tests/uitap_smoke.py [--live]
Exit: 0 = all assertions passed, 1 = failure (details on stderr).
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UITAP = ROOT / "scripts" / "uitap.py"
FAKE_ADB = ROOT / "tests" / "fake_adb.py"
LIVE = "--live" in sys.argv[1:]


def run_uitap(args, cwd, env):
    return subprocess.run([sys.executable, str(UITAP), *args],
                          cwd=cwd, env=env, capture_output=True, text=True,
                          timeout=180, check=False)


def main():
    failures = []
    flow = [
        {"cmd": "wait", "label": "Fixture Home"},
        {"cmd": "text", "into": "Title", "value": "Fern plant"},
        {"cmd": "wait", "label": "Fern plant"},
        {"cmd": "tap", "label": "Save", "expect": "Saved"},
        {"cmd": "wait-gone", "label": "Loading fixture"},
        {"cmd": "notifications", "package": "com.example.fixture"},
        {"cmd": "swipe", "direction": "up"},  # shared step key, aliased to coords
        {"cmd": "shell", "command": ["true"]},  # adb staging hook (D211)
        {"cmd": "wait", "label": "ATBOTTOM fixture"},
        {"cmd": "shot", "name": "smoke", "scale": 0.5},
    ]
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ)
        if not LIVE:
            FAKE_ADB.chmod(0o755)
            env["ADB"] = str(FAKE_ADB)
            state_dir = Path(td) / "fakeadb-state"
            env["FAKEADB_STATE_DIR"] = str(state_dir)
            env["FAKEADB_SCENARIO"] = str(
                ROOT / "tests" / "fixtures" / "uitap" / "scenario.json")
        ev_root = Path(td) / "evidence"
        env["UITAP_EVIDENCE_DIR"] = str(ev_root)

        # Pre-flow probes: notifications census starts at zero for the app.
        pre = run_uitap(["notifications", "--package", "com.example.fixture"], td, env)
        if pre.returncode != 0 or "total: 0" not in pre.stdout:
            failures.append(f"pre-flow notifications wrong (rc={pre.returncode}): "
                            f"{pre.stdout} {pre.stderr}")
        find = run_uitap(["find", "Save", "--exact", "--json"], td, env)
        if find.returncode != 0:
            failures.append(f"standalone find Save failed: {find.stdout} {find.stderr}")
        else:
            try:
                if json.loads(find.stdout).get("text") != "Save":
                    failures.append(f"find --json wrong node: {find.stdout}")
            except json.JSONDecodeError:
                failures.append(f"find --json unparseable: {find.stdout}")

        flow_path = Path(td) / "flow.json"
        flow_path.write_text(json.dumps(flow), encoding="utf-8")
        proc = run_uitap(["flow", str(flow_path)], td, env)
        if proc.returncode != 0:
            failures.append(f"flow exit {proc.returncode}:\n{proc.stdout}\n{proc.stderr}")
        else:
            roots = sorted(ev_root.glob("flow-*"))
            if not roots:
                failures.append("no flow evidence dir produced")
            else:
                root = roots[-1]
                try:
                    index = json.loads((root / "index.json").read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    failures.append(f"index.json unreadable: {exc}")
                    index = {}
                if index.get("passed") != len(flow) or index.get("failed") != 0:
                    failures.append(f"index verdict wrong: passed={index.get('passed')} "
                                    f"failed={index.get('failed')}")
                try:
                    notes = (root / "TEST_NOTES.md").read_text(encoding="utf-8")
                except OSError as exc:
                    failures.append(f"TEST_NOTES.md unreadable: {exc}")
                    notes = ""
                if f"passed {len(flow)}/{len(flow)} steps" not in notes:
                    failures.append("TEST_NOTES.md does not record the passing verdict")
                for n in range(1, len(flow) + 1):
                    try:
                        receipt = json.loads(
                            (root / f"step-{n:02d}" / "receipt.json").read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError) as exc:
                        failures.append(f"step {n} receipt unreadable: {exc}")
                        continue
                    if receipt.get("exit") != 0:
                        failures.append(f"step {n} receipt exit != 0: {receipt.get('exit')}")
                if not (ev_root / "latest-flow").is_symlink():
                    failures.append("latest-flow symlink missing")
        post = run_uitap(["notifications", "--package", "com.example.fixture"], td, env)
        if post.returncode != 0 or "total: 1" not in post.stdout:
            failures.append(f"post-flow notifications wrong (rc={post.returncode}): "
                            f"{post.stdout} {post.stderr}")

        if not LIVE:
            calls_path = Path(td) / "fakeadb-state" / "calls.jsonl"
            try:
                calls = [json.loads(x)["argv"] for x in
                         calls_path.read_text(encoding="utf-8").splitlines() if x.strip()]
            except (OSError, json.JSONDecodeError) as exc:
                failures.append(f"calls.jsonl unreadable: {exc}")
                calls = []
            taps = [c for c in calls if len(c) >= 5 and c[:3] == ["shell", "input", "tap"]]
            if not any(c[3:5] == ["300", "1100"] for c in taps):
                failures.append(f"Save tap never landed at bounds centre (300,1100): {taps}")
            key_idx = next((i for i, c in enumerate(calls)
                            if "keyevent" in c and "4" in c), None)
            tap_idx = next((i for i, c in enumerate(calls)
                            if len(c) >= 5 and c[:3] == ["shell", "input", "tap"]), None)
            if key_idx is None or tap_idx is None or key_idx > tap_idx:
                failures.append("IME-hide keyevent did not precede the first tap")
            text_calls = [" ".join(c) for c in calls if "input" in c and "text" in c]
            if not any("Fern%splant" in t for t in text_calls):
                failures.append(f"text typing never sent Fern%splant: {text_calls}")
        for label, proc2 in (("pre", pre), ("find", find), ("flow", proc), ("post", post)):
            print(proc2.stdout, end="")
            if proc2.stderr:
                print(proc2.stderr, end="", file=sys.stderr)
    if failures:
        for f in failures:
            print(f"SMOKE FAIL: {f}", file=sys.stderr)
        return 1
    mode = "live device" if LIVE else "fake adb"
    print(f"uitap smoke ok ({mode}: tap/text/swipe/notifications/flow receipts)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
