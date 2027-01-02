#!/usr/bin/env python3
"""Check links, anchors and tag pins in SHIPPED docs (D7, D164, D196).

The install zip is curated (maintainer/make_release.py EXCLUDES), so a shipped
document that links relatively to an excluded file is a dead link in what users
installed (discovery T-05). Also validates section anchors and D7 tag-pinned
absolute GitHub URLs without network access. Uses git's own pathspec matching.

Run: python3 tests/shipped_links_check.py [--selftest]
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
    r'!?\[[^\]]*\]\((?:([^)#\s]*))?(?:#([^)\s]*))?\)|<img[^>]+src="([^"]+)"')
TAG_RE = re.compile(
    r"/(?:blob|releases/download|releases/tag)/v\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?/|"
    r"raw\.githubusercontent\.com/jjjardev/the-artifact-method/"
    r"v\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?/")
GITHUB_BASE = "https://github.com/jjjardev/the-artifact-method"
RAW_BASE = "https://raw.githubusercontent.com/jjjardev/the-artifact-method"


def shipped_files():
    cmd = ["git", "-C", str(ROOT), "ls-files", "-z", "--cached",
           "--others", "--exclude-standard", "--", ".", *mr.EXCLUDES]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0:
        print(f"ERROR: git ls-files failed: {proc.stderr.decode()[:200]}", file=sys.stderr)
        sys.exit(2)
    return {p for p in proc.stdout.decode().split("\0") if p}


def slug(heading):
    """GitHub-style heading anchor slug."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return s.strip().replace(" ", "-")


def anchors(text):
    return {slug(m.group(1)) for m in re.finditer(r"(?m)^#{1,6}\s+(.+?)\s*$", text)}


def check_docs(docs, shipped):
    """Return (problems, checked_count) over {rel: text}."""
    problems, checked = [], 0
    for rel in sorted(docs):
        if not rel.endswith(".md"):
            continue
        text = docs[rel]
        base = Path(rel).parent
        for m in LINK_RE.finditer(text):
            tgt = m.group(1) or m.group(3)
            anchor = m.group(2)
            if not tgt and not anchor:
                continue
            checked += 1
            if tgt and (tgt.startswith(GITHUB_BASE) or tgt.startswith(RAW_BASE)):
                if "/security/advisories/" in tgt or "/issues/" in tgt:
                    continue  # reporting endpoints are not content pins
                if not TAG_RE.search(tgt + "/"):
                    problems.append(f"{rel}: {tgt} (not tag-pinned to vX.Y.Z)")
                continue
            if not tgt:
                if anchor not in anchors(text):
                    problems.append(f"{rel}: #{anchor} (missing local anchor)")
                continue
            if re.match(r"^[a-z]+:", tgt):
                continue
            try:
                norm = str((base / tgt).resolve().relative_to(ROOT)).replace("\\", "/")
            except ValueError:
                problems.append(f"{rel}: {tgt} (outside the repo)")
                continue
            if norm not in shipped and not any(p.startswith(norm + "/") for p in shipped):
                problems.append(f"{rel}: {tgt}")
                continue
            if anchor and norm in docs and anchor not in anchors(docs[norm]):
                problems.append(f"{rel}: {norm}#{anchor} (missing anchor)")
    return problems, checked


def selftest():
    """Uniform check()-based selftest with negative cases (D169/V1-2)."""
    failures = []

    def check(cond, label):
        if not cond:
            failures.append(label)

    docs = {"docs/a.md": "# Title\n\n## Section One\n",
            "README.md": "# Readme\n\n[ok](docs/a.md#section-one)\n"
                         "[bad](docs/a.md#missing)\n"
                         "[out](../outside.md)\n"
                         f"[main]({GITHUB_BASE}/blob/main/README.md)\n"
                         f"[tag]({GITHUB_BASE}/blob/v0.10.0/README.md)\n"
                         "[local](#section-one)\n"}
    problems, checked = check_docs(docs, set(docs))
    check(checked == 6, "expected 6 links checked")
    check(any("#missing" in p for p in problems), "missing anchor not caught")
    check(any("outside the repo" in p for p in problems), "outside-repo link not caught")
    check(any("not tag-pinned" in p for p in problems), "unpinned URL not caught")
    check(not any("v0.10.0" in p for p in problems), "tag-pinned URL falsely flagged")
    if failures:
        print("selftest FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("selftest ok (5 checks)")
    return 0


def main():
    argv = sys.argv[1:]
    if "--selftest" in argv:
        if [a for a in argv if a != "--selftest"]:
            print(f"ERROR: unexpected argument(s): {' '.join(argv)}", file=sys.stderr)
            return 2
        return selftest()
    if argv:
        print(f"ERROR: unexpected argument(s): {' '.join(argv)}", file=sys.stderr)
        return 2
    shipped = shipped_files()
    if not shipped:
        print("ERROR: empty shipped set", file=sys.stderr)
        return 2
    docs = {rel: (ROOT / rel).read_text(encoding="utf-8", errors="replace")
            for rel in sorted(shipped) if rel.endswith(".md")}
    problems, checked = check_docs(docs, shipped)
    if problems:
        print("shipped links check FAILED (target excluded, bad anchor or unpinned URL):")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"shipped links check ok ({checked} links across the shipped docs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
