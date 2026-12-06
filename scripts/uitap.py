#!/usr/bin/env python3
"""uitap.py: adb UI driver for Android device testing (The Artifact Method).

Framework-agnostic. Reads the accessibility tree via `uiautomator dump` and
acts on it. Works with any app that exposes accessibility labels (Flutter,
Jetpack Compose, native Views, React Native); falls back to raw coordinates
for canvas-only apps. Single file. Only dependency: python3 and `adb`.

Selectors (used by find, tap, wait, wait-gone, scroll-to):
  <label>                substring match on text or content-desc (case-insensitive)
  --exact                whole match
  --regex                treat label or --id as a regular expression
  --case-sensitive       stop folding case
  --id <resource-id>     match by resource id instead of a label
  --package <pkg>        restrict to nodes from one package
  --nth N                pick the Nth match in document order (0-based)
  --topmost --bottommost --leftmost --rightmost   pick by position
  --timeout S            (wait, wait-gone) seconds, default 20
  --interval S           polling interval, default 1.0 (wait-stable: 1.0)

Commands:
  dump-labels [selector] [--json]        list matching nodes
  find <selector args>                   print first match, exit 1 on miss
  tap <selector args> | tap X Y | tap --xy X Y
      [--retry N] [--retry-delay S] [--dry-run]
      [--expect L [--expect-exact | --expect-regex]] [--expect-timeout S]
  wait <selector args>                   poll until a match exists
  wait-gone <selector args>              poll until no match exists
  wait-stable [--rounds N] [--save FILE] hash a normalized tree signature
  scroll-to <selector args> [--direction up|down|left|right] [--max N]
                                         [--no-hide-ime]
  text [--into LABEL] [--clear] [--no-settle] <value>  type into focus;
                                         --into taps first and waits briefly
                                         for the screen to settle (the first
                                         keystroke can be swallowed during a
                                         focus change; --no-settle skips it).
                                         %s is the space token; literal %s in
                                         input is typed by segmenting
  clear [--length N]                     clear the focused text field
  key <NAME|CODE>                        HOME, BACK, ENTER, TAB, ESCAPE,
                                         DEL, MOVE_END, DPAD_UP, ... or a number
  swipe up|down|left|right [--distance P] [--duration MS] [--no-hide-ime]
  swipe X1 Y1 X2 Y2 [--duration MS]
  shot <name>                            screenshot to <name>.png
  flow <file.json>                       run a step sequence on one device
  screen                                 physical size and density
  selftest                               internal checks, no device needed
  version                                print the tool version

Global options go before the command: -s SERIAL, --verbose, --log FILE,
--json (find and dump-labels).

Exit codes: 0 hit/success, 1 miss/timeout, 2 usage or device error.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections import namedtuple

VERSION = "0.3.0"
ADB = os.environ.get("ADB", "adb")
EVIDENCE_DIR = os.environ.get("UITAP_EVIDENCE_DIR", ".uitap/evidence")

# JSON key that maps to a subcommand's positional argument (the JSON field
# name, which is not always argparse's dest: tap's positional is `target`, but
# {"cmd": "tap", "label": "Save"} is the friendly form, as in webtap).
FLOW_POSITIONAL = {
    "dump-labels": "label",
    "find": "label",
    "tap": "label",
    "wait": "label",
    "wait-gone": "label",
    "scroll-to": "label",
    "text": "value",
    "key": "name",
    "swipe": "coords",
    "shot": "name",
}

Node = namedtuple(
    "Node", "text desc rid klass package clickable enabled focusable bounds"
)


class AdbError(Exception):
    pass


# Device-level failures that polling verbs must not swallow as "not yet".
# "bad regex" is a usage error, not a transient UI state, so it fails fast too.
FATAL_ADB_HINTS = ("offline", "not found", "unauthorized", "no devices", "bad regex")


class Logger:
    def __init__(self, path):
        self.path = path

    def write(self, line):
        if not self.path:
            return
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(f"{stamp} {line}\n")
        except OSError:
            pass


def resolve_serial(explicit):
    if explicit:
        return explicit
    env = os.environ.get("ANDROID_SERIAL")
    if env:
        return env
    try:
        cp = subprocess.run(
            [ADB, "devices"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError) as exc:
        raise AdbError(f"cannot run {ADB}: {exc}")
    serials = []
    for line in cp.stdout.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])
    if not serials:
        raise AdbError("no devices or emulators found; start one or connect a device")
    if len(serials) > 1:
        listing = ", ".join(serials)
        raise AdbError(f"multiple devices attached ({listing}); pick one with -s SERIAL")
    return None


def adb_cmd(serial):
    return [ADB] + (["-s", serial] if serial else [])


def adb(serial, argv, timeout=30, check=True):
    try:
        cp = subprocess.run(
            adb_cmd(serial) + argv,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        raise AdbError(f"adb {' '.join(argv)} timed out after {timeout}s")
    except FileNotFoundError:
        raise AdbError(f"adb not found (set the ADB env var if it is not on PATH)")
    if check and cp.returncode != 0:
        detail = (cp.stderr or cp.stdout or "").strip().splitlines()
        raise AdbError(detail[-1] if detail else f"adb {' '.join(argv)} failed")
    return cp


def dump(serial):
    """Return (ok, xml, reason). Never returns a stale tree."""
    adb(serial, ["shell", "rm", "-f", "/sdcard/ui.xml"], check=False)
    cp = adb(serial, ["shell", "uiautomator", "dump", "/sdcard/ui.xml"], check=False)
    out = (cp.stdout or "") + (cp.stderr or "")
    if "dumped to" not in out:
        first = out.strip().splitlines()
        reason = first[0] if first else "uiautomator dump failed"
        reason = reason.removeprefix("ERROR: ").strip()
        return False, "", reason
    cat = adb(serial, ["shell", "cat", "/sdcard/ui.xml"], check=False)
    xml = cat.stdout or ""
    if not xml.strip():
        return False, "", "dump produced no tree (device offline or screen locked?)"
    return True, xml, ""


def parse_tree(xml):
    """Parse uiautomator XML into (nodes, parent_map). Entity-safe via ET."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError as exc:
        raise AdbError(f"cannot parse UI tree: {exc}")
    parent = {}
    nodes = []
    for elem in root.iter():
        for child in elem:
            parent[child] = elem
        if elem.tag == "node":
            a = elem.attrib
            m = re.match(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]", a.get("bounds", ""))
            if not m:
                continue
            nodes.append(
                (
                    elem,
                    Node(
                        text=" ".join(a.get("text", "").split()),
                        desc=" ".join(a.get("content-desc", "").split()),
                        rid=a.get("resource-id", ""),
                        klass=a.get("class", ""),
                        package=a.get("package", ""),
                        clickable=a.get("clickable") == "true",
                        enabled=a.get("enabled") == "true",
                        focusable=a.get("focusable") == "true",
                        bounds=tuple(int(g) for g in m.groups()),
                    ),
                )
            )
    return nodes, parent


def node_json(n):
    x1, y1, x2, y2 = n.bounds
    return {
        "text": n.text,
        "desc": n.desc,
        "id": n.rid,
        "class": n.klass,
        "package": n.package,
        "clickable": n.clickable,
        "enabled": n.enabled,
        "focusable": n.focusable,
        "bounds": [x1, y1, x2, y2],
        "center": [(x1 + x2) // 2, (y1 + y2) // 2],
    }


def node_line(n):
    x1, y1, x2, y2 = n.bounds
    return (
        f"text={n.text!r} desc={n.desc!r} id={n.rid!r} class={n.klass!r} "
        f"bounds=[{x1},{y1},{x2},{y2}] clickable={int(n.clickable)} "
        f"enabled={int(n.enabled)} pkg={n.package!r}"
    )


class Selector:
    def __init__(self, args):
        self.label = getattr(args, "label", None)
        self.rid = getattr(args, "id", None)
        self.exact = getattr(args, "exact", False)
        self.regex = getattr(args, "regex", False)
        self.case_sensitive = getattr(args, "case_sensitive", False)
        self.package = getattr(args, "package", None)
        self.nth = getattr(args, "nth", None)
        self.topmost = getattr(args, "topmost", False)
        self.bottommost = getattr(args, "bottommost", False)
        self.leftmost = getattr(args, "leftmost", False)
        self.rightmost = getattr(args, "rightmost", False)

    def _label_hit(self, value):
        if not value:
            return False
        if self.regex:
            flags = 0 if self.case_sensitive else re.IGNORECASE
            try:
                return re.search(self.label, value, flags) is not None
            except re.error as exc:
                raise AdbError(f"bad regex: {exc}")
        if self.exact:
            return value == self.label if self.case_sensitive else value.lower() == self.label.lower()
        if self.case_sensitive:
            return self.label in value
        return self.label.lower() in value.lower()

    def _id_hit(self, value):
        if self.regex:
            flags = 0 if self.case_sensitive else re.IGNORECASE
            try:
                return re.search(self.rid, value, flags) is not None
            except re.error as exc:
                raise AdbError(f"bad regex: {exc}")
        return value == self.rid

    def match(self, n):
        if self.package and n.package != self.package:
            return False
        if self.rid is None and self.label is None:
            return True
        if self.rid is not None:
            return bool(n.rid) and self._id_hit(n.rid)
        return self._label_hit(n.text) or self._label_hit(n.desc)

    def describe(self):
        if self.rid is not None:
            kind = "id-regex" if self.regex else "id"
            return f"{kind} {self.rid!r}"
        kind = "regex" if self.regex else ("exact" if self.exact else "substring")
        return f"{kind} {self.label!r}"

    def apply_order(self, hits):
        if self.topmost:
            hits.sort(key=lambda p: (p[1].bounds[1], p[1].bounds[0]))
        elif self.bottommost:
            hits.sort(key=lambda p: (-p[1].bounds[3], p[1].bounds[0]))
        elif self.leftmost:
            hits.sort(key=lambda p: (p[1].bounds[0], p[1].bounds[1]))
        elif self.rightmost:
            hits.sort(key=lambda p: (-p[1].bounds[2], p[1].bounds[1]))
        return hits

    def apply(self, hits):
        hits = self.apply_order(hits)
        if self.nth is not None:
            hits = hits[self.nth:self.nth + 1] if 0 <= self.nth < len(hits) else []
        return hits


def selector_namespace(**overrides):
    ns = argparse.Namespace(
        label=None, id=None, exact=False, regex=False, case_sensitive=False,
        package=None, nth=None, topmost=False, bottommost=False, leftmost=False,
        rightmost=False,
    )
    for key, value in overrides.items():
        setattr(ns, key, value)
    return ns


def selector_env(serial, selector, verbose=False):
    ok, xml, reason = dump(serial)
    if not ok:
        raise AdbError(reason)
    nodes, parent = parse_tree(xml)
    hits = selector.apply(
        [(e, n) for e, n in nodes if selector.match(n)]
    )
    if verbose and not hits:
        print(f"no match for {selector.describe()}; {len(nodes)} nodes scanned", file=sys.stderr)
        shown = [n for _, n in nodes if n.text or n.desc or n.rid][:5]
        for n in shown:
            print(f"  candidate: {node_line(n)}", file=sys.stderr)
    return nodes, parent, hits


def clicked_elem(elem, parent, node):
    """Climb to the nearest clickable ancestor for a reliable tap target."""
    cur = elem
    for _ in range(6):
        if cur.attrib.get("clickable") == "true":
            break
        nxt = parent.get(cur)
        if nxt is None or nxt.tag != "node":
            break
        cur = nxt
    a = cur.attrib
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", a.get("bounds", ""))
    if not m:
        return node.bounds
    return tuple(int(g) for g in m.groups())


def tap_center(serial, bounds):
    x1, y1, x2, y2 = bounds
    adb(serial, ["shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2)])
    time.sleep(0.6)
    return (x1 + x2) // 2, (y1 + y2) // 2


def wait_match(serial, selector, timeout, interval, want_gone=False, verbose=False):
    """Return (ok, hit). ok is True when the condition held before timeout.

    Transient uiautomator failures (screen transitions, bridge restarts) are
    treated as "not yet", not as fatal, because polling commands exist exactly
    for unstable moments.
    """
    deadline = time.time() + timeout
    while True:
        try:
            _, _, hits = selector_env(serial, selector, verbose=verbose and not want_gone)
        except AdbError as exc:
            if any(hint in str(exc).lower() for hint in FATAL_ADB_HINTS):
                raise
            hits = []
        found = bool(hits)
        if found != want_gone:
            return True, (hits[0] if found else None)
        if time.time() >= deadline:
            return False, None
        time.sleep(interval)


def screen_size(serial):
    cp = adb(serial, ["shell", "wm", "size"])
    m = re.search(r"(\d+)x(\d+)", cp.stdout or "")
    if not m:
        raise AdbError("cannot read screen size")
    return int(m.group(1)), int(m.group(2))


def ime_shown(serial):
    cp = adb(serial, ["shell", "dumpsys", "input_method"], check=False, timeout=15)
    return "mInputShown=true" in (cp.stdout or "")


def gesture_points(w, h, direction, distance=None):
    """Pure swipe geometry, centered on screen; distance applies to both axes."""
    cx, cy = w // 2, h // 2
    if direction in ("up", "down"):
        d = int(distance) if distance else int(h * 0.45)
        if direction == "up":
            return cx, cy + d // 2, cx, cy - d // 2
        return cx, cy - d // 2, cx, cy + d // 2
    if direction in ("left", "right"):
        d = int(distance) if distance else int(w * 0.45)
        if direction == "left":
            return cx + d // 2, cy, cx - d // 2, cy
        return cx - d // 2, cy, cx + d // 2, cy
    raise AdbError(f"unknown swipe direction {direction!r}")


def gesture(serial, direction, distance=None, duration_ms=300, hide_ime=True):
    if hide_ime and ime_shown(serial):
        # A swipe over an open software keyboard glide-types (observed six
        # "to"s in one scroll session). Hide the IME first; a BACK press with a
        # visible keyboard only closes the keyboard. --no-hide-ime opts out for
        # apps where BACK has side effects.
        adb(serial, ["shell", "input", "keyevent", "4"], check=False)
        time.sleep(0.5)
    w, h = screen_size(serial)
    x1, y1, x2, y2 = gesture_points(w, h, direction, distance)
    adb(serial, ["shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms)])
    time.sleep(0.6)
    return x1, y1, x2, y2


KEYCODES = {
    "HOME": 3, "BACK": 4, "CALL": 5, "ENDCALL": 6,
    "DPAD_UP": 19, "DPAD_DOWN": 20, "DPAD_LEFT": 21, "DPAD_RIGHT": 22,
    "DPAD_CENTER": 23, "POWER": 26, "CAMERA": 27,
    "ENTER": 66, "DEL": 67, "BACKSPACE": 67,
    "TAB": 61, "SPACE": 62, "ESCAPE": 111,
    "MOVE_HOME": 122, "MOVE_END": 123,
    "APP_SWITCH": 187, "MENU": 82, "SEARCH": 84,
}

TEXT_ESCAPE_LIMIT = 80

SELFTEST_FIXTURE = """<?xml version='1.0' encoding='UTF-8'?>
<hierarchy rotation="0">
  <node index="0" text="Save &amp; Exit" resource-id="app:id/save" class="android.widget.Button"
        package="app.under.test" clickable="true" enabled="true" bounds="[10,20][210,100]"/>
  <node index="4" text="Line one&#10;Line two" resource-id="app:id/multi" class="android.widget.TextView"
        package="app.under.test" clickable="false" enabled="true" bounds="[10,800][410,900]"/>
  <node index="1" text="" resource-id="" class="android.view.ViewGroup"
        package="app.under.test" clickable="true" enabled="true" bounds="[10,200][510,300]">
    <node index="0" text="Row label" resource-id="app:id/rowtext" class="android.widget.TextView"
          package="app.under.test" clickable="false" enabled="true" bounds="[20,220][300,280]"/>
  </node>
  <node index="2" text="Done" resource-id="app:id/a" class="android.widget.Button"
        package="app.under.test" clickable="true" enabled="true" bounds="[10,400][210,460]"/>
  <node index="3" text="Done" resource-id="app:id/b" class="android.widget.Button"
        package="app.under.test" clickable="true" enabled="true" bounds="[10,600][210,660]"/>
</hierarchy>"""


def selftest():
    checks = 0

    def check(cond, label):
        nonlocal checks
        if not cond:
            raise AssertionError(f"selftest failed: {label}")
        checks += 1

    nodes, parent = parse_tree(SELFTEST_FIXTURE)
    check(len(nodes) == 6, "node count")
    save = [n for _, n in nodes if n.rid == "app:id/save"][0]
    check(save.text == "Save & Exit", "entity decoding (&amp;)")
    multi = [n for _, n in nodes if n.rid == "app:id/multi"][0]
    check(multi.text == "Line one Line two", "newline normalization")

    class A:
        pass

    def sel(**kw):
        a = A()
        defaults = dict(
            label=None, id=None, exact=False, regex=False, case_sensitive=False,
            package=None, nth=None, topmost=False, bottommost=False, leftmost=False,
            rightmost=False,
        )
        defaults.update(kw)
        for k, v in defaults.items():
            setattr(a, k, v)
        return Selector(a)

    hits = [n for _, n in nodes if sel(label="save & exit", exact=True, case_sensitive=False).match(n)]
    check(len(hits) == 1, "exact case-insensitive")
    hits = [n for _, n in nodes if sel(label="save & exit", exact=True, case_sensitive=True).match(n)]
    check(len(hits) == 0, "exact case-sensitive miss")
    hits = [n for _, n in nodes if sel(label=r"^done$", regex=True).match(n)]
    check(len(hits) == 2, "regex over text")
    hits = [n for _, n in nodes if sel(id="app:id/b").match(n)]
    check(len(hits) == 1, "id exact")
    hits = [n for _, n in nodes if sel(label="Row label").match(n)]
    check(len(hits) == 1, "substring on child text")
    _, _, hits = (nodes, parent, [p for p in nodes if sel(label="Row label").match(p[1])])
    target = clicked_elem(hits[0][0], parent, hits[0][1])
    check(target == (10, 200, 510, 300), "clickable ancestor climb")
    both = [p for p in nodes if sel(label="Done").match(p[1])]
    ordered = sel(label="Done", bottommost=True).apply_order(both)
    check(ordered[0][1].bounds[1] == 600, "bottommost ordering")
    ordered = sel(label="Done").apply_order(
        sel(label="Done", topmost=True).apply_order(both)
    )
    check(ordered[0][1].bounds[1] == 400, "topmost ordering")
    picked = sel(label="Done", nth=1).apply(both)
    check(len(picked) == 1 and picked[0][1].bounds[1] == 600, "nth picks the second match")
    picked = sel(label="Done", nth=0).apply(both)
    check(len(picked) == 1 and picked[0][1].bounds[1] == 400, "nth picks the first match")
    picked = sel(label="Done", nth=5).apply(both)
    check(picked == [], "nth out of range is a miss")
    picked = sel(label="Done", nth=1).apply_order([])
    check(picked == [], "ordering empty hit list")
    picked = sel(label="Done").apply(both)
    check(len(picked) == 2, "no nth keeps all matches")
    ns = selector_namespace()
    check(ns.label is None and ns.nth is None and ns.exact is False, "selector namespace defaults")
    check(selector_namespace(label="x").label == "x", "selector namespace overrides")

    up = gesture_points(1080, 2400, "up", 500)
    check(abs(up[1] - up[3]) == 500 and up[0] == up[2], "gesture up distance")
    down = gesture_points(1080, 2400, "down")
    check(down[3] > down[1], "gesture down direction")
    left = gesture_points(1080, 2400, "left", 500)
    check(left[0] - left[2] == 500 and left[1] == left[3], "gesture left distance")
    right = gesture_points(1080, 2400, "right")
    check(right[2] > right[0], "gesture right direction")

    check(_split_literal_percent_s("plain") == ["plain"], "percent-s split plain")
    check(_split_literal_percent_s("100%s off") == ["100", " off"], "percent-s split literal")
    check(_space_escape("a b") == "a%sb", "space escape")

    line = node_line(nodes[0][1])
    check("pkg=" in line and "enabled=" in line, "node_line fields")

    samples = [
        (["dump-labels"], "dump-labels"),
        (["find", "Save"], "find"),
        (["tap", "Save"], "tap"),
        (["tap", "--xy", "10", "20"], "tap"),
        (["wait", "X"], "wait"),
        (["wait-gone", "X"], "wait-gone"),
        (["wait-stable"], "wait-stable"),
        (["scroll-to", "X"], "scroll-to"),
        (["text", "hello"], "text"),
        (["text", "x", "--no-settle"], "text"),
        (["tap", "X", "--expect", "Y", "--expect-regex"], "tap"),
        (["clear"], "clear"),
        (["key", "BACK"], "key"),
        (["swipe", "up"], "swipe"),
        (["swipe", "1", "2", "3", "4"], "swipe"),
        (["shot", "x"], "shot"),
        (["flow", "x.json"], "flow"),
        (["screen"], "screen"),
        (["version"], "version"),
    ]
    for argv, expected in samples:
        parsed = build_parser().parse_args(argv)
        check(parsed.cmd == expected, f"parser smoke {argv[0]}")
    check(build_parser().parse_args(["-s", "abc", "find", "X"]).serial == "abc", "global before subcommand")
    check(build_parser().parse_args(["find", "X", "-s", "abc"]).serial == "abc", "global after subcommand")
    check(build_parser().parse_args(["find", "X", "--verbose"]).verbose is True, "verbose after subcommand")
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            build_parser().parse_args(["find", "X", "--exact", "--regex"])
            check(False, "exact plus regex rejected")
        except SystemExit as exc:
            check(exc.code == 2, "exact plus regex exit code")

    js = json.dumps([node_json(n) for _, n in nodes])
    check('"bounds": [10, 20, 210, 100]' in js.replace("\n", " "), "json serialization")

    # flow: step translation, path helpers, and file loading
    check(step_argv({"cmd": "tap", "label": "Save"}) == ["tap", "Save"], "flow tap argv")
    check(step_argv({"cmd": "tap", "xy": [540, 1200]}) == ["tap", "--xy", "540", "1200"],
          "flow xy argv")
    check(step_argv({"cmd": "tap", "label": "Save", "expect": "Saved", "expect_regex": True})
          == ["tap", "Save", "--expect", "Saved", "--expect-regex"], "flow expect argv")
    check(step_argv({"cmd": "text", "value": "Solo Leveling"}) == ["text", "Solo Leveling"],
          "flow text argv")
    check(step_argv({"cmd": "text", "into": "Title", "value": "Solo", "clear": True})
          == ["text", "--into", "Title", "Solo", "--clear"], "flow text into argv")
    check(step_argv({"cmd": "swipe", "coords": "up", "distance": 500})
          == ["swipe", "up", "--distance", "500"], "flow swipe argv")
    check(step_argv({"cmd": "wait", "label": "X", "timeout": None}) == ["wait", "X"],
          "flow omits null flags")
    check(step_argv({"cmd": "tap", "label": "X", "dry_run": False}) == ["tap", "X"],
          "flow omits false flags")
    parsed = build_parser().parse_args(step_argv({"cmd": "tap", "label": "Add Series"}))
    check(parsed.cmd == "tap" and parsed.target == ["Add Series"],
          "flow argv round-trips through parser")
    try:
        step_argv({"label": "no cmd"})
        check(False, "flow step needs cmd")
    except AdbError:
        check(True, "flow step needs cmd")
    check(step_path("step-01", "login") == os.path.join("step-01", "login"),
          "step_path joins")
    check(step_path("step-01", "../escape.png") == os.path.join("step-01", "escape.png"),
          "step_path flattens")
    with tempfile.TemporaryDirectory() as td:
        check(unique_dir(td, "flow-x") == "flow-x", "unique_dir first")
        os.makedirs(os.path.join(td, "flow-x"))
        check(unique_dir(td, "flow-x") == "flow-x-2", "unique_dir collision")
        good = os.path.join(td, "good.json")
        with open(good, "w", encoding="utf-8") as fh:
            fh.write('[{"cmd": "wait", "label": "X"}]')
        check(len(load_flow(good)) == 1, "load_flow ok")
        for bad_text in ("{}", "[]", "{bad json"):
            bad = os.path.join(td, "bad.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write(bad_text)
            try:
                load_flow(bad)
                check(False, f"load_flow rejects {bad_text!r}")
            except AdbError:
                check(True, f"load_flow rejects {bad_text!r}")
        try:
            load_flow(os.path.join(td, "missing.json"))
            check(False, "load_flow missing file")
        except AdbError:
            check(True, "load_flow missing file")
        root = os.path.join(td, "run")
        os.makedirs(root)
        write_flow_summary(
            root,
            [{"step": 1, "cmd": "wait", "argv": ["wait", "X"], "exit": 0,
              "duration_s": 0.1, "dir": "step-01"}],
            1, 0.1, "f.json", None,
        )
        with open(os.path.join(root, "index.json"), encoding="utf-8") as fh:
            payload = json.load(fh)
        check(payload["passed"] == 1 and payload["failed"] == 0, "flow summary pass")
        with open(os.path.join(root, "TEST_NOTES.md"), encoding="utf-8") as fh:
            notes = fh.read()
        check("passed 1/1 steps" in notes, "flow notes pass verdict")
    print(f"selftest ok ({checks} checks)")


def build_parser():
    p = argparse.ArgumentParser(
        prog="uitap.py",
        description=__doc__.splitlines()[0],
        epilog=(
            "examples:\n"
            "  uitap.py -s emulator-5554 dump-labels\n"
            "  uitap.py tap \"Continue\" --expect \"Enter your PIN\"\n"
            "  uitap.py text --into \"Title\" \"Solo Leveling\"\n"
            "  uitap.py key BACK\n"
            "  uitap.py scroll-to \"Series Two\" --max 4\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("-s", "--serial", default=None, help="device serial (adb -s)")
    p.add_argument("--verbose", action="store_true", help="explain misses and matches")
    p.add_argument("--log", default=None, metavar="FILE", help="append an audit line per run")
    sub = p.add_subparsers(dest="cmd", required=True)
    subs = []

    def new_sub(name, **kw):
        sp = sub.add_parser(name, **kw)
        subs.append(sp)
        return sp

    def add_globals(sp):
        # Mirrored on every subparser with SUPPRESS defaults so the global
        # options work on either side of the subcommand without clobbering
        # values already set before it.
        sp.add_argument("-s", "--serial", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        sp.add_argument("--verbose", action="store_true", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        sp.add_argument("--log", default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    def add_selector(sp, label=True):
        if label:
            sp.add_argument("label", nargs="?",
                            help="label substring (text or content-desc)")
        sp.add_argument("--id", default=None, help="match by resource id")
        mode = sp.add_mutually_exclusive_group()
        mode.add_argument("--exact", action="store_true", help="whole-label match")
        mode.add_argument("--regex", action="store_true",
                          help="treat label or --id as a regular expression")
        sp.add_argument("--case-sensitive", action="store_true",
                        help="stop folding case")
        sp.add_argument("--package", default=None,
                        help="restrict to nodes from one package")
        sp.add_argument("--nth", type=int, default=None,
                        help="pick the Nth match (0-based)")
        sp.add_argument("--topmost", action="store_true", help="pick highest")
        sp.add_argument("--bottommost", action="store_true", help="pick lowest")
        sp.add_argument("--leftmost", action="store_true", help="pick leftmost")
        sp.add_argument("--rightmost", action="store_true", help="pick rightmost")

    dl = new_sub("dump-labels", help="list matching nodes")
    add_selector(dl)
    dl.add_argument("--json", action="store_true")

    f = new_sub("find", help="print first match, exit 1 on miss")
    add_selector(f)
    f.add_argument("--json", action="store_true")

    t = new_sub("tap", help="tap a match, raw coordinates, or --xy")
    t.add_argument("target", nargs="*",
                   help="label words, or X Y coordinates")
    t.add_argument("--xy", nargs=2, type=int, metavar=("X", "Y"),
                   help="tap raw coordinates without a label check")
    add_selector(t, label=False)
    t.add_argument("--retry", type=int, default=1, help="attempts, default 1")
    t.add_argument("--retry-delay", type=float, default=0.4,
                   help="seconds between attempts")
    t.add_argument("--dry-run", action="store_true",
                   help="resolve but do not tap")
    t.add_argument("--expect", default=None,
                   help="verify this label appears after tapping")
    e_mode = t.add_mutually_exclusive_group()
    e_mode.add_argument("--expect-exact", action="store_true",
                        help="match the expected label exactly")
    e_mode.add_argument("--expect-regex", action="store_true",
                        help="treat the expected label as a regex")
    t.add_argument("--expect-timeout", type=float, default=5,
                   help="seconds to wait for --expect")

    w = new_sub("wait", help="poll until a match exists")
    add_selector(w)
    w.add_argument("--timeout", type=float, default=20)
    w.add_argument("--interval", type=float, default=1.0)

    wg = new_sub("wait-gone", help="poll until no match exists")
    add_selector(wg)
    wg.add_argument("--timeout", type=float, default=20)
    wg.add_argument("--interval", type=float, default=1.0)

    ws = new_sub("wait-stable", help="wait until the normalized tree stops changing")
    ws.add_argument("--rounds", type=int, default=3)
    ws.add_argument("--interval", type=float, default=1.0)
    ws.add_argument("--timeout", type=float, default=30)
    ws.add_argument("--save", default=None, metavar="FILE")

    st = new_sub("scroll-to", help="swipe until a match appears")
    add_selector(st)
    st.add_argument("--direction", choices=["up", "down", "left", "right"], default="up")
    st.add_argument("--max", type=int, default=6, dest="max_swipes")
    st.add_argument("--interval", type=float, default=0.8)
    st.add_argument("--no-hide-ime", action="store_true")

    tx = new_sub("text", help="type into the focused field")
    tx.add_argument("value", nargs="+")
    tx.add_argument("--into", default=None, metavar="LABEL")
    tx.add_argument("--clear", action="store_true")
    tx.add_argument("--no-settle", action="store_true",
                    help="skip the post-tap settle wait with --into")

    cl = new_sub("clear", help="clear the focused text field")
    cl.add_argument("--length", type=int, default=TEXT_ESCAPE_LIMIT)

    k = new_sub("key", help="send a key event")
    k.add_argument("name")

    sw = new_sub("swipe", help="gesture, by direction or coordinates")
    sw.add_argument("coords", nargs="+")
    sw.add_argument("--distance", type=int, default=None)
    sw.add_argument("--duration", type=int, default=300)
    sw.add_argument("--no-hide-ime", action="store_true",
                    help="do not send BACK to hide the keyboard before swiping")

    sh = new_sub("shot", help="screenshot to <name>.png")
    sh.add_argument("name")

    fl = new_sub(
        "flow", help="run a step sequence on one device",
        description="Run a JSON step list against one device, writing "
                    "per-step evidence and a verdict.",
        epilog=(
            "step schema: each step is an object with \"cmd\" plus the same\n"
            "keys as the CLI, e.g. {\"cmd\": \"tap\", \"label\": \"Save\"}.\n"
            "Positional values use their CLI name (label, value, name, coords).\n"
            "Raw taps use \"xy\": {\"cmd\": \"tap\", \"xy\": [540, 1200]}.\n\n"
            "example:\n"
            "  [{\"cmd\": \"wait\", \"label\": \"Library\"},\n"
            "   {\"cmd\": \"tap\", \"label\": \"Add Series\"},\n"
            "   {\"cmd\": \"text\", \"into\": \"Title\", \"value\": \"Solo\"},\n"
            "   {\"cmd\": \"key\", \"name\": \"BACK\"},\n"
            "   {\"cmd\": \"shot\", \"name\": \"01-library\"}]\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    fl.add_argument("file", help="JSON file with a list of steps")

    new_sub("screen", help="physical size and density")
    new_sub("selftest", help="internal checks, no device needed")
    new_sub("version", help="print the tool version")
    for sp in subs:
        add_globals(sp)
    return p


def cmd_dump_labels(args, serial, log):
    _, _, hits = selector_env(serial, Selector(args), verbose=args.verbose)
    only_labeled = args.label is None and args.id is None and args.package is None
    if only_labeled:
        hits = [(e, n) for e, n in hits if n.text or n.desc or n.rid]
    if args.json:
        print(json.dumps([node_json(n) for _, n in hits]))
    else:
        for _, n in hits:
            print(node_line(n))
    log.write(f"dump-labels -> {len(hits)} nodes")
    return 0


def cmd_find(args, serial, log):
    _, _, hits = selector_env(serial, Selector(args), verbose=args.verbose)
    if not hits:
        print(f"MISS: no node matching {Selector(args).describe()}", file=sys.stderr)
        log.write("find -> miss")
        return 1
    _, n = hits[0]
    if args.verbose:
        print(f"matched on {'id' if args.id else 'text/desc'}", file=sys.stderr)
    if args.json:
        print(json.dumps(node_json(n)))
    else:
        print(node_line(n))
    log.write("find -> hit")
    return 0


def cmd_tap(args, serial, log):
    if args.xy:
        x, y = args.xy
        if args.dry_run:
            print(f"would tap raw ({x},{y})")
            return 0
        tap_center(serial, (x, y, x, y))
        print(f"tapped raw ({x},{y})")
        log.write(f"tap xy ({x},{y})")
        return 0
    target = args.target
    if len(target) == 2 and all(t.lstrip("-").isdigit() for t in target):
        joined = " ".join(target)
        _, _, label_hits = selector_env(serial, Selector(selector_namespace(label=joined)))
        if label_hits:
            print(
                f"warning: coordinates {joined!r} also match a visible label; "
                f"tapping the coordinates. Use --xy to skip this check.",
                file=sys.stderr,
            )
        x, y = int(target[0]), int(target[1])
        if args.dry_run:
            print(f"would tap raw ({x},{y})")
            return 0
        tap_center(serial, (x, y, x, y))
        print(f"tapped raw ({x},{y})")
        log.write(f"tap xy ({x},{y})")
        return 0
    if target:
        args.label = " ".join(target)
    sel = Selector(args)
    if sel.label is None and sel.rid is None:
        print("tap needs a label, X Y, or --xy X Y", file=sys.stderr)
        return 2
    last_reason = ""
    for attempt in range(1, max(1, args.retry) + 1):
        _, parent, hits = selector_env(serial, sel, verbose=args.verbose)
        if hits:
            elem, n = hits[0]
            bounds = clicked_elem(elem, parent, n)
            x, y = (bounds[0] + bounds[2]) // 2, (bounds[1] + bounds[3]) // 2
            if args.dry_run:
                print(f"would tap {node_line(n)} at ({x},{y})")
                return 0
            tap_center(serial, bounds)
            print(f"tapped {sel.describe()} at ({x},{y})")
            log.write(f"tap {sel.describe()} -> ({x},{y}) attempt {attempt}")
            if args.expect:
                esc = selector_namespace(
                    label=args.expect,
                    exact=args.expect_exact,
                    regex=args.expect_regex,
                    case_sensitive=args.case_sensitive,
                )
                ok, _ = wait_match(serial, Selector(esc), args.expect_timeout, 0.5)
                if ok:
                    print(f"expect ok: {args.expect!r} visible")
                    log.write(f"expect {args.expect!r} -> ok")
                    return 0
                print(f"EXPECT FAILED: {args.expect!r} not visible after {args.expect_timeout}s", file=sys.stderr)
                log.write(f"expect {args.expect!r} -> failed")
                return 1
            return 0
        last_reason = f"no node matching {sel.describe()}"
        if attempt < args.retry:
            time.sleep(args.retry_delay)
    print(f"MISS: {last_reason}", file=sys.stderr)
    log.write(f"tap {sel.describe()} -> miss")
    return 1


def cmd_wait(args, serial, log, want_gone=False):
    ok, hit = wait_match(
        serial, Selector(args), args.timeout, args.interval,
        want_gone=want_gone, verbose=args.verbose,
    )
    verb = "wait-gone" if want_gone else "wait"
    if not ok:
        want = "disappear" if want_gone else "appear"
        print(f"TIMEOUT: {Selector(args).describe()} did not {want} within {args.timeout}s", file=sys.stderr)
        log.write(f"{verb} -> timeout")
        return 1
    if want_gone:
        print(f"{verb} ok: {Selector(args).describe()} no longer present")
    else:
        print(f"{verb} ok: {node_line(hit[1])}")
    log.write(f"{verb} -> ok")
    return 0


def wait_stable(serial, rounds=3, interval=1.0, timeout_s=30, verbose=True):
    """Return the final tree XML once the normalized signature stops changing."""
    deadline = time.time() + timeout_s
    last_hash = None
    stable = 0
    final_xml = None
    last_reason = ""
    while time.time() < deadline:
        ok, xml, reason = dump(serial)
        if not ok:
            last_reason = reason
            stable = 0
            last_hash = None
            time.sleep(interval)
            continue
        nodes, _ = parse_tree(xml)
        signature = "\n".join(
            f"{n.klass}|{n.rid}|{n.text}|{n.desc}|{n.bounds}" for _, n in nodes
        )
        h = hashlib.sha1(signature.encode("utf-8", "ignore")).hexdigest()
        final_xml = xml
        if h == last_hash:
            stable += 1
        else:
            stable = 1
            last_hash = h
        if stable >= rounds:
            if verbose:
                print(f"stable after {stable} identical dumps")
            return final_xml
        time.sleep(interval)
    if verbose:
        detail = f" (last error while probing: {last_reason})" if last_reason else ""
        print(f"TIMEOUT: UI never stabilized within {timeout_s}s{detail}", file=sys.stderr)
    return None


def cmd_wait_stable(args, serial, log):
    xml = wait_stable(
        serial, rounds=args.rounds, interval=args.interval, timeout_s=args.timeout,
    )
    if xml is None:
        log.write("wait-stable -> timeout")
        return 1
    if args.save:
        with open(args.save, "w", encoding="utf-8") as fh:
            fh.write(xml)
        print(f"tree saved to {args.save}")
    log.write("wait-stable -> ok")
    return 0


def cmd_scroll_to(args, serial, log):
    sel = Selector(args)
    for swipe in range(args.max_swipes + 1):
        _, _, hits = selector_env(serial, sel, verbose=args.verbose)
        if hits:
            print(f"found after {swipe} swipe(s): {node_line(hits[0][1])}")
            log.write(f"scroll-to {sel.describe()} -> hit after {swipe} swipes")
            return 0
        if swipe == args.max_swipes:
            break
        gesture(serial, args.direction, duration_ms=300,
                hide_ime=not args.no_hide_ime)
        time.sleep(args.interval)
    print(f"MISS: {sel.describe()} not found after {args.max_swipes} swipe(s)", file=sys.stderr)
    log.write(f"scroll-to {sel.describe()} -> miss")
    return 1


def do_clear(serial, length):
    adb(serial, ["shell", "input", "keyevent", "123"])
    remaining = max(1, length)
    while remaining > 0:
        chunk = min(20, remaining)
        adb(serial, ["shell", "input", "keyevent"] + ["67"] * chunk)
        remaining -= chunk
    time.sleep(0.4)


def _space_escape(value):
    return value.replace(" ", "%s")


def _split_literal_percent_s(value):
    return value.split("%s")


def _type_chunk(serial, chunk):
    if not chunk:
        return
    escaped = _space_escape(chunk)
    quoted = "'" + escaped.replace("'", "'\\''") + "'"
    adb(serial, ["shell", "input", "text", quoted])


def send_text(serial, value):
    if any(ord(ch) > 127 for ch in value):
        print(
            "ERROR: adb input text cannot type non-ASCII characters; "
            "install ADBKeyboard for unicode input",
            file=sys.stderr,
        )
        return False
    parts = _split_literal_percent_s(value)
    for index, part in enumerate(parts):
        _type_chunk(serial, part)
        if index < len(parts) - 1:
            adb(serial, ["shell", "input", "text", "%"])
            adb(serial, ["shell", "input", "text", "s"])
    time.sleep(0.6)
    print(f"typed {value!r}")
    return True


def cmd_text(args, serial, log):
    value = " ".join(args.value)
    if args.into:
        esc = selector_namespace(label=args.into)
        _, parent, hits = selector_env(serial, Selector(esc))
        if not hits:
            print(f"MISS: no node matching --into {args.into!r}", file=sys.stderr)
            log.write("text --into -> miss")
            return 1
        field = next(
            (h for h in hits if "EditText" in h[1].klass or "TextField" in h[1].klass),
            hits[0],
        )
        tap_center(serial, clicked_elem(field[0], parent, field[1]))
        if not args.no_settle:
            wait_stable(serial, rounds=2, interval=0.25, timeout_s=3, verbose=False)
    if args.clear:
        do_clear(serial, TEXT_ESCAPE_LIMIT)
    if not send_text(serial, value):
        return 2
    log.write(f"text {value!r} -> typed")
    return 0


def cmd_clear(args, serial, log):
    do_clear(serial, args.length)
    print(f"cleared focused field (up to {args.length} chars)")
    log.write("clear -> ok")
    return 0


def cmd_key(args, serial, log):
    name = args.name.upper()
    code = KEYCODES.get(name)
    if code is None:
        if name.lstrip("-").isdigit():
            code = int(name)
        else:
            print(
                f"unknown key {args.name!r}; known: {', '.join(sorted(KEYCODES))} or a numeric code",
                file=sys.stderr,
            )
            return 2
    adb(serial, ["shell", "input", "keyevent", str(code)])
    time.sleep(0.4)
    print(f"key {name}")
    log.write(f"key {name}")
    return 0


def cmd_swipe(args, serial, log):
    coords = args.coords
    if len(coords) == 1 and coords[0] in ("up", "down", "left", "right"):
        x1, y1, x2, y2 = gesture(
            serial, coords[0], args.distance, args.duration,
            hide_ime=not args.no_hide_ime,
        )
    elif len(coords) == 4 and all(c.lstrip("-").isdigit() for c in coords):
        x1, y1, x2, y2 = (int(c) for c in coords)
        adb(serial, ["shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(args.duration)])
        time.sleep(0.6)
    else:
        print("swipe takes up|down|left|right or X1 Y1 X2 Y2", file=sys.stderr)
        return 2
    print(f"swiped ({x1},{y1}) -> ({x2},{y2})")
    log.write(f"swipe ({x1},{y1})->({x2},{y2})")
    return 0


def screencap(serial, name):
    """Capture the screen to <name>.png, creating parent dirs. Returns the path."""
    path = name if name.lower().endswith(".png") else name + ".png"
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        cp = subprocess.run(
            adb_cmd(serial) + ["exec-out", "screencap", "-p"],
            stdout=fh,
            stderr=subprocess.PIPE,
            timeout=60,
        )
    if cp.returncode != 0:
        raise AdbError("screencap failed")
    return path


def cmd_shot(args, serial, log):
    path = screencap(serial, args.name)
    print(f"saved {path}")
    log.write(f"shot {path}")
    return 0


def cmd_screen(args, serial, log):
    w, h = screen_size(serial)
    cp = adb(serial, ["shell", "wm", "density"], check=False)
    density = (cp.stdout or "").strip().splitlines()[-1:] or [""]
    print(f"size {w}x{h} | {density[0]}")
    log.write(f"screen {w}x{h}")
    return 0


def load_flow(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except OSError as exc:
        raise AdbError(f"cannot read flow {path!r}: {exc}")
    except json.JSONDecodeError as exc:
        raise AdbError(f"flow {path!r} is not valid JSON: {exc}")
    if not isinstance(data, list) or not data:
        raise AdbError(f"flow {path!r} must be a non-empty JSON array of steps")
    return data


def step_argv(step):
    """Translate one flow step object into uitap argv."""
    if not isinstance(step, dict) or "cmd" not in step:
        raise AdbError(f"flow step must be an object with 'cmd': {step!r}")
    cmd = str(step["cmd"])
    argv = [cmd]
    positional = FLOW_POSITIONAL.get(cmd)
    for key, value in step.items():
        if key == "cmd":
            continue
        if key == positional:
            if isinstance(value, list):
                argv.extend(str(v) for v in value)
            else:
                argv.append(str(value))
            continue
        flag = "--" + key.replace("_", "-")
        if isinstance(value, bool):
            if value:
                argv.append(flag)
        elif value is None:
            continue
        elif isinstance(value, list):
            argv.append(flag)
            argv.extend(str(v) for v in value)
        else:
            argv.extend([flag, str(value)])
    return argv


def unique_dir(root, stem):
    candidate = stem
    count = 2
    while os.path.isdir(os.path.join(root, candidate)):
        candidate = f"{stem}-{count}"
        count += 1
    return candidate


def step_path(step_dir, name):
    """Keep a step-produced file inside its numbered step directory."""
    return os.path.join(step_dir, os.path.basename(name))


def _failed_entry(number, argv):
    return {"step": number, "cmd": argv[0] if argv else "?", "argv": argv,
            "exit": 2, "duration_s": 0.0, "dir": f"step-{number:02d}"}


def write_flow_summary(root, index, steps_total, duration, flow_path, serial):
    payload = {
        "flow": flow_path,
        "serial": serial or "default",
        "steps_total": steps_total,
        "steps_run": len(index),
        "passed": sum(1 for e in index if e["exit"] == 0),
        "failed": sum(1 for e in index if e["exit"] != 0),
        "duration_s": round(duration, 2),
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "steps": index,
    }
    with open(os.path.join(root, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    if payload["failed"]:
        verdict = (f"FAILED at step {index[-1]['step']} of {steps_total} "
                   f"({payload['passed']}/{payload['steps_run']} run steps passed)")
    else:
        verdict = f"passed {payload['passed']}/{steps_total} steps"
    lines = [
        "# Android acceptance notes",
        "",
        f"Flow: `{flow_path}`",
        f"Device: `{serial or 'default'}`",
        f"Verdict: {verdict} | {payload['duration_s']}s | {payload['ts']}",
        "",
        "Harness artifacts: none recorded (adb + uiautomator).",
        "",
        "| # | Command | Exit | Duration (s) | Evidence |",
        "|---|---|---|---|---|",
    ]
    for entry in index:
        command = " ".join(entry.get("argv") or [entry["cmd"]])
        lines.append(
            f"| {entry['step']} | `{command}` | {entry['exit']} "
            f"| {entry['duration_s']} | {entry['dir']}/ |"
        )
    lines.append("")
    with open(os.path.join(root, "TEST_NOTES.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def cmd_flow(args, serial, log):
    steps = load_flow(args.file)
    parser = build_parser()
    root = os.path.join(
        EVIDENCE_DIR,
        unique_dir(EVIDENCE_DIR, time.strftime("flow-%Y%m%d-%H%M%S")),
    )
    index = []
    rc_total = 0
    started = time.time()
    for number, step in enumerate(steps, 1):
        step_dir = os.path.join(root, f"step-{number:02d}")
        argv = []
        try:
            argv = step_argv(step)
            step_args = parser.parse_args(argv)
        except AdbError as exc:
            print(f"ERROR: step {number}: {exc}", file=sys.stderr)
            rc_total = 2
            index.append(_failed_entry(number, argv))
            break
        except SystemExit:
            print(f"ERROR: step {number}: invalid step {step!r}", file=sys.stderr)
            rc_total = 2
            index.append(_failed_entry(number, argv))
            break
        if step_args.cmd == "flow":
            print(f"ERROR: step {number}: nested flow is not supported", file=sys.stderr)
            rc_total = 2
            index.append(_failed_entry(number, argv))
            break
        # Flow-level globals win over anything a step tries to set.
        step_args.verbose = args.verbose
        step_args.log = args.log
        if step_args.cmd == "shot":
            os.makedirs(step_dir, exist_ok=True)
            step_args.name = step_path(step_dir, step_args.name)
        elif step_args.cmd == "wait-stable" and getattr(step_args, "save", None):
            os.makedirs(step_dir, exist_ok=True)
            step_args.save = step_path(step_dir, step_args.save)
        step_start = time.time()
        rc = run_command(step_args, serial, log)
        duration = time.time() - step_start
        try:
            os.makedirs(step_dir, exist_ok=True)
            if step_args.cmd != "shot":
                try:
                    screencap(serial, os.path.join(step_dir, "screenshot"))
                except AdbError:
                    pass
            receipt = {
                "step": number,
                "cmd": step_args.cmd,
                "argv": argv,
                "exit": rc,
                "duration_s": round(duration, 2),
                "serial": serial or "default",
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                "evidence": sorted(
                    f for f in os.listdir(step_dir) if f != "receipt.json"
                ),
            }
            with open(os.path.join(step_dir, "receipt.json"), "w", encoding="utf-8") as fh:
                json.dump(receipt, fh, ensure_ascii=False, indent=2)
        except OSError as exc:
            print(f"warning: step evidence failed: {exc}", file=sys.stderr)
        index.append({
            "step": number, "cmd": step_args.cmd, "argv": argv,
            "exit": rc, "duration_s": round(duration, 2),
            "dir": f"step-{number:02d}",
        })
        if rc != 0:
            rc_total = rc
            break
    try:
        write_flow_summary(root, index, len(steps),
                           time.time() - started, args.file, serial)
    except OSError as exc:
        print(f"warning: flow summary failed: {exc}", file=sys.stderr)
    passed = sum(1 for e in index if e["exit"] == 0)
    if rc_total == 0:
        verdict = f"flow passed: {passed}/{len(steps)} steps"
    else:
        failed_at = index[-1]["step"] if index else 0
        verdict = (f"flow FAILED at step {failed_at} of {len(steps)} "
                   f"({passed}/{len(index)} run steps passed)")
    print(f"{verdict} | evidence: {root}")
    log.write(verdict)
    return rc_total


DISPATCH = {
    "dump-labels": cmd_dump_labels,
    "find": cmd_find,
    "tap": cmd_tap,
    "wait": lambda a, s, l: cmd_wait(a, s, l, want_gone=False),
    "wait-gone": lambda a, s, l: cmd_wait(a, s, l, want_gone=True),
    "wait-stable": cmd_wait_stable,
    "scroll-to": cmd_scroll_to,
    "text": cmd_text,
    "clear": cmd_clear,
    "key": cmd_key,
    "swipe": cmd_swipe,
    "shot": cmd_shot,
    "screen": cmd_screen,
    "flow": cmd_flow,
}


def run_command(args, serial, log):
    if args.cmd == "version":
        print(VERSION)
        return 0
    if args.cmd == "selftest":
        selftest()
        return 0
    fn = DISPATCH.get(args.cmd)
    if fn is None:
        print(f"ERROR: unknown command {args.cmd!r}", file=sys.stderr)
        return 2
    try:
        return fn(args, serial, log)
    except AdbError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        log.write(f"error: {exc}")
        return 2


def main():
    args = build_parser().parse_args()
    log = Logger(args.log)
    if args.cmd == "selftest":
        selftest()
        log.write("selftest -> ok")
        return 0
    if args.cmd == "version":
        print(VERSION)
        return 0
    try:
        serial = resolve_serial(args.serial)
    except AdbError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        log.write(f"error: {exc}")
        return 2
    rc = run_command(args, serial, log)
    log.write(f"exit {rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
