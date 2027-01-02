#!/usr/bin/env python3
"""final-report.py: collect a TAM run into one post-loop final report.

Usage: final-report.py build REPORT --spec-dir DIR --handoff FILE
                       [--gate-log FILE] [--meter-log FILE]
                       [--project NAME] [--date YYYY-MM-DD] [--force]
       final-report.py check REPORT
       final-report.py selftest

build reads the spec trio and HANDOFF.md, optionally the tam-time gate log and
the build-time phase meter log, and writes one markdown final report with
contract state, context-completeness meter timeline, phase metering, gate
timing, open loops, next brief and evidence paths. Parent directories are
created; an existing REPORT is refused unless --force is given. check
validates the report's required metadata fields and sections. The final
report is optional at the end of a TAM loop and never gates release.

Exit codes: 0 ok, 1 validation failed, 2 usage or IO error.
Stdlib only; no new dependency (D296/D297).
"""
import datetime
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_META = ("Project", "TAM version", "Report date", "Lane", "Risk tier",
                 "Spec status", "Contract SHA-256")
REQUIRED_SECTIONS = ("## Run summary", "## Contract state", "## Meter timeline",
                     "## Open loops", "## Next brief", "## Evidence")
PLACEHOLDER_RE = re.compile(r"<[^>\n]+>|\bTBD\b", re.IGNORECASE)
SECRET_PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("bearer token", re.compile(
        r"authorization:\s*bearer\s+[A-Za-z0-9._~+/=-]{12,}", re.IGNORECASE)),
    ("credential assignment", re.compile(
        r"\b(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?"
        r"[A-Za-z0-9._~+/=-]{6,}", re.IGNORECASE)),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("openai-style key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


def skill_root():
    return Path(__file__).resolve().parent.parent


def skill_version():
    try:
        text = (skill_root() / "SKILL.md").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read SKILL.md for TAM version: {exc}")
    m = re.search(r"(?m)^\s+version:\s*(\d+\.\d+\.\d+)\s*$", text)
    if not m:
        raise ValueError("cannot find TAM version in SKILL.md frontmatter")
    return m.group(1)


def _read_text(path, label):
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read {label} {str(path)!r}: {exc}")


def parse_spec(spec_path):
    text = _read_text(spec_path, "spec")
    out = {"path": str(spec_path), "sha256": hashlib.sha256(
        text.encode("utf-8")).hexdigest()}
    status = ""
    m = re.search(r"(?m)^\|\s*Status\s*\|\s*(.+?)\s*\|$", text)
    if m:
        status = m.group(1)
    out["status"] = status or "unknown"
    rev = re.search(r"revision\s+(\d+)", status, re.IGNORECASE)
    out["revision"] = rev.group(1) if rev else "unknown"
    acs = []
    in_section = False
    for line in text.splitlines():
        if re.match(r"^##\s+7\.\s+Acceptance Criteria", line):
            in_section = True
            continue
        if in_section and re.match(r"^##\s+\d+\.", line):
            break
        if in_section:
            am = re.match(r"^- (AC-\d+)\.", line)
            if am:
                acs.append(am.group(1))
    out["acs"] = acs
    return out


def parse_decisions(decisions_path):
    text = _read_text(decisions_path, "decisions")
    header_status = ""
    completeness = ""
    for line in text.splitlines():
        if line.startswith("Status:"):
            header_status = line.split(":", 1)[1].strip()
        elif line.startswith("Completeness history:"):
            completeness = line.split(":", 1)[1].strip()
    entries = re.findall(r"^- (D\d+) \[([^\]]+)\]", text, re.MULTILINE)
    opens = [d for d, st in entries if st.strip() == "OPEN"]
    timeline = [part.strip() for part in completeness.split("→") if part.strip()]
    return {"path": str(decisions_path), "status": header_status or "unknown",
            "entries": len(entries), "open": len(opens),
            "completeness": timeline}


def parse_open_questions(spec_dir):
    path = Path(spec_dir) / "open-questions.md"
    if not path.is_file():
        return 0, False
    text = _read_text(path, "open-questions")
    items = [ln for ln in text.splitlines()
             if ln.strip() and not ln.strip().startswith("#")]
    return len(items), True


def parse_acceptance(spec_dir):
    path = Path(spec_dir) / "acceptance-flows.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(_read_text(path, "acceptance mapping"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"cannot parse acceptance mapping {str(path)!r}: {exc}")
    cases = data.get("cases") if isinstance(data, dict) else None
    if not isinstance(cases, list):
        raise ValueError("acceptance mapping needs a cases list")
    counts = {"manual": 0, "flow": 0, "waived": 0}
    for case in cases:
        if isinstance(case, dict) and case.get("kind") in counts:
            counts[case["kind"]] += 1
    return counts


def parse_handoff(path):
    text = _read_text(path, "handoff")
    fields = {}
    for line in text.splitlines():
        m = re.match(r"^- ([^:]+):\s*(.*)$", line)
        if m:
            fields[m.group(1).strip()] = m.group(2).strip()
    if "Stage and gate status" not in fields:
        raise ValueError("HANDOFF.md needs a Stage and gate status field")
    return fields


def parse_meter_log(path):
    rows, skipped = [], 0
    for raw in _read_text(path, "meter log").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line == "not metered":
            rows.append({"phase": "not metered", "wall_clock_s": "not metered",
                         "tokens": "not metered", "requests": "not metered"})
            continue
        try:
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise ValueError
            phase = obj["phase"]
            wall = obj["wall_clock_s"]
            if not isinstance(phase, str) or not phase.strip():
                raise ValueError
            if wall == "not metered":
                wall_val = "not metered"
            elif (isinstance(wall, bool) or not isinstance(wall, (int, float))
                  or not math.isfinite(float(wall)) or wall < 0):
                raise ValueError
            else:
                wall_val = wall
            vals = {}
            for key in ("tokens", "requests"):
                val = obj.get(key, "not metered")
                if val == "not metered":
                    vals[key] = "not metered"
                elif isinstance(val, int) and not isinstance(val, bool) and val >= 0:
                    vals[key] = str(val)
                else:
                    raise ValueError
            rows.append({"phase": phase.strip(), "wall_clock_s": wall_val,
                         "tokens": vals["tokens"], "requests": vals["requests"]})
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            skipped += 1
    return rows, skipped


def parse_gate_log(path):
    by_gate, skipped = {}, 0
    for raw in _read_text(path, "gate log").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise ValueError
            gate = obj["gate"]
            elapsed = obj["elapsed_s"]
            code = obj["exit"]
            if not isinstance(gate, str) or not gate:
                raise ValueError
            if isinstance(elapsed, bool) or not isinstance(elapsed, (int, float)) \
                    or not math.isfinite(float(elapsed)) or elapsed < 0:
                raise ValueError
            if not isinstance(code, int) or isinstance(code, bool):
                raise ValueError
            tokens = requests = None
            for key in ("tokens", "requests"):
                if key in obj:
                    val = obj[key]
                    if isinstance(val, bool) or not isinstance(val, int) or val < 0:
                        raise ValueError
                    if key == "tokens":
                        tokens = val
                    else:
                        requests = val
        except (ValueError, KeyError, TypeError, json.JSONDecodeError):
            skipped += 1
            continue
        row = by_gate.setdefault(gate, {"count": 0, "passes": 0, "total_s": 0.0,
                                        "tokens_total": 0, "requests_total": 0,
                                        "metered_entries": 0, "fully_metered": 0})
        row["count"] += 1
        row["passes"] += 1 if code == 0 else 0
        row["total_s"] += float(elapsed)
        row["tokens_total"] += tokens or 0
        row["requests_total"] += requests or 0
        if tokens is not None or requests is not None:
            row["metered_entries"] += 1
        if tokens is not None and requests is not None:
            row["fully_metered"] += 1
    summary = []
    for gate in sorted(by_gate):
        row = by_gate[gate]
        summary.append({
            "gate": gate, "count": row["count"],
            "total_s": round(row["total_s"], 3),
            "pass_rate": round(row["passes"] / row["count"], 4),
            "tokens_total": row["tokens_total"],
            "requests_total": row["requests_total"],
            "metered_entries": row["metered_entries"],
            "fully_metered": row["fully_metered"],
        })
    return summary, skipped


def _cell(value):
    return " ".join(str(value).splitlines()).replace("|", "\\|")


def _meta_line(fields, key, default="not recorded"):
    value = fields.get(key, default)
    return value if value else default


def build_report(report, spec_dir, handoff, gate_log, meter_log, project, date_str, force):
    try:
        version = skill_version()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    try:
        if not DATE_RE.match(date_str):
            raise ValueError
        datetime.date.fromisoformat(date_str)
    except ValueError:
        print(f"ERROR: --date needs YYYY-MM-DD, got {date_str!r}", file=sys.stderr)
        return 2
    spec_path = Path(spec_dir) / "spec.md"
    dec_path = Path(spec_dir) / "decisions.md"
    try:
        spec = parse_spec(spec_path)
        decisions = parse_decisions(dec_path)
        oq_count, _oq_present = parse_open_questions(spec_dir)
        acceptance = parse_acceptance(spec_dir)
        handoff_fields = parse_handoff(handoff)
        meter_rows, meter_skipped = ([], 0)
        gate_rows, gate_skipped = ([], 0)
        if meter_log:
            meter_rows, meter_skipped = parse_meter_log(meter_log)
        if gate_log:
            gate_rows, gate_skipped = parse_gate_log(gate_log)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if meter_skipped:
        print(f"warning: skipped {meter_skipped} malformed meter log line(s)",
              file=sys.stderr)
    if gate_skipped:
        print(f"warning: skipped {gate_skipped} malformed gate log line(s)",
              file=sys.stderr)
    if not project:
        project = Path(spec_dir).resolve().parent.name or "unspecified"
    lines = [
        "# TAM Final Report",
        "",
        f"- Project: {project}",
        f"- TAM version: {version}",
        f"- Report date: {date_str}",
        f"- Lane: {_meta_line(handoff_fields, 'Lane')}",
        f"- Risk tier: {_meta_line(handoff_fields, 'Risk tier')}",
        f"- Spec status: {spec['status']}",
        f"- Contract SHA-256: {spec['sha256']}",
        "",
        "## Run summary",
        f"- Stage and gate status: {_meta_line(handoff_fields, 'Stage and gate status')}",
        f"- Baseline pin: {_meta_line(handoff_fields, 'Baseline pin')}",
        f"- Last updated: {_meta_line(handoff_fields, 'Last updated')}",
        f"- Environment: {_meta_line(handoff_fields, 'Environment facts')}",
        "",
        "## Contract state",
        f"- Spec: `{spec['path']}` ({spec['status']})",
        f"- Revision: {spec['revision']}",
        f"- Decisions: {decisions['entries']} total, {decisions['open']} OPEN",
        f"- Acceptance criteria: {len(spec['acs'])}",
    ]
    if acceptance is None:
        lines.append("- Acceptance mapping: not mapped")
    else:
        lines.append("- Acceptance mapping: "
                     f"manual {acceptance['manual']}, flow {acceptance['flow']}, "
                     f"waived {acceptance['waived']}")
    lines += [
        f"- Open questions: {oq_count}",
        f"- Contract SHA-256: `{spec['sha256']}`",
        "",
        "## Meter timeline",
        "",
        "### Context completeness",
    ]
    if decisions["completeness"]:
        lines += [f"- {_cell(step)}" for step in decisions["completeness"]]
    else:
        lines.append("- not recorded")
    lines += [
        "",
        "### Phase metering",
    ]
    if meter_rows:
        lines += ["| phase | wall_clock_s | tokens | requests |",
                  "|---|---|---|---|"]
        for row in meter_rows:
            lines.append(f"| {_cell(row['phase'])} | {row['wall_clock_s']} | "
                         f"{row['tokens']} | {row['requests']} |")
    else:
        lines.append("- not metered (no phase meter log entries)")
    lines += [
        "",
        "### Gate timing",
    ]
    if gate_rows:
        lines += ["| gate | count | total_s | pass_rate | tokens_total | "
                  "requests_total | metered_entries |",
                  "|---|---|---|---|---|---|---|"]
        for row in gate_rows:
            lines.append(f"| {_cell(row['gate'])} | {row['count']} | "
                         f"{row['total_s']} | {row['pass_rate']} | "
                         f"{row['tokens_total']} | {row['requests_total']} | "
                         f"{row['metered_entries']} |")
    else:
        lines.append("- not metered (no gate log entries)")
    phase_tokens = sum(int(r["tokens"]) for r in meter_rows
                       if r["tokens"] != "not metered")
    phase_requests = sum(int(r["requests"]) for r in meter_rows
                         if r["requests"] != "not metered")
    phase_metered = sum(1 for r in meter_rows
                        if r["tokens"] != "not metered" or r["requests"] != "not metered")
    phase_full = sum(1 for r in meter_rows
                     if r["tokens"] != "not metered" and r["requests"] != "not metered")
    gate_entries = sum(g["count"] for g in gate_rows)
    gate_tokens = sum(g["tokens_total"] for g in gate_rows)
    gate_requests = sum(g["requests_total"] for g in gate_rows)
    gate_metered = sum(g["metered_entries"] for g in gate_rows)
    gate_full = sum(g["fully_metered"] for g in gate_rows)
    total_entries = len(meter_rows) + gate_entries
    total_metered = phase_metered + gate_metered
    if total_entries == 0 or total_metered == 0:
        meter_status = "not metered"
    elif (meter_rows and gate_entries and phase_full == len(meter_rows)
          and gate_full == gate_entries):
        meter_status = "metered"
    else:
        meter_status = "partial"
    lines += [
        "",
        f"- Phase metering summary: entries {len(meter_rows)}, tokens_total {phase_tokens}, "
        f"requests_total {phase_requests}, metered_entries {phase_metered}",
        f"- Gate metering summary: entries {gate_entries}, tokens_total {gate_tokens}, "
        f"requests_total {gate_requests}, metered_entries {gate_metered}",
        f"- Metering status: {meter_status}",
        "",
        "## Open loops",
        _meta_line(handoff_fields, "Open loops", "none recorded"),
        "",
        "## Next brief",
        _meta_line(handoff_fields, "Next brief", "none recorded"),
        "",
        "## Evidence",
        f"- Spec: `{spec['path']}`",
        f"- Decisions: `{decisions['path']}`",
        f"- Handoff: `{handoff}`",
        f"- Gate log: {f'`{gate_log}`' if gate_log else 'not provided'}",
        f"- Meter log: {f'`{meter_log}`' if meter_log else 'not provided'}",
        f"- Handoff gate receipts: {_meta_line(handoff_fields, 'Gate receipts')}",
        "",
    ]
    lines_text = "\n".join(lines)
    secret_failures = _secret_failures(lines)
    if secret_failures:
        print("ERROR: refusing to write report containing secret material", file=sys.stderr)
        for failure in secret_failures:
            print(f"  - {failure}", file=sys.stderr)
        return 2
    target = Path(report)
    if target.exists() and not force:
        print(f"ERROR: refusing to overwrite {report} without --force",
              file=sys.stderr)
        return 2
    try:
        os.makedirs(target.resolve().parent, exist_ok=True)
        target.write_text(lines_text, encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: cannot write final report {report!r}: {exc}", file=sys.stderr)
        return 2
    print(f"wrote: {report}")
    return 0


def _secret_failures(lines):
    failures = []
    for lineno, line in enumerate(lines, 1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                failures.append(
                    f"report appears to contain secret material ({label}) at line {lineno}")
                break
    return failures


def validate_report(text):
    failures = _secret_failures(text.splitlines())
    head = text.split("\n## ", 1)[0]
    fields = {}
    for line in head.splitlines():
        m = re.match(r"^- ([^:]+):\s*(.*)$", line)
        if m:
            fields[m.group(1).strip()] = m.group(2).strip()
    for key in REQUIRED_META:
        if key not in fields:
            failures.append(f"missing metadata field: {key}")
            continue
        val = fields[key]
        if not val or PLACEHOLDER_RE.search(val):
            failures.append(f"metadata field {key} needs a filled non-placeholder value")
            continue
        if key == "TAM version" and not VERSION_RE.match(val):
            failures.append("TAM version must be X.Y.Z")
        if key == "Report date":
            ok = bool(DATE_RE.match(val))
            if ok:
                try:
                    datetime.date.fromisoformat(val)
                except ValueError:
                    ok = False
            if not ok:
                failures.append("Report date must be a real YYYY-MM-DD date")
        if key == "Contract SHA-256" and not SHA_RE.match(val):
            failures.append("Contract SHA-256 must be 64 lowercase hex chars")
    headings = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line.strip()
            headings.setdefault(current, [])
            continue
        if current is not None:
            headings[current].append(line)
    for heading in REQUIRED_SECTIONS:
        if heading not in headings:
            failures.append(f"missing required section: {heading}")
            continue
        body = [ln.strip() for ln in headings[heading]
                if ln.strip() and not ln.strip().startswith("<!--")]
        if not body or all(re.fullmatch(r"[-|: ]+", ln) for ln in body):
            failures.append(f"section {heading} lacks content")
    return failures


def check_report(report):
    try:
        text = Path(report).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ERROR: cannot read final report {report!r}: {exc}", file=sys.stderr)
        return 2
    failures = validate_report(text)
    if failures:
        print(f"final report FAILED: {report}", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    print(f"final report ok: {report}")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if not argv:
        print("ERROR: usage: final-report.py build|check|selftest ...", file=sys.stderr)
        return 2
    verb, rest = argv[0], argv[1:]
    if verb in ("selftest", "--selftest"):
        if rest:
            print("ERROR: selftest takes no arguments", file=sys.stderr)
            return 2
        return selftest()
    if verb == "check":
        if len(rest) != 1 or rest[0].startswith("-"):
            print("ERROR: usage: final-report.py check REPORT", file=sys.stderr)
            return 2
        return check_report(rest[0])
    if verb == "build":
        report = spec_dir = handoff = gate_log = meter_log = None
        project = None
        date_str = datetime.date.today().isoformat()
        force = False
        i = 0
        value_opts = ("--spec-dir", "--handoff", "--gate-log", "--meter-log",
                      "--project", "--date")
        while i < len(rest):
            tok = rest[i]
            matched = None
            for opt in value_opts:
                if tok == opt or tok.startswith(opt + "="):
                    matched = opt
                    break
            if tok == "--force":
                force = True
                i += 1
            elif matched:
                if "=" in tok:
                    val = tok.split("=", 1)[1]
                    i += 1
                else:
                    if i + 1 >= len(rest):
                        print(f"ERROR: {matched} needs a value", file=sys.stderr)
                        return 2
                    val = rest[i + 1]
                    i += 2
                if matched == "--spec-dir":
                    spec_dir = val
                elif matched == "--handoff":
                    handoff = val
                elif matched == "--gate-log":
                    gate_log = val
                elif matched == "--meter-log":
                    meter_log = val
                elif matched == "--project":
                    project = val
                else:
                    date_str = val
            elif tok.startswith("--"):
                print(f"ERROR: unknown option {tok}", file=sys.stderr)
                return 2
            elif report is None:
                report = tok
                i += 1
            else:
                print("ERROR: too many positional arguments", file=sys.stderr)
                return 2
        if report is None or not spec_dir or not handoff:
            print("ERROR: usage: final-report.py build REPORT --spec-dir DIR "
                  "--handoff FILE [options]", file=sys.stderr)
            return 2
        return build_report(report, spec_dir, handoff, gate_log, meter_log,
                            project, date_str, force)
    print(f"ERROR: unknown verb {verb!r}", file=sys.stderr)
    return 2


def _run(args):
    import subprocess
    return subprocess.run([sys.executable, os.path.abspath(__file__)] + args,
                          capture_output=True, text=True, check=False)


def selftest():
    checks = 0
    failures = []

    def check(cond, label):
        nonlocal checks
        checks += 1
        if not cond:
            failures.append(label)

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        spec_dir = os.path.join(td, "spec")
        os.makedirs(spec_dir)
        sha_spec = (
            "# Demo Spec\n\n"
            "| Status | FROZEN (revision 3) |\n"
            "| Decisions | 4 (D1 to D4), 1 OPEN |\n\n"
            "## 7. Acceptance Criteria\n\n"
            "- AC-1. First criterion. (D1)\n"
            "- AC-2. Second criterion. (D2)\n\n"
            "## 8. Performance Targets\n")
        open(os.path.join(spec_dir, "spec.md"), "w", encoding="utf-8").write(sha_spec)
        dec_text = (
            "# Decisions\n\n"
            "Project: Demo\n"
            "Skill version: 9.9.9\n"
            "Completeness history: seed → R1 100% → R2 100%\n"
            "Status: FROZEN\n\n"
            "- D1 [DECIDED] First decision. — source: seed\n"
            "- D2 [DECIDED] Second decision. — source: seed\n"
            "- D3 [DECIDED] Third decision. — source: seed\n"
            "- D4 [DECIDED] Fourth decision. — source: seed\n")
        open(os.path.join(spec_dir, "decisions.md"), "w", encoding="utf-8").write(dec_text)
        open(os.path.join(spec_dir, "open-questions.md"), "w", encoding="utf-8").write("# OQ\n")
        mapping = {"tool": "ac-mapping/1", "cases": [
            {"ac": "AC-1", "kind": "flow", "flow": "flows/ac-1.json"},
            {"ac": "AC-2", "kind": "manual", "reason": "manual check"}]}
        open(os.path.join(spec_dir, "acceptance-flows.json"), "w",
             encoding="utf-8").write(json.dumps(mapping))
        handoff = os.path.join(td, "HANDOFF.md")
        open(handoff, "w", encoding="utf-8").write(
            "# HANDOFF\n\n"
            "- Lane: `greenfield`\n"
            "- Risk tier: `Standard`\n"
            "- Stage and gate status: **Stage 9 RELEASED** v1.2.3\n"
            "- Baseline pin: v1.0.0 (`abc1234`)\n"
            "- Gate receipts: `evidence/SELFTEST.txt`\n"
            "- Next brief: Oracle review\n"
            "- Environment facts: linux\n"
            "- Open loops: none\n"
            "- Last updated: 2026-12-27 by demo\n")
        meter = os.path.join(td, "meter.log")
        open(meter, "w", encoding="utf-8").write(
            json.dumps({"phase": "Stage 0", "wall_clock_s": 12,
                        "tokens": "not metered", "requests": "not metered"}) + "\n"
            + json.dumps({"phase": "Stage 2", "wall_clock_s": 30,
                          "tokens": 100, "requests": 4}) + "\n"
            + json.dumps({"phase": "Stage 1", "wall_clock_s": "not metered",
                          "tokens": 50, "requests": "not metered"}) + "\n"
            + "not metered\n"
            + "not json\n")
        gate = os.path.join(td, "gate-times.log")
        open(gate, "w", encoding="utf-8").write(
            json.dumps({"gate": "a", "elapsed_s": 1.0, "exit": 0}) + "\n"
            + json.dumps({"gate": "a", "elapsed_s": 3.0, "exit": 1,
                          "tokens": 50, "requests": 2}) + "\n"
            + json.dumps({"gate": "b", "elapsed_s": 2.0, "exit": 0}) + "\n"
            + "bad line\n")
        out = os.path.join(td, "reports", "final.md")
        bp = _run(["build", out, "--spec-dir", spec_dir, "--handoff", handoff,
                   "--meter-log", meter, "--gate-log", gate,
                   "--project", "Demo", "--date", "2026-12-27"])
        check(bp.returncode == 0 and "wrote:" in bp.stdout,
              "build writes report and creates parent dirs")
        text = open(out, encoding="utf-8").read() if os.path.isfile(out) else ""
        check("- Project: Demo" in text and "- Report date: 2026-12-27" in text,
              "build renders project and date metadata")
        check("- Spec status: FROZEN (revision 3)" in text
              and "- Revision: 3" in text and "- Decisions: 4 total, 0 OPEN" in text
              and "- Acceptance criteria: 2" in text
              and "- Acceptance mapping: manual 1, flow 1, waived 0" in text,
              "build renders contract state and acceptance counts")
        check("- seed" in text and "- R1 100%" in text and "- R2 100%" in text,
              "build renders context completeness meter timeline")
        check("| Stage 0 | 12 | not metered | not metered |" in text
              and "| Stage 2 | 30 | 100 | 4 |" in text
              and "| Stage 1 | not metered | 50 | not metered |" in text
              and "| not metered | not metered | not metered | not metered |" in text,
              "build renders phase metering table preserving not metered fields and lines")
        check("| a | 2 | 4.0 | 0.5 | 50 | 2 | 1 |" in text
              and "| b | 1 | 2.0 | 1.0 | 0 | 0 | 0 |" in text,
              "build aggregates gate timing summary")
        check("- Phase metering summary: entries 4, tokens_total 150, requests_total 4, metered_entries 2" in text
              and "- Gate metering summary: entries 3, tokens_total 50, requests_total 2, metered_entries 1" in text
              and "- Metering status: partial" in text,
              "build summarizes phase/gate metering totals and partial status")
        check("skipped 1 malformed meter log" in bp.stderr
              and "skipped 1 malformed gate log" in bp.stderr,
              "build warns on malformed log lines")
        check("Open loops\nnone" in text and "Next brief\nOracle review" in text,
              "build renders open loops and next brief")
        cp = _run(["check", out])
        check(cp.returncode == 0 and "final report ok:" in cp.stdout,
              "check accepts built report")
        before = open(out, encoding="utf-8").read()
        ow = _run(["build", out, "--spec-dir", spec_dir, "--handoff", handoff,
                   "--date", "2026-12-27"])
        check(ow.returncode == 2 and "refusing to overwrite" in ow.stderr
              and open(out, encoding="utf-8").read() == before,
              "build refuses overwrite without --force")
        no_logs = os.path.join(td, "no-logs.md")
        nl = _run(["build", no_logs, "--spec-dir", spec_dir, "--handoff", handoff,
                   "--date", "2026-12-27", "--force"])
        nl_text = open(no_logs, encoding="utf-8").read() if nl.returncode == 0 else ""
        check(nl.returncode == 0 and "not metered (no phase meter log entries)" in nl_text
              and "not metered (no gate log entries)" in nl_text
              and "- Metering status: not metered" in nl_text,
              "build without logs marks metering not metered")
        bad_report = os.path.join(td, "bad.md")
        open(bad_report, "w", encoding="utf-8").write(
            text.replace("- Report date: 2026-12-27", "- Report date: <date>")
            .replace("## Evidence\n", ""))
        badp = _run(["check", bad_report])
        check(badp.returncode == 1 and "placeholder" in badp.stderr
              and "missing required section" in badp.stderr,
              "check rejects placeholder metadata and missing section")
        check(_run(["check", os.path.join(td, "missing.md")]).returncode == 2,
              "check missing report exits 2")
        bad_date = _run(["build", os.path.join(td, "x.md"), "--spec-dir", spec_dir,
                         "--handoff", handoff, "--date", "bad"])
        missing_spec = _run(["build", os.path.join(td, "x.md"),
                             "--spec-dir", os.path.join(td, "nope"),
                             "--handoff", handoff])
        missing_handoff = _run(["build", os.path.join(td, "x.md"),
                                "--spec-dir", spec_dir,
                                "--handoff", os.path.join(td, "nope.md")])
        missing_log = _run(["build", os.path.join(td, "x.md"),
                            "--spec-dir", spec_dir, "--handoff", handoff,
                            "--meter-log", os.path.join(td, "nope.log")])
        unknown = _run(["build", os.path.join(td, "x.md"), "--bogus"])
        usage = _run([])
        check(bad_date.returncode == 2 and missing_spec.returncode == 2
              and missing_handoff.returncode == 2 and missing_log.returncode == 2
              and unknown.returncode == 2 and usage.returncode == 2,
              "build/CLI error paths exit 2")
        utf = os.path.join(td, "bad-utf8.md")
        with open(utf, "wb") as fh:
            fh.write(b"\xff\xfe\n")
        check(_run(["check", utf]).returncode == 2,
              "check non-UTF-8 report exits 2")
        full_meter = os.path.join(td, "meter-full.log")
        open(full_meter, "w", encoding="utf-8").write(
            json.dumps({"phase": "Stage 0", "wall_clock_s": 10,
                        "tokens": 20, "requests": 2}) + "\n")
        full_gate = os.path.join(td, "gate-full.log")
        open(full_gate, "w", encoding="utf-8").write(
            json.dumps({"gate": "a", "elapsed_s": 1.0, "exit": 0,
                        "tokens": 5, "requests": 1}) + "\n")
        full_out = os.path.join(td, "full.md")
        fb = _run(["build", full_out, "--spec-dir", spec_dir, "--handoff", handoff,
                   "--meter-log", full_meter, "--gate-log", full_gate,
                   "--date", "2026-12-27"])
        full_text = open(full_out, encoding="utf-8").read() if fb.returncode == 0 else ""
        check(fb.returncode == 0 and "- Metering status: metered" in full_text,
              "build marks fully metered logs as metered")
        one_log = os.path.join(td, "one-log.md")
        ob = _run(["build", one_log, "--spec-dir", spec_dir, "--handoff", handoff,
                   "--meter-log", full_meter, "--date", "2026-12-27"])
        one_text = open(one_log, encoding="utf-8").read() if ob.returncode == 0 else ""
        check(ob.returncode == 0 and "- Metering status: partial" in one_text,
              "build marks one-log-only metering as partial")
        secret_tokens = {
            "private_key": "-----BEGIN " + "RSA " + "PRIVATE KEY-----\nfake\n",
            "bearer": "Authorization: " + "Bearer " + "abcdef1234567890",
            "credential": "password=hunter2",
            "github": "ghp_" + "a" * 24,
            "openai": "sk-proj-" + "b" * 20,
            "jwt": "eyJhbGciOiJIUzI1NiJ9."
                   "eyJzdWIiOiIxMjM0NTY3ODkwIn0."
                   "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV",
            "slack": "xoxb-" + "1234567890abcdef",
            "aws": "AKIA" + "IOSFODNN7EXAMPLE",
        }
        for label, token in secret_tokens.items():
            sp = os.path.join(td, f"secret_{label}.md")
            open(sp, "w", encoding="utf-8").write(text.replace(
                "none\n\n## Next brief", f"{token}\n\n## Next brief"))
            check(_run(["check", sp]).returncode == 1,
                  f"check rejects obvious secret pattern: {label}")
        secret_handoff = os.path.join(td, "secret-handoff.md")
        open(secret_handoff, "w", encoding="utf-8").write(
            open(handoff, encoding="utf-8").read().replace(
                "- Open loops: none", "- Open loops: api_key=abcdef123456"))
        secret_out = os.path.join(td, "secret-out.md")
        sb = _run(["build", secret_out, "--spec-dir", spec_dir,
                   "--handoff", secret_handoff, "--date", "2026-12-27"])
        check(sb.returncode == 2 and not os.path.exists(secret_out)
              and "secret material" in sb.stderr,
              "build refuses HANDOFF secret material and writes nothing")
        hp = _run(["--help"])
        check(hp.returncode == 0 and "build" in hp.stdout
              and "check" in hp.stdout and "selftest" in hp.stdout,
              "help documents build/check/selftest")
        sv = _run(["selftest", "extra"])
        check(sv.returncode == 2, "selftest rejects extra arguments")
    if failures:
        print("selftest FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 2
    print(f"selftest ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
