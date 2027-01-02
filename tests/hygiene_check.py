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
import io
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLACEHOLDER_RE = re.compile(r"\b(TO" + r"DO|FIXME|XXX)\b")
CODE_COMMENT_RE = re.compile(
    r"^\s*#\s*(?:def\s+\w+|class\s+\w+|(?:from\s+\S+\s+)?import\s+|"
    r"return\b|raise\s+\w+|print\s*\(|if\s+\S+:|for\s+\S+\s+in\s+|while\s+\S+:)"
)

# Contract: exemptions are line-scoped and recorded in spec/refactor-inventory.md (D188).
EXEMPT_PLACEHOLDER_PREFIX = "PLACEHOLDER_RE = re.compile"
EXEMPT_COMMENTED_CODE = set()
# Contract: comment tags are enforced on new Python comment lines since v0.10.0 (D170/D188);
# noqa and shebang lines are exempt.
COMMENT_TAGS = ("# Why:", "# Invariant:", "# Contract:", "# Trap:", "# Decision:")
EXEMPT_TAGGED = ("# noqa", "#!/", "# -*-")
PY_GLOBS = ("scripts/*.py", "scripts/tamlib/*.py", "stacks/**/*.py",
            "maintainer/*.py", "tests/*.py", "legacy/scripts/*.py")
LIVE_DOC_GLOBS = ("references/*.md", "docs/*.md", "templates/*.md")
LIVE_DOCS = (
    "SKILL.md", "README.md", "CONTRIBUTING.md", "RELEASE.md",
    "The_Artifact_Method.md", "SECURITY.md", "POSITIONING.md", "ROADMAP.md",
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
        if PLACEHOLDER_RE.search(line) and not (
                r == "tests/hygiene_check.py" and line.strip().startswith(EXEMPT_PLACEHOLDER_PREFIX)):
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


def python_comment_lines(text):
    """Return real Python COMMENT token line numbers (not # in strings)."""
    lines = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                lines.add(tok.start[0])
    except (tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return lines


def added_line_numbers(diff_text):
    """Map repo-relative paths to added 1-based line numbers in the current file."""
    added = {}
    cur = None
    hunk_re = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur = line[6:]
            added.setdefault(cur, set())
        elif line.startswith("--- ") or line.startswith("diff --git"):
            cur = None
        elif cur and line.startswith("@@"):
            m = hunk_re.match(line)
            if m:
                old_count = int(m.group(2)) if m.group(2) is not None else 1
                start = int(m.group(3))
                count = int(m.group(4)) if m.group(4) is not None else 1
                # Contract: a newly added file covers every current line, so
                # later line-shifting edits cannot escape the D170 gate (F5).
                if int(m.group(1)) == 0 and old_count == 0:
                    p = ROOT / cur
                    if p.is_file():
                        count = max(count, len(p.read_text(encoding="utf-8").splitlines()))
                for n in range(start, start + count):
                    added[cur].add(n)
    return added


def changed_comment_tags():
    """Require D170 tags on current Python comment lines added since v0.10.0 (H1)."""
    import subprocess

    def _collect(cmd):
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
        return added_line_numbers(proc.stdout) if proc.returncode == 0 else {}

    # Contract: a file with uncommitted edits is judged only by its working
    # diff; baseline line numbers from HEAD would shift onto unrelated lines.
    working = _collect(["git", "diff", "-U0", "--", "*.py"])
    baseline = _collect(["git", "diff", "v0.10.0", "HEAD", "-U0", "--", "*.py"])
    added = dict(working)
    for path, nums in baseline.items():
        if path not in added:
            added[path] = nums
    out = []
    for rel, nums in added.items():
        if rel.startswith("legacy/"):
            continue
        p = ROOT / rel
        if not (ROOT / rel).is_file() or not rel.endswith(".py"):
            continue
        text = p.read_text(encoding="utf-8")
        lines = text.splitlines()
        comment_lines = python_comment_lines(text)
        for n in sorted(nums):
            if n not in comment_lines:
                continue
            body = lines[n - 1].strip() if n <= len(lines) else ""
            if not body.startswith("#") or body.startswith(EXEMPT_TAGGED):
                continue
            # Contract: first line of a contiguous comment block carries the tag.
            prev = lines[n - 2].strip() if n >= 2 else ""
            if prev.startswith("#") and (n - 1) in comment_lines:
                continue
            if not any(body.startswith(tag) for tag in COMMENT_TAGS):
                out.append(f"{rel}:{n}: new comment lacks a D170 tag: {body[:70]}")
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
    for pat in ("scripts/*.sh", "legacy/scripts/*.sh"):
        for p in sorted(ROOT.glob(pat)):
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
        # Contract: positive control - clean module passes every AST check.
        clean = "import sys\n\ndef f():\n    return sys.argv\n"
        ct = ast.parse(clean)
        check(not dead_imports(clean, ct), "clean module falsely flagged for imports")
        check(not duplicate_bodies(ct), "clean module falsely flagged for duplication")
        check(not bare_asserts(ct, Path("tests/sample.py")), "clean module falsely flagged for asserts")
        check(python_comment_lines('x = """\n## not a comment\n"""\n# real\n') == {4},
              "comment tokenizer ignores # inside strings")
        if failures:
            print("selftest FAILED:")
            for f in failures:
                print(f"  - {f}")
            return 1
        print("selftest ok (10 checks)")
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
