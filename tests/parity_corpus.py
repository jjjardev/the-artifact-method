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


def _parity_case(label, invoke, *args, secrets=()):
    """Run one case on both drivers, assert secrets absent and outputs equal (D149)."""
    outs = {}
    for name, mod in DRIVERS:
        outs[name] = invoke(mod, *args)
        if secrets:
            check(no_secret(outs[name], *secrets),
                  f"{name}.{label} hides {secrets} in {args!r} -> {outs[name]!r}")
    check(outs["uitap"] == outs["webtap"],
          f"{label} parity for {args!r}: uitap={outs['uitap']!r} webtap={outs['webtap']!r}")


def _step_argv(mod, step):
    try:
        return mod.step_argv(dict(step))
    except Exception as exc:  # noqa: BLE001 - recorded as divergence below
        return f"ERROR {type(exc).__name__}: {exc}"


# Contract: redact_url hides secrets and preserves markers in both drivers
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
    for name, mod in DRIVERS:
        out = mod.redact_url(url)
        check(preserved in out,
              f"{name}.redact_url keeps {preserved!r} in {url!r} -> {out!r}")
    _parity_case("redact_url", lambda mod, u: mod.redact_url(u), url, secrets=(secret,))

# Hash routes must survive untouched in both. (Direct redact_url input is
# URL-shaped by contract; bare-label preservation is an argv-level rule
# asserted via redact_argv below.)
for kept in ("https://x.test/#/dashboard?tab=1",):
    for name, mod in DRIVERS:
        check(mod.redact_url(kept) == kept, f"{name}.redact_url preserves {kept!r}")

# Contract: redact_text removes secrets in both drivers
TEXT_CASES = [
    ("go to https://x.test/?token=abc123 now", ("abc123",)),
    ("Authorization: Bearer abc123", ("abc123",)),
    ('{"password": "hunter2"}', ("hunter2",)),
    ("csrf=abc123 and token = spaced99", ("abc123", "spaced99")),
    ("Location: /reset/Sup3rS3cret9", ("Sup3rS3cret9",)),
    ("Reset link #/reset-password/Sup3rS3cret9", ("Sup3rS3cret9",)),
    ("Link: /forgot/Sup3rS3cret9", ("Sup3rS3cret9",)),
]
for text, secrets in TEXT_CASES:
    _parity_case("redact_text", lambda mod, t: mod.redact_text(t), text, secrets=secrets)

# Contract: redact_argv scrubs reset paths and secret values in both drivers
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
    _parity_case("redact_argv", lambda mod, a: mod.redact_argv(list(a)), argv, secrets=secrets)

# Contract: step_argv produces byte-identical translations in both drivers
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
    _parity_case("step_argv", _step_argv, step)

# Contract: EXPECTED_DIVERGENCE records intentional per-driver differences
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

# Contract: both drivers emit the flow-index keys ac-runner validates (D212).
import json as _json
import tempfile as _tempfile
for _name, _mod in DRIVERS:
    with _tempfile.TemporaryDirectory() as _td:
        if _name == "uitap":
            _mod.write_flow_summary(_td, [], 0, 0.0, "f.json", None)
        else:
            _mod.write_flow_summary(_td, [], 0, 0.0, "f.json")
        _payload = _json.loads((Path(_td) / "index.json").read_text(encoding="utf-8"))
        check(all(k in _payload for k in ("passed", "failed", "steps_total", "steps")),
              f"{_name}.write_flow_summary emits the ac-runner index schema keys")

# Contract: _private_open enforces 0600 in both drivers
import stat as _stat
for _name, _mod in DRIVERS:
    with _tempfile.TemporaryDirectory() as _td:
        _p = Path(_td) / "receipt.json"
        with _mod._private_open(_p) as _fh:
            _fh.write("{}")
        check(_stat.S_IMODE(_p.stat().st_mode) & 0o077 == 0,
              f"{_name}._private_open writes 0600")


# Contract: serve_response JSON envelopes match across drivers (D270).
for _case in ((0, "ok token=abc123", ""), (2, "", "bad token=abc123")):
    _parity_case("serve_response", lambda mod, rc, out, err: mod.serve_response(rc, out, err),
                 *(_case[0], _case[1], _case[2]), secrets=("abc123",))

# Contract: local flow-index key constants equal ac-runner schema (D270).
_ac_spec = importlib.util.spec_from_file_location("ac_runner", ROOT / "scripts" / "ac-runner.py")
_ac = importlib.util.module_from_spec(_ac_spec)
_ac_spec.loader.exec_module(_ac)
for _name, _mod in DRIVERS:
    check(getattr(_mod, "FLOW_INDEX_KEYS", None) == _ac.FLOW_INDEX_REQUIRED,
          f"{_name}.FLOW_INDEX_KEYS equals ac-runner FLOW_INDEX_REQUIRED")

# Contract: clear --into/--in parser divergence documented; redaction identical (D270/D276).
import contextlib as _ctx
import io as _io
def _parses(mod, argv):
    try:
        with _ctx.redirect_stderr(_io.StringIO()):
            mod.build_parser().parse_args(argv)
        return True
    except SystemExit:
        return False
check(_parses(webtap, ["clear", "--into", "Field"]) and _parses(webtap, ["clear", "--in", "Field"]),
      "webtap clear accepts --into and --in")
check(not _parses(uitap, ["clear", "--into", "Field"]) and not _parses(uitap, ["clear", "--in", "Field"]),
      "uitap clear rejects --into and --in")
check(uitap.redact_argv(["clear", "--into", "Field"]) == webtap.redact_argv(["clear", "--into", "Field"]) == ["clear", "--into", "Field"]
      and uitap.redact_argv(["clear", "--in", "Field"]) == webtap.redact_argv(["clear", "--in", "Field"]) == ["clear", "--in", "Field"],
      "clear redact_argv arrays identical across drivers")

if failures:
    print("parity corpus FAILED:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print(f"parity corpus ok ({checks} checks)")
