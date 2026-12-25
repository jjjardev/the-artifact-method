#!/usr/bin/env python3
"""Mechanical hygiene gate for the "Spotless pass" refactor (D141, D145, D188, D189).

Checks shipped/live code and docs for placeholder markers, commented-out code,
dead imports, AST-identical duplicate function bodies within a file, and bare
assertions in tests/. Historical records (CHANGELOG.md, spec/, handoffs/,
HANDOFF.md, AGENTS.md) stay immutable (D174). Stdlib only; run from anywhere:

    python3 tests/hygiene_check.py
    python3 tests/hygiene_check.py --selftest

Exit: 0 ok, 1 violations, 2 usage error.
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER_RE = re.compile(r"\b(TO" + r"DO|FIXME|XXX)\b")
CODE_COMMENT_RE = re.compile(
    r"^\s*#\s*(?:def\s+\w+|class\s+\w+|(?:from\s+\S+\s+)?import\s+|"
    r"return\b|raise\s+\w+|print\s*\(|if\s+\S+:|for\s+\S+\s+in\s+|while\s+\S+:)"
)

# Exemptions are recorded in spec/refactor-inventory.md (D188): lines here are
# intentional rationale or fixture text, not placeholder or commented-out code.
EXEMPT_PLACEHOLDER = {
    "tests/hygiene_check.py",  # this file constructs the marker pattern
    "tests/parity_corpus.py",  # redaction corpus intentionally contains markers
}
EXEMPT_COMMENTED_CODE = set()
# Comment tags enforced on new/changed Python comment lines (D170/D188);
# noqa and shebang lines are exempt (recorded in spec/refactor-inventory.md).
COMMENT_TAGS = ("# Why:", "# Invariant:", "# Contract:", "# Trap:", "# Decision:")
EXEMPT_TAGGED = ("# noqa", "#!/", "# -*-")
PY_GLOBS = ("scripts/*.py", "maintainer/*.py", "tests/*.py")
LIVE_DOC_GLOBS = ("references/*.md", "docs/*.md")
LIVE_DOCS = (
    "SKILL.md", "README.md", "CONTRIBUTING.md", "RELEASE.md",
    "The_Artifact_Method.md", "assets/AGENTS.template.md",
    "assets/HANDOFF.template.md", "assets/stage-0-1-chat.prompt.md",
    "SECURITY.md", "POSITIONING.md", "ROADMAP.md",
)


def py_files():
    return [p for pat in PY_GLOBS for p in sorted(ROOT.glob(pat))]


def rel(path):
    p = Path(path)
    return str(p.relative_to(ROOT)) if p.is_absolute() else str(p)


def imported_names(tree):
    """Yield (name, lineno) for every bound import name in a module."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.asname or alias.name.split(".")[0], node.lineno
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name == "*":
                    continue
                yield alias.asname or alias.name, node.lineno


def dead_imports(text, tree):
    """Flag imports whose bound name never appears outside the import line."""
    lines = text.splitlines()
    out = []
    for name, lineno in imported_names(tree):
        uses = []
        for i, line in enumerate(lines, 1):
            if i == lineno or line.lstrip().startswith("import ") or line.lstrip().startswith("from "):
                continue
            if re.search(r"\b" + re.escape(name) + r"\b", line):
                uses.append(i)
        if not uses:
            out.append(f"line {lineno}: unused import '{name}'")
    return out


def duplicate_bodies(tree):
    """Flag AST-identical non-trivial function bodies within one file (D189)."""
    seen = {}
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if len(node.body) < 2:
            continue
        key = ast.dump(ast.Module(body=node.body, type_ignores=[]), include_attributes=False)
        if key in seen:
            out.append(f"line {node.lineno}: body identical to {seen[key]}")
        else:
            seen[key] = f"{node.name} (line {node.lineno})"
    return out


def bare_asserts(tree, path):
    """Flag bare assert statements in tests/ (D159) so -O cannot strip them."""
    if "tests" not in path.parts:
        return []
    return [f"line {node.lineno}: bare assert (use check())"
            for node in ast.walk(tree) if isinstance(node, ast.Assert)]


def check_text(path, text, problems):
    r = rel(path)
    for i, line in enumerate(text.splitlines(), 1):
        if PLACEHOLDER_RE.search(line) and r not in EXEMPT_PLACEHOLDER:
            problems.append(f"{r}:{i}: placeholder marker in live text")
        if CODE_COMMENT_RE.match(line) and r not in EXEMPT_COMMENTED_CODE:
            problems.append(f"{r}:{i}: commented-out code")


def check_python(path, problems):
    text = path.read_text(encoding="utf-8")
    check_text(path, text, problems)
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        problems.append(f"{rel(path)}:{exc.lineno}: syntax error: {exc.msg}")
        return
    for msg in dead_imports(text, tree):
        problems.append(f"{rel(path)}:{msg}")
    for msg in duplicate_bodies(tree):
        problems.append(f"{rel(path)}:{msg}")
    for msg in bare_asserts(tree, path):
        problems.append(f"{rel(path)}:{msg}")


def changed_comment_tags():
    """Require D170 tags on newly added Python comments, with exemptions."""
    import subprocess
    proc = subprocess.run(["git", "diff", "-U0", "--", "*.py"],
                          cwd=ROOT, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return []
    out = []
    prev_added_comment = False
    for line in proc.stdout.splitlines():
        is_added = line.startswith("+") and not line.startswith("+++")
        body = line[1:].strip() if is_added else ""
        is_comment = is_added and body.startswith("#")
        if is_comment and not prev_added_comment and not body.startswith(EXEMPT_TAGGED):
            if not any(body.startswith(tag) for tag in COMMENT_TAGS):
                out.append(f"new comment lacks a D170 tag: {body[:70]}")
        prev_added_comment = is_comment
    return out


def run_checks():
    problems = []
    for path in py_files():
        check_python(path, problems)
    for pat in LIVE_DOC_GLOBS:
        for p in sorted(ROOT.glob(pat)):
            check_text(p, p.read_text(encoding="utf-8"), problems)
    for name in LIVE_DOCS:
        p = ROOT / name
        if p.is_file():
            check_text(p, p.read_text(encoding="utf-8"), problems)
    for p in sorted(ROOT.glob("scripts/*.sh")):
        check_text(p, p.read_text(encoding="utf-8"), problems)
    problems.extend(changed_comment_tags())
    return problems


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    if "--selftest" in argv:
        extra = [a for a in argv if a != "--selftest"]
        if extra:
            print(f"ERROR: unexpected argument(s): {' '.join(extra)}", file=sys.stderr)
            return 2
        failures = []

        def check(cond, label):
            if not cond:
                failures.append(label)

        src = ("import os\n\ndef f():\n    a = 1\n    b = 2\n    return a + b\n\n"
               "def g():\n    a = 1\n    b = 2\n    return a + b\n\n"
               "assert True\n")
        tree = ast.parse(src)
        check(bool(dead_imports(src, tree)), "unused import detection failed")
        check(bool(duplicate_bodies(tree)), "duplicate body detection failed")
        check(bool(bare_asserts(tree, Path("tests/sample.py"))), "bare assert detection failed")
        check(not bare_asserts(tree, Path("scripts/sample.py")), "scripts should skip bare assert rule")
        probe = []
        check_text(Path("docs/probe.md"), "# TO" + "DO example\n", probe)
        check(bool(probe), "placeholder detection failed")
        probe2 = []
        check_text(Path("docs/probe.md"), "# return 1\n", probe2)
        check(bool(probe2), "commented-out code detection failed")
        # Positive control: clean module passes every AST check.
        clean = "import sys\n\ndef f():\n    return sys.argv\n"
        ct = ast.parse(clean)
        check(not dead_imports(clean, ct), "clean module falsely flagged for imports")
        check(not duplicate_bodies(ct), "clean module falsely flagged for duplication")
        check(not bare_asserts(ct, Path("tests/sample.py")), "clean module falsely flagged for asserts")
        if failures:
            print("selftest FAILED:")
            for f in failures:
                print(f"  - {f}")
            return 1
        print("selftest ok (9 checks)")
        return 0
    if argv:
        print(f"ERROR: unexpected argument(s): {' '.join(argv)}", file=sys.stderr)
        return 2
    problems = run_checks()
    if problems:
        print(f"hygiene check FAILED ({len(problems)} violation(s)):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print("hygiene check ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
