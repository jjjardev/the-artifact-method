#!/usr/bin/env python3
"""gate-check.py: refuse auto-accept when no independent gate covers a class.

Enforces TAM's Gate Law (SKILL.md Law 3, The_Artifact_Method.md §5-§6): a
swarm finding may be auto-accepted only when an independent gate covers its
failure class, and a finding's own author is not a gate.

Usage: gate-check.py FINDINGS [--matrix FILE] [--author NAME] [--strict] [--json]
       gate-check.py selftest

FINDINGS is a .json file ({"findings": [...]} or a bare list) or a .md table
with columns id, class, author, gate, evidence, decision (case-insensitive,
any order). Each finding needs id, class, author (or --author), and decision
in {auto-accept, fix, defer}; gate and evidence are optional.

The matrix defaults to references/gate-matrix.json (the data file the human
reference links to), searched in $TAM_REFERENCE, the current directory, its
parent, or beside this script. --matrix accepts a gate matrix JSON file or a
markdown file containing the old §5 table.

Exit codes: 0 pass, 1 a violation, 2 usage/IO/schema error.
"""

import argparse
import difflib
import json
import os
import re
import sys

# Only connective noise is dropped when comparing actors; identity words like
# "stage", "swarm", "test" and "reproduction" must survive so "Stage 7
# reproduction" is distinguishable from "Stage 7 harness".
STOPWORDS = {"the", "a", "an", "of", "or", "and", "plus", "via"}

# Findings class -> canonical matrix class, applied after normalization.
ALIASES = {
    "missing element": "omission",
    "race condition": "concurrency race",
    "race": "concurrency race",
    "concurrency": "concurrency race",
    "ux drift": "labeling ux drift",
    "labeling drift": "labeling ux drift",
    "stale provider metadata": "stale source metadata",
    "stale metadata": "stale source metadata",
    "oom": "environment oom",
    "out of memory": "environment oom",
}


def _stem(word):
    # Light suffix strip so morphology cannot fake independence:
    # "deterministic tester" must not pass against gate "deterministic test",
    # and "reviewer" must not pass against "receipts reviewed by ...".
    # Merging near-identical words only ever fails closed here.
    if len(word) > 4:
        for suf in ("ing", "ers", "ed", "er", "s"):
            if word.endswith(suf) and len(word) - len(suf) >= 3:
                return word[:-len(suf)]
    return word


def tokens(text):
    words = re.findall(r"[a-z0-9]+", str(text).lower())
    return {_stem(w) for w in words if w not in STOPWORDS and not w.isdigit()}


def normalize_class(text):
    text = re.sub(r"\(.*?\)", " ", str(text))
    text = text.lower().replace("/", " ").replace("-", " ").replace("_", " ")
    words = [w for w in re.findall(r"[a-z0-9]+", text) if w != "or"]
    norm = " ".join(words)
    return ALIASES.get(norm, norm)


def is_self(author, gate):
    """True when the author and the gate are the same actor (token overlap).

    Subset matching is deliberately fail-closed: in a refuse-auto-accept
    gate, a false "self" (refusing a legitimate accept) is safe, while a
    false "independent" lets the finding's own author act as its gate.
    A single-token author that is a subset of the gate ("Stage" in
    "Stage 7 acceptance walk", digits dropped by tokens()) therefore
    counts as self — imprecise actor names fail closed, not open.
    """
    a, g = tokens(author), tokens(gate)
    if not a or not g:
        return False
    return a <= g or g <= a


def parse_matrix_md(text):
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.search(r"gate-to-failure-class matrix", line, re.IGNORECASE):
            start = i
            break
    if start is None:
        return None
    rows = {}
    seen_table = False
    for line in lines[start:]:
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            if len(cells) < 2:
                continue
            if set(cells[0]) <= set("-: ") or cells[0].lower() == "failure class":
                continue
            raw_gates = cells[1]
            non_gates = set()
            for note in re.findall(r"\(([^)]*)\)", raw_gates):
                m = re.search(r"(.+?)\s+is not a gate", note, re.IGNORECASE)
                if m:
                    name = re.sub(r"^(the|a|an)\s+", "", m.group(1).strip(), flags=re.IGNORECASE)
                    non_gates.add(normalize_class(name))
            gates = []
            for part in re.split(r"[;,]", re.sub(r"\([^)]*\)", " ", raw_gates)):
                part = re.sub(r"^\s*(or|and|plus)\s+", "", part.strip(), flags=re.IGNORECASE)
                if part:
                    gates.append(part)
            rows[normalize_class(cells[0])] = {"label": cells[0], "gates": gates,
                                              "non_gates": non_gates}
            seen_table = True
        elif seen_table and stripped:
            break
    return rows or None


def parse_matrix_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError("matrix JSON must be an object (or contain a 'classes' object)")
    classes = data.get("classes", data)
    if not isinstance(classes, dict):
        raise ValueError("matrix 'classes' must be an object mapping class -> gate list")
    non_gates_raw = data.get("non_gates", {})
    if not isinstance(non_gates_raw, dict):
        raise ValueError("matrix 'non_gates' must be an object mapping class -> actor list")
    matrix = {}
    for k, v in classes.items():
        if not isinstance(v, (list, tuple)) or not all(isinstance(g, str) and g.strip() for g in v):
            raise ValueError(f"matrix class {k!r}: gates must be a list of non-empty strings")
        ng = non_gates_raw.get(k, [])
        if not isinstance(ng, (list, tuple)) or not all(isinstance(x, str) and x.strip() for x in ng):
            raise ValueError(f"matrix class {k!r}: non_gates must be a list of non-empty strings")
        matrix[normalize_class(k)] = {"label": k, "gates": list(v),
                                      "non_gates": {normalize_class(x) for x in ng}}
    return matrix


def _load_matrix_file(path):
    if path.lower().endswith(".json"):
        return parse_matrix_json(path)
    with open(path, encoding="utf-8-sig") as fh:
        return parse_matrix_md(fh.read())


def load_matrix(path):
    if path:
        return _load_matrix_file(path)
    candidates = []
    env = os.environ.get("TAM_REFERENCE")
    if env:
        # Accept either the skill folder or a file inside it (the old
        # TAM_REFERENCE pointed at The_Artifact_Method.md).
        base = env if os.path.isdir(env) else os.path.dirname(env)
        candidates.append(os.path.join(base, "references", "gate-matrix.json"))
        candidates.append(env)  # legacy: a matrix file passed directly
    for sub in (".", ".."):
        candidates.append(os.path.join(sub, "references", "gate-matrix.json"))
    # Beside the script (installed-skill layout: <skill>/scripts/../references/)
    candidates.append(os.path.join(os.path.dirname(os.path.realpath(__file__)),
                                   "..", "references", "gate-matrix.json"))
    for cand in candidates:
        if os.path.isfile(cand):
            try:
                matrix = _load_matrix_file(cand)
            except (ValueError, OSError, json.JSONDecodeError):
                continue
            if matrix:
                return matrix
    return None


def load_findings(path):
    with open(path, encoding="utf-8-sig") as fh:
        text = fh.read()
    if path.lower().endswith(".json"):
        data = json.loads(text)
        items = data.get("findings", data) if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise ValueError("findings JSON must be a list or {\"findings\": [...]}")
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                raise ValueError(f"finding #{i + 1} must be an object, got {type(item).__name__}")
        return items
    rows = []
    header = None
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if len(cells) > len(header):
            raise ValueError(
                f"findings row has {len(cells)} cells but header has {len(header)}: {line[:80]}")
        rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return rows


def check(finding, matrix, default_author):
    author = str(finding.get("author") or default_author or "").strip()
    decision = str(finding.get("decision") or "").strip().lower()
    raw_class = str(finding.get("class") or "").strip()
    if finding.get("id") is None or not str(finding.get("id")).strip():
        raise ValueError("finding has no id; every finding needs one")
    entry = matrix.get(normalize_class(raw_class))
    near = []
    if entry is None:
        # A near-miss class is reported as unknown (with a suggestion), never
        # silently rescued: crediting a typo'd class with a real gate would
        # let an uncovered finding auto-accept.
        near = difflib.get_close_matches(normalize_class(raw_class), list(matrix), n=1)
    if not author:
        raise ValueError(f"{finding.get('id')}: no author; independence unknown")
    if decision not in ("auto-accept", "fix", "defer"):
        raise ValueError(f"{finding.get('id')}: decision must be auto-accept, fix, or defer")
    gates = entry["gates"] if entry else []
    non_gates = entry["non_gates"] if entry else set()
    if not tokens(author):
        # An author name that reduces to no tokens ("the", "7") cannot be
        # shown independent of anything: fail closed (no independent gates).
        independent = []
    else:
        independent = [
            g for g in gates
            if not is_self(author, g) and not any(is_self(ng, g) for ng in non_gates)
        ]
    problems = []
    if entry is None:
        hint = f" (did you mean {near[0]!r}?)" if near else ""
        problems.append(f"unknown class {raw_class!r}{hint}")
    recorded = str(finding.get("gate") or "").strip()
    if decision == "auto-accept":
        if not independent:
            problems.append("auto-accept, but no independent gate covers this class")
        elif recorded and not any(tokens(recorded) == tokens(g)
                                  for g in independent):
            # Recorded gate must NAME a covering gate (token equality after
            # stemming), not a fragment like "Stage" or "use" that merely
            # subsets one.
            problems.append(f"recorded gate {recorded!r} is not an independent covering gate")
    return {
        "id": finding.get("id", "?"), "class": raw_class, "author": author,
        "gates": independent, "decision": decision,
        "verdict": "FAIL" if (problems and decision == "auto-accept") else (
            "WARN" if problems else "PASS"),
        "problems": problems,
    }


def run(findings_path, matrix_path, default_author, strict, as_json):
    def fail(msg):
        print(f"ERROR: {msg}", file=sys.stderr)
        if as_json:
            # Machine consumers get a parseable envelope even on exit 2.
            print(json.dumps({"error": msg}, ensure_ascii=False))
        return 2

    try:
        matrix = load_matrix(matrix_path)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        return fail(f"cannot read matrix: {exc}")
    if not matrix:
        if matrix_path:
            return fail(f"no gate-to-failure-class table found in --matrix {matrix_path!r} "
                        "(expected the §5 matrix heading from The_Artifact_Method.md)")
        return fail("no gate matrix found (searched $TAM_REFERENCE, ./, ../, and beside "
                    "this script for references/gate-matrix.json; pass --matrix <path>)")
    try:
        findings = load_findings(findings_path)
    except (OSError, ValueError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        return fail(f"cannot read findings: {exc}")
    if not findings:
        return fail("no findings found; refusing to pass an empty findings file")
    _ids = [str(f.get("id")) for f in findings if isinstance(f, dict)
            and f.get("id") is not None]
    if len(_ids) != len(set(_ids)):
        return fail("duplicate finding id(s); every finding needs a unique id")
    results = []
    try:
        for finding in findings:
            results.append(check(finding, matrix, default_author))
    except (ValueError, TypeError, AttributeError) as exc:
        return fail(str(exc))
    if strict:
        for r in results:
            if r["verdict"] == "WARN":
                r["verdict"] = "FAIL"
    if as_json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        print(f"gate-check: {findings_path}")
        print(f"matrix: {len(matrix)} failure classes")
        print()
        print(f"{'ID':<6}{'CLASS':<22}{'DECISION':<13}{'VERDICT':<8}INDEPENDENT GATE(S)")
        for r in results:
            gates = "; ".join(r["gates"]) or "-"
            print(f"{r['id']:<6}{r['class'][:21]:<22}{r['decision']:<13}"
                  f"{r['verdict']:<8}{gates}")
        print()
        for r in results:
            for problem in r["problems"]:
                print(f"{r['verdict']}: {r['id']} {problem}")
    failed = [r for r in results if r["verdict"] == "FAIL"]
    if not as_json:
        # --json output must stay machine-consumable: no trailing prose line.
        print(f"result: {'FAIL' if failed else 'PASS'} ({len(failed)} failure(s))")
    return 1 if failed else 0


def selftest():
    matrix = {
        "omission": {"label": "Omission", "gates": ["Stage 3 use", "Stage 7 acceptance walk"],
                     "non_gates": set()},
        "concurrency race": {"label": "Concurrency or race",
                             "gates": ["A deterministic test", "Stage 7 reproduction"],
                             "non_gates": {normalize_class("audit swarm")}},
        "environment oom": {"label": "Environment OOM", "gates": ["Build and CI logs"],
                            "non_gates": set()},
        "gesture over trigger": {"label": "Gesture over-trigger",
                                 "gates": ["Stage 7 field use"], "non_gates": set()},
    }
    checks = 0

    def expect(cond, label):
        nonlocal checks
        if not cond:
            raise AssertionError(f"selftest failed: {label}")
        checks += 1

    r = check({"id": "F1", "class": "Omission", "author": "audit-swarm-1",
               "gate": "Stage 3 use", "decision": "auto-accept"}, matrix, None)
    expect(r["verdict"] == "PASS", "covered auto-accept passes")
    r = check({"id": "F2", "class": "Environment OOM", "author": "build-ci",
               "gate": "Build and CI logs", "decision": "auto-accept"}, matrix, None)
    expect(r["verdict"] == "FAIL", "uncovered auto-accept fails")
    r = check({"id": "F3", "class": "Gesture over-trigger",
               "author": "Stage 7 field use", "decision": "auto-accept"}, matrix, None)
    expect(r["verdict"] == "FAIL", "author is the only gate")
    r = check({"id": "F4", "class": "Concurrency/race", "author": "audit swarm",
               "decision": "auto-accept"}, matrix, None)
    expect(r["verdict"] == "PASS", "swarm is not a gate; deterministic test covers")
    r = check({"id": "F5", "class": "Concurrency/race", "author": "audit swarm",
               "decision": "fix"}, matrix, None)
    expect(r["verdict"] == "PASS", "fix with a known class passes")
    expect(normalize_class("Concurrency/race") == "concurrency race", "class alias")
    expect(is_self("audit-swarm-1", "Audit swarm"), "self detects swarm")
    expect(not is_self("Stage 7 harness", "Stage 7 reproduction"), "harness vs reproduction")
    sample = (
        "| Failure class | Primary gate |\n|---|---|\n"
        "| Omission (missing element) | Stage 3 use, Stage 7 acceptance walk |\n"
        "| Concurrency or race | A deterministic test, or Stage 7 reproduction "
        "(the audit swarm is not a gate: it reports the finding) |\n"
    )
    parsed = parse_matrix_md("## 5\n\n**Gate-to-failure-class matrix**\n\n" + sample)
    expect("omission" in parsed and "concurrency race" in parsed, "matrix parses rows")
    expect("audit swarm" in parsed["concurrency race"]["non_gates"], "not-a-gate parsed")
    import tempfile
    with tempfile.TemporaryDirectory() as _td:
        _p = os.path.join(_td, "m.json")
        with open(_p, "w", encoding="utf-8") as _fh:
            json.dump({"classes": {"Omission": [""]}}, _fh)
        try:
            parse_matrix_json(_p)
            expect(False, "empty gate name rejected")
        except ValueError:
            expect(True, "empty gate name rejected")
    r = check({"id": "F6", "class": "Omisson", "author": "audit-swarm-1",
               "decision": "auto-accept"}, matrix, None)
    expect(r["verdict"] == "FAIL" and "did you mean" in r["problems"][0],
           "typo'd class is unknown, not fuzzy-rescued")
    r = check({"id": "F7", "class": "Omisson", "author": "audit-swarm-1",
               "decision": "fix"}, matrix, None)
    expect(r["verdict"] == "WARN", "unknown class with fix decision warns")
    try:
        check({"class": "Omission", "author": "audit-swarm-1",
               "decision": "fix"}, matrix, None)
        expect(False, "missing id rejected")
    except ValueError:
        expect(True, "missing id rejected")
    expect(is_self("test", "deterministic test"),
           "subset matching fails closed for generic single-token authors")
    expect(is_self("Stage", "Stage 7 acceptance walk"),
           "digit-stripped single-token subset still self (fail-closed)")
    expect(is_self("Stage 7 use", "Stage 7 use"),
           "exact token equality still self")
    expect(not is_self("build-ci", "Stage 7 use"), "unrelated actors differ")

    # run() level: --json purity, error envelopes, malformed inputs, strict
    import contextlib
    import io

    def run_captured(*a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = run(*a)
        return rc, out.getvalue()

    with tempfile.TemporaryDirectory() as td:
        def write(name, text):
            p = os.path.join(td, name)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(text)
            return p

        good_matrix = write("m.json", '{"classes": {"Omission": ["Stage 3 use"]}}')
        good_findings = write("f.json",
                              '[{"id":"F1","class":"Omission","author":"audit-swarm-1",'
                              '"gate":"Stage 3 use","decision":"auto-accept"}]')
        rc, out = run_captured(good_findings, good_matrix, None, False, True)
        parsed = json.loads(out)
        expect(rc == 0 and parsed[0]["verdict"] == "PASS" and "result:" not in out,
               "run --json output is pure JSON")
        empty = write("empty.json", "[]")
        rc, out = run_captured(empty, good_matrix, None, False, True)
        expect(rc == 2 and "error" in json.loads(out), "empty findings --json envelope")
        bad_matrix = write("bad.json", "[1, 2]")
        rc, _out = run_captured(good_findings, bad_matrix, None, False, False)
        expect(rc == 2, "malformed matrix exits 2, no traceback")
        string_gates = write("sg.json", '{"classes": {"Omission": "Stage 3 use"}}')
        rc, _out = run_captured(good_findings, string_gates, None, False, False)
        expect(rc == 2, "string gates in matrix are rejected, not char-split")
        bad_shape = write("bs.json", "[42]")
        rc, _out = run_captured(bad_shape, good_matrix, None, False, False)
        expect(rc == 2, "non-object finding exits 2, no traceback")
        warn_findings = write("w.json",
                              '[{"id":"F9","class":"Omisson","author":"audit-swarm-1",'
                              '"decision":"fix"}]')
        rc, _out = run_captured(warn_findings, good_matrix, None, False, False)
        expect(rc == 0, "unknown class + fix warns only (exit 0)")
        rc, _out = run_captured(warn_findings, good_matrix, None, True, False)
        expect(rc == 1, "--strict promotes WARN to FAIL via run()")
        # Stopword-only author reduces to no tokens: cannot be independent
        r = check({"id": "F10", "class": "Omission", "author": "the",
                   "decision": "auto-accept"},
                  {"omission": {"label": "Omission", "gates": ["Stage 3 use"],
                                "non_gates": set()}}, None)
        expect(r["verdict"] == "FAIL", "token-less author fails closed")
        dup = write("dup.json",
                    '[{"id":"F1","class":"Omission","author":"a","decision":"fix"},'
                    '{"id":"F1","class":"Omission","author":"b","decision":"fix"}]')
        rc, _out = run_captured(dup, good_matrix, None, False, False)
        expect(rc == 2, "duplicate finding ids rejected")
    # Contract: recorded gate must name a covering gate (no fragments);
    # morphology must not fake independence; real Method matrix parses.
    r = check({"id": "F11", "class": "Omission", "author": "audit-swarm-1",
               "gate": "Stage", "decision": "auto-accept"}, matrix, None)
    expect(r["verdict"] == "FAIL", "fragment recorded gate does not pass")
    r = check({"id": "F12", "class": "Concurrency/race",
               "author": "deterministic tester", "decision": "auto-accept"},
              {"concurrency race": {"label": "x",
                                    "gates": ["A deterministic test"],
                                    "non_gates": set()}}, None)
    expect(r["verdict"] == "FAIL", "morphology variant of the gate is still self")
    _real = load_matrix(None)
    expect(_real is not None,
           "real references/gate-matrix.json loads beside the script (required)")
    if _real:
        expect(len(_real) == 17 and "concurrency race" in _real
               and "audit swarm" in _real["concurrency race"]["non_gates"]
               and "policy store unit mismatch" in _real
               and "ci environment drift" in _real,
               "real gate matrix parses (17 classes, not-a-gate notes)")
        _expected_new = {
            "cross layer abi mismatch": ["Cross-layer contract test", "Stage 7 device run"],
            "dependency license drift": ["Dependency license audit", "Third-party notice parity check"],
            "ci environment drift": ["CI smoke run on a hosted runner at Stage 6", "Stage 9 green CI"],
            "avd storage exhaustion": ["Device storage preflight (adb shell df -h /data)"],
            "amendment citation drift": ["Cold spec review loop", "spec-diff and verify-spec-outputs"],
            "policy store unit mismatch": ["Round-trip test over persisted policy values", "Stage 7 device run"],
            "cross layer path resolution": ["Stage 7 device run", "Path-resolution unit test"],
        }
        expect(all(k in _real and _real[k]["gates"] == v
                   for k, v in _expected_new.items()),
               "seven new failure classes map to their exact gates")

    # Argparse errors with --json still emit a parseable envelope
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        rc = main(["--json"])
    expect(rc == 2 and "error" in json.loads(out.getvalue()),
           "argparse --json error envelope")

    # Prose cannot change gate semantics: with an edited reference table and
    # the data file both present, only the data file is read.
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "references"))
        with open(os.path.join(td, "references", "gate-matrix.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"classes": {"Omission": ["Stage 3 use"]}}, fh)
        with open(os.path.join(td, "The_Artifact_Method.md"), "w",
                  encoding="utf-8") as fh:
            fh.write("**Gate-to-failure-class matrix**\n\n"
                     "| Failure class | Primary gate |\n|---|---|\n"
                     "| Omission | A prose gate that must not win |\n")
        _cwd = os.getcwd()
        _env = os.environ.pop("TAM_REFERENCE", None)
        try:
            os.chdir(td)
            _prose = load_matrix(None)
        finally:
            os.chdir(_cwd)
            if _env is not None:
                os.environ["TAM_REFERENCE"] = _env
        expect(_prose is not None and _prose["omission"]["gates"] == ["Stage 3 use"],
               "edited prose cannot change gate semantics (data file wins)")

    # Beside-script matrix search resolves through a file symlink
    import subprocess
    with tempfile.TemporaryDirectory() as td:
        skill_dir = os.path.join(td, "skill")
        os.makedirs(os.path.join(skill_dir, "scripts"))
        os.makedirs(os.path.join(skill_dir, "references"))
        with open(os.path.join(skill_dir, "references", "gate-matrix.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"classes": {"Omission": ["Stage 3 use"]}}, fh)
        link = os.path.join(td, "gate-check-link.py")
        # The script beside the matrix is a copy in <skill>/scripts so that
        # realpath(<skill>/scripts/../The_Artifact_Method.md) exists.
        import shutil
        shutil.copy(os.path.abspath(__file__),
                    os.path.join(skill_dir, "scripts", "gate-check.py"))
        os.symlink(os.path.join(skill_dir, "scripts", "gate-check.py"), link + ".2")
        findings = os.path.join(td, "f.json")
        with open(findings, "w", encoding="utf-8") as fh:
            fh.write('[{"id":"F1","class":"Omission","author":"audit-swarm-1",'
                     '"gate":"Stage 3 use","decision":"auto-accept"}]')
        elsewhere = os.path.join(td, "elsewhere")
        os.makedirs(elsewhere)
        proc = subprocess.run([sys.executable, link + ".2", findings],
                              cwd=elsewhere, capture_output=True, text=True, check=False)
        expect(proc.returncode == 0,
               "beside-script matrix found through file symlink")
    print(f"selftest ok ({checks} checks)")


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
    p = argparse.ArgumentParser(prog="gate-check.py")
    p.add_argument("findings")
    p.add_argument("--matrix", default=None)
    p.add_argument("--author", default=None)
    p.add_argument("--strict", action="store_true")
    p.add_argument("--json", action="store_true")
    try:
        args = p.parse_args(argv)
    except SystemExit as exc:
        if exc.code == 2 and "--json" in argv:
            print(json.dumps({"error": "usage error (see stderr)"}, ensure_ascii=False))
            return 2
        raise
    return run(args.findings, args.matrix, args.author, args.strict, args.json)


if __name__ == "__main__":
    sys.exit(main())
