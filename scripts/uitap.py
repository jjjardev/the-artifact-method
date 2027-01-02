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
  Flutter note: semantics labels often carry suffixes ("Downloads" is
  "Downloads Tab 2 of 4") — prefer substring or --regex over --exact there;
  find/tap misses print similar labels as a hint.

Commands:
  dump-labels [selector] [--json]        list matching nodes
  find <selector args>                   print first match, exit 1 on miss
  tap <selector args> | tap X Y | tap --xy X Y
      [--retry N] [--retry-delay S] [--dry-run] [--strict] [--no-hide-ime]
      [--expect L [--expect-exact | --expect-regex]] [--expect-timeout S]
                                         (hides the soft keyboard first,
                                          like swipe; --strict misses when
                                          the selector matches >1 node)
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
  shot <name> [--scale 0..1]             screenshot to <name>.png
  notifications [--package PKG] [--list] count/list notifications by app
  flow <file.json>                       run a step sequence on one device
  shell <command...>                     run adb shell command (corpus staging)
  serve                                  persistent JSON-lines command loop
  screen                                 physical size and density
  selftest                               internal checks, no device needed
  version                                print the tool version

Global options (-s SERIAL, --verbose, --log FILE) may go before or after
the command; --json exists only on find and dump-labels (after the verb).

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
import urllib.parse
import xml.etree.ElementTree as ET
from collections import namedtuple

VERSION = "1.0.0-rc.1"
FLOW_INDEX_KEYS = ("passed", "failed", "steps_total", "steps")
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
    "shell": "command",
}

Node = namedtuple(
    "Node", "text desc rid klass package clickable enabled focusable focused bounds"
)

_BOUNDS_RE = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")
_SCREEN_SIZE_CACHE = {}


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
                fh.write(f"{stamp} {redact_text(line)}\n")
        except OSError:
            pass


def _private_open(path):
    """Open a receipt/notes/index file owner-only (0600), failing closed.

    Receipts are release-gating evidence and can carry sensitive context
    (SECURITY.md); screenshots keep default perms (disclosed). A file that
    cannot be restricted to 0600 is never written with default perms.
    Existing files are chmodded too, since O_CREAT alone does not tighten
    a pre-existing file's mode (S7/D160)."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.chmod(path, 0o600)
    except OSError:
        os.close(fd)
        raise
    return os.fdopen(fd, "w", encoding="utf-8")


SENSITIVE_KEY_RE = re.compile(
    r"(token|secret|password|passwd|pwd|passphrase|passcode|api[-_]?key|"
    r"access[-_]?key|private[-_]?key|auth|sessionid|session|sid|jwt|bearer|"
    r"credential|cookie|signature|hmac|csrf|xsrf|code|(?<![a-z])pin(?![a-z])|(?<![a-z])otp(?![a-z]))",
    re.IGNORECASE,
)

# Long flags known to the two drivers. redact_argv canonicalises argparse
# abbreviations against this list; boolean flags take no following value.
LONG_FLAGS = [
    "into", "expect", "expect-exact", "expect-regex", "exact", "regex",
    "case-sensitive", "id", "role", "within", "package", "nth", "topmost",
    "bottommost", "leftmost", "rightmost", "timeout", "interval", "rounds",
    "save", "save-body", "method", "header", "data", "form", "expect-status",
    "expect-body", "max-redirects", "format", "element", "pixels", "since",
    "lines", "filter", "state", "browser", "log", "evidence-name", "dialog",
    "serial", "retry", "retry-delay", "expect-timeout", "distance",
    "duration", "length", "max", "direction", "limit", "xy", "json", "tree", "dry-run", "clear",
    "no-settle", "no-hide-ime", "headed", "verbose", "no-evidence",
    "full-page", "network-idle", "button", "text-equals", "text-contains",
    "count", "attr", "equals", "strict", "scale", "list",
    "viewport", "mobile", "append", "save-to", "receipt",
]
BOOL_FLAGS = {
    "exact", "regex", "case-sensitive", "topmost", "bottommost", "leftmost",
    "rightmost", "json", "tree", "dry-run", "expect-exact", "expect-regex",
    "clear", "no-settle", "no-hide-ime", "headed", "verbose", "no-evidence",
    "full-page", "network-idle", "strict", "list", "mobile", "append", "receipt",
}
ALWAYS_REDACT_FLAGS = {"data", "form", "header", "expect-body",
                       "text-equals", "text-contains", "equals"}


_FLAG_PREFERENCE = {
    ("text", "in"): "into",
    ("http", "fo"): "form", ("http", "f"): "form",
    ("shot", "fo"): "format", ("shot", "f"): "format",
}


def _canonical_flag(name, cmd=""):
    if name in LONG_FLAGS:
        return name
    matches = [f for f in LONG_FLAGS if f.startswith(name)]
    if cmd in ("text", "clear") and "into" in matches:
        return "into"
    pref = _FLAG_PREFERENCE.get((cmd, name))
    if pref in matches:
        return pref
    if len(matches) == 1:
        return matches[0]
    if not matches:
        return name
    return "__unknown__"  # ambiguous abbreviation: fail-safe redaction


_RESET_SEGMENTS = {
    "reset", "verify", "confirm", "activate", "invite", "password-reset",
    "reset-password", "forgot", "forgot-password", "verify-email",
    "confirm-email", "email-verify", "change-password", "set-password", "token",
}


def _redact_path_segments(path):
    """Redact the segment after password-reset style path segments."""
    if not path:
        return path
    segs = path.split("/")
    for idx, seg in enumerate(segs[:-1]):
        if seg.lower() in _RESET_SEGMENTS and len(segs[idx + 1]) >= 6:
            segs[idx + 1] = "REDACTED"
    return "/".join(segs)


def _redact_pairs(text):
    # Preserve separators (& and ;); keys matched after percent-decoding
    # (%74oken= cannot bypass) and after '+'/' ' normalization (api+key=).
    out = []
    for seg in re.split(r"([&;])", text):
        if "=" in seg and seg not in ("&", ";"):
            key, _, value = seg.partition("=")
            decoded = urllib.parse.unquote_plus(key).replace(" ", "_")
            if SENSITIVE_KEY_RE.search(decoded) or SENSITIVE_KEY_RE.search(key):
                seg = f"{key}=REDACTED"
            elif "://" in value:
                seg = f"{key}={redact_url(value)}"
            elif "?" in value:
                head, _, tail = value.partition("?")
                seg = f"{key}={_redact_path_segments(head)}?{_redact_pairs(tail)}"
            elif "/" in value:
                seg = f"{key}={_redact_path_segments(value)}"
        out.append(seg)
    return "".join(out)


def redact_url(url):
    """Scrub query/fragment/userinfo/reset-path secrets from a URL.
    Mirrors webtap.py's helper (WebViews put URLs in accessibility text)."""
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return re.sub(r"(?i)(token|secret|password|passwd|pwd|passphrase|passcode|api[-_]?key|access[-_]?key|private[-_]?key|auth|sessionid|session|sid|jwt|bearer|credential|signature|hmac|csrf|xsrf|code)=[^&\s;]+",
                      r"\1=REDACTED", str(url))
    query = _redact_pairs(parts.query) if parts.query else parts.query
    fragment = parts.fragment
    if fragment and re.fullmatch(r"[A-Za-z_][\w.-]*=[^&]*(?:&[A-Za-z_][\w.-]*=[^&]*)*",
                                 urllib.parse.unquote(fragment)):
        fragment = _redact_pairs(fragment)
    elif fragment and "?" in fragment:
        head, _, tail = fragment.partition("?")
        fragment = _redact_path_segments(head) + "?" + _redact_pairs(tail)
    elif fragment:
        fragment = _redact_path_segments(fragment)
    path = _redact_path_segments(parts.path)
    netloc = parts.netloc
    if "@" in netloc:
        userinfo, _, host = netloc.rpartition("@")
        if ":" in userinfo:
            netloc = f"{userinfo.split(':', 1)[0]}:REDACTED@{host}"
    return urllib.parse.urlunsplit((parts.scheme, netloc, path, query, fragment))


_URL_TEXT_RE = re.compile(r"(?i)https?://[^\s'\")<]+")


def redact_text(text):
    """Scrub URLs and key=value / JSON / Bearer secrets from free text before
    it is persisted or printed in an error. Mirrors webtap.py's helper."""
    if not isinstance(text, str):
        text = str(text)
    text = _URL_TEXT_RE.sub(lambda m: redact_url(m.group(0)), text)
    # JSON-quoted values: {"token": "abc"} (quote between key and colon)
    text = re.sub(
        r"(?i)([\"']?(?:token|secret|password|passwd|pwd|passphrase|api[-_]?key|auth|sessionid|jwt|code|signature|hmac|secret[-_]?key|session[-_]?id|auth[-_]?token|access[-_]?token|client[-_]?secret|authtoken|accesstoken|clientsecret|cookie)[\"']?\s*[:=]\s*[\"'])[^\"']*([\"'])",
        r"\1REDACTED\2", text)
    # ARIA snapshots: - textbox "Password": hunter2
    text = re.sub(
        r"(?i)(\"(?:password|passwd|pwd|token|secret|pin|otp|passphrase|passcode|cookie)\"\s*:\s*)[^\n]+",
        r"\1REDACTED", text)
    text = re.sub(r"(?i)\b(Authorization\s*[:=]\s*(?:Bearer|Basic|Token)?\s*)[^\s&,;\"']+",
                  r"\1REDACTED", text)
    text = re.sub(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]+", r"\1REDACTED", text)
    text = re.sub(r"(?i)(?<![A-Za-z])(code|password|passwd|pwd|token|secret|otp|pin|passphrase|passcode)(\s+is\s+)[\"']?[^\s&,;:\"']+",
                  r"\1\2REDACTED", text)
    text = re.sub(r"(?i)(?<![A-Za-z])(password|passwd|pwd|passphrase|passcode)(\s*[:=]\s*)(?![\"'])[^\n]+",
                  r"\1\2REDACTED", text)
    # Colon form for other credential keys: scrub to end of line so trailing
    # words cannot survive ("token: alpha S3CR3T"). The '=' form is handled
    # token-wise by the key=value pattern below, so rest-of-line stays intact.
    text = re.sub(r"(?i)(?<![A-Za-z])(token|secret|api[-_]?key|access[-_]?key|auth|sessionid|session[-_]?id|sid|jwt|credential|signature|hmac|cookie|otp|pin|csrf|xsrf)(\s*:\s*)(?![\"'])[^\n]+",
                  r"\1\2REDACTED", text)
    # key=value before spaced forms (so "token = hunter2" redacts hunter2);
    # (?<![A-Za-z]) not \b: underscore-joined keys (client_secret=) must match.
    text = re.sub(r"(?i)(?<![A-Za-z])(token|secret|password|passwd|pwd|passphrase|passcode|api[-_]?key|access[-_]?key|private[-_]?key|auth|sessionid|session|sid|jwt|bearer|credential|signature|hmac|code|otp|pin|secret[-_]?key|session[-_]?id|auth[-_]?token|access[-_]?token|client[-_]?secret|authtoken|accesstoken|clientsecret|cookie|csrf|xsrf)([\"']?\s*[:=]\s*[\"']?)[^\s&,;\"']+",
                  r"\1\2REDACTED", text)
    text = re.sub(r"(?i)(?<![A-Za-z])((?:verification|pin|access|security|one[- ]time)\s+code|otp)(\s*[:=]?\s+)(?![=\s])[^\s&,;:]+",
                  r"\1\2REDACTED", text)
    text = re.sub(r"(?i)(?<![A-Za-z])(password|passwd|pwd|passphrase|passcode|secret|token|api[-_]?key|sessionid|code|otp|pin|cookie)(\s+)(?![=\s])[^\s&,;:]+",
                  r"\1\2REDACTED", text)
    # Contract: scrub root-relative/hash-route _RESET_SEGMENTS in free text (F3-06).
    _reset_alt = "|".join(re.escape(s) for s in sorted(_RESET_SEGMENTS, key=len, reverse=True))
    text = re.sub(rf"(?i)(?<![A-Za-z0-9])(?:/|#/)?(?:{_reset_alt})(?:/[^\s\"',;)]+)+",
                  lambda m: _redact_path_segments(m.group(0)), text)
    return text


def _value_is_secret(canonical):
    return (canonical in ALWAYS_REDACT_FLAGS or canonical == "__unknown__"
            or canonical not in LONG_FLAGS
            or bool(SENSITIVE_KEY_RE.search(canonical))
            or canonical == "expect")  # expect text is masked like typed text


def _redact_url_token(token):
    """Redact a URL-ish token. Unified in both drivers (parity corpus):
    absolute URLs, leading-slash paths, query/fragment tokens carrying
    key=value or sensitive keys, and reset-style path tokens anywhere in
    the token go through redact_url. Plain labels containing '?'/'#'
    without '=' are left alone."""
    if "://" in token or token.startswith("/"):
        return redact_url(token)
    if ("?" in token or "#" in token) and ("=" in token or SENSITIVE_KEY_RE.search(token)):
        return redact_url(token)
    if re.search(r"(?i)(reset|verify|confirm|activate|invite|forgot)[/-][^/\s?#]{6,}", token):
        return redact_url(token)
    return token


def redact_argv(argv):
    """Semantic, order-independent redaction of an argv list for evidence.

    Mirrors webtap.py. Two passes worth of context are tracked in one scan:
    a sensitive `--into` label (in `--into X`, `--into=X`, or abbreviated
    `--in X` form, anywhere in argv) marks the typed value(s) for the
    `text` verb; `text` positional values are always masked (typed text
    may be a password, and receipts need only prove typing happened);
    `--data/--form/--header/--expect-body` values are always masked;
    `--flag=value` masks only the value part. Unknown flags are assumed
    to take a value unless they are known booleans.
    """
    tokens = [str(t) for t in argv]
    cmd = tokens[0] if tokens else ""
    out = []
    sensitive_context = False
    pending_secret = False
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if i == 0:
            out.append(tok)  # the verb itself is never a typed value
            i += 1
            continue
        if tok == "--":
            for rest in tokens[i + 1:]:
                out.append("REDACTED" if (cmd == "text" or sensitive_context
                                          or pending_secret)
                           else _redact_url_token(rest))
            break
        if tok.startswith("--") and len(tok) > 2:
            body = tok[2:]
            if "=" in body:
                rawname, _, eqval = body.partition("=")
                canonical = _canonical_flag(rawname, cmd)
                if _value_is_secret(canonical):
                    out.append(f"--{rawname}=REDACTED")
                else:
                    out.append(_redact_url_token(tok))
                    if canonical == "into" and SENSITIVE_KEY_RE.search(eqval):
                        sensitive_context = True
                i += 1
                continue
            canonical = _canonical_flag(body, cmd)
            out.append(tok)
            if canonical in BOOL_FLAGS:
                i += 1
                continue
            arity = 2 if canonical == "xy" else 1
            for _ in range(arity):
                if i + 1 < len(tokens) and not tokens[i + 1].startswith("--"):
                    val = tokens[i + 1]
                    if _value_is_secret(canonical):
                        out.append("REDACTED")
                    else:
                        out.append(_redact_url_token(val))
                        if canonical == "into" and SENSITIVE_KEY_RE.search(val):
                            sensitive_context = True
                    i += 1
                else:
                    if _value_is_secret(canonical):
                        pending_secret = True
                    break
            i += 1
            continue
        if len(tok) == 2 and tok.startswith("-") and tok[1].isalpha():
            out.append(tok)
            if i + 1 < len(tokens) and not tokens[i + 1].startswith("--"):
                out.append(tokens[i + 1])
                i += 1
            i += 1
            continue
# Contract: positional args precede options
        if cmd == "text" or sensitive_context:
            out.append("REDACTED")
        else:
            out.append(_redact_url_token(tok))
        i += 1
    return out


def resolve_serial(explicit):
    if explicit:
        return explicit
    env = os.environ.get("ANDROID_SERIAL")
    if env:
        return env
    try:
        cp = subprocess.run(
            [ADB, "devices"], check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AdbError(f"cannot run {ADB}: {exc}")
    serials = []
    unauthorized = []
    for line in cp.stdout.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            serials.append(parts[0])
        elif len(parts) >= 2 and parts[1] == "unauthorized":
            unauthorized.append(parts[0])
    if not serials and unauthorized:
        raise AdbError(
            f"device(s) unauthorized ({', '.join(unauthorized)}); unlock it and "
            f"accept the USB-debugging prompt on-device, or set ADB_VENDOR_KEYS "
            f"to the folder holding your adbkey (default ~/.android)")
    if not serials:
        raise AdbError("no devices or emulators found; start one or connect a device")
    if len(serials) > 1:
        listing = ", ".join(serials)
        raise AdbError(f"multiple devices attached ({listing}); pick one with -s SERIAL")
    # Return the one serial explicitly (instead of None/adb-default) so flow
    # receipts record the real device rather than "default".
    return serials[0]


def adb_cmd(serial):
    return [ADB] + (["-s", serial] if serial else [])


def adb(serial, argv, timeout=30, check=True):
    try:
        cp = subprocess.run(
            adb_cmd(serial) + argv, check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        # Never interpolate argv into errors: for `input text` the secret is
        # an argv element and would leak into stderr/logs (review round 2).
        raise AdbError(f"adb timed out after {timeout}s")
    except OSError:
        raise AdbError("adb not found or not executable (set the ADB env var if it is not on PATH)")
    if check and cp.returncode != 0:
        detail = (cp.stderr or cp.stdout or "").strip().splitlines()
        msg = redact_text(detail[-1]) if detail else "adb command failed"
        if "unauthorized" in msg.lower():
            msg += (" (device authorization pending: accept the USB-debugging "
                    "prompt on-device, or set ADB_VENDOR_KEYS=~/.android if "
                    "your adbkey lives elsewhere)")
        raise AdbError(msg)
    return cp


def dump(serial):
    """Return (ok, xml, reason). Never returns a stale tree."""
    # rm+dump folded into one shell invocation (stale-tree guard kept):
    # one fewer adb spawn per poll; cat stays separate so a failed dump
    # never reads a stale file.
    cp = adb(serial, ["shell", "rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml"],
             check=False)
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
            m = _BOUNDS_RE.match(a.get("bounds", ""))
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
                        focused=a.get("focused") == "true",
                        bounds=tuple(int(g) for g in m.groups()),
                    ),
                )
            )
    return nodes, parent


def node_json(n):
    x1, y1, x2, y2 = n.bounds
    return {
        "text": redact_text(n.text),
        "desc": redact_text(n.desc),
        "id": n.rid,
        "class": n.klass,
        "package": n.package,
        "clickable": n.clickable,
        "enabled": n.enabled,
        "focusable": n.focusable,
        "focused": n.focused,
        "bounds": [x1, y1, x2, y2],
        "center": [(x1 + x2) // 2, (y1 + y2) // 2],
    }


def node_line(n):
    x1, y1, x2, y2 = n.bounds
    return redact_text(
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
        if self.label is None:
            return "any element"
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


def _has_selector(args):
    sel = Selector(args)
    return bool(sel.label) or sel.rid is not None


def _require_selector(args, verb):
    """find/wait/wait-gone/scroll-to with no label/id must fail as usage
    (exit 2), never silently match the first/all nodes. dump-labels is the
    list-all verb and intentionally has no such guard."""
    if _has_selector(args):
        return True
    print(f"ERROR: {verb} needs a label or --id selector", file=sys.stderr)
    return False


def _warn_id_label(args):
    if getattr(args, "id", None) and getattr(args, "label", None):
        print("warning: --id takes precedence; the label is ignored", file=sys.stderr)
    if getattr(args, "id", None) and getattr(args, "exact", False):
        print("warning: --exact is ignored with --id (resource-id match is exact unless --regex)",
              file=sys.stderr)


def _warn_expect_flags(args):
    """Emit inert/dry-run expect warnings in stderr order (D149)."""
    if (getattr(args, "expect_exact", False) or getattr(args, "expect_regex", False)) \
            and not getattr(args, "expect", None):
        print("warning: --expect-exact/--expect-regex have no effect without --expect",
              file=sys.stderr)
    if getattr(args, "dry_run", False) and getattr(args, "expect", None):
        print("warning: --expect is skipped with --dry-run", file=sys.stderr)


def _warn_inert_coord(args):
    _warn_expect_flags(args)
    if getattr(args, "retry", 1) <= 1 and getattr(args, "retry_delay", 0.4) != 0.4:
        print("warning: --retry-delay has no effect with --retry 1", file=sys.stderr)
    if not getattr(args, "expect", None) and getattr(args, "expect_timeout", 5) != 5:
        print("warning: --expect-timeout has no effect without --expect", file=sys.stderr)
    if getattr(args, "xy", None) and getattr(args, "target", None):
        print("warning: label is ignored for coordinate taps (--xy/coordinates win)",
              file=sys.stderr)
    if getattr(args, "retry", 1) > 1:
        print("warning: --retry is ignored for coordinate taps", file=sys.stderr)
    if (getattr(args, "id", None) or getattr(args, "nth", None) is not None
            or getattr(args, "exact", False) or getattr(args, "regex", False)
            or getattr(args, "case_sensitive", False) or getattr(args, "package", None)
            or getattr(args, "topmost", False) or getattr(args, "bottommost", False)
            or getattr(args, "leftmost", False) or getattr(args, "rightmost", False)):
        print("warning: selector flags are ignored for coordinate taps", file=sys.stderr)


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
    m = _BOUNDS_RE.match(a.get("bounds", ""))
    if not m:
        return node.bounds
    return tuple(int(g) for g in m.groups())


def tap_center(serial, bounds, hide_ime=True):
    if hide_ime:
        # With the soft keyboard open, taps at nav-bar coordinates hit keys
        # (false "tab doesn't respond" app-defect signal). BACK with a
        # visible keyboard only closes it; --no-hide-ime opts out.
        _hide_ime_now(serial)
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
    deadline = time.monotonic() + timeout
    poll = 0
    while True:
        unknown = False
        try:
            # Verbose candidates only on the first poll (no per-poll flood).
            _, _, hits = selector_env(
                serial, selector, verbose=verbose and not want_gone and poll == 0)
            poll += 1
        except AdbError as exc:
            if any(hint in str(exc).lower() for hint in FATAL_ADB_HINTS):
                raise
            hits = []
            unknown = True  # unknown state is neither present nor gone: keep polling
        found = bool(hits)
        if not unknown and found != want_gone:
            return True, (hits[0] if found else None)
        if time.monotonic() >= deadline:
            return False, None
        time.sleep(interval)


def screen_size(serial):
    # Cached per process: display size cannot change mid-command, and
    # gesture/scroll loops otherwise pay one `wm size` per swipe (ADM-02).
    # Rotation needs a new invocation (or flow step) to take effect.
    if serial in _SCREEN_SIZE_CACHE:
        return _SCREEN_SIZE_CACHE[serial]
    cp = adb(serial, ["shell", "wm", "size"])
    m = re.search(r"(\d+)x(\d+)", cp.stdout or "")
    if not m:
        raise AdbError("cannot read screen size")
    size = (int(m.group(1)), int(m.group(2)))
    _SCREEN_SIZE_CACHE[serial] = size
    return size


def ime_shown(serial):
    cp = adb(serial, ["shell", "dumpsys", "input_method"], check=False, timeout=15)
    return "mInputShown=true" in (cp.stdout or "")


def _hide_ime_now(serial):
    """BACK-close the soft keyboard if shown (closes only the IME)."""
    if ime_shown(serial):
        adb(serial, ["shell", "input", "keyevent", "4"], check=False)
        time.sleep(0.5)
        return True
    return False


def gesture_points(w, h, direction, distance=None):
    """Pure swipe geometry, centered on screen; distance applies to both axes."""
    cx, cy = w // 2, h // 2
    if direction in ("up", "down"):
        d = int(distance) if distance is not None else int(h * 0.45)
        if direction == "up":
            return cx, cy + d // 2, cx, cy - d // 2
        return cx, cy - d // 2, cx, cy + d // 2
    if direction in ("left", "right"):
        d = int(distance) if distance is not None else int(w * 0.45)
        if direction == "left":
            return cx + d // 2, cy, cx - d // 2, cy
        return cx - d // 2, cy, cx + d // 2, cy
    raise AdbError(f"unknown swipe direction {direction!r}")


def gesture(serial, direction, distance=None, duration_ms=300, hide_ime=True):
    if hide_ime:
        # A swipe over an open software keyboard glide-types (observed six
        # "to"s in one scroll session). Hide the IME first; --no-hide-ime
        # opts out for apps where BACK has side effects beyond the IME.
        _hide_ime_now(serial)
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
    zero = gesture_points(1080, 2400, "up", 0)
    check(zero[1] == zero[3] == 1200, "gesture distance 0 is honored, not defaulted")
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
        (["shell", "rm", "-f", "/sdcard/x"], "shell"),
        (["serve"], "serve"),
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
    check(step_argv({"cmd": "shell", "command": ["rm", "-f", "/sdcard/x"]})
          == ["shell", "rm", "-f", "/sdcard/x"], "flow shell argv")
    for _bad_shell in ({"cmd": "shell", "command": "rm -f /sdcard/x"},
                       {"cmd": "shell", "command": []},
                       {"cmd": "shell", "command": ["rm", ""]}):
        try:
            step_argv(_bad_shell)
            check(False, f"shell command rejects bad shape: {_bad_shell!r}")
        except AdbError:
            check(True, f"shell command rejects bad shape: {_bad_shell!r}")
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

    # Contract: persistent serve loop answers JSON lines without crashing (D235).
    _srv_in = io.StringIO('{"argv": ["version"]}\nnot-json\n{"argv": ["version"]}\n')
    _srv_out = io.StringIO()
    check(serve_loop(_srv_in, _srv_out, build_parser()) == 0, "serve EOF exits 0")
    _srv_lines = [json.loads(x) for x in _srv_out.getvalue().splitlines() if x.strip()]
    check(len(_srv_lines) == 3 and _srv_lines[0]["exit"] == 0
          and "uitap" in _srv_lines[0]["stdout"]
          and _srv_lines[1]["exit"] == 2 and _srv_lines[1]["stderr"]
          and _srv_lines[2]["exit"] == 0,
          "serve loop handles version, bad JSON, bad-JSON keep-alive")
    check(_srv_lines[0] == _srv_lines[2],
          "serve repeated requests isolated")

    # Redaction: typed secrets must not reach receipts/notes verbatim.
    # Semantic now: text values are always masked, order-independent.
    red = redact_argv(["text", "--into", "Password", "hunter2"])
    check(red[-1] == "REDACTED", "argv redacts value typed into sensitive field")
    red = redact_argv(["text", "hunter2", "--into", "Password"])
    check("hunter2" not in red, "argv redacts value-first order (JSON key order)")
    red = redact_argv(["text", "--into=Password", "hunter2"])
    check(red[-1] == "REDACTED", "argv redacts after --into= form")
    red = redact_argv(["text", "--into", "PIN", "1234"])
    check(red[-1] == "REDACTED", "argv redacts PIN-labelled field values")
    red = redact_argv(["text", "hunter2"])
    check(red == ["text", "REDACTED"], "argv redacts focused-field typing (no --into)")
    red = redact_argv(["text", "multi", "word", "secret"])
    check(red == ["text", "REDACTED", "REDACTED", "REDACTED"],
          "argv redacts multi-token text values")
    red = redact_argv(["tap", "--token", "abc", "rest"])
    check(red[2] == "REDACTED" and red[3] == "rest", "argv redacts after sensitive flag")
    red = redact_argv(["tap", "Save", "--expect", "Dashboard"])
    check(red[-1] == "REDACTED", "argv masks expect values like typed text")
    check(not _has_selector(selector_namespace()), "selector-less args detected")
    check(_has_selector(selector_namespace(label="Save")), "label selector detected")
    check(Selector(selector_namespace()).describe() == "any element",
          "selector-less describe is not 'substring None'")

    # screencap: empty/garbage captures are errors, PNG magic succeeds
    from types import SimpleNamespace as _NS
    _orig_run = subprocess.run
    try:
        subprocess.run = lambda *a, **k: _NS(returncode=0, stdout=b"", stderr=b"")
        with tempfile.TemporaryDirectory() as td:
            try:
                screencap("s1", os.path.join(td, "empty"))
                check(False, "empty screencap rejected")
            except AdbError:
                check(True, "empty screencap rejected")
        subprocess.run = lambda *a, **k: _NS(returncode=0, stdout=b"\x89PNG\r\n\x1a\nfake", stderr=b"")
        with tempfile.TemporaryDirectory() as td:
            p = screencap("s1", os.path.join(td, "ok"))
            check(os.path.exists(p), "PNG screencap written")
    finally:
        subprocess.run = _orig_run

    # _expect_after against a stubbed wait_match
    _orig_wait = globals()["wait_match"]
    try:
        globals()["wait_match"] = lambda *a, **k: (True, None)
        ea = A()
        ea.expect, ea.expect_exact, ea.expect_regex = "Here", False, False
        ea.case_sensitive, ea.expect_timeout = False, 5
        with contextlib.redirect_stdout(io.StringIO()):
            check(_expect_after(ea, "s1", Logger(None)) == 0, "expect-after present passes")
        globals()["wait_match"] = lambda *a, **k: (False, None)
        with contextlib.redirect_stdout(io.StringIO()),                 contextlib.redirect_stderr(io.StringIO()):
            check(_expect_after(ea, "s1", Logger(None)) == 1, "expect-after miss returns 1")
    finally:
        globals()["wait_match"] = _orig_wait

    # Flow preflight: invalid step fails before anything executes, with a
    # FAILED summary and an error recorded in the index entry
    _orig_ev = globals()["EVIDENCE_DIR"]
    try:
        with tempfile.TemporaryDirectory() as td:
            globals()["EVIDENCE_DIR"] = td
            bad = os.path.join(td, "bad.json")
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write('[{"cmd": "tap", "label": "X", "bogusflag": 1}]')
            fa = A()
            fa.file, fa.verbose, fa.log = bad, False, None
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = cmd_flow(fa, None, Logger(None))
            check(rc == 2, "flow preflight rejects invalid step")
            notes = ""
            for root_dir, _dirs, files in os.walk(td):
                if "TEST_NOTES.md" in files:
                    with open(os.path.join(root_dir, "TEST_NOTES.md"), encoding="utf-8") as fh:
                        notes = fh.read()
            check("FAILED" in notes, "preflight failure writes FAILED summary")
    finally:
        globals()["EVIDENCE_DIR"] = _orig_ev

    # Contract: multi-file flow batch preflights all files, keeps evidence separate, aborts (D256/D264).
    _orig_run = globals()["run_command"]
    _orig_serial = globals()["resolve_serial"]
    _orig_shot = globals()["screencap"]
    _orig_adb = globals()["adb"]
    _orig_ev2 = globals()["EVIDENCE_DIR"]
    _calls = []
    _fail_on = [999]

    def _fake_run(a, _s, _l):
        _calls.append(a.cmd)
        return 1 if len(_calls) == _fail_on[0] else 0

    try:
        globals()["run_command"] = _fake_run
        globals()["resolve_serial"] = lambda _s: "fake"
        globals()["screencap"] = lambda _s, _p: _p
        globals()["adb"] = lambda *a, **k: _NS(stdout="", stderr="", returncode=0)
        with tempfile.TemporaryDirectory() as td:
            globals()["EVIDENCE_DIR"] = os.path.join(td, "ev")
            f1 = os.path.join(td, "f1.json")
            f2 = os.path.join(td, "f2.json")
            fbad = os.path.join(td, "bad.json")
            open(f1, "w", encoding="utf-8").write('[{"cmd": "wait", "label": "X"}]')
            open(f2, "w", encoding="utf-8").write('[{"cmd": "wait", "label": "Y"}]')
            open(fbad, "w", encoding="utf-8").write('[{"cmd": "nope"}]')
            fa = A()
            fa.file = [f1, f2]
            fa.verbose = False
            fa.log = None
            logp = os.path.join(td, "run.log")
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = cmd_flow(fa, None, Logger(logp))
            evdir = os.path.join(td, "ev")
            roots = sorted(d for d in os.listdir(evdir)
                           if os.path.isdir(os.path.join(evdir, d))
                           and not os.path.islink(os.path.join(evdir, d)))
            check(rc == 0 and _calls == ["wait", "wait"] and len(roots) == 2,
                  "multi-file flow runs files in one batch with unique evidence dirs")
            check((os.path.join(td, "ev", "latest-flow")).__class__ and
                  os.path.islink(os.path.join(td, "ev", "latest-flow"))
                  and os.readlink(os.path.join(td, "ev", "latest-flow")) == roots[-1],
                  "multi-file flow latest-flow points at final completed file")
            check("f2.json" in open(logp, encoding="utf-8").read(),
                  "multi-file flow log lines tagged by file")
            _calls.clear()
            fa.file = [f1, fbad]
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc_bad = cmd_flow(fa, None, Logger(None))
            check(rc_bad == 2 and _calls == [],
                  "multi-file flow preflights all files before executing any")
            _calls.clear()
            _fail_on[0] = 2
            fa.file = [f1, f2]
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc_fail = cmd_flow(fa, None, Logger(None))
            check(rc_fail == 1 and _calls == ["wait", "wait"],
                  "multi-file flow aborts on first non-zero file")
            _fail_on[0] = 999
    finally:
        globals()["run_command"] = _orig_run
        globals()["resolve_serial"] = _orig_serial
        globals()["screencap"] = _orig_shot
        globals()["adb"] = _orig_adb
        globals()["EVIDENCE_DIR"] = _orig_ev2

    # Clickable-ancestor climb must accept negative bounds on the ancestor
    neg_xml = (
        "<hierarchy><node index=\"0\" text=\"\" resource-id=\"p\" class=\"V\" "
        "package=\"p\" clickable=\"true\" enabled=\"true\" bounds=\"[-10,-20][100,200]\">"
        "<node index=\"0\" text=\"Kid\" resource-id=\"c\" class=\"T\" package=\"p\" "
        "clickable=\"false\" enabled=\"true\" bounds=\"[0,0][5,5]\"/></node></hierarchy>"
    )
    neg_nodes, neg_parent = parse_tree(neg_xml)
    kid = [p for p in neg_nodes if p[1].text == "Kid"][0]
    check(clicked_elem(kid[0], neg_parent, kid[1]) == (-10, -20, 100, 200),
          "clicked_elem climbs to negative-bounds ancestor")

    # Contract: focused-field detection excludes non-editable Button nodes
    def _focused_with(xml):
        _orig_env = globals()["selector_env"]
        try:
            globals()["selector_env"] = lambda *a, **k: (parse_tree(xml)[0], {}, [])
            return _has_focused_field("s1")
        finally:
            globals()["selector_env"] = _orig_env

    btn_xml = ("<hierarchy><node index=\"0\" text=\"Go\" resource-id=\"b\" "
               "class=\"android.widget.Button\" package=\"p\" clickable=\"true\" "
               "enabled=\"true\" focusable=\"true\" focused=\"true\" bounds=\"[0,0][9,9]\"/></hierarchy>")
    check(_focused_with(btn_xml) is False, "focused Button is not a text field")
    edit_xml = ("<hierarchy><node index=\"0\" text=\"\" resource-id=\"e\" "
                "class=\"android.widget.EditText\" package=\"p\" clickable=\"true\" "
                "enabled=\"true\" focusable=\"true\" focused=\"true\" bounds=\"[0,0][9,9]\"/></hierarchy>")
    check(_focused_with(edit_xml) is True, "focused EditText detected")

    # Contract: semantic validation rejects values argparse accepts
    def _sem_invalid(argv_list):
        try:
            validate_step_semantics(build_parser().parse_args(argv_list))
            return False
        except AdbError:
            return True
    check(_sem_invalid(["key", "NOPEKEY"]), "unknown key rejected semantically")
    check(_sem_invalid(["swipe", "sideways"]), "bad swipe rejected semantically")
    check(_sem_invalid(["text", "héllo"]), "non-ASCII text rejected semantically")
    check(_sem_invalid(["find"]), "selector-less find rejected semantically")
    check(_sem_invalid(["version"]), "version is not a flow step")
    check(_sem_invalid(["shell"]), "empty shell command rejected semantically")
    check(not _sem_invalid(["shell", "rm", "-f", "/sdcard/x"]),
          "shell command passes semantic validation")
    check(not _sem_invalid(["tap", "Save"]), "valid tap passes semantic validation")
    _orig_run_sh = subprocess.run
    try:
        subprocess.run = lambda *a, **k: _NS(returncode=0, stdout="staged\n", stderr="")
        _sa = A()
        _sa.command = ["rm", "-f", "/sdcard/x"]
        _sa._flow_error = None
        with contextlib.redirect_stdout(io.StringIO()):
            check(cmd_shell(_sa, "s", Logger(None)) == 0, "shell command success")
        subprocess.run = lambda *a, **k: _NS(returncode=2, stdout="", stderr="boom")
        with contextlib.redirect_stderr(io.StringIO()):
            check(cmd_shell(_sa, "s", Logger(None)) == 1
                  and _sa._flow_error == "shell exit 2", "shell failure maps to exit 1")
    finally:
        subprocess.run = _orig_run_sh

    # Contract: redact compound keys and reject garbage PNGs
    check("csvalue" not in redact_text("client_secret=csvalue"),
          "compound client_secret redacted (uitap)")
    _orig_run2 = subprocess.run
    try:
        subprocess.run = lambda *a, **k: _NS(returncode=0, stdout=b"\x89PNG", stderr=b"")
        with tempfile.TemporaryDirectory() as td:
            try:
                screencap("s1", os.path.join(td, "tiny"))
                check(False, "truncated PNG signature rejected")
            except AdbError:
                check(True, "truncated PNG signature rejected")
    finally:
        subprocess.run = _orig_run2

    # Contract: semantic negatives and compound-key redaction stay mirrored
    check(_sem_invalid(["find", "[", "--regex"]), "bad regex rejected semantically (uitap)")
    check(_sem_invalid(["wait", "Save", "--interval", "-1"]),
          "negative interval rejected semantically")
    check(_sem_invalid(["wait", "Save", "--interval", "0"]),
          "zero interval rejected semantically (busy-poll guard)")
    check(_sem_invalid(["tap", "Save", "--retry", "0"]),
          "retry 0 rejected semantically")
    check("hunter2spaced" not in redact_text("token = hunter2spaced"),
          "spaced equals redacted (uitap round-4)")

    # Contract: redact cookies and URL argv pairs; keep preflight parity
    check("abc123session" not in redact_text('{"cookie": "abc123session"}'),
          "cookie JSON value redacted (uitap)")
    check("hunter2rawvalue" not in redact_text("Set-Cookie: hunter2rawvalue; Path=/"),
          "Set-Cookie header line redacted (uitap)")
    _red = redact_argv(["tap", "http://x/?token=abc&page=1"])
    check("token=REDACTED" in _red[1] and "page=1" in _red[1],
          "argv URL sensitive pair redacted, ordinary pair kept (uitap)")
    check(_sem_invalid(["wait-stable", "--rounds", "0"]),
          "wait-stable rounds 0 rejected semantically (uitap)")
    check(_sem_invalid(["text", "hi", "--into", ""]),
          "empty --into rejected semantically (uitap)")
    check(_sem_invalid(["shot", ""]), "empty shot name rejected semantically (uitap)")
    check(_sem_invalid(["tap", "--", "--xy", "10", "20"]),
          "dash-leading tap label rejected semantically (uitap)")

    # Invariant: every parser flag belongs in LONG_FLAGS or its value is
    # redacted as if secret (--direction regression).
    _opts = set()
    _stack = [build_parser()]
    while _stack:
        _p = _stack.pop()
        for _a in _p._actions:
            _opts.update(o[2:] for o in _a.option_strings if o.startswith("--"))
            if isinstance(_a, argparse._SubParsersAction):
                _stack.extend(_a.choices.values())
    check(_opts - {"help"} <= set(LONG_FLAGS), "LONG_FLAGS covers every parser flag (uitap)")
    check(redact_argv(["scroll-to", "--direction", "down", "Foo"])[2] == "down",
          "--direction value not redacted (uitap)")

    # Contract: redact URL secrets in node text and trailing-word secrets
    check("S3CR3TVAL" not in redact_text("http://user:S3CR3TVAL@host/p"),
          "userinfo password redacted in text (uitap)")
    check("S3CR3TVAL" not in redact_text("http://h/reset/S3CR3TVALxyz/"),
          "reset-path token redacted in text (uitap)")
    check("S3CR3TVAL" not in redact_text("http://h/?%74oken=S3CR3TVAL"),
          "percent-encoded token key redacted in text (uitap)")
    check("S3CR3TVAL" not in redact_text("token: alpha S3CR3TVAL"),
          "trailing word of multi-word secret redacted (uitap)")
    check("S3CR3TVAL" not in redact_text('your password is "S3CR3TVAL"'),
          "quoted is-secret redacted (uitap)")
    _orig_env2 = globals()["selector_env"]
    try:
        globals()["selector_env"] = lambda *a, **k: (_ for _ in ()).throw(
            AdbError("transient boom"))
        _sel = Selector(selector_namespace(label="X"))
        check(wait_match("s1", _sel, 0.3, 0.05, want_gone=True) == (False, None),
              "wait-gone does not go green on transient poll errors (uitap)")
        check(wait_match("s1", _sel, 0.3, 0.05) == (False, None),
              "wait times out (not green) on transient poll errors (uitap)")
    finally:
        globals()["selector_env"] = _orig_env2
    check(_sem_invalid(["find", "ok", "--id", "[", "--regex"]),
          "bad --id regex rejected semantically (uitap)")
    check(not _sem_invalid(["find", "[", "--id", "app:id/ok", "--regex"]),
          "label regex ignored when --id present (uitap)")
    check(_sem_invalid(["tap", "Save", "--expect", ""]),
          "empty --expect rejected semantically (uitap)")
    check(_sem_invalid(["text", ""]), "empty text value rejected semantically (uitap)")
    check(_sem_invalid(["find", "--id", ""]), "empty --id rejected semantically (uitap)")
    _sa = build_parser().parse_args(["wait-stable", "--rounds", "0"])
    with contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        check(run_command(_sa, None, Logger(None)) == 2,
              "standalone rounds-0 is a usage error (uitap)")
    _orig_env3 = globals()["selector_env"]
    try:
        globals()["selector_env"] = lambda *a, **k: ([], {}, [])
        _sta = build_parser().parse_args(["scroll-to", "X", "--max", "0"])
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            _src = cmd_scroll_to(_sta, "s1", Logger(None))
        check(_src == 1 and getattr(_sta, "_flow_error", None),
              "scroll-to miss records _flow_error (uitap)")
    finally:
        globals()["selector_env"] = _orig_env3
    with tempfile.TemporaryDirectory() as _td2:
        _root2 = os.path.join(_td2, "flow-y")
        os.makedirs(_root2)
        _point_latest(_root2)
        check(os.path.islink(os.path.join(_td2, "latest-flow"))
              and os.readlink(os.path.join(_td2, "latest-flow")) == "flow-y",
              "latest-flow symlink points at the run (uitap)")

    # Fake-session verb coverage: find/wait/clear/key/screen happy + miss
    # paths through the real cmd_* bodies (stubbed selector_env/wait_match).
    _orig_env5 = globals()["selector_env"]
    try:
        globals()["selector_env"] = lambda *a, **k: (nodes, parent, [nodes[0]])
        with contextlib.redirect_stdout(io.StringIO()):
            _frc = cmd_find(build_parser().parse_args(["find", "Done"]), "s1", Logger(None))
        check(_frc == 0, "cmd_find hit returns 0")
        _fout = io.StringIO()
        with contextlib.redirect_stdout(_fout):
            _frcj = cmd_find(build_parser().parse_args(["find", "Done", "--json"]),
                             "s1", Logger(None))
        check(_frcj == 0 and json.loads(_fout.getvalue()).get("text") is not None,
              "cmd_find --json hit parses")
        globals()["selector_env"] = lambda *a, **k: (nodes, parent, [])
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            _fmrc = cmd_find(build_parser().parse_args(["find", "Nope"]), "s1", Logger(None))
        check(_fmrc == 1, "cmd_find miss returns 1")
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            _fnrc = cmd_find(build_parser().parse_args(["find"]), "s1", Logger(None))
        check(_fnrc == 2, "cmd_find without selector returns 2")
    finally:
        globals()["selector_env"] = _orig_env5
    _orig_waitm = globals()["wait_match"]
    try:
        globals()["wait_match"] = lambda *a, **k: (True, nodes[0])
        with contextlib.redirect_stdout(io.StringIO()):
            _wrc = cmd_wait(build_parser().parse_args(["wait", "Done"]), "s1", Logger(None))
        check(_wrc == 0, "cmd_wait hit returns 0")
        globals()["wait_match"] = lambda *a, **k: (False, None)
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            _wrc2 = cmd_wait(build_parser().parse_args(["wait-gone", "Done"]),
                             "s1", Logger(None), want_gone=True)
        check(_wrc2 == 1, "cmd_wait-gone timeout returns 1")
    finally:
        globals()["wait_match"] = _orig_waitm
    _orig_focus, _orig_doclear = globals()["_has_focused_field"], globals()["do_clear"]
    _cleared = []
    try:
        globals()["_has_focused_field"] = lambda _s: False
        globals()["do_clear"] = lambda _s, n: _cleared.append(n)
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            _crc = cmd_clear(build_parser().parse_args(["clear"]), "s1", Logger(None))
        check(_crc == 2 and not _cleared, "cmd_clear without focus returns 2, no clear sent")
        globals()["_has_focused_field"] = lambda _s: True
        with contextlib.redirect_stdout(io.StringIO()):
            _crc2 = cmd_clear(build_parser().parse_args(["clear", "--length", "7"]),
                              "s1", Logger(None))
        check(_crc2 == 0 and _cleared == [7], "cmd_clear focused clears requested length")
    finally:
        globals()["_has_focused_field"], globals()["do_clear"] = _orig_focus, _orig_doclear
    _orig_adb2, _orig_sleep2 = globals()["adb"], time.sleep
    _keycalls = []
    try:
        globals()["adb"] = lambda _s, argv, **k: _keycalls.append(list(argv)) or _NS(
            returncode=0, stdout="density: 420\n", stderr="")
        time.sleep = lambda *_a, **_k: None
        with contextlib.redirect_stdout(io.StringIO()):
            _krc = cmd_key(build_parser().parse_args(["key", "BACK"]), "s1", Logger(None))
        check(_krc == 0 and any("keyevent" in c and "4" in c for c in _keycalls),
              "cmd_key BACK sends keyevent 4")
        _keycalls.clear()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            _krc2 = cmd_key(build_parser().parse_args(["key", "NOPEKEY"]), "s1", Logger(None))
        check(_krc2 == 2 and not _keycalls, "cmd_key unknown name returns 2 without adb call")
        _orig_ss = globals()["screen_size"]
        try:
            globals()["screen_size"] = lambda _s: (1080, 2400)
            _sout = io.StringIO()
            with contextlib.redirect_stdout(_sout):
                _src3 = cmd_screen(build_parser().parse_args(["screen"]), "s1", Logger(None))
            check(_src3 == 0 and "size 1080x2400" in _sout.getvalue()
                  and "density: 420" in _sout.getvalue(), "cmd_screen prints size+density")
        finally:
            globals()["screen_size"] = _orig_ss
    finally:
        globals()["adb"], time.sleep = _orig_adb2, _orig_sleep2

    # Contract: cover IME-safe taps, strict/multi-match and miss hints
    # unauthorized guidance, notifications census, shot --scale
    _calls = []
    _orig_adb, _orig_ime, _orig_sleep = globals()["adb"], globals()["ime_shown"], time.sleep
    try:
        globals()["adb"] = lambda _s, argv, **k: _calls.append(list(argv)) or _NS(
            returncode=0, stdout="", stderr="")
        globals()["ime_shown"] = lambda _s: True
        time.sleep = lambda *_a, **_k: None
        tap_center("s1", (0, 0, 10, 10))
        check(any("keyevent" in c for c in _calls)
              and _calls.index(next(c for c in _calls if "keyevent" in c)) < len(_calls) - 1,
              "tap hides IME before tapping when keyboard is shown")
        _calls.clear()
        tap_center("s1", (0, 0, 10, 10), hide_ime=False)
        check(not any("keyevent" in c for c in _calls),
              "tap --no-hide-ime skips the BACK press")
    finally:
        globals()["adb"], globals()["ime_shown"], time.sleep = _orig_adb, _orig_ime, _orig_sleep
    _orig_env4, _orig_tapc = globals()["selector_env"], globals()["tap_center"]
    try:
        globals()["selector_env"] = lambda *a, **k: (nodes, parent,
            [p for p in nodes if Selector(selector_namespace(label="Done")).match(p[1])])
        globals()["tap_center"] = lambda *a, **k: (0, 0)
        _ta = build_parser().parse_args(["tap", "Done", "--strict"])
        _err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(_err):
            _trc = cmd_tap(_ta, "s1", Logger(None))
        check(_trc == 1 and "strict" in _err.getvalue(),
              "tap --strict misses on multiple matches")
        _ta2 = build_parser().parse_args(["tap", "Done"])
        _err2 = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(_err2):
            _trc2 = cmd_tap(_ta2, "s1", Logger(None))
        check(_trc2 == 0 and "2 matches" in _err2.getvalue(),
              "tap warns prominently on multiple matches")
    finally:
        globals()["selector_env"], globals()["tap_center"] = _orig_env4, _orig_tapc
    _dl_nodes, _ = parse_tree(SELFTEST_FIXTURE.replace(
        'text="Done" resource-id="app:id/a"', 'text="Downloads Tab 2 of 4" resource-id="app:id/a"'))
    check(_similar_labels(_dl_nodes, "Downloads") == ["Downloads Tab 2 of 4"],
          "miss hints surface suffix-carrying labels")
    _orig_run3 = subprocess.run
    try:
        subprocess.run = lambda *a, **k: _NS(returncode=0, stderr="", stdout=(
            "List of devices attached\nemulator-1\tunauthorized\n"))
        try:
            resolve_serial(None)
            check(False, "unauthorized-only devices explain ADB_VENDOR_KEYS")
        except AdbError as _exc:
            check("ADB_VENDOR_KEYS" in str(_exc),
                  "unauthorized-only devices explain ADB_VENDOR_KEYS")
    finally:
        subprocess.run = _orig_run3
    _notif_dump = (
        "NotificationRecord(0x1: pkg=com.example.a userId=0 id=1 key=x)\n"
        "  icon: Icon(RESOURCE)\n"
        "NotificationRecord(0x2: pkg=com.example.b userId=0 id=2 key=y)\n"
        "NotificationRecord(0x3: pkg=com.example.a userId=0 id=3 key=z)\n")
    check(parse_notification_counts(_notif_dump)
          == {"com.example.a": 2, "com.example.b": 1},
          "notification census counts by package")
    _orig_adb2 = globals()["adb"]
    try:
        globals()["adb"] = lambda _s, argv, **k: _NS(returncode=0, stdout=_notif_dump, stderr="")
        _na = build_parser().parse_args(["notifications", "--package", "com.example.a"])
        _nout = io.StringIO()
        with contextlib.redirect_stdout(_nout):
            _nrc = cmd_notifications(_na, "s1", Logger(None))
        check(_nrc == 0 and "total: 2" in _nout.getvalue(),
              "notifications verb filters by package")
    finally:
        globals()["adb"] = _orig_adb2
    import zlib as _zlib
    _px = bytes((255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 9, 9, 9, 255))
    _scaled = scale_png(_png_encode(4, 1, [_px]), 0.5)
    _w = int.from_bytes(_scaled[16:20], "big")
    _h = int.from_bytes(_scaled[20:24], "big")
    _idat = b"".join(p for t, p in _png_chunks(_scaled) if t == b"IDAT")
    _raw = _zlib.decompress(_idat)
    check(_w == 2 and _h == 1 and _raw[1:5] == _px[0:4],
          "shot --scale downscales PNG nearest-neighbour")
    check(_sem_invalid(["shot", "x", "--scale", "2"]), "--scale >1 rejected")
    check(_sem_invalid(["shot", "x", "--scale", "0"]), "--scale 0 rejected")

    # Contract: cover dialog-surface hints, shot receipts and parity env hints
    _dlg_xml = (
        "<hierarchy><node index=\"0\" text=\"\" resource-id=\"\" "
        "class=\"android.app.AlertDialog\" package=\"p\" clickable=\"false\" "
        "enabled=\"true\" bounds=\"[0,0][100,100]\">"
        "<node index=\"0\" text=\"Approve\" resource-id=\"\" class=\"android.widget.TextView\" "
        "package=\"p\" clickable=\"false\" enabled=\"true\" bounds=\"[0,0][50,50]\"/>"
        "<node index=\"1\" text=\"Deny\" resource-id=\"\" class=\"android.widget.TextView\" "
        "package=\"p\" clickable=\"false\" enabled=\"true\" bounds=\"[50,0][100,50]\"/>"
        "</node></hierarchy>")
    _dlg_nodes, _dlg_parent = parse_tree(_dlg_xml)
    check(_dialog_surface(_dlg_nodes) is True
          and _dialog_surface(nodes) is False,
          "dialog surface detected only on dialog trees")
    _orig_env5 = globals()["selector_env"]
    try:
        globals()["selector_env"] = lambda *a, **k: (_dlg_nodes, _dlg_parent, [])
        _da = build_parser().parse_args(["dump-labels", "Approve"])
        _derr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(_derr):
            _drc = cmd_dump_labels(_da, "s1", Logger(None))
        check(_drc == 0 and "dialog-like" in _derr.getvalue(),
              "dump-labels miss warns with dialog hint")
    finally:
        globals()["selector_env"] = _orig_env5
    _orig_cap = globals()["screencap"]
    try:
        def _fake_cap(_serial, name, scale=None):
            _p = name if name.lower().endswith(".png") else name + ".png"
            with open(_p, "wb") as _fh:
                _fh.write(b"\x89PNG-fake")
            return _p

        globals()["screencap"] = _fake_cap
        with tempfile.TemporaryDirectory() as _td3:
            _sa = build_parser().parse_args(
                ["shot", os.path.join(_td3, "07_demo"), "--receipt"])
            with contextlib.redirect_stdout(io.StringIO()):
                _src2 = cmd_shot(_sa, "s1", Logger(None))
            _rp = os.path.join(_td3, "07_demo.receipt.json")
            check(_src2 == 0 and os.path.isfile(_rp)
                  and json.load(open(_rp, encoding="utf-8"))["cmd"] == "shot",
                  "shot --receipt writes a JSON receipt beside the PNG")
            import stat as _stat
            check(_stat.S_IMODE(os.stat(_rp).st_mode) & 0o077 == 0,
                  "shot receipt is owner-only (0600)")
    finally:
        globals()["screencap"] = _orig_cap
    _old_hint = os.environ.get("TAM_PARITY_HINT")
    try:
        os.environ["TAM_PARITY_HINT"] = "1"
        _herr = io.StringIO()
        with contextlib.redirect_stderr(_herr):
            _parity_hint()
        _on = "parity reminder" in _herr.getvalue()
        os.environ.pop("TAM_PARITY_HINT", None)
        _herr2 = io.StringIO()
        with contextlib.redirect_stderr(_herr2):
            _parity_hint()
        check(_on and _herr2.getvalue() == "",
              "parity hint is env-gated (TAM_PARITY_HINT)")
    finally:
        if _old_hint is None:
            os.environ.pop("TAM_PARITY_HINT", None)
        else:
            os.environ["TAM_PARITY_HINT"] = _old_hint
    print(f"selftest ok ({checks} checks)")


def build_parser():
    manual = "\n".join(__doc__.splitlines()[1:]).strip()
    p = argparse.ArgumentParser(
        prog="uitap.py",
        description=__doc__.splitlines()[0],
        epilog=(
            manual
            + "\n\nexamples:\n"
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
        pos = sp.add_mutually_exclusive_group()
        pos.add_argument("--topmost", action="store_true", help="pick highest")
        pos.add_argument("--bottommost", action="store_true", help="pick lowest")
        pos.add_argument("--leftmost", action="store_true", help="pick leftmost")
        pos.add_argument("--rightmost", action="store_true", help="pick rightmost")

    dl = new_sub("dump-labels", help="list matching nodes")
    add_selector(dl)
    dl.add_argument("--json", action="store_true",
                    help="JSON list of {text,desc,id,class,package,clickable,enabled,"
                         "focusable,focused,bounds:[x1,y1,x2,y2],center}")

    f = new_sub("find", help="print first match, exit 1 on miss")
    add_selector(f)
    f.add_argument("--json", action="store_true",
                   help="JSON {text,desc,id,class,package,clickable,enabled,focusable,"
                        "focused,bounds:[x1,y1,x2,y2],center}; on miss prints {\"error\": ...}")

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
    t.add_argument("--no-hide-ime", action="store_true",
                   help="do not BACK-close the soft keyboard before tapping")
    t.add_argument("--strict", action="store_true",
                   help="miss (exit 1) when the selector matches more than one node")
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
    w.add_argument("--timeout", type=float, default=20,
                   help="seconds to poll (exit 1 on timeout)")
    w.add_argument("--interval", type=float, default=1.0,
                   help="seconds between polls (must be > 0)")

    wg = new_sub("wait-gone", help="poll until no match exists")
    add_selector(wg)
    wg.add_argument("--timeout", type=float, default=20,
                    help="seconds to poll (exit 1 on timeout)")
    wg.add_argument("--interval", type=float, default=1.0,
                    help="seconds between polls (must be > 0)")

    ws = new_sub("wait-stable", help="wait until the normalized tree stops changing")
    ws.add_argument("--rounds", type=int, default=3)
    ws.add_argument("--interval", type=float, default=1.0)
    ws.add_argument("--timeout", type=float, default=30)
    ws.add_argument("--save", default=None, metavar="FILE",
                    help="save the accessibility tree XML to FILE")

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
    sh.add_argument("name", help="screenshot stem; writes <name>.png")
    sh.add_argument("--scale", type=float, default=None, metavar="0..1",
                    help="downscale factor for a legible, lighter receipt (e.g. 0.5)")
    sh.add_argument("--receipt", action="store_true",
                    help="also write <name>.receipt.json beside the screenshot")

    nt = new_sub("notifications", help="count/list notifications by package (read-only)")
    nt.add_argument("--package", default=None, help="restrict to one package")
    nt.add_argument("--list", action="store_true", help="also list record lines")

    fl = new_sub(
        "flow", help="run a step sequence on one device",
        description="Run a JSON step list against one device, writing "
                    "per-step evidence and a verdict.",
        epilog=(
            "step schema: each step is an object with \"cmd\" plus the same\n"
            "keys as the CLI, e.g. {\"cmd\": \"tap\", \"label\": \"Save\"}.\n"
            "Positional values use their CLI name (label, value, name, coords);\n"
            "tap also accepts \"target\" for label. Keys starting with \"_\" and\n"
            "\"note\"/\"comment\" keys are ignored. Shot names and --save paths\n"
            "are confined (basename) to the step's evidence directory.\n"
            "Treat flow files as executable code: review before running (SECURITY.md).\n"
            "Full step reference: docs/flow.md in the skill folder.\n"
            "Note wait/scroll-to/--id semantics differ from webtap (SKILL parity table).\n"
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
    fl.add_argument("file", nargs="+", help="JSON file(s) with a list of steps")

    shl = new_sub("shell", help="run an adb shell command (staging, cleanup)")
    shl.add_argument("command", nargs=argparse.REMAINDER,
                     help="command words passed to adb shell")

    new_sub("serve", help="persistent JSON-lines command loop (reuses one process)")

    new_sub("screen", help="physical size and density")
    new_sub("selftest", help="internal checks, no device needed")
    new_sub("version", help="print the tool version")
    for sp in subs:
        add_globals(sp)
    return p


def cmd_dump_labels(args, serial, log):
    _warn_id_label(args)
    sel = Selector(args)
    _nodes, _, hits = selector_env(serial, sel, verbose=args.verbose)
    only_labeled = args.label is None and args.id is None and args.package is None
    if only_labeled:
        hits = [(e, n) for e, n in hits if n.text or n.desc or n.rid]
    elif not hits:
        print(f"warning: no node matching {sel.describe()}", file=sys.stderr)
        _print_similar(_nodes, sel.label)
        _print_dialog_hint(_nodes)
    if args.json:
        print(json.dumps([node_json(n) for _, n in hits]))
    else:
        for _, n in hits:
            print(node_line(n))
    log.write(f"dump-labels -> {len(hits)} nodes")
    return 0


_DIALOG_WORDS = {"approve", "deny", "allow", "disallow", "cancel", "ok",
                 "delete", "remove", "discard", "exit"}


def _dialog_surface(nodes):
    """True when the tree looks like a dialog (class or >=2 dialog words).
    Flutter semantics merging can hide dialog buttons from selectors even
    though they are visible on screen (beta B-01) — surface that instead
    of a bare miss."""
    words = set()
    for _, n in nodes:
        if "dialog" in (n.klass or "").lower():
            return True
        for cand in (n.text, n.desc):
            w = (cand or "").strip().lower()
            if w in _DIALOG_WORDS:
                words.add(w)
    return len(words) >= 2


def _print_dialog_hint(nodes):
    if _dialog_surface(nodes):
        print("hint: dialog-like surface detected — semantics merging may "
              "hide its buttons from selectors; try dump-labels (all nodes) "
              "for bounds, then tap --xy", file=sys.stderr)
        return True
    return False


def _similar_labels(nodes, label, limit=5):
    """Near-miss label hints for MISS diagnostics. Flutter semantics append
    suffixes ('Downloads Tab 2 of 4'), so an exact miss often means the
    real label differs by a suffix — surface candidates sharing a token."""
    if not label:
        return []
    toks = [t for t in re.findall(r"[a-z0-9]+", label.lower()) if len(t) >= 4]
    out = []
    for _, n in nodes:
        for cand in (n.text, n.desc):
            if cand and cand not in out and (
                    any(t in cand.lower() for t in toks)
                    or cand.lower().startswith(label.lower()[:4])):
                out.append(redact_text(cand))
        if len(out) >= limit:
            return out
    return out


def _print_similar(nodes, label):
    sim = _similar_labels(nodes, label)
    if sim:
        print(f"similar labels: {sim} (frameworks like Flutter may append "
              f"suffixes such as 'Tab 2 of 4' — try substring or --regex)",
              file=sys.stderr)


def cmd_find(args, serial, log):
    if not _require_selector(args, "find"):
        if getattr(args, "json", False):
            print(json.dumps({"error": "find needs a label or --id selector"},
                             ensure_ascii=False))
        return 2
    _warn_id_label(args)
    _nodes, _, hits = selector_env(serial, Selector(args), verbose=args.verbose)
    if not hits:
        if args.json:
            print(json.dumps({"error": f"no node matching {Selector(args).describe()}"},
                             ensure_ascii=False))
        args._flow_error = redact_text(f"no node matching {Selector(args).describe()}")
        print(f"MISS: no node matching {Selector(args).describe()}", file=sys.stderr)
        _print_similar(_nodes, getattr(Selector(args), "label", None))
        _print_dialog_hint(_nodes)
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


def _expect_after(args, serial, log):
    """Shared --expect handling; returns 0 ok / 1 failed."""
    esc = selector_namespace(
        label=args.expect,
        exact=args.expect_exact,
        regex=args.expect_regex,
        case_sensitive=args.case_sensitive,
    )
    ok, _ = wait_match(serial, Selector(esc), args.expect_timeout, 0.5)
    if ok:
        print(f"expect ok: {args.expect!r} present")
        log.write(f"expect {args.expect!r} -> ok")
        return 0
    print(f"EXPECT FAILED: {args.expect!r} not present after {args.expect_timeout}s", file=sys.stderr)
    args._flow_error = redact_text(f"expect {args.expect!r} not present after {args.expect_timeout}s")
    log.write(f"expect {args.expect!r} -> failed")
    return 1


def _tap_at(args, serial, log, x, y):
    """Raw-coordinate tap tail shared by --xy and positional X Y.
    Callers warn first (_warn_inert_coord; positional also probes label
    collision) — dry-run here intentionally does not print the selector
    path's '--expect skipped' warning. tap_center is called by global
    name so selftest stubs keep intercepting it."""
    if args.dry_run:
        print(f"would tap raw ({x},{y})")
        return 0
    tap_center(serial, (x, y, x, y), hide_ime=not getattr(args, "no_hide_ime", False))
    print(f"tapped raw ({x},{y})")
    log.write(f"tap xy ({x},{y})")
    if args.expect:
        return _expect_after(args, serial, log)
    return 0


def cmd_tap(args, serial, log):
    if args.xy:
        _warn_inert_coord(args)
        return _tap_at(args, serial, log, args.xy[0], args.xy[1])
    target = args.target
    if len(target) == 2 and all(t.lstrip("-").isdigit() for t in target):
        _warn_inert_coord(args)
        joined = " ".join(target)
        _, _, label_hits = selector_env(serial, Selector(selector_namespace(label=joined)))
        if label_hits:
            print(
                f"warning: coordinates {joined!r} also match a visible label; "
                f"tapping the coordinates. Use --xy to skip this check.",
                file=sys.stderr,
            )
        return _tap_at(args, serial, log, int(target[0]), int(target[1]))
    if target:
        args.label = " ".join(target)
    _warn_id_label(args)
    _warn_expect_flags(args)
    sel = Selector(args)
    if not sel.label and sel.rid is None:
        print("tap needs a label, X Y, or --xy X Y", file=sys.stderr)
        return 2
    last_reason = ""
    _narrowed = sel.nth is not None or sel.topmost or sel.bottommost \
        or sel.leftmost or sel.rightmost
    for attempt in range(1, max(1, args.retry) + 1):
        _nodes, parent, hits = selector_env(serial, sel, verbose=args.verbose)
        if hits:
            elem, n = hits[0]
            bounds = clicked_elem(elem, parent, n)
            x, y = (bounds[0] + bounds[2]) // 2, (bounds[1] + bounds[3]) // 2
            if len(hits) > 1 and not _narrowed:
                if getattr(args, "strict", False):
                    msg = (f"{len(hits)} matches for {sel.describe()} (strict); "
                           f"use --nth/--exact or a position flag")
                    args._flow_error = redact_text(msg)
                    print(f"MISS: {msg}", file=sys.stderr)
                    log.write(f"tap {sel.describe()} -> strict miss ({len(hits)} matches)")
                    return 1
                print(f"warning: {len(hits)} matches for {sel.describe()}; "
                      f"tapping first at ({x},{y}) — use --strict/--nth/--exact "
                      f"to disambiguate", file=sys.stderr)
            if args.dry_run:
                # Contract: _warn_expect_flags already emitted the dry-run warning (V1-1).
                print(f"would tap {node_line(n)} at ({x},{y})")
                return 0
            tap_center(serial, bounds, hide_ime=not getattr(args, "no_hide_ime", False))
            print(f"tapped {sel.describe()} at ({x},{y})")
            log.write(f"tap {sel.describe()} -> ({x},{y}) attempt {attempt}")
            if args.expect:
                return _expect_after(args, serial, log)
            return 0
        last_reason = f"no node matching {sel.describe()}"
        if attempt < args.retry:
            time.sleep(args.retry_delay)
    args._flow_error = redact_text(last_reason)
    print(f"MISS: {last_reason}", file=sys.stderr)
    _print_similar(locals().get("_nodes") or [], sel.label)
    _print_dialog_hint(locals().get("_nodes") or [])
    log.write(f"tap {sel.describe()} -> miss")
    return 1


def cmd_wait(args, serial, log, want_gone=False):
    if not _require_selector(args, "wait-gone" if want_gone else "wait"):
        return 2
    _warn_id_label(args)
    ok, hit = wait_match(
        serial, Selector(args), args.timeout, args.interval,
        want_gone=want_gone, verbose=args.verbose,
    )
    verb = "wait-gone" if want_gone else "wait"
    if not ok:
        want = "disappear" if want_gone else "appear"
        print(f"TIMEOUT: {Selector(args).describe()} did not {want} within {args.timeout}s", file=sys.stderr)
        args._flow_error = redact_text(
            f"{Selector(args).describe()} did not {want} within {args.timeout}s")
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
    deadline = time.monotonic() + timeout_s
    last_hash = None
    stable = 0
    final_xml = None
    last_reason = ""
    while time.monotonic() < deadline:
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
        args._flow_error = redact_text(f"UI never stabilized within {args.timeout}s")
        log.write("wait-stable -> timeout")
        return 1
    if args.save:
        try:
            with open(args.save, "w", encoding="utf-8") as fh:
                fh.write(redact_text(xml))
        except OSError as exc:
            raise AdbError(f"cannot save tree to {args.save!r}: {exc}")
        print(f"tree saved to {args.save}")
    log.write("wait-stable -> ok")
    return 0


def cmd_scroll_to(args, serial, log):
    if not _require_selector(args, "scroll-to"):
        return 2
    _warn_id_label(args)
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
    args._flow_error = redact_text(
        f"{sel.describe()} not found after {args.max_swipes} swipe(s)")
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
    # Do not echo the typed value: it may be a password or token, and stdout
    # ends up in transcripts/logs. Evidence receipts redact argv as well.
    print("typed text")
    return True


_NON_EDITABLE_MARKERS = ("Button", "Switch", "CheckBox", "RadioButton",
                         "SeekBar", "Spinner")


def _has_focused_field(serial):
    """True when a focused editable node exists. Dump failures raise
    AdbError (exit 2) -- a precondition failure, never a silent green."""
    nodes, _parent, _hits = selector_env(serial, Selector(selector_namespace()))
    for _, n in nodes:
        if not n.focused:
            continue
        if any(m in n.klass for m in _NON_EDITABLE_MARKERS):
            continue
        if "EditText" in n.klass or "TextField" in n.klass or n.focusable:
            return True
    return False


def cmd_text(args, serial, log):
    if getattr(args, "into", None) == "":
        raise AdbError("--into must not be empty")
    value = " ".join(args.value)
    if args.into:
        esc = selector_namespace(label=args.into)
        _, parent, hits = selector_env(serial, Selector(esc))
        if not hits:
            args._flow_error = redact_text(f"no node matching --into {args.into!r}")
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
    else:
        if args.no_settle:
            print("warning: --no-settle only applies with --into; ignored here",
                  file=sys.stderr)
        if not _has_focused_field(serial):
            print("ERROR: no focused text field; tap the field first or pass --into LABEL",
                  file=sys.stderr)
            return 2
    if args.clear:
        do_clear(serial, TEXT_ESCAPE_LIMIT)
    if not send_text(serial, value):
        return 2
    log.write("text -> typed")
    return 0


def cmd_clear(args, serial, log):
    if not _has_focused_field(serial):
        print("ERROR: no focused text field; tap the field first", file=sys.stderr)
        return 2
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
        if args.distance is not None or args.no_hide_ime:
            print("warning: --distance/--no-hide-ime are ignored for coordinate swipes",
                  file=sys.stderr)
        x1, y1, x2, y2 = (int(c) for c in coords)
        adb(serial, ["shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(args.duration)])
        time.sleep(0.6)
    else:
        print("swipe takes up|down|left|right or X1 Y1 X2 Y2", file=sys.stderr)
        return 2
    print(f"swiped ({x1},{y1}) -> ({x2},{y2})")
    log.write(f"swipe ({x1},{y1})->({x2},{y2})")
    return 0


def _png_chunks(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AdbError("not a PNG image")
    pos = 8
    while pos + 8 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        ctype = data[pos + 4:pos + 8]
        yield ctype, data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IEND":
            break


def _png_encode(width, height, rows):
    """Encode RGBA rows (bytes per row, no filter prefix) as a PNG."""
    import struct
    import zlib

    def chunk(ctype, payload):
        return (struct.pack(">I", len(payload)) + ctype + payload
                + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def scale_png(data, scale):
    """Downscale an 8-bit non-interlaced PNG (types 0/2/4/6) nearest-neighbour.
    Stdlib-only (zlib); Android screencaps are RGBA8. Returns PNG bytes."""
    import struct
    import zlib

    channels = {0: 1, 2: 3, 4: 2, 6: 4}
    width = height = bitdepth = colortype = interlace = None
    idat = b""
    for ctype, payload in _png_chunks(data):
        if ctype == b"IHDR":
            (width, height, bitdepth, colortype, _comp, _filt,
             interlace) = struct.unpack(">IIBBBBB", payload[:13])
        elif ctype == b"IDAT":
            idat += payload
    if width is None or bitdepth != 8 or colortype not in channels or interlace:
        raise AdbError("unsupported PNG for --scale (need 8-bit non-interlaced screenshot)")
    try:
        raw = zlib.decompress(idat)
    except zlib.error as exc:
        raise AdbError(f"cannot decode screenshot PNG: {exc}")
    bpp = channels[colortype]
    stride = width * bpp
    rows = []
    prev = bytearray(stride)
    pos = 0
    for _y in range(height):
        ftype = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + (left + prev[i]) // 2) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pred) & 0xFF
        elif ftype != 0:
            raise AdbError("unsupported PNG filter type")
        rows.append(bytes(line))
        prev = line
    out_w = max(1, round(width * scale))
    out_h = max(1, round(height * scale))
    out_rows = []
    for oy in range(out_h):
        src = rows[min(height - 1, int(oy / scale))]
        row = bytearray()
        for ox in range(out_w):
            sx = min(width - 1, int(ox / scale)) * bpp
            px = src[sx:sx + bpp]
            if colortype == 6:
                row += px
            elif colortype == 2:
                row += px + b"\xff"
            elif colortype == 4:
                row += bytes((px[0], px[0], px[0], px[1]))
            else:
                row += bytes((px[0], px[0], px[0], 255))
        out_rows.append(bytes(row))
    return _png_encode(out_w, out_h, out_rows)


def screencap(serial, name, scale=None):
    """Capture the screen to <name>.png, creating parent dirs. Returns the path.

    Bytes are captured before the file is opened, so a failed/timeout capture
    never leaves a truncated .png behind, and timeouts or a missing adb are
    reported as AdbError (exit 2), not tracebacks.
    """
    path = name if name.lower().endswith(".png") else name + ".png"
    parent = os.path.dirname(path)
    if parent:
        try:
            os.makedirs(parent, exist_ok=True)
        except OSError as exc:
            raise AdbError(f"cannot create screenshot dir {parent!r}: {exc}")
    try:
        cp = subprocess.run(
            adb_cmd(serial) + ["exec-out", "screencap", "-p"],
            capture_output=True, check=False,
            timeout=60,
        )
    except subprocess.TimeoutExpired:
        raise AdbError("screencap timed out after 60s")
    except OSError:
        raise AdbError("adb not found or not executable (set the ADB env var if it is not on PATH)")
    if cp.returncode != 0:
        raise AdbError("screencap failed")
    if not (cp.stdout or b"").startswith(b"\x89PNG\r\n\x1a\n"):
        raise AdbError("screencap produced no valid PNG image")
    data = cp.stdout or b""
    if scale is not None:
        data = scale_png(data, scale)  # before opening the file: no truncated PNG
    try:
        with open(path, "wb") as fh:
            fh.write(data)
    except OSError as exc:
        raise AdbError(f"cannot write screenshot {path!r}: {exc}")
    return path


def cmd_shot(args, serial, log):
    path = screencap(serial, args.name, scale=getattr(args, "scale", None))
    print(f"saved {path}")
    if getattr(args, "receipt", False):
        receipt_path = (path[:-4] if path.lower().endswith(".png") else path) \
            + ".receipt.json"
        try:
            with _private_open(receipt_path) as fh:
                json.dump({
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "cmd": "shot",
                    "path": path,
                    "serial": serial or "default",
                    "scale": getattr(args, "scale", None),
                }, fh, ensure_ascii=False, indent=2)
        except OSError as exc:
            raise AdbError(f"cannot write receipt {receipt_path!r}: {exc}")
        print(f"receipt {receipt_path}")
    log.write(f"shot {path}")
    return 0


def _parity_hint():
    """Opt-in (TAM_PARITY_HINT=1) one-line reminder when switching drivers
    mid-session: same verb names, different semantics (beta B-02)."""
    if os.environ.get("TAM_PARITY_HINT", "").strip().lower() in ("1", "true", "yes"):
        print("parity reminder: wait=presence|visibility, scroll-to loop|one-shot, "
              "--id resource-id|CSS, multi-match first|strict — see "
              "docs/uitap.md and docs/webtap.md", file=sys.stderr)


def parse_notification_counts(text):
    """Count notification records per package from dumpsys/cmd output.
    Records start at 'NotificationRecord(... pkg=<pkg> ...' in dumpsys;
    `cmd notification list` carries the same marker per line."""
    counts = {}
    for block in re.split(r"(?=NotificationRecord\()", text or ""):
        if not block.startswith("NotificationRecord("):
            continue
        m = re.search(r"\bpkg=([^\s,]+)", block)
        if m:
            counts[m.group(1)] = counts.get(m.group(1), 0) + 1
    return counts


def cmd_notifications(args, serial, log):
    """Read-only notification shade census (count/list by app)."""
    texts = []
    for argv in (["shell", "cmd", "notification", "list"],
                 ["shell", "dumpsys", "notification"]):
        cp = adb(serial, argv, check=False)
        if cp.returncode == 0 and (cp.stdout or "").strip():
            texts.append(cp.stdout or "")
            if "NotificationRecord(" in texts[-1]:
                break
    if not texts:
        raise AdbError("cannot read notifications (dumpsys unavailable on this device)")
    counts = parse_notification_counts(texts[0])
    for extra in texts[1:]:
        for pkg, n in parse_notification_counts(extra).items():
            counts[pkg] = max(counts.get(pkg, 0), n)
    if getattr(args, "package", None):
        counts = {k: v for k, v in counts.items() if k == args.package}
    total = sum(counts.values())
    if getattr(args, "list", False):
        shown = 0
        for line in texts[0].splitlines():
            if "NotificationRecord(" in line and shown < 100:
                print(redact_text(line.strip()[:160]))
                shown += 1
    print(f"notifications total: {total}")
    for pkg in sorted(counts, key=lambda p: (-counts[p], p)):
        print(f"  {pkg}: {counts[pkg]}")
    log.write(f"notifications -> {total}")
    return 0


def cmd_shell(args, serial, log):
    words = [str(w) for w in (getattr(args, "command", None) or [])]
    cp = adb(serial, ["shell"] + words, timeout=120, check=False)
    out = redact_text(cp.stdout or "")
    err = redact_text(cp.stderr or "")
    if out:
        sys.stdout.write(out if out.endswith("\n") else out + "\n")
    if err:
        sys.stderr.write(err if err.endswith("\n") else err + "\n")
    if cp.returncode != 0:
        args._flow_error = f"shell exit {cp.returncode}"
        log.write(f"shell -> exit {cp.returncode}")
        return 1
    log.write("shell -> ok")
    return 0


def cmd_screen(args, serial, log):
    w, h = screen_size(serial)
    cp = adb(serial, ["shell", "wm", "density"], check=False)
    density = (cp.stdout or "").strip().splitlines()[-1:] or [""]
    print(f"size {w}x{h} | {density[0]}")
    log.write(f"screen {w}x{h}")
    return 0


def validate_step_semantics(args):
    """Semantic checks beyond argparse, shared by flow preflight.
    Raises AdbError with a value-free reason."""
    cmd = args.cmd
    if cmd in ("version", "selftest"):
        raise AdbError(f"{cmd} is not a flow step")
    if cmd == "shell" and (not getattr(args, "command", None)
                           or any(str(w) == "" for w in args.command)):
        raise AdbError("shell needs a non-empty command (shell <command...>)")
    if cmd in ("find", "wait", "wait-gone", "scroll-to") and not _has_selector(args):
        raise AdbError(f"{cmd} needs a label or --id selector")
    if getattr(args, "label", None) == "":
        raise AdbError(f"{cmd} selector must not be empty")
    if cmd in ("find", "wait", "wait-gone", "scroll-to") \
            and (getattr(args, "label", None) or "").startswith("-"):
        raise AdbError(f"{cmd} label must not start with '-' (it would parse as a flag)")
    if getattr(args, "nth", None) is not None and args.nth < 0:
        raise AdbError("--nth must be >= 0")
    if getattr(args, "id", None) == "" or getattr(args, "package", None) == "":
        raise AdbError("selector option must not be empty (--id/--package)")
    if cmd == "tap" and getattr(args, "expect", None) == "":
        raise AdbError("--expect must not be empty")
    if cmd == "text" and " ".join(args.value or []) == "":
        raise AdbError("text value must not be empty")
    if getattr(args, "regex", False):
        # Runtime gives --id priority over the label; compile the pattern
        # that will actually run.
        _pat = getattr(args, "id", None) if getattr(args, "id", None) is not None \
            else getattr(args, "label", None)
        if _pat:
            try:
                re.compile(_pat)
            except re.error as exc:
                raise AdbError(f"bad regex: {exc}")
    if cmd == "tap" and getattr(args, "expect_regex", False) and getattr(args, "expect", None):
        try:
            re.compile(args.expect)
        except re.error as exc:
            raise AdbError(f"bad regex: {exc}")
    # Negative numeric flags are usage errors (never sleep(-x) tracebacks)
    for _attr, _label in (("timeout", "--timeout"), ("interval", "--interval"),
                          ("expect_timeout", "--expect-timeout"),
                          ("retry_delay", "--retry-delay")):
        _v = getattr(args, _attr, None)
        if _v is not None and _v < 0:
            raise AdbError(f"{_label} must be >= 0")
    if getattr(args, "interval", None) == 0:
        raise AdbError("--interval must be > 0 (0 would busy-poll the device)")
    if cmd == "tap" and getattr(args, "retry", 1) < 1:
        raise AdbError("--retry must be >= 1")
    if cmd == "wait-stable" and getattr(args, "rounds", 1) < 1:
        raise AdbError("--rounds must be >= 1")
    if cmd == "text" and getattr(args, "into", None) == "":
        raise AdbError("--into must not be empty")
    if cmd == "shot" and not getattr(args, "name", None):
        raise AdbError("shot name must not be empty")
    if cmd == "shot" and getattr(args, "scale", None) is not None \
            and not (0 < args.scale <= 1):
        raise AdbError("--scale must be in (0, 1]")
    if cmd == "tap" and getattr(args, "target", None) \
            and " ".join(args.target).startswith("-"):
        raise AdbError("tap label must not start with '-' (it would parse as a flag)")
    if cmd == "text" and any(str(v).startswith("--") for v in (args.value or [])):
        raise AdbError("text value must not start with '--' (it would parse as a flag)")
    if cmd == "scroll-to" and getattr(args, "max_swipes", 0) < 0:
        raise AdbError("--max must be >= 0")
    if cmd == "swipe":
        if getattr(args, "distance", None) is not None and args.distance < 0:
            raise AdbError("--distance must be >= 0")
        if getattr(args, "duration", 0) < 0:
            raise AdbError("--duration must be >= 0")
    if cmd == "tap" and not getattr(args, "xy", None) and not getattr(args, "target", None) \
            and getattr(args, "label", None) is None and getattr(args, "id", None) is None:
        raise AdbError("tap needs a label, X Y, or --xy X Y")
    if cmd == "tap" and getattr(args, "target", None) \
            and " ".join(args.target) == "":
        raise AdbError("tap target must not be empty")
    if cmd == "key":
        name = args.name.upper()
        if name not in KEYCODES and not name.lstrip("-").isdigit():
            raise AdbError(f"unknown key {args.name!r}")
    if cmd == "swipe":
        coords = args.coords
        ok = (len(coords) == 1 and coords[0] in ("up", "down", "left", "right")) or \
             (len(coords) == 4 and all(c.lstrip("-").isdigit() for c in coords))
        if not ok:
            raise AdbError("swipe takes up|down|left|right or X1 Y1 X2 Y2")
    if cmd == "text":
        if any(ord(ch) > 127 for ch in " ".join(args.value)):
            raise AdbError("text value is not ASCII (adb input text cannot type it)")


def _flow_argparse_reason(captured):
    """One-line, value-scrubbed reason from captured argparse stderr."""
    text = redact_text(captured or "")
    text = re.sub(r"'[^']*'", "'…'", text)
    lines = [ln.strip() for ln in text.splitlines() if "error:" in ln]
    if not lines:
        return "rejected by the argument parser (see flow --help)"
    line = lines[-1]
    line = line[line.index("error:"):]
    def _scrub_unrecognized(m):
        toks = [t if t.startswith("-") else "…" for t in m.group(2).split()]
        return m.group(1) + " ".join(toks)
    line = re.sub(r"(unrecognized arguments:\s*)(.*)", _scrub_unrecognized, line)
    return line[:160]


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
        raise AdbError("flow step must be an object with 'cmd' (keys: "
                       + ", ".join(sorted(str(k) for k in step)) + ")"
                       if isinstance(step, dict) else
                       "flow step must be an object with 'cmd'")
    cmd = str(step["cmd"]).strip().lower().replace("_", "-")
    if cmd == "shell" and "command" in step:
        _cmdval = step["command"]
        if (not isinstance(_cmdval, list) or not _cmdval
                or any(not isinstance(w, str) or w == "" for w in _cmdval)):
            raise AdbError("shell command must be a non-empty list of non-empty strings")
    argv = [cmd]
    positional = FLOW_POSITIONAL.get(cmd)
    if cmd == "tap" and positional not in step and "target" in step:
        positional = "target"  # friendly alias for the label positional
    if cmd == "swipe" and "coords" not in step and "direction" in step:
        step = dict(step, coords=[step["direction"]])  # shared step-reference key
        step.pop("direction", None)
    for key, value in step.items():
        if key == "cmd" or key.startswith("_") or key in ("note", "comment"):
            continue
        if key == positional:
            if value is None:
                raise AdbError(f"flow step positional {key!r} must not be null")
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
    return {"step": number, "cmd": argv[0] if argv else "?", "argv": redact_argv(argv),
            "exit": 2, "duration_s": 0.0, "dir": f"step-{number:02d}"}


def _point_latest(root):
    """Point <evidence_dir>/latest-flow at this run (human reviewer aid)."""
    try:
        link = os.path.join(os.path.dirname(root), "latest-flow")
        if os.path.islink(link) or os.path.isfile(link):
            os.unlink(link)
        os.symlink(os.path.basename(root), link)
    except OSError:
        pass


def write_flow_summary(root, index, steps_total, duration, flow_path, serial, env=None):
    payload = {
        "flow": flow_path,
        "environment": env or {"tool": f"uitap {VERSION}",
                               "serial": serial or "default"},
        "serial": serial or "default",
        "steps_total": steps_total,
        "steps_run": len(index),
        "passed": sum(1 for e in index if e["exit"] == 0),
        "failed": sum(1 for e in index if e["exit"] != 0),
        "duration_s": round(duration, 2),
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "steps": index,
    }
    with _private_open(os.path.join(root, "index.json")) as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    if payload["failed"]:
        verdict = (f"FAILED at step {index[-1]['step']} of {steps_total} "
                   f"({payload['passed']}/{payload['steps_run']} run steps passed)")
    else:
        verdict = f"passed {payload['passed']}/{steps_total} steps"
    def md_cell(text):
        return (" ".join(str(text).splitlines())
                .replace("`", "'").replace("|", "\\|"))

    lines = [
        "# Android acceptance notes",
        "",
        f"Flow: `{md_cell(os.path.basename(str(flow_path)))}`",
        f"Device: `{serial or 'default'}`",
        "Environment: `" + md_cell(", ".join(
            f"{k}={v}" for k, v in payload["environment"].items() if v is not None)) + "`",
        f"Verdict: {verdict} | {payload['duration_s']}s | {payload['ts']}",
        "",
        "Harness artifacts: to be filled by the human reviewer (adb + uiautomator).",
        "",
        "| # | Command | Exit | Duration (s) | Evidence | Error |",
        "|---|---|---|---|---|---|",
    ]
    for entry in index:
        command = md_cell(" ".join(entry.get("argv") or [entry["cmd"]]))
        lines.append(
            f"| {entry['step']} | `{command}` | {entry['exit']} "
            f"| {entry['duration_s']} | {entry['dir']}/ | {md_cell(entry.get('error') or '')} |"
        )
    lines.append("")
    with _private_open(os.path.join(root, "TEST_NOTES.md")) as fh:
        fh.write("\n".join(lines))


def _flow_fail(root, number, argv, reason, total, started, flow_file, serial, log, line, log_line, env=None):
    """Write the step receipt + flow summary for an early (pre-run) failure."""
    failed = _failed_entry(number, argv)
    failed["error"] = reason
    os.makedirs(os.path.join(root, f"step-{number:02d}"), exist_ok=True)
    try:
        with _private_open(os.path.join(root, f"step-{number:02d}", "receipt.json")) as fh:
            json.dump(failed, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    try:
        write_flow_summary(root, [failed], total, time.monotonic() - started, flow_file, serial, env=env)
    except OSError as exc:
        print(f"warning: flow summary failed: {exc}", file=sys.stderr)
    _point_latest(root)
    print(f"{line} | evidence: {root}")
    log.write(log_line)
    return 2


def cmd_flow(args, serial, log):
    parser = build_parser()
    files = [args.file] if isinstance(args.file, str) else list(args.file or [])
    if not files:
        print("ERROR: flow needs at least one JSON file", file=sys.stderr)
        return 2

    def _new_root():
        root = os.path.join(
            EVIDENCE_DIR,
            unique_dir(EVIDENCE_DIR, time.strftime("flow-%Y%m%d-%H%M%S")),
        )
        try:
            os.makedirs(root, exist_ok=True)
        except OSError as exc:
            raise AdbError(f"cannot create evidence dir {root!r}: {exc}")
        return root

    def _base_env():
        return {"tool": f"uitap {VERSION}", "serial": serial or "default",
                "device_model": None, "android": None, "sdk": None,
                "app_package": None}

    # Contract: validate EVERY file and EVERY step before executing any flow (D256).
    prepared = []
    for flow_file in files:
        started = time.monotonic()
        env = _base_env()
        try:
            steps = load_flow(flow_file)
        except AdbError as exc:
            reason = redact_text(str(exc))
            print(f"ERROR: {reason}", file=sys.stderr)
            return _flow_fail(_new_root(), 1, [], reason, 1, started, flow_file,
                              serial, log, "flow FAILED (invalid flow file)",
                              f"{os.path.basename(str(flow_file))}: flow FAILED (invalid flow file)",
                              env=env)
        parsed_steps = []
        for number, step in enumerate(steps, 1):
            argv = []
            reason = None
            step_args = None
            _cap = io.StringIO()
            try:
                argv = step_argv(step)
                with contextlib.redirect_stderr(_cap):
                    step_args = parser.parse_args(argv)
            except AdbError as exc:
                reason = redact_text(str(exc))
            except SystemExit:
                reason = _flow_argparse_reason(_cap.getvalue())
            if reason is None and step_args is not None and step_args.cmd == "flow":
                reason = "nested flow is not supported"
            if reason is None:
                try:
                    validate_step_semantics(step_args)
                except AdbError as exc:
                    reason = redact_text(str(exc))
            if reason is not None:
                shown = redact_argv(argv) if argv else (
                    "keys=" + ",".join(sorted(str(k) for k in step)) if isinstance(step, dict)
                    else type(step).__name__)
                print(f"ERROR: step {number}: invalid step {shown}: {reason}", file=sys.stderr)
                return _flow_fail(
                    _new_root(), number, argv, reason, len(steps), started,
                    flow_file, serial, log,
                    f"flow FAILED at step {number} of {len(steps)} (0/1 run steps passed)",
                    f"{os.path.basename(str(flow_file))}: flow FAILED at step {number} (invalid step)",
                    env=env)
            parsed_steps.append((argv, step_args))
        app_pkg = next((getattr(a, "package", None) for _, a in parsed_steps
                        if getattr(a, "package", None)), None)
        prepared.append((flow_file, parsed_steps, app_pkg, len(steps)))

    env_base = _base_env()
    try:
        serial = resolve_serial(serial)
        env_base["serial"] = serial or "default"
        try:
            env_base["device_model"] = (adb(serial, ["shell", "getprop", "ro.product.model"]) or "").strip() or None
            env_base["android"] = (adb(serial, ["shell", "getprop", "ro.build.version.release"]) or "").strip() or None
            env_base["sdk"] = (adb(serial, ["shell", "getprop", "ro.build.version.sdk"]) or "").strip() or None
        except Exception:
            pass
    except AdbError as exc:
        reason = redact_text(f"cannot resolve device: {exc}")
        print(f"ERROR: {reason}", file=sys.stderr)
        first_file, _steps, _pkg, first_total = prepared[0]
        return _flow_fail(_new_root(), 1, [], reason, first_total, time.monotonic(),
                          first_file, serial, log,
                          f"flow FAILED at step 1 of {first_total} (0/1 run steps passed)",
                          "flow FAILED (cannot resolve device)", env=env_base)

    rc_total = 0
    for flow_file, parsed_steps, app_pkg, nsteps in prepared:
        started = time.monotonic()
        root = _new_root()
        env = dict(env_base)
        env["app_package"] = app_pkg
        index = []
        combined = 0
        for number, (argv, step_args) in enumerate(parsed_steps, 1):
            step_dir = os.path.join(root, f"step-{number:02d}")
            if getattr(step_args, "serial", None) and step_args.serial != getattr(args, "serial", None):
                print(f"warning: step {number}: -s/--serial overridden by the flow-level serial",
                      file=sys.stderr)
            if getattr(step_args, "verbose", False) and not getattr(args, "verbose", False):
                print(f"warning: step {number}: --verbose overridden by the flow-level value",
                      file=sys.stderr)
            if getattr(step_args, "log", None) and step_args.log != getattr(args, "log", None):
                print(f"warning: step {number}: --log overridden by the flow-level value",
                      file=sys.stderr)
            step_args.verbose = args.verbose
            step_args.log = args.log
            if step_args.cmd == "shot":
                os.makedirs(step_dir, exist_ok=True)
                step_args.name = step_path(step_dir, step_args.name)
            elif step_args.cmd == "wait-stable" and getattr(step_args, "save", None):
                os.makedirs(step_dir, exist_ok=True)
                step_args.save = step_path(step_dir, step_args.save)
            step_start = time.monotonic()
            rc = run_command(step_args, serial, log)
            duration = time.monotonic() - step_start
            try:
                os.makedirs(step_dir, exist_ok=True)
                screenshot_ok = False
                if step_args.cmd != "shot":
                    try:
                        screencap(serial, os.path.join(step_dir, "screenshot"))
                        screenshot_ok = True
                    except AdbError as exc:
                        print(f"warning: step {number} screenshot failed: {exc}",
                              file=sys.stderr)
                        log.write(f"{os.path.basename(str(flow_file))}: step {number} screenshot failed")
                receipt = {
                    "step": number,
                    "cmd": step_args.cmd,
                    "argv": redact_argv(argv),
                    "exit": rc,
                    "duration_s": round(duration, 2),
                    "serial": serial or "default",
                    "screenshot": screenshot_ok,
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "evidence": sorted(
                        f for f in os.listdir(step_dir) if f != "receipt.json"
                    ),
                }
                with _private_open(os.path.join(step_dir, "receipt.json")) as fh:
                    json.dump(receipt, fh, ensure_ascii=False, indent=2)
            except OSError as exc:
                print(f"warning: step evidence failed: {exc}", file=sys.stderr)
            _entry = {
                "step": number, "cmd": step_args.cmd, "argv": redact_argv(argv),
                "exit": rc, "duration_s": round(duration, 2),
                "dir": f"step-{number:02d}",
            }
            if rc != 0:
                _entry["error"] = getattr(step_args, "_flow_error", None) or f"exit {rc}"
            index.append(_entry)
            if rc != 0:
                combined = rc
                break
        try:
            write_flow_summary(root, index, nsteps,
                               time.monotonic() - started, flow_file, serial, env=env)
        except OSError as exc:
            print(f"warning: flow summary failed: {exc}", file=sys.stderr)
        passed = sum(1 for e in index if e["exit"] == 0)
        if combined == 0:
            verdict = f"flow passed: {passed}/{nsteps} steps"
        else:
            failed_at = index[-1]["step"] if index else 0
            verdict = (f"flow FAILED at step {failed_at} of {nsteps} "
                       f"({passed}/{len(index)} run steps passed)")
        _point_latest(root)
        print(f"{verdict} | evidence: {root}")
        log.write(f"{os.path.basename(str(flow_file))}: {verdict}")
        if combined != 0:
            rc_total = combined
            break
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
    "notifications": cmd_notifications,
    "shell": cmd_shell,
    "screen": cmd_screen,
    "flow": cmd_flow,
}


def _run_selftest():
    """Selftest failures are internal errors: ERROR + exit 2, never a bare
    traceback whose exit 1 impersonates a miss/timeout (ADM-19)."""
    try:
        selftest()
    except AssertionError as exc:
        print(f"ERROR: selftest failed: {exc}", file=sys.stderr)
        return 2
    return 0


def run_command(args, serial, log):
    if args.cmd == "version":
        print(f"uitap {VERSION}")
        return 0
    if args.cmd == "selftest":
        return _run_selftest()
    fn = DISPATCH.get(args.cmd)
    if fn is None:
        print(f"ERROR: unknown command {args.cmd!r}", file=sys.stderr)
        return 2
    try:
        # Standalone runs get the same semantic checks as flow preflight:
        # negative numerics etc. are usage errors (exit 2), never rc 0/1.
        validate_step_semantics(args)
        return fn(args, serial, log)
    except (AdbError, ValueError) as exc:
        msg = redact_text(str(exc))
        try:
            args._flow_error = msg
        except Exception:
            pass
        print(f"ERROR: {msg}", file=sys.stderr)
        if getattr(args, "json", False) and args.cmd in ("find", "dump-labels"):
            print(json.dumps({"error": msg}, ensure_ascii=False))
        log.write(f"error: {msg}")
        return 2


def _parse_args_redacted(parser, argv):
    """Contract: redact argparse error text so misspelled flags never echo secrets (F3-01)."""
    import contextlib
    import io
    buf = io.StringIO()
    try:
        with contextlib.redirect_stderr(buf):
            return parser.parse_args(argv)
    except SystemExit:
        err = redact_text(buf.getvalue())
        if err:
            sys.stderr.write(err)
        raise


def serve_response(rc, out_text, err_text):
    return json.dumps({"exit": rc, "stdout": redact_text(out_text or ""),
                       "stderr": redact_text(err_text or "")}, ensure_ascii=False)


def serve_loop(stdin, stdout, parser):
    """Persistent JSON-lines loop: request {"argv": [...]}, response {exit,stdout,stderr} (D235)."""
    import contextlib
    import io
    for raw in stdin:
        line = raw.strip()
        if not line:
            continue
        out_buf, err_buf = io.StringIO(), io.StringIO()
        rc = 2
        try:
            req = json.loads(line)
            argv = req.get("argv") if isinstance(req, dict) else None
            if not isinstance(argv, list) or not argv \
                    or not all(isinstance(a, str) for a in argv):
                raise ValueError('request must be {"argv": ["cmd", ...]}')
            try:
                with contextlib.redirect_stderr(err_buf):
                    args = parser.parse_args(argv)
            except SystemExit:
                rc = 2
                stdout.write(serve_response(rc, "", err_buf.getvalue()) + "\n")
                stdout.flush()
                continue
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                if args.cmd in ("version", "selftest", "flow"):
                    rc = run_command(args, None, Logger(None))
                else:
                    try:
                        serial = resolve_serial(args.serial)
                        rc = run_command(args, serial, Logger(None))
                    except AdbError as exc:
                        print(f"ERROR: {redact_text(str(exc))}", file=sys.stderr)
                        rc = 2
        except (json.JSONDecodeError, ValueError) as exc:
            rc = 2
            err_buf.write(str(exc))
        stdout.write(serve_response(rc, out_buf.getvalue(), err_buf.getvalue()) + "\n")
        stdout.flush()
    return 0


def main():
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    _parity_hint()
    # Contract: --selftest aliases the selftest verb (D169).
    _argv = ["selftest" if a == "--selftest" else a for a in sys.argv[1:]]
    args = _parse_args_redacted(build_parser(), _argv)
    log = Logger(args.log)
    if args.cmd == "selftest":
        rc = _run_selftest()
        if rc == 0:
            log.write("selftest -> ok")
        return rc
    if args.cmd == "version":
        print(f"uitap {VERSION}")
        return 0
    if args.cmd == "serve":
        return serve_loop(sys.stdin, sys.stdout, build_parser())
    if args.cmd == "flow":
        # Defer serial resolution into cmd_flow: a malformed flow file must
        # be reported (with evidence) before any adb/device error.
        rc = run_command(args, None, log)
        log.write(f"exit {rc}")
        return rc
    try:
        serial = resolve_serial(args.serial)
    except AdbError as exc:
        print(f"ERROR: {redact_text(str(exc))}", file=sys.stderr)
        log.write(f"error: {exc}")
        return 2
    rc = run_command(args, serial, log)
    log.write(f"exit {rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
