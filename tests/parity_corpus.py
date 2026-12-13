#!/usr/bin/env python3
"""Cross-driver parity corpus for the duplicated redaction/flow blocks.

uitap.py and webtap.py each ship as a single standalone file (the contract
in references/target-bridge.md forbids a shared imported module), so their
redaction helpers and flow step translation are near-copies that have
drifted before (see CHANGELOG 0.6.19+). This corpus loads both drivers by
path and asserts one shared expectation table: security cases must redact
identically in BOTH drivers, and common step_argv translations must match
exactly. Intentional divergences belong in EXPECTED_DIVERGENCE with a
parity-table citation — never as silent test edits.

Run: python3 tests/parity_corpus.py   (stdlib only, no target needed)
Exit: 0 = parity holds, 1 = divergence, 2 = load error.
"""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
checks = 0
failures = []


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


try:
    uitap = load("uitap")
    webtap = load("webtap")
except Exception as exc:  # noqa: BLE001 - top-level load guard reports cleanly
    print(f"ERROR: cannot load drivers: {exc}", file=sys.stderr)
    sys.exit(2)

DRIVERS = (("uitap", uitap), ("webtap", webtap))


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def no_secret(out, *secrets):
    blob = str(out)
    return all(s not in blob for s in secrets)


# --- redact_url: identical expectations in both drivers ---
# Each case: (url, secret_that_must_be_gone, preserved_marker_that_must_remain).
URL_CASES = [
    ("https://x.test/?token=abc123&ok=1", "abc123", "ok=1"),
    ("https://x.test/?csrf=abc123&ok=1", "abc123", "ok=1"),
    # Malformed (bad IPv6): textual fallback must scrub the full list.
    ("http://[::1/bad?csrf=abc123&x=1", "abc123", "x=1"),
    ("http://[::1/bad?xsrf=abc123&x=1", "abc123", "x=1"),
    ("http://[::1/bad?token=abc123&x=1", "abc123", "x=1"),
    ("https://user:hunter2@x.test/p", "hunter2", "user"),
    ("https://x.test/reset-password/secret99", "secret99", "/reset-password/REDACTED"),
    ("https://x.test/#/reset?token=abc123", "abc123", "token=REDACTED"),
    ("https://x.test/path#access_token=abc123", "abc123", "access_token=REDACTED"),
]
for url, secret, preserved in URL_CASES:
    outs = {}
    for name, mod in DRIVERS:
        outs[name] = mod.redact_url(url)
        check(no_secret(outs[name], secret) and preserved in outs[name],
              f"{name}.redact_url hides {secret!r} keeps {preserved!r} in {url!r} -> {outs[name]!r}")
    check(outs["uitap"] == outs["webtap"],
          f"redact_url parity for {url!r}: uitap={outs['uitap']!r} webtap={outs['webtap']!r}")

# Hash routes must survive untouched in both. (Direct redact_url input is
# URL-shaped by contract; bare-label preservation is an argv-level rule
# asserted via redact_argv below.)
for kept in ("https://x.test/#/dashboard?tab=1",):
    for name, mod in DRIVERS:
        check(mod.redact_url(kept) == kept, f"{name}.redact_url preserves {kept!r}")

# --- redact_text: secrets gone in both ---
TEXT_CASES = [
    ("go to https://x.test/?token=abc123 now", ("abc123",)),
    ("Authorization: Bearer abc123", ("abc123",)),
    ('{"password": "hunter2"}', ("hunter2",)),
    ("csrf=abc123 and token = spaced99", ("abc123", "spaced99")),
]
for text, secrets in TEXT_CASES:
    outs = {}
    for name, mod in DRIVERS:
        outs[name] = mod.redact_text(text)
        check(no_secret(outs[name], *secrets),
              f"{name}.redact_text hides secret in {text!r}")
    check(outs["uitap"] == outs["webtap"],
          f"redact_text parity for {text!r}: uitap={outs['uitap']!r} webtap={outs['webtap']!r}")

# --- redact_argv: reset-path and secret values never survive, either driver ---
ARGV_CASES = [
    (["find", "/reset-password/secret99"], ("secret99",)),
    (["find", "#/reset/SECR6abc"], ("SECR6abc",)),
    (["find", "reset/SECR9abc"], ("SECR9abc",)),
    (["tap", "Reset", "/reset-password/secret99"], ("secret99",)),
    (["goto", "/reset-password/secret99?x=1"], ("secret99",)),
    (["tap", "Save?"], ()),  # harmless label: must not crash; parity of output below
    (["text", "--into", "Password", "hunter2"], ("hunter2",)),
    (["wait", "https://x.test/?token=abc123"], ("abc123",)),
]
for argv, secrets in ARGV_CASES:
    outs = {}
    for name, mod in DRIVERS:
        outs[name] = mod.redact_argv(list(argv))
        check(no_secret(outs[name], *secrets),
              f"{name}.redact_argv hides {secrets} in {argv} -> {outs[name]}")
    check(outs["uitap"] == outs["webtap"],
          f"redact_argv parity for {argv}: uitap={outs['uitap']} webtap={outs['webtap']}")

# --- step_argv: common translations must be byte-identical ---
STEP_CASES = [
    {"cmd": "tap", "label": "Save"},
    {"cmd": "tap", "target": "Save"},
    {"cmd": "text", "into": "Name", "value": "Fern"},
    {"cmd": "wait", "label": "Ready", "timeout": 5},
    {"cmd": "find", "label": "Save", "exact": True},
    {"cmd": "tap", "label": "Save", "note": "ignored"},
    {"cmd": "key", "name": "BACK"},
]
for step in STEP_CASES:
    outs = {}
    for name, mod in DRIVERS:
        try:
            outs[name] = mod.step_argv(dict(step))
        except Exception as exc:  # noqa: BLE001 - recorded as divergence below
            outs[name] = f"ERROR {type(exc).__name__}: {exc}"
    check(outs["uitap"] == outs["webtap"],
          f"step_argv parity for {step}: uitap={outs['uitap']} webtap={outs['webtap']}")

# --- EXPECTED_DIVERGENCE: intentional per-driver differences, recorded ---
# Upload positional masking: webtap masks `upload` file values (paths can
# carry names); uitap has no upload verb (parity table,
# references/target-bridge.md). Asserted as documented behavior, not parity.
EXPECTED_DIVERGENCE = {
    "upload-positional-masking": (
        webtap.redact_argv(["upload", "/tmp/secret99.png"]),
        uitap.redact_argv(["upload", "/tmp/secret99.png"]),
    ),
}
check(EXPECTED_DIVERGENCE["upload-positional-masking"][0] == ["upload", "REDACTED"],
      "documented divergence: webtap masks upload positional")
check(EXPECTED_DIVERGENCE["upload-positional-masking"][1] == ["upload", "/tmp/secret99.png"],
      "documented divergence: uitap (no upload verb) passes token through redact_url only")

# --- _private_open: owner-only in both drivers ---
import stat as _stat
import tempfile as _tempfile
for _name, _mod in DRIVERS:
    with _tempfile.TemporaryDirectory() as _td:
        _p = Path(_td) / "receipt.json"
        with _mod._private_open(_p) as _fh:
            _fh.write("{}")
        check(_stat.S_IMODE(_p.stat().st_mode) & 0o077 == 0,
              f"{_name}._private_open writes 0600")

if failures:
    print("parity corpus FAILED:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print(f"parity corpus ok ({checks} checks)")
