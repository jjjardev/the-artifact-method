#!/usr/bin/env python3
"""World-readable docs checks: word caps, SKILL refs, README command drift."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAM = ROOT / "scripts" / "tam.py"
checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def words(path):
    return len(path.read_text(encoding="utf-8").split())


def main():
    skill = ROOT / "SKILL.md"
    readme = ROOT / "README.md"
    agents = ROOT / "AGENTS.md"
    refs = sorted((ROOT / "references").glob("*.md"))
    check(len(refs) == 5, "references has exactly five markdown files")
    ref_words = sum(words(p) for p in refs)
    skill_words = words(skill)
    readme_words = words(readme)
    agents_words = words(agents)
    total = skill_words + ref_words + readme_words + agents_words
    check(skill_words <= 1300, f"SKILL.md <= 1300 words ({skill_words})")
    check(ref_words <= 3000, f"references <= 3000 words ({ref_words})")
    check(readme_words <= 400, f"README.md <= 400 words ({readme_words})")
    check(agents_words <= 150, f"AGENTS.md <= 150 words ({agents_words})")
    check(total <= 5339, f"live prose <= 5339 words ({total})")
    reduction = 100.0 * (1 - total / 13348)
    check(reduction >= 60.0, f"live prose reduced at least 60% ({reduction:.1f}%)")
    pointer_words = words(ROOT / "The_Artifact_Method.md")
    check(pointer_words <= 50, f"The_Artifact_Method.md is a short pointer ({pointer_words})")

    skill_text = skill.read_text(encoding="utf-8")
    for token in sorted(set(re.findall(
            r"`((?:references|templates|stacks)/[A-Za-z0-9_./-]*)`", skill_text))):
        target = ROOT / token
        if token.endswith("/"):
            check(target.is_dir(), f"SKILL directory reference exists: {token}")
        else:
            check(target.is_file(), f"SKILL file reference exists: {token}")
    for name in ("core", "feature", "delta", "decisions", "AGENTS", "HANDOFF"):
        check((ROOT / "templates" / f"{name}.md").is_file(),
              f"template exists: {name}.md")
    for stack in ("python-cli", "web", "flutter"):
        check((ROOT / "stacks" / stack).is_dir(), f"stack exists: {stack}")

    help_out = subprocess.run([sys.executable, str(TAM), "--help"], cwd=ROOT,
                              capture_output=True, text=True, check=False)
    check(help_out.returncode == 0, "tam --help exits 0")
    brace = re.search(r"\{([a-z,]+)\}", help_out.stdout)
    cli_commands = set(brace.group(1).split(",")) if brace else set()
    readme_text = readme.read_text(encoding="utf-8")
    readme_commands = set(re.findall(r"\btam ([a-z]+)", readme_text))
    check(bool(cli_commands), "CLI subcommand list readable from --help")
    check(cli_commands <= readme_commands,
          f"README lists every tam subcommand (missing {sorted(cli_commands - readme_commands)})")
    check(readme_commands <= cli_commands,
          f"README has no unknown tam command (extra {sorted(readme_commands - cli_commands)})")

    old_terms = re.compile(r"\b(Oracle|Scribe|Swarm)\b")
    for path in [skill, readme, agents] + refs:
        if path.name == "migrate.md":
            continue
        check(old_terms.search(path.read_text(encoding="utf-8")) is None,
              f"plain terminology only in {path.relative_to(ROOT)}")
    templates_text = ""
    for path in sorted((ROOT / "templates").glob("*.md")):
        templates_text += path.read_text(encoding="utf-8")
    check(old_terms.search(templates_text) is None, "plain terminology only in templates")

    print(f"live prose: {total} words (SKILL {skill_words}, refs {ref_words}, "
          f"README {readme_words}, AGENTS {agents_words}); "
          f"{reduction:.1f}% smaller than 13348")
    if failures:
        print("tam docs test FAILED:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print(f"tam docs test ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
