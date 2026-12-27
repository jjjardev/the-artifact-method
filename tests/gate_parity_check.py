#!/usr/bin/env python3
"""Parity check: verify-spec-outputs.sh and spec-diff.py agree on shared rules (D268/D276)."""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFY = ROOT / "scripts" / "verify-spec-outputs.sh"
DIFF = ROOT / "scripts" / "spec-diff.py"
SECTIONS = ["How to Read This Spec", "Goals and Non-Goals", "Data Model",
            "Normative Behavior", "Error-Handling Matrix", "Architecture",
            "Locked Decisions Log", "Acceptance Criteria", "Performance Targets",
            "Design Conventions", "Open Questions"]


def trio(entries, normative="- G-1. goal. (D1)\n"):
    total = len(entries)
    open_n = sum(1 for _, s, _ in entries if s == "OPEN")
    dec = ("# Decisions\n\nProject: X\nStarted: 2026-01-01\nSkill version: 0.0.0\n"
           "Completeness history: R1 100%\nStatus: FROZEN\n"
           f"Decisions: {total} total, {open_n} OPEN\n\n" +
           "".join(f"- D{n} [{s}] {t}\n" for n, s, t in entries))
    spec = ("# X — Normative Specification\n\n| Artifact | X |\n| Date | 2026-01-01 |\n"
            "| Status | FROZEN (revision 1) |\n"
            f"| Decisions | {total} (D1 to D{total}), {open_n} OPEN |\n"
            "| Completeness at draft | 100% |\n| Skill version | 0.0.0 |\n| Author | x |\n\n")
    for i, name in enumerate(SECTIONS):
        spec += f"## {i}. {name}\n\n"
        if name == "Normative Behavior":
            spec += normative + "\n"
    return dec, spec, "# Open Questions\n"


def run_case(base, name, entries, normative="- G-1. goal. (D1)\n", legacy=False):
    d = base / "brand" / "logo-spec" if legacy else base / name
    d.mkdir(parents=True, exist_ok=True)
    dec, spec, oq = trio(entries, normative)
    (d / "decisions.md").write_text(dec, encoding="utf-8")
    (d / "spec.md").write_text(spec, encoding="utf-8")
    (d / "open-questions.md").write_text(oq, encoding="utf-8")
    v = subprocess.run(["bash", str(VERIFY), str(d)], capture_output=True, text=True, check=False)
    s = subprocess.run([sys.executable, str(DIFF), str(d)], capture_output=True, text=True, check=False)
    return v.returncode, s.returncode


def main():
    failures = []
    checks = 0

    def check(cond, label):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(label)

    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        cases = [
            ("valid ordinary", [(1, "DECIDED", "a — source: Q1")], "- G-1. goal. (D1)\n", 0, False),
            ("missing em-dash source", [(1, "DECIDED", "a - source: Q1")], "- G-1. goal. (D1)\n", 1, False),
            ("valid waiver source", [(1, "DECIDED", "a — waived for v1; source: freeze gate")], "- G-1. goal. (D1)\n", 0, False),
            ("legacy brand em-dash", [(1, "DECIDED", "a — affirmed expert default")], "- G-1. goal. (D1)\n", 0, True),
            ("dangling citation", [(1, "DECIDED", "a — source: Q1")], "- G-1. goal. (D1)\n- G-2. bad. (D9)\n", 1, False),
            ("bad status", [(1, "BOGUS", "a — source: Q1")], "- G-1. goal. (D1)\n", 1, False),
            ("numbering gap", [(1, "DECIDED", "a — source: Q1"), (3, "DECIDED", "b — source: Q2")],
             "- G-1. goal. (D1)\n- G-3. g3. (D3)\n", 1, False),
            ("duplicate decision", [(1, "DECIDED", "a — source: Q1"), (2, "DECIDED", "b — source: Q2"),
                                    (2, "DECIDED", "dup — source: Q3")],
             "- G-1. goal. (D1)\n- G-2. g2. (D2)\n", 1, False),
            ("valid supersedes", [(1, "DECIDED", "a — source: Q1"),
                                  (2, "DECIDED", "b — source: Q2; supersedes: D1")],
             "- G-1. goal. (D1)\n- G-2. g2. (D2)\n", 0, False),
            ("invalid supersedes", [(1, "DECIDED", "a — source: Q1"),
                                    (2, "DECIDED", "b — source: Q2; supersedes: D9")],
             "- G-1. goal. (D1)\n- G-2. g2. (D2)\n", 1, False),
        ]
        for name, entries, normative, want, legacy in cases:
            vrc, src = run_case(base, name.replace(" ", "_"), entries, normative, legacy)
            check(vrc == want and src == want,
                  f"{name}: verify={vrc} spec-diff={src} want={want}")
    if failures:
        print("gate parity FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print(f"gate parity ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
