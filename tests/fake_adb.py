#!/usr/bin/env python3
"""Stateful fake adb for tests/uitap_smoke.py (Tier-1 Android fixture).

Speaks exactly the adb surface uitap.py uses (see the scenario table in
the road-android-ci plan): devices, shell rm/dump/cat, input
tap/swipe/text/keyevent, dumpsys input_method, wm size/density, getprop,
cmd notification list, exec-out screencap. State (current screen, typed
buffer, IME flag, saved flag) persists in $FAKEADB_STATE_DIR/state.json
across invocations; every call is appended to calls.jsonl there.
Unmodelled argv exits 1 loudly — never silently rc 0.

Scenario (screens, transitions, notifications) comes from the JSON file
in $FAKEADB_SCENARIO (default: fixtures/uitap/scenario.json beside this
file). Screen XML templates may contain __TYPED__ (XML-escaped typed
buffer is substituted on cat).
"""
import json
import os
import re
import struct
import sys
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCENARIO_PATH = Path(os.environ.get(
    "FAKEADB_SCENARIO", HERE / "fixtures" / "uitap" / "scenario.json"))
STATE_DIR = Path(os.environ.get("FAKEADB_STATE_DIR", HERE / ".fakeadb-state"))
SERIAL = "emulator-5554"


def load_scenario():
    return json.loads(SCENARIO_PATH.read_text(encoding="utf-8"))


def load_state(scenario):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    p = STATE_DIR / "state.json"
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"screen": scenario["initial"], "typed": "", "ime": True, "saved": False}


def save_state(state):
    (STATE_DIR / "state.json").write_text(json.dumps(state), encoding="utf-8")


def log_call(argv):
    with open(STATE_DIR / "calls.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"argv": argv}) + "\n")


def screen_xml(scenario, state):
    name = scenario["screens"][state["screen"]]["xml"]
    text = (SCENARIO_PATH.parent / name).read_text(encoding="utf-8")
    typed = state.get("typed", "")
    escaped = (typed.replace("&", "&amp;").replace("<", "&lt;")
               .replace(">", "&gt;").replace('"', "&quot;"))
    return text.replace("__TYPED__", escaped)


def hit_transition(scenario, state, x, y):
    """Return next screen name if the point hits a transition node."""
    try:
        root = ET.fromstring(screen_xml(scenario, state))
    except ET.ParseError:
        return None
    parent = {child: elem for elem in root.iter() for child in elem}
    bounds_re = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")

    def contains(elem):
        m = bounds_re.match(elem.attrib.get("bounds", ""))
        if not m:
            return False
        x1, y1, x2, y2 = (int(v) for v in m.groups())
        return x1 <= x <= x2 and y1 <= y <= y2

    screens = scenario["screens"]
    transitions = screens[state["screen"]].get("on_tap", {})
    for elem in root.iter():
        if elem.tag != "node" or not contains(elem):
            continue
        cur = elem
        while cur is not None and cur.tag == "node":
            rid = cur.attrib.get("resource-id", "")
            if rid in transitions:
                return transitions[rid]
            if cur.attrib.get("clickable") == "true" and rid not in transitions:
                break
            cur = parent.get(cur)
    return None


def make_png(width=8, height=8):
    """Minimal valid RGBA8 PNG (filter-0 rows), stdlib only."""
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    row = b"\x00" + b"\x40\x80\xc0\xff" * width
    idat = zlib.compress(row * height)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def main(argv):
    # Strip a leading -s <serial> (uitap's adb_cmd shape).
    if len(argv) >= 2 and argv[0] == "-s":
        argv = argv[2:]
    scenario = load_scenario()
    state = load_state(scenario)
    log_call(argv)
    out = sys.stdout

    def done(code=0, text=""):
        if text:
            out.write(text)
            if not text.endswith("\n"):
                out.write("\n")
        save_state(state)
        return code

    if argv == ["devices"]:
        # Real adb prints a header line first (uitap skips line 1).
        return done(0, f"List of devices attached\n{SERIAL}\tdevice")
    if len(argv) >= 2 and argv[0] == "exec-out" and argv[1] == "screencap":
        save_state(state)
        sys.stdout.buffer.write(make_png())
        return 0
    if not argv or argv[0] != "shell":
        print(f"fake-adb: unhandled {argv}", file=sys.stderr)
        return 1
    rest = argv[1:]

    if rest and "uiautomator dump" in rest[0]:
        # Folded single-shell form: "rm -f /sdcard/ui.xml; uiautomator dump ..."
        return done(0, "UI hierchary dumped to: /sdcard/ui.xml")
    if rest and rest[0] == "rm":
        return done(0)
    if rest and rest[0] == "uiautomator":
        return done(0, "UI hierchary dumped to: /sdcard/ui.xml")
    if rest and rest[0] == "cat":
        return done(0, screen_xml(scenario, state))
    if rest[:2] == ["dumpsys", "input_method"]:
        return done(0, f"mInputShown={'true' if state.get('ime') else 'false'}")
    if rest[:3] == ["input", "keyevent", "4"] or rest == ["input", "keyevent", "4"]:
        state["ime"] = False
        return done(0)
    if len(rest) >= 4 and rest[:2] == ["input", "tap"]:
        try:
            x, y = int(rest[2]), int(rest[3])
        except ValueError:
            print("fake-adb: bad tap coords", file=sys.stderr)
            return 1
        nxt = hit_transition(scenario, state, x, y)
        if nxt:
            state["screen"] = nxt
            if nxt == "saved":
                state["saved"] = True
        state["ime"] = False
        return done(0)
    if len(rest) >= 6 and rest[:2] == ["input", "swipe"]:
        try:
            _x1, y1, _x2, y2 = (int(rest[i]) for i in (2, 3, 4, 5))
        except ValueError:
            return 1
        if y2 < y1:  # finger up: reveal content below
            nxt = scenario["screens"][state["screen"]].get("on_swipe_up")
            if nxt:
                state["screen"] = nxt
        return done(0)
    if len(rest) >= 3 and rest[:2] == ["input", "text"]:
        chunk = " ".join(rest[2:])
        if len(chunk) >= 2 and chunk.startswith("'") and chunk.endswith("'"):
            chunk = chunk[1:-1]
        chunk = chunk.replace("'\\''", "'").replace("%s", " ")
        state["typed"] = state.get("typed", "") + chunk
        return done(0)
    if len(rest) >= 3 and rest[:2] == ["input", "keyevent"]:
        codes = rest[2:]
        for code in codes:
            if code == "67":  # DEL
                state["typed"] = state.get("typed", "")[:-1]
            elif code == "4":
                state["ime"] = False
        return done(0)
    if rest[:2] == ["wm", "size"]:
        w, h = scenario.get("size", [1080, 2400])
        return done(0, f"Physical size: {w}x{h}")
    if rest[:2] == ["wm", "density"]:
        return done(0, f"Physical density: {scenario.get('density', 420)}")
    if rest[:1] == ["getprop"]:
        props = {"ro.product.model": "FakePhone", "ro.build.version.release": "14",
                 "ro.build.version.sdk": "34"}
        return done(0, props.get(rest[1] if len(rest) > 1 else "", ""))
    if rest[:2] == ["cmd", "notification"]:
        lines = []
        others = scenario.get("notifications", {}).get("other", 1)
        for i in range(others):
            lines.append(
                f"NotificationRecord(0x{i + 1}: pkg=com.other.app userId=0 id={i} key=x)")
        if state.get("saved"):
            lines.append("NotificationRecord(0x9: pkg=com.example.fixture userId=0 id=42 key=y)")
        return done(0, "\n".join(lines))
    if rest[:2] == ["dumpsys", "notification"]:
        return done(0, "")
    print(f"fake-adb: unhandled shell {rest}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
