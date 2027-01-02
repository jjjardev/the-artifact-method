#!/usr/bin/env python3
"""Repo secret-pattern and ignore-file audit (stdlib only, repo-only gate)."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("github token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("openai-style key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
    ("slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("bearer token", re.compile(
        r"authorization:\s*bearer\s+[A-Za-z0-9._~+/=-]{12,}", re.IGNORECASE)),
    ("credential assignment", re.compile(
        r"\b(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"]?"
        r"[A-Za-z0-9._~+/=-]{12,}", re.IGNORECASE)),
)
IGNORE_REQUIRED = (".tam/", ".webtap/", ".uitap/", ".env", "*.log",
                   "__pycache__/")
ALLOWLIST = ("api_key=abcdef1234567890", "api_key=abcdef123456",
             "token = hunter2spaced", "hunter2spaced")
SENSITIVE_NAME_RE = re.compile(
    r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|.*\.pem|.*\.key|.*\.jks|.*\.p12|"
    r"state\.json|credentials\.json)$")


def repo_files():
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard"], capture_output=True, check=False)
    if proc.returncode != 0:
        return []
    return sorted(p for p in proc.stdout.decode("utf-8").split("\0") if p)


def main():
    problems = []
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for entry in IGNORE_REQUIRED:
        if entry not in ignore:
            problems.append(f".gitignore missing required entry: {entry}")
    for rel in repo_files():
        if SENSITIVE_NAME_RE.search(rel):
            problems.append(f"tracked sensitive-looking file: {rel}")
        path = ROOT / rel
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            if any(fragment in line for fragment in ALLOWLIST):
                continue
            for label, pattern in PATTERNS:
                if pattern.search(line):
                    problems.append(
                        f"{rel}:{lineno}: secret-pattern match ({label})")
    if problems:
        print("secret audit FAILED:")
        for item in problems:
            print(f"  - {item}")
        return 1
    print("secret audit ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
