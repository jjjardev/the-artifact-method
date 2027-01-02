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
    baseline = 13229
    check(skill_words <= 1300, f"SKILL.md <= 1300 words ({skill_words})")
    check(ref_words <= 3000, f"references <= 3000 words ({ref_words})")
    check(readme_words <= 400, f"README.md <= 400 words ({readme_words})")
    check(agents_words <= 150, f"AGENTS.md <= 150 words ({agents_words})")
    check(total <= int(baseline * 0.4),
          f"live prose at least 60% smaller than v0.19.0 ({total} vs {baseline})")
    reduction = 100.0 * (1 - total / baseline)
    check(reduction >= 60.0, f"live prose reduced at least 60% ({reduction:.1f}%)")
    pointer_words = words(ROOT / "The_Artifact_Method.md")
    check(pointer_words <= 50, f"The_Artifact_Method.md is a short pointer ({pointer_words})")

    skill_text = skill.read_text(encoding="utf-8")
    check("python3 <SKILL_DIR>/scripts/tam.py" in skill_text,
          "SKILL.md defines the tam invocation for fresh installs")
    agents_text = agents.read_text(encoding="utf-8")
    check("<SKILL_DIR>/SKILL.md" in agents_text
          and "python3 <SKILL_DIR>/scripts/tam.py" in agents_text,
          "repo AGENTS.md points at SKILL_DIR paths")
    template_agents = (ROOT / "templates" / "AGENTS.md").read_text(encoding="utf-8")
    check("<SKILL_DIR>/SKILL.md" in template_agents
          and "python3 <SKILL_DIR>/scripts/tam.py" in template_agents,
          "starter AGENTS template defines the tam invocation")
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
    readme_commands = set(re.findall(r"\btam\s+([a-z]+)", readme_text))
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

    sentences = {}
    for path in [skill] + refs:
        text = path.read_text(encoding="utf-8").replace("\n", " ")
        for sent in re.split(r"(?<=[.!?])\s+", text):
            sent = " ".join(sent.split())
            if len(sent.split()) < 8:
                continue
            key = sent.lower()
            if key in sentences and sentences[key] != path.name:
                check(False, f"duplicate method sentence in {sentences[key]} and {path.name}: {sent[:60]}")
            sentences[key] = path.name
    stale_markers = ("assets/AGENTS.template.md", "references/target-bridge.md",
                     "references/security-axis.md", "independent-case-study",
                     "interview me for a spec", "gate-check.py")
    for path in [skill, readme, ROOT / "SECURITY.md"] + refs + sorted(
            (ROOT / "docs").glob("*.md")):
        if path.name == "migration-pilot.md" or path.name == "case-studies.md":
            continue
        text = path.read_text(encoding="utf-8")
        for marker in stale_markers:
            check(marker not in text,
                  f"no stale reference {marker!r} in {path.relative_to(ROOT)}")

    print(f"live prose: {total} words (SKILL {skill_words}, refs {ref_words}, "
          f"README {readme_words}, AGENTS {agents_words}); "
          f"{reduction:.1f}% smaller than v0.19.0 ({baseline})")
    if failures:
        print("tam docs test FAILED:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print(f"tam docs test ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
