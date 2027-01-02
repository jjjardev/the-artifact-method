#!/usr/bin/env python3
"""Repo secret-pattern and ignore-file audit with a built-in selftest."""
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
ALLOWLIST_MATCHES = {
    "api_key=abcdef1234567890",
    "api_key=abcdef1234567890.",
    "api_key=abcdef123456",
    "token = hunter2spaced",
}
IGNORE_REQUIRED = (".tam/", ".webtap/", ".uitap/", ".env", "*.log",
                   "__pycache__/")
SENSITIVE_NAME_RE = re.compile(
    r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|.*\.pem|.*\.key|.*\.jks|.*\.p12|"
    r"state\.json|credentials\.json)$")


def secret_hits(line):
    labels = []
    for label, pattern in PATTERNS:
        for match in pattern.finditer(line):
            if match.group(0) in ALLOWLIST_MATCHES:
                continue
            labels.append(label)
            break
    return labels


def ignore_problems(text):
    entries = {ln.strip() for ln in text.splitlines()
               if ln.strip() and not ln.lstrip().startswith("#")}
    return [f".gitignore missing required entry: {entry}"
            for entry in IGNORE_REQUIRED if entry not in entries]


def sensitive_name(rel):
    return SENSITIVE_NAME_RE.search(rel) is not None


def selftest():
    failures = []

    def check(cond, label):
        if not cond:
            failures.append(label)

    samples = [
        "-----BEGIN " + "RSA PRIVATE KEY-----",
        "ghp_" + "A" * 24,
        "sk-" + "A" * 20,
        "eyJ" + "A" * 10 + "." + "B" * 10 + "." + "C" * 10,
        "xoxb-" + "1" * 12,
        "AKIA" + "A" * 16,
        "authorization: bearer " + "A" * 16,
        "api_key=" + "A" * 20,
    ]
    for sample in samples:
        check(bool(secret_hits(sample)), f"positive secret detection: {sample[:12]}")
    check(secret_hits("api_key=abcdef1234567890") == [],
          "exact allowlisted fixture is ignored")
    check(bool(secret_hits("api_key=abcdef1234567890 password=" + "A" * 16)),
          "allowlist does not hide a second secret on the same line")
    check(ignore_problems(".tam/\n.webtap/\n.uitap/\n.env\n*.log\n__pycache__/\n") == [],
          "complete ignore file passes")
    check(bool(ignore_problems("# .tam/\n.webtap/\n.uitap/\n.env\n*.log\n__pycache__/\n")),
          "commented ignore entry fails")
    check(bool(ignore_problems(".tam-extra/\n.webtap/\n.uitap/\n.env\n*.log\n__pycache__/\n")),
          "longer pattern does not satisfy exact ignore entry")
    check(sensitive_name(".env") and sensitive_name("keys/id_rsa")
          and sensitive_name("certs/a.pem") and not sensitive_name("src/app.py"),
          "sensitive filename detection")
    return failures


def repo_files():
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others",
         "--exclude-standard"], capture_output=True, check=False)
    if proc.returncode != 0:
        return []
    return sorted(p for p in proc.stdout.decode("utf-8").split("\0") if p)


def main():
    selftest_failures = selftest()
    if selftest_failures:
        print("secret audit selftest FAILED:")
        for item in selftest_failures:
            print(f"  - {item}")
        return 1
    problems = []
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    problems.extend(ignore_problems(ignore))
    for rel in repo_files():
        if sensitive_name(rel):
            problems.append(f"tracked sensitive-looking file: {rel}")
        path = ROOT / rel
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for label in secret_hits(line):
                problems.append(f"{rel}:{lineno}: secret-pattern match ({label})")
    if problems:
        print("secret audit FAILED:")
        for item in problems:
            print(f"  - {item}")
        return 1
    print("secret audit ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
