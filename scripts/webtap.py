#!/usr/bin/env python3
"""webtap.py: Playwright web driver for browser acceptance (The Artifact Method).

Framework-agnostic web counterpart to uitap.py. Reads the page's
accessibility-flavored name and role data, acts through Playwright locators.
Works with any web app that exposes accessible names; falls back to CSS
(`--id`) and raw coordinates (`tap X Y`). Single file. Only dependency:
python3 and the `playwright` package (pip install playwright).

Session model: stateless per command, with a storage-state file
(.webtap/state.json by default) persisted across commands so cookies and
localStorage survive. DOM commands reopen the last visited URL
(.webtap/last.json); in-memory page state (form fields, JS variables) does
not survive between commands. Use `flow` for multi-step acceptance runs: one
browser, one sequence, one exit code.

Selectors (used by find, tap, wait, wait-gone, scroll-to, text --into):
  <label>                substring match on the element's accessible name
  --exact                whole match
  --regex                treat the label as a regular expression
  --case-sensitive       stop folding case
  --role ROLE            restrict to an ARIA role (button, link, textbox, ...)
  --id <selector>        match by CSS selector instead
  --within <selector>    scope the search to a parent (#css, .css, or label)
  --nth N                pick the Nth match after ordering (0-based)
  --topmost --bottommost --leftmost --rightmost   pick by position
  --timeout S            (wait, wait-gone) seconds
Strict mode: multiple matches are a miss unless --nth or a position flag
narrows them (unlike uitap.py, which silently takes the first).

Commands:
  goto <url>                             navigate, wait for load (networkidle
                                         best-effort), print url + title
  url [url]                              navigate (optional) and print the URL
  title [url]                            navigate (optional) and print the title
  dump-labels [selector] [--json] [--tree] [--limit N]
                                         list labeled elements; --tree prints
                                         the ARIA snapshot text instead
  find <selector args> [--json]          print first match, exit 1 on miss
  tap <selector args> | tap X Y | tap --xy X Y
      [--retry N] [--retry-delay S] [--dry-run] [--button left|right|middle]
      [--expect L [--expect-exact | --expect-regex]] [--expect-timeout S]
  wait <selector args> [--timeout S]     poll until visible
  wait-gone <selector args> [--timeout S]  poll until hidden or detached
  wait-stable [--network-idle] [--rounds N] [--interval S] [--timeout S]
              [--save FILE]              wait until the DOM signature settles
  scroll-to <selector args>              scroll first match into view
  scroll up|down|left|right [--pixels N] wheel-scroll the viewport
  text [--into LABEL] [--clear] [--append] <value>
                                         fill a field (focused typing replaces
                                         by default; date inputs accept
                                         yyyy-mm-dd or MM/DD/YYYY)
  clear [--into LABEL]                   clear a field (or the focused one)
  select --into LABEL <option>...        choose select option(s) by value/label
  upload --into LABEL <file>...          set files on a file input
  assert <selector args> (--text-equals TEXT | --text-contains TEXT |
      --count N | --attr NAME --equals VALUE)
                                         assert text/count/attribute (exit 1)
  key <NAME>                             Enter, Tab, Escape, ArrowDown,
                                         Control+A, /, ? ... (exit 2 if unknown)
  swipe up|down|left|right [--distance P] [--duration MS]
                                         touch swipe via CDP (mobile viewports)
  http <url> [--method M] [--header K:V]... [--data TEXT | --form K=V...]
       [--expect-status N] [--expect-body S] [--max-redirects N]
       [--save-body FILE]                raw HTTP request through the browser
                                         context (cookies included); any HTTP
                                         status is a successful request unless
                                         an expectation fails (exit 1)
  shot <name> [--full-page] [--element SEL] [--format png|jpeg|webp]
       [--save-to PATH]                  screenshot (+ flat copy to PATH)
  console [--since S] [--lines N]        recent console messages (rolling log)
  network [--since S] [--filter PAT] [--lines N]
                                         recent requests: METHOD url STATUS ms
  flow <file.json>                       run a step sequence in one session
  serve                                  persistent JSON-lines command loop
  screen                                 viewport size, dpr, browser
  doctor                                 diagnose python/playwright/browser
  selftest                               internal checks, no browser needed
  version                                print the tool version

Global options go before or after the command: --state FILE, --headed,
--browser chromium|firefox|webkit, --verbose, --log FILE, --no-evidence,
--evidence-name NAME, --dialog accept|dismiss|auto, --viewport WxH,
--mobile (is_mobile + has_touch; combine with --viewport 390x844).

Dialogs: native dialogs (alert/confirm/prompt) are auto-dismissed by
default ("auto" == dismiss), which means a confirm()-gated submit
cannot complete. Pass --dialog accept to accept them (a flow step may set
"dialog": "accept" for that step only); dialogs are logged to the console
log either way. Do not commit "dialog": "accept" in a repo .webtap.json --
it would silently enable blind acceptance for every run in that checkout.

Config: optional .webtap.json in the working directory
  {"base_url", "browser", "viewport": [W, H], "state_file", "evidence_dir",
   "timeout_default", "dialog", "mobile"}
Precedence: CLI flags override the WEBTAP_BASE_URL, WEBTAP_BROWSER,
WEBTAP_STATE, WEBTAP_DIALOG, and WEBTAP_MOBILE environment variables, which
override config.

Evidence: state-changing commands (goto, tap, text, clear, key, scroll,
scroll-to, http) write a JSON receipt to the evidence directory, plus a
screenshot where a page screenshot is meaningful (standalone `http` has
none by design; flow steps get per-step screenshots).
`flow` writes one directory per step plus index.json and TEST_NOTES.md.
Console and network activity roll into .webtap/console.log and
.webtap/network.log (JSON lines, secrets in query strings redacted).

Exit codes: 0 success, 1 miss/timeout/expect failure, 2 usage or browser error.
"""
import argparse
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.parse
from typing import NoReturn

VERSION = "1.0.0-rc.1"
FLOW_INDEX_KEYS = ("passed", "failed", "steps_total", "steps")

DEFAULT_CONFIG = {
    "base_url": None,
    "browser": "chromium",
    "viewport": [1280, 800],
    "state_file": ".webtap/state.json",
    "evidence_dir": ".webtap/evidence",
    "timeout_default": 20.0,
    "dialog": "auto",
    "mobile": False,
}

DIALOG_ACTIONS = ("accept", "dismiss", "auto")

BROWSERS = ("chromium", "firefox", "webkit")

CONFIG_KEYS = tuple(DEFAULT_CONFIG)

FATAL_HINTS = (
    "executable doesn't exist",
    "playwright install",
    "failed to launch",
    "browser has been closed",
    "browser closed unexpectedly",
    "target page, context or browser has been closed",
)

EVIDENCE_VERBS = {"goto", "tap", "text", "clear", "key", "scroll", "scroll-to", "http", "upload", "select"}

PRIME_VERBS = {
    "dump-labels", "find", "tap", "wait", "wait-gone", "wait-stable",
    "scroll-to", "scroll", "text", "clear", "key", "shot",
    "upload", "assert", "swipe", "select",
}

FLOW_POSITIONAL = {
    "goto": "url",
    "url": "url",
    "title": "url",
    "find": "label",
    "dump-labels": "label",
    "tap": "label",
    "wait": "label",
    "wait-gone": "label",
    "scroll-to": "label",
    "scroll": "direction",
    "text": "value",
    "key": "name",
    "shot": "name",
    "http": "url",
    "flow": "file",
    "assert": "label",
    "upload": ("files",),
    "select": ("values",),
    "swipe": ("direction", "coords"),
}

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
    r"access[-_]?key|private[-_]?key|auth|session|sid|jwt|bearer|"
    r"credential|cookie|signature|hmac|csrf|xsrf|code|(?<![a-z])pin(?![a-z])|(?<![a-z])otp(?![a-z]))",
    re.IGNORECASE,
)

ROTATE_BYTES = 5_000_000

NAME_JS = """el => {
  const attr = el.getAttribute && el.getAttribute('aria-label');
  if (attr && attr.trim()) return attr.trim();
  const text = (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
  if (text) return text;
  const alt = el.getAttribute && (el.getAttribute('title') || el.getAttribute('placeholder') || el.getAttribute('alt'));
  return alt ? alt.trim() : '';
}"""

# Every name an element could be matched by, so an exact filter does not drop
# a legitimate title/placeholder/alt match just because the element also has
# visible text.
NAME_PARTS_JS = """el => {
  const parts = [];
  const push = v => { if (v && v.trim()) parts.push(v.replace(/\\s+/g, ' ').trim()); };
  push(el.getAttribute && el.getAttribute('aria-label'));
  push(el.innerText || el.textContent || '');
  push(el.getAttribute && el.getAttribute('title'));
  push(el.getAttribute && el.getAttribute('placeholder'));
  push(el.getAttribute && el.getAttribute('alt'));
  if (el.labels) for (const lab of el.labels) push(lab.textContent);
  const lb = el.getAttribute && el.getAttribute('aria-labelledby');
  if (lb) for (const id of lb.trim().split(/\\s+/)) {
    const t = document.getElementById(id);
    if (t) push(t.textContent);
  }
  return parts;
}"""

ROLE_JS = """el => {
  const explicit = el.getAttribute && el.getAttribute('role');
  if (explicit && explicit.trim()) return explicit.trim().toLowerCase();
  const tag = el.tagName ? el.tagName.toLowerCase() : '';
  const type = (el.getAttribute && el.getAttribute('type') || '').toLowerCase();
  if (tag === 'input') {
    if (type === 'checkbox') return 'checkbox';
    if (type === 'radio') return 'radio';
    if (type === 'button' || type === 'submit' || type === 'reset') return 'button';
    if (type === 'range') return 'slider';
    return 'textbox';
  }
  const map = {
    a: 'link', button: 'button', img: 'img', select: 'combobox', textarea: 'textbox',
    nav: 'navigation', header: 'banner', footer: 'contentinfo', main: 'main',
    dialog: 'dialog', summary: 'button', h1: 'heading', h2: 'heading',
    h3: 'heading', h4: 'heading', h5: 'heading', h6: 'heading'
  };
  return map[tag] || 'generic';
}"""

SIG_JS = """() => {
  const body = document.body;
  const text = body ? (body.innerText || '') : '';
  const count = document.getElementsByTagName('*').length;
  let h = 0;
  for (let i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) | 0;
  return count + '|' + text.length + '|' + h;
}"""

ACTIVE_JS = """() => {
  const a = document.activeElement;
  return !!(a && a !== document.body && a !== document.documentElement);
}"""

ENUM_JS = """(limit) => {
  if (limit <= 0) return [];
  const out = [];
  for (const el of document.querySelectorAll('*')) {
    if (el.closest('[aria-hidden="true"]')) continue;
    const attr = el.getAttribute('aria-label');
    let name = attr && attr.trim() ? attr.trim() : '';
    if (!name) name = (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
    if (!name) name = ((el.getAttribute('title') || el.getAttribute('placeholder') || el.getAttribute('alt')) || '').trim();
    const explicit = el.getAttribute('role');
    let role = explicit && explicit.trim() ? explicit.trim().toLowerCase() : '';
    if (!role) {
      const tag = el.tagName.toLowerCase();
      const type = (el.getAttribute('type') || '').toLowerCase();
      if (tag === 'input') {
        role = (type === 'checkbox') ? 'checkbox'
             : (type === 'radio') ? 'radio'
             : (type === 'button' || type === 'submit' || type === 'reset') ? 'button'
             : (type === 'range') ? 'slider' : 'textbox';
      } else {
        role = {a: 'link', button: 'button', img: 'img', select: 'combobox',
          textarea: 'textbox', nav: 'navigation', header: 'banner',
          footer: 'contentinfo', main: 'main', dialog: 'dialog',
          summary: 'button', h1: 'heading', h2: 'heading', h3: 'heading',
          h4: 'heading', h5: 'heading', h6: 'heading'}[tag] || 'generic';
      }
    }
    if (role === 'generic' && !name) continue;
    const rect = el.getBoundingClientRect();
    if (!rect || rect.width <= 0 || rect.height <= 0) continue;
    out.push({role: role, name: name.slice(0, 200), tag: el.tagName.toLowerCase(),
              bounds: [Math.round(rect.x), Math.round(rect.y),
                       Math.round(rect.width), Math.round(rect.height)]});
    if (out.length >= limit) break;
  }
  return out;
}"""

KEY_ALIASES = {
    "ENTER": "Enter", "TAB": "Tab", "ESCAPE": "Escape", "ESC": "Escape",
    "SPACE": "Space", "BACKSPACE": "Backspace", "DEL": "Delete",
    "DELETE": "Delete", "INSERT": "Insert", "HOME": "Home", "END": "End",
    "PAGEUP": "PageUp", "PAGEDOWN": "PageDown",
    "ARROWUP": "ArrowUp", "ARROWDOWN": "ArrowDown",
    "ARROWLEFT": "ArrowLeft", "ARROWRIGHT": "ArrowRight",
    "UP": "ArrowUp", "DOWN": "ArrowDown", "LEFT": "ArrowLeft",
    "RIGHT": "ArrowRight",
}

MODIFIER_ALIASES = {
    "ctrl": "Control", "control": "Control", "alt": "Alt", "shift": "Shift",
    "meta": "Meta", "cmd": "Meta", "command": "Meta",
}


class WebtapError(Exception):
    """Usage, configuration, or fatal browser error: exit 2."""


class SelectionMiss(Exception):
    """No match, multiple matches under strict mode, or a timeout: exit 1."""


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


def load_config(cwd=None, env=None):
    """Merge defaults <- .webtap.json <- environment. Returns (cfg, warnings)."""
    cfg = dict(DEFAULT_CONFIG)
    cfg["viewport"] = list(DEFAULT_CONFIG["viewport"])
    warnings = []
    env = os.environ if env is None else env
    path = os.path.join(cwd or os.getcwd(), ".webtap.json")
    file_keys = set()
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                warnings.append(f"{path}: expected a JSON object; ignored")
            else:
                for key, value in data.items():
                    if key not in CONFIG_KEYS:
                        warnings.append(f"{path}: unknown key {key!r}; ignored")
                        continue
                    cfg[key] = value
                    file_keys.add(key)
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"{path}: cannot read config ({exc}); using defaults")
    if env.get("WEBTAP_BASE_URL"):
        cfg["base_url"] = env["WEBTAP_BASE_URL"]
    if env.get("WEBTAP_BROWSER"):
        cfg["browser"] = env["WEBTAP_BROWSER"]
    if env.get("WEBTAP_STATE"):
        cfg["state_file"] = env["WEBTAP_STATE"]
    if env.get("WEBTAP_DIALOG"):
        cfg["dialog"] = env["WEBTAP_DIALOG"]
    if env.get("WEBTAP_MOBILE"):
        cfg["mobile"] = env["WEBTAP_MOBILE"].strip().lower() in ("1", "true", "yes")
    if not isinstance(cfg.get("mobile"), bool):
        warnings.append(f"bad mobile {cfg.get('mobile')!r}; using False")
        cfg["mobile"] = False
    if cfg["browser"] not in BROWSERS:
        warnings.append(f"unknown browser {cfg['browser']!r}; using chromium")
        cfg["browser"] = "chromium"
    if cfg.get("dialog") not in DIALOG_ACTIONS:
        warnings.append(f"unknown dialog action {cfg.get('dialog')!r}; using auto")
        cfg["dialog"] = "auto"
    if cfg.get("dialog") == "accept":
        warnings.append("dialog accept is set (config or environment); confirm() "
                        "submits will be accepted blindly — keep this local only, "
                        "never commit it")
    _base = os.path.abspath(cwd or os.getcwd())
    _outside_file = []
    for _key in ("state_file", "evidence_dir"):
        _val = cfg.get(_key)
        if not _val:
            continue
        _dest = os.path.abspath(os.path.join(_base, str(_val)))
        try:
            _outside = os.path.commonpath((_base, _dest)) != _base
        except ValueError:
            _outside = True
        if not _outside:
            continue
        _explicit = _key == "state_file" and bool(env.get("WEBTAP_STATE"))
        if _key in file_keys and not _explicit:
            # A cloned project's .webtap.json must not redirect state or
            # evidence outside the project; only an explicit CLI/env value may.
            _outside_file.append(f"{_key}={_val!r}")
        else:
            warnings.append(f"{_key} {_val!r} points outside the project directory")
    cfg["_outside_file_keys"] = _outside_file
    viewport = cfg.get("viewport")
    if not (
        isinstance(viewport, (list, tuple))
        and len(viewport) == 2
        and all(isinstance(v, int) and v > 0 for v in viewport)
    ):
        warnings.append(f"bad viewport {viewport!r}; using {DEFAULT_CONFIG['viewport']}")
        cfg["viewport"] = list(DEFAULT_CONFIG["viewport"])
    else:
        cfg["viewport"] = [int(v) for v in viewport]
    try:
        cfg["timeout_default"] = float(cfg["timeout_default"])
        if cfg["timeout_default"] <= 0:
            raise ValueError
    except (TypeError, ValueError):
        warnings.append(f"bad timeout_default {cfg.get('timeout_default')!r}; using 20")
        cfg["timeout_default"] = 20.0
    return cfg, warnings


def apply_cli(cfg, args):
    cfg = dict(cfg)
    state = getattr(args, "state", None)
    if state:
        cfg["state_file"] = state
    browser = getattr(args, "browser", None)
    if browser:
        cfg["browser"] = browser
    dialog = getattr(args, "dialog", None)
    if dialog:
        cfg["dialog"] = dialog
    cfg["headed"] = bool(getattr(args, "headed", False))
    cfg["verbose"] = bool(getattr(args, "verbose", False))
    cfg["evidence_enabled"] = not bool(getattr(args, "no_evidence", False))
    if getattr(args, "mobile", False):
        cfg["mobile"] = True
    if getattr(args, "viewport", None):
        cfg["viewport"] = list(args.viewport)
    return cfg


def workdir_of(cfg):
    return os.path.dirname(cfg["state_file"]) or "."


def _redact_pairs(text):
    # Preserve separators (& and ;) and bare flags (?flag stays ?flag);
    # parse_qsl+urlencode would rewrite both. Keys are matched after
    # percent-decoding so %74oken= cannot bypass, and after '+'/' '
    # normalization so api+key= cannot bypass either. Nested URL/path
    # values (e.g. ?redirect=http://y/?token=...) are recursed into.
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


def redact_url(url):
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        # Malformed URL (e.g. bad IPv6 brackets): never return it verbatim;
        # scrub key=value secrets textually instead (full sensitive list).
        return re.sub(r"(?i)(token|secret|password|passwd|pwd|passphrase|passcode|api[-_]?key|access[-_]?key|private[-_]?key|auth|session|sid|jwt|bearer|credential|signature|hmac|csrf|xsrf|code)=[^&\s;]+",
                      r"\1=REDACTED", str(url))
    query = _redact_pairs(parts.query) if parts.query else parts.query
    # Fragments can carry tokens (#access_token=...), but hash ROUTES must
    # survive: redact a pure key=value fragment as pairs, and redact the
    # query part of a hash route (#/reset?token=...) while keeping the route.
    fragment = parts.fragment
    if fragment and re.fullmatch(r"[A-Za-z_][\w.-]*=[^&]*(?:&[A-Za-z_][\w.-]*=[^&]*)*",
                                 urllib.parse.unquote(fragment)):
        fragment = _redact_pairs(fragment)
    elif fragment and "?" in fragment:
        head, _, tail = fragment.partition("?")
        fragment = _redact_path_segments(head) + "?" + _redact_pairs(tail)
    elif fragment:
        fragment = _redact_path_segments(fragment)
    # Path tokens after password-reset style segments are credentials too.
    path = _redact_path_segments(parts.path)
    # Userinfo password (https://user:pass@host/...) must not survive either.
    netloc = parts.netloc
    if "@" in netloc:
        userinfo, _, host = netloc.rpartition("@")
        if ":" in userinfo:
            user = userinfo.split(":", 1)[0]
            netloc = f"{user}:REDACTED@{host}"
    return urllib.parse.urlunsplit(
        (parts.scheme, netloc, path, query, fragment)
    )


_URL_TEXT_RE = re.compile(r"(?i)https?://[^\s'\")<]+")


def redact_text(text):
    """Scrub URLs and key=value / JSON / Bearer secrets from free text
    (console messages, dialog messages, HTTP body previews) before it is
    persisted or printed."""
    if not isinstance(text, str):
        text = str(text)
    text = _URL_TEXT_RE.sub(lambda m: redact_url(m.group(0)), text)
    # JSON-quoted values: {"token": "abc"} (quote between key and colon)
    text = re.sub(
        r"(?i)([\"']?(?:token|secret|password|passwd|pwd|passphrase|api[-_]?key|auth|sessionid|jwt|code|signature|hmac|secret[-_]?key|session[-_]?id|auth[-_]?token|access[-_]?token|client[-_]?secret|authtoken|accesstoken|clientsecret|sessionid|cookie)[\"']?\s*[:=]\s*[\"'])[^\"']*([\"'])",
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
    # Unquoted credentials with multi-word values: scrub to end of line, so
    # trailing words ("token: alpha S3CR3T") cannot survive. (Quoted values
    # were handled by the JSON pattern above; the negative lookahead keeps
    # this from consuming the rest of a JSON object.)
    text = re.sub(r"(?i)(?<![A-Za-z])(password|passwd|pwd|passphrase|passcode)(\s*[:=]\s*)(?![\"'])[^\n]+",
                  r"\1\2REDACTED", text)
    # Colon form for other credential keys (see uitap.py): '=' stays token-wise.
    text = re.sub(r"(?i)(?<![A-Za-z])(token|secret|api[-_]?key|access[-_]?key|auth|sessionid|session[-_]?id|sid|jwt|credential|signature|hmac|cookie|otp|pin|csrf|xsrf)(\s*:\s*)(?![\"'])[^\n]+",
                  r"\1\2REDACTED", text)
    # key=value BEFORE spaced forms, so "token = hunter2" redacts hunter2
    # (the spaced pattern would otherwise eat the "=" as the value).
    # (?<![A-Za-z]) (not \b) so compound keys like client_secret= also match:
    # underscore is a word character and would defeat \b.
    text = re.sub(r"(?i)(?<![A-Za-z])(token|secret|password|passwd|pwd|passphrase|passcode|api[-_]?key|access[-_]?key|private[-_]?key|auth|session|sid|jwt|bearer|credential|signature|hmac|code|otp|pin|secret[-_]?key|session[-_]?id|auth[-_]?token|access[-_]?token|client[-_]?secret|authtoken|accesstoken|clientsecret|cookie|csrf|xsrf)([\"']?\s*[:=]\s*[\"']?)[^\s&,;\"']+",
                  r"\1\2REDACTED", text)
    # Two-word labels first: "pin code 123456" must not eat "code" as the value.
    text = re.sub(r"(?i)(?<![A-Za-z])((?:verification|pin|access|security|one[- ]time)\s+code|otp)(\s*[:=]?\s+)(?![=\s])[^\s&,;:]+",
                  r"\1\2REDACTED", text)
    # Spaced forms: "OTP 123456", "verification code 123456", "password hunter2".
    text = re.sub(r"(?i)(?<![A-Za-z])(password|passwd|pwd|passphrase|passcode|secret|token|api[-_]?key|sessionid|code|otp|pin|cookie)(\s+)(?![=\s])[^\s&,;:]+",
                  r"\1\2REDACTED", text)
    # Contract: scrub root-relative/hash-route _RESET_SEGMENTS in free text (F3-06).
    _reset_alt = "|".join(re.escape(s) for s in sorted(_RESET_SEGMENTS, key=len, reverse=True))
    text = re.sub(rf"(?i)(?<![A-Za-z0-9])(?:/|#/)?(?:{_reset_alt})(?:/[^\s\"',;)]+)+",
                  lambda m: _redact_path_segments(m.group(0)), text)
    return text


def redact_args(data):
    if isinstance(data, dict):
        return {
            k: ("REDACTED" if SENSITIVE_KEY_RE.search(str(k)) and v else redact_args(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [redact_args(v) for v in data]
    if isinstance(data, str) and ("://" in data or "?" in data):
        return redact_url(data)
    if isinstance(data, str):
        return redact_text(data)
    return data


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
    ("text", "in"): "into", ("clear", "in"): "into",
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

    A sensitive `--into` label (any spelling/order: `--into X`, `--into=X`,
    `--in X`, value before the flag) marks typed values; `text` positional
    values are always masked; `http` `--data/--form/--header/--expect-body`
    values are always masked; `--flag=value` masks only the value part;
    URL positionals are query-redacted (including relative URLs).
    Mirrors uitap.py's redactor.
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
            out.append(tok)
            i += 1
            continue
        if tok == "--":
            for rest in tokens[i + 1:]:
                out.append("REDACTED" if (cmd in ("text", "upload") or sensitive_context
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
        if cmd in ("text", "upload") or sensitive_context:
            out.append("REDACTED")
        else:
            out.append(_redact_url_token(tok))
        i += 1
    return out


def join_url(base, url):
    if not url:
        raise WebtapError("no URL given")
    if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url) or url.startswith("about:"):
        return url
    if not base:
        raise WebtapError(f"relative URL {url!r} needs base_url (set it in .webtap.json)")
    return urllib.parse.urljoin(base if base.endswith("/") else base + "/", url)


def css_attr_escape(value):
    return value.replace("\\", "\\\\").replace('"', '\\"')


def normalize_key(name):
    raw = (name or "").strip()
    if not raw:
        raise WebtapError("key needs a name")
    out = []
    for part in raw.split("+"):
        piece = part.strip()
        if not piece:
            raise WebtapError(f"bad key {name!r}")
        upper = piece.upper()
        if upper in KEY_ALIASES:
            out.append(KEY_ALIASES[upper])
            continue
        if re.fullmatch(r"F([1-9]|1[0-2])", upper):
            out.append(upper)
            continue
        if piece.lower() in MODIFIER_ALIASES:
            out.append(MODIFIER_ALIASES[piece.lower()])
            continue
        if len(piece) == 1:
            # Any single printable character (letters, digits, punctuation
            # like / ? , . - = ; ' [ ] \) is a valid key name for Playwright.
            out.append(piece)
            continue
        raise WebtapError(
            f"unknown key {name!r}; use names like Enter, Tab, Escape, "
            f"ArrowDown, single characters like / or ?, or Control+A"
        )
    return "+".join(out)


def match_name(name, label, exact, case_sensitive):
    if exact:
        # Icon/emoji prefixes ("💾 Save") should not defeat an exact match:
        # normalize by stripping leading non-word characters and collapsing
        # whitespace on both sides before comparing.
        def _norm(s):
            return re.sub(r"\s+", " ", re.sub(r"^[^\w]+", "", s or "")).strip()

        name, label = _norm(name), _norm(label)
    if case_sensitive:
        return name == label if exact else label in name
    low_name, low_label = name.lower(), label.lower()
    return low_name == low_label if exact else low_label in low_name


REPEATABLE_FLAGS = {"header", "form"}


def step_argv(step):
    """Translate a flow step object into CLI argv for the parser."""
    if not isinstance(step, dict) or "cmd" not in step:
        raise WebtapError("flow step must be an object with 'cmd' (keys: "
                          + ", ".join(sorted(str(k) for k in step)) + ")"
                          if isinstance(step, dict) else
                          "flow step must be an object with 'cmd'")
    cmd = str(step["cmd"]).strip().lower().replace("_", "-")
    argv = [cmd]
    _pos = FLOW_POSITIONAL.get(cmd)
    positionals = [_pos] if isinstance(_pos, str) else list(_pos or ())
    if cmd == "tap" and "label" not in step and "target" in step:
        positionals = ["target"]  # friendly alias for the label positional
    for key, value in step.items():
        if key == "cmd" or key.startswith("_") or key in ("note", "comment"):
            continue
        if cmd in ("upload", "select") and key == "label" and "into" not in step:
            # friendly alias: upload/select selector is the --into label
            if value is not None:
                argv.extend(["--into", str(value)])
            continue
        if key in positionals:
            if value is None:
                raise WebtapError(f"flow step positional {key!r} must not be null")
            if isinstance(value, list):
                argv.extend(str(v) for v in value)
            else:
                argv.append(str(value))
            continue
        flag_name = key.replace("_", "-")
        flag = "--" + flag_name
        if isinstance(value, bool):
            if value:
                argv.append(flag)
        elif value is None:
            continue
        elif flag_name in REPEATABLE_FLAGS and isinstance(value, dict):
            # {"form": {"a": "1"}} / {"header": {"X-A": "1"}}
            for k, v in value.items():
                item = f"{k}: {v}" if flag_name == "header" else f"{k}={v}"
                argv.extend([flag, str(item)])
        elif flag_name in REPEATABLE_FLAGS and isinstance(value, list):
            # Repeatable flags take one --flag per item (argparse append).
            for item in value:
                argv.extend([flag, str(item)])
        elif isinstance(value, list):
            argv.append(flag)
            argv.extend(str(v) for v in value)
        else:
            argv.extend([flag, str(value)])
    return argv


def unique_stem(root, stem):
    candidate = stem
    count = 2
    while (
        os.path.exists(os.path.join(root, candidate + ".png"))
        or os.path.exists(os.path.join(root, candidate + ".json"))
    ):
        candidate = f"{stem}-{count}"
        count += 1
    return candidate


def unique_dirname(parent, stem):
    candidate = stem
    count = 2
    while os.path.exists(os.path.join(parent, candidate)):
        candidate = f"{stem}-{count}"
        count += 1
    return candidate


def append_jsonl(path, obj, max_bytes=ROTATE_BYTES):
    if os.path.exists(path) and os.path.getsize(path) > max_bytes:
        try:
            os.remove(path)
        except OSError:
            pass
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(obj, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _parse_jsonl_line(raw):
    line = raw.strip() if isinstance(raw, str) else raw.strip().decode("utf-8", "replace")
    if not line:
        return None
    try:
        entry = json.loads(line)
    except (json.JSONDecodeError, ValueError):
        return None
    return entry if isinstance(entry, dict) else None


def _entry_ts(entry):
    try:
        return float(entry.get("ts", 0) or 0)
    except (TypeError, ValueError):
        return 0.0


def read_jsonl(path, limit=None, since_ts=None, predicate=None):
    """Read JSONL entries in file order.

    With a limit and/or since_ts, scans blocks backwards from EOF and stops
    at `limit` matching entries (tail-only: a 5 MB log no longer parses in
    full to show the last 20 lines). Without them, streams forward as
    before. Bad/blank/non-object lines are skipped either way; `limit`
    counts valid matching entries, never raw lines.
    """
    if limit is not None and limit <= 0:
        return []
    if limit is None and since_ts is None and predicate is None:
        entries = []
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    entry = _parse_jsonl_line(line)
                    if entry is not None:
                        entries.append(entry)
        except OSError:
            return []
        return entries

    def _matches(entry):
        if since_ts is not None and _entry_ts(entry) < since_ts:
            return False
        return predicate is None or predicate(entry)

    collected = []  # newest first while scanning backwards
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            pos = fh.tell()
            buf = b""
            while pos > 0 and (limit is None or len(collected) < limit):
                step = min(65536, pos)
                pos -= step
                fh.seek(pos)
                buf = fh.read(step) + buf
                lines = buf.split(b"\n")
                if pos > 0:
                    buf = lines[0]
                    lines = lines[1:]
                else:
                    buf = b""
                for raw in reversed(lines):
                    entry = _parse_jsonl_line(raw)
                    if entry is not None and _matches(entry):
                        collected.append(entry)
                        if limit is not None and len(collected) >= limit:
                            break
    except OSError:
        return []
    collected.reverse()
    return collected


def format_ts(ts):
    return time.strftime("%H:%M:%S", time.localtime(ts))


def first_line(exc):
    text = str(exc).strip()
    return text.splitlines()[0] if text else type(exc).__name__


def is_fatal_message(text):
    low = text.lower()
    return any(hint in low for hint in FATAL_HINTS)


def classify_exception(exc):
    try:
        from playwright.sync_api import TimeoutError as _PwTimeout
    except Exception:
        _PwTimeout = None
    if _PwTimeout is not None and isinstance(exc, _PwTimeout):
        return 1
    if type(exc).__name__ == "TimeoutError":
        return 1
    return 2


class Selector:
    def __init__(self, args):
        self.label = getattr(args, "label", None)
        self.role = getattr(args, "role", None)
        self.rid = getattr(args, "id", None)
        self.within = getattr(args, "within", None)
        self.exact = getattr(args, "exact", False)
        self.regex = getattr(args, "regex", False)
        self.case_sensitive = getattr(args, "case_sensitive", False)
        self.nth = getattr(args, "nth", None)
        self.topmost = getattr(args, "topmost", False)
        self.bottommost = getattr(args, "bottommost", False)
        self.leftmost = getattr(args, "leftmost", False)
        self.rightmost = getattr(args, "rightmost", False)

    def describe(self):
        if self.rid is not None:
            return f"id {self.rid!r}"
        if self.label is None:
            return f"{self.role} (any)" if self.role else "any element"
        kind = "regex" if self.regex else ("exact" if self.exact else "substring")
        if self.role:
            return f"{self.role} {kind} {self.label!r}"
        return f"{kind} {self.label!r}"

    def needs_python_filter(self):
        if self.regex or self.rid is not None or self.label is None:
            return False
        # Exact matches always filter in Python: the aria-label CSS branch in
        # candidates() is substring/case-insensitive, so without filtering an
        # "exact" search can leak substring-only matches.
        return bool(self.exact or self.case_sensitive)

    def _pattern(self, value):
        flags = 0 if self.case_sensitive else re.IGNORECASE
        try:
            return re.compile(value, flags)
        except re.error as exc:
            raise WebtapError(f"bad regex: {exc}")

    def candidates(self, root):
        """Loose candidate locator, resolved against a Page or a Locator."""
        if self.rid is not None and self.regex:
            raise WebtapError("--regex cannot be combined with --id on webtap "
                              "(--id is a CSS selector here); use --regex with a label")
        if self.rid is not None:
            try:
                return root.locator(self.rid)
            except Exception as exc:
                raise WebtapError(f"bad CSS selector {self.rid!r}: {first_line(exc)}")
        label = self.label
        if label is None:
            if self.role:
                return root.get_by_role(self.role)
            raise WebtapError("selector needs a label, --role, or --id")
        loose_exact = self.exact and self.case_sensitive
        if self.regex:
            pattern = self._pattern(label)
            if self.role:
                return root.get_by_role(self.role, name=pattern)
            loc = root.get_by_text(pattern)
            loc = loc.or_(root.get_by_label(pattern))
            loc = loc.or_(root.get_by_placeholder(pattern))
            loc = loc.or_(root.get_by_title(pattern))
            loc = loc.or_(root.get_by_alt_text(pattern))
            return loc
        if self.role:
            if loose_exact:
                return root.get_by_role(self.role, name=label, exact=True)
            return root.get_by_role(self.role, name=label)
        if loose_exact:
            loc = root.get_by_text(label, exact=True)
        else:
            loc = root.get_by_text(label)
        loc = loc.or_(root.get_by_label(label, exact=loose_exact))
        loc = loc.or_(root.get_by_placeholder(label, exact=loose_exact))
        loc = loc.or_(root.get_by_title(label, exact=loose_exact))
        loc = loc.or_(root.get_by_alt_text(label, exact=loose_exact))
        aria_css = f'[aria-label*="{css_attr_escape(label)}" i]'
        try:
            loc = loc.or_(root.locator(aria_css))
        except Exception:
            pass
        return loc

    def filter_locators(self, locs):
        if not self.needs_python_filter():
            return locs
        kept = []
        for loc in locs:
            try:
                parts = loc.evaluate(NAME_PARTS_JS)
            except Exception:
                kept.append(loc)  # unknown name: never silently drop a candidate
                continue
            if any(
                match_name(part or "", self.label, self.exact, self.case_sensitive)
                for part in parts
            ):
                kept.append(loc)
        return kept

    def apply_order(self, locs, many=False):
        if not (self.topmost or self.bottommost or self.leftmost or self.rightmost):
            return locs

        def box(loc):
            try:
                return loc.bounding_box()
            except Exception:
                return None

        boxed = [(loc, box(loc)) for loc in locs]
        with_box = [(loc, b) for loc, b in boxed if b]
        without_box = [loc for loc, b in boxed if not b]
        if self.topmost:
            with_box.sort(key=lambda p: (p[1]["y"], p[1]["x"]))
        elif self.bottommost:
            with_box.sort(key=lambda p: (-(p[1]["y"] + p[1]["height"]), p[1]["x"]))
        elif self.leftmost:
            with_box.sort(key=lambda p: (p[1]["x"], p[1]["y"]))
        elif self.rightmost:
            with_box.sort(key=lambda p: (-(p[1]["x"] + p[1]["width"]), p[1]["y"]))
        # Elements with no box go last in every direction: a 1e9 sentinel
        # would sort them *first* under the negated bottom/right keys.
        locs = [loc for loc, _b in with_box] + without_box
        if self.nth is None and not many:
            return locs[:1]  # position flag narrows strict mode to one pick
        return locs

    def slice_nth(self, locs):
        if self.nth is None:
            return locs
        if 0 <= self.nth < len(locs):
            return [locs[self.nth]]
        return []


def selector_namespace(**overrides):
    ns = argparse.Namespace(
        label=None, role=None, id=None, within=None, exact=False, regex=False,
        case_sensitive=False, nth=None, topmost=False, bottommost=False,
        leftmost=False, rightmost=False,
    )
    for key, value in overrides.items():
        setattr(ns, key, value)
    return ns


def dedupe_and_flatten(locs, page):
    """Drop duplicate handles and container matches when several remain."""
    if len(locs) < 2 or len(locs) > 40:
        return locs
    handles = []
    for loc in locs:
        try:
            handles.append(loc.element_handle())
        except Exception:
            handles.append(None)
    unique = []
    kept = []
    for loc, handle in zip(locs, handles):
        if handle is None:
            kept.append(loc)
            continue
        duplicate = False
        for other in unique:
            try:
                if page.evaluate("([a, b]) => a === b", [handle, other]):
                    duplicate = True
                    break
            except Exception:
                break
        if not duplicate:
            unique.append(handle)
            kept.append(loc)
    if len(kept) < 2:
        return kept
    # Drop container handles by identity: `kept` may also contain locators
    # whose handle was None, which would shift indices computed over
    # `unique` and drop the wrong element.
    dropped = set()
    for i, a in enumerate(unique):
        if id(a) in dropped or a is None:
            continue
        for j, b in enumerate(unique):
            if i == j or id(b) in dropped or b is None:
                continue
            try:
                if page.evaluate("([a, b]) => a !== b && a.contains(b)", [a, b]):
                    dropped.add(id(a))
                    break
            except Exception:
                continue
    kept_ids = {id(loc) for loc in kept}
    return [loc for loc, handle in zip(locs, handles)
            if id(loc) in kept_ids
            and not (handle is not None and id(handle) in dropped)]


def resolve(s, selector, many=False):
    """Resolve to a list of Locators, applying strict mode unless many=True."""
    page = s.page
    root = page
    if selector.within:
        within_value = selector.within
        if within_value.startswith(("#", ".", "[")):
            within_ns = selector_namespace(id=within_value)
        else:
            within_ns = selector_namespace(label=within_value)
        roots = resolve(s, Selector(within_ns), many=True)
        if not roots:
            raise SelectionMiss(f"--within {within_value!r} matched nothing")
        if len(roots) > 1:
            raise SelectionMiss(
                f"--within {within_value!r} matched {len(roots)} containers; "
                f"narrow it (strict mode applies to --within too)")
        root = roots[0]
    loc = selector.candidates(root)
    try:
        count = loc.count()
    except Exception as exc:
        raise WebtapError(f"cannot resolve {selector.describe()}: {first_line(exc)}")
    if count == 0:
        raise SelectionMiss(f"no node matching {selector.describe()}")
    if count == 1:
        locs = [loc]
    else:
        # No silent cap: strict-mode messages must report the real count,
        # and --nth beyond any cap must still resolve. (Locators are lazy;
        # dedupe_and_flatten already skips its expensive pass above 40.)
        locs = [loc.nth(i) for i in range(count)]
    locs = selector.filter_locators(locs)
    if len(locs) > 1:
        locs = dedupe_and_flatten(locs, page)
    locs = selector.apply_order(locs, many=many)
    locs = selector.slice_nth(locs)
    if not locs:
        raise SelectionMiss(f"no node matching {selector.describe()}")
    if len(locs) > 1 and not many:
        raise SelectionMiss(
            f"{len(locs)} matches for {selector.describe()}; "
            f"use --nth or --topmost/--bottommost/--leftmost/--rightmost"
        )
    return locs


def poll_resolve(s, selector):
    """Polling helper returning (locs, unknown). A transient error is
    UNKNOWN — neither present nor gone — so wait-gone cannot go green on
    a poll that never actually looked."""
    try:
        return resolve(s, selector, many=True), False
    except SelectionMiss:
        return [], False
    except WebtapError:
        raise
    except Exception as exc:
        if is_fatal_message(first_line(exc)):
            raise WebtapError(first_line(exc))
        return [], True


def describe_match(loc, verbose=False):
    # Each field degrades independently by design (a failed role probe must
    # not blank a good name/bounds). Failures are silent unless verbose,
    # where they surface on stderr without changing the returned info.
    info = {"role": "", "name": "", "tag": "", "bounds": None}

    def _note(field, exc):
        if verbose:
            print(redact_text(f"describe-match {field} failed: {first_line(exc)}"),
                  file=sys.stderr)

    try:
        # Trap: page-controlled role text must pass redaction like names (S6).
        info["role"] = redact_text(loc.evaluate(ROLE_JS))
    except Exception as exc:
        _note("role", exc)
    try:
        info["name"] = redact_text(loc.evaluate(NAME_JS))
    except Exception as exc:
        _note("name", exc)
    try:
        info["tag"] = loc.evaluate("el => el.tagName.toLowerCase()")
    except Exception as exc:
        _note("tag", exc)
    try:
        b = loc.bounding_box()
        if b:
            info["bounds"] = [
                int(b["x"]), int(b["y"]), int(b["width"]), int(b["height"])
            ]
    except Exception as exc:
        _note("bounds", exc)
    return info


def match_line(info):
    bounds = info.get("bounds")
    bounds_text = f"[{','.join(str(v) for v in bounds)}]" if bounds else "[]"
    return (
        f"role={info.get('role') or '?'} name={info.get('name')!r} "
        f"tag={info.get('tag') or '?'} bounds={bounds_text}"
    )


def wait_visible(s, selector, timeout, interval=0.5):
    deadline = time.monotonic() + timeout
    while True:
        locs, unknown = poll_resolve(s, selector)
        if not unknown:
            for loc in locs:
                try:
                    if loc.is_visible():
                        return True
                except Exception:
                    continue
        if time.monotonic() >= deadline:
            return False
        time.sleep(interval)


def wait_hidden(s, selector, timeout, interval=0.5):
    deadline = time.monotonic() + timeout
    while True:
        locs, unknown = poll_resolve(s, selector)
        if not unknown:
            visible = False
            probe_error = False
            for loc in locs:
                try:
                    if loc.is_visible():
                        visible = True
                        break
                except Exception:
                    probe_error = True
                    continue
            # A probe that raised proves nothing: treating it as "gone"
            # would go green on a page mid-teardown. Unknown state keeps
            # polling to the deadline (mirrors poll_resolve's contract).
            if not visible and not probe_error:
                return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(interval)


def _pool_browser(shared, browser_name, headed, starter=None):
    """Reuse pooled browser; relaunch on mismatch/death (D255/D264)."""
    key = (browser_name, bool(headed))
    old = shared.get("browser")
    alive = False
    if old is not None:
        try:
            alive = bool(old.is_connected())
        except Exception:
            alive = False
    if old is not None and (not alive or shared.get("key") != key):
        try:
            old.close()
        except Exception:
            pass
        shared["browser"] = None
    if shared.get("browser") is None:
        if shared.get("pw") is None:
            if starter is not None:
                shared["pw"] = starter()
            else:
                from playwright.sync_api import sync_playwright
                shared["pw"] = sync_playwright().start()
        try:
            shared["browser"] = getattr(shared["pw"], key[0]).launch(headless=not key[1])
        except Exception as exc:
            raise WebtapError(f"cannot launch {browser_name}: {first_line(exc)}")
        shared["key"] = key
    return shared["pw"], shared["browser"]


class Session:
    """Lazy browser session; launches on first page access."""

    def __init__(self, cfg, log, shared=None):
        self.cfg = cfg
        self.log = log
        self._shared = shared
        self._owns_runtime = shared is None
        self.launched = False
        self.state_dirty = False
        self.last_match = None
        self.last_dialog = None
        self.last_http = None
        self.last_error = None
        # Mutable mid-flow: a flow step (or the http/tap command itself) may
        # switch accept/dismiss without relaunching the browser.
        self.dialog_action = cfg.get("dialog", "auto")
        self._primed = False
        self._prime_error = None
        self._pw = None
        self._browser = None
        self._context = None
        self._page = None

    def prime(self):
        """Reopen the last page for commands that do not navigate themselves."""
        if self._primed:
            return
        target = self.last_url()
        if not target:
            self._primed = True
            print("warning: no page loaded (no last URL) — standalone commands "
                  "do not share page memory; run goto first, or use flow for "
                  "multi-step sequences", file=sys.stderr)
            return
        try:
            self.page.goto(
                target, wait_until="load",
                timeout=int(self.cfg["timeout_default"] * 1000),
            )
            self._primed = True
            self._prime_error = None
            if redact_url(self.page.url) != redact_url(target):
                print(f"warning: redirected {redact_url(target)} -> "
                      f"{redact_url(self.page.url)} (storage state may already "
                      f"be logged in — fresh --state gives a clean login pass)",
                      file=sys.stderr)
        except Exception as exc:
            reason = first_line(exc)
            if is_fatal_message(reason):
                raise WebtapError(reason)
            # Leave _primed False so a later verb in this process retries
            # the reopen instead of working on about:blank forever. The
            # error is recorded so run_command can surface it as exit 2
            # instead of a misleading MISS against about:blank.
            self._prime_error = reason
            print(f"warning: cannot reopen {redact_url(target)}: {redact_text(reason)}", file=sys.stderr)

    @property
    def page(self):
        if self._page is None:
            self._start()
        return self._page

    @property
    def api(self):
        """The context's APIRequestContext (cookies/storage-state included),
        used by the raw `http` verb. Launching it starts the session."""
        if self._page is None:
            self._start()
        return self._context.request

    def page_alive(self):
        try:
            return self._page is not None and not self._page.is_closed()
        except Exception:
            return False

    def _start(self):
        try:
            from playwright.sync_api import sync_playwright  # noqa: F401 - availability check
        except ImportError:
            raise WebtapError(
                "playwright is not installed; run: "
                "pip install playwright && playwright install chromium"
            )
        workdir = workdir_of(self.cfg)
        os.makedirs(workdir, exist_ok=True)
        self._owns_runtime = self._shared is None
        try:
            if self._shared is not None:
                self._pw, self._browser = _pool_browser(
                    self._shared, self.cfg["browser"], bool(self.cfg.get("headed", False)))
            else:
                self._pw = sync_playwright().start()
                browser_type = getattr(self._pw, self.cfg["browser"])
                try:
                    self._browser = browser_type.launch(
                        headless=not self.cfg.get("headed", False)
                    )
                except Exception as exc:
                    raise WebtapError(
                        f"cannot launch {self.cfg['browser']}: {first_line(exc)}"
                    )
            context_kwargs = {
                "viewport": {
                    "width": int(self.cfg["viewport"][0]),
                    "height": int(self.cfg["viewport"][1]),
                }
            }
            if self.cfg.get("mobile"):
                # True mobile emulation (touch + mobile viewport meta scale),
                # not just a narrow window: (pointer: coarse) rules apply.
                context_kwargs["is_mobile"] = True
                context_kwargs["has_touch"] = True
            state_file = self.cfg["state_file"]
            if os.path.isfile(state_file):
                context_kwargs["storage_state"] = state_file
            self._context = self._browser.new_context(**context_kwargs)
            self._page = self._context.new_page()
            self._page.set_default_timeout(int(self.cfg["timeout_default"] * 1000))
            self._attach_listeners(workdir)
            self.launched = True
        except WebtapError:
            self._cleanup()
            raise
        except Exception as exc:
            self._cleanup()
            raise WebtapError(f"browser session failed: {first_line(exc)}")

    def _attach_listeners(self, workdir):
        console_log = os.path.join(workdir, "console.log")
        network_log = os.path.join(workdir, "network.log")
        starts = {}

        def on_console(msg):
            try:
                append_jsonl(
                    console_log,
                    {"ts": time.time(), "level": msg.type,
                     "text": redact_text(msg.text)},
                )
            except Exception:
                pass

        def on_pageerror(err):
            append_jsonl(
                console_log,
                {"ts": time.time(), "level": "pageerror",
                 "text": redact_text(str(err))},
            )

        def on_dialog(dialog):
            action = self.dialog_action
            accepted = action == "accept"
            record = {
                "type": dialog.type,
                "message": redact_text(dialog.message)[:500],
                "action": "accept" if accepted else "dismiss",
                "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            self.last_dialog = record
            append_jsonl(
                console_log,
                {"ts": time.time(), "level": f"dialog:{record['action']}",
                 "text": f"{record['type']}: {record['message']}"},
            )
            try:
                if accepted:
                    if dialog.type == "prompt":
                        # Preserve the page-supplied default text; a bare
                        # accept() submits "" in Playwright.
                        dialog.accept(dialog.default_value)
                    else:
                        dialog.accept()
                else:
                    dialog.dismiss()
            except Exception:
                try:
                    dialog.accept() if accepted else dialog.dismiss()
                except Exception:
                    pass

        def on_request(req):
            if req.url.startswith(("http://", "https://")):
                starts[req] = time.time()

        def on_requestfinished(req):
            if not req.url.startswith(("http://", "https://")):
                return
            start = starts.pop(req, time.time())
            status = 0
            try:
                response = req.response()
                status = response.status if response else 0
            except Exception:
                status = 0
            append_jsonl(
                network_log,
                {
                    "ts": time.time(),
                    "method": req.method,
                    "url": redact_url(req.url),
                    "status": status,
                    "ms": int((time.time() - start) * 1000),
                },
            )

        def on_requestfailed(req):
            if not req.url.startswith(("http://", "https://")):
                return
            start = starts.pop(req, time.time())
            failure = ""
            try:
                failure = req.failure or ""
            except Exception:
                failure = ""
            append_jsonl(
                network_log,
                {
                    "ts": time.time(),
                    "method": req.method,
                    "url": redact_url(req.url),
                    "status": "FAILED",
                    "ms": int((time.time() - start) * 1000),
                    "error": failure,
                },
            )

        self._page.on("console", on_console)
        self._page.on("pageerror", on_pageerror)
        self._page.on("dialog", on_dialog)
        self._page.on("request", on_request)
        self._page.on("requestfinished", on_requestfinished)
        self._page.on("requestfailed", on_requestfailed)

    def save_state(self):
        if not (self.launched and self.state_dirty and self._context):
            return
        path = self.cfg["state_file"]
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            # Pre-create 0600 so the credential file is never briefly
            # world-readable between Playwright's write and our chmod.
            # O_CREAT does not tighten a pre-existing loose file, so chmod
            # explicitly BEFORE the write as well, and never fail silently:
            # a state file that cannot be restricted must not go unreported.
            fd = os.open(path, os.O_WRONLY | os.O_CREAT, 0o600)
            os.close(fd)
            try:
                os.chmod(path, 0o600)  # cookies/localStorage are credentials
            except OSError as exc:
                raise WebtapError(f"cannot restrict state file {path} to 0600: "
                                  f"{first_line(exc)}") from exc
            self._context.storage_state(path=path)
            try:
                os.chmod(path, 0o600)
            except OSError as exc:
                raise WebtapError(f"cannot restrict state file {path} to 0600: "
                                  f"{first_line(exc)}") from exc
            self.log.write("state saved")
        except WebtapError:
            raise  # 0600 failure is fail-closed, never a warning (V2-04)
        except Exception as exc:
            print(
                f"warning: cannot save state to {path}: {first_line(exc)}",
                file=sys.stderr,
            )

    def last_url(self):
        path = os.path.join(workdir_of(self.cfg), "last.json")
        try:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh).get("url")
        except (OSError, json.JSONDecodeError):
            return None

    def remember_url(self, url):
        path = os.path.join(workdir_of(self.cfg), "last.json")
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                # Persist the redacted URL: last.json is a convenience for
                # reopening, not a credential store. Re-goto with the full
                # URL when a query token is genuinely required.
                json.dump({"url": redact_url(url)}, fh)
        except OSError:
            pass

    def log_path(self, name):
        return os.path.join(workdir_of(self.cfg), name)

    def _cleanup(self):
        if getattr(self, "_context", None) is not None:
            try:
                self._context.close()
            except Exception:
                pass
        if getattr(self, "_owns_runtime", True):
            for closer in (
                getattr(self._browser, "close", None),
                getattr(self._pw, "stop", None),
            ):
                if closer:
                    try:
                        closer()
                    except Exception:
                        pass
        self._page = None
        self._context = None
        self._browser = None
        self._pw = None

    def shutdown(self):
        self.save_state()
        self._cleanup()


def safe_url(s):
    try:
        return s.page.url
    except Exception:
        return ""


def safe_title(s):
    try:
        return s.page.title()
    except Exception:
        return ""


def write_evidence(s, args, rc, step_dir=None):
    if not s.cfg.get("evidence_enabled", True):
        return None
    if not s.page_alive():
        return None
    root = step_dir or s.cfg["evidence_dir"]
    try:
        os.makedirs(root, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"
        # Basename only: an evidence name must never escape the evidence dir.
        safe_name = os.path.basename(str(getattr(args, "evidence_name", "") or "")).strip()
        base = f"{safe_name}-{args.cmd}" if safe_name not in ("", ".", "..") else f"{stamp}-{args.cmd}"
        stem = unique_stem(root, base)
        png_path = os.path.join(root, stem + ".png")
        shot_ok = True
        if args.cmd == "http":
            shot_ok = False  # the page screenshot would be about:blank/last page, not the request
        else:
            try:
                s.page.screenshot(path=png_path)
            except Exception:
                shot_ok = False
        safe_args = redact_args(vars(args))
        for key in ("value", "expect", "expect_body", "data", "form", "header", "files"):
            if safe_args.get(key):
                safe_args[key] = "REDACTED"
        if safe_args.get("url"):
            safe_args["url"] = redact_url(str(safe_args["url"]))
        receipt_url = (s.last_http or {}).get("url") if args.cmd == "http" and s.last_http \
            else redact_url(safe_url(s))
        receipt = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "cmd": args.cmd,
            "args": safe_args,
            "url": receipt_url,
            "title": redact_text(safe_title(s)),
            "match": s.last_match,
            "dialog": s.last_dialog,
            "http": s.last_http,
            "exit": rc,
            "screenshot": os.path.basename(png_path) if shot_ok else None,
        }
        with _private_open(os.path.join(root, stem + ".json")) as fh:
            json.dump(receipt, fh, ensure_ascii=False, indent=2)
        return stem
    except Exception as exc:
        print(f"warning: evidence write failed: {first_line(exc)}", file=sys.stderr)
        return None


def aria_snapshot(page):
    try:
        return page.locator("body").aria_snapshot()
    except AttributeError:
        raise WebtapError("aria snapshots need Playwright 1.49+; upgrade playwright")
    except Exception as exc:
        raise WebtapError(f"cannot take an aria snapshot: {first_line(exc)}")


def selector_from_value(value):
    """A bare CLI value that may be CSS (#, ., [) or a label."""
    if value.startswith(("#", ".", "[")):
        return Selector(selector_namespace(id=value))
    return Selector(selector_namespace(label=value))


def navigate(s, url, timeout):
    page = s.page
    try:
        page.goto(url, wait_until="load", timeout=int(timeout * 1000))
    except Exception as exc:
        # Navigation failures (timeout, refused, DNS) are preconditions.
        raise WebtapError(first_line(exc))
    try:
        page.wait_for_load_state("networkidle", timeout=min(5000, int(timeout * 1000)))
    except Exception:
        # Websockets (dev servers, HMR) keep the page non-idle forever; the
        # load event is the real gate, idle is a bonus.
        print("networkidle not reached; continuing", file=sys.stderr)
    s.remember_url(page.url)
    s._primed = True  # already on the page: prime() must not reload it
    s._prime_error = None
    if redact_url(page.url) != redact_url(url):
        print(f"warning: redirected {redact_url(url)} -> {redact_url(page.url)} "
              f"(storage state may already be logged in — fresh --state gives "
              f"a clean login pass)", file=sys.stderr)


def cmd_goto(args, s):
    url = join_url(s.cfg.get("base_url"), args.url)
    navigate(s, url, s.cfg["timeout_default"])
    s.state_dirty = True
    print(f"navigated to {redact_url(s.page.url)} | title: {redact_text(s.page.title())!r}")
    s.log.write(f"goto {redact_url(url)}")
    return 0


def _goto_or_prime(args, s):
    if getattr(args, "url", None) == "":
        raise WebtapError("url must not be empty")
    if args.url:
        navigate(s, join_url(s.cfg.get("base_url"), args.url), s.cfg["timeout_default"])
    elif s.last_url():
        # Observe without navigating: prime() is a no-op mid-flow (goto set
        # _primed), so this prints the current page instead of reloading it.
        s.prime()
        if getattr(s, "_prime_error", None):
            raise WebtapError(f"cannot reopen last URL: {s._prime_error}")
    else:
        raise WebtapError("no URL: pass one or run goto first")


def cmd_url(args, s):
    _goto_or_prime(args, s)
    print(redact_url(s.page.url))
    return 0


def cmd_title(args, s):
    _goto_or_prime(args, s)
    print(redact_text(s.page.title()))
    return 0


def cmd_dump_labels(args, s):
    if args.limit < 0:
        raise WebtapError("--limit must be >= 0")
    _warn_id_label(args)
    sel_given = args.label is not None or args.id is not None or args.role is not None
    if getattr(args, "tree", False):
        # ARIA snapshots include input VALUES (- textbox "Password": hunter2)
        text = redact_text(aria_snapshot(s.page))
        lines = text.splitlines()
        if args.limit > 0 and len(lines) > args.limit:
            print(f"warning: dump-labels --tree truncated at --limit {args.limit} "
                  f"of {len(lines)} lines", file=sys.stderr)
            text = "\n".join(lines[: args.limit])
        print(text)
        return 0
    if sel_given:
        locs = resolve(s, Selector(args), many=True)
        infos = [describe_match(loc, verbose=bool(s.cfg.get("verbose"))) for loc in locs[: args.limit]]
    else:
        if s.page.url in ("", "about:blank"):
            print("warning: no page loaded (about:blank); run goto first", file=sys.stderr)
        infos = s.page.evaluate(ENUM_JS, args.limit)
        for info in infos:
            if isinstance(info, dict) and info.get("name"):
                info["name"] = redact_text(info["name"])
    if args.limit > 0 and len(infos) >= args.limit:
        print(f"warning: dump-labels truncated at --limit {args.limit}", file=sys.stderr)
    if args.json:
        print(json.dumps(infos, ensure_ascii=False))
    else:
        for info in infos:
            print(match_line(info))
    s.log.write(f"dump-labels -> {len(infos)} nodes")
    return 0


def _verbose_candidates(s, label=None, limit=20):
    """--verbose miss diagnostics: list visible elements to stderr."""
    if not s.cfg.get("verbose"):
        return
    try:
        infos = s.page.evaluate(ENUM_JS, 100)
    except Exception:
        return
    for info in infos:
        if isinstance(info, dict) and info.get("name"):
            info["name"] = redact_text(info["name"])
    # Rank near-matches to the selector first; html/body containers last.
    def rank(info):
        name = (info.get("name") or "").lower()
        role = (info.get("role") or "").lower()
        if not name:
            score = 3  # "" is a substring of everything; never rank it up
        elif label and name == label.lower():
            score = 0
        elif label and label.lower() in name:
            score = 1
        else:
            score = 2
        if role == "generic" and info.get("tag") in ("html", "body"):
            score += 2
        return score
    infos.sort(key=rank)
    print("verbose: visible elements (first %d):" % limit, file=sys.stderr)
    for info in infos[:limit]:
        print("  " + match_line(info), file=sys.stderr)


def cmd_find(args, s):
    _warn_id_label(args)
    # --json miss still emits a parseable object on stdout (stderr keeps MISS)
    try:
        locs = resolve(s, Selector(args))
    except SelectionMiss as exc:
        if getattr(args, "json", False):
            print(json.dumps({"error": redact_text(str(exc))}, ensure_ascii=False))
            s._json_envelope_emitted = True
        _verbose_candidates(s, label=getattr(args, "label", None))
        raise
    info = describe_match(locs[0], verbose=bool(s.cfg.get("verbose")))
    if args.json:
        print(json.dumps(info, ensure_ascii=False))
    else:
        print(match_line(info))
    s.log.write("find -> hit")
    return 0


def _expect_visible(s, args):
    """Shared --expect handling for tap; exit 0 ok / 1 failed."""
    esc = selector_namespace(
        label=args.expect,
        exact=args.expect_exact,
        regex=args.expect_regex,
        case_sensitive=args.case_sensitive,
    )
    if wait_visible(s, Selector(esc), args.expect_timeout):
        print(f"expect ok: {args.expect!r} visible")
        return 0
    print(f"EXPECT FAILED: {args.expect!r} not visible after {args.expect_timeout}s",
          file=sys.stderr)
    s.last_error = redact_text(f"expect {args.expect!r} not visible after {args.expect_timeout}s")
    s.log.write(f"expect {args.expect!r} -> failed")
    return 1


def _warn_id_label(args):
    if getattr(args, "id", None) and getattr(args, "label", None):
        print("warning: --id takes precedence; the label is ignored", file=sys.stderr)
    if getattr(args, "id", None) and (getattr(args, "role", None)
                                      or getattr(args, "exact", False)
                                      or getattr(args, "case_sensitive", False)):
        print("warning: --id is a CSS selector here; --role/--exact/--case-sensitive are ignored",
              file=sys.stderr)


def _warn_inert_coord(args):
    if (getattr(args, "expect_exact", False) or getattr(args, "expect_regex", False)) \
            and not getattr(args, "expect", None):
        print("warning: --expect-exact/--expect-regex have no effect without --expect",
              file=sys.stderr)
    if getattr(args, "retry", 1) <= 1 and getattr(args, "retry_delay", 0.4) != 0.4:
        print("warning: --retry-delay has no effect with --retry 1", file=sys.stderr)
    if not getattr(args, "expect", None) and getattr(args, "expect_timeout", 5) != 5:
        print("warning: --expect-timeout has no effect without --expect", file=sys.stderr)
    if getattr(args, "xy", None) and getattr(args, "target", None):
        print("warning: label is ignored for coordinate taps (--xy/coordinates win)",
              file=sys.stderr)
    if getattr(args, "retry", 1) > 1:
        print("warning: --retry is ignored for coordinate taps", file=sys.stderr)
    if getattr(args, "dry_run", False) and getattr(args, "expect", None):
        print("warning: --expect is skipped with --dry-run", file=sys.stderr)
    if (getattr(args, "id", None) or getattr(args, "nth", None) is not None
            or getattr(args, "role", None) or getattr(args, "within", None)
            or getattr(args, "exact", False) or getattr(args, "regex", False)
            or getattr(args, "case_sensitive", False)
            or getattr(args, "topmost", False) or getattr(args, "bottommost", False)
            or getattr(args, "leftmost", False) or getattr(args, "rightmost", False)):
        print("warning: selector flags are ignored for coordinate taps", file=sys.stderr)


def _raise_action_failure(reason, miss_message) -> NoReturn:
    """Fatal browser errors are exit 2 (precondition), actionable-element
    failures are exit 1 misses. Never misclassify the first as the second."""
    if is_fatal_message(reason):
        raise WebtapError(reason)
    raise SelectionMiss(miss_message)


def _tap_at(args, s, x, y):
    """Raw-coordinate tap tail shared by --xy and positional X Y.
    Callers warn first (_warn_inert_coord); click precedes state_dirty so
    a failed click never marks state. Dry-run here does not print the
    selector path's '--expect skipped' warning (preserved asymmetry)."""
    if args.dry_run:
        print(f"would tap raw ({x},{y})")
        return 0
    s.page.mouse.click(x, y, button=getattr(args, "button", "left"))
    s.state_dirty = True
    print(f"tapped raw ({x},{y})")
    if args.expect:
        return _expect_visible(s, args)
    return 0


def cmd_tap(args, s):
    timeout_ms = int(s.cfg["timeout_default"] * 1000)
    if args.xy:
        _warn_inert_coord(args)
        return _tap_at(args, s, args.xy[0], args.xy[1])
    target = args.target or []
    if len(target) == 2 and all(t.lstrip("-").isdigit() for t in target):
        _warn_inert_coord(args)
        return _tap_at(args, s, int(target[0]), int(target[1]))
    if target:
        args.label = " ".join(target)
    _warn_id_label(args)
    if (getattr(args, "expect_exact", False) or getattr(args, "expect_regex", False)) \
            and not getattr(args, "expect", None):
        print("warning: --expect-exact/--expect-regex have no effect without --expect",
              file=sys.stderr)
    sel = Selector(args)
    if not sel.label and sel.rid is None and sel.role is None:
        print("tap needs a label, X Y, or --xy X Y", file=sys.stderr)
        return 2
    attempts = max(1, args.retry)
    for attempt in range(1, attempts + 1):
        try:
            loc = resolve(s, sel)[0]
        except SelectionMiss:
            if attempt < attempts:
                time.sleep(args.retry_delay)
                continue
            _verbose_candidates(s, label=sel.label)
            raise
        info = describe_match(loc, verbose=bool(s.cfg.get("verbose")))
        if args.dry_run:
            if args.expect:
                print("warning: --expect is skipped with --dry-run", file=sys.stderr)
            print(f"would tap {match_line(info)}")
            return 0
        try:
            loc.scroll_into_view_if_needed(timeout=timeout_ms)
            loc.click(timeout=timeout_ms, button=getattr(args, "button", "left"))
        except Exception as exc:
            reason = first_line(exc)
            if attempt < attempts and not is_fatal_message(reason):
                time.sleep(args.retry_delay)
                continue
            _raise_action_failure(
                reason, f"tap failed: {reason} (matched {match_line(info)})")
        s.last_match = info
        s.state_dirty = True
        print(f"tapped {match_line(info)}")
        s.log.write(f"tap {sel.describe()} attempt {attempt}")
        if args.expect:
            return _expect_visible(s, args)
        return 0


def cmd_wait(args, s):
    _warn_id_label(args)
    sel = Selector(args)
    timeout = args.timeout if args.timeout is not None else s.cfg["timeout_default"]
    if timeout < 0:
        raise WebtapError("--timeout must be >= 0")
    if wait_visible(s, sel, timeout, interval=getattr(args, "interval", 0.5)):
        print(f"wait ok: {sel.describe()} visible")
        s.log.write(f"wait {sel.describe()} -> ok")
        return 0
    print(f"TIMEOUT: {sel.describe()} not visible within {timeout}s", file=sys.stderr)
    s.last_error = redact_text(f"{sel.describe()} not visible within {timeout}s")
    _verbose_candidates(s, label=sel.label)
    s.log.write("wait -> timeout")
    return 1


def cmd_wait_gone(args, s):
    _warn_id_label(args)
    sel = Selector(args)
    timeout = args.timeout if args.timeout is not None else s.cfg["timeout_default"]
    if timeout < 0:
        raise WebtapError("--timeout must be >= 0")
    if wait_hidden(s, sel, timeout, interval=getattr(args, "interval", 0.5)):
        print(f"wait-gone ok: {sel.describe()} no longer visible")
        s.log.write(f"wait-gone {sel.describe()} -> ok")
        return 0
    print(f"TIMEOUT: {sel.describe()} still visible within {timeout}s", file=sys.stderr)
    s.last_error = redact_text(f"{sel.describe()} still visible within {timeout}s")
    _verbose_candidates(s, label=sel.label)
    s.log.write("wait-gone -> timeout")
    return 1


def cmd_wait_stable(args, s):
    page = s.page
    if args.network_idle:
        try:
            page.wait_for_load_state("networkidle", timeout=int(args.timeout * 1000))
        except Exception:
            print("warning: networkidle not reached; continuing to DOM stability", file=sys.stderr)
    deadline = time.monotonic() + args.timeout
    last_sig = None
    stable = 0
    while time.monotonic() < deadline:
        try:
            sig = page.evaluate(SIG_JS)
        except Exception as exc:
            reason = first_line(exc)
            if is_fatal_message(reason):
                raise WebtapError(reason)
            sig = None
        if sig is not None:
            if sig == last_sig:
                stable += 1
            else:
                stable = 1
                last_sig = sig
            if stable >= args.rounds:
                print(f"stable after {stable} identical signatures")
                if args.save:
                    try:
                        with open(args.save, "w", encoding="utf-8") as fh:
                            fh.write(redact_text(aria_snapshot(page)))
                    except OSError as exc:
                        raise WebtapError(f"cannot save aria snapshot to {args.save!r}: {exc}")
                    print(f"aria snapshot saved to {args.save}")
                s.log.write("wait-stable -> ok")
                return 0
        time.sleep(args.interval)
    print(f"TIMEOUT: DOM never stabilized within {args.timeout}s", file=sys.stderr)
    s.last_error = f"DOM never stabilized within {args.timeout}s"
    s.log.write("wait-stable -> timeout")
    return 1


def cmd_scroll_to(args, s):
    _warn_id_label(args)
    sel = Selector(args)
    try:
        locs = resolve(s, sel, many=True)
    except SelectionMiss:
        _verbose_candidates(s, label=sel.label)
        raise
    loc = locs[0]
    info = describe_match(loc, verbose=bool(s.cfg.get("verbose")))
    try:
        loc.scroll_into_view_if_needed(timeout=int(s.cfg["timeout_default"] * 1000))
    except Exception as exc:
        _raise_action_failure(
            first_line(exc),
            f"scroll-to failed: {first_line(exc)} (matched {match_line(info)})")
    s.last_match = info
    print(f"scrolled to {match_line(info)}")
    return 0


def cmd_scroll(args, s):
    if getattr(args, "pixels", 0) < 0:
        raise WebtapError("--pixels must be >= 0")
    page = s.page
    viewport = page.viewport_size or {"width": 1280, "height": 800}
    page.mouse.move(viewport["width"] // 2, viewport["height"] // 2)
    pixels = args.pixels
    if args.direction == "up":
        page.mouse.wheel(0, -pixels)
    elif args.direction == "down":
        page.mouse.wheel(0, pixels)
    elif args.direction == "left":
        page.mouse.wheel(-pixels, 0)
    else:
        page.mouse.wheel(pixels, 0)
    time.sleep(0.3)
    print(f"scrolled {args.direction} {pixels}px")
    s.log.write(f"scroll {args.direction} {pixels}")
    return 0


def gesture_points(w, h, direction, distance=None):
    """Pure swipe geometry, centered on screen (mirrors uitap.py)."""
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
    raise WebtapError(f"unknown swipe direction {direction!r}")


def cmd_swipe(args, s):
    """Touch swipe via CDP Input.dispatchTouchEvent. Playwright's Python
    touchscreen API only taps; CDP is the swipe path for touch handlers."""
    coords = args.coords or []
    if len(coords) == 1 and coords[0] in ("up", "down", "left", "right"):
        viewport = s.page.viewport_size or {"width": 1280, "height": 800}
        x1, y1, x2, y2 = gesture_points(
            viewport["width"], viewport["height"], coords[0], args.distance)
    elif len(coords) == 4 and all(str(c).lstrip("-").isdigit() for c in coords):
        x1, y1, x2, y2 = (int(c) for c in coords)
    else:
        print("swipe takes up|down|left|right or X1 Y1 X2 Y2", file=sys.stderr)
        return 2
    steps = max(2, min(20, int((args.duration or 300) // 50) or 1))
    try:
        cdp = s.page.context.new_cdp_session(s.page)
    except Exception as exc:
        raise WebtapError(f"cannot start CDP touch session: {first_line(exc)}")

    def _send(event, points):
        cdp.send("Input.dispatchTouchEvent",
                 {"type": event,
                  "touchPoints": [{"x": x, "y": y, "id": 0} for x, y in points]})

    try:
        _send("touchStart", [(x1, y1)])
        for i in range(1, steps):
            frac = i / steps
            _send("touchMove", [(round(x1 + (x2 - x1) * frac),
                                 round(y1 + (y2 - y1) * frac))])
        _send("touchEnd", [])
    except Exception as exc:
        _raise_action_failure(first_line(exc), f"swipe failed: {first_line(exc)}")
    finally:
        try:
            cdp.detach()
        except Exception:
            pass
    s.state_dirty = True
    print(f"swiped ({x1},{y1}) -> ({x2},{y2})")
    s.log.write(f"swipe ({x1},{y1})->({x2},{y2})")
    return 0


def cmd_upload(args, s):
    sel = Selector(selector_namespace(
        label=getattr(args, "into", None), id=getattr(args, "id", None),
        role=getattr(args, "role", None), within=getattr(args, "within", None),
        exact=getattr(args, "exact", False), regex=getattr(args, "regex", False),
        case_sensitive=getattr(args, "case_sensitive", False),
        nth=getattr(args, "nth", None)))
    try:
        locs = resolve(s, sel, many=True)
    except SelectionMiss:
        _verbose_candidates(s, label=getattr(args, "into", None))
        raise
    loc = locs[0]
    _found_file = False
    for cand in locs:  # prefer a real file input among label matches
        try:
            if cand.evaluate("el => el.type") == "file":
                loc = cand
                _found_file = True
                break
        except Exception:
            continue
    if not _found_file:  # unassociated <label>: file input is its sibling
        for cand in locs:
            sib = _sibling_control(cand, "input[type='file']")
            if sib is not None:
                loc = sib
                break
    info = describe_match(loc, verbose=bool(s.cfg.get("verbose")))
    try:
        loc.set_input_files(list(args.files))
    except Exception as exc:
        _raise_action_failure(
            first_line(exc),
            f"upload failed: {first_line(exc)} (matched {match_line(info)})")
    s.last_match = info
    s.state_dirty = True
    print(f"uploaded {len(args.files)} file(s) to {match_line(info)}")
    s.log.write("upload -> ok")
    return 0


def cmd_select(args, s):
    sel = Selector(selector_namespace(
        label=getattr(args, "into", None), id=getattr(args, "id", None),
        role=getattr(args, "role", None), within=getattr(args, "within", None),
        exact=getattr(args, "exact", False), regex=getattr(args, "regex", False),
        case_sensitive=getattr(args, "case_sensitive", False),
        nth=getattr(args, "nth", None)))
    try:
        locs = resolve(s, sel, many=True)
    except SelectionMiss:
        _verbose_candidates(s, label=getattr(args, "into", None))
        raise
    loc = pick_field(locs)
    info = describe_match(loc, verbose=bool(s.cfg.get("verbose")))
    timeout_ms = int(s.cfg["timeout_default"] * 1000)
    for chosen in args.values:
        try:
            loc.select_option(value=str(chosen), timeout=timeout_ms)
        except Exception:
            try:
                loc.select_option(label=str(chosen), timeout=timeout_ms)
            except Exception as exc:
                _raise_action_failure(
                    first_line(exc),
                    f"select failed for {chosen!r}: {first_line(exc)} "
                    f"(matched {match_line(info)})")
    s.last_match = info
    s.state_dirty = True
    print(f"selected {list(args.values)!r} on {match_line(info)}")
    s.log.write("select -> ok")
    return 0


def cmd_assert(args, s):
    sel = Selector(args)
    timeout_ms = int(s.cfg["timeout_default"] * 1000)
    if getattr(args, "count", None) is not None:
        try:
            locs = resolve(s, sel, many=True)
        except SelectionMiss:
            locs = []  # zero matches is a countable answer, not a miss
        ok = len(locs) == args.count
        detail = f"count for {sel.describe()}: got {len(locs)}, want {args.count}"
    else:
        loc = resolve(s, sel)[0]
        info = describe_match(loc, verbose=bool(s.cfg.get("verbose")))
        s.last_match = info
        if getattr(args, "attr", None):
            try:
                actual = loc.get_attribute(args.attr) or ""
            except Exception as exc:
                _raise_action_failure(first_line(exc),
                                      f"assert failed: {first_line(exc)}")
            ok = actual == args.equals
            detail = (f"attr {args.attr!r} of {sel.describe()}: "
                      f"got {actual[:120]!r}, want {args.equals[:120]!r}")
        else:
            try:
                raw = loc.inner_text(timeout=timeout_ms)
            except Exception as exc:
                _raise_action_failure(first_line(exc),
                                      f"assert failed: {first_line(exc)}")
            actual = " ".join((raw or "").split())
            if getattr(args, "text_equals", None) is not None:
                want = " ".join(args.text_equals.split())
                ok = actual == want
                detail = f"text of {sel.describe()}: got {actual[:120]!r}, want {want[:120]!r}"
            else:
                want = " ".join(args.text_contains.split())
                ok = want in actual
                detail = f"text of {sel.describe()}: {want[:120]!r} not in {actual[:120]!r}"
    if ok:
        print(f"assert ok: {detail}")
        s.log.write("assert -> ok")
        return 0
    msg = redact_text(f"assert failed: {detail}")
    print(f"ASSERT FAILED: {msg}", file=sys.stderr)
    s.last_error = msg
    s.log.write("assert -> failed")
    return 1


def _date_iso(value):
    """Normalize a date string to yyyy-mm-dd for Playwright fill(), or None.
    Accepts yyyy-mm-dd, yyyy/m/d, and m/d/yyyy (or m-d-yyyy)."""
    v = (value or "").strip()
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", v)
    if m:
        y, mo, d = (int(g) for g in m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", v)
        if not m:
            return None
        mo, d, y = (int(g) for g in m.groups())
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    return f"{y:04d}-{mo:02d}-{d:02d}"


def _loc_type(loc):
    try:
        return loc.evaluate("el => el.type")
    except Exception:
        return None


def _sibling_control(loc, css):
    """Control following the label in document order (unassociated <label>
    case: no for= and no wrapping — the control is a following sibling or
    inside one). Falls back to the first match sharing the label's parent
    only when no following control exists."""
    try:
        handle = loc.evaluate_handle(
            "(el, css) => { let n = el.nextElementSibling;"
            " while (n) { if (n.matches(css)) return n;"
            " const q = n.querySelector(css); if (q) return q;"
            " n = n.nextElementSibling; } return null; }", css)
        elem = handle.as_element() if handle is not None else None
    except Exception:
        elem = None
    if elem is not None:
        return elem
    try:
        scoped = loc.locator("xpath=..").locator(css)
        if scoped.count():
            return scoped.first
    except Exception:
        pass
    return None


def pick_field(locs):
    """Prefer a real form control when a label and its control both match."""
    for loc in locs:
        try:
            tag = loc.evaluate("el => el.tagName.toLowerCase()")
        except Exception:
            continue
        if tag in ("input", "textarea", "select"):
            return loc
    for loc in locs:
        try:
            if loc.evaluate("el => el.isContentEditable"):
                return loc
        except Exception:
            continue
    for loc in locs:
        try:
            if loc.evaluate("el => el.tagName.toLowerCase()") == "label":
                sib = _sibling_control(
                    loc, "input:not([type='hidden']),textarea,select")
                if sib is not None:
                    return sib
        except Exception:
            continue
    return locs[0]


def cmd_text(args, s):
    if getattr(args, "into", None) == "":
        raise WebtapError("--into must not be empty")
    value = " ".join(args.value)
    if args.into:
        try:
            locs = resolve(s, Selector(selector_namespace(label=args.into)), many=True)
        except SelectionMiss:
            _verbose_candidates(s, label=args.into)
            raise
        loc = pick_field(locs)
        is_date = _loc_type(loc) == "date"
        date_value = _date_iso(value) if is_date else None
        if is_date and date_value is None:
            raise WebtapError(
                "date value must look like yyyy-mm-dd or MM/DD/YYYY")
        if getattr(args, "append", False):
            print("warning: --append only applies to focused typing; "
                  "--into fills replace", file=sys.stderr)
        try:
            loc.click(timeout=int(s.cfg["timeout_default"] * 1000))
            if is_date:
                loc.fill(date_value)
            else:
                if args.clear:
                    loc.fill("")
                loc.fill(value)
        except Exception as exc:
            _raise_action_failure(first_line(exc),
                                  f"cannot fill {args.into!r}: {first_line(exc)}")
        s.last_match = describe_match(loc, verbose=bool(s.cfg.get("verbose")))
        s.state_dirty = True
        # Do not echo the typed value: stdout lands in transcripts/logs and
        # the value may be a password or token.
        print(f"typed into {args.into!r}")
    else:
        page = s.page
        if not page.evaluate(ACTIVE_JS):
            raise WebtapError("no field focused; pass --into LABEL")
        try:
            active_type = page.evaluate(
                "() => { const a = document.activeElement;"
                " return a ? (a.type || '') : ''; }")
        except Exception:
            active_type = None
        if active_type == "date":
            # Segment-aware entry is fiddly (focus starts on the year
            # segment); Playwright fill on the focused date input with an
            # ISO value sets all segments atomically.
            date_value = _date_iso(value)
            if date_value is None:
                raise WebtapError(
                    "date value must look like yyyy-mm-dd or MM/DD/YYYY")
            try:
                page.locator(":focus").fill(date_value)
            except Exception as exc:
                _raise_action_failure(first_line(exc),
                                      f"cannot fill date: {first_line(exc)}")
        else:
            if args.clear:
                page.keyboard.press("Control+A")
                page.keyboard.press("Delete")
            elif not getattr(args, "append", False):
                # Replace-by-default: select-all first so typing into a
                # prefilled field replaces instead of appending at cursor
                # (600 into 590.00 must not become 590.06). --append keeps
                # the legacy cursor-insert behavior.
                page.keyboard.press("Control+A")
            page.keyboard.insert_text(value)
        s.state_dirty = True
        print("typed into the focused field")
    # Do not persist typed text verbatim: it may be a password or token.
    s.log.write("text -> typed")
    return 0


def cmd_clear(args, s):
    if getattr(args, "into", None) == "":
        raise WebtapError("--into must not be empty")
    if args.into:
        try:
            locs = resolve(s, Selector(selector_namespace(label=args.into)), many=True)
        except SelectionMiss:
            _verbose_candidates(s, label=args.into)
            raise
        loc = pick_field(locs)
        try:
            loc.fill("")
        except Exception as exc:
            _raise_action_failure(first_line(exc),
                                  f"cannot clear {args.into!r}: {first_line(exc)}")
        s.last_match = describe_match(loc, verbose=bool(s.cfg.get("verbose")))
        print(f"cleared {args.into!r}")
    else:
        page = s.page
        if not page.evaluate(ACTIVE_JS):
            raise WebtapError("no field focused; pass --into LABEL")
        page.keyboard.press("Control+A")
        page.keyboard.press("Delete")
        print("cleared the focused field")
    s.state_dirty = True
    s.log.write("clear -> ok")
    return 0


def cmd_key(args, s):
    key = normalize_key(args.name)
    s.page.keyboard.press(key)
    time.sleep(0.2)
    s.state_dirty = True
    print(f"key {key}")
    s.log.write(f"key {key}")
    return 0


def cmd_shot(args, s):
    if args.element and args.full_page:
        raise WebtapError("--element and --full-page are mutually exclusive")
    name = args.name
    stem, ext = os.path.splitext(name)
    known = (".png", ".jpg", ".jpeg", ".webp")
    inferred = None
    if ext.lower() in known:
        inferred = "jpeg" if ext.lower() in (".jpg", ".jpeg") else ext.lower().lstrip(".")
    fmt = args.format or inferred or "png"
    # The extension must match the bytes: an explicit --format wins over the
    # name's extension so a JPEG is never saved as .png.
    suffix = "jpg" if fmt == "jpeg" else fmt
    path = f"{stem if ext.lower() in known else name}.{suffix}"
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    if args.element:
        loc = resolve(s, selector_from_value(args.element))[0]
        try:
            loc.screenshot(path=path, type=fmt)
        except Exception as exc:
            _raise_action_failure(first_line(exc),
                                  f"element screenshot failed: {first_line(exc)}")
    else:
        s.page.screenshot(path=path, full_page=args.full_page, type=fmt)
    print(f"saved {path}")
    if getattr(args, "save_to", None):
        dest_parent = os.path.dirname(args.save_to)
        try:
            if dest_parent:
                os.makedirs(dest_parent, exist_ok=True)
            shutil.copyfile(path, args.save_to)
        except OSError as exc:
            raise WebtapError(f"cannot copy screenshot to {args.save_to!r}: {first_line(exc)}")
        print(f"copied to {args.save_to}")
    s.log.write(f"shot {path}")
    return 0


def cmd_screen(_args, s):
    page = s.page
    viewport = page.viewport_size or {}
    dpr = page.evaluate("() => window.devicePixelRatio")
    print(
        f"viewport {viewport.get('width')}x{viewport.get('height')} "
        f"dpr={dpr} browser={s.cfg['browser']}"
    )
    s.log.write(f"screen {viewport.get('width')}x{viewport.get('height')}")
    return 0


def _playwright_version():
    try:
        import importlib.metadata
        return importlib.metadata.version("playwright")
    except Exception:
        try:
            import playwright
            return getattr(playwright, "__version__", "installed (version unknown)")
        except Exception:
            return None


def _launch_browser_check(browser_name):
    """(exe_path_or_None, browser_version_str); raises on launch failure."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser_type = getattr(pw, browser_name)
        exe = getattr(browser_type, "executable_path", None)
        browser = browser_type.launch(headless=True)
        try:
            version = browser.version
        finally:
            browser.close()
    return exe, version


def _doctor_report(cfg, launch=True, _version_fn=None, _launch_fn=None):
    """(lines, ok): python + playwright package + browser binary checks.
    Companion to selftest: selftest proves the driver logic needs no
    browser; doctor proves the browser stack is actually installed.
    _version_fn/_launch_fn are selftest seams (defaults: real probes)."""
    lines = [f"python: {sys.version.split()[0]} ({sys.executable})"]
    ok = True
    version = (_version_fn or _playwright_version)()
    if version is None:
        lines.append("playwright: MISSING (pip install playwright && playwright install chromium)")
        ok = False
    else:
        lines.append(f"playwright: {version}")
    browser_name = (cfg or {}).get("browser", "chromium")
    lines.append(f"browser: {browser_name}")
    if launch and version is not None:
        try:
            exe, launched_version = (_launch_fn or _launch_browser_check)(browser_name)
            if exe:
                if os.path.isfile(exe):
                    lines.append(f"browser binary: {exe} (present)")
                else:
                    lines.append(f"browser binary: {exe} (MISSING)")
                    ok = False
            lines.append(f"browser launch: ok (version {launched_version})")
        except Exception as exc:
            lines.append(f"browser launch: FAILED ({first_line(exc)})")
            ok = False
    elif launch:
        lines.append("browser launch: skipped (playwright missing)")
    return lines, ok


def cmd_console(args, s):
    if args.lines < 0:
        raise WebtapError("--lines must be >= 0")
    if args.lines == 0:
        print("no console messages recorded")
        return 0
    entries = read_jsonl(
        s.log_path("console.log"), limit=args.lines,
        since_ts=(time.time() - args.since) if args.since is not None else None)
    if not entries:
        print("no console messages recorded")
        return 0
    for entry in entries:
        print(
            f"[{format_ts(_entry_ts(entry))}] "
            f"{entry.get('level', '?')}: {redact_text(entry.get('text', ''))}"
        )
    s.log.write(f"console -> {len(entries)} messages")
    return 0


def request_line(entry):
    status = entry.get("status", "?")
    ms = entry.get("ms", 0)
    return f"{entry.get('method', '?')} {entry.get('url', '?')} {status} {ms}ms"


def cmd_network(args, s):
    if args.lines < 0:
        raise WebtapError("--lines must be >= 0")
    if args.lines == 0:
        print("no network requests recorded")
        return 0
    entries = read_jsonl(
        s.log_path("network.log"), limit=args.lines,
        since_ts=(time.time() - args.since) if args.since is not None else None,
        predicate=(lambda e: args.filter.lower()
                   in str(e.get("url", "")).lower()) if args.filter else None)
    if not entries:
        print("no network requests recorded")
        return 0
    for entry in entries:
        print(f"[{format_ts(_entry_ts(entry))}] {redact_text(request_line(entry))}")
    s.log.write(f"network -> {len(entries)} requests")
    return 0


def parse_http_headers(items):
    """Parse repeated --header 'Name: Value' items into a dict."""
    headers = {}
    for item in items or []:
        name, sep, value = str(item).partition(":")
        if not sep or not name.strip():
            # Value-free reason: the item may itself be secret-shaped and
            # this text lands in flow receipts/index/TEST_NOTES.
            raise WebtapError("bad --header; expected 'Name: Value'")
        headers[name.strip()] = value.strip()
    return headers


def parse_http_form(items):
    """Parse repeated --form 'key=value' items into a dict."""
    form = {}
    for item in items or []:
        key, sep, value = str(item).partition("=")
        if not sep or not key.strip():
            raise WebtapError("bad --form; expected 'key=value'")
        form[key.strip()] = value
    return form


def cmd_http(args, s):
    """Raw HTTP request through the browser context.

    Cookies/storage-state from the session apply, but nothing adds an
    app-level CSRF token the way page JS would -- which is exactly what a
    CSRF-less POST check (e.g. expecting Laravel's 419) needs. Any HTTP
    response is a successful request (exit 0) unless --expect-status /
    --expect-body fails (exit 1); usage/network-launch failures exit 2 via
    the generic handlers. Redirects are not followed by default so the raw
    status is what the server sent.
    """
    url = join_url(s.cfg.get("base_url"), args.url)
    if args.expect_status is not None and not (100 <= args.expect_status <= 599):
        raise WebtapError(f"--expect-status {args.expect_status} is not a valid HTTP status (100-599)")
    headers = parse_http_headers(args.header)
    form = parse_http_form(args.form) if args.form else None
    if args.data is not None and form is not None:
        raise WebtapError("--data and --form are mutually exclusive")
    timeout = args.timeout if args.timeout is not None else s.cfg["timeout_default"]
    kwargs = {
        "method": args.method,
        "timeout": int(timeout * 1000),
        "max_redirects": args.max_redirects if args.max_redirects is not None else 0,
    }
    if headers:
        kwargs["headers"] = headers
    if args.data is not None:
        kwargs["data"] = args.data
    if form is not None:
        kwargs["form"] = form
    try:
        resp = s.api.fetch(url, **kwargs)
    except TypeError as exc:
        # Older Playwright without max_redirects: retry without it, but only
        # when the error actually names that parameter -- any other
        # TypeError must not silently re-issue a (state-changing) request.
        if "max_redirects" not in str(exc) and "unexpected keyword" not in str(exc):
            raise
        print("warning: this Playwright does not support max_redirects; "
              "ignoring --max-redirects (redirects may be followed)", file=sys.stderr)
        kwargs.pop("max_redirects", None)
        try:
            resp = s.api.fetch(url, **kwargs)
        except Exception as exc2:
            raise WebtapError(first_line(exc2))
    except Exception as exc:
        # Network/timeout/launch failures are preconditions (exit 2), never
        # assertion misses -- regardless of the exception's type name.
        raise WebtapError(first_line(exc))
    status = resp.status
    try:
        body = resp.body() or b""
    except Exception:
        body = b""
    try:
        resp_headers = dict(resp.headers or {})
    except Exception:
        resp_headers = {}
    safe_headers = {
        k: ("REDACTED" if SENSITIVE_KEY_RE.search(str(k)) or
            str(k).lower() in ("cookie", "set-cookie", "authorization")
            else redact_url(str(v)) if (str(v).startswith("/") or "://" in str(v))
            else redact_text(str(v)))
        for k, v in resp_headers.items()
    }
    body_text = body.decode("utf-8", errors="replace")
    if len(body) > 5_000_000:
        print(f"warning: response body is large ({len(body)} bytes); "
              "only a preview is shown in stdout/receipts", file=sys.stderr)
    s.last_http = {
        "method": args.method,
        "url": redact_url(url),
        "status": status,
        "headers": safe_headers,
        "body_len": len(body),
        "body_preview": redact_text(body_text[:500]),
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    # A response may set cookies; persist session state like other verbs.
    s.state_dirty = True
    if getattr(args, "json", False):
        print(json.dumps(s.last_http, ensure_ascii=False))
        s._json_envelope_emitted = True  # one JSON document: suppress run_command's
    else:
        print(f"{args.method} {redact_url(url)} -> {status}")
        for name, value in resp_headers.items():
            shown = safe_headers.get(name, value)
            print(f"  {name}: {shown}")
        if body_text and args.method != "HEAD":
            # Stdout is a transcript: show the redacted body, never raw bytes
            # that may echo tokens (full bytes remain available via --save-body).
            print(redact_text(body_text[:4000]))
            if len(body_text) > 4000:
                print(f"... (truncated, {len(body)} bytes total)")
    s.log.write(f"http {args.method} -> {status}")
    if args.expect_status is not None and status != args.expect_status:
        hint = (" (redirect not followed; pass --max-redirects N to follow)"
                if status in (301, 302, 303, 307, 308)
                and (args.max_redirects is None or args.max_redirects == 0) else "")
        print(f"EXPECT FAILED: status {status} != expected {args.expect_status}{hint}",
              file=sys.stderr)
        s.last_error = f"expect-status mismatch: got {status}"
        return 1
    if args.expect_body is not None and args.expect_body not in body_text:
        # Do not echo the expected text: it may itself be a secret probe.
        print("EXPECT FAILED: body does not contain the expected text", file=sys.stderr)
        s.last_error = "expect-body mismatch"
        return 1
    # Save the body only after the verdict is known: a failed save must not
    # mask (or precede) the status/expectation outcome.
    if args.save_body:
        try:
            parent = os.path.dirname(args.save_body)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(args.save_body, "wb") as fh:
                fh.write(body)
        except OSError as exc:
            raise WebtapError(f"cannot save body to {args.save_body!r}: {exc}")
    return 0


def validate_step_semantics(args, cfg=None):
    """Semantic checks beyond argparse, shared by flow preflight (and the
    cmd_* runtime paths where they already exist). Raises WebtapError."""
    cmd = args.cmd
    if cmd in ("version", "selftest", "doctor"):
        raise WebtapError(f"{cmd} is not a flow step")
    if getattr(args, "id", None) and getattr(args, "regex", False):
        raise WebtapError("--regex cannot be combined with --id")
    for _opt in ("id", "role", "within"):
        if getattr(args, _opt, None) == "":
            raise WebtapError(f"--{_opt} must not be empty")
    if cmd == "tap" and getattr(args, "expect", None) == "":
        raise WebtapError("--expect must not be empty")
    if cmd == "text" and " ".join(args.value or []) == "":
        raise WebtapError("text value must not be empty")
    if cmd == "shot" and getattr(args, "element", None) == "":
        raise WebtapError("--element must not be empty")
    if cmd == "shot" and getattr(args, "save_to", None) == "":
        raise WebtapError("--save-to must not be empty")
    if cmd == "select":
        if not (getattr(args, "into", None) or getattr(args, "id", None)
                or getattr(args, "role", None)):
            raise WebtapError("select needs --into LABEL, --id, or --role")
        if getattr(args, "into", None) == "":
            raise WebtapError("--into must not be empty")
        if not getattr(args, "values", None):
            raise WebtapError("select needs at least one option value/label")
    if cmd == "upload":
        if not (getattr(args, "into", None) or getattr(args, "id", None)
                or getattr(args, "role", None)):
            raise WebtapError("upload needs --into LABEL, --id, or --role")
        if getattr(args, "into", None) == "":
            raise WebtapError("--into must not be empty")
        if not getattr(args, "files", None):
            raise WebtapError("upload needs at least one file")
        for _f in args.files:
            if not os.path.isfile(str(_f)):
                raise WebtapError("upload file not found")
    if cmd == "assert":
        _modes = [getattr(args, a, None) is not None
                  for a in ("text_equals", "text_contains", "count", "attr")]
        if sum(_modes) != 1:
            raise WebtapError(
                "assert needs exactly one of --text-equals/--text-contains/--count/--attr")
        if getattr(args, "count", None) is not None and args.count < 0:
            raise WebtapError("--count must be >= 0")
        if getattr(args, "text_contains", None) == "":
            raise WebtapError("--text-contains must not be empty")
        if getattr(args, "attr", None) and getattr(args, "equals", None) is None:
            raise WebtapError("--attr requires --equals")
        if getattr(args, "equals", None) is not None and not getattr(args, "attr", None):
            raise WebtapError("--equals requires --attr")
    if cmd == "swipe":
        if getattr(args, "distance", None) is not None and args.distance < 0:
            raise WebtapError("--distance must be >= 0")
        if getattr(args, "duration", 0) < 0:
            raise WebtapError("--duration must be >= 0")
        _coords = getattr(args, "coords", []) or []
        _ok = (len(_coords) == 1 and _coords[0] in ("up", "down", "left", "right")) or \
              (len(_coords) == 4 and all(str(c).lstrip("-").isdigit() for c in _coords))
        if not _ok:
            raise WebtapError("swipe takes up|down|left|right or X1 Y1 X2 Y2")
    if cmd in ("find", "wait", "wait-gone", "scroll-to", "dump-labels", "assert"):
        sel = Selector(args)
        if sel.label == "":
            raise WebtapError(f"{cmd} selector must not be empty")
        if sel.label and sel.label.startswith("-"):
            raise WebtapError(f"{cmd} label must not start with '-' (it would parse as a flag)")
        if cmd != "dump-labels" and sel.label is None and sel.role is None and sel.rid is None:
            raise WebtapError(f"{cmd} needs a label, --role, or --id selector")
    if getattr(args, "nth", None) is not None and args.nth < 0:
        raise WebtapError("--nth must be >= 0")
    if getattr(args, "regex", False) and getattr(args, "label", None):
        try:
            re.compile(args.label)
        except re.error as exc:
            raise WebtapError(f"bad regex: {exc}")
    if cmd == "tap" and getattr(args, "expect_regex", False) and getattr(args, "expect", None):
        try:
            re.compile(args.expect)
        except re.error as exc:
            raise WebtapError(f"bad regex: {exc}")
    if cmd == "dump-labels" and getattr(args, "limit", 0) < 0:
        raise WebtapError("--limit must be >= 0")
    # Negative numerics are usage errors on every verb (mirror uitap.py)
    for _attr, _label in (("timeout", "--timeout"), ("interval", "--interval"),
                          ("expect_timeout", "--expect-timeout"),
                          ("retry_delay", "--retry-delay")):
        _v = getattr(args, _attr, None)
        if _v is not None and _v < 0:
            raise WebtapError(f"{_label} must be >= 0")
    if getattr(args, "interval", None) == 0:
        raise WebtapError("--interval must be > 0 (0 would busy-poll the page)")
    if cmd == "tap" and getattr(args, "retry", 1) < 1:
        raise WebtapError("--retry must be >= 1")
    if cmd == "scroll" and getattr(args, "pixels", None) is not None and args.pixels < 0:
        raise WebtapError("--pixels must be >= 0")
    if cmd in ("text", "clear") and getattr(args, "into", None) == "":
        raise WebtapError("--into must not be empty")
    if cmd == "tap" and getattr(args, "target", None) \
            and " ".join(args.target).startswith("-"):
        raise WebtapError("tap label must not start with '-' (it would parse as a flag)")
    if cmd == "text" and any(str(v).startswith("--") for v in (args.value or [])):
        raise WebtapError("text value must not start with '--' (it would parse as a flag)")
    if cmd in ("console", "network") and getattr(args, "lines", 0) < 0:
        raise WebtapError("--lines must be >= 0")
    if cmd in ("wait", "wait-gone") and getattr(args, "timeout", None) is not None \
            and args.timeout < 0:
        raise WebtapError("--timeout must be >= 0")
    if cmd == "wait-stable":
        if getattr(args, "rounds", 1) < 1:
            raise WebtapError("--rounds must be >= 1")
        if getattr(args, "timeout", 0) < 0 or getattr(args, "interval", 0) < 0:
            raise WebtapError("--timeout/--interval must be >= 0")
    if cmd == "tap" and not getattr(args, "xy", None) and not getattr(args, "target", None) \
            and getattr(args, "label", None) is None and getattr(args, "id", None) is None \
            and getattr(args, "role", None) is None:
        raise WebtapError("tap needs a label, X Y, or --xy X Y")
    if cmd == "tap" and getattr(args, "target", None) \
            and " ".join(args.target) == "":
        raise WebtapError("tap target must not be empty")
    if cmd == "http":
        if not args.url:
            raise WebtapError("http URL must not be empty")
        if getattr(args, "timeout", None) is not None and args.timeout < 0:
            raise WebtapError("--timeout must be >= 0")
        if getattr(args, "max_redirects", None) is not None and args.max_redirects < 0:
            raise WebtapError("--max-redirects must be >= 0")
        base = (cfg or {}).get("base_url")
        join_url(base, args.url)  # raises for relative URL without base_url
        parse_http_headers(args.header)
        form = parse_http_form(args.form) if args.form else None
        if args.data is not None and form is not None:
            raise WebtapError("--data and --form are mutually exclusive")
        if args.expect_status is not None and not (100 <= args.expect_status <= 599):
            raise WebtapError(f"--expect-status {args.expect_status} is not a valid HTTP status (100-599)")
    if cmd in ("goto", "url", "title") and getattr(args, "url", None) == "":
        raise WebtapError(f"{cmd} URL must not be empty")
    if cmd in ("goto", "url", "title") and getattr(args, "url", None):
        join_url((cfg or {}).get("base_url"), args.url)
    if cmd == "shot" and not getattr(args, "name", None):
        raise WebtapError("shot name must not be empty")
    if cmd == "key":
        normalize_key(args.name)
    if cmd == "shot" and getattr(args, "element", None) and getattr(args, "full_page", False):
        raise WebtapError("--element and --full-page are mutually exclusive")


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
        raise WebtapError(f"cannot read flow {path!r}: {first_line(exc)}")
    except json.JSONDecodeError as exc:
        raise WebtapError(f"flow {path!r} is not valid JSON: {exc}")
    if not isinstance(data, list) or not data:
        raise WebtapError(f"flow {path!r} must be a non-empty JSON array of steps")
    return data


def _point_latest(root):
    """Point <evidence_dir>/latest-flow at this run (human reviewer aid)."""
    try:
        link = os.path.join(os.path.dirname(root), "latest-flow")
        if os.path.islink(link) or os.path.isfile(link):
            os.unlink(link)
        os.symlink(os.path.basename(root), link)
    except OSError:
        pass


def write_flow_summary(root, index, steps_total, duration, flow_path, env=None):
    payload = {
        "flow": flow_path,
        "environment": env or {"tool": f"webtap {VERSION}"},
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
        verdict = (
            f"FAILED at step {index[-1]['step']} of {steps_total} "
            f"({payload['passed']}/{payload['steps_run']} run steps passed)"
        )
    else:
        verdict = f"passed {payload['passed']}/{steps_total} steps"
    def md_cell(text):
        return (" ".join(str(text).splitlines())
                .replace("`", "'").replace("|", "\\|"))

    lines = [
        "# Web acceptance notes",
        "",
        f"Flow: `{md_cell(os.path.basename(str(flow_path)))}`",
        "Environment: `" + md_cell(", ".join(
            f"{k}={v}" for k, v in payload["environment"].items() if v is not None)) + "`",
        f"Verdict: {verdict} | {payload['duration_s']}s | {payload['ts']}",
        "",
        "Harness artifacts: to be filled by the human reviewer (browser driver).",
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


def _flow_fail(s, root, failed, total, started, flow_file, verdict, env=None):
    """Write the step receipt + flow summary for an early (pre-run) failure."""
    if s.cfg.get("evidence_enabled", True):
        os.makedirs(os.path.join(root, f"step-{failed['step']:02d}"), exist_ok=True)
        try:
            with _private_open(os.path.join(root, f"step-{failed['step']:02d}", "receipt.json")) as fh:
                json.dump(failed, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass
    if s.cfg.get("evidence_enabled", True):
        try:
            write_flow_summary(root, [failed], total, time.monotonic() - started, flow_file, env=env)
        except OSError as exc:
            print(f"warning: flow summary failed: {first_line(exc)}", file=sys.stderr)
    if s.cfg.get("evidence_enabled", True):
        _point_latest(root)
    where = f" | evidence: {root}" if s.cfg.get("evidence_enabled", True) else ""
    print(verdict + where)
    s.log.write(verdict)
    return 2


def cmd_flow(args, s):
    parser = build_parser()
    stamp = time.strftime("flow-%Y%m%d-%H%M%S")
    root = os.path.join(s.cfg["evidence_dir"], unique_dirname(s.cfg["evidence_dir"], stamp))
    # Create the root up front: if the flow file itself is bad, the summary
    # must still be writable and the printed evidence path must exist.
    evidence_on = s.cfg.get("evidence_enabled", True)
    try:
        if evidence_on:
            os.makedirs(root, exist_ok=True)
    except OSError as exc:
        raise WebtapError(f"cannot create evidence dir {root!r}: {exc}")
    started = time.monotonic()

    def _env():
        _vp = getattr(getattr(s, "_page", None), "viewport_size", None)
        _host = None
        try:
            _host = urllib.parse.urlparse(s.cfg.get("base_url") or "").hostname
        except Exception:
            _host = None
        return {"tool": f"webtap {VERSION}", "browser": s.cfg.get("browser"),
                "browser_version": getattr(getattr(s, "_browser", None), "version", None),
                "viewport": f"{_vp['width']}x{_vp['height']}" if _vp else None,
                "base_host": _host}

    try:
        steps = load_flow(args.file)
    except WebtapError as exc:
        reason = redact_text(str(exc))
        failed = {"step": 1, "cmd": "?", "argv": [], "exit": 2, "duration_s": 0.0,
                  "dir": "step-01", "error": reason}
        print(f"ERROR: {reason}", file=sys.stderr)
        return _flow_fail(s, root, failed, 1, started, args.file,
                          "flow FAILED (invalid flow file)", env=_env())
    # Pre-flight: validate EVERY step before executing any of them (and
    # before prime() navigates anywhere), so a typo in step 9 cannot run
    # steps 1-8 first. Argparse error text is captured/discarded: it echoes
    # raw step values, which must never reach stderr/logs unredacted.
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
        except WebtapError as exc:
            reason = redact_text(str(exc))
        except SystemExit:
            reason = _flow_argparse_reason(_cap.getvalue())
        if reason is None and step_args is not None and step_args.cmd == "flow":
            reason = "nested flow is not supported"
        if reason is None:
            try:
                validate_step_semantics(step_args, s.cfg)
            except WebtapError as exc:
                reason = redact_text(str(exc))
        if reason is not None:
            shown = redact_argv(argv) if argv else (
                "keys=" + ",".join(sorted(str(k) for k in step)) if isinstance(step, dict)
                else type(step).__name__)
            print(f"ERROR: step {number}: invalid step {shown}: {reason}", file=sys.stderr)
            cmd_name = str(step.get("cmd")) if isinstance(step, dict) and step.get("cmd") else "?"
            failed = {"step": number, "cmd": cmd_name, "argv": redact_argv(argv),
                      "exit": 2, "duration_s": 0.0, "dir": f"step-{number:02d}",
                      "error": reason}
            return _flow_fail(s, root, failed, len(steps), started, args.file,
                              f"flow FAILED at step {number} of {len(steps)} (0/1 run steps passed)",
                              env=_env())
        parsed_steps.append((argv, step_args))
    first = steps[0].get("cmd") if isinstance(steps[0], dict) else None
    if str(first).strip().lower().replace("_", "-") not in ("goto", "url", "title"):
        try:
            s.prime()
        except WebtapError as exc:
            # Fatal prime (e.g. browser died): still write the evidence
            # bundle instead of raising with an empty evidence dir.
            reason = redact_text(str(exc))
            print(f"ERROR: {reason}", file=sys.stderr)
            failed = {"step": 1, "cmd": "?", "argv": [], "exit": 2, "duration_s": 0.0,
                      "dir": "step-01", "error": reason}
            return _flow_fail(s, root, failed, len(steps), started, args.file,
                              "flow FAILED (cannot prime browser)", env=_env())
    index = []
    rc_total = 0
    for number, (argv, step_args) in enumerate(parsed_steps, 1):
        step_dir = os.path.join(root, f"step-{number:02d}")
        for _attr in ("state", "browser", "headed", "verbose", "log",
                      "no_evidence", "evidence_name"):
            _sv = getattr(step_args, _attr, None)
            if _sv not in (None, False) and _sv != getattr(args, _attr, None):
                print(f"warning: step {number}: --{_attr.replace('_', '-')} "
                      "is overridden by the flow-level value", file=sys.stderr)
        step_args.state = getattr(args, "state", None)
        step_args.headed = getattr(args, "headed", False)
        step_args.browser = getattr(args, "browser", None)
        step_args.verbose = getattr(args, "verbose", False)
        step_args.log = getattr(args, "log", None)
        step_args.no_evidence = getattr(args, "no_evidence", False)
        step_args.evidence_name = getattr(args, "evidence_name", None)
        if not getattr(step_args, "dialog", None):
            step_args.dialog = getattr(args, "dialog", None)
        # Keep step-produced files inside their numbered step directory.
        if step_args.cmd == "shot":
            os.makedirs(step_dir, exist_ok=True)
            step_args.name = os.path.join(step_dir, os.path.basename(step_args.name))
            if getattr(step_args, "save_to", None):
                step_args.save_to = os.path.join(
                    step_dir, os.path.basename(step_args.save_to))
        elif step_args.cmd == "wait-stable" and getattr(step_args, "save", None):
            os.makedirs(step_dir, exist_ok=True)
            step_args.save = os.path.join(step_dir, os.path.basename(step_args.save))
        elif step_args.cmd == "http" and getattr(step_args, "save_body", None):
            os.makedirs(step_dir, exist_ok=True)
            step_args.save_body = os.path.join(
                step_dir, os.path.basename(step_args.save_body))
        console_start = time.time()
        step_start = time.monotonic()
        rc = run_command(step_args, s, evidence=False)
        duration = time.monotonic() - step_start
        if s.cfg.get("evidence_enabled", True):
            try:
                os.makedirs(step_dir, exist_ok=True)
                screenshot_ok = False
                if s.page_alive() and step_args.cmd != "shot":
                    try:
                        s.page.screenshot(path=os.path.join(step_dir, "screenshot.png"))
                        screenshot_ok = True
                    except Exception as exc:
                        print(f"warning: step {number} screenshot failed: "
                              f"{first_line(exc)}", file=sys.stderr)
                receipt = {
                    "step": number,
                    "cmd": step_args.cmd,
                    "argv": redact_argv(argv),
                    "exit": rc,
                    "duration_s": round(duration, 2),
                    "url": redact_url(safe_url(s)),
                    "title": redact_text(safe_title(s)),
                    "match": s.last_match,
                    "dialog": s.last_dialog,
                    "screenshot": screenshot_ok,
                    "http": s.last_http,
                    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "evidence": sorted(os.listdir(step_dir)),
                }
                with _private_open(os.path.join(step_dir, "receipt.json")) as fh:
                    json.dump(receipt, fh, ensure_ascii=False, indent=2)
                tail = read_jsonl(s.log_path("console.log"), limit=20,
                                  since_ts=console_start)
                with _private_open(os.path.join(step_dir, "console-tail.txt")) as fh:
                    for entry in tail:
                        fh.write(
                            f"[{format_ts(_entry_ts(entry))}] "
                            f"{entry.get('level', '?')}: {redact_text(str(entry.get('text', '')))}\n"
                        )
            except OSError as exc:
                print(f"warning: step evidence failed: {first_line(exc)}", file=sys.stderr)
        _entry = {
            "step": number,
            "cmd": step_args.cmd,
            "argv": redact_argv(argv),
            "exit": rc,
            "duration_s": round(duration, 2),
            "dir": f"step-{number:02d}",
        }
        if rc != 0 and getattr(s, "last_error", None):
            _entry["error"] = s.last_error
        index.append(_entry)
        # Receipt captured; clear so the outer flow command does not re-warn
        # the step's dialog at flow level (the step already warned).
        s.last_dialog = None
        if rc != 0:
            rc_total = rc
            break
    if s.cfg.get("evidence_enabled", True):
        try:
            write_flow_summary(root, index, len(steps), time.monotonic() - started, args.file, env=_env())
        except OSError as exc:
            print(f"warning: flow summary failed: {first_line(exc)}", file=sys.stderr)
    passed = sum(1 for e in index if e["exit"] == 0)
    ran = len(index)
    if rc_total == 0:
        verdict = f"flow passed: {passed}/{len(steps)} steps"
    else:
        failed_at = index[-1]["step"] if index else 0
        verdict = (
            f"flow FAILED at step {failed_at} of {len(steps)} "
            f"({passed}/{ran} run steps passed)"
        )
    if s.cfg.get("evidence_enabled", True):
        _point_latest(root)
    where = f" | evidence: {root}" if s.cfg.get("evidence_enabled", True) else ""
    print(verdict + where)
    s.log.write(f"{verdict}")
    return rc_total


DISPATCH = {
    "goto": cmd_goto,
    "url": cmd_url,
    "title": cmd_title,
    "dump-labels": cmd_dump_labels,
    "find": cmd_find,
    "tap": cmd_tap,
    "wait": cmd_wait,
    "wait-gone": cmd_wait_gone,
    "wait-stable": cmd_wait_stable,
    "scroll-to": cmd_scroll_to,
    "scroll": cmd_scroll,
    "text": cmd_text,
    "clear": cmd_clear,
    "upload": cmd_upload,
    "select": cmd_select,
    "assert": cmd_assert,
    "swipe": cmd_swipe,
    "key": cmd_key,
    "shot": cmd_shot,
    "screen": cmd_screen,
    "console": cmd_console,
    "network": cmd_network,
    "http": cmd_http,
    "flow": cmd_flow,
}


def _warn_dialog(s):
    d = getattr(s, "last_dialog", None)
    if not d:
        return
    suffix = "; the gated action did not happen" if d.get("action") == "dismiss" else ""
    print(f"warning: dialog {d.get('action')} {d.get('type')}: "
          f"{d.get('message')!r}{suffix}", file=sys.stderr)


def run_command(args, s, evidence=True):
    fn = DISPATCH.get(args.cmd)
    if fn is None:
        raise WebtapError(f"unknown command {args.cmd!r}")
    # Per-command state: dialog overrides apply to THIS command only and
    # are restored afterwards; last_* records describe this command only,
    # never a previous step's events.
    prev_dialog = getattr(s, "dialog_action", "auto")
    s.last_match = None
    s.last_dialog = None
    s.last_http = None
    s.last_error = None
    s._json_envelope_emitted = False
    dialog = getattr(args, "dialog", None)
    if dialog:
        s.dialog_action = dialog
    try:
        # Standalone runs get the same semantic checks as flow preflight,
        # before prime() launches anything: usage errors exit 2.
        try:
            validate_step_semantics(args, s.cfg)
        except WebtapError as exc:
            msg = redact_text(str(exc))
            print(f"ERROR: {msg}", file=sys.stderr)
            s.last_error = msg
            s.log.write(f"error: {msg}")
            if getattr(args, "json", False) and args.cmd in ("find", "dump-labels", "http"):
                print(json.dumps({"error": msg}, ensure_ascii=False))
            return 2
        if args.cmd in PRIME_VERBS:
            try:
                s.prime()
            except WebtapError as exc:
                msg = redact_text(first_line(exc))
                print(f"ERROR: {msg}", file=sys.stderr)
                s.last_error = msg
                _warn_dialog(s)
                if getattr(args, "json", False) and args.cmd in ("find", "dump-labels", "http"):
                    print(json.dumps({"error": msg}, ensure_ascii=False))
                s.log.write(f"error: {msg}")
                return 2
            if getattr(s, "_prime_error", None):
                msg = redact_text(f"cannot reopen last URL: {s._prime_error}")
                print(f"ERROR: {msg}", file=sys.stderr)
                s.last_error = msg
                _warn_dialog(s)
                if getattr(args, "json", False) and args.cmd in ("find", "dump-labels", "http"):
                    print(json.dumps({"error": msg}, ensure_ascii=False))
                s.log.write(f"error: {msg}")
                return 2
        try:
            rc = fn(args, s)
        except SelectionMiss as exc:
            msg = redact_text(str(exc))
            print(f"MISS: {msg}", file=sys.stderr)
            s.last_error = msg
            s.log.write(f"miss: {msg}")
            rc = 1
        except WebtapError as exc:
            msg = redact_text(str(exc))
            print(f"ERROR: {msg}", file=sys.stderr)
            s.last_error = msg
            s.log.write(f"error: {msg}")
            rc = 2
        except Exception as exc:
            rc = classify_exception(exc)
            msg = redact_text(first_line(exc))
            print(f"ERROR: {msg}", file=sys.stderr)
            s.last_error = msg
            s.log.write(f"error: {msg}")
        _warn_dialog(s)
        if rc != 0 and getattr(args, "json", False) \
                and args.cmd in ("find", "dump-labels", "http") \
                and not getattr(s, "_json_envelope_emitted", False):
            print(json.dumps({"error": getattr(s, "last_error", None) or f"exit {rc}"},
                             ensure_ascii=False))
            s._json_envelope_emitted = True
        if evidence and args.cmd in EVIDENCE_VERBS and s.launched \
                and not getattr(args, "dry_run", False):
            write_evidence(s, args, rc)
        return rc
    finally:
        s.dialog_action = prev_dialog


def _parity_hint():
    """Opt-in (TAM_PARITY_HINT=1) parity reminder when switching drivers
    mid-session: same verb names, different semantics (beta B-02)."""
    if os.environ.get("TAM_PARITY_HINT", "").strip().lower() in ("1", "true", "yes"):
        print("parity reminder: wait=presence|visibility, scroll-to loop|one-shot, "
              "--id resource-id|CSS, multi-match first|strict — see "
              "docs/uitap.md and docs/webtap.md", file=sys.stderr)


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


def _run_args(args, shared=None):
    log = Logger(getattr(args, "log", None))
    if args.cmd == "version":
        print(f"webtap {VERSION}")
        return 0
    if args.cmd == "selftest":
        try:
            selftest()
        except AssertionError as exc:
            print(f"ERROR: selftest failed: {exc}", file=sys.stderr)
            return 2
        return 0
    try:
        cfg, warnings = load_config()
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        _refused = cfg.pop("_outside_file_keys", [])
        if _refused:
            print(f"ERROR: .webtap.json points outside the project: "
                  f"{', '.join(_refused)} (pass --state or WEBTAP_STATE "
                  f"explicitly to allow it)", file=sys.stderr)
            return 2
        if any(w.startswith("unknown dialog action") for w in warnings):
            # Fail closed: a typo'd dialog action must not silently downgrade
            # to dismiss (confirm-gated submits would fail green).
            print("ERROR: unknown dialog action in config/env (see --help)", file=sys.stderr)
            return 2
        cfg = apply_cli(cfg, args)
        if args.cmd == "doctor":
            lines, ok = _doctor_report(cfg)
            for line in lines:
                print(line)
            log.write(f"doctor -> {'ok' if ok else 'problems found'}")
            return 0 if ok else 2
        session = Session(cfg, log, shared=shared)
        try:
            rc = run_command(args, session)
        finally:
            session.shutdown()
        log.write(f"exit {rc}")
        return rc
    except WebtapError as exc:
        print(f"ERROR: {redact_text(str(exc))}", file=sys.stderr)
        log.write(f"error: {exc}")
        return 2


def serve_response(rc, out_text, err_text):
    return json.dumps({"exit": rc, "stdout": redact_text(out_text or ""),
                       "stderr": redact_text(err_text or "")}, ensure_ascii=False)


def _close_shared(shared):
    if shared.get("browser") is not None:
        try:
            shared["browser"].close()
        except Exception:
            pass
    if shared.get("pw") is not None:
        try:
            shared["pw"].stop()
        except Exception:
            pass
    shared.clear()


def serve_loop(stdin, stdout, parser):
    """Persistent JSON-lines loop; pooled browser with fresh context per request (D255/D264)."""
    shared = {}
    try:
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
                    rc = _run_args(args, shared=shared)
            except (json.JSONDecodeError, ValueError) as exc:
                rc = 2
                err_buf.write(str(exc))
            stdout.write(serve_response(rc, out_buf.getvalue(), err_buf.getvalue()) + "\n")
            stdout.flush()
    finally:
        _close_shared(shared)
    return 0

def main(argv=None):
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    _parity_hint()
    # Contract: --selftest aliases the selftest verb (D169).
    _argv = ["selftest" if a == "--selftest" else a for a in (argv if argv is not None else sys.argv[1:])]
    args = _parse_args_redacted(build_parser(), _argv)
    if args.cmd == "serve":
        return serve_loop(sys.stdin, sys.stdout, build_parser())
    return _run_args(args)


def _viewport_type(value):
    m = re.fullmatch(r"(\d+)x(\d+)", value or "") or re.fullmatch(r"(\d+),(\d+)", value or "")
    if not m or int(m.group(1)) <= 0 or int(m.group(2)) <= 0:
        raise argparse.ArgumentTypeError(f"bad viewport {value!r}; use WxH like 390x844")
    return (int(m.group(1)), int(m.group(2)))


def build_parser():
    manual = "\n".join(__doc__.splitlines()[1:]).strip()
    p = argparse.ArgumentParser(
        prog="webtap.py",
        description=__doc__.splitlines()[0],
        epilog=(
            manual
            + "\n\nexamples:\n"
            "  webtap.py goto http://localhost:3000\n"
            "  webtap.py tap \"Sign in\" --expect \"Dashboard\"\n"
            "  webtap.py text --into \"Email\" \"me@example.com\"\n"
            "  webtap.py flow acceptance.json\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--state", default=None, metavar="FILE",
                   help="storage-state file (default .webtap/state.json)")
    p.add_argument("--headed", action="store_true", help="show the browser window")
    p.add_argument("--browser", choices=BROWSERS, default=None,
                   help="chromium (default), firefox, or webkit")
    p.add_argument("--verbose", action="store_true", help="explain misses")
    p.add_argument("--log", default=None, metavar="FILE",
                   help="append an audit line per run")
    p.add_argument("--evidence-name", default=None, metavar="NAME",
                   help="prefix for this run's evidence files (default: timestamp)")
    p.add_argument("--no-evidence", action="store_true",
                   help="do not write screenshots or receipts")
    p.add_argument("--dialog", choices=DIALOG_ACTIONS, default=None,
                   help="native dialog handling: accept, dismiss, or auto "
                        "(auto = dismiss, the default). Use accept for "
                        "confirm()-gated submits.")
    p.add_argument("--viewport", type=_viewport_type, default=None, metavar="WxH",
                   help="viewport size e.g. 390x844 (default .webtap.json "
                        "viewport, else 1280x800)")
    p.add_argument("--mobile", action="store_true",
                   help="mobile emulation: is_mobile + has_touch (chromium/webkit); "
                        "combine with --viewport for a phone-sized touch viewport")
    sub = p.add_subparsers(dest="cmd", required=True)
    subs = []

    def new_sub(name, **kw):
        sp = sub.add_parser(name, **kw)
        subs.append(sp)
        return sp

    def add_globals(sp):
        # Mirrored so global options work on either side of the subcommand;
        # SUPPRESS keeps values set before the subcommand from being clobbered.
        sp.add_argument("--state", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        sp.add_argument("--headed", action="store_true", default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)
        sp.add_argument("--browser", choices=BROWSERS, default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)
        sp.add_argument("--verbose", action="store_true", default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)
        sp.add_argument("--log", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        sp.add_argument("--evidence-name", default=argparse.SUPPRESS,
                        help=argparse.SUPPRESS)
        sp.add_argument("--no-evidence", action="store_true",
                        default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        sp.add_argument("--dialog", choices=DIALOG_ACTIONS,
                        default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        sp.add_argument("--viewport", type=_viewport_type,
                        default=argparse.SUPPRESS, help=argparse.SUPPRESS)
        sp.add_argument("--mobile", action="store_true",
                        default=argparse.SUPPRESS, help=argparse.SUPPRESS)

    def add_selector(sp, label=True):
        if label:
            sp.add_argument("label", nargs="?",
                            help="accessible-name substring")
        sp.add_argument("--role", default=None, help="ARIA role filter")
        sp.add_argument("--id", default=None, help="CSS selector instead of a label")
        sp.add_argument("--within", default=None,
                    help="scope to a parent (#/./[ prefix = CSS selector, else label)")
        mode = sp.add_mutually_exclusive_group()
        mode.add_argument("--exact", action="store_true", help="whole-name match")
        mode.add_argument("--regex", action="store_true",
                          help="treat the label as a regular expression")
        sp.add_argument("--case-sensitive", action="store_true",
                        help="stop folding case")
        sp.add_argument("--nth", type=int, default=None,
                        help="pick the Nth match (0-based)")
        pos = sp.add_mutually_exclusive_group()
        pos.add_argument("--topmost", action="store_true", help="pick highest")
        pos.add_argument("--bottommost", action="store_true", help="pick lowest")
        pos.add_argument("--leftmost", action="store_true", help="pick leftmost")
        pos.add_argument("--rightmost", action="store_true", help="pick rightmost")

    g = new_sub("goto", help="navigate and wait for load")
    g.add_argument("url")

    u = new_sub("url", help="print the current URL")
    u.add_argument("url", nargs="?", help="navigate there first if given")

    ti = new_sub("title", help="print the page title")
    ti.add_argument("url", nargs="?", help="navigate there first if given")

    dl = new_sub("dump-labels", help="list matching elements")
    add_selector(dl)
    dl_mode = dl.add_mutually_exclusive_group()
    dl_mode.add_argument("--json", action="store_true",
                         help="JSON list of {role,name,tag,bounds:[x,y,w,h]|null}")
    dl_mode.add_argument("--tree", action="store_true", help="ARIA snapshot text instead")
    dl.add_argument("--limit", type=int, default=200)

    f = new_sub("find", help="print first match, exit 1 on miss")
    add_selector(f)
    f.add_argument("--json", action="store_true",
                   help="JSON {role,name,tag,bounds:[x,y,w,h]|null}; on miss prints {\"error\": ...}")

    t = new_sub("tap", help="click a match, coordinates, or --xy")
    t.add_argument("target", nargs="*")
    t.add_argument("--xy", nargs=2, type=int, metavar=("X", "Y"))
    add_selector(t, label=False)
    t.add_argument("--button", choices=["left", "right", "middle"], default="left",
                   help="mouse button (right opens a context menu)")
    t.add_argument("--retry", type=int, default=1, help="attempts, default 1")
    t.add_argument("--retry-delay", type=float, default=0.4,
                   help="seconds between --retry attempts")
    t.add_argument("--dry-run", action="store_true",
                   help="resolve and report the target without acting")
    t.add_argument("--expect", default=None, help="verify this is visible after tapping")
    e_mode = t.add_mutually_exclusive_group()
    e_mode.add_argument("--expect-exact", action="store_true")
    e_mode.add_argument("--expect-regex", action="store_true")
    t.add_argument("--expect-timeout", type=float, default=5,
                   help="seconds to wait for --expect")

    w = new_sub("wait", help="poll until visible")
    add_selector(w)
    w.add_argument("--timeout", type=float, default=None,
                   help="seconds to poll (default: config timeout_default)")
    w.add_argument("--interval", type=float, default=0.5,
                   help="seconds between polls (must be > 0)")

    wg = new_sub("wait-gone", help="poll until hidden or detached")
    add_selector(wg)
    wg.add_argument("--timeout", type=float, default=None,
                    help="seconds to poll (default: config timeout_default)")
    wg.add_argument("--interval", type=float, default=0.5,
                    help="seconds between polls (must be > 0)")

    ws = new_sub("wait-stable", help="wait until the DOM signature settles")
    ws.add_argument("--network-idle", action="store_true")
    ws.add_argument("--rounds", type=int, default=3)
    ws.add_argument("--interval", type=float, default=1.0)
    ws.add_argument("--timeout", type=float, default=30.0)
    ws.add_argument("--save", default=None, metavar="FILE",
                    help="save the ARIA snapshot text to FILE")

    st = new_sub("scroll-to", help="scroll the first match into view")
    add_selector(st)

    sc = new_sub("scroll", help="wheel-scroll the viewport")
    sc.add_argument("direction", choices=["up", "down", "left", "right"])
    sc.add_argument("--pixels", type=int, default=600)

    tx = new_sub("text", help="fill a field (or the focused one)")
    tx.add_argument("value", nargs="+")
    tx.add_argument("--into", default=None, metavar="LABEL")
    tx.add_argument("--clear", action="store_true")
    tx.add_argument("--append", action="store_true",
                    help="focused typing: insert at cursor without select-all "
                         "(default replaces the current value)")

    up = new_sub("upload", help="set files on a file input")
    up.add_argument("files", nargs="+", metavar="FILE")
    up.add_argument("--into", default=None, metavar="LABEL",
                    help="label of the file input (or use --id/--role)")
    add_selector(up, label=False)

    asrt = new_sub("assert", help="assert text, count, or attribute of a match")
    add_selector(asrt)
    asrt.add_argument("--text-equals", default=None, metavar="TEXT")
    asrt.add_argument("--text-contains", default=None, metavar="TEXT")
    asrt.add_argument("--count", type=int, default=None)
    asrt.add_argument("--attr", default=None, metavar="NAME",
                      help="attribute name (requires --equals)")
    asrt.add_argument("--equals", default=None, metavar="VALUE")

    sw = new_sub("swipe", help="touch swipe by direction or coordinates (CDP)")
    sw.add_argument("coords", nargs="+")
    sw.add_argument("--distance", type=int, default=None)
    sw.add_argument("--duration", type=int, default=300)

    cl = new_sub("clear", help="clear a field (or the focused one)")
    cl.add_argument("--into", default=None, metavar="LABEL")

    se = new_sub("select", help="choose option(s) on a <select> by value or label")
    se.add_argument("values", nargs="+", metavar="OPTION")
    se.add_argument("--into", default=None, metavar="LABEL",
                    help="label of the select (or use --id/--role)")
    add_selector(se, label=False)

    k = new_sub("key", help="press a key")
    k.add_argument("name")

    sh = new_sub("shot", help="screenshot to <name>.<ext>")
    sh.add_argument("name")
    sh.add_argument("--full-page", action="store_true",
                    help="stitched full-page capture; fixed/sticky chrome may "
                         "repeat or be absent when idle-hidden — prefer a "
                         "viewport or --element shot to judge chrome")
    sh.add_argument("--element", default=None, metavar="SEL")
    sh.add_argument("--format", choices=["png", "jpeg", "webp"], default=None)
    sh.add_argument("--save-to", default=None, metavar="PATH",
                    help="also copy the screenshot to PATH (flat evidence export)")

    co = new_sub("console", help="recent console messages from the rolling log")
    co.add_argument("--since", type=float, default=None,
                    help="only entries from the last N seconds")
    co.add_argument("--lines", type=int, default=100,
                    help="maximum entries to print (newest last)")

    ne = new_sub("network", help="recent requests from the rolling log")
    ne.add_argument("--since", type=float, default=None)
    ne.add_argument("--lines", type=int, default=100)
    ne.add_argument("--filter", default=None, metavar="PAT")

    ht = new_sub("http", help="raw HTTP request through the browser context",
                 description="Raw HTTP request through the browser context "
                             "(cookies included, redirects unfollowed by default). "
                             "Any HTTP status exits 0 unless --expect-status or "
                             "--expect-body fails (exit 1); usage/launch failures exit 2.")
    ht.add_argument("url")
    ht.add_argument("--method", default="GET",
                    choices=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"])
    ht.add_argument("--header", action="append", default=None, metavar="K:V",
                    help="repeatable request header")
    ht.add_argument("--data", default=None, metavar="TEXT",
                    help="raw request body (mutually exclusive with --form)")
    ht.add_argument("--form", action="append", default=None, metavar="K=V",
                    help="repeatable form field")
    ht.add_argument("--expect-status", type=int, default=None,
                    help="exit 1 unless the response status matches")
    ht.add_argument("--expect-body", default=None, metavar="TEXT",
                    help="exit 1 unless the body contains TEXT")
    ht.add_argument("--max-redirects", type=int, default=None,
                    help="redirect limit (default 0: report the raw status)")
    ht.add_argument("--timeout", type=float, default=None)
    ht.add_argument("--save-body", default=None, metavar="FILE",
                    help="write the response body bytes to FILE")
    ht.add_argument("--json", action="store_true",
                    help="print the http record as JSON instead of status/headers/body")

    fl = new_sub(
        "flow", help="run a step sequence in one browser session",
        description="Run a JSON step list in one browser session, writing "
                    "per-step evidence and a verdict.",
        epilog=(
            "step schema: each step is an object with \"cmd\" plus the same\n"
            "keys as the CLI, e.g. {\"cmd\": \"tap\", \"label\": \"Save\"}.\n"
            "Positional keys: label (tap/find/wait/wait-gone/scroll-to/\n"
            "dump-labels; tap also accepts \"target\"), url (goto/url/title/\n"
            "http/flow file), value (text), name (key/shot), direction\n"
            "(scroll). Keys starting with \"_\" and \"note\"/\"comment\" are\n"
            "ignored. Repeatable flags (header/form) take a list (one flag\n"
            "per item) or, for form/header, a dict. Shot names and --save/\n"
            "--save-body paths are confined (basename) to the step dir.\n"
            "Treat flow files as executable code: review before running (SECURITY.md).\n"
            "Full step reference: docs/flow.md in the skill folder.\n"
            "A step may set \"dialog\": \"accept\" for confirm()-gated submits,\n"
            "and {\"cmd\": \"http\", \"method\": \"POST\", \"url\": \"/void\",\n"
            "\"expect_status\": 419} checks a raw CSRF-less POST. An http step\n"
            "without expect_status passes on ANY HTTP status. Note wait/\n"
            "scroll-to/--id semantics differ across drivers (SKILL parity table).\n\n"
            "example:\n"
            "  [{\"cmd\": \"goto\", \"url\": \"http://localhost:3000/\"},\n"
            "   {\"cmd\": \"wait\", \"label\": \"Library\"},\n"
            "   {\"cmd\": \"tap\", \"label\": \"Add Series\"},\n"
            "   {\"cmd\": \"text\", \"into\": \"Title\", \"value\": \"Solo\"},\n"
            "   {\"cmd\": \"tap\", \"label\": \"Save\"}]\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    fl.add_argument("file", help="JSON file with a list of steps")

    new_sub("serve", help="persistent JSON-lines command loop (reuses one process)")

    new_sub("screen", help="viewport size, dpr, and browser (set size with "
                           "--viewport 390x844 or .webtap.json viewport)")
    new_sub("doctor", help="diagnose python, playwright, and browser binaries")
    new_sub("selftest", help="internal checks, no browser needed")
    new_sub("version", help="print the tool version")

    for sp in subs:
        add_globals(sp)
    return p


def selftest():
    checks = 0

    def check(cond, label):
        nonlocal checks
        if not cond:
            raise AssertionError(f"selftest failed: {label}")
        checks += 1

    samples = [
        (["goto", "http://x/"], "goto"),
        (["url"], "url"),
        (["url", "login"], "url"),
        (["title"], "title"),
        (["dump-labels"], "dump-labels"),
        (["dump-labels", "Save", "--json"], "dump-labels"),
        (["dump-labels", "--tree"], "dump-labels"),
        (["find", "Save"], "find"),
        (["find", "--role", "button"], "find"),
        (["tap", "Save"], "tap"),
        (["tap", "10", "20"], "tap"),
        (["tap", "--xy", "10", "20"], "tap"),
        (["wait", "X"], "wait"),
        (["wait-gone", "X"], "wait-gone"),
        (["wait-stable", "--network-idle", "--rounds", "2"], "wait-stable"),
        (["scroll-to", "X"], "scroll-to"),
        (["scroll", "down", "--pixels", "300"], "scroll"),
        (["text", "hello"], "text"),
        (["text", "x", "--into", "Title", "--clear"], "text"),
        (["clear"], "clear"),
        (["clear", "--into", "Title"], "clear"),
        (["key", "TAB"], "key"),
        (["shot", "x", "--full-page"], "shot"),
        (["shot", "x", "--element", "#hero"], "shot"),
        (["console", "--since", "5"], "console"),
        (["network", "--filter", "api/"], "network"),
        (["http", "http://x/api", "--method", "POST", "--data", "a=1",
          "--expect-status", "419"], "http"),
        (["flow", "x.json"], "flow"),
        (["serve"], "serve"),
        (["screen"], "screen"),
        (["version"], "version"),
    ]
    for argv, expected in samples:
        parsed = build_parser().parse_args(argv)
        check(parsed.cmd == expected, f"parser smoke {argv[0]} {argv[1:]}")

    parser = build_parser()
    check(parser.parse_args(["--state", "s.json", "find", "X"]).state == "s.json",
          "global --state before subcommand")
    check(parser.parse_args(["find", "X", "--state", "s.json"]).state == "s.json",
          "global --state after subcommand")
    check(parser.parse_args(["find", "X", "--headed"]).headed is True,
          "global --headed after subcommand")
    check(parser.parse_args(["--browser", "firefox", "goto", "u"]).browser == "firefox",
          "global --browser before subcommand")
    check(parser.parse_args(["tap", "X", "--retry", "3"]).retry == 3,
          "tap retry parses")
    check(parser.parse_args(["tap", "X", "--nth", "2"]).nth == 2,
          "tap nth parses")
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            build_parser().parse_args(["find", "X", "--exact", "--regex"])
            check(False, "exact plus regex rejected")
        except SystemExit as exc:
            check(exc.code == 2, "exact plus regex exit code")
        try:
            build_parser().parse_args(["goto"])
            check(False, "goto requires url")
        except SystemExit as exc:
            check(exc.code == 2, "missing url exit code")
        try:
            build_parser().parse_args(["flow"])
            check(False, "flow requires file")
        except SystemExit as exc:
            check(exc.code == 2, "missing flow file exit code")

    ns = selector_namespace()
    check(ns.label is None and ns.nth is None and ns.role is None,
          "selector namespace defaults")
    check(selector_namespace(label="x", nth=1).nth == 1, "selector namespace overrides")
    sel = Selector(selector_namespace(label="Save", exact=True))
    check(sel.needs_python_filter() is True, "exact case-insensitive needs filter")
    sel = Selector(selector_namespace(label="Save", exact=True, case_sensitive=True))
    check(sel.needs_python_filter() is True,
          "exact case-sensitive filters (aria CSS branch is substring)")
    sel = Selector(selector_namespace(label="Save"))
    check(sel.needs_python_filter() is False, "plain substring native")
    check(sel.describe() == "substring 'Save'", "selector describe substring")
    check(Selector(selector_namespace(label="x", role="button", regex=True)).describe()
          == "button regex 'x'", "selector describe role regex")
    check(Selector(selector_namespace(id="#save")).describe() == "id '#save'",
          "selector describe id")

    check(match_name("Save & Exit", "save", False, False), "CI substring match")
    check(not match_name("Save & Exit", "save", True, False), "exact mismatch")
    check(match_name("Save", "Save", True, False), "exact CI match")
    check(match_name("save", "Save", True, False), "exact CI folds case")
    check(not match_name("save", "Save", True, True), "exact CS miss")
    check(match_name("save me", "s", False, True), "CS substring hit")

    check(css_attr_escape('a"b') == 'a\\"b', "css quote escape")
    check(css_attr_escape("a\\b") == "a\\\\b", "css backslash escape")

    red = redact_url("http://x/a?token=abc&page=2&api_key=zzz")
    check("token=REDACTED" in red and "page=2" in red and "api_key=REDACTED" in red,
          "url redaction")
    check(redact_url("http://x/plain") == "http://x/plain", "url without query untouched")
    masked = redact_args({"password": "x", "name": "y"})
    check(masked["password"] == "REDACTED" and masked["name"] == "y", "arg redaction")
    check(redact_args({"url": "http://x/?token=abc"})["url"]
          == "http://x/?token=REDACTED", "arg url redaction")
    check(redact_argv(["text", "--into", "Password", "hunter2"])[-1] == "REDACTED",
          "argv redacts a value typed into a sensitive field")
    check(redact_argv(["text", "--into", "Title", "Solo"])[-1] == "REDACTED",
          "argv always redacts typed text values")
    check(redact_argv(["goto", "http://x/?token=abc"])[-1]
          == "http://x/?token=REDACTED", "argv redacts URL secrets")
    check(redact_argv(["tap", "--token", "abc"])[-1] == "REDACTED",
          "argv redacts a value after a sensitive flag")

    check(normalize_key("ENTER") == "Enter", "key alias enter")
    check(normalize_key("arrowdown") == "ArrowDown", "key alias arrowdown")
    check(normalize_key("Control+A") == "Control+A", "key modifier passthrough")
    check(normalize_key("ctrl+shift+t") == "Control+Shift+t", "key multi modifier")
    check(normalize_key("F5") == "F5", "key function row")
    try:
        normalize_key("not a key")
        check(False, "unknown key rejected")
    except WebtapError:
        check(True, "unknown key rejected")

    check(join_url("http://localhost:3000/", "login") == "http://localhost:3000/login",
          "relative join")
    check(join_url("http://localhost:3000/app", "login")
          == "http://localhost:3000/app/login", "relative join without slash")
    check(join_url(None, "https://x/y") == "https://x/y", "absolute passthrough")
    try:
        join_url(None, "login")
        check(False, "relative needs base")
    except WebtapError:
        check(True, "relative needs base")

    check(step_argv({"cmd": "tap", "label": "Add Series"}) == ["tap", "Add Series"],
          "flow tap argv")
    check(step_argv({"cmd": "dump-labels", "label": "Save"}) == ["dump-labels", "Save"],
          "flow dump-labels argv")
    check(step_argv({"cmd": "shot", "name": "01-library", "full_page": True})
          == ["shot", "01-library", "--full-page"], "flow shot argv")
    check(step_argv({"cmd": "text", "into": "Title", "value": "Solo Leveling"})
          == ["text", "--into", "Title", "Solo Leveling"], "flow text argv")
    check(step_argv({"cmd": "tap", "xy": [10, 20]}) == ["tap", "--xy", "10", "20"],
          "flow xy argv")
    check(step_argv({"cmd": "wait", "label": "X", "timeout": 5})
          == ["wait", "X", "--timeout", "5"], "flow timeout argv")
    check(step_argv({"cmd": "goto", "url": "http://x/"}) == ["goto", "http://x/"],
          "flow goto argv")
    parsed = build_parser().parse_args(step_argv({"cmd": "tap", "label": "Add Series"}))
    check(parsed.cmd == "tap" and parsed.target == ["Add Series"],
          "flow argv round-trips through parser")
    try:
        step_argv({"label": "no cmd"})
        check(False, "flow step needs cmd")
    except WebtapError:
        check(True, "flow step needs cmd")

    with tempfile.TemporaryDirectory() as td:
        cfg, warns = load_config(td, {})
        check(cfg["browser"] == "chromium" and warns == [], "config defaults")
        with open(os.path.join(td, ".webtap.json"), "w", encoding="utf-8") as fh:
            json.dump({"browser": "firefox", "timeout_default": 33}, fh)
        cfg, warns = load_config(td, {})
        check(cfg["browser"] == "firefox" and cfg["timeout_default"] == 33.0,
              "config file overlay")
        cfg, warns = load_config(td, {"WEBTAP_BROWSER": "webkit"})
        check(cfg["browser"] == "webkit", "env beats file")
        cfg, warns = load_config(td, {"WEBTAP_BASE_URL": "http://x/"})
        check(cfg["base_url"] == "http://x/", "env base_url")
        args = build_parser().parse_args(
            ["--browser", "chromium", "--state", "z.json", "find", "X"]
        )
        cfg = apply_cli(cfg, args)
        check(cfg["browser"] == "chromium" and cfg["state_file"] == "z.json",
              "cli beats env")
        with open(os.path.join(td, ".webtap.json"), "w", encoding="utf-8") as fh:
            fh.write("{bad json")
        cfg, warns = load_config(td, {})
        check(any("cannot read config" in w for w in warns), "bad config warns")
        cfg, warns = load_config(td, {"WEBTAP_BROWSER": "netscape"})
        check(cfg["browser"] == "chromium" and any("unknown browser" in w for w in warns),
              "bad browser warns and falls back")

    with tempfile.TemporaryDirectory() as td:
        stem = unique_stem(td, "20260101-000000-000-tap")
        check(stem == "20260101-000000-000-tap", "unique stem first")
        with open(os.path.join(td, stem + ".png"), "w", encoding="utf-8") as fh:
            fh.write("x")
        stem2 = unique_stem(td, "20260101-000000-000-tap")
        check(stem2.endswith("-2"), "unique stem collision suffix")

    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "log.jsonl")
        append_jsonl(path, {"ts": 1, "text": "a"})
        append_jsonl(path, {"ts": 2, "text": "b"})
        entries = read_jsonl(path)
        check(len(entries) == 2 and entries[1]["text"] == "b", "jsonl round trip")
        check(len(read_jsonl(path, limit=1)) == 1, "jsonl limit")
        check(read_jsonl(os.path.join(td, "missing.jsonl")) == [], "missing log empty")

    # Tail-only read_jsonl must equal the naive full-parse semantics:
    # bad/blank lines skipped, ts out of order, since boundary inclusive,
    # no trailing newline, limit counts valid matches only.
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "tail.jsonl")
        raw_lines = [
            '{"ts": 5, "text": "a"}', "not json", "",
            '{"ts": 1, "text": "b"}', '{"text": "no-ts"}',
            '{"ts": 9, "text": "c"}', '{"ts": 3, "text": "d"}',
        ]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(raw_lines))  # no trailing newline, on purpose
        naive = [json.loads(x) for x in raw_lines
                 if x.strip() and _parse_jsonl_line(x) is not None]
        check(read_jsonl(path) == naive, "jsonl full read == naive parse")
        check(read_jsonl(path, limit=2) == naive[-2:], "jsonl tail limit == naive[-2:]")
        check(read_jsonl(path, limit=99) == naive, "jsonl tail limit>count == all")
        check(read_jsonl(path, limit=2, since_ts=3)
              == [e for e in naive if _entry_ts(e) >= 3][-2:],
              "jsonl tail since+limit == naive filtered tail")
        check(read_jsonl(path, predicate=lambda e: e.get("text") == "b")
              == [e for e in naive if e.get("text") == "b"], "jsonl tail predicate")

    check(classify_exception(Exception("Executable doesn't exist at /x")) == 2,
          "fatal launch classified 2")
    check(classify_exception(Exception("Timeout 30000ms exceeded")) == 2,
          "plain exception classified 2")

    class FakeTimeoutError(Exception):
        pass

    FakeTimeoutError.__name__ = "TimeoutError"
    check(classify_exception(FakeTimeoutError("x")) == 1, "timeout classified 1")
    check(is_fatal_message("Target page, context or browser has been closed"),
          "fatal hint matches")
    check(not is_fatal_message("strict mode violation"), "non-fatal message")

    check(request_line({"method": "GET", "url": "http://x/y", "status": 200, "ms": 143})
          == "GET http://x/y 200 143ms", "request line format")
    check(request_line({"method": "POST", "url": "http://x/y", "status": "FAILED",
                        "ms": 1}) == "POST http://x/y FAILED 1ms",
          "failed request line format")

    with tempfile.TemporaryDirectory() as td:
        flow = os.path.join(td, "f.json")
        with open(flow, "w", encoding="utf-8") as fh:
            fh.write('[{"cmd": "goto", "url": "http://x/"}]')
        check(len(load_flow(flow)) == 1, "flow load ok")
        bad = os.path.join(td, "bad.json")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("{}")
        try:
            load_flow(bad)
            check(False, "flow object rejected")
        except WebtapError:
            check(True, "flow object rejected")

    # Dialog handling: config/env/CLI plumbing (actual accept/dismiss is
    # exercised live against a browser, not in this target-free selftest)
    with tempfile.TemporaryDirectory() as td:
        cfg, warns = load_config(td, {"WEBTAP_DIALOG": "accept"})
        check(cfg["dialog"] == "accept"
              and any("blindly" in w for w in warns), "env dialog accept warns")
        cfg, warns = load_config(td, {"WEBTAP_DIALOG": "sometimes"})
        check(cfg["dialog"] == "auto" and any("dialog" in w for w in warns),
              "bad dialog action warns and falls back to auto")
        args = build_parser().parse_args(["--dialog", "accept", "find", "X"])
        check(args.dialog == "accept", "global --dialog before verb")
        args = build_parser().parse_args(["find", "X", "--dialog", "dismiss"])
        check(args.dialog == "dismiss", "global --dialog after verb")
        args = build_parser().parse_args(["--dialog", "accept", "tap", "Void",
                                          "--dialog", "dismiss"])
        check(args.dialog == "dismiss", "later --dialog wins")

    # Role-only selectors resolve via get_by_role instead of raising
    class FakeRoot:
        def get_by_role(self, role):
            return ("by_role", role)
    role_sel = Selector(selector_namespace(role="button"))
    check(role_sel.candidates(FakeRoot()) == ("by_role", "button"),
          "role-only selector candidates")
    check(role_sel.describe() == "button (any)", "role-only describe")
    check(role_sel.needs_python_filter() is False, "role-only needs no filter")

    # Raw HTTP helpers (parsing only; the request itself needs a browser)
    check(parse_http_headers(["X-A: 1", "Content-Type: text/plain"]) ==
          {"X-A": "1", "Content-Type": "text/plain"}, "header parse")
    check(parse_http_form(["a=1", "b=x=y"]) == {"a": "1", "b": "x=y"}, "form parse")
    for bad, fn in (("no-colon", parse_http_headers), ("noequals", parse_http_form)):
        try:
            fn([bad])
            check(False, f"bad http item rejected: {bad}")
        except WebtapError:
            check(True, f"bad http item rejected: {bad}")
    check(step_argv({"cmd": "http", "url": "http://x/void", "method": "POST",
                     "expect_status": 419}) ==
          ["http", "http://x/void", "--method", "POST", "--expect-status", "419"],
          "flow http argv")
    args = build_parser().parse_args(step_argv(
        {"cmd": "http", "url": "http://x/", "dialog": "accept"}))
    check(args.cmd == "http" and args.dialog == "accept", "flow http dialog parses")

    # Redaction edges: userinfo, fragments, --flag=value, free text
    check("pass=REDACTED" not in redact_url("http://user:pass@x/") and
          "user:REDACTED@x" in redact_url("http://user:pass@x/"),
          "url userinfo password redacted")
    check("access_token=REDACTED" in redact_url("http://x/app#access_token=abc&tab=1"),
          "url fragment token redacted")
    masked = redact_argv(["text", "--password=hunter2", "next"])
    check(masked[1] == "--password=REDACTED" and masked[2] == "REDACTED",
          "argv --flag=value redacts value (text values always masked)")
    masked = redact_text("GET http://x/?token=abc password: hunter2 done")
    check("token=REDACTED" in masked and "password: REDACTED" in masked,
          "free text secrets scrubbed")

    # jsonl limits: 0 means none (not everything), unique dirs do not collide
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "log.jsonl")
        append_jsonl(path, {"ts": 1, "text": "a"})
        check(read_jsonl(path, limit=0) == [], "jsonl limit 0 is empty")
        check(unique_dirname(td, "flow-x") == "flow-x", "unique dirname first")
        os.makedirs(os.path.join(td, "flow-x"))
        check(unique_dirname(td, "flow-x") == "flow-x-2", "unique dirname collision")

    # Semantic redaction (round 2): order-independent, http-aware, URL-safe
    check("hunter2" not in redact_argv(["text", "hunter2", "--into", "Password"]),
          "value-first text order redacted")
    check(redact_argv(["text", "--into=Password", "hunter2"])[-1] == "REDACTED",
          "--into= form redacts following value")
    check(redact_argv(["text", "--into", "PIN", "1234"])[-1] == "REDACTED",
          "PIN-labelled field redacted")
    check(redact_argv(["text", "focused-secret"])[-1] == "REDACTED",
          "focused-field typing redacted")
    http_red = redact_argv(["http", "/void?token=abc123", "--method", "POST",
                            "--data", "password=hunter2",
                            "--header", "Authorization: Bearer abc123",
                            "--form", "api_key=zzz"])
    check(http_red == ["http", "/void?token=REDACTED", "--method", "POST",
                       "--data", "REDACTED", "--header", "REDACTED",
                       "--form", "REDACTED"],
          "http flow argv fully redacted incl. relative URL")
    check(redact_url("http://x/#/dashboard?tab=1") == "http://x/#/dashboard?tab=1",
          "hash route fragment preserved")
    check("access_token=REDACTED" in redact_url("http://x/#access_token=abc&tab=1"),
          "fragment token pairs redacted")
    check("token=REDACTED" in redact_url("http://x/?a=1;token=abc"),
          "semicolon-separated token redacted")
    check("jwt=REDACTED" in redact_url("http://x/?jwt=abc&page=2"),
          "jwt query redacted")
    check(redact_url("http://x/?flag&token=1") == "http://x/?flag&token=REDACTED",
          "bare query flags preserved")
    masked = redact_text('{"token": "abc123"}')
    check("abc123" not in masked and "REDACTED" in masked, "JSON-quoted secret redacted")
    masked = redact_text("Authorization: Bearer abc123token")
    check("abc123token" not in masked, "Authorization Bearer redacted")
    masked = redact_text("Your code is 123456")
    check("123456" not in masked, "'code is' value redacted")

    # step_argv round-2 ergonomics
    check(step_argv({"cmd": "http", "url": "http://x/", "method": "POST",
                     "header": ["A: 1", "B: 2"]}) ==
          ["http", "http://x/", "--method", "POST", "--header", "A: 1", "--header", "B: 2"],
          "repeatable header list emits flag per item")
    check(step_argv({"cmd": "http", "url": "http://x/", "form": {"a": "1", "b": "2"}}) ==
          ["http", "http://x/", "--form", "a=1", "--form", "b=2"],
          "dict form expands per field")
    check(step_argv({"cmd": "wait_stable"}) == ["wait-stable"],
          "cmd underscores/case normalised")
    check(step_argv({"cmd": "tap", "target": "Save", "_comment": "hi"}) == ["tap", "Save"],
          "target alias and _comment key")
    try:
        step_argv({"cmd": "tap", "label": None})
        check(False, "null positional rejected")
    except WebtapError:
        check(True, "null positional rejected")
    parsed_http = build_parser().parse_args(step_argv(
        {"cmd": "http", "url": "http://x/", "header": ["A: 1", "B: 2"],
         "form": {"a": "1"}}))
    check(parsed_http.header == ["A: 1", "B: 2"] and parsed_http.form == ["a=1"],
          "http repeatable step round-trips through parser")
    with contextlib.redirect_stderr(io.StringIO()):
        try:
            build_parser().parse_args(["dump-labels", "--json", "--tree"])
            check(False, "--json/--tree mutually exclusive")
        except SystemExit as exc:
            check(exc.code == 2, "--json/--tree mutually exclusive")
    try:
        Selector(selector_namespace(id="#x", regex=True)).candidates(FakeRoot())
        check(False, "--id with --regex rejected")
    except WebtapError:
        check(True, "--id with --regex rejected")

    # cmd_http against a fake API session (no browser)
    class FakeResp:
        def __init__(self, status, body=b"", headers=None):
            self.status, self._body, self.headers = status, body, headers or {}
        def body(self):
            return self._body

    class FakeAPI:
        def __init__(self, resp):
            self.resp, self.kwargs = resp, None
        def fetch(self, url, **kwargs):
            self.kwargs = kwargs
            return self.resp

    class FakeHTTPSession:
        def __init__(self, resp):
            self.cfg = {"base_url": "http://x/", "timeout_default": 20.0}
            self.api = FakeAPI(resp)
            self.log = Logger(None)
            self.state_dirty = False
            self.last_http = None

    with contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        fs = FakeHTTPSession(FakeResp(419, b"PAGE EXPIRED"))
        hargs = build_parser().parse_args(
            ["http", "/void", "--method", "POST", "--expect-status", "419"])
        check(cmd_http(hargs, fs) == 0, "http expect-status match exits 0")
        check(fs.api.kwargs.get("max_redirects") == 0, "http redirects unfollowed by default")
        check(fs.last_http["status"] == 419, "http record kept")
        fs = FakeHTTPSession(FakeResp(419, b'{"token": "abc123"}',
                                      {"Location": "http://x/reset?token=abc123"}))
        hargs = build_parser().parse_args(
            ["http", "/void", "--method", "POST", "--expect-status", "200"])
        check(cmd_http(hargs, fs) == 1, "http expect-status mismatch exits 1")
        check("abc123" not in fs.last_http["body_preview"]
              and "abc123" not in fs.last_http["headers"].get("Location", ""),
              "http body/header secrets redacted in record")
        fs = FakeHTTPSession(FakeResp(200, b"ok"))
        hargs = build_parser().parse_args(
            ["http", "/void", "--expect-status", "999"])
        try:
            cmd_http(hargs, fs)
            check(False, "expect-status range validated")
        except WebtapError:
            check(True, "expect-status range validated")

    # run_command: dialog override is per-command; last_* reset per command
    class FakeRunSession:
        def __init__(self):
            self.cfg = {"verbose": False}
            self.log = Logger(None)
            self.launched = False
            self.dialog_action = "auto"
            self.last_match = {"stale": True}
            self.last_dialog = {"stale": True}
            self.last_http = {"stale": True}
            self.seen_dialog = None
        def prime(self):
            pass

    _orig_goto = DISPATCH["goto"]
    try:
        def _fake_goto(a, s):
            s.seen_dialog = s.dialog_action
            s.last_dialog = {"type": "confirm", "action": s.dialog_action}
            return 0
        DISPATCH["goto"] = _fake_goto
        fake_s = FakeRunSession()
        dargs = build_parser().parse_args(["--dialog", "accept", "goto", "http://x/"])
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            rc = run_command(dargs, fake_s, evidence=False)
        check(rc == 0 and fake_s.seen_dialog == "accept",
              "per-command dialog accept applies during command")
        check(fake_s.dialog_action == "auto", "dialog action restored after command")
        check(fake_s.last_dialog == {"type": "confirm", "action": "accept"},
              "dialog record kept after command")
        dargs2 = build_parser().parse_args(["goto", "http://x/"])
        dargs2.dialog = None
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            run_command(dargs2, fake_s, evidence=False)
        check(fake_s.seen_dialog == "auto", "next command sees restored dialog default")
    finally:
        DISPATCH["goto"] = _orig_goto

    # cmd_flow preflight: invalid step fails before executing anything,
    # with a FAILED summary naming the error
    class FakeFlowSession:
        def __init__(self, evidence_dir):
            self.cfg = {"evidence_dir": evidence_dir, "evidence_enabled": True,
                        "timeout_default": 20.0, "dialog": "auto"}
            self.log = Logger(None)
            self.dialog_action = "auto"
            self.last_match = self.last_dialog = self.last_http = None
        def prime(self):
            pass
        def page_alive(self):
            return False

    with tempfile.TemporaryDirectory() as td:
        badflow = os.path.join(td, "bad.json")
        with open(badflow, "w", encoding="utf-8") as fh:
            fh.write('[{"cmd": "goto", "url": "http://x/"},'
                     ' {"cmd": "tap", "label": "X", "bogusflag": 1}]')
        fargs = build_parser().parse_args(["flow", badflow])
        ev_root = os.path.join(td, "evidence")
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            rc = cmd_flow(fargs, FakeFlowSession(ev_root))
        check(rc == 2, "flow preflight rejects invalid step 2 before executing")
        notes_text = ""
        index_data = None
        for root_dir, _dirs, files in os.walk(ev_root):
            if "TEST_NOTES.md" in files:
                with open(os.path.join(root_dir, "TEST_NOTES.md"), encoding="utf-8") as fh:
                    notes_text = fh.read()
            if "index.json" in files:
                with open(os.path.join(root_dir, "index.json"), encoding="utf-8") as fh:
                    index_data = json.load(fh)
        check("FAILED at step 2" in notes_text, "preflight summary says FAILED at step 2")
        check(index_data is not None and index_data["steps"][0].get("error"),
              "failed index entry records the error")

    # Contract: cover compound keys, hash routes and unknown flags in redaction
    check("csvalue" not in redact_text("client_secret=csvalue"),
          "compound client_secret redacted in free text")
    check("acctoken" not in redact_text("access_token=acctoken"),
          "compound access_token redacted in free text")
    check(redact_url("http://x/#/reset?token=abc123&next=/home") ==
          "http://x/#/reset?token=REDACTED&next=/home",
          "hash-route query token redacted, route kept")
    check(redact_url("http://x/?%74oken=abc") == "http://x/?%74oken=REDACTED",
          "percent-encoded key cannot bypass")
    check("signature=REDACTED" in redact_url("http://x/?signature=abc&ok=1"),
          "signature param redacted")
    check(redact_url("http://x/reset/abc123tokenxyz/") == "http://x/reset/REDACTED/",
          "reset-path token segment redacted")
    check("hunter2" not in " ".join(redact_argv(["text", "--bogusflag", "hunter2"])),
          "unknown flag value redacted in flow argv")
    check(redact_argv(["http", "http://x/", "--fo", "password=hunter2"])[-1] == "REDACTED",
          "abbreviated --fo (form) value redacted on http")

    # Semantic validation (flow preflight layer)
    def _sem_invalid(argv_list):
        try:
            validate_step_semantics(build_parser().parse_args(argv_list),
                                    {"base_url": None})
            return False
        except WebtapError:
            return True
    check(_sem_invalid(["http", "http://x/", "--data", "a=1", "--form", "b=2"]),
          "http data+form rejected semantically")
    check(_sem_invalid(["http", "relative/path"]),
          "relative http URL without base_url rejected semantically")
    check(_sem_invalid(["key", "not a key"]), "unknown key name rejected semantically")
    check(_sem_invalid(["find"]), "selector-less find rejected semantically")
    check(_sem_invalid(["version"]), "version is not a flow step")
    check(not _sem_invalid(["find", "Save"]), "valid find passes semantic validation")

    # cmd_http: expect-body gate, save-body ordering, TypeError fallback
    class FallbackAPI:
        def __init__(self):
            self.calls = 0
        def fetch(self, url, **kwargs):
            self.calls += 1
            if self.calls == 1:
                raise TypeError("fetch() got an unexpected keyword argument 'max_redirects'")
            return FakeResp(200, b"ok")

    with tempfile.TemporaryDirectory() as td, \
            contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        fs = FakeHTTPSession(FakeResp(200, b"hello"))
        hargs = build_parser().parse_args(["http", "http://x/", "--expect-body", "zzz"])
        check(cmd_http(hargs, fs) == 1, "http expect-body mismatch exits 1")
        save_path = os.path.join(td, "body.out")
        fs = FakeHTTPSession(FakeResp(200, b"payload"))
        hargs = build_parser().parse_args(
            ["http", "http://x/", "--save-body", save_path, "--expect-status", "200"])
        check(cmd_http(hargs, fs) == 0
              and open(save_path, "rb").read() == b"payload",
              "http save-body writes bytes after expectations pass")
        fs = FakeHTTPSession(FakeResp(200, b"ok"))
        fs.api = FallbackAPI()
        hargs = build_parser().parse_args(["http", "http://x/"])
        check(cmd_http(hargs, fs) == 0 and fs.api.calls == 2,
              "http max_redirects TypeError falls back once")
        fs = FakeHTTPSession(FakeResp(418, b"teapot"))
        hargs = build_parser().parse_args(["http", "http://x/teapot", "--json"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = cmd_http(hargs, fs)
        check(rc == 0 and json.loads(out.getvalue())["status"] == 418,
              "http --json emits the record")

    # prime failure surfaces from url/title instead of a false PASS
    class FakePrimeSession:
        cfg = {"base_url": None, "timeout_default": 20.0}
        _prime_error = "net::ERR_CONNECTION_REFUSED"
        _primed = False
        def last_url(self):
            return "http://dead.invalid/"
        def prime(self):
            self._prime_error = "net::ERR_CONNECTION_REFUSED"
    try:
        cmd_url(build_parser().parse_args(["url"]), FakePrimeSession())
        check(False, "url surfaces prime failure")
    except WebtapError:
        check(True, "url surfaces prime failure as exit-2 class error")

    # dump-labels negative limit is a usage error, not a slice
    try:
        cmd_dump_labels(build_parser().parse_args(["dump-labels", "--limit", "-1"]),
                        object())
        check(False, "dump-labels negative limit rejected")
    except WebtapError:
        check(True, "dump-labels negative limit rejected")

    # Contract: cover compound keys, spaced equals and reset routes in redaction
    check("csvalue" not in redact_text("auth_token=csvalue"),
          "auth_token redacted (round-4 battery)")
    for _shape, _secret in (("token = hunter2spaced", "hunter2spaced"),
                            ("otp: 987654", "987654"), ("pin: 1234", "1234"),
                            ("secret_key=shhsecret", "shhsecret"),
                            ('{"secret_key": "shhsecret"}', "shhsecret"),
                            ("authToken=shhsecret", "shhsecret"),
                            ("pin code 654321", "654321"),
                            ("user_password: alpha hunter2multi", "hunter2multi")):
        check(_secret not in redact_text(_shape), f"redact_text covers: {_shape[:30]}")
    check(redact_url("http://x/reset-password/abc123tokenxyz") ==
          "http://x/reset-password/REDACTED", "reset-password path segment redacted")
    check(redact_url("http://x/#/reset/abc123tokenxyz") ==
          "http://x/#/reset/REDACTED", "hash-route reset segment redacted")
    check(_sem_invalid(["find", "[", "--regex"]), "bad regex rejected semantically")
    check(_sem_invalid(["find", "Save", "--nth", "-1"]), "negative nth rejected semantically")
    check(_sem_invalid(["wait", "Save", "--interval", "0"]),
          "zero wait interval rejected semantically (busy-poll guard)")
    check(_sem_invalid(["dump-labels", "--limit", "-1"]), "negative limit rejected semantically")
    check(_sem_invalid(["http", "http://x/", "--max-redirects", "-1"]),
          "negative max-redirects rejected semantically")
    check(_sem_invalid(["goto", ""]), "empty goto URL rejected semantically")
    check(_sem_invalid(["tap", "Save", "--expect", "[", "--expect-regex"]),
          "bad expect-regex rejected semantically")
    check(_sem_invalid(["tap", "Save", "--retry", "0"]), "retry 0 rejected semantically")
    check(_sem_invalid(["tap", "Save", "--retry-delay", "-1"]),
          "negative retry-delay rejected semantically")
    check(_sem_invalid(["tap", "Save", "--expect-timeout", "-1"]),
          "negative expect-timeout rejected semantically")
    check(_sem_invalid(["scroll", "up", "--pixels", "-5"]), "negative pixels rejected semantically")
    check(_sem_invalid(["text", "hi", "--into", ""]), "empty --into rejected semantically")
    check(_sem_invalid(["tap", "--", "--xy", "10", "20"]),
          "dash-leading tap label rejected semantically")
    check("cookie=REDACTED" in redact_url("http://x/?cookie=abc123&page=1"),
          "cookie query pair redacted")
    check(redact_args({"cookie": "abc123"})["cookie"] == "REDACTED",
          "cookie args value redacted")
    check("hunter2rawvalue" not in redact_text("Set-Cookie: hunter2rawvalue; Path=/"),
          "Set-Cookie header line redacted")
    try:
        parse_http_headers(["hunter2badheader"])
        check(False, "bad header rejected")
    except WebtapError as _exc:
        check("hunter2badheader" not in str(_exc), "bad-header reason carries no value")

    # Verbose ranking: exact > substring > other > unnamed (never promoted)
    class _FakeVerbosePage:
        def evaluate(self, _js, _limit):
            return [
                {"role": "button", "name": "", "tag": "button", "bounds": [0, 0, 5, 5]},
                {"role": "button", "name": "Save changes", "tag": "button", "bounds": [0, 0, 5, 5]},
                {"role": "button", "name": "Save", "tag": "button", "bounds": [0, 0, 5, 5]},
                {"role": "generic", "name": "", "tag": "body", "bounds": [0, 0, 5, 5]},
            ]

    class _FakeVerboseSession:
        cfg = {"verbose": True}
        page = _FakeVerbosePage()
    _vbuf = io.StringIO()
    with contextlib.redirect_stderr(_vbuf):
        _verbose_candidates(_FakeVerboseSession(), label="Save", limit=20)
    _vout = _vbuf.getvalue()
    check(_vout.index("name='Save'") < _vout.index("Save changes") < _vout.index("name=''"),
          "verbose ranking: exact, substring, then unnamed")

    # Invariant: every parser flag belongs in LONG_FLAGS or its value is
    # redacted as if secret (--limit regression).
    _opts = set()
    _stack = [build_parser()]
    while _stack:
        _p = _stack.pop()
        for _a in _p._actions:
            _opts.update(o[2:] for o in _a.option_strings if o.startswith("--"))
            if isinstance(_a, argparse._SubParsersAction):
                _stack.extend(_a.choices.values())
    check(_opts - {"help"} <= set(LONG_FLAGS), "LONG_FLAGS covers every parser flag (webtap)")
    check(redact_argv(["dump-labels", "--limit", "5"]) == ["dump-labels", "--limit", "5"],
          "--limit value not redacted (webtap)")

    # Contract: cover nested-URL redaction and trailing-word secrets
    # single-JSON http envelope, standalone validation
    check("S3CR3TVAL" not in redact_url("http://x/?redirect=http://y/?token=S3CR3TVAL"),
          "nested redirect URL token redacted")
    check("S3CR3TVAL" not in redact_url("http://x/?api+key=S3CR3TVAL"),
          "plus-joined api key redacted")
    check(redact_url("http://x/reset/123456") == "http://x/reset/REDACTED",
          "short reset code redacted")
    check("S3CR3TVAL" not in redact_text("token: alpha S3CR3TVAL"),
          "trailing word of multi-word secret redacted (webtap)")
    _orig_resolve = globals()["resolve"]
    try:
        globals()["resolve"] = lambda *a, **k: (_ for _ in ()).throw(
            RuntimeError("transient boom"))
        _wsel = Selector(selector_namespace(label="X"))
        check(wait_hidden(None, _wsel, 0.3, 0.05) is False,
              "wait-gone does not go green on transient poll errors (webtap)")
        check(wait_visible(None, _wsel, 0.3, 0.05) is False,
              "wait times out (not green) on transient poll errors (webtap)")
    finally:
        globals()["resolve"] = _orig_resolve

    # wait_hidden must not go green when every visibility probe raises
    # (unknown state, not "gone"); describe_match fields degrade
    # independently and surface failures only under verbose.

    class _RaisingLoc:
        def is_visible(self):
            raise RuntimeError("page tearing down")

    _orig_poll = globals()["poll_resolve"]
    try:
        globals()["poll_resolve"] = lambda *a, **k: ([_RaisingLoc()], False)
        check(wait_hidden(None, _wsel, 0.25, 0.05) is False,
              "wait-gone stays red when visibility probes raise")
    finally:
        globals()["poll_resolve"] = _orig_poll

    class _PartialLoc:
        def evaluate(self, js):
            if "explicit" in js:  # ROLE_JS only
                raise RuntimeError("role probe down")
            return "btn" if "tagName" in js else "Save"

        def bounding_box(self):
            return {"x": 1, "y": 2, "width": 3, "height": 4}

    _perr = io.StringIO()
    with contextlib.redirect_stderr(_perr):
        _pinfo = describe_match(_PartialLoc(), verbose=True)
    check(_pinfo["name"] == "Save" and _pinfo["tag"] == "btn"
          and _pinfo["bounds"] == [1, 2, 3, 4] and _pinfo["role"] == "",
          "describe_match fields degrade independently")
    check("describe-match role failed" in _perr.getvalue(),
          "describe_match verbose surfaces field failure")
    with contextlib.redirect_stderr(io.StringIO()):
        _pinfo2 = describe_match(_PartialLoc())
    check(_pinfo2 == _pinfo, "describe_match silent by default (same info)")

    class _FakeLoc:
        def evaluate(self, _js):
            raise RuntimeError("no name available")

    check(Selector(selector_namespace(label="Email", exact=True))
          .filter_locators([_FakeLoc()]) != [],
          "filter keeps candidate whose name cannot be read")
    with tempfile.TemporaryDirectory() as td, \
            contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        _fs = FakeHTTPSession(FakeResp(200, b"ok"))
        _ha = build_parser().parse_args(
            ["http", "http://x/", "--json", "--expect-status", "419"])
        _out = io.StringIO()
        with contextlib.redirect_stdout(_out):
            _hrc = run_command(_ha, _fs, evidence=False)
        try:
            json.loads(_out.getvalue())
            _single = True
        except ValueError:
            _single = False
        check(_hrc == 1 and _single,
              "http --json failure emits exactly one JSON document")
        _sargs = build_parser().parse_args(["scroll", "up", "--pixels", "-1"])
        check(run_command(_sargs, FakeRunSession(), evidence=False) == 2,
              "standalone negative --pixels is a usage error (webtap)")

    # Contract: cover punctuation keys, upload, assert, swipe and doctor
    # right-click, latest-flow pointer
    check(normalize_key("/") == "/", "punctuation key / accepted")
    check(normalize_key("Control+,") == "Control+,", "punctuation chord accepted")
    for _argv, _want in ((["upload", "--into", "Import", "a.csv"], "upload"),
                         (["assert", "X", "--count", "1"], "assert"),
                         (["swipe", "down"], "swipe"),
                         (["doctor"], "doctor"),
                         (["tap", "X", "--button", "right"], "tap")):
        check(build_parser().parse_args(_argv).cmd == _want, f"parser {_want}")
    check(step_argv({"cmd": "upload", "label": "Import", "files": ["a.csv", "b.csv"]})
          == ["upload", "--into", "Import", "a.csv", "b.csv"], "flow upload argv")
    check(step_argv({"cmd": "assert", "label": "X", "count": 2})
          == ["assert", "X", "--count", "2"], "flow assert argv")
    check(step_argv({"cmd": "swipe", "direction": "down", "distance": 400})
          == ["swipe", "down", "--distance", "400"], "flow swipe argv")
    check(_sem_invalid(["assert", "X"]), "assert without a mode rejected")
    check(_sem_invalid(["assert", "X", "--attr", "href"]), "--attr without --equals rejected")
    check(_sem_invalid(["assert", "X", "--count", "-1"]), "negative --count rejected")
    check(_sem_invalid(["upload", "a.csv"]), "upload without selector rejected")
    check(_sem_invalid(["upload", "--into", "F", "/nonexistent-xyz.csv"]),
          "upload missing file rejected in preflight")
    check(_sem_invalid(["swipe", "sideways"]), "bad swipe direction rejected")
    check(_sem_invalid(["doctor"]), "doctor is not a flow step")
    check(gesture_points(1080, 2400, "up", 500)[1]
          - gesture_points(1080, 2400, "up", 500)[3] == 500, "swipe geometry")
    with tempfile.TemporaryDirectory() as td:
        _root = os.path.join(td, "flow-x")
        os.makedirs(_root)
        _point_latest(_root)
        check(os.path.islink(os.path.join(td, "latest-flow"))
              and os.readlink(os.path.join(td, "latest-flow")) == "flow-x",
              "latest-flow symlink points at the run")
        import stat as _stat2
        _priv_path = os.path.join(td, "flow-x", "receipt.json")
        with _private_open(_priv_path) as _fh:
            _fh.write("{}")
        check(_stat2.S_IMODE(os.stat(_priv_path).st_mode) & 0o077 == 0,
              "receipt writer is owner-only (0600)")
    _dl, _dok = _doctor_report({"browser": "chromium"}, launch=False,
                               _version_fn=lambda: None, _launch_fn=lambda b: (None, "x"))
    check(_dok is False and any("playwright: MISSING" in l for l in _dl),
          "doctor reports missing playwright as not-ok")
    _dl, _dok = _doctor_report({"browser": "chromium"},
                               _version_fn=lambda: "1.64.0",
                               _launch_fn=lambda b: ("/bin/true", "1.64.0"))
    check(_dok is True and any("browser launch: ok" in l for l in _dl)
          and any("(present)" in l for l in _dl), "doctor healthy launch is ok")
    _dl, _dok = _doctor_report({"browser": "chromium"},
                               _version_fn=lambda: "1.64.0",
                               _launch_fn=lambda b: (_ for _ in ()).throw(RuntimeError("boom")))
    check(_dok is False and any("browser launch: FAILED (boom)" in l for l in _dl),
          "doctor launch failure is not-ok")
    _dl, _dok = _doctor_report({"browser": "chromium"},
                               _version_fn=lambda: "1.64.0",
                               _launch_fn=lambda b: ("/nonexistent/chromium", "1.64.0"))
    check(_dok is False and any("browser binary:" in l and "MISSING" in l for l in _dl),
          "doctor missing browser binary is not-ok")
    _dl, _dok = _doctor_report({"browser": "chromium"}, launch=False,
                               _version_fn=lambda: "1.64.0",
                               _launch_fn=lambda b: (_ for _ in ()).throw(RuntimeError("unused")))
    check(_dok is True and not any("browser launch:" in l for l in _dl),
          "doctor launch=False skips launch and stays ok")

    # Fake-session verb coverage: clear/key/screen/console/network bodies.
    class _CovKB:
        def __init__(self):
            self.presses = []

        def press(self, key):
            self.presses.append(key)

    class _CovPage:
        viewport_size = {"width": 390, "height": 844}

        def __init__(self):
            self.keyboard = _CovKB()

        def evaluate(self, js, *a):
            return 2 if "devicePixelRatio" in str(js) else True

    class _CovLoc:
        def __init__(self):
            self.filled = []

        def fill(self, value):
            self.filled.append(value)

        def evaluate(self, js):
            return "textbox" if "type" in str(js) else "Sample"

        def bounding_box(self):
            return None

    class _CovSession:
        def __init__(self, td):
            self.cfg = {"browser": "chromium", "verbose": False}
            self.page = _CovPage()
            self.log = Logger(None)
            self.state_dirty = False
            self.last_match = None
            self._td = td

        def log_path(self, name):
            return os.path.join(self._td, name)

    with tempfile.TemporaryDirectory() as _covtd:
        _covs = _CovSession(_covtd)
        _orig_resolve2 = globals()["resolve"]
        try:
            _cloc = _CovLoc()
            globals()["resolve"] = lambda *a, **k: [_cloc]
            with contextlib.redirect_stdout(io.StringIO()):
                _crc = cmd_clear(build_parser().parse_args(["clear", "--into", "Name"]), _covs)
            check(_crc == 0 and _cloc.filled == [""] and _covs.state_dirty,
                  "cmd_clear --into fills empty and marks state")
            with contextlib.redirect_stdout(io.StringIO()):
                _krc = cmd_key(build_parser().parse_args(["key", "Enter"]), _covs)
            check(_krc == 0 and _covs.page.keyboard.presses[-1] == "Enter",
                  "cmd_key presses normalized key")
            _before = len(_covs.page.keyboard.presses)
            try:
                cmd_key(build_parser().parse_args(["key", "not a key"]), _covs)
                check(False, "cmd_key bad key raises")
            except WebtapError:
                check(len(_covs.page.keyboard.presses) == _before,
                      "cmd_key bad key presses nothing")
            _sout = io.StringIO()
            with contextlib.redirect_stdout(_sout):
                _src4 = cmd_screen(build_parser().parse_args(["screen"]), _covs)
            check(_src4 == 0 and "viewport 390x844" in _sout.getvalue()
                  and "dpr=2" in _sout.getvalue(), "cmd_screen prints viewport+dpr")
            append_jsonl(os.path.join(_covtd, "console.log"),
                         {"ts": time.time(), "level": "log", "text": "token=abc123 done"})
            _cout = io.StringIO()
            with contextlib.redirect_stdout(_cout):
                _ccrc = cmd_console(build_parser().parse_args(["console"]), _covs)
            check(_ccrc == 0 and "abc123" not in _cout.getvalue()
                  and "REDACTED" in _cout.getvalue(), "cmd_console redacts logged secrets")
            _cout2 = io.StringIO()
            with contextlib.redirect_stdout(_cout2):
                _ccrc2 = cmd_console(build_parser().parse_args(["console", "--lines", "0"]),
                                     _covs)
            check(_ccrc2 == 0 and "no console messages" in _cout2.getvalue(),
                  "cmd_console --lines 0 prints none")
            append_jsonl(os.path.join(_covtd, "network.log"),
                         {"ts": time.time(), "method": "GET", "url": "http://x/api/users",
                          "status": 200, "ms": 5})
            _nout = io.StringIO()
            with contextlib.redirect_stdout(_nout):
                _nrc = cmd_network(build_parser().parse_args(
                    ["network", "--filter", "api/"]), _covs)
            check(_nrc == 0 and "/api/users" in _nout.getvalue(),
                  "cmd_network filter matches url")
        finally:
            globals()["resolve"] = _orig_resolve2

    class _R3Loc:
        def __init__(self):
            self.clicked = None
            self.uploaded = None

        def evaluate(self, _js):
            return "Sample"

        def bounding_box(self):
            return None

        def scroll_into_view_if_needed(self, timeout=None):
            pass

        def click(self, timeout=None, button="left"):
            self.clicked = button

        def inner_text(self, timeout=None):
            return "Hello brave world"

        def get_attribute(self, _name):
            return "x1"

        def set_input_files(self, files):
            self.uploaded = list(files)

    class _R3Session:
        def __init__(self):
            self.cfg = {"base_url": None, "timeout_default": 5.0, "verbose": False}
            self.log = Logger(None)
            self.state_dirty = False
            self.last_match = self.last_dialog = self.last_http = self.last_error = None

        def prime(self):
            pass

    _orig_resolve2 = globals()["resolve"]
    try:
        _loc = _R3Loc()
        globals()["resolve"] = lambda *a, **k: [_loc]
        _rs = _R3Session()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            check(cmd_assert(build_parser().parse_args(
                ["assert", "Sample", "--text-contains", "brave"]), _rs) == 0,
                "assert --text-contains passes")
            check(cmd_assert(build_parser().parse_args(
                ["assert", "Sample", "--text-equals", "Hello brave world"]), _rs) == 0,
                "assert --text-equals passes")
            check(cmd_assert(build_parser().parse_args(
                ["assert", "Sample", "--count", "2"]), _rs) == 1,
                "assert --count mismatch exits 1")
            check(cmd_assert(build_parser().parse_args(
                ["assert", "Sample", "--attr", "data-x", "--equals", "x1"]), _rs) == 0,
                "assert --attr passes")
            check(cmd_upload(build_parser().parse_args(
                ["upload", "--into", "Sample", "a.csv"]), _rs) == 0
                and _loc.uploaded == ["a.csv"], "upload sets files on the input")
            check(cmd_tap(build_parser().parse_args(
                ["tap", "Sample", "--button", "right"]), _rs) == 0
                and _loc.clicked == "right", "tap --button right clicks right")
    finally:
        globals()["resolve"] = _orig_resolve2

    class _R3CDP:
        def __init__(self):
            self.events = []

        def send(self, method, params):
            self.events.append((method, params["type"]))

        def detach(self):
            pass

    class _R3Page:
        viewport_size = {"width": 800, "height": 1200}

        def __init__(self, cdp):
            self._cdp = cdp
            self.context = self

        def new_cdp_session(self, _page):
            return self._cdp

    class _R3SwipeSession:
        def __init__(self, cdp):
            self.page = _R3Page(cdp)
            self.log = Logger(None)
            self.state_dirty = False
            self.last_match = self.last_dialog = self.last_http = self.last_error = None

    _cdp = _R3CDP()
    with contextlib.redirect_stdout(io.StringIO()):
        _swrc = cmd_swipe(build_parser().parse_args(
            ["swipe", "down", "--distance", "400"]), _R3SwipeSession(_cdp))
    check(_swrc == 0 and _cdp.events[0][1] == "touchStart"
          and _cdp.events[-1][1] == "touchEnd",
          "swipe dispatches CDP touchStart..touchEnd")

    # Contract: cover date fills, count-0 asserts and emoji-exact matching
    # replace-by-default, select verb, shot --save-to, viewport/mobile
    check(_date_iso("2026-12-25") == "2026-12-25", "ISO date passes through")
    check(_date_iso("12/25/2026") == "2026-12-25", "US date normalizes to ISO")
    check(_date_iso("13/40/2026") is None and _date_iso("soon") is None,
          "bogus dates rejected")
    check(match_name("💾 Save", "Save", True, False),
          "emoji-prefix exact match (case-insensitive)")
    check(not match_name("💾 Save", "save", True, True),
          "emoji-prefix exact still case-sensitive when asked")
    check(_viewport_type("390x844") == (390, 844), "viewport WxH parses")
    try:
        _viewport_type("390*844")
        check(False, "bad viewport rejected")
    except argparse.ArgumentTypeError:
        check(True, "bad viewport rejected")
    _margs = build_parser().parse_args(["--mobile", "--viewport", "390x844", "goto", "http://x/"])
    _mcfg = apply_cli({}, _margs)
    check(_mcfg.get("mobile") is True and _mcfg.get("viewport") == [390, 844],
          "mobile/viewport CLI plumbing")
    check(step_argv({"cmd": "select", "label": "Type", "values": ["hol"]})
          == ["select", "--into", "Type", "hol"], "flow select argv (label alias)")
    check(_sem_invalid(["select", "hol"]), "select without selector rejected")
    check(_sem_invalid(["shot", "x", "--save-to", ""]), "empty --save-to rejected")

    class _R7Loc:
        def __init__(self):
            self.filled = []
            self.selected = []
            self.type_name = "date"

        def evaluate(self, js):
            if "el.type" in js:
                return self.type_name
            if "tagName" in js:
                return "input"
            return "Sample"

        def bounding_box(self):
            return None

        def click(self, timeout=None):
            pass

        def fill(self, value):
            self.filled.append(value)

        def inner_text(self, timeout=None):
            return "x"

        def select_option(self, value=None, label=None, timeout=None):
            if value is not None and value == "bylabel":
                raise Exception("no such value")
            self.selected.append((value, label))

    _orig_resolve3 = globals()["resolve"]
    try:
        _dloc = _R7Loc()
        globals()["resolve"] = lambda *a, **k: [_dloc]
        _rs7 = _R3Session()
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            check(cmd_text(build_parser().parse_args(
                ["text", "--into", "Holiday date", "12/25/2026"]), _rs7) == 0
                and _dloc.filled == ["2026-12-25"],
                "date --into fills ISO via fill() after click")
            _dloc.type_name = "select"
            _dloc.selected.clear()
            check(cmd_select(build_parser().parse_args(
                ["select", "--into", "Type", "hol"]), _rs7) == 0
                and _dloc.selected == [("hol", None)],
                "select chooses by value")
            check(cmd_select(build_parser().parse_args(
                ["select", "--into", "Type", "bylabel"]), _rs7) == 0
                and _dloc.selected[-1] == (None, "bylabel"),
                "select falls back to label")
        _orig_resolve4 = globals()["resolve"]
        try:
            globals()["resolve"] = lambda *a, **k: (_ for _ in ()).throw(
                SelectionMiss("no node matching x"))
            check(cmd_assert(build_parser().parse_args(
                ["assert", "Maria Santos", "--count", "0"]), _R3Session()) == 0,
                "assert --count 0 passes on zero matches")
        finally:
            globals()["resolve"] = _orig_resolve4
    finally:
        globals()["resolve"] = _orig_resolve3

    class _R7Keyboard:
        def __init__(self):
            self.presses = []
            self.inserted = []

        def press(self, key):
            self.presses.append(key)

        def insert_text(self, value):
            self.inserted.append(value)

    class _R7Page:
        def __init__(self):
            self.keyboard = _R7Keyboard()
            self.url = "about:blank"

        def evaluate(self, js):
            if "activeElement" in js and ".type" in js:
                return ""
            return True

    class _R7TextSession:
        def __init__(self, page):
            self.page = page
            self.cfg = {"timeout_default": 5.0}
            self.log = Logger(None)
            self.state_dirty = False
            self.last_match = self.last_dialog = self.last_http = self.last_error = None

    _pg = _R7Page()
    with contextlib.redirect_stdout(io.StringIO()), \
            contextlib.redirect_stderr(io.StringIO()):
        check(cmd_text(build_parser().parse_args(["text", "600"]),
                       _R7TextSession(_pg)) == 0
              and _pg.keyboard.presses == ["Control+A"]
              and _pg.keyboard.inserted == ["600"],
              "focused text replaces by default (select-all first)")
        _pg.keyboard.presses.clear()
        _pg.keyboard.inserted.clear()
        check(cmd_text(build_parser().parse_args(["text", "--append", "0"]),
                       _R7TextSession(_pg)) == 0
              and _pg.keyboard.presses == [] and _pg.keyboard.inserted == ["0"],
              "focused text --append keeps cursor insert")

    class _R7ShotPage:
        def screenshot(self, path=None, **_k):
            with open(path, "wb") as _fh:
                _fh.write(b"\x89PNG-fake")

    class _R7ShotSession:
        def __init__(self, page):
            self.page = page
            self.log = Logger(None)

    with tempfile.TemporaryDirectory() as td:
        _dest = os.path.join(td, "flat", "shot.png")
        with contextlib.redirect_stdout(io.StringIO()):
            _shrc = cmd_shot(build_parser().parse_args(
                ["shot", os.path.join(td, "step1"), "--save-to", _dest]),
                _R7ShotSession(_R7ShotPage()))
        check(_shrc == 0 and open(_dest, "rb").read() == b"\x89PNG-fake",
              "shot --save-to copies a flat export")
        _sess = _R3Session()
        _sess.page = _R7Page()
        _sess.page.url = "http://x/dashboard"
        _sess.page.goto = lambda url, **k: setattr(_sess.page, "url", "http://x/dashboard")
        _sess.page.wait_for_load_state = lambda *a, **k: None
        _sess.remember_url = lambda url: None
        _err3 = io.StringIO()
        with contextlib.redirect_stderr(_err3):
            navigate(_sess, "http://x/login", 5)
        check("redirected" in _err3.getvalue() and "fresh --state" in _err3.getvalue(),
              "navigate warns on redirect with stale-state hint")
    _old_hint2 = os.environ.get("TAM_PARITY_HINT")
    try:
        os.environ["TAM_PARITY_HINT"] = "yes"
        _herr3 = io.StringIO()
        with contextlib.redirect_stderr(_herr3):
            _parity_hint()
        _on2 = "parity reminder" in _herr3.getvalue()
        os.environ.pop("TAM_PARITY_HINT", None)
        _herr4 = io.StringIO()
        with contextlib.redirect_stderr(_herr4):
            _parity_hint()
        check(_on2 and _herr4.getvalue() == "",
              "parity hint is env-gated (webtap)")
    finally:
        if _old_hint2 is None:
            os.environ.pop("TAM_PARITY_HINT", None)
        else:
            os.environ["TAM_PARITY_HINT"] = _old_hint2
    with tempfile.TemporaryDirectory() as td:
        _sess2 = Session({"state_file": os.path.join(td, ".webtap", "state.json"),
                          "timeout_default": 5.0}, Logger(None))
        _perr = io.StringIO()
        with contextlib.redirect_stderr(_perr):
            _sess2.prime()
        check("no page loaded" in _perr.getvalue() and "flow" in _perr.getvalue(),
              "prime warns with no last URL (stateless-per-command hint)")
    # Contract: persistent serve loop isolates requests and keeps JSON stdout (D249).
    _srv_in = io.StringIO('{"argv": ["version"]}\nnot-json\n{"argv": ["version"]}\n')
    _srv_out = io.StringIO()
    check(serve_loop(_srv_in, _srv_out, build_parser()) == 0, "serve EOF exits 0")
    _srv_lines = [json.loads(x) for x in _srv_out.getvalue().splitlines() if x.strip()]
    check(len(_srv_lines) == 3 and _srv_lines[0]["exit"] == 0
          and "webtap" in _srv_lines[0]["stdout"]
          and _srv_lines[1]["exit"] == 2 and _srv_lines[1]["stderr"]
          and _srv_lines[2]["exit"] == 0,
          "serve loop handles version, bad JSON, bad-JSON keep-alive")
    check(_srv_lines[0] == _srv_lines[2],
          "serve repeated requests isolated")
    # Contract: pooled browser reuses live runtime and relaunches after death (D255/D264).
    class _FakeBrowser:
        def __init__(self, name):
            self.name = name
            self.connected = True
            self.closed = False
        def is_connected(self):
            return self.connected and not self.closed
        def close(self):
            self.closed = True
    class _FakeType:
        def __init__(self, log):
            self.log = log
        def launch(self, headless=True):
            b = _FakeBrowser(f"b{len(self.log)}")
            self.log.append(b)
            return b
    class _FakePW:
        def __init__(self, log):
            self.log = log
            self.chromium = _FakeType(log)
    _launches = []
    _shared = {}
    _pw, _b1 = _pool_browser(_shared, "chromium", False, starter=lambda: _FakePW(_launches))
    _pw2, _b2 = _pool_browser(_shared, "chromium", False, starter=lambda: _FakePW(_launches))
    check(_b1 is _b2 and len(_launches) == 1, "pooled browser reused while connected")
    _b1.connected = False
    _pw3, _b3 = _pool_browser(_shared, "chromium", False, starter=lambda: _FakePW(_launches))
    check(_b1.closed and _b3 is not _b1 and len(_launches) == 2,
          "pooled browser relaunches after death")
    print(f"selftest ok ({checks} checks)")


if __name__ == "__main__":
    sys.exit(main())
