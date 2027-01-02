#!/usr/bin/env python3
"""End-to-end tests: init/check/verify/ship/learn, stacks, worked example change."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAM = ROOT / "scripts" / "tam.py"
EXAMPLE = ROOT / "examples" / "notes-cli"
checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def run_tam(cwd, *args):
    return subprocess.run([sys.executable, str(TAM), *args], cwd=cwd,
                          capture_output=True, text=True, check=False)


def git_init(root):
    for cmd in (["git", "init", "-q"],
                ["git", "-C", str(root), "add", "-A"],
                ["git", "-C", str(root), "-c", "user.email=t@t",
                 "-c", "user.name=t", "commit", "-q", "-m", "init"]):
        subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=False)


def git_commit(root, message):
    subprocess.run(["git", "-C", str(root), "add", "-A"],
                   capture_output=True, text=True, check=False)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "-q", "-m", message],
                   capture_output=True, text=True, check=False)


def main():
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        for stack in ("python-cli", "web"):
            root = base / f"starter-{stack}"
            root.mkdir()
            p = run_tam(root, "init", "--stack", stack)
            check(p.returncode == 0 and f"scaffolded {stack} project" in p.stdout,
                  f"init scaffolds {stack}")
            check((root / "tam.toml").is_file() and (root / "spec" / "core.md").is_file()
                  and (root / "AGENTS.md").is_file()
                  and (root / ".github" / "workflows" / "ci.yml").is_file(),
                  f"init writes config, spec, AGENTS and CI for {stack}")
            check(not any("__pycache__" in p.parts or p.suffix == ".pyc"
                          for p in root.rglob("*")),
                  f"init skips bytecode/cache artifacts for {stack}")
            generated_agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            check(f"{ROOT}/SKILL.md" in generated_agents
                  and f"{ROOT}/scripts/tam.py" in generated_agents,
                  f"generated AGENTS defines SKILL_DIR paths for {stack}")
            ci_text = (root / ".github" / "workflows" / "ci.yml").read_text(
                encoding="utf-8")
            check("actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683" in ci_text
                  and "actions/checkout@v4" not in ci_text,
                  f"init pins checkout action for {stack}")
            p = run_tam(root, "check")
            check(p.returncode == 0 and "tam check: ok" in p.stdout,
                  f"{stack} starter passes tam check")
            p = run_tam(root, "verify", "--full")
            check(p.returncode == 0 and "tam verify: PASS" in p.stdout,
                  f"{stack} starter passes verify --full")
            p = run_tam(root, "ship", "--dry-run")
            check(p.returncode == 0 and "would run:" in p.stdout,
                  f"{stack} starter ship --dry-run prints release command")
            check(not (root / ".tam" / "metrics.jsonl").read_text(
                encoding="utf-8").count('"stage": "ship"'),
                f"{stack} dry-run does not record ship")
            p = run_tam(root, "init", "--stack", stack)
            check(p.returncode == 1 and "not empty" in p.stdout + p.stderr,
                  f"init refuses non-empty directory ({stack})")

        flutter = base / "starter-flutter"
        flutter.mkdir()
        p = run_tam(flutter, "init", "--stack", "flutter")
        check(p.returncode == 0 and "validate locally with flutter test" in p.stdout,
              "flutter init states generation-only validation")
        check((flutter / "pubspec.yaml").is_file()
              and (flutter / "lib" / "main.dart").is_file()
              and (flutter / "test" / "widget_test.dart").is_file(),
              "flutter starter files generated")
        p = run_tam(flutter, "check")
        check(p.returncode == 0, "flutter starter passes structural tam check")
        p = run_tam(flutter, "init", "--stack", "bogus")
        check(p.returncode == 2, "invalid stack is usage error")

        p = run_tam(ROOT, "check")
        check(p.returncode == 0 and "tam check: ok" in p.stdout,
              "repository vNext spec passes tam check")

        example = base / "example"
        shutil.copytree(EXAMPLE, example)
        check((example / ".gitignore").is_file()
              and ".tam/" in (example / ".gitignore").read_text(encoding="utf-8"),
              "worked example gitignores .tam and caches")
        p = run_tam(example, "check")
        check(p.returncode == 0, "worked example passes check")
        p = run_tam(example, "verify", "--full")
        check(p.returncode == 0 and "tam verify: PASS" in p.stdout,
              "worked example passes full verify")
        p = run_tam(example, "ship", "--dry-run")
        check(p.returncode == 0 and "notes-cli release ready" in p.stdout,
              "worked example ship dry-run works")
        p = run_tam(example, "ship")
        check(p.returncode == 1 and "release evidence" in p.stdout + p.stderr,
              "ship actual requires release evidence")

    with tempfile.TemporaryDirectory() as td:
        work = Path(td) / "notes-change"
        shutil.copytree(EXAMPLE, work)
        git_init(work)
        p = run_tam(work, "start", "add-remove", "--tier", "normal")
        check(p.returncode == 0 and (work / "spec" / "changes" / "add-remove.md").is_file(),
              "start scaffolds an open change on the example")
        started = (work / "spec" / "changes" / "add-remove.md").read_text(encoding="utf-8")
        base_line = next(line for line in started.splitlines()
                         if line.startswith("base: "))
        change = (
            "# Change: add-remove\n"
            "change: add-remove\n"
            "tier: normal\n"
            "owner: owner\n"
            "user: note taker\n"
            "outcome: a saved note can be removed\n"
            "stop: notes cannot be removed\n"
            "riskiest_unknown: index bounds\n"
            "test_author: reviewer\n"
            f"{base_line}\n\n"
            "## Why\nReaders need to remove a note.\n\n"
            "## Tier\nNormal; small user-visible change with tests.\n\n"
            "## Risk\nLow; in-memory list only.\n\n"
            "## ADDED\n"
            "- [notes.remove] A note at a valid index is removed and reported.\n"
            "  check: test tests/test_notes.py\n\n"
            "## MODIFIED\n\n## REMOVED\n\n## Out of scope\nUndo and persistence.\n")
        (work / "spec" / "changes" / "add-remove.md").write_text(change, encoding="utf-8")
        notes_py = work / "notes.py"
        notes_py.write_text(
            notes_py.read_text(encoding="utf-8")
            + "\n\ndef remove_note(notes, index):\n"
              "    if 0 <= index < len(notes):\n"
              "        return notes.pop(index)\n"
              "    return None\n",
            encoding="utf-8")
        test_py = work / "tests" / "test_notes.py"
        test_py.write_text(
            test_py.read_text(encoding="utf-8").replace(
                "from notes import add_note, note_count",
                "from notes import add_note, note_count, remove_note").replace(
                "    def test_note_count(self):",
                "    def test_remove_note(self):\n"
                "        notes = ['a', 'b']\n"
                "        self.assertEqual(remove_note(notes, 0), 'a')\n"
                "        self.assertEqual(notes, ['b'])\n\n"
                "    def test_note_count(self):"),
            encoding="utf-8")
        p = run_tam(work, "check")
        check(p.returncode == 0, "scripted change delta passes check")
        p = run_tam(work, "verify", "--affected")
        ev = json.loads((work / ".tam" / "evidence.json").read_text(encoding="utf-8"))
        ids = {r["id"] for r in ev["rules"]}
        check(p.returncode == 0 and "notes.remove" in ids and "core.local" in ids,
              "scripted change verify --affected checks delta rule + core invariants")
        p = run_tam(work, "merge", "add-remove")
        check(p.returncode == 0 and (work / "spec" / "history" / "add-remove.md").is_file(),
              "scripted change merges and archives delta")
        p = run_tam(work, "verify", "--full")
        check(p.returncode == 0, "scripted change full verify passes")
        git_commit(work, "add remove note")
        p = run_tam(work, "approve", "--scope", "--acceptance", "--release", "--by", "owner")
        check(p.returncode == 0, "owner gates approved for example change")
        p = run_tam(work, "verify", "--full", "--release")
        check(p.returncode == 0 and "release" in p.stdout,
              "example change passes release verify")
        p = run_tam(work, "ship")
        check(p.returncode == 0 and "release command succeeded" in p.stdout,
              "example change ships through configured release command")
        metrics = [json.loads(line) for line in
                   (work / ".tam" / "metrics.jsonl").read_text(
                       encoding="utf-8").splitlines() if line.strip()]
        check(metrics[-1]["stage"] == "ship" and metrics[-1]["change"] == "add-remove",
              "ship transition recorded after release command")
        p = run_tam(work, "status")
        check("pending Learn decision: add-remove" in p.stdout,
              "status shows pending Learn after ship")
        p = run_tam(work, "learn", "continue", "--outcome", "not metered")
        check(p.returncode == 0, "learn records outcome after ship")
        p = run_tam(work, "status")
        check("pending Learn decision: none" in p.stdout,
              "learn clears pending Learn in status")
        report = work / "reports" / "report.md"
        p = run_tam(work, "report", "--out", str(report))
        text = report.read_text(encoding="utf-8") if report.is_file() else ""
        check(p.returncode == 0 and report.is_file()
              and "## Evidence" in text and "## Metrics" in text
              and "## Learn" in text and "Continue" not in text,
              "tam report writes the single optional report")
        p = run_tam(work, "report")
        check(p.returncode == 0 and "# TAM run report" in p.stdout,
              "tam report prints to stdout by default")

    with tempfile.TemporaryDirectory() as td:
        work = Path(td) / "failing-release"
        shutil.copytree(EXAMPLE, work)
        cfg = (work / "tam.toml").read_text(encoding="utf-8")
        cfg = cfg.replace("print('notes-cli release ready')",
                          "import sys; sys.exit(1)")
        (work / "tam.toml").write_text(cfg, encoding="utf-8")
        git_init(work)
        p = run_tam(work, "approve", "--scope", "--acceptance", "--release")
        check(p.returncode == 0, "gates approved for failing release project")
        p = run_tam(work, "verify", "--full", "--release")
        check(p.returncode == 0, "release verify passes before failing ship")
        p = run_tam(work, "ship")
        check(p.returncode == 1 and "release command failed" in p.stdout + p.stderr,
              "ship propagates release command failure")
        events = [json.loads(line) for line in
                  (work / ".tam" / "metrics.jsonl").read_text(
                      encoding="utf-8").splitlines() if line.strip()]
        check(not any(e.get("stage") == "ship" for e in events),
              "failed release does not record a ship transition")

    if failures:
        print("tam e2e tests FAILED:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print(f"tam e2e tests ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
