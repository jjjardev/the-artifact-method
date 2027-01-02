#!/usr/bin/env python3
"""spec-diff.py: check a spec amendment against its decision log.

Makes the Freeze/amendment Law mechanical (Stage 8): after an amendment
decision is written, show what changed, map each D<nn> to the spec sections
that cite it, and refuse to call the spec re-frozen while citations dangle,
an in-scope amendment is uncited, or a FROZEN spec still relies on an OPEN
decision.

Usage: spec-diff.py [SPEC_DIR] [--since N] [--snapshot FILE] [--save-snapshot FILE]
                    [--allow-open N,N] [--allow-uncited N,N] [--strict] [--json]
       spec-diff.py selftest

SPEC_DIR holds decisions.md and spec.md (default ./spec).
--since N       focus on decisions numbered greater than N (D66 or 66).
--snapshot F    compare against a saved freeze snapshot (beats --since).
--save-snapshot F  write the current state as the new baseline.
--allow-open N,N    tolerate specific OPEN decisions cited under a waiver.
--allow-uncited N,N suppress known meta decisions never cited normatively.
--strict        turn every warning into a failure.

Exit codes: 0 pass, 1 violation, 2 usage/IO error.
"""

import hashlib
import json
import os
import re
import sys

DEC_RE = re.compile(r"^- (D(\d+)) \[([^\]]+)\] (.*)$")
CITE_RE = re.compile(r"\bD(\d+)\b")
STATUS_HEADER_RE = re.compile(r"^\|\s*Status\s*\|\s*(.+?)\s*\|")
REVISION_RE = re.compile(r"revision\s+(\d+)", re.IGNORECASE)
INDEX_SECTIONS = ("locked decisions", "open questions")


def _status_waived(status):
    """True only for a clean in-place waived/resolved status.

    The ONE canonical legacy form, identical in verify-spec-outputs.sh:
    exactly `OPEN→WAIVED` or `OPEN→RESOLVED` (unicode arrow, uppercase).
    Negated lookalikes ("OPEN - WAIVER DENIED", "OPEN NOT WAIVED") and
    near forms ("OPEN->WAIVED", bare "WAIVED") are still OPEN — an earlier
    lenient regex here let trios pass spec-diff and fail the verifier.
    """
    return status.strip() in ("OPEN→WAIVED", "OPEN→RESOLVED")


def is_open(status):
    s = status.strip().upper()
    return s.startswith("OPEN") and not _status_waived(status)


def _unfenced_lines(text):
    """Yield active lines with fenced code blocks removed (D149)."""
    fence = None  # opening fence run ("```", "````", "~") while inside a block
    for line in text.splitlines():
        stripped = line.strip()
        fm = re.match(r"(`{3,}|~{3,})", stripped)
        marker = fm.group(1) if fm else None
        if marker:
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
            continue
        if not fence:
            yield line


def parse_decisions(text):
    decisions = {}
    order = []
    duplicates = []
    for line in _unfenced_lines(text):
        stripped = line.strip()
        m = DEC_RE.match(stripped)
        if m:
            num = int(m.group(2))
            if num in decisions and num not in duplicates:
                duplicates.append(num)
            decisions[num] = {"status": m.group(3).strip(),
                              "text": m.group(4).strip()}
            order.append(num)
    return decisions, order, duplicates


def parse_spec(text):
    status, revision = "", 0
    citations = {}  # num -> [(section, line_no)]
    section = "Preamble"
    seen_heading = False
    for i, line in enumerate(_unfenced_lines(text), 1):
        stripped = line.strip()
        if line.startswith("## "):
            seen_heading = True
            section = re.sub(r"^##\s+(?:\d+\.\s*)?", "", line).strip()
            continue
        if not seen_heading and not status:
            m = STATUS_HEADER_RE.match(line.strip())
            if m:
                status = m.group(1)
                rev = REVISION_RE.search(status)
                if rev:
                    revision = int(rev.group(1))
        # Header-table rows are metadata, not normative citations: the
        # template's Decisions row "(D1 to D<nn>)" must not count as citing
        # the maximum decision. Genuine preamble prose still counts.
        if re.match(r"\|\s*(Artifact|Date|Status|Decisions|Completeness at draft|Skill version|Author)\s*\|", stripped):
            continue
        # Preamble citations count too: a normative statement before the
        # first heading must not escape traceability (section stays None).
        for m in CITE_RE.finditer(line):
            citations.setdefault(int(m.group(1)), []).append((section, i))
    return status, revision, citations


def normative(sections):
    return [s for s in sections
            if not any(k in s.lower() for k in INDEX_SECTIONS)]


def waiver_map(decisions):
    """Map waived decision numbers via append-only waiver decisions.

    Canonical waiver form (SKILL.md Freeze Gate): the OPEN entry stays
    untouched; a LATER, non-OPEN decision whose text says "waiver for D<n>"
    waives D<n> (negated forms like "waiver for D1 rejected" do not).
    An OPEN decision cannot waive anything. Decisions whose own status
    is OPEN->WAIVED also count as waived (legacy in-place form).
    Returns (waived_numbers, waiver_numbers).
    """
    waived, waivers = set(), set()
    neg_after = re.compile(
        r"\b(reject\w*|denied|refus\w*|declin\w*|revok\w*|withdraw\w*|"
        r"rescind\w*|unapproved|ungranted|cancel\w*|abandon\w*|postpon\w*|"
        r"invalid|void|expir\w*|laps\w*|supersed\w*|fail\w*|reopen\w*|"
        r"not granted|not approved|not yet granted|never granted|"
        r"never approved|still open|remains open)\b", re.IGNORECASE)
    for n, d in decisions.items():
        status = d["status"].upper()
        if status.startswith("OPEN") and _status_waived(d["status"]):
            waived.add(n)
            continue
        if status.startswith("OPEN"):
            continue  # an OPEN decision never waives itself or others
        text = d["text"]
        # Canonical multi-target form: "waiver for D<a>, D<b> and D<c>"
        for m in re.finditer(r"waiv\w*\s+for\s+((?:D\d+(?:\s*(?:,|and)\s*D\d+)*))", text, re.IGNORECASE):
            # Negation in the same clause before "waiver" ("This is not a
            # waiver for D1", "No formal waiver for D1") defeats the match.
            # Fail-closed: any negation word in the clause skips the waiver.
            clause_start = max(text.rfind(". ", 0, m.start()),
                               text.rfind("; ", 0, m.start()))
            # NOTE: ": " is deliberately NOT a clause boundary — "Denied:
            # waiver for D1" must keep its negation in the clause.
            clause = text[clause_start + 1:m.start()]
            if re.search(r"\b(no|not|never|rejected|denied|declin\w*|refus\w*|revok\w*|"
                         r"withdraw\w*|unapproved|ungranted|rescind\w*)\b", clause, re.IGNORECASE):
                continue
            # Negation anywhere after the target list (not just before the
            # "— source" cut) defeats it: "…was revoked", "…; denied later".
            if neg_after.search(text[m.end():]):
                continue  # "waiver for D1, D2 rejected" / "…finally rejected"
            for tm in re.finditer(r"D(\d+)", m.group(1)):
                target = int(tm.group(1))
                if target >= n:
                    continue  # must be a later decision, not self/earlier
                waived.add(target)
                waivers.add(n)
    return waived, waivers


def load_snapshot(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def build_snapshot(decisions, status, revision, citations):
    return {
        "tool": "spec-diff/1",
        "spec": {"status": status, "revision": revision},
        "decisions": {
            str(n): {
                "status": d["status"],
                "text_sha256": hashlib.sha256(d["text"].encode("utf-8")).hexdigest(),
            }
            for n, d in decisions.items()
        },
        "citations": {str(n): sorted({s for s, _ in rows})
                      for n, rows in citations.items()},
    }


def compare(spec_dir, since, snapshot_path, save_snapshot,
            allow_open, allow_uncited, strict, as_json):
    dec_path = os.path.join(spec_dir, "decisions.md")
    spec_path = os.path.join(spec_dir, "spec.md")
    if not (os.path.isfile(dec_path) and os.path.isfile(spec_path)):
        msg = f"{spec_dir} needs decisions.md and spec.md"
        print(f"ERROR: {msg}", file=sys.stderr)
        if as_json:
            print(json.dumps({"error": msg}, indent=2))
        return 2
    with open(dec_path, encoding="utf-8-sig") as fh:
        decisions, order, duplicates = parse_decisions(fh.read())
    with open(spec_path, encoding="utf-8-sig") as fh:
        status, revision, citations = parse_spec(fh.read())

    snapshot = load_snapshot(snapshot_path) if snapshot_path else None
    if snapshot is not None and not isinstance(snapshot, dict):
        raise ValueError("snapshot must be a JSON object")
    changed = []
    if snapshot:
        snap_decisions = snapshot.get("decisions", {})
        if not isinstance(snap_decisions, dict):
            raise ValueError("snapshot 'decisions' must be an object")
        snap_nums = {int(n) for n in snap_decisions}
        scope = {n for n in decisions if n not in snap_nums}
        removed = sorted(n for n in snap_nums if n not in decisions)
        # The log is append-only: editing a frozen decision's status in place
        # (rather than superseding it with a new entry) is a violation even
        # though the decision number still exists.
        for n in sorted(snap_nums & set(decisions)):
            snap_val = snap_decisions.get(str(n))
            if isinstance(snap_val, dict):
                # Current format: status + text hash (in-place text edits count)
                digest = hashlib.sha256(
                    decisions[n]["text"].encode("utf-8")).hexdigest()
                if (snap_val.get("status") != decisions[n]["status"]
                        or ("text_sha256" in snap_val
                            and snap_val["text_sha256"] != digest)):
                    changed.append(n)
            elif str(snap_val) != decisions[n]["status"]:
                # Legacy format: status string only
                changed.append(n)
    elif since is not None:
        scope = {n for n in decisions if n > since}
        removed = []
    else:
        scope = set(decisions)
        removed = []

    waived, waiver_decisions = waiver_map(decisions)
    fails, warns = [], []
    if not decisions:
        fails.append("decisions.md has no decision entries")
    # Same whitelist as verify-spec-outputs.sh (the governing Freeze Gate):
    # anything else — garbage, lowercase, near-miss waivers — is a failure,
    # never silently treated as decided.
    _valid_status = {"DECIDED", "DELEGATED", "INFERRED", "INHERITED", "OPEN",
                     "OPEN→WAIVED", "OPEN→RESOLVED"}
    for n, d in decisions.items():
        if d["status"] not in _valid_status:
            fails.append(f"D{n} invalid STATUS [{d['status']}]")
    if order and order != list(range(1, len(order) + 1)):
        fails.append("decision numbers not sequential from D1 "
                     f"(got D{order[0]}..D{order[-1]}, {len(order)} entries)")
    # Contract: semicolon-prefixed supersedes clauses point to earlier existing entries (D221).
    for n, d in decisions.items():
        for m in re.finditer(
                r";\s*supersedes:\s*((?:D\d+(?:\s*(?:,|and)\s*D\d+)*))",
                d["text"], re.IGNORECASE):
            for tm in re.finditer(r"D(\d+)", m.group(1)):
                target = int(tm.group(1))
                if target >= n:
                    fails.append(f"D{n} supersedes D{target}, which is not an earlier decision")
                elif target not in decisions:
                    fails.append(f"D{n} supersedes D{target}, which does not exist")
    _legacy_trio = os.path.normpath(spec_dir).replace(os.sep, "/").rstrip("/").endswith("brand/logo-spec")
    for n, d in decisions.items():
        if not ("—" in d["text"] and "source:" in d["text"]) and not (_legacy_trio and "—" in d["text"]):
            fails.append(f"D{n} entry lacks — source: suffix")
    if not status:
        fails.append("spec.md has no Status header row (cannot prove FROZEN state)")
    for n in duplicates:
        fails.append(f"duplicate decision D{n} in decisions.md (append-only log)")
    for n in changed:
        fails.append(
            f"D{n} status changed since snapshot "
            f"({snapshot.get('decisions', {}).get(str(n))!r} -> {decisions[n]['status']!r}); "
            "supersede it with a new decision instead of editing it")
    for n, rows in citations.items():
        if n not in decisions:
            fails.append(f"spec cites D{n}, which is not in decisions.md")

    for n in scope:
        if n in waiver_decisions:
            continue  # waiver decisions are meta: they cite, are not cited
        rows = citations.get(n, [])
        norm = normative([sec for sec, _ in rows])
        if not norm and n not in allow_uncited:
            fails.append(f"D{n} is an in-scope amendment with no normative citation")

    if removed:
        fails.append(f"decisions removed since snapshot (append-only violated): {removed}")

    frozen = bool(re.match(r"FROZEN(\s|\(|$)", status.strip().upper()))
    for n, d in decisions.items():
        if not is_open(d["status"]) or n in waived:
            continue
        rows = citations.get(n, [])
        if normative([sec for sec, _ in rows]) and n not in allow_open:
            if frozen:
                fails.append(f"D{n} is OPEN but cited normatively in a FROZEN spec")
            else:
                warns.append(f"D{n} is OPEN but cited normatively (spec not frozen)")

    for n in dict.fromkeys(order):
        if n in waiver_decisions:
            continue  # waiver decisions cite; they are not cited (meta)
        if n not in scope and not normative([sec for sec, _ in citations.get(n, [])]):
            warns.append(f"D{n} is never cited outside the index")

    if strict and warns:
        fails.extend(warns)
        warns = []

    report = {
        "spec_dir": spec_dir,
        "decisions": f"D{order[0] if order else 0}..D{order[-1] if order else 0}",
        "open": sum(1 for num, d in decisions.items()
                    if is_open(d["status"]) and num not in waived),
        "waived": sorted(waived),
        "spec_status": status,
        "revision": revision,
        "scope": sorted(scope),
        "fails": fails,
        "warns": warns,
    }
    snapshot_not_saved = False
    if save_snapshot:
        if fails:
            # Never baseline a violating state: the next run's scope would
            # silently shrink to nothing.
            snapshot_not_saved = True
            report["snapshot_not_saved"] = "not saved: violations present"
        else:
            parent = os.path.dirname(os.path.abspath(save_snapshot))
            os.makedirs(parent, exist_ok=True)
            with open(save_snapshot, "w", encoding="utf-8") as fh:
                json.dump(build_snapshot(decisions, status, revision, citations),
                          fh, indent=2)
            report["snapshot_saved"] = save_snapshot

    if as_json:
        print(json.dumps(report, indent=2))
    else:
        print(f"spec-diff: {spec_dir}")
        print(f"  decisions.md: {len(decisions)} entries {report['decisions']}, "
              f"{report['open']} OPEN")
        print(f"  spec.md: {status or '?'}")
        if snapshot_path:
            print(f"  snapshot: {snapshot_path}")
        if snapshot_not_saved:
            print(f"  snapshot: NOT saved to {save_snapshot} (violations present)")
        print(f"  scope: {len(scope)} decision(s)"
              + (f" since D{since}" if since is not None and not snapshot else ""))
        for n in sorted(scope):
            norm = normative([sec for sec, _ in citations.get(n, [])])
            cited = ", ".join(sorted(set(norm))) or "(no normative citation)"
            print(f"  D{n} -> {cited}")
        for msg in fails:
            print(f"FAIL  {msg}")
        for msg in warns:
            print(f"WARN  {msg}")
        verdict = "FAIL" if fails else "PASS"
        print(f"\nresult: {verdict} ({len(fails)} failure(s), {len(warns)} warning(s))")
    return 1 if fails else 0


def selftest():
    import contextlib
    import io
    import tempfile

    checks = 0

    def quiet(*a):
        with contextlib.redirect_stdout(io.StringIO()):
            return compare(*a)

    def check(cond, label):
        nonlocal checks
        if not cond:
            raise AssertionError(f"selftest failed: {label}")
        checks += 1

    def fixture(td, decisions, spec):
        os.makedirs(td, exist_ok=True)
        with open(os.path.join(td, "decisions.md"), "w", encoding="utf-8") as fh:
            fh.write(decisions)
        with open(os.path.join(td, "spec.md"), "w", encoding="utf-8") as fh:
            fh.write(spec)
        return td

    header = "| Status | FROZEN (revision 1) |\n\n## 1. Goals\n"
    clean_dec = ("# log\n"
                 "- D1 [DECIDED] a — source: Q1\n"
                 "- D2 [DECIDED] b — source: Q2\n")
    clean_spec = header + "- G-1. goal one. (D1)\n- G-2. goal two. (D2)\n"
    with tempfile.TemporaryDirectory() as td:
        check(quiet(fixture(td, clean_dec, clean_spec), None, None, None,
                       set(), set(), False, False) == 0, "clean passes")
        dangling = header + "- G-1. goal. (D1)\n- G-2. other. (D9)\n"
        check(quiet(fixture(td, clean_dec, dangling), None, None, None,
                       set(), set(), False, False) == 1, "dangling citation fails")
        # Contract: supersedes declarations must be earlier existing decisions (D204).
        sup_ok = ("# log\n- D1 [DECIDED] a — source: Q1\n"
                  "- D2 [DECIDED] b — source: Q2; supersedes: D1\n")
        check(quiet(fixture(td, sup_ok, clean_spec), None, None, None,
                       set(), set(), False, False) == 0,
               "valid supersedes declaration passes")
        sup_early = ("# log\n- D1 [DECIDED] a — source: Q1 supersedes: D2\n"
                     "- D2 [DECIDED] b — source: Q2\n")
        check(quiet(fixture(td, sup_early, clean_spec), None, None, None,
                       set(), set(), False, False) == 0,
               "supersedes requires the semicolon prefix")
        sup_self = "# log\n- D1 [DECIDED] a — source: Q1; supersedes: D1\n"
        check(quiet(fixture(td, sup_self, header + "- G-1. goal. (D1)\n"), None, None, None,
                       set(), set(), False, False) == 1,
               "self supersedes declaration fails")
        sup_missing = ("# log\n- D1 [DECIDED] a — source: Q1\n"
                       "- D2 [DECIDED] b — source: Q2; supersedes: D9\n")
        check(quiet(fixture(td, sup_missing, clean_spec), None, None, None,
                       set(), set(), False, False) == 1,
               "missing supersedes target fails")
        uncited = header + "- G-1. goal. (D1)\n"
        check(quiet(fixture(td, clean_dec, uncited), 1, None, None,
                       set(), set(), False, False) == 1, "uncited amendment fails")
        open_dec = ("# log\n- D1 [OPEN] a — source: Q1\n")
        check(quiet(fixture(td, open_dec, header + "- G-1. goal. (D1)\n"),
                       None, None, None, set(), set(), False, False) == 1,
               "open cited under FROZEN fails")
        open_spec = "| Status | DRAFT (revision 1) |\n\n## 1. Goals\n- G-1. goal. (D1)\n"
        check(quiet(fixture(td, open_dec, open_spec), None, None, None,
                       set(), set(), False, False) == 0, "open cited under DRAFT warns only")
        waived_dec = "# log\n- D1 [OPEN→WAIVED] a — source: Q1\n"
        check(quiet(fixture(td, waived_dec, header + "- G-1. goal. (D1)\n"),
                       None, None, None, set(), set(), False, False) == 0,
               "waived is not OPEN")
        snap = os.path.join(td, "snap.json")
        with open(snap, "w", encoding="utf-8") as fh:
            json.dump({"decisions": {"1": "DECIDED", "2": "DECIDED"}}, fh)
        no_d2 = "# log\n- D1 [DECIDED] a — source: Q1\n"
        check(quiet(fixture(td, no_d2, header + "- G-1. goal. (D1)\n"),
                       None, snap, None, set(), set(), False, False) == 1,
               "removed since snapshot fails")
        # --strict promotes warnings (OPEN cited under DRAFT warns only above)
        check(quiet(fixture(td, open_dec, open_spec), None, None, None,
                       set(), set(), True, False) == 1,
               "strict promotes warnings to failures")
        # Duplicate decision numbers fail
        dup_dec = ("# log\n- D1 [DECIDED] a — source: Q1\n"
                   "- D1 [DECIDED] again — source: Q2\n")
        check(quiet(fixture(td, dup_dec, header + "- G-1. goal. (D1)\n"),
                       None, None, None, set(), set(), False, False) == 1,
               "duplicate decision fails")
        # Snapshot status edit (in-place) fails; not just removals
        with open(snap, "w", encoding="utf-8") as fh:
            json.dump({"decisions": {"1": "DECIDED"}}, fh)
        check(quiet(fixture(td, open_dec, header + "- G-1. goal. (D1)\n"),
                       None, snap, None, set(), set(), False, False) == 1,
               "status edited since snapshot fails")
        # ~~~ fences hide citations like ``` fences do
        fenced = header + "- G-1. goal. (D1)\n- G-2. goal. (D2)\n~~~\n- G-3. hidden. (D9)\n~~~\n"
        check(quiet(fixture(td, clean_dec, fenced), 1, None, None,
                       set(), set(), False, False) == 0,
               "tilde-fenced citation ignored")
        # --save-snapshot must not baseline a violating state
        bad_snap = os.path.join(td, "bad-snap.json")
        rc = quiet(fixture(td, clean_dec, dangling), None, None, bad_snap,
                   set(), set(), False, False)
        check(rc == 1 and not os.path.exists(bad_snap),
               "save-snapshot refused while violations present")
        # Parser: D-prefixed allow lists, missing values are exit 2 not crash
        check(_num_list("D3,4,D10") == {3, 4, 10}, "allow list strips D prefix")
        with contextlib.redirect_stderr(io.StringIO()):
            check(main(["--since"]) == 2, "missing --since value exits 2")
            check(main(["--allow-open", "x"]) == 2, "bad --allow-open exits 2")
            check(main(["--since=5", fixture(td, clean_dec, clean_spec)]) == 0,
                   "--since=N form accepted")
            check(main([fixture(td, clean_dec, clean_spec), "extra-dir"]) == 2,
                   "second positional directory exits 2")
            check(main(["--since", "--json"]) == 2,
                   "flag-like --since value exits 2")
            check(main(["selftest", "extra"]) == 2, "selftest extra arg exits 2")
        # Append-only waiver: OPEN entry untouched, later DECIDED waiver cites it
        waiver_dec = ("# log\n"
                      "- D1 [OPEN] a — source: Q1\n"
                      "- D2 [DECIDED] Freeze waiver for D1 — waived for v1; source: freeze gate\n")
        check(quiet(fixture(td, waiver_dec, header + "- G-1. goal. (D1)\n"),
                       None, None, None, set(), set(), False, False) == 0,
               "append-only waiver decision satisfies FROZEN + uncited checks")
        # Empty decisions log cannot pass
        check(quiet(fixture(td, "# log\n", header + "- G-1. goal. (D1)\n"),
                       None, None, None, set(), set(), False, False) == 1,
               "empty decisions.md fails")
        # Malformed snapshot shapes exit 2 via main, no traceback
        bad_snap2 = os.path.join(td, "list-snap.json")
        with open(bad_snap2, "w", encoding="utf-8") as fh:
            fh.write("[1, 2]")
        with contextlib.redirect_stderr(io.StringIO()):
            check(main([fixture(td, clean_dec, clean_spec),
                         "--snapshot", bad_snap2]) == 2,
                   "list snapshot exits 2")
        # --json shape and snapshot-save success path
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = compare(fixture(td, clean_dec, clean_spec), None, None, None,
                         set(), set(), False, True)
        report = json.loads(out.getvalue())
        check(rc == 0 and report["spec_status"].startswith("FROZEN")
               and report["waived"] == [], "json report shape")
        good_snap = os.path.join(td, "good-snap.json")
        rc = quiet(fixture(td, clean_dec, clean_spec), None, None, good_snap,
                   set(), set(), False, False)
        check(rc == 0 and os.path.exists(good_snap), "save-snapshot success path")
        with open(good_snap, encoding="utf-8") as fh:
            saved = json.load(fh)
        check(saved["decisions"]["1"]["status"] == "DECIDED"
               and "text_sha256" in saved["decisions"]["1"],
               "saved snapshot content (status + text hash)")
        # Waiver strictness: self-waiver, earlier waiver, and rejected waiver
        # must NOT waive an OPEN decision cited under FROZEN.
        open_frozen = header + "- G-1. goal. (D1)\n"
        self_waiver = ("# log\n- D1 [OPEN] Self waiver for D1 - waived here — source: Q1\n")
        check(quiet(fixture(td, self_waiver, open_frozen), None, None, None,
                       set(), set(), False, False) == 1, "OPEN self-waiver does not waive")
        rejected = ("# log\n- D1 [OPEN] a — source: Q1\n"
                    "- D2 [DECIDED] Waiver for D1 rejected; no waiver granted — source: Q2\n")
        check(quiet(fixture(td, rejected, open_frozen), None, None, None,
                       set(), set(), False, False) == 1, "rejected waiver does not waive")
        earlier = ("# log\n- D1 [DECIDED] Waiver for D2 granted early — source: Q1\n"
                   "- D2 [OPEN] b — source: Q2\n")
        check(quiet(fixture(td, earlier, header + "- G-1. goal. (D2)\n"),
                       None, None, None, set(), set(), False, False) == 1,
               "earlier decision cannot waive a later OPEN")
        # Canonical multi-target waiver waives every listed decision
        multi_dec = ("# log\n"
                     "- D1 [OPEN] a — source: Q1\n"
                     "- D2 [OPEN] b — source: Q2\n"
                     "- D3 [DECIDED] Freeze waiver for D1, D2 — waived for v1; source: freeze gate\n")
        multi_spec = header + "- G-1. goal. (D1)\n- G-2. goal. (D2)\n"
        check(quiet(fixture(td, multi_dec, multi_spec), None, None, None,
                       set(), set(), False, False) == 0,
               "multi-target waiver waives all listed decisions")
        # Broader negations must not waive
        for neg_text in ("Waiver for D1 not granted", "Waiver for D1 denied",
                         "Rejected waiver for D1", "No waiver for D1",
                         "Waiver for D1 was discussed at length and finally rejected",
                         "This is not a waiver for D1",
                         "No formal waiver for D1",
                         "Waiver for D1 was revoked",
                         "Waiver for D1 withdrawn before freeze",
                         "Waiver for D1 unapproved",
                         "Waiver for D1 — source: Q2; waiver denied later"):
            neg_dec = ("# log\n- D1 [OPEN] a — source: Q1\n"
                       f"- D2 [DECIDED] {neg_text} — source: Q2\n")
            check(quiet(fixture(td, neg_dec, open_frozen), None, None, None,
                           set(), set(), False, False) == 1,
                   f"negated waiver does not waive: {neg_text[:28]}")
        # In-place negated waiver status is still OPEN, not waived
        for bad_status in ("OPEN - WAIVER DENIED", "OPEN NOT WAIVED",
                           "OPEN (waived: no)"):
            bad_dec = f"# log\n- D1 [{bad_status}] a — source: Q1\n"
            check(quiet(fixture(td, bad_dec, open_frozen), None, None, None,
                           set(), set(), False, False) == 1,
                   f"negated in-place status still OPEN: {bad_status}")
        # Out-of-scope waiver decision must not warn/fail under --strict
        check(quiet(fixture(td, waiver_dec, header + "- G-1. goal. (D1)\n"),
                       2, None, None, set(), set(), True, False) == 0,
               "out-of-scope waiver exempt from strict uncited warnings")
        # In-place text rewrite since snapshot is detected via hash
        snap2 = os.path.join(td, "snap2.json")
        with open(snap2, "w", encoding="utf-8") as fh:
            json.dump(build_snapshot(
                {1: {"status": "DECIDED", "text": "original wording"}},
                "FROZEN (revision 1)", 1, {}), fh)
        rewritten = "# log\n- D1 [DECIDED] TOTALLY DIFFERENT meaning — source: Q1\n"
        check(quiet(fixture(td, rewritten, header + "- G-1. goal. (D1)\n"),
                       None, snap2, None, set(), set(), False, False) == 1,
               "in-place text rewrite since snapshot fails")
        # Four-backtick fences: inner ``` stays fenced
        fenced4 = (header + "- G-1. goal. (D1)\n- G-2. goal. (D2)\n"
                   "````markdown\n```\n- G-3. hidden. (D9)\n```\n````\n")
        check(quiet(fixture(td, clean_dec, fenced4), 1, None, None,
                       set(), set(), False, False) == 0,
               "four-backtick fence honoured")
        # save-snapshot creates parent directories
        nested_snap = os.path.join(td, "newdir", "snap.json")
        rc = quiet(fixture(td, clean_dec, clean_spec), None, None, nested_snap,
                   set(), set(), False, False)
        check(rc == 0 and os.path.exists(nested_snap),
               "save-snapshot creates parent dir")
        # Contract: ONE canonical status rule with the verifier (exact
        # OPEN→WAIVED/OPEN→RESOLVED only), whitelist, header citations,
        # fenced decisions, sequential numbering, broader negations
        ascii_dec = "# log\n- D1 [OPEN->WAIVED] a — source: Q1\n"
        check(quiet(fixture(td, ascii_dec, header + "- G-1. goal. (D1)\n"),
                       None, None, None, set(), set(), False, False) == 1,
               "ascii-arrow waiver status is OPEN under FROZEN (canonical rule)")
        garbage_dec = "# log\n- D1 [GARBAGE] a — source: Q1\n"
        check(quiet(fixture(td, garbage_dec, header + "- G-1. goal. (D1)\n"),
                       None, None, None, set(), set(), False, False) == 1,
               "garbage status fails (whitelist)")
        gap_dec = ("# log\n- D1 [DECIDED] a — source: Q1\n"
                   "- D3 [DECIDED] c — source: Q3\n")
        gap_spec = header + "- G-1. goal. (D1)\n- G-3. goal. (D3)\n"
        check(quiet(fixture(td, gap_dec, gap_spec), None, None, None,
                       set(), set(), False, False) == 1,
               "numbering gap fails (sequential from D1)")
        hdr = ("| Status | FROZEN (revision 1) |\n"
               "| Decisions | 2 (D1 to D2), 0 OPEN |\n\n## 1. Goals\n")
        hdr_spec = hdr + "- G-1. goal. (D1)\n\n## 6. Locked Decisions Log\n\n- D2 b\n"
        check(quiet(fixture(td, clean_dec, hdr_spec), 1, None, None,
                       set(), set(), False, False) == 1,
               "header-row and index citations are not normative")
        fenced_dec = clean_dec + "```\n- D2 [DECIDED] dup example — source: Q9\n```\n"
        check(quiet(fixture(td, fenced_dec, clean_spec), None, None, None,
                       set(), set(), False, False) == 0,
               "fenced decision examples ignored")
        for neg_text in ("Waiver for D1 cancelled",
                         "Denied: waiver for D1",
                         "We decline the waiver for D1",
                         "Freeze waiver for D1 — reopened later"):
            neg_dec = ("# log\n- D1 [OPEN] a — source: Q1\n"
                       f"- D2 [DECIDED] {neg_text} — source: Q2\n")
            check(quiet(fixture(td, neg_dec, open_frozen), None, None, None,
                           set(), set(), False, False) == 1,
                   f"negated waiver does not waive (round-5): {neg_text[:28]}")
    print(f"selftest ok ({checks} checks)")


def _num_list(value):
    """Parse 'N,N' lists; each item may carry a D prefix ('D66' or '66')."""
    return {int(re.sub(r"^D", "", x.strip(), flags=re.IGNORECASE))
            for x in value.split(",") if x.strip()}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("selftest", "--selftest"):
        if len(argv) > 1:
            print("ERROR: selftest takes no arguments", file=sys.stderr)
            return 2
        try:
            selftest()
        except AssertionError as exc:
            print(f"ERROR: selftest failed: {exc}", file=sys.stderr)
            return 2
        return 0
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    # Accept --flag=value for value flags (argparse parity with gate-check.py).
    _expanded = []
    for _tok in argv:
        _eq = _tok.find("=")
        if _tok.startswith("--") and _eq > 2:
            _expanded += [_tok[:_eq], _tok[_eq + 1:]]
        else:
            _expanded.append(_tok)
    argv = _expanded
    spec_dir, since, snapshot, save = "spec", None, None, None
    seen_positional = False
    allow_open, allow_uncited, strict, as_json = set(), set(), False, False
    it = iter(argv)

    def flag_value(flag):
        try:
            value = next(it)
        except StopIteration:
            raise ValueError(f"{flag} needs a value")
        if value.startswith("--"):
            raise ValueError(f"{flag} needs a value, got {value!r}")
        return value

    try:
        for arg in it:
            if arg == "--since":
                since = int(re.sub(r"^D", "", flag_value(arg), flags=re.IGNORECASE))
            elif arg == "--snapshot":
                snapshot = flag_value(arg)
            elif arg == "--save-snapshot":
                save = flag_value(arg)
            elif arg == "--allow-open":
                allow_open = _num_list(flag_value(arg))
            elif arg == "--allow-uncited":
                allow_uncited = _num_list(flag_value(arg))
            elif arg == "--strict":
                strict = True
            elif arg == "--json":
                as_json = True
            elif arg.startswith("-"):
                msg = f"unknown option {arg}"
                print(f"ERROR: {msg}", file=sys.stderr)
                if as_json or "--json" in argv:
                    print(json.dumps({"error": msg}, indent=2))
                return 2
            elif seen_positional:
                msg = f"unexpected extra argument {arg!r}"
                print(f"ERROR: {msg}", file=sys.stderr)
                if as_json or "--json" in argv:
                    print(json.dumps({"error": msg}, indent=2))
                return 2
            else:
                spec_dir = arg
                seen_positional = True
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if as_json or "--json" in argv:
            print(json.dumps({"error": str(exc)}, indent=2))
        return 2
    try:
        return compare(spec_dir, since, snapshot, save, allow_open,
                       allow_uncited, strict, as_json)
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if as_json:
            print(json.dumps({"error": str(exc)}, indent=2))
        return 2


if __name__ == "__main__":
    sys.exit(main())
