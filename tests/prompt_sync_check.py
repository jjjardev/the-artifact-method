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


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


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
]:
    check(rx(pat, text, label) == version, f"{label} == SKILL version ({version})")

# Interview caps.
for label, text in [("scribe-protocol", scribe), ("chat edition", chat)]:
    check("6 rounds" in text and "90" in text, f"{label}: caps 6 rounds / 90 questions present")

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

# SKILL stubs must point at the extracted references.
check("references/scribe-protocol.md" in skill, "SKILL stub loads scribe-protocol.md")
check("references/target-bridge.md" in skill, "SKILL stub loads target-bridge.md")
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
