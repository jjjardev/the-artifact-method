#!/usr/bin/env python3
"""Assert the chat edition and the file-based protocol stay in sync.

The no-install chat prompt (assets/stage-0-1-chat.prompt.md) is a second,
paraphrased copy of the Stage 0/1 protocol in references/scribe-protocol.md
plus references/question-taxonomy.md and references/spec-template.md. This
check pins the shared constants between the copies (skill version, round/
question caps, concern weights, decision entry format, waiver form, meter
formula, spec section order) so a bump or edit in one copy cannot silently
drift from the other. Stdlib only; run from anywhere:

    python3 tests/prompt_sync_check.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
checks = 0
failures = []


if "-h" in sys.argv[1:] or "--help" in sys.argv[1:]:
    print("usage: prompt_sync_check.py  (no arguments; run from anywhere)")
    sys.exit(0)
if sys.argv[1:]:
    print(f"ERROR: unexpected argument(s): {' '.join(sys.argv[1:])}", file=sys.stderr)
    sys.exit(2)


def read(rel):
    try:
        return (ROOT / rel).read_text(encoding="utf-8-sig")
    except OSError as exc:
        print(f"ERROR: cannot read {rel}: {exc}", file=sys.stderr)
        sys.exit(2)


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def rx(pattern, text, label):
    m = re.search(pattern, text)
    check(m is not None, f"{label}: pattern not found: {pattern}")
    return m.group(1) if m else None


skill = read("SKILL.md")
scribe = read("references/scribe-protocol.md")
chat = read("assets/stage-0-1-chat.prompt.md")
taxonomy = read("references/question-taxonomy.md")
template = read("references/spec-template.md")

# Skill version must agree everywhere it is stamped.
version = rx(r"(?m)^\s+version:\s*(\d+\.\d+\.\d+)\s*$", skill, "SKILL frontmatter version")
for label, pat, text in [
    ("scribe-protocol draft header", r"skill version (\d+\.\d+\.\d+)", scribe),
    ("chat edition draft header", r"skill version (\d+\.\d+\.\d+)", chat),
    ("spec-template version row", r"\| Skill version \| (\d+\.\d+\.\d+) \|", template),
    ("example spec version row", r"\| Skill version \| (\d+\.\d+\.\d+) \|",
     read("examples/minimal-spec/spec.md")),
    ("example decisions version line", r"(?m)^Skill version: (\d+\.\d+\.\d+)$",
     read("examples/minimal-spec/decisions.md")),
    ("brand logo-spec version row", r"\| Skill version \| (\d+\.\d+\.\d+) \|",
     read("brand/logo-spec/spec.md")),
    ("brand logo-spec decisions version", r"(?m)^Skill version: (\d+\.\d+\.\d+)$",
     read("brand/logo-spec/decisions.md")),
    ("worked-reference spec version row", r"\| Skill version \| (\d+\.\d+\.\d+) \|",
     read("examples/worked-reference/spec/spec.md")),
    ("worked-reference decisions version", r"(?m)^Skill version: (\d+\.\d+\.\d+)$",
     read("examples/worked-reference/spec/decisions.md")),
]:
    check(rx(pat, text, label) == version, f"{label} == SKILL version ({version})")

# Interview caps.
for label, text in [("scribe-protocol", scribe), ("chat edition", chat)]:
    check(re.search(r"6 rounds[^\n]{0,40}90", text) is not None,
          f"{label}: caps 6 rounds / 90 questions present (same clause)")

# Concern weights: chat table numbers must equal the taxonomy numbers
# (group names are paraphrased in the chat copy; the weights are the meter).
def weights(text):
    return [float(w) for w in re.findall(r"(?m)^\|\s*\d+\s*\|[^|]+\|\s*([0-9.]+)\s*\|", text)]

check(weights(chat) == weights(taxonomy) and len(weights(chat)) == 10,
      "chat concern weights == taxonomy weights (10 groups)")

# Decision entry format and waiver form, verbatim in both copies.
entry = "- D<nn> [STATUS] decision text — source: Q<n>, round <r>"
check(entry in scribe and entry in chat, "decision entry format identical in both copies")
waiver = "Freeze waiver for D<a>, D<b>"
check(waiver in scribe and waiver in chat, "freeze waiver form identical in both copies")

# Meter formula phrase in both copies.
check("sum of resolved area weights" in scribe and "sum of resolved area weights" in chat,
      "meter formula present in both copies")

# Spec section order: template headings 0..10, chat drafting list in order.
check([int(n) for n in re.findall(r"(?m)^## (\d+)\.", template)] == list(range(11)),
      "spec-template sections are 0..10 in order")
pos = [chat.find(f"Section {n}:") for n in range(11)]
check(all(p >= 0 for p in pos) and pos == sorted(pos),
      "chat drafting list covers Sections 0..10 in order")

# SKILL stubs must point at the extracted references (the MUST READ forms
# below subsume the bare-path checks).
check("MUST READ `references/scribe-protocol.md`" in skill, "scribe stub is a MUST-load")
check("MUST READ `references/target-bridge.md`" in skill, "target stub is a MUST-load")

# The freeze imperative lives in the protocol now, not only in a list.
check("Before declaring FROZEN, run" in scribe and "verify-spec-outputs.sh" in scribe,
      "freeze requires a verifier PASS (scribe-protocol)")

# AGENTS.template couplings: the copied template is what target-project
# sessions actually read, so its safety/load lines are pinned here too.
agents = read("assets/AGENTS.template.md")
check('Never commit `"dialog": "accept"`' in agents,
      "AGENTS.template pins dialog-accept rule")
check("Freeze the contract before Stage 2" in agents,
      "AGENTS.template pins freeze-before-Stage-2")
check("<SKILL_DIR>/references/scribe-protocol.md" in agents,
      "AGENTS.template loads scribe-protocol by SKILL_DIR")
check("<SKILL_DIR>/references/target-bridge.md" in agents,
      "AGENTS.template loads target-bridge by SKILL_DIR")

# Method/README stamps + selftest counts (T-01/RH-09): previously manual
# grep at release time; now pinned here so a bump or count drift fails CI.
method = read("The_Artifact_Method.md")
readme = read("README.md")
_vparts = version.split(".")
_ref_expected = f"1.{int(_vparts[1]) + 1}.{_vparts[2]}"
check(rx(r"(?m)^\*\*Version:\*\* (\d+\.\d+\.\d+)$", method, "Method version")
      == _ref_expected, f"Method version == {_ref_expected}")
check(rx(r"skill (\d+\.\d+\.\d+) \(uitap\.py", method, "Method tooling skill")
      == version, "Method tooling skill == SKILL version")
check(f"through `v{version}`" in method, "Method ledger releases range ends at skill version")
check(f"v0.6.0`\u2013`v{version}`" in method or f"v0.6.0`-`v{version}`" in method,
      "Method ledger tags range ends at skill version")
check(f"(v{_ref_expected})" in readme, "README reference version matches Method")
check(f"through v{version}" in readme, "README self-hosted range ends at skill version")
for _drv in ("uitap", "webtap"):
    _dv = rx(rf'(?m)^{"VERSION"} = "(\d+\.\d+\.\d+)"$',
             read(f"scripts/{_drv}.py"), f"{_drv} VERSION")
    check(f"{_drv}.py {_dv}" in method, f"Method mirrors {_drv} {_dv}")
import subprocess as _sp
_counts = []
for _drv in ("uitap", "webtap", "gate-check", "spec-diff"):
    _out = _sp.run([sys.executable, str(ROOT / "scripts" / f"{_drv}.py"), "selftest"],
                   capture_output=True, text=True, check=False, timeout=120)
    _m = re.search(r"\((\d+) checks\)", _out.stdout)
    _counts.append(_m.group(1) if _m else "?")
    check(_out.returncode == 0 and _m is not None, f"{_drv} selftest runs for count pin")
check(", ".join(_counts) + " respectively" in method,
      f"Method ledger selftest counts == live ({', '.join(_counts)})")
# The same count strings printed for humans must not drift in README,
# quickstart, or CONTRIBUTING (previously unguarded copies).
for _doc_name, _doc_text in (("README", readme), ("docs/quickstart.md", read("docs/quickstart.md"))):
    check(f"selftest ok ({_counts[1]} checks)" in _doc_text
          and f"selftest ok ({_counts[0]} checks)" in _doc_text,
          f"{_doc_name} driver count lines == live")
_contrib = read("CONTRIBUTING.md")
check(all(f"({c} checks)" in _contrib for c in _counts)
      and "ac-runner.py selftest" in _contrib,
      "CONTRIBUTING sweep counts present (drivers + ac-runner)")
check("ac-runner 11 checks" in method and "parity corpus 76 checks" in method,
      "Method ledger lists ac-runner + parity counts")
# ATTESTED_FILES in make_release.py: every path exists (the comment there
# promises this assert) and ac-runner.py is attested.
_mr = read("scripts/make_release.py")
_att_block = re.search(r"ATTESTED_FILES = \((.*?)\)\n", _mr, re.DOTALL)
_attested = re.findall(r'"([^"]+)"', _att_block.group(1)) if _att_block else []
check(bool(_attested) and all((ROOT / f).is_file() for f in _attested),
      "make_release ATTESTED_FILES all exist")
check("scripts/ac-runner.py" in _attested, "ac-runner.py is attested")

# CHANGELOG: every version heading carries a compare/release link def, and
# no def exists without a heading (bump-version.py maintains both).
_changelog = read("CHANGELOG.md")
_headings = set(re.findall(r"(?m)^## \[(\d+\.\d+\.\d+)\]", _changelog))
_defs = set(re.findall(r"(?m)^\[(\d+\.\d+\.\d+)\]: ", _changelog))
check(_headings == _defs and bool(_headings),
      "CHANGELOG headings == link defs (compare links maintained)")

# Extracted files must still carry their load-bearing sections.
check("### Freeze Gate" in scribe, "scribe-protocol keeps the Freeze Gate section")
check("Verb / flag" in read("references/target-bridge.md"),
      "target-bridge keeps the parity table")

if failures:
    print("prompt sync FAILED:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print(f"prompt sync ok ({checks} checks)")
