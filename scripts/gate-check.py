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

The matrix defaults to the table in The_Artifact_Method.md §5, searched in the
current directory, its parent, or $TAM_REFERENCE. --matrix accepts a markdown
file containing that table or a JSON {"classes": {"<class>": ["<gate>", ...]}}.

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
    "gesture over trigger": "gesture over trigger",
    "stale provider metadata": "stale source metadata",
    "stale metadata": "stale source metadata",
    "oom": "environment oom",
    "out of memory": "environment oom",
}


def tokens(text):
    words = re.findall(r"[a-z0-9]+", str(text).lower())
    return {w for w in words if w not in STOPWORDS and not w.isdigit()}


def normalize_class(text):
    text = re.sub(r"\(.*?\)", " ", str(text))
    text = text.lower().replace("/", " ").replace("-", " ").replace("_", " ")
    words = [w for w in re.findall(r"[a-z0-9]+", text) if w != "or"]
    norm = " ".join(words)
    return ALIASES.get(norm, norm)


def is_self(author, gate):
    """True when the author and the gate are the same actor (token overlap)."""
    a, g = tokens(author), tokens(gate)
    if not a or not g:
        return False
    return a <= g or g <= a


def parse_matrix_md(text):
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.search(r"gate-to-failure-class matrix", line, re.I):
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
                m = re.search(r"(.+?)\s+is not a gate", note, re.I)
                if m:
                    name = re.sub(r"^(the|a|an)\s+", "", m.group(1).strip(), flags=re.I)
                    non_gates.add(normalize_class(name))
            gates = []
            for part in re.split(r"[;,]", re.sub(r"\([^)]*\)", " ", raw_gates)):
                part = re.sub(r"^\s*(or|and|plus)\s+", "", part.strip(), flags=re.I)
                if part:
                    gates.append(part)
            rows[normalize_class(cells[0])] = {"label": cells[0], "gates": gates,
                                              "non_gates": non_gates}
            seen_table = True
        elif seen_table and stripped:
            break
    return rows or None


def parse_matrix_json(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    classes = data.get("classes", data)
    return {
        normalize_class(k): {"label": k, "gates": list(v), "non_gates": set()}
        for k, v in classes.items()
    }


def load_matrix(path):
    if path:
        if path.lower().endswith(".json"):
            return parse_matrix_json(path)
        with open(path, encoding="utf-8") as fh:
            return parse_matrix_md(fh.read())
    candidates = []
    env = os.environ.get("TAM_REFERENCE")
    if env:
        candidates.append(env)
    for base in (".", ".."):
        candidates.append(os.path.join(base, "The_Artifact_Method.md"))
    for cand in candidates:
        if os.path.isfile(cand):
            with open(cand, encoding="utf-8") as fh:
                matrix = parse_matrix_md(fh.read())
            if matrix:
                return matrix
    return None


def load_findings(path):
    text = open(path, encoding="utf-8").read()
    if path.lower().endswith(".json"):
        data = json.loads(text)
        items = data.get("findings", data) if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise ValueError("findings JSON must be a list or {\"findings\": [...]}")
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
        rows.append(dict(zip(header, cells)))
    return rows


def check(finding, matrix, default_author):
    author = str(finding.get("author") or default_author or "").strip()
    decision = str(finding.get("decision") or "").strip().lower()
    raw_class = str(finding.get("class") or "").strip()
    entry = matrix.get(normalize_class(raw_class))
    if entry is None:
        near = difflib.get_close_matches(normalize_class(raw_class), list(matrix), n=1)
        entry = matrix.get(near[0]) if near else None
    if not author:
        raise ValueError(f"{finding.get('id')}: no author; independence unknown")
    if decision not in ("auto-accept", "fix", "defer"):
        raise ValueError(f"{finding.get('id')}: decision must be auto-accept, fix, or defer")
    gates = entry["gates"] if entry else []
    non_gates = entry["non_gates"] if entry else set()
    independent = [
        g for g in gates
        if not is_self(author, g) and not any(is_self(ng, g) for ng in non_gates)
    ]
    problems = []
    if entry is None:
        problems.append(f"unknown class {raw_class!r}")
    recorded = str(finding.get("gate") or "").strip()
    if decision == "auto-accept":
        if not independent:
            problems.append("auto-accept, but no independent gate covers this class")
        elif recorded and not any(is_self(recorded, g) or is_self(g, recorded)
                                  for g in independent):
            problems.append(f"recorded gate {recorded!r} is not an independent covering gate")
    return {
        "id": finding.get("id", "?"), "class": raw_class, "author": author,
        "gates": independent, "decision": decision,
        "verdict": "FAIL" if (problems and decision == "auto-accept") else (
            "WARN" if problems else "PASS"),
        "problems": problems,
    }


def run(findings_path, matrix_path, default_author, strict, as_json):
    matrix = load_matrix(matrix_path)
    if not matrix:
        print("ERROR: no gate matrix found", file=sys.stderr)
        return 2
    try:
        findings = load_findings(findings_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read findings: {exc}", file=sys.stderr)
        return 2
    results = []
    try:
        for finding in findings:
            results.append(check(finding, matrix, default_author))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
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
    print(f"selftest ok ({checks} checks)")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "selftest":
        selftest()
        return 0
    if argv and argv[0] in ("-h", "--help"):
        print(__doc__.splitlines()[0])
        print("usage: gate-check.py FINDINGS [--matrix FILE] [--author NAME] "
              "[--strict] [--json]")
        return 0
    p = argparse.ArgumentParser(prog="gate-check.py", add_help=False)
    p.add_argument("findings")
    p.add_argument("--matrix", default=None)
    p.add_argument("--author", default=None)
    p.add_argument("--strict", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    return run(args.findings, args.matrix, args.author, args.strict, args.json)


if __name__ == "__main__":
    sys.exit(main())
