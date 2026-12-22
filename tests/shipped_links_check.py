#!/usr/bin/env python3
"""Check that relative links in SHIPPED docs resolve inside the install zip.

The install zip is curated (maintainer/make_release.py EXCLUDES), so a shipped
document that links relatively to an excluded file is a dead link in what users
installed (discovery T-05). Uses git's own pathspec matching for the shipped
set.

Run: python3 tests/shipped_links_check.py   (from anywhere in the repo)
Exit: 0 ok, 1 broken links, 2 error.
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "make_release", ROOT / "maintainer" / "make_release.py")
mr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mr)

LINK_RE = re.compile(
    r'!?\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)|<img[^>]+src="([^"]+)"')


def shipped_files():
    cmd = ["git", "-C", str(ROOT), "ls-files", "-z", "--", ".", *mr.EXCLUDES]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0:
        print(f"ERROR: git ls-files failed: {proc.stderr.decode()[:200]}",
              file=sys.stderr)
        sys.exit(2)
    return {p for p in proc.stdout.decode().split("\0") if p}


def main():
    shipped = shipped_files()
    if not shipped:
        print("ERROR: empty shipped set", file=sys.stderr)
        return 2
    problems = []
    checked = 0
    for rel in sorted(shipped):
        if not rel.endswith(".md"):
            continue
        text = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
        base = Path(rel).parent
        for m in LINK_RE.finditer(text):
            tgt = m.group(1) or m.group(2)
            if not tgt or re.match(r"^[a-z]+:", tgt) or tgt.startswith("#"):
                continue
            try:
                norm = str((base / tgt).resolve().relative_to(ROOT)).replace("\\", "/")
            except ValueError:
                problems.append(f"{rel}: {tgt} (outside the repo)")
                continue
            checked += 1
            if norm not in shipped and not any(p.startswith(norm + "/") for p in shipped):
                problems.append(f"{rel}: {tgt}")
    if problems:
        print("shipped links check FAILED (target excluded from the install zip):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"shipped links check ok ({checked} relative links across the shipped docs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
