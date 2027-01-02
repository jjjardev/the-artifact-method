#!/usr/bin/env python3
"""Install-payload manifest test: references present, repo-only files absent."""
import importlib.util
import io
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "make_release", ROOT / "maintainer" / "make_release.py")
mr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mr)
checks = 0
failures = []


def check(cond, label):
    global checks
    checks += 1
    if not cond:
        failures.append(label)


def shipped_paths():
    cmd = ["git", "-C", str(ROOT), "ls-files", "-z", "--cached",
           "--others", "--exclude-standard", "--", ".", *mr.EXCLUDES]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0:
        return []
    return sorted(p for p in proc.stdout.decode().split("\0") if p)


def main():
    paths = shipped_paths()
    check(bool(paths), "shipped file set is non-empty")
    path_set = set(paths)
    for required in mr.ATTESTED_FILES:
        check(required in path_set, f"attested shipped file present: {required}")
    for bad_prefix in ("spec/", "tests/", "maintainer/", "legacy/spec/",
                       "legacy/archive/", "handoffs/", ".github/"):
        check(not any(p.startswith(bad_prefix) for p in paths),
              f"repo-only prefix absent: {bad_prefix}")
    for bad_file in ("HANDOFF.md", "AGENTS.md", "CHANGELOG.md", "ROADMAP.md",
                     "POSITIONING.md", "RELEASE.md", "CONTRIBUTING.md",
                     "ruff.toml", "skills.sh.json", ".gitignore", "tam.toml",
                     "docs/migration-pilot.md"):
        check(bad_file not in path_set, f"repo-only file absent: {bad_file}")
    check(not any(p.endswith(".png") for p in paths), "no PNGs in install payload")
    check(not mr.denied_shipped(paths), "denylist finds no repo-only/credential files")
    check(all((ROOT / p).is_file() for p in paths), "every shipped path exists")

    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    for token in sorted(set(re.findall(
            r"`((?:references|templates|stacks|scripts)/[A-Za-z0-9_./-]*)`", skill))):
        if token.endswith("/"):
            check(any(p.startswith(token) for p in paths),
                  f"SKILL directory reference in payload: {token}")
        else:
            check(token in path_set, f"SKILL file reference in payload: {token}")
    for name in ("uitap.py", "webtap.py", "scope-check.py"):
        check(f"scripts/{name}" in path_set, f"SKILL-named script in payload: {name}")
    check("legacy/scripts/verify-spec-outputs.sh" in path_set
          and "legacy/scripts/spec-diff.py" in path_set,
          "legacy verifier runtime ships for tam check --legacy")

    with tempfile.TemporaryDirectory() as td:
        tar_buf = io.BytesIO()
        with tarfile.open(fileobj=tar_buf, mode="w") as tf:
            for rel in paths:
                data = (ROOT / rel).read_bytes()
                info = tarfile.TarInfo(rel)
                info.size = len(data)
                info.mode = 0o644
                tf.addfile(info, io.BytesIO(data))
        zip_path = Path(td) / "payload.zip"
        members = mr.build_skill_zip_from_tar(tar_buf.getvalue(), zip_path)
        check(sorted(members) == paths, "built zip contains the exact shipped set")
        with zipfile.ZipFile(zip_path) as zf:
            names = {n[len("the-artifact-method/"):] for n in zf.namelist()
                     if not n.endswith("/")}
        check(names == path_set, "zip namelist matches shipped set")
        check(not any(n.startswith(("spec/", "tests/", "maintainer/",
                                    "legacy/archive/", "legacy/spec/"))
                      for n in names), "zip has no legacy spec/tests/maintainer")

    if failures:
        print("install manifest test FAILED:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print(f"install manifest test ok ({checks} checks)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
