"""Traceability for TAM's own contract (S-05, T-05, AC-19).

Every normative RULE in spec/spec.md sections 1-5 and 9 must be covered by an
AC (an AC cites one of the rule's decision numbers) or carry the literal
`(manual)` token. AC lines in section 7 are coverage, not rules.

Run: python3 tests/spec_traceability.py
Exit: 0 ok, 1 uncovered rules, 2 parse error.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_MANUAL_PCT = 45.0
SPEC = (ROOT / "spec" / "spec.md").read_text(encoding="utf-8")

RULE_RE = re.compile(r"^\s*(?:\d+\.\d+\.|(?:- )?(?:G|NG|AC|PT|DC)-\d+\.)")
AC_RE = re.compile(r"^\s*- (AC-\d+)\. (.*)$")
CITE_RE = re.compile(r"\(D(\d+)\)")


def _unfenced(text):
    out, fence = [], None
    for lineno, ln in enumerate(text.splitlines(), 1):
        m = re.match(r"(`{3,}|~{3,})", ln.strip())
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
                fence = None
            continue
        if not fence:
            out.append((lineno, ln))
    return out


def parsed():
    rules, acs = [], []
    section = 0
    for lineno, ln in _unfenced(SPEC):
        m = re.match(r"^## (\d+)\.", ln)
        if m:
            section = int(m.group(1))
            continue
        ac = AC_RE.match(ln)
        if section == 7 and ac:
            acs.append((ac.group(1), {int(d) for d in CITE_RE.findall(ac.group(2))}))
            continue
        if section in (1, 2, 3, 4, 5, 9) and RULE_RE.match(ln):
            rules.append((lineno, ln.strip(),
                          {int(d) for d in CITE_RE.findall(ln)}, "(manual)" in ln))
    return rules, acs


def main():
    rules, acs = parsed()
    if len(rules) < 50 or len(acs) < 15:
        print(f"ERROR: parse looks wrong ({len(rules)} rules, {len(acs)} ACs)",
              file=sys.stderr)
        return 2
    ac_decisions = set()
    for _, decisions in acs:
        ac_decisions |= decisions
    uncovered = [f"line {n}: {text[:80]} (D{sorted(d)})"
                 for n, text, d, manual in rules
                 if not manual and not (d & ac_decisions)]
    if uncovered:
        print("UNCOVERED normative rules:")
        for u in uncovered:
            print(f"  - {u}")
        return 1
    manual = sum(1 for _, _, _, m in rules if m)
    share = 100.0 * manual / len(rules)
    if share > MAX_MANUAL_PCT:
        print(f"ERROR: manual rule share {manual}/{len(rules)} "
              f"({share:.1f}%) exceeds {MAX_MANUAL_PCT:.0f}% ceiling")
        return 1
    print(f"spec traceability ok ({len(rules)} rules, {len(acs)} ACs, "
          f"{manual} manual = {share:.1f}% <= {MAX_MANUAL_PCT:.0f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
