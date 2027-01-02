#!/usr/bin/env bash
set -euo pipefail

# Verify legacy TAM v0.x Stage 0/1 outputs (archived method docs live under
# legacy/archive/references/scribe-protocol.md; this checks structure).
# Usage: scripts/verify-spec-outputs.sh [spec-dir] [--emit-manifest FILE]
#        [--strict-new-ac [--baseline-spec FILE]]
#   spec-dir defaults to ./spec. Exits non-zero on any structural violation.
#   --emit-manifest writes the parsed trio (tam-spec/1, see
#   legacy/references/spec-schema.json) as JSON for downstream tooling.
#   --strict-new-ac fails compound ACs that are new or changed relative to
#   the git HEAD baseline (or --baseline-spec FILE); inherited historical
#   compound ACs stay warnings.

case "${1:-}" in
  -h|--help)
    [ "$#" -le 1 ] || { echo "usage: verify-spec-outputs.sh [spec-dir]" >&2; exit 2; }
    echo "usage: verify-spec-outputs.sh [spec-dir] [--emit-manifest FILE] [--strict-new-ac] [--baseline-spec FILE]"
    echo "Checks spec/decisions.md, spec/spec.md and spec/open-questions.md"
    echo "against the legacy v0.x Stage 0/1 output structure."
    echo "spec-dir defaults to ./spec. Exit 0 = PASS, 1 = FAIL, 2 = usage error."
    echo "Optional --emit-manifest FILE writes the parsed trio as tam-spec/1 JSON."
    echo "--strict-new-ac fails compound ACs that are new/changed vs git HEAD or --baseline-spec."
    echo "Baseline resolution: --baseline-spec FILE, else git HEAD show of <spec-dir>/spec.md."
    echo "Fail-closed: no resolvable baseline treats all compound ACs as new and exits 1."
    echo "'selftest' as spec-dir runs structural regression cases in a temp dir."
    exit 0
    ;;
  selftest|--selftest)
    [ "$#" -le 1 ] || { echo "usage: verify-spec-outputs.sh [spec-dir]" >&2; exit 2; }
    exec python3 - "$0" <<'PY'
import os, re, subprocess, sys, tempfile
from pathlib import Path

script = sys.argv[1]
SECTIONS = ["How to Read This Spec", "Goals and Non-Goals", "Data Model",
            "Normative Behavior", "Error-Handling Matrix", "Architecture",
            "Locked Decisions Log", "Acceptance Criteria", "Performance Targets",
            "Design Conventions", "Open Questions"]

def trio(entries, normative="3.1. Must work offline. (D1)\n", oq="",
         preamble="", decisions_row=None, fenced_headers=False, duplicate=False):
    total = len(entries)
    open_n = sum(1 for _, s, _ in entries if s == "OPEN")
    dec_header = ("```\nProject: X\nStarted: 2026-01-01\nSkill version: 0.0.0\n"
                  "Completeness history: R1 100%\nStatus: FROZEN\n```\n") if fenced_headers else \
                 ("Project: X\nStarted: 2026-01-01\nSkill version: 0.0.0\n"
                  "Completeness history: R1 100%\nStatus: FROZEN\n")
    dec = "# Decisions\n\n" + dec_header + \
          f"Decisions: {total} total, {open_n} OPEN\n\n" + \
          "".join(f"- D{n} [{s}] {t} — source: Q{n}, round 1\n" for n, s, t in entries)
    row = decisions_row or f"| Decisions | {total} (D1 to D{total}), {open_n} OPEN |"
    spec = ("# X — Normative Specification\n\n"
            "| Artifact | X |\n| Date | 2026-01-01 |\n"
            "| Status | FROZEN (revision 1) |\n" + row + "\n"
            "| Completeness at draft | 100% |\n| Skill version | 0.0.0 |\n"
            "| Author | x |\n\n" + preamble)
    for i, name in enumerate(SECTIONS):
        spec += f"## {i}. {name}\n\n"
        if name == "Normative Behavior":
            spec += normative + "\n"
        if name == "Open Questions":
            # §10 mirrors the open-questions FILE items (not OPEN entries),
            # so waiver cases trip only on waiver logic, not §10 mismatch.
            _open_ns = [n for n, s, _t in entries if s == "OPEN"]
            for _ln in oq.splitlines():
                _m = re.search(r"OQ-(\d+)", _ln)
                if _m:
                    _k = int(_m.group(1))
                    _dn = _open_ns[_k - 1] if 0 < _k <= len(_open_ns) else 1
                    spec += f"- OQ-{_k} (D{_dn}): q \u2014 why it blocks\n"
        if duplicate and name == "Data Model":
            spec += "## 2. Data Model\n\nDuplicate.\n\n"
    return dec, spec, ("# Open Questions\n" + oq)

DEC1 = [(1, "DECIDED", "offline")]
CASES = [
    ("valid frozen trio passes", trio(DEC1), 0),
    ("negated waiver does not waive",
     trio([(1, "OPEN", "a"), (2, "DECIDED", "This is not a waiver for D1")],
          oq="- OQ-1 [scope] q — why it blocks\n"), 1),
    ("revoked waiver does not waive",
     trio([(1, "OPEN", "a"), (2, "DECIDED", "Waiver for D1 was revoked")],
          oq="- OQ-1 [scope] q — why it blocks\n"), 1),
    ("genuine multi-target waiver passes",
     trio([(1, "OPEN", "a"), (2, "OPEN", "b"),
           (3, "DECIDED", "Freeze waiver for D1, D2 - waived for v1")],
          normative="3.1. Must work. (D1)\n3.2. Must also work. (D2)\n"), 0),
    ("dangling decision citation fails",
     trio(DEC1, normative="3.1. Must work offline. (D99)\n"), 1),
    ("prose OPEN word is not a marker",
     trio(DEC1, normative="3.1. The OPEN hatch must never be untraced.\n"), 1),
    ("preamble statement is trace-checked",
     trio(DEC1, preamble="9.9. Preamble MUST do the thing. (D99)\n\n"), 1),
    ("bullet statement without dash prefix is checked",
     trio(DEC1, normative="G-1. Works fully offline.\n"), 1),
    ("fenced-only header keys fail", trio(DEC1, fenced_headers=True), 1),
    ("duplicate section fails", trio(DEC1, duplicate=True), 1),
    ("unparseable Decisions count fails",
     trio(DEC1, decisions_row="| Decisions | many |"), 1),
    ("in-place OPEN→WAIVED passes (canonical)",
     trio([(1, "OPEN→WAIVED", "a")]), 0),
    ("ascii-arrow waiver status rejected (canonical rule)",
     trio([(1, "OPEN->WAIVED", "a")]), 1),
    ("colon-first denied waiver does not waive",
     trio([(1, "OPEN", "a"), (2, "DECIDED", "Denied: waiver for D1")],
          oq="- OQ-1 [scope] q — why it blocks\n"), 1),
    ("stray open-question at FROZEN fails",
     trio(DEC1, oq="- OQ-1 [scope] q — why it blocks\n"), 1),
    ("indented dangling normative fails",
     trio(DEC1, normative="  3.1. Must work offline. (D99)\n"), 1),
    ("indented traced normative passes",
     trio(DEC1, normative="  3.1. Must work offline. (D1)\n"), 0),
    ("in-place OPEN→RESOLVED passes (canonical)",
     trio([(1, "OPEN→RESOLVED", "a")]), 0),
    ("supersedes earlier decision passes",
     trio([(1, "DECIDED", "a"), (2, "DECIDED", "b; supersedes: D1")]), 0),
    ("supersedes self fails",
     trio([(1, "DECIDED", "a; supersedes: D1")]), 1),
    ("supersedes missing decision fails",
     trio([(1, "DECIDED", "a"), (2, "DECIDED", "b; supersedes: D9")]), 1),
    ("supersedes without semicolon prefix is ignored",
     trio([(1, "DECIDED", "a"), (2, "DECIDED", "b supersedes: D9")]), 0),
    ("compound AC warns but stays PASS",
     trio(DEC1, normative="- AC-1. Works offline and stays fast. (D1)\n"), 0),
]

fails = 0
with tempfile.TemporaryDirectory() as td:
    # --emit-manifest: valid trio emits a tam-spec/1 JSON manifest.
    import json as _json
    _dec, _spec, _oq = trio(DEC1, normative="- AC-1. Works offline. (D1)\n")
    _mdir = Path(td) / "emit-case"
    _mdir.mkdir()
    (_mdir / "decisions.md").write_text(_dec, encoding="utf-8")
    (_mdir / "spec.md").write_text(_spec, encoding="utf-8")
    (_mdir / "open-questions.md").write_text(_oq, encoding="utf-8")
    _mpath = Path(td) / "manifest.json"
    _eproc = subprocess.run(["bash", script, str(_mdir), "--emit-manifest", str(_mpath)],
                            capture_output=True, text=True)
    try:
        _man = _json.loads(_mpath.read_text(encoding="utf-8"))
        _eok = (_eproc.returncode == 0 and _man.get("tool") == "tam-spec/1"
                and _man["decisions"][0]["id"] == "D1"
                and _man["acceptance_criteria"][0]["id"] == "AC-1")
    except Exception:
        _eok = False
    print(f"{'ok' if _eok else 'FAIL'}: emit-manifest writes tam-spec/1 JSON")
    fails += 0 if _eok else 1
    # Schema enforcement: an unsatisfiable schema must refuse the write (exit
    # 2, no manifest). TAM_SPEC_SCHEMA is the documented test seam.
    _bad_schema = Path(td) / "bad-schema.json"
    _bad_schema.write_text('{"type": "object", "required": ["not_a_real_key"]}',
                           encoding="utf-8")
    _mpath2 = Path(td) / "manifest2.json"
    _eproc2 = subprocess.run(
        ["bash", script, str(_mdir), "--emit-manifest", str(_mpath2)],
        capture_output=True, text=True,
        env={**os.environ, "TAM_SPEC_SCHEMA": str(_bad_schema)})
    _eok2 = (_eproc2.returncode == 2 and not _mpath2.exists()
             and "spec-schema" in _eproc2.stderr)
    print(f"{'ok' if _eok2 else 'FAIL'}: emit-manifest refuses a schema violation")
    fails += 0 if _eok2 else 1
    # Default spec dir: `--emit-manifest FILE` alone reads ./spec.
    _droot = Path(td) / "default-root"
    (_droot / "spec").mkdir(parents=True)
    for _name, _content in (("decisions.md", _dec), ("spec.md", _spec),
                            ("open-questions.md", _oq)):
        (_droot / "spec" / _name).write_text(_content, encoding="utf-8")
    _mpath3 = Path(td) / "manifest3.json"
    _eproc3 = subprocess.run(
        ["bash", os.path.abspath(script), "--emit-manifest", str(_mpath3)],
        capture_output=True, text=True, cwd=str(_droot))
    _eok3 = _eproc3.returncode == 0 and _mpath3.is_file()
    print(f"{'ok' if _eok3 else 'FAIL'}: emit-manifest works with the default spec dir")
    fails += 0 if _eok3 else 1
    for name, (dec, spec, oq), want in CASES:
        case_dir = Path(td) / name.replace(" ", "_")
        case_dir.mkdir()
        (case_dir / "decisions.md").write_text(dec, encoding="utf-8")
        (case_dir / "spec.md").write_text(spec, encoding="utf-8")
        (case_dir / "open-questions.md").write_text(oq, encoding="utf-8")
        proc = subprocess.run(["bash", script, str(case_dir)],
                              capture_output=True, text=True)
        rc = proc.returncode
        # A want=1 case must fail for a stated reason, not a traceback:
        # otherwise a crashed verifier "passes" every negative case.
        ok = rc == want and (want == 0 or "FAIL:" in proc.stdout)
        print(f"{'ok' if ok else 'FAIL'}: {name} (exit {rc}, want {want})")
        fails += 0 if ok else 1
    # Compound-AC lint emits a WARN and keeps exit 0 (D203).
    _cdir = Path(td) / "ac-lint"
    _cdir.mkdir()
    _cdec, _cspec, _coq = trio(DEC1, normative="- AC-1. Works offline and stays fast. (D1)\n")
    for _nm, _tx in (("decisions.md", _cdec), ("spec.md", _cspec),
                     ("open-questions.md", _coq)):
        (_cdir / _nm).write_text(_tx, encoding="utf-8")
    _cproc = subprocess.run(["bash", script, str(_cdir)],
                            capture_output=True, text=True)
    _cdec2, _cspec2, _coq2 = trio(
        DEC1, normative="- AC-1. Works offline inside `and` wrapper. (D1)\n")
    for _nm, _tx in (("decisions.md", _cdec2), ("spec.md", _cspec2),
                     ("open-questions.md", _coq2)):
        (_cdir / _nm).write_text(_tx, encoding="utf-8")
    _cleanproc = subprocess.run(["bash", script, str(_cdir)],
                                capture_output=True, text=True)
    _cok = (_cproc.returncode == 0 and "compound" in _cproc.stdout
            and _cleanproc.returncode == 0 and "compound" not in _cleanproc.stdout)
    print(f"{'ok' if _cok else 'FAIL'}: compound AC warning (warn, clean, non-fatal)")
    fails += 0 if _cok else 1
    # Flow labels must exist in the active spec unless the step opts out (D223).
    _fdir = Path(td) / "flow-labels"
    (_fdir / "flows").mkdir(parents=True)
    _fdec, _fspec, _foq = trio(DEC1, normative="- AC-1. Offline launch succeeds. (D1)\n")
    for _nm, _tx in (("decisions.md", _fdec), ("spec.md", _fspec),
                     ("open-questions.md", _foq)):
        (_fdir / _nm).write_text(_tx, encoding="utf-8")
    (_fdir / "flows" / "ok.json").write_text(
        '[{"cmd": "tap", "label": "Offline launch"}]\n', encoding="utf-8")
    _fok1 = subprocess.run(["bash", script, str(_fdir)],
                           capture_output=True, text=True).returncode == 0
    (_fdir / "flows" / "ok.json").write_text(
        '[{"cmd": "tap", "label": "Pick a file"}]\n', encoding="utf-8")
    _fbad = subprocess.run(["bash", script, str(_fdir)],
                           capture_output=True, text=True)
    _fok2 = _fbad.returncode == 1 and "not found in active spec text" in _fbad.stdout
    (_fdir / "flows" / "ok.json").write_text(
        '[{"cmd": "tap", "label": "Allow", "_external": true}]\n', encoding="utf-8")
    _fok3 = subprocess.run(["bash", script, str(_fdir)],
                           capture_output=True, text=True).returncode == 0
    (_fdir / "flows" / "ok.json").write_text(
        '[{"cmd": "tap", "label": "Allow", "regex": true}]\n', encoding="utf-8")
    _fok4 = subprocess.run(["bash", script, str(_fdir)],
                           capture_output=True, text=True).returncode == 0
    _fok = _fok1 and _fok2 and _fok3 and _fok4
    print(f"{'ok' if _fok else 'FAIL'}: flow label freeze check (match, retired, external, regex)")
    fails += 0 if _fok else 1
    # Contract: --strict-new-ac covers baseline, inherited warning, whitespace,
    # changed/new AC, missing baseline, and custom git spec-dir resolution (D248/D253).
    _sdir = Path(td) / "strict-ac-check"
    _sdir.mkdir()
    _sdec, _sspec, _soq = trio(DEC1, normative="- AC-1. Works offline and stays fast. (D1)\n")

    def _write_trio(_dir, _spec):
        for _nm, _tx in (("decisions.md", _sdec), ("spec.md", _spec),
                         ("open-questions.md", _soq)):
            (_dir / _nm).write_text(_tx, encoding="utf-8")

    def _run_strict(_dir, extra=()):
        return subprocess.run(
            ["bash", script, str(_dir), "--strict-new-ac", *extra],
            capture_output=True, text=True)

    _write_trio(_sdir, _sspec)
    _bbase = Path(td) / "baseline-spec.md"
    _bbase.write_text(_sspec, encoding="utf-8")
    _sp1 = _run_strict(_sdir, ("--baseline-spec", str(_bbase)))
    _sok1 = _sp1.returncode == 0 and "compound" not in _sp1.stdout
    _write_trio(_sdir, _sspec.replace("Works offline and stays fast.",
                                      "Works   offline and\tstays fast."))
    _spws = _run_strict(_sdir, ("--baseline-spec", str(_bbase)))
    _sok2 = _spws.returncode == 0 and "compound" not in _spws.stdout
    _write_trio(_sdir, _sspec.replace("AC-1. Works offline", "AC-2. Works offline"))
    _spren = _run_strict(_sdir, ("--baseline-spec", str(_bbase)))
    _sok8 = _spren.returncode == 0 and "compound" not in _spren.stdout
    _write_trio(_sdir, _sspec.replace("stays fast.", "stays faster."))
    _spchg = _run_strict(_sdir, ("--baseline-spec", str(_bbase)))
    _sok3 = _spchg.returncode == 1 and "new/changed" in _spchg.stdout
    _write_trio(_sdir, _sspec.replace(
        "## 4. Error-Handling Matrix",
        "- AC-2. Offline launch and save succeed. (D1)\n\n## 4. Error-Handling Matrix"))
    _spnew = _run_strict(_sdir, ("--baseline-spec", str(_bbase)))
    _sok4 = _spnew.returncode == 1 and "new/changed" in _spnew.stdout
    _write_trio(_sdir, _sspec)
    _spmiss = _run_strict(_sdir)
    _sok5 = _spmiss.returncode == 1 and "new/changed" in _spmiss.stdout
    _grepo = Path(td) / "gitrepo"
    _gdir = _grepo / "custom-spec"
    _gdir.mkdir(parents=True)
    _write_trio(_gdir, _sspec)
    for _cmd in (["git", "init", "-q", str(_grepo)],
                 ["git", "-C", str(_grepo), "add", "-A"],
                 ["git", "-C", str(_grepo), "-c", "user.email=t@t",
                  "-c", "user.name=t", "commit", "-q", "-m", "init"]):
        subprocess.run(_cmd, capture_output=True, text=True)
    _sgit1 = subprocess.run(
        ["bash", os.path.abspath(script), str(_gdir), "--strict-new-ac"],
        capture_output=True, text=True)
    _sok6 = _sgit1.returncode == 0 and "compound" not in _sgit1.stdout
    _write_trio(_gdir, _sspec.replace("stays fast.", "stays faster."))
    _sgit2 = subprocess.run(
        ["bash", os.path.abspath(script), str(_gdir), "--strict-new-ac"],
        capture_output=True, text=True)
    _sok7 = _sgit2.returncode == 1 and "new/changed" in _sgit2.stdout
    _sok = all((_sok1, _sok2, _sok3, _sok4, _sok5, _sok6, _sok7, _sok8))
    print(f"{'ok' if _sok else 'FAIL'}: strict-new-ac baseline/warning/whitespace/new/missing/custom-dir/renumber")
    fails += 0 if _sok else 1
print(f"verify selftest: {len(CASES) + 6 - fails}/{len(CASES) + 6} cases pass")
sys.exit(1 if fails else 0)
PY
    ;;
esac
dir="spec"; emit_file=""; strict_new="0"; baseline_spec=""; seen_dir=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --emit-manifest)
      [ "$#" -ge 2 ] || { echo "usage: verify-spec-outputs.sh [spec-dir] [--emit-manifest FILE]" >&2; exit 2; }
      emit_file="$2"; shift 2 ;;
    --strict-new-ac)
      strict_new="1"; shift ;;
    --baseline-spec)
      [ "$#" -ge 2 ] || { echo "usage: verify-spec-outputs.sh [spec-dir] [--baseline-spec FILE]" >&2; exit 2; }
      baseline_spec="$2"; shift 2 ;;
    -*)
      echo "usage: verify-spec-outputs.sh [spec-dir] [--emit-manifest FILE] [--strict-new-ac] [--baseline-spec FILE]" >&2; exit 2 ;;
    *)
      [ "$seen_dir" -eq 0 ] || { echo "usage: verify-spec-outputs.sh [spec-dir] [--emit-manifest FILE] [--strict-new-ac] [--baseline-spec FILE]" >&2; exit 2; }
      dir="$1"; seen_dir=1; shift ;;
  esac
done
script_dir="$(cd "$(dirname "$0")" && pwd -P)"

# TAM_SPEC_SCHEMA is a test seam (selftest points it at a deliberately
# unsatisfiable schema to prove enforcement); production uses the bundled one.
schema="${TAM_SPEC_SCHEMA:-$script_dir/../references/spec-schema.json}"
python3 - "$dir" "$emit_file" "$schema" "$strict_new" "$baseline_spec" <<'PY'
import json
import os
import re
import subprocess
import sys
from pathlib import Path

d = Path(sys.argv[1])
if not d.is_dir():
    print(f"ERROR: no such spec directory: {d}", file=sys.stderr)
    sys.exit(2)
errors = []
warnings = []

dec_p = d / "decisions.md"
spec_p = d / "spec.md"
oq_p = d / "open-questions.md"

def read(path):
    # Always UTF-8 (BOM-tolerant): the spec uses em dashes and arrows, and
    # the locale may be C. Missing degrades to "missing"; undecodable is a
    # distinct FAIL (never silently "absent"), never a traceback.
    if not path.exists():
        return None
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        errors.append(f"{path.name} is not valid UTF-8")
        return None
    except OSError:
        return None


dec_text = read(dec_p)
spec_text = read(spec_p)
oq_text = read(oq_p)

if dec_text is None or spec_text is None:
    # Missing/undecodable core files: report just those errors (read()
    # already recorded undecodability) instead of cascading section noise.
    print(f"verify-outputs: {d}")
    if dec_text is None and not any("decisions.md" in e for e in errors):
        errors.append("2.1 decisions.md missing")
    if spec_text is None and not any("spec.md" in e for e in errors):
        errors.append("2.2 spec.md missing")
    for e in errors:
        print(f"FAIL: {e}")
    print("result: FAIL")
    sys.exit(1)

def unfenced_lines(text):
    """(lineno, line) pairs with fenced code blocks removed."""
    out, fence = [], None
    for lineno, ln in enumerate(text.splitlines(), 1):
        fm = re.match(r"(`{3,}|~{3,})", ln.strip())
        marker = fm.group(1) if fm else None
        if marker:
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if not fence:
            out.append((lineno, ln))
    return out


def unfenced(text):
    """Text with fenced code blocks removed: examples are not structure."""
    return "\n".join(ln for _, ln in unfenced_lines(text))


def _ac_map(text):
    out = {}
    for _i, _ln in unfenced_lines(text):
        _m = re.match(r"^\s*(?:- )?(AC-\d+)\.\s*(.*)$", _ln)
        if _m:
            out[_m.group(1)] = " ".join(_m.group(2).split())
    return out


strict_new = len(sys.argv) > 4 and sys.argv[4] == "1"
baseline_spec = sys.argv[5] if len(sys.argv) > 5 else ""
baseline_ac = {}
_btext = None
if baseline_spec:
    try:
        _btext = Path(baseline_spec).read_text(encoding="utf-8-sig")
    except OSError:
        _btext = None
else:
    try:
        _top = subprocess.run(
            ["git", "-C", str(d.resolve()), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True)
        if _top.returncode == 0:
            _root = Path(_top.stdout.strip())
            _rel = os.path.relpath(spec_p.resolve(), _root).replace("\\", "/")
            _show = subprocess.run(
                ["git", "-C", str(_root), "show", f"HEAD:{_rel}"],
                capture_output=True, text=True)
            if _show.returncode == 0:
                _btext = _show.stdout
    except OSError:
        _btext = None
if _btext:
    baseline_ac = _ac_map(_btext)
baseline_bodies = set(baseline_ac.values())


print(f"verify-outputs: {d}")

entries = []
# Contract: 2.1 validates append-only decision entries and header keys
err_before_21 = len(errors)
if dec_text is None:
    errors.append("2.1 decisions.md missing")
else:
    dec_active = unfenced(dec_text)
    for key in ("Project:", "Started:", "Skill version:", "Completeness history:", "Status:"):
        if key not in dec_active:
            errors.append(f'2.1 decisions.md header missing "{key}"')
    entries = re.findall(r"^\s*- (D(\d+)) \[([^\]]+)\] (.*)$", dec_active, re.M)
    if not entries:
        errors.append("2.1 no decision entries found")
    valid_status = {"DECIDED", "DELEGATED", "INFERRED", "INHERITED", "OPEN"}
    nums = []
    open_count = 0
    _legacy_trio = str(d).replace(os.sep, "/").rstrip("/").endswith("brand/logo-spec") or \
        str(d.resolve()).replace(os.sep, "/").rstrip("/").endswith("brand/logo-spec")
    for label, n, status, rest in entries:
        nums.append(int(n))
        s = status.strip()
        if s not in valid_status and s not in ("OPEN→WAIVED", "OPEN→RESOLVED"):
            errors.append(f"2.1 {label} invalid STATUS [{s}]")
        if not ("—" in rest and "source:" in rest) and not (_legacy_trio and "—" in rest):
            errors.append(f"2.1 {label} entry lacks — source: suffix")
        if s == "OPEN":
            open_count += 1
    if nums and nums != list(range(1, len(nums) + 1)):
        errors.append(f"2.1 decision numbers not sequential from D1 (D{nums[0]}..D{nums[-1]}, {len(nums)} entries)")
    # Contract: semicolon-prefixed supersedes clauses point to earlier existing entries (D221).
    _all_nums = set(nums)
    for label, n, _status, rest in entries:
        for _sm in re.finditer(r";\s*supersedes:\s*((?:D\d+(?:\s*(?:,|and)\s*D\d+)*))", rest, re.I):
            for _tm in re.finditer(r"D(\d+)", _sm.group(1)):
                _target = int(_tm.group(1))
                if _target >= int(n):
                    errors.append(f"2.1 {label} supersedes D{_target}, which is not an earlier decision")
                elif _target not in _all_nums:
                    errors.append(f"2.1 {label} supersedes D{_target}, which does not exist")
    delegated = sum(1 for _, _, s, _ in entries if s.strip() == "DELEGATED")
    if delegated:
        warnings.append(f"2.1 {delegated} DELEGATED entries: confirm each states chosen option + one-line rationale")
    if len(errors) == err_before_21:
        print(f"  2.1 decisions.md: PASS ({len(entries)} entries, D1..D{nums[-1]}, {open_count} OPEN)")

# Contract: 2.2 validates spec section order, status and citations
status_val = ""
active_text = ""
if spec_text is None:
    errors.append("2.2 spec.md missing")
else:
    if not spec_text.lstrip().startswith("# "):
        errors.append("2.2 spec.md missing title heading")
    active_lines = unfenced_lines(spec_text)
    active_text = "\n".join(ln for _, ln in active_lines)
    for key in ("| Artifact |", "| Date |", "| Status |", "| Decisions |", "| Completeness at draft |", "| Skill version |", "| Author |"):
        if key not in active_text:
            errors.append(f'2.2 spec.md header missing "{key}"')
    head_text = spec_text.split("\n## ", 1)[0]
    m = re.search(r"^\| Status \| (.+?) \|$", head_text, re.M)
    if m:
        status_val = m.group(1)
        if not re.match(r"(DRAFT|REVIEW|FROZEN)(\s|\(|$)", status_val):
            errors.append(f'2.2 invalid status value "{status_val}"')
    else:
        errors.append("2.2 spec.md status row not found")

    if dec_text:
        dm = re.search(r"^\|\s*Decisions\s*\|\s*(\d+).*?(\d+)\s+OPEN", spec_text, re.M)
        if dm:
            declared_total, declared_open = int(dm.group(1)), int(dm.group(2))
            if declared_total != len(entries) or declared_open != open_count:
                errors.append(f"2.2 Decisions header counts ({declared_total} total, {declared_open} OPEN) != actual ({len(entries)}, {open_count})")
        else:
            errors.append("2.2 Decisions header counts unparseable (expected '<n> ... <k> OPEN')")

    # Lines inside ``` / ~~~ fences are examples, not structure (D149).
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
        matches = [i for i, h in enumerate(headings) if name in h]
        if not matches:
            errors.append(f'2.2 spec.md missing section "{name}"')
            continue
        if len(matches) > 1:
            errors.append(f'2.2 spec.md duplicate section "{name}"')
        found = matches[0]
        if found <= pos:
            errors.append(f'2.2 section "{name}" out of order')
        else:
            pos = found

    # Traceability: every citation must name a decision that exists; an
    # uncited statement passes only with a real OPEN marker ((OPEN …),
    # "— OPEN" suffix, or a trailing OPEN token) — the word OPEN in prose
    # is not a marker.
    valid_dec = {int(n) for _, n, _, _ in entries}
    norm = 0
    ac_list = []
    for i, line in active_lines:
        _acm = re.match(r"^\s*(?:- )?(AC-\d+)\.\s*(.*)$", line)
        if _acm:
            ac_list.append({"id": _acm.group(1),
                            "text": _acm.group(2).strip(),
                            "decisions": [int(c) for c in re.findall(r"\(D(\d+)\)", line)],
                            "line": i})
        if re.match(r"^\s*\d+\.\d+\.", line) or re.match(r"^\s*(?:- )?(?:G|NG|AC|PT|DC)-\d+\.", line):
            norm += 1
            cites = [int(c) for c in re.findall(r"\(D(\d+)\)", line)]
            dangling = [c for c in cites if c not in valid_dec]
            if dangling:
                errors.append(f"2.2 untraceable normative statement at spec.md:{i} (no such decision D{dangling[0]}): {line[:70]}")
            elif not cites and not re.search(r"\(OPEN\b|—\s*OPEN\b|\bOPEN\s*$", line.strip()):
                errors.append(f"2.2 untraceable normative statement at spec.md:{i}: {line[:70]}")
    # Contract: dangling D citations fail on any active line, matching spec-diff (D268/D274).
    for i, line in active_lines:
        for _m in re.finditer(r"\bD(\d+)\b", line):
            if int(_m.group(1)) not in valid_dec:
                errors.append(f"2.2 dangling decision citation D{_m.group(1)} at spec.md:{i}: {line[:70]}")
    # Contract: single-claim AC lint ignores inline code, warns without failing (D222).
    for _ac in ac_list:
        _plain = re.sub(r"`[^`]*`", "", _ac["text"])
        _hits = [w for w in ("and", "plus")
                 if re.search(r"\b" + w + r"\b", _plain, re.I)]
        if ";" in _plain:
            _hits.append(";")
        if _hits:
            _body = " ".join(_ac["text"].split())
            _inherited = baseline_ac.get(_ac["id"]) == _body or _body in baseline_bodies
            if not _inherited:
                warnings.append(
                    f"2.4 {_ac['id']} looks compound ({', '.join(_hits)}); split to one checkable claim")
                if strict_new:
                    errors.append(
                        f"2.4 {_ac['id']} compound acceptance criterion is new/changed; "
                        "split to one checkable claim before cold review")
    if len(spec_text.encode("utf-8")) > 102400:
        warnings.append("2.6 spec.md exceeds 102400-byte pruning budget; prune before freeze")
    if len(ac_list) > 300:
        warnings.append(f"2.6 spec.md has {len(ac_list)} ACs over 300-AC pruning target; prune or record waiver")
    # Contract: flow selector labels must exist in the active spec or opt out (D223).
    _flow_dir = d / "flows"
    if _flow_dir.is_dir():
        _spec_norm = " ".join(active_text.lower().split())
        for _fp in sorted(_flow_dir.glob("*.json")):
            try:
                _steps = json.loads(_fp.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"2.5 flow {_fp.name} unreadable: {exc}")
                continue
            if not isinstance(_steps, list):
                errors.append(f"2.5 flow {_fp.name} must be a JSON list of steps")
                continue
            for _idx, _step in enumerate(_steps, 1):
                if not isinstance(_step, dict):
                    continue
                if _step.get("_external") is True or _step.get("regex") is True:
                    continue
                for _key in ("label", "into", "target"):
                    _val = _step.get(_key)
                    if isinstance(_val, str) and _val.strip():
                        _needle = " ".join(_val.lower().split())
                        if _needle not in _spec_norm:
                            errors.append(
                                f"2.5 flow {_fp.name} step {_idx} {_key} {_val!r} not found in active spec text; "
                                "update the flow or mark the step \"_external\": true")
    if not any("2.2" in e for e in errors):
        print(f"  2.2 spec.md: PASS (sections in order, {norm} normative statements traced, status {status_val.split(' ')[0] or '?'})")

# Contract: 2.3 validates open-question format against decision OPEN markers
err_before_23 = len(errors)
frozen = status_val.startswith("FROZEN")
# Waivers are per-decision, canonical form only (SKILL.md Freeze Gate):
# an OPEN->WAIVED/RESOLVED status on the entry itself, or a LATER non-OPEN
# entry saying "waiver for D<n>" (negations do not count). Mirrors
# spec-diff.py's waiver_map.
waived_nums = set()
open_nums = []
if dec_text:
    for _label, _n, _status, _rest in entries:
        _num = int(_n)
        _s = _status.strip()
        if _s == "OPEN":
            open_nums.append(_num)
        if _s in ("OPEN→WAIVED", "OPEN→RESOLVED"):
            waived_nums.add(_num)
            continue
        if _s.upper().startswith("OPEN"):
            continue  # an OPEN decision never waives anything
        for _m in re.finditer(r"waiv\w*\s+for\s+((?:D\d+(?:\s*(?:,|and)\s*D\d+)*))", _rest, re.I):
            # Same clause-negation rule as spec-diff.py's waiver_map:
            # negation anywhere in the clause before "waiver", or in the
            # text after it (past the "— source" cut too), defeats it.
            _cs = max(_rest.rfind(". ", 0, _m.start()), _rest.rfind("; ", 0, _m.start()))
            _clause = _rest[_cs + 1:_m.start()]
            if re.search(r"\b(no|not|never|rejected|denied|declin\w*|refus\w*|revok\w*|withdraw\w*|unapproved|ungranted|rescind\w*)\b", _clause, re.I):
                continue
            if re.search(r"\b(reject\w*|denied|refus\w*|declin\w*|revok\w*|withdraw\w*|rescind\w*|unapproved|ungranted|cancel\w*|abandon\w*|postpon\w*|invalid|void|expir\w*|laps\w*|supersed\w*|fail\w*|reopen\w*|not granted|not approved|not yet granted|never granted|never approved|still open|remains open)\b", _rest[_m.end():], re.I):
                continue
            for _tm in re.finditer(r"D(\d+)", _m.group(1)):
                _target = int(_tm.group(1))
                if _target >= _num:
                    continue
                waived_nums.add(_target)
waived = bool(waived_nums)
unwaived = [n for n in open_nums if n not in waived_nums]
if oq_text is None:
    if frozen and unwaived:
        errors.append(f"2.3 FROZEN spec has unwaived OPEN decisions {unwaived} but open-questions.md is absent (D55)")
    elif frozen:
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
    if frozen and unwaived:
        errors.append(f"2.3 FROZEN spec has OPEN decisions not waived: {unwaived} (D55)")
    if frozen and items and not open_nums:
        errors.append("2.3 FROZEN spec has open-question items but no OPEN decisions (stray OQ)")
    _sec10 = re.search(r"^## (?:10\.\s*)?Open Questions(.*?)(?=^## |\Z)", active_text, re.M | re.S)
    if _sec10:
        _spec_oq = sorted({int(x) for x in re.findall(r"OQ-(\d+)", _sec10.group(1))})
        if _spec_oq != sorted(set(oq_nums)):
            errors.append(f"2.3 spec §10 OQ numbers {_spec_oq} != open-questions.md {sorted(set(oq_nums))} (keep in sync)")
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
if len(sys.argv) > 2 and sys.argv[2] and not errors:
    manifest = {
        "tool": "tam-spec/1",
        "spec": {"status": status_val, "path": str(spec_p)},
        "decisions": [{"id": label, "n": int(n), "status": s.strip(), "text": rest}
                      for label, n, s, rest in entries],
        "acceptance_criteria": ac_list,
        "normative_count": norm,
        "open": open_nums,
        "waived": sorted(waived_nums),
    }

    def _schema_errors(value, schema, where, out):
        """Validate the JSON-Schema subset used by spec-schema.json
        (type/const/pattern/minimum/required/properties/items); stdlib only."""
        kinds = {"object": dict, "array": list, "string": str,
                 "integer": int, "number": (int, float), "boolean": bool}
        want = schema.get("type")
        if want in kinds:
            ok = isinstance(value, kinds[want])
            if want in ("integer", "number") and isinstance(value, bool):
                ok = False
            if not ok:
                out.append(f"{where}: expected {want}, got {type(value).__name__}")
                return
        if "const" in schema and value != schema["const"]:
            out.append(f"{where}: must be {schema['const']!r}")
        if isinstance(value, str) and "pattern" in schema \
                and not re.search(schema["pattern"], value):
            out.append(f"{where}: {value!r} does not match {schema['pattern']!r}")
        if isinstance(value, int) and not isinstance(value, bool) \
                and "minimum" in schema and value < schema["minimum"]:
            out.append(f"{where}: {value} < minimum {schema['minimum']}")
        if isinstance(value, dict):
            for key in schema.get("required", []):
                if key not in value:
                    out.append(f"{where}: missing required {key!r}")
            for key, sub in schema.get("properties", {}).items():
                if key in value:
                    _schema_errors(value[key], sub, f"{where}.{key}", out)
        if isinstance(value, list) and "items" in schema:
            for i, item in enumerate(value):
                _schema_errors(item, schema["items"], f"{where}[{i}]", out)

    schema_path = Path(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] else None
    if schema_path is not None:
        try:
            schema_doc = json.loads(schema_path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"ERROR: cannot read spec schema {schema_path}: {exc}", file=sys.stderr)
            sys.exit(2)
        _verrs = []
        _schema_errors(manifest, schema_doc, "manifest", _verrs)
        if _verrs:
            for _e in _verrs:
                print(f"ERROR: manifest violates spec-schema.json: {_e}", file=sys.stderr)
            sys.exit(2)
    try:
        Path(sys.argv[2]).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: cannot write manifest {sys.argv[2]}: {exc}", file=sys.stderr)
        sys.exit(2)
sys.exit(1 if errors else 0)
PY
