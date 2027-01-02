#!/usr/bin/env python3
"""beta-report.py: optional post-release TAM beta experience report helper.

Usage: beta-report.py new REPORT [--from-handoff FILE] [--date YYYY-MM-DD] [--force]
       beta-report.py check REPORT
       beta-report.py selftest

new writes assets/BETA-REPORT.template.md with the TAM version from SKILL.md
and, when --from-handoff is given, Lane/Risk tier/Contract SHA-256/Release tag
parsed from HANDOFF.md. Parent directories are created; an existing REPORT is
refused unless --force is given. check validates metadata fields, required
section headings, placeholder-free section content, and metering grammar
(each value is a non-negative integer or `not metered`). The report is
optional after Stage 9 release and never gates release.

Exit codes: 0 ok, 1 report validation failed, 2 usage or IO error.
Stdlib only; no new dependency (D289/D290).
"""
import datetime
import os
import re
import sys
from pathlib import Path

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
LANES = ("greenfield", "brownfield-fix", "brownfield-extension",
         "legacy single-file")
TIERS = ("Standard", "Full")
METADATA = (
    "Project", "Lane", "Risk tier", "TAM version", "Report date",
    "Harness/model", "Release/tag", "Contract SHA-256",
)
HEADINGS = (
    "## Run summary", "## What worked", "## Friction and failures",
    "## Metering", "## Suggestions", "## Open loops", "## Evidence",
)
METER_KEYS = ("wall_clock_s", "tokens", "requests")
PLACEHOLDER_RE = re.compile(
    r"<(?:project name|AI harness and model|release tag or n/a|hash or n/a|"
    r"X\.Y\.Z|YYYY-MM-DD|phase|seconds or not metered|count or not metered)[^>]*>"
    r"|<(?:One paragraph|What helped|Stage, symptom|Ranked suggestion|Untested|"
    r"Path or command receipt|greenfield|Standard)[^>]*>"
    r"|\b(?:TBD|fill this)\b", re.IGNORECASE)
PLACEHOLDER_LINE_RE = re.compile(r"^[-*]?\s*<[^>]+>$")
HTML_COMMENT_LINE_RE = re.compile(r"^\s*<!--.*-->\s*$")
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


def template_path():
    return skill_root() / "assets" / "BETA-REPORT.template.md"


def parse_handoff(path):
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise ValueError(f"cannot read handoff {path!r}: {exc}")
    out = {}
    for m in re.finditer(r"(?m)^-\s*(Lane|Risk tier|Contract)\s*:\s*(.+)$", text):
        key, val = m.group(1), m.group(2).strip()
        if key == "Lane":
            lane = val.strip("`").split()[0].strip("`,;")
            if lane in LANES:
                out["Lane"] = lane
        elif key == "Risk tier":
            tier = val.strip("`").split()[0].strip("`,;")
            if tier in TIERS:
                out["Risk tier"] = tier
        else:
            sha = re.search(r"\b([0-9a-f]{64})\b", val)
            if sha:
                out["Contract SHA-256"] = sha.group(1)
    explicit = re.search(
        r"(?m)^-\s*(?:Release/tag|Release|Tag)\s*:\s*(.+)$", text)
    if explicit:
        raw = explicit.group(1).strip().strip("`\"'")
        if raw.lower() == "n/a":
            out["Release/tag"] = "n/a"
        else:
            tag = re.search(r"v\d+\.\d+\.\d+", raw)
            if tag:
                out["Release/tag"] = tag.group(0)
    else:
        stage9 = re.search(
            r"(?m)^-\s*Stage and gate status:.*Stage 9.*RELEASED.*?"
            r"(v\d+\.\d+\.\d+)\b", text)
        fallback = re.search(r"\bv\d+\.\d+\.\d+\b", text)
        pick = stage9 or fallback
        if pick:
            out["Release/tag"] = pick.group(0) if pick.lastindex is None else pick.group(1)
    return out


def render_new(report, handoff, date_str, force):
    try:
        version = skill_version()
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    try:
        tpl = template_path().read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ERROR: cannot read beta-report template: {exc}", file=sys.stderr)
        return 2
    try:
        if not DATE_RE.match(date_str):
            raise ValueError
        datetime.date.fromisoformat(date_str)
    except ValueError:
        print(f"ERROR: --date needs YYYY-MM-DD, got {date_str!r}", file=sys.stderr)
        return 2
    values = {"TAM version": version, "Report date": date_str}
    if handoff:
        try:
            values.update(parse_handoff(handoff))
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    lines = []
    for line in tpl.splitlines():
        m = re.match(r"^- ([A-Za-z0-9/ -]+):\s*(.*)$", line)
        if m and m.group(1) in values:
            lines.append(f"- {m.group(1)}: {values[m.group(1)]}")
        else:
            lines.append(line)
    target = Path(report)
    if target.exists() and not force:
        print(f"ERROR: refusing to overwrite {report} without --force",
              file=sys.stderr)
        return 2
    try:
        parent = target.resolve().parent
        os.makedirs(parent, exist_ok=True)
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: cannot write report {report!r}: {exc}", file=sys.stderr)
        return 2
    print(f"wrote: {report}")
    return 0


def _metadata_block(text):
    head = text.split("\n## ", 1)[0]
    fields = {}
    for line in head.splitlines():
        m = re.match(r"^- ([^:]+):\s*(.*)$", line)
        if m:
            fields[m.group(1).strip()] = m.group(2).strip()
    return fields


def _sections(text):
    out = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line.strip()
            out.setdefault(current, [])
            continue
        if current is not None:
            out[current].append(line)
    return out


def _content_lines(lines):
    return [ln.strip() for ln in lines
            if ln.strip() and not HTML_COMMENT_LINE_RE.match(ln)]


def _valid_meter_value(value):
    v = value.strip()
    return v == "not metered" or bool(re.fullmatch(r"\d+", v))


def validate(text):
    failures = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                failures.append(
                    f"report appears to contain secret material ({label}) at line {lineno}")
                break
    fields = _metadata_block(text)
    for key in METADATA:
        if key not in fields:
            failures.append(f"missing metadata field: {key}")
            continue
        val = fields[key]
        if not val or "<" in val or ">" in val:
            failures.append(f"metadata field {key} needs a filled non-placeholder value")
            continue
        if key == "Lane" and val not in LANES:
            failures.append(f"Lane must be one of {', '.join(LANES)}")
        if key == "Risk tier" and val not in TIERS:
            failures.append(f"Risk tier must be one of {', '.join(TIERS)}")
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
        if key == "Contract SHA-256" and val != "n/a" and not SHA_RE.match(val):
            failures.append("Contract SHA-256 must be 64 lowercase hex chars or n/a")
    sections = _sections(text)
    for heading in HEADINGS:
        if heading not in sections:
            failures.append(f"missing required section: {heading}")
            continue
        body = _content_lines(sections[heading])
        if heading == "## Metering":
            meter_lines = [ln for ln in body if not ln.startswith("<!--")]
            if not meter_lines:
                failures.append("Metering needs at least one phase line")
                continue
            for ln in meter_lines:
                m = re.match(
                    r"^- ([^:]+): wall_clock_s=([^,]+), tokens=([^,]+), requests=(.+)$",
                    ln)
                if not m:
                    failures.append(f"Metering line has bad shape: {ln[:60]}")
                    continue
                phase = m.group(1).strip()
                if not phase or "<" in phase or ">" in phase:
                    failures.append("Metering line needs a filled phase name")
                for label, value in zip(METER_KEYS, m.groups()[1:]):
                    if not _valid_meter_value(value):
                        failures.append(
                            f"Metering {label} must be a non-negative integer or not metered")
        else:
            if not body:
                failures.append(f"section {heading} still lacks filled content")
            elif any(PLACEHOLDER_LINE_RE.match(ln) or PLACEHOLDER_RE.search(ln)
                     for ln in body):
                failures.append(f"section {heading} has an unresolved placeholder")
    return failures


def check_report(report):
    try:
        text = Path(report).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ERROR: cannot read report {report!r}: {exc}", file=sys.stderr)
        return 2
    failures = validate(text)
    if failures:
        print(f"beta report FAILED: {report}", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    print(f"beta report ok: {report}")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if not argv:
        print("ERROR: usage: beta-report.py new|check|selftest ...", file=sys.stderr)
        return 2
    verb, rest = argv[0], argv[1:]
    if verb in ("selftest", "--selftest"):
        if rest:
            print("ERROR: selftest takes no arguments", file=sys.stderr)
            return 2
        return selftest()
    if verb == "check":
        if len(rest) != 1 or rest[0].startswith("-"):
            print("ERROR: usage: beta-report.py check REPORT", file=sys.stderr)
            return 2
        return check_report(rest[0])
    if verb == "new":
        report = None
        handoff = None
        date_str = datetime.date.today().isoformat()
        force = False
        i = 0
        while i < len(rest):
            tok = rest[i]
            if tok in ("--force",):
                force = True
                i += 1
            elif tok == "--from-handoff" or tok.startswith("--from-handoff="):
                if tok == "--from-handoff":
                    if i + 1 >= len(rest):
                        print("ERROR: --from-handoff needs a FILE", file=sys.stderr)
                        return 2
                    handoff = rest[i + 1]
                    i += 2
                else:
                    handoff = tok.split("=", 1)[1]
                    i += 1
            elif tok == "--date" or tok.startswith("--date="):
                if tok == "--date":
                    if i + 1 >= len(rest):
                        print("ERROR: --date needs YYYY-MM-DD", file=sys.stderr)
                        return 2
                    date_str = rest[i + 1]
                    i += 2
                else:
                    date_str = tok.split("=", 1)[1]
                    i += 1
            elif tok.startswith("--"):
                print(f"ERROR: unknown option {tok}", file=sys.stderr)
                return 2
            elif report is None:
                report = tok
                i += 1
            else:
                print("ERROR: too many positional arguments", file=sys.stderr)
                return 2
        if report is None:
            print("ERROR: usage: beta-report.py new REPORT [--from-handoff FILE] "
                  "[--date YYYY-MM-DD] [--force]", file=sys.stderr)
            return 2
        return render_new(report, handoff, date_str, force)
    print(f"ERROR: unknown verb {verb!r}", file=sys.stderr)
    return 2


def _run(args):
    import subprocess
    return subprocess.run([sys.executable, os.path.abspath(__file__)] + args,
                          capture_output=True, text=True, check=False)


def _fill_report(text, **over):
    values = {
        "Project": "Demo App", "Lane": "brownfield-extension",
        "Risk tier": "Standard", "Harness/model": "opencode demo",
        "Release/tag": "v1.2.3", "Contract SHA-256": "a" * 64,
    }
    values.update(over)
    out = []
    for line in text.splitlines():
        m = re.match(r"^- ([A-Za-z0-9/ -]+):\s*(.*)$", line)
        if m and m.group(1) in values:
            out.append(f"- {m.group(1)}: {values[m.group(1)]}")
        else:
            out.append(line)
    body = "\n".join(out)
    body = body.replace("<One paragraph: what was built, stages run, where the run ended.>",
                        "Built a small app through Stages 0-9.")
    body = body.replace("- <What helped, with receipt or path>",
                        "- Handoff kept context tight (`HANDOFF.md`).")
    body = body.replace('- <Stage, symptom, workaround, receipt or path; write "none" if none>',
                        "- Stage 7 selector drift; fixed in flow file.")
    body = body.replace("- <phase>: wall_clock_s=<seconds or not metered>, tokens=<count or not metered>, requests=<count or not metered>",
                        "- Stage 0: wall_clock_s=12, tokens=not metered, requests=not metered")
    body = body.replace("- <Ranked suggestion for TAM: must-fix | should-fix | nice; with reason>",
                        "- should-fix: document one more parity trap.")
    body = body.replace('- <Untested, unmet, or unsecured item; write "none" if none>',
                        "- Physical-device breadth remains open.")
    body = body.replace("- <Path or command receipt backing the claims>",
                        "- `evidence/sweep.log`")
    return body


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
        handoff = os.path.join(td, "HANDOFF.md")
        sha = "b" * 64
        with open(handoff, "w", encoding="utf-8") as fh:
            fh.write("# HANDOFF\n\n"
                     "- Lane: `brownfield-extension` (demo)\n"
                     "- Risk tier: `Standard`\n"
                     f"- Contract: `spec/spec.md` - SHA-256: `{sha}`\n"
                     "- Baseline pin: v0.9.0 (older release)\n"
                     "- Stage and gate status: **Stage 9 RELEASED** v1.2.3\n")
        out = os.path.join(td, "reports", "beta-report.md")
        np = _run(["new", out, "--from-handoff", handoff,
                   "--date", "2026-12-27"])
        check(np.returncode == 0 and "wrote:" in np.stdout,
              "new writes report and creates parent dirs")
        text = open(out, encoding="utf-8").read() if os.path.isfile(out) else ""
        check("2026-12-27" in text and version_ok(text),
              "new prefills SKILL version and --date")
        check("- Lane: brownfield-extension" in text
              and "- Risk tier: Standard" in text
              and sha in text and "- Release/tag: v1.2.3" in text,
              "new prefills HANDOFF lane/tier/contract/tag")
        check("- Project: <project name>" in text,
              "new leaves unknown metadata as placeholders")
        cp = _run(["check", out])
        check(cp.returncode == 1 and "beta report FAILED" in cp.stderr,
              "check rejects scaffold with placeholders")
        before = open(out, encoding="utf-8").read()
        ow = _run(["new", out, "--date", "2026-12-27"])
        check(ow.returncode == 2 and "refusing to overwrite" in ow.stderr
              and open(out, encoding="utf-8").read() == before,
              "new refuses overwrite without --force")
        fd = _run(["new", out, "--date", "2026-12-27", "--force"])
        check(fd.returncode == 0, "new --force overwrites report")
        good = os.path.join(td, "good.md")
        open(good, "w", encoding="utf-8").write(_fill_report(text))
        gp = _run(["check", good])
        check(gp.returncode == 0 and "beta report ok:" in gp.stdout,
              "check accepts filled report")
        variants = [
            ("invalid lane", _fill_report(text, Lane="bad-lane")),
            ("invalid tier", _fill_report(text, **{"Risk tier": "Tier 9"})),
            ("invalid date", _fill_report(text, **{"Report date": "2026-13-40"})),
            ("placeholder metadata", _fill_report(text, **{"Harness/model": "<model>"})),
            ("bad metering", _fill_report(text).replace(
                "tokens=not metered", "tokens=estimated 100")),
            ("bad metering shape", _fill_report(text).replace(
                "- Stage 0: wall_clock_s=12, tokens=not metered, requests=not metered",
                "- Stage 0 wall clock missing")),
            ("missing section", _fill_report(text).replace("## Evidence\n", "")),
            ("unfilled section", _fill_report(text).replace(
                "- should-fix: document one more parity trap.",
                "- <Ranked suggestion for TAM: must-fix | should-fix | nice; with reason>")),
            ("inline placeholder", _fill_report(text).replace(
                "Built a small app through Stages 0-9.",
                "Built <fill this> at Stage 9.")),
            ("secret content", _fill_report(text).replace(
                "Built a small app through Stages 0-9.",
                "Built a small app with api_key=abcdef1234567890.")),
        ]
        for label, body in variants:
            path = os.path.join(td, label.replace(" ", "_") + ".md")
            open(path, "w", encoding="utf-8").write(body)
            rp = _run(["check", path])
            check(rp.returncode == 1, f"check rejects {label}")
        meter_ok = _fill_report(text).replace(
            "- Stage 0: wall_clock_s=12, tokens=not metered, requests=not metered",
            "- Stage 0: wall_clock_s=not metered, tokens=0, requests=4")
        mok = os.path.join(td, "meter_ok.md")
        open(mok, "w", encoding="utf-8").write(meter_ok)
        check(_run(["check", mok]).returncode == 0,
              "check accepts not metered and numeric metering values")
        miss = _run(["check", os.path.join(td, "missing.md")])
        dirt = _run(["check", td])
        check(miss.returncode == 2 and dirt.returncode == 2,
              "check missing/unreadable report exits 2")
        bad_date = _run(["new", os.path.join(td, "x.md"), "--date", "bogus"])
        compact_date = _run(["new", os.path.join(td, "x.md"),
                             "--date", "20261227"])
        no_handoff = _run(["new", os.path.join(td, "x.md"),
                           "--from-handoff", os.path.join(td, "nope.md")])
        unknown = _run(["new", os.path.join(td, "x.md"), "--bogus"])
        usage = _run([])
        check(bad_date.returncode == 2 and compact_date.returncode == 2
              and not os.path.exists(os.path.join(td, "x.md"))
              and no_handoff.returncode == 2
              and unknown.returncode == 2 and usage.returncode == 2,
              "new/CLI usage errors exit 2")
        bad_utf = os.path.join(td, "bad-utf8.md")
        with open(bad_utf, "wb") as fh:
            fh.write(b"\xff\xfe\n")
        bad_handoff = os.path.join(td, "bad-handoff.md")
        with open(bad_handoff, "wb") as fh:
            fh.write(b"\xff\xfe\n")
        utf_report = _run(["check", bad_utf])
        utf_handoff = _run(["new", os.path.join(td, "y.md"),
                            "--from-handoff", bad_handoff])
        check(utf_report.returncode == 2 and utf_handoff.returncode == 2,
              "non-UTF-8 report/handoff exits 2")
        hp = _run(["--help"])
        check(hp.returncode == 0 and "new" in hp.stdout
              and "check" in hp.stdout and "selftest" in hp.stdout,
              "help documents new/check/selftest")
        sv = _run(["selftest", "extra"])
        check(sv.returncode == 2, "selftest rejects extra arguments")
        legit = _fill_report(text).replace(
            "Built a small app through Stages 0-9.",
            "Built a small app; could not fill in the password field, used "
            "`python3 tool.py <input>` instead.")
        legit_p = os.path.join(td, "legit.md")
        open(legit_p, "w", encoding="utf-8").write(legit)
        check(_run(["check", legit_p]).returncode == 0,
              "check accepts legitimate fill-in prose and inline commands")
        explicit_handoffs = [
            ("backticked-release",
             "# HANDOFF\n\n- Baseline pin: v0.9.0\n"
             "- Release/tag: `v2.3.4`\n- Stage and gate status: Stage 9 RELEASED v9.9.9\n",
             "- Release/tag: v2.3.4"),
            ("na-release",
             "# HANDOFF\n\n- Baseline pin: v0.9.0\n- Release/tag: n/a\n",
             "- Release/tag: n/a"),
        ]
        for label, body, expected in explicit_handoffs:
            hp_file = os.path.join(td, label + "-handoff.md")
            open(hp_file, "w", encoding="utf-8").write(body)
            out_file = os.path.join(td, label + "-report.md")
            rp = _run(["new", out_file, "--from-handoff", hp_file,
                       "--date", "2026-12-27"])
            got = open(out_file, encoding="utf-8").read() if rp.returncode == 0 else ""
            check(rp.returncode == 0 and expected in got,
                  f"parse_handoff explicit release handling: {label}")
        secret_fixtures = {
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
        for label, token in secret_fixtures.items():
            sp = os.path.join(td, f"secret_{label}.md")
            open(sp, "w", encoding="utf-8").write(_fill_report(text).replace(
                "Built a small app through Stages 0-9.",
                f"Built a small app with {token}."))
            check(_run(["check", sp]).returncode == 1,
                  f"check rejects obvious secret pattern: {label}")
    if failures:
        print("selftest FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 2
    print(f"selftest ok ({checks} checks)")
    return 0


def version_ok(text):
    try:
        version = skill_version()
    except ValueError:
        return False
    return f"- TAM version: {version}" in text


if __name__ == "__main__":
    sys.exit(main())
