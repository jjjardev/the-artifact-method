#!/usr/bin/env bash
set -euo pipefail

# Verify TAM Stage 0/1 outputs against the merged Stage 0/1 spec's
# sections 2.1-2.3 (see SKILL.md "Stages 0/1" for the authoring rules).
# Usage: scripts/verify-spec-outputs.sh [spec-dir]
#   spec-dir defaults to ./spec. Exits non-zero on any structural violation.

case "${1:-}" in
  -h|--help)
    [ "$#" -le 1 ] || { echo "usage: verify-spec-outputs.sh [spec-dir]" >&2; exit 2; }
    echo "usage: verify-spec-outputs.sh [spec-dir]"
    echo "Checks spec/decisions.md, spec/spec.md and spec/open-questions.md"
    echo "against the merged Stage 0/1 spec (sections 2.1-2.3; see SKILL.md)."
    echo "spec-dir defaults to ./spec. Exit 0 = PASS, 1 = FAIL, 2 = usage error."
    exit 0
    ;;
  -*)
    echo "usage: verify-spec-outputs.sh [spec-dir]" >&2
    exit 2
    ;;
esac
[ "$#" -le 1 ] || { echo "usage: verify-spec-outputs.sh [spec-dir]" >&2; exit 2; }

dir="${1:-spec}"
python3 - "$dir" <<'PY'
import re
import sys
from pathlib import Path

d = Path(sys.argv[1])
errors = []
warnings = []

dec_p = d / "decisions.md"
spec_p = d / "spec.md"
oq_p = d / "open-questions.md"

def read(path):
    # Always UTF-8: the spec uses em dashes and arrows, and the locale may be C.
    # Unreadable/undecodable inputs degrade to "missing" (a FAIL line),
    # never a traceback.
    try:
        return path.read_text(encoding="utf-8") if path.exists() else None
    except (OSError, UnicodeDecodeError):
        return None


dec_text = read(dec_p)
spec_text = read(spec_p)
oq_text = read(oq_p)

print(f"verify-outputs: {d}")

entries = []
# --- 2.1 decisions.md ---
err_before_21 = len(errors)
if dec_text is None:
    errors.append("2.1 decisions.md missing")
else:
    for key in ("Project:", "Started:", "Skill version:", "Completeness history:"):
        if key not in dec_text:
            errors.append(f'2.1 decisions.md header missing "{key}"')
    entries = re.findall(r"^- (D(\d+)) \[([^\]]+)\] (.*)$", dec_text, re.M)
    if not entries:
        errors.append("2.1 no decision entries found")
    valid_status = {"DECIDED", "DELEGATED", "INFERRED", "INHERITED", "OPEN"}
    nums = []
    open_count = 0
    for label, n, status, rest in entries:
        nums.append(int(n))
        s = status.strip()
        if s not in valid_status and not s.startswith("OPEN→"):
            errors.append(f"2.1 {label} invalid STATUS [{s}]")
        if "—" not in rest:
            errors.append(f"2.1 {label} entry lacks source/suffix citation")
        if s == "OPEN":
            open_count += 1
    if nums and nums != list(range(1, len(nums) + 1)):
        errors.append(f"2.1 decision numbers not sequential from D1 (D{nums[0]}..D{nums[-1]}, {len(nums)} entries)")
    delegated = sum(1 for _, _, s, _ in entries if s.strip() == "DELEGATED")
    if delegated:
        warnings.append(f"2.1 {delegated} DELEGATED entries: confirm each states chosen option + one-line rationale")
    if len(errors) == err_before_21:
        print(f"  2.1 decisions.md: PASS ({len(entries)} entries, D1..D{nums[-1]}, {open_count} OPEN)")

# --- 2.2 spec.md ---
status_val = ""
if spec_text is None:
    errors.append("2.2 spec.md missing")
else:
    if not spec_text.lstrip().startswith("# "):
        errors.append("2.2 spec.md missing title heading")
    for key in ("| Date |", "| Status |", "| Decisions |", "| Completeness at draft |", "| Skill version |", "| Author |"):
        if key not in spec_text:
            errors.append(f'2.2 spec.md header missing "{key}"')
    m = re.search(r"^\| Status \| (.+?) \|$", spec_text, re.M)
    if m:
        status_val = m.group(1)
        if not re.match(r"(DRAFT|REVIEW|FROZEN)(\s|\(|$)", status_val):
            errors.append(f'2.2 invalid status value "{status_val}"')
    else:
        errors.append("2.2 spec.md status row not found")

    # Lines inside ``` / ~~~ fences are examples, not structure: exclude them
    # from heading order and normative traceability (as spec-diff.py does).
    active_lines = []
    fence = None
    for lineno, ln in enumerate(spec_text.splitlines(), 1):
        s = ln.strip()
        marker = s[:3] if s.startswith(("```", "~~~")) else None
        if marker:
            if fence is None:
                fence = marker
            elif fence == marker:
                fence = None
            continue
        if not fence:
            active_lines.append((lineno, ln))
    active_text = "\n".join(ln for _, ln in active_lines)
    headings = re.findall(r"^## (?:\d+\.\s*)?(.+?)\s*$", active_text, re.M)
    required = [
        "How to Read This Spec",
        "Goals and Non-Goals",
        "Data Model",
        "Normative Behavior",
        "Error-Handling Matrix",
        "Architecture",
        "Locked Decisions Log",
        "Acceptance Criteria",
        "Performance Targets",
        "Design Conventions",
        "Open Questions",
    ]
    pos = -1
    for name in required:
        found = next((i for i, h in enumerate(headings) if name in h), None)
        if found is None:
            errors.append(f'2.2 spec.md missing section "{name}"')
        elif found <= pos:
            errors.append(f'2.2 section "{name}" out of order')
        else:
            pos = found

    norm = 0
    for i, line in active_lines:
        if re.match(r"^\d+\.\d+\.", line) or re.match(r"^- (?:G|NG|AC|PT|DC)-\d+\.", line):
            norm += 1
            if not re.search(r"\(D\d+", line) and "OPEN" not in line:
                errors.append(f"2.2 untraceable normative statement at spec.md:{i}: {line[:70]}")
    if not any("2.2" in e for e in errors):
        print(f"  2.2 spec.md: PASS (sections in order, {norm} normative statements traced, status {status_val.split(' ')[0] or '?'})")

# --- 2.3 open-questions.md ---
err_before_23 = len(errors)
frozen = status_val.startswith("FROZEN")
# Waivers are per-decision: an OPEN->WAIVED status, or a later non-OPEN
# entry containing "waiv" that cites the D-number (the append-only form
# SKILL.md documents). A bare "waiv" mention anywhere does not waive all.
waived_nums = set()
open_nums = []
if dec_text:
    for _label, _n, _status, _rest in entries:
        _s = _status.strip()
        if _s == "OPEN":
            open_nums.append(int(_n))
        if _s.upper().startswith("OPEN") and "WAIV" in _s.upper():
            waived_nums.add(int(_n))
        if "waiv" in _rest.lower():
            waived_nums.update(int(m) for m in re.findall(r"\bD(\d+)\b", _rest))
waived = bool(waived_nums)
if oq_text is None:
    if frozen:
        print("  2.3 open-questions.md: PASS (absent at FROZEN; allowed by 2.3)")
    else:
        errors.append("2.3 open-questions.md missing and spec is not FROZEN")
else:
    items = [ln.strip() for ln in oq_text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    for ln in items:
        if not re.match(r"^-?\s*OQ-\d+ \[[^\]]+\] .+ — .+$", ln):
            errors.append(f"2.3 bad open-question format: {ln[:70]}")
    oq_nums = [int(m) for m in re.findall(r"OQ-(\d+)", "\n".join(items))]
    dups = sorted({n for n in oq_nums if oq_nums.count(n) > 1})
    if dups:
        errors.append(f"2.3 duplicate open-question numbers: {dups}")
    unwaived = [n for n in open_nums if n not in waived_nums]
    if frozen and items and unwaived:
        errors.append(f"2.3 FROZEN spec has open questions; OPEN decisions not waived: {unwaived} (D55)")
    if frozen and not items:
        print("  2.3 open-questions.md: PASS (empty at FROZEN)")
    elif len(errors) == err_before_23:
        print(f"  2.3 open-questions.md: PASS ({len(items)} items{', waiver recorded' if waived else ''})")

    if dec_text:
        open_decisions = [l for l, _, s, _ in entries if s.strip() == "OPEN"]
        if open_decisions and not items:
            warnings.append(f"2.3 {len(open_decisions)} OPEN decisions but open-questions.md has no items")
        elif len(open_decisions) != len(items):
            warnings.append(f"2.3 {len(open_decisions)} OPEN decisions but {len(items)} open-question items (expected one per OPEN)")

for w in warnings:
    print(f"WARN: {w}")
for e in errors:
    print(f"FAIL: {e}")
print(f"result: {'FAIL' if errors else 'PASS'}")
sys.exit(1 if errors else 0)
PY
