"""`tam init` stack starter scaffold."""
import json
import shutil
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent
STACKS = ("python-cli", "web", "flutter")
TEST_LINK = {
    "python-cli": "test tests/test_main.py",
    "web": "test tests/test_web.py",
    "flutter": "test test/widget_test.dart",
}


class InitError(ValueError):
    """Cannot scaffold the project."""


def _config_text(name, stack):
    if stack == "flutter":
        return (
            "[project]\n"
            f"name = {json.dumps(name)}\n"
            f"stack = {json.dumps(stack)}\n\n"
            "[commands]\n"
            "test = \"flutter test\"\n"
            "release = \"flutter build apk --release\"\n\n"
            "[tests]\n"
            "runner = \"command\"\n"
            "command = \"flutter test {node}\"\n"
        )
    return (
        "[project]\n"
        f"name = {json.dumps(name)}\n"
        f"stack = {json.dumps(stack)}\n\n"
        "[commands]\n"
        "test = \"python3 -m unittest -q\"\n"
        "release = \"python3 -c \\\"print('release ready')\\\"\"\n\n"
        "[tests]\n"
        "runner = \"unittest\"\n"
    )


def _ci_text(stack):
    if stack == "flutter":
        return (
            "name: ci\non: [push, pull_request]\njobs:\n  test:\n"
            "    runs-on: ubuntu-latest\n    steps:\n"
            "      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683\n"
            "      - uses: subosito/flutter-action@v2\n"
            "        with:\n          channel: stable\n"
            "      - run: flutter test\n"
        )
    return (
        "name: ci\non: [push, pull_request]\njobs:\n  test:\n"
        "    runs-on: ubuntu-latest\n    steps:\n"
        "      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683\n"
        "      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065\n"
        "        with:\n          python-version: '3.12'\n"
        "      - run: python3 -m unittest -q\n"
    )


def init_project(root, stack="python-cli"):
    root = Path(root)
    if stack not in STACKS:
        raise InitError(f"stack must be one of {', '.join(STACKS)}")
    root.mkdir(parents=True, exist_ok=True)
    existing = [p for p in root.iterdir() if p.name != ".git"]
    if existing:
        raise InitError("target directory is not empty; init needs an empty directory")
    source = SKILL_ROOT / "stacks" / stack
    if not source.is_dir():
        raise InitError(f"stack starter missing: {source}")
    skip_dirs = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
    for path in sorted(source.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(source)
        if any(part in skip_dirs for part in rel.parts) \
                or path.suffix in (".pyc", ".pyo") or path.name == ".DS_Store":
            continue
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    name = root.resolve().name or "project"
    (root / "tam.toml").write_text(_config_text(name, stack), encoding="utf-8")
    spec_dir = root / "spec"
    (spec_dir / "features").mkdir(parents=True, exist_ok=True)
    for extra in ("changes", "history", "flows"):
        (spec_dir / extra).mkdir(parents=True, exist_ok=True)
    core = (
        "# Core\n\n"
        f"Goal: {name} starter built with TAM vNext.\n\n"
        "Users: the project owner and their first user.\n\n"
        "Non-goals: no authentication, sync, or external services in the starter.\n\n"
        "Invariants:\n"
        "- [core.smoke] The starter boots and its smoke test passes.\n"
        f"  check: {TEST_LINK[stack]}\n"
    )
    (spec_dir / "core.md").write_text(core, encoding="utf-8")
    (spec_dir / "decisions.md").write_text("# Decisions\n", encoding="utf-8")
    agents = (SKILL_ROOT / "templates" / "AGENTS.md").read_text(encoding="utf-8")
    agents = agents.replace("<PROJECT>", name).replace("<SKILL_DIR>", str(SKILL_ROOT))
    (root / "AGENTS.md").write_text(agents, encoding="utf-8")
    (root / "HANDOFF.md").write_text(
        "# HANDOFF\n\n"
        "- Stage / gate: frame pending\n"
        f"- Change: none (stack {stack})\n"
        "- Next brief: `tam start <change-id> --tier normal`\n"
        "- Open loops / not metered: starter only; replace the placeholder release command\n",
        encoding="utf-8")
    (root / ".gitignore").write_text(
        ".tam/\n.webtap/\n.uitap/\n__pycache__/\n*.pyc\n.venv/\n", encoding="utf-8")
    workflow = root / ".github" / "workflows"
    workflow.mkdir(parents=True, exist_ok=True)
    (workflow / "ci.yml").write_text(_ci_text(stack), encoding="utf-8")
    return {"stack": stack, "project": name, "root": str(root),
            "files": sorted(str(p.relative_to(root)) for p in root.rglob("*")
                            if p.is_file()),
            "validated": stack != "flutter"}
