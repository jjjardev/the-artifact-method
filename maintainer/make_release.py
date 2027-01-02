#!/usr/bin/env python3
"""make_release.py: build release assets from a tagged tree in one command.

Usage: make_release.py <X.Y.Z> [--dry-run] [--publish] [--verify-published]
                       [--from-sweep-log FILE] [--out-dir DIR]

Mechanizes RELEASE.md section 4-5: runs (or parses) the pre-push sweep,
extracts the stable result lines into evidence/SELFTEST.txt + complete
TEST_NOTES.md (no placeholders), hashes every
shipped file from the *tag archive* (not the worktree) into
SHA256SUMS, builds the curated skill zip and the evidence
zip, and drafts release notes from the CHANGELOG section. Without
--publish it only prints the exact `gh release create` command.
--verify-published re-downloads the assets and re-checks the chain.

Preflight (exit 2, nothing written): clean tree, tag vX.Y.Z exists and
points at HEAD, SKILL.md frontmatter version == X.Y.Z, all attested
files present in the tag. The release *commit* itself is still manual
(bump-version.py handles the stamps; see RELEASE.md).

Exit codes: 0 ok, 1 sweep/verification failed, 2 usage/preflight error.
Unknown options are errors (never silently ignored); value flags accept
both `--flag value` and `--flag=value`.
"""
import os
import re
import shlex
import subprocess
import sys
import tempfile
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Required core set, relative to the unzipped skill folder. Every entry must
# exist in the tag and in the curated install zip; prompt_sync_check.py
# asserts that. SHA256SUMS itself covers every file the zip ships (a full
# manifest, re-verified by download in --verify-published).
ATTESTED_FILES = (
    "SKILL.md", "The_Artifact_Method.md", "README.md", "SECURITY.md",
    "LICENSE", "scripts/tam.py",
    "scripts/tamlib/__init__.py", "scripts/tamlib/actions.py",
    "scripts/tamlib/approvals.py", "scripts/tamlib/check.py",
    "scripts/tamlib/config.py", "scripts/tamlib/context.py",
    "scripts/tamlib/flows.py", "scripts/tamlib/initcmd.py",
    "scripts/tamlib/legacy.py", "scripts/tamlib/merge.py",
    "scripts/tamlib/metrics.py", "scripts/tamlib/migrate.py",
    "scripts/tamlib/report.py", "scripts/tamlib/ship.py",
    "scripts/tamlib/spec.py", "scripts/tamlib/status.py",
    "scripts/tamlib/testrun.py", "scripts/tamlib/verify.py",
    "scripts/uitap.py", "scripts/webtap.py", "scripts/ac-runner.py",
    "scripts/scope-check.py",
    "references/spec-format.md", "references/tiers-and-review.md",
    "references/security.md", "references/build-and-verify.md",
    "references/migrate.md",
    "templates/core.md", "templates/feature.md", "templates/delta.md",
    "templates/decisions.md", "templates/AGENTS.md", "templates/HANDOFF.md",
    "stacks/python-cli/main.py", "stacks/python-cli/tests/__init__.py",
    "stacks/python-cli/tests/test_main.py", "stacks/web/src/index.html",
    "stacks/web/tests/__init__.py", "stacks/web/tests/test_web.py",
    "stacks/flutter/pubspec.yaml", "stacks/flutter/lib/main.dart",
    "stacks/flutter/test/widget_test.dart",
    "docs/uitap.md", "docs/webtap.md", "docs/flow.md", "docs/quickstart.md",
    "docs/comparison-protocol.md", "docs/STRUCTURE.md",
    "legacy/scripts/verify-spec-outputs.sh", "legacy/scripts/spec-diff.py",
    "legacy/references/spec-schema.json",
    "examples/notes-cli/tam.toml", "examples/notes-cli/notes.py",
    "examples/notes-cli/tests/__init__.py",
    "examples/notes-cli/tests/test_notes.py",
    "examples/notes-cli/spec/core.md",
    "examples/notes-cli/spec/decisions.md",
    "examples/notes-cli/spec/features/notes.md",
)

# Contract: repo-only surfaces excluded from the install zip (curated skill payload).
EXCLUDES = (
    ":(exclude).github/**", ":(exclude)spec/**", ":(exclude)tests/**",
    ":(exclude)maintainer/**", ":(exclude)legacy/archive/**",
    ":(exclude)legacy/spec/**", ":(exclude)legacy/handoffs/**",
    ":(exclude)assets/demo/**", ":(exclude)assets/png/**",
    ":(exclude)assets/social-preview.png", ":(exclude)assets/favicon.svg",
    ":(exclude)CHANGELOG.md", ":(exclude)ROADMAP.md",
    ":(exclude)POSITIONING.md", ":(exclude)RELEASE.md",
    ":(exclude)CONTRIBUTING.md", ":(exclude)HANDOFF.md",
    ":(exclude)AGENTS.md", ":(exclude)ruff.toml", ":(exclude)skills.sh.json",
    ":(exclude).gitignore", ":(exclude)docs/case-study-monofile.md",
    ":(exclude)docs/case-study-cubbifile.md",
    ":(exclude)docs/migration-pilot.md", ":(exclude)tam.toml",
)

SWEEP = [
    ("py_compile", [sys.executable, "-m", "py_compile"] +
     [str(p) for p in sorted(ROOT.glob("scripts/*.py"))] +
     [str(p) for p in sorted(ROOT.glob("scripts/tamlib/*.py"))] +
     [str(p) for p in sorted(ROOT.glob("maintainer/*.py"))] +
     [str(p) for p in sorted(ROOT.glob("tests/*.py"))] +
     [str(p) for p in sorted(ROOT.glob("legacy/scripts/*.py"))] +
     [str(p) for p in sorted(ROOT.glob("legacy/archive/scripts/*.py"))] +
     [str(p) for p in sorted(ROOT.glob("stacks/**/*.py"))] +
     [str(p) for p in sorted(ROOT.glob("examples/**/*.py"))]),
    ("ruff", ["ruff", "check", "scripts", "maintainer", "tests",
              "legacy/scripts", "legacy/archive/scripts", "stacks",
              "examples"]),
    ("uitap selftest", [sys.executable, "scripts/uitap.py", "selftest"]),
    ("webtap selftest", [sys.executable, "scripts/webtap.py", "selftest"]),
    ("ac-runner selftest", [sys.executable, "scripts/ac-runner.py", "selftest"]),
    ("scope-check selftest", [sys.executable, "scripts/scope-check.py", "selftest"]),
    ("tam core tests", [sys.executable, "tests/tam_core_test.py"]),
    ("tam verify tests", [sys.executable, "tests/tam_verify_test.py"]),
    ("tam migrate tests", [sys.executable, "tests/tam_migrate_test.py"]),
    ("tam e2e tests", [sys.executable, "tests/tam_e2e_test.py"]),
    ("tam docs test", [sys.executable, "tests/tam_docs_test.py"]),
    ("install manifest test", [sys.executable, "tests/install_manifest_test.py"]),
    ("uitap smoke (fake adb)", [sys.executable, "tests/uitap_smoke.py"]),
    ("webtap smoke (live)", [sys.executable, "tests/webtap_smoke.py"]),
    ("worked reference smoke (live)", [sys.executable, "tests/worked_reference_smoke.py"]),
    ("legacy verifier selftest", ["bash", "legacy/scripts/verify-spec-outputs.sh", "selftest"]),
    ("legacy verify spec/", ["bash", "legacy/scripts/verify-spec-outputs.sh", "legacy/spec"]),
    ("legacy spec-diff spec/", [sys.executable, "legacy/scripts/spec-diff.py", "legacy/spec"]),
    ("legacy verify minimal-spec", ["bash", "legacy/scripts/verify-spec-outputs.sh",
                                    "legacy/archive/examples/minimal-spec"]),
    ("legacy verify worked-reference", ["bash", "legacy/scripts/verify-spec-outputs.sh",
                                        "legacy/archive/examples/worked-reference/spec"]),
    ("ac-runner legacy coverage", [sys.executable, "scripts/ac-runner.py", "coverage", "legacy/spec"]),
    ("make_release check", [sys.executable, "tests/make_release_check.py"]),
    ("shipped links check", [sys.executable, "tests/shipped_links_check.py"]),
    ("hygiene check", [sys.executable, "tests/hygiene_check.py"]),
    ("secret audit", [sys.executable, "tests/secret_audit_check.py"]),
]

STEP_RESULT = {
    "py_compile": r"\A\s*\Z",
    "ruff": r"All checks passed!",
    "uitap selftest": r"selftest ok \(\d+ checks\)",
    "webtap selftest": r"selftest ok \(\d+ checks\)",
    "ac-runner selftest": r"selftest ok \(\d+ checks\)",
    "scope-check selftest": r"selftest ok \(\d+ checks\)",
    "tam core tests": r"tam core tests ok \(\d+ checks\)",
    "tam verify tests": r"tam verify tests ok \(\d+ checks\)",
    "tam migrate tests": r"tam migrate tests ok \(\d+ checks\)",
    "tam e2e tests": r"tam e2e tests ok \(\d+ checks\)",
    "tam docs test": r"tam docs test ok \(\d+ checks\)",
    "install manifest test": r"install manifest test ok \(\d+ checks\)",
    "uitap smoke (fake adb)": r"uitap smoke ok",
    "webtap smoke (live)": r"webtap smoke ok",
    "worked reference smoke (live)": r"worked reference smoke ok",
    "legacy verifier selftest": r"verify selftest: \d+/\d+ cases pass",
    "legacy verify spec/": r"result: PASS",
    "legacy spec-diff spec/": r"result: PASS",
    "legacy verify minimal-spec": r"result: PASS",
    "legacy verify worked-reference": r"result: PASS",
    "ac-runner legacy coverage": r"result: PASS",
    "make_release check": r"make_release check ok",
    "shipped links check": r"shipped links check ok",
    "hygiene check": r"hygiene check ok",
    "secret audit": r"secret audit ok",
}

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?$")

BLOCK_RE = re.compile(r"^=== (.+?) \(exit (-?\d+)\) ===$", re.MULTILINE)

# Contract: belt-and-braces on top of EXCLUDES: a force-added repo-only or credential
# file must never ship just because the denylist did not name its dir (P17).
DENY_SHIPPED = (
    r"(^|/)(\.env(\..*)?|\.webtap\.json|state\.json|last\.json|audit\.jsonl|"
    r"vault\.db|sweep\.log|credentials\.json|cookies\.txt|id_rsa|"
    r"id_ed25519|\.netrc|tokens\.sqlite|adbkey|[a-zA-Z0-9_-]+\.(pem|key|jks|p12))$",
    r"^HANDOFF\.md$",
    r"(^|/)(\.webtap|\.uitap|outbound_data|handoffs)/",
)


def denied_shipped(names):
    return [n for n in names
            if any(re.search(pat, n) for pat in DENY_SHIPPED)]


def parse_sweep_log(log_text, sweep_names):
    """(ok_step_names, problems): each step judged on its OWN output block.

    A missing or duplicated block, a non-zero exit, or a missing expected line
    is a problem - a sibling step's output can never satisfy another step.
    """
    marks = list(BLOCK_RE.finditer(log_text))
    blocks = {}
    for i, m in enumerate(marks):
        body = log_text[m.end():marks[i + 1].start() if i + 1 < len(marks)
                        else len(log_text)]
        blocks.setdefault(m.group(1), []).append((int(m.group(2)), body))
    problems = []
    missing = [n for n in sweep_names if n not in blocks]
    extra = [n for n in blocks if n not in sweep_names]
    if missing:
        problems.append("missing step(s): " + ", ".join(missing))
    if extra:
        problems.append("unknown step(s) in the log: " + ", ".join(extra))
    ok = []
    for name in sweep_names:
        runs = blocks.get(name) or []
        if not runs:
            continue
        # Invariant: every run must pass; a clean block never masks an earlier failure
        # and a fabricated --from-sweep-log cannot hide a failed step (S3).
        if len(runs) > 1:
            problems.append(f"{name}: duplicated block ({len(runs)} runs)")
        pattern = STEP_RESULT.get(name)
        step_ok = True
        for code, body in runs:
            if code != 0:
                problems.append(f"{name}: exit {code}")
                step_ok = False
            elif pattern and not re.search(pattern, body):
                problems.append(f"{name}: output does not match {pattern!r}")
                step_ok = False
        if step_ok and pattern and runs:
            ok.append(name)
    return ok, problems


def _write_private(path, text):
    """Write 0600 even when the target already exists (S1)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.chmod(path, 0o600)  # tighten pre-existing files BEFORE writing (V2-03)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(path, 0o600)


def run(cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False, **kw)


def fail2(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    return 2


def release_create_args(version, title, notes_md, skill_zip, ev_zip):
    args = ["gh", "release", "create", f"v{version}",
            "-R", "jjjardev/the-artifact-method", "--verify-tag",
            "--title", title, "--notes-file", str(notes_md)]
    if "-" in version:
        args += ["--prerelease", "--latest=false"]
    return args + [str(skill_zip), str(ev_zip)]


def build_evidence_zip(ev, ev_zip):
    """Write deterministic evidence zip entries (D261/D264/D265)."""
    with zipfile.ZipFile(ev_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in ("SELFTEST.txt", "TEST_NOTES.md", "SHA256SUMS"):
            info = zipfile.ZipInfo(f, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            z.writestr(info, (ev / f).read_bytes(), compresslevel=9)


def build_skill_zip_from_tar(tar_bytes, zip_path, prefix="the-artifact-method/"):
    """Deterministic skill zip from one tag tar; preserves files/modes/symlinks (D271/D275)."""
    import io
    import tarfile
    files = []
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as tar:
        for m in tar.getmembers():
            if m.isdir():
                continue
            if m.isfile():
                data = tar.extractfile(m).read()
                mode = 0o100000 | (m.mode & 0o777)
            elif m.issym():
                data = m.linkname.encode("utf-8")
                mode = 0o120777
            elif m.islnk():
                data = m.linkname.encode("utf-8")
                mode = 0o120777
            else:
                raise ValueError(f"unsupported tar member type: {m.name}")
            files.append((m.name, data, mode))
    files.sort(key=lambda x: x[0])
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, data, mode in files:
            info = zipfile.ZipInfo(prefix + name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = mode << 16
            z.writestr(info, data, compresslevel=9)
    return {name: data for name, data, _ in files}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    dry = "--dry-run" in argv
    publish = "--publish" in argv
    verify = "--verify-published" in argv
    sweep_log = None
    out_dir = None
    args = list(argv)
    version = None
    j = 0
    while j < len(args):
        a = args[j]
        if a in ("-h", "--help"):
            print(__doc__)
            return 0
        key, eq, val = a.partition("=")
        if a in ("--dry-run", "--publish", "--verify-published"):
            j += 1
            continue
        if key in ("--from-sweep-log", "--out-dir"):
            if eq:
                if key == "--from-sweep-log":
                    sweep_log = val
                else:
                    out_dir = val
                j += 1
            elif j + 1 < len(args):
                if key == "--from-sweep-log":
                    sweep_log = args[j + 1]
                else:
                    out_dir = args[j + 1]
                j += 2
            else:
                print(f"ERROR: {a} needs a value", file=sys.stderr)
                return 2
        elif a.startswith("--"):
            print(f"ERROR: unknown option {a}", file=sys.stderr)
            return 2
        elif version is not None:
            print(f"ERROR: unexpected extra argument {a!r}", file=sys.stderr)
            return 2
        else:
            version = a; j += 1
    if version is None or not VERSION_RE.match(version):
        print("usage: make_release.py <X.Y.Z> [--dry-run] [--publish] "
              "[--verify-published] [--from-sweep-log FILE] [--out-dir DIR]",
              file=sys.stderr)
        return 2
    tag = f"v{version}"
    out = Path(out_dir) if out_dir else Path(f"/tmp/opencode/release-{tag}")
    ev = out / "evidence"

    # Contract: preflight requires a clean tree and matching tag
    skill_m = re.search(r"(?m)^\s+version:\s*(\d+\.\d+\.\d+(?:-[0-9A-Za-z][0-9A-Za-z.-]*)?)\s*$",
                        (ROOT / "SKILL.md").read_text(encoding="utf-8"))
    if not skill_m or skill_m.group(1) != version:
        return fail2(f"SKILL.md version is {skill_m.group(1) if skill_m else '?'} != {version}")
    head = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    tag_commit = run(["git", "rev-parse", f"{tag}^{{commit}}"])
    if tag_commit.returncode != 0:
        return fail2(f"tag {tag} does not exist (tag first, then run)")
    if tag_commit.stdout.strip() != head:
        return fail2(f"tag {tag} != HEAD ({tag_commit.stdout.strip()[:12]} != {head[:12]})")
    dirty = run(["git", "status", "--porcelain"]).stdout.strip()
    if dirty and not dry:
        return fail2("working tree is dirty; commit the release first")
    for required in ATTESTED_FILES:
        if run(["git", "cat-file", "-e", f"{tag}:{required}"]).returncode != 0:
            return fail2(f"required core file missing from tag: {required}")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    section_match = re.search(
        rf"(?m)^## \[{re.escape(version)}\] - .*$", changelog)
    if section_match is None:
        return fail2(f"CHANGELOG.md has no section for {version}")
    rest_text = changelog[section_match.start():]
    nxt = re.search(r"(?m)^## \[", rest_text[len(rest_text.splitlines()[0]):])
    section = rest_text[: len(rest_text.splitlines()[0])
                         + (nxt.start() if nxt else len(rest_text))] \
        if nxt else rest_text

    print(f"release {tag}: core {len(ATTESTED_FILES)} files; "
          f"sweep {'parsed from log' if sweep_log else 'running'}; "
          f"out {out}{' (dry-run)' if dry else ''}")
    if dry:
        for name, cmd in SWEEP:
            print(f"  would run: {name}: {' '.join(cmd)}")
        print(f"  would write: {out}/the-artifact-method.zip, "
              f"{out}/tam-{tag}-test-evidence.zip, {ev}/{{SELFTEST.txt,TEST_NOTES.md,SHA256SUMS}}")
        print("dry-run: nothing written, nothing run")
        return 0

    # Contract: run every SWEEP step from its single source of truth
    log_text = ""
    if sweep_log:
        log_text = Path(sweep_log).read_text(encoding="utf-8", errors="ignore")
    else:
        ev.mkdir(parents=True, exist_ok=True)
        chunks = []
        for name, cmd in SWEEP:
            try:
                proc = subprocess.run(cmd, cwd=ROOT, capture_output=True,
                                      text=True, check=False)
            except OSError as exc:
                print(f"ERROR: cannot run sweep step {name}: {exc}", file=sys.stderr)
                return 2
            chunks.append(f"=== {name} (exit {proc.returncode}) ===\n"
                          f"{proc.stdout}{proc.stderr}")
            print(f"  {name}: exit {proc.returncode}")
            if proc.returncode != 0:
                _write_private(ev / "sweep.log", "\n".join(chunks))
                print(f"ERROR: sweep step failed: {name} (see {ev}/sweep.log)",
                      file=sys.stderr)
                return 1
        log_text = "\n".join(chunks)
        _write_private(ev / "sweep.log", log_text)

    # Invariant: each step's result line comes from its own output block
    lines = [f"release {tag} pre-push sweep - {date.today().isoformat()}"]
    ok_names, problems = parse_sweep_log(log_text, [n for n, _ in SWEEP])
    if problems:
        print("ERROR: sweep log is not clean: " + "; ".join(problems),
              file=sys.stderr)
        return 1
    lines += [f"{name}: ok" for name in ok_names]
    smoke_block = ""
    for m in BLOCK_RE.finditer(log_text):
        if m.group(1) == "webtap smoke (live)":
            nxt = BLOCK_RE.search(log_text, m.end())
            smoke_block = log_text[m.end():nxt.start() if nxt else len(log_text)]
    flow = re.search(r"flow passed: (\d+)/(\d+) steps", smoke_block)
    if flow:
        lines.append(f"webtap smoke flow: {flow.group(1)}/{flow.group(2)} steps")

    # Contract: one tag tar drives both the curated zip and SHA256SUMS deterministically (D271/D275).
    out.mkdir(parents=True, exist_ok=True)
    skill_zip = out / "the-artifact-method.zip"
    proc = subprocess.run(["git", "archive", "--format=tar", tag, "--", ".", *EXCLUDES],
                          cwd=ROOT, capture_output=True, check=False)
    if proc.returncode != 0:
        return fail2("git archive of tag failed")
    members = build_skill_zip_from_tar(proc.stdout, skill_zip)
    shipped = sorted(members)
    pngs = [n for n in shipped if n.endswith(".png")]
    if pngs:
        return fail2(f"skill zip contains PNGs (brand/logo-spec D49): {pngs[:3]}")
    denied = denied_shipped(shipped)
    if denied:
        return fail2(f"skill zip ships repo-only/credential files: {denied[:3]}")
    missing_core = [f for f in ATTESTED_FILES if f not in shipped]
    if missing_core:
        return fail2(f"required core file missing from the install zip: {missing_core}")

    import hashlib
    sums = []
    for f in shipped:
        data = members.get(f)
        if data is None:
            return fail2(f"shipped file missing from tag archive: {f}")
        sums.append(f"{hashlib.sha256(data).hexdigest()}  {f}")

    ev.mkdir(parents=True, exist_ok=True)
    (ev / "SELFTEST.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (ev / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    notes = [
        f"# {tag} test notes", "",
        f"Rendered from the {len(SWEEP)}-step sweep log by "
        "maintainer/make_release.py; every check below ran with exit 0.", "",
        "| Check | Result |", "|---|---|",
    ]
    for line in lines[1:]:
        notes.append(f"| {line.split(':')[0]} | {line.split(':', 1)[1].strip() if ':' in line else ''} |")
    notes += [
        "", "## Honest limits", "",
        "Device-free host unless a device was attached during capture; "
        "self-hosting is not independent proof. No secrets are stored in this "
        "evidence bundle; sweep.log is written 0600.",
    ]
    (ev / "TEST_NOTES.md").write_text("\n".join(notes) + "\n", encoding="utf-8")

    ev_zip = out / f"tam-{tag}-test-evidence.zip"
    build_evidence_zip(ev, ev_zip)

    notes_md = out / "release-notes.md"
    title = f"The Artifact Method {tag}"
    notes_md.write_text(
        f"## {title}\n\n"
        f"Release {tag} of the spec-driven skill, built from the tagged tree "
        "with a full pre-push sweep and checksum chain.\n\n"
        f"{section.strip()}\n\n"
        "### Install\n```\nnpx skills@1.5.6 add jjjardev/the-artifact-method\n```\n"
        f"Pin to {tag} and verify `SHA256SUMS` from the evidence zip before use.\n\n"
        "Requires Node 22.20+ for the latest skills CLI (below that: "
        "`npx skills@1.5.6 add ...`; below Node 18, upgrade Node first). "
        "Start a fresh agent session, then see `SKILL.md`; with `tam` meaning "
        "`python3 <skill-dir>/scripts/tam.py`, run "
        "`tam init --stack python-cli` (or `web`/`flutter`).\n\n"
        "### Assets\n"
        f"- `the-artifact-method.zip`: the curated skill folder at this tag "
        "(repo-only surfaces stay in the repo: spec/, tests/, maintainer/, "
        "legacy archive/spec, dev docs, demo/brand PNGs, `.github/`).\n"
        f"- `tam-{tag}-test-evidence.zip`: selftest output, test notes, SHA256SUMS.\n\n"
        "### Honest limits\n"
        "Self-hosting is not independent proof; see CHANGELOG.md.\n",
        encoding="utf-8")
    print(f"built: {skill_zip}\nbuilt: {ev_zip}\nnotes: {notes_md}")
    gh_args = release_create_args(version, title, notes_md, skill_zip, ev_zip)
    print(f"publish command:\n  {shlex.join(gh_args)}")
    if publish:
        proc = subprocess.run(gh_args, cwd=ROOT, capture_output=True,
                              text=True, check=False)
        print(proc.stdout, proc.stderr, file=sys.stderr if proc.returncode else sys.stdout)
        if proc.returncode != 0:
            return 1
    if verify:
        vdir = Path(tempfile.mkdtemp(prefix="tam-verify-"))
        dl = subprocess.run(["gh", "release", "download", tag, "-R",
                             "jjjardev/the-artifact-method", "--dir", str(vdir),
                             "--clobber"], capture_output=True, text=True, check=False)
        if dl.returncode != 0:
            print(f"ERROR: download failed: {dl.stderr}", file=sys.stderr)
            return 1
        import hashlib as _h
        ev_zip = out / f"tam-{tag}-test-evidence.zip"
        for name, built in (("the-artifact-method.zip", skill_zip),
                            (f"tam-{tag}-test-evidence.zip", ev_zip)):
            local = _h.sha256(built.read_bytes()).hexdigest()
            remote = _h.sha256((vdir / name).read_bytes()).hexdigest()
            if local != remote:
                print(f"ERROR: published {name} differs from local build", file=sys.stderr)
                return 1
        # Contract: full chain (RELEASE.md §5) verifies non-empty SHA256SUMS
        # published tree before trusting any line in it (S4).
        skill_dir = vdir / "skill"
        with zipfile.ZipFile(vdir / "the-artifact-method.zip") as z:
            shipped = sorted(n[len("the-artifact-method/"):] for n in z.namelist()
                             if not n.endswith("/"))
            z.extractall(skill_dir)
        with zipfile.ZipFile(vdir / f"tam-{tag}-test-evidence.zip") as z:
            z.extractall(vdir / "evidence")
        sums_path = vdir / "evidence" / "SHA256SUMS"
        sums = sums_path.read_text(encoding="utf-8")
        entries = [ln for ln in sums.splitlines() if ln.strip()]
        # Invariant: every shipped file must be attested, not just ATTESTED_FILES (V1-3).
        if len(entries) != len(shipped):
            print(f"ERROR: published SHA256SUMS has {len(entries)} entries, "
                  f"expected {len(shipped)}", file=sys.stderr)
            return 1
        covered = set()
        for line in entries:
            try:
                digest, rel = line.split(None, 1)
            except ValueError:
                print(f"ERROR: malformed SHA256SUMS line: {line}", file=sys.stderr)
                return 1
            rel = rel.strip()
            covered.add(rel)
            data = (skill_dir / "the-artifact-method" / rel).read_bytes()
            if _h.sha256(data).hexdigest() != digest.strip():
                print(f"ERROR: SHA256SUMS mismatch for {rel}", file=sys.stderr)
                return 1
        if covered != set(shipped):
            print("ERROR: published SHA256SUMS does not cover the shipped file set",
                  file=sys.stderr)
            return 1
        print(f"verify: published zips byte-identical; "
              f"SHA256SUMS chain ok ({len(entries)} entries); dir {vdir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
