# Release checklist (maintainer)

The established ceremony, codified. One pass per release; do not improvise
steps. `X.Y.Z` is the new skill version.

§1 is scripted: `python3 maintainer/bump-version.py X.Y.Z --dry-run` first,
then without `--dry-run` (it aborts if any expected stamp is missing and
writes nothing; driver `VERSION`s are read live, so bump those first if a
driver changed). The list below remains the spec the script implements —
keep them in sync. `tests/prompt_sync_check.py` pins the Method/README
stamps, driver mirrors, contract headers, terminology and pinned commands, so
a missed stamp fails the sweep instead of shipping.

## 1. Version bump (all of these, then grep to confirm)

- `SKILL.md`: frontmatter `version:`
- `references/scribe-protocol.md`: draft-header `skill version X.Y.Z`
- `assets/stage-0-1-chat.prompt.md`: `skill version X.Y.Z`
- `references/spec-template.md`: `| Skill version | X.Y.Z |` row
- `README.md`: the "v0.6.0 through …" self-hosted range
- `The_Artifact_Method.md`: Version / Date lines + fact-ledger
  Releases range and Tags range
- `CHANGELOG.md`: rename `[Unreleased]` to `[X.Y.Z] - <date>`; open a fresh
  `[Unreleased]` stub above it
- Both drivers' `VERSION` constants (`scripts/uitap.py`, `scripts/webtap.py`)
  move with the same number; there is no separate driver version
- `spec/spec.md`: `| Skill version | X.Y.Z |` row and `spec/decisions.md`:
  `Skill version: X.Y.Z` header, because this repo's own contract is stamped
  current (D56/D61/D111); both are already at the target version when an
  increment froze for it, and `bump-version.py` accepts that pre-stamp
  (`tests/prompt_sync_check.py` pins every stamp above and a missed stamp
  fails the sweep; the list here remains the human-readable spec of the
  script)
- NOT stamped: frozen trios keep the version they were frozen under
  (repo spec D37)

## 2. Pre-push sweep

The sweep's single source of truth is `SWEEP` in `maintainer/make_release.py`
(run `maintainer/make_release.py X.Y.Z --dry-run` with a matching tag to print
the list; CI mirrors it). In full:

Exact executable runner (all steps in `SWEEP`, exit status propagated):

```sh
python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c,cwd=m.ROOT).returncode for _,c in m.SWEEP)))"
```

Equivalent step list (generated from `SWEEP`; `maintainer/make_release.py X.Y.Z --dry-run` prints it):

```sh
python3 -m py_compile scripts/*.py maintainer/*.py tests/*.py
ruff check scripts maintainer tests
python3 scripts/uitap.py selftest
python3 scripts/webtap.py selftest
python3 scripts/gate-check.py selftest
python3 scripts/spec-diff.py selftest
python3 tests/prompt_sync_check.py
python3 tests/parity_corpus.py
python3 scripts/ac-runner.py selftest
python3 scripts/scope-check.py selftest
python3 scripts/tam-time.py selftest
python3 tests/uitap_smoke.py             # fake-adb fixture, no device needed
python3 tests/webtap_smoke.py            # needs Playwright + Chromium
python3 tests/worked_reference_smoke.py  # needs Playwright + Chromium
bash scripts/verify-spec-outputs.sh selftest
bash scripts/verify-spec-outputs.sh brand/logo-spec
bash scripts/verify-spec-outputs.sh examples/minimal-spec
bash scripts/verify-spec-outputs.sh spec
python3 scripts/spec-diff.py brand/logo-spec
python3 scripts/spec-diff.py examples/minimal-spec
python3 scripts/spec-diff.py spec
bash scripts/verify-spec-outputs.sh examples/worked-reference/spec
python3 scripts/spec-diff.py examples/worked-reference/spec
python3 maintainer/make_demos.py --check
python3 tests/make_release_check.py
python3 tests/shipped_links_check.py
python3 tests/spec_traceability.py
python3 tests/whats_next_check.py
python3 scripts/ac-runner.py coverage spec
git add -A                               # stage first: the sweep must see untracked files too
git diff --cached | grep -iE "(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{8,}|[A-Z][A-Z0-9_]*(TOKEN|SECRET|KEY)=[A-Za-z0-9._~+/=-]{12,}|Authorization:\s*Bearer\s+[A-Za-z0-9._~+/=-]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"  # expect nothing
git grep -iEn -e "-----BEGIN [A-Z ]*PRIVATE KEY-----" -e "(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{8,}" -e "[A-Z][A-Z0-9_]*(TOKEN|SECRET|KEY)=[A-Za-z0-9._~+/=-]{12,}" -e "Authorization:\s*Bearer\s+[A-Za-z0-9._~+/=-]{12,}" HEAD  # expect nothing in the tagged tree
```

## 3. Commit, tag, push

Push `main` first, then the tag - never both in one command (a rejected branch push can still land the tag).

```sh
git add -A
git commit -m "release: vX.Y.Z" -m "<what changed>"
git tag -a vX.Y.Z -m "The Artifact Method vX.Y.Z — <one line>"
git push origin main
git push origin vX.Y.Z
```

## 4. Build assets in /tmp/opencode/release-vX.Y.Z/

```sh
mkdir -p /tmp/opencode/release-vX.Y.Z/evidence
```

- `evidence/SELFTEST.txt` — date line + one line per tool/verifier result
- `evidence/TEST_NOTES.md` — results table (incl. the live smoke fixture and
  any rendered-inspection notes), "device-free" honesty line if applicable
- `evidence/SHA256SUMS` — a full manifest of every file the install zip
  ships, produced by `maintainer/make_release.py` (the single source; that
  script builds both zips and prints the publish command — use it:
  `python3 maintainer/make_release.py X.Y.Z [--publish] [--verify-published]`).
  `ATTESTED_FILES` there is the required core subset that must be present.
- Evidence zip: `(cd evidence && zip ../tam-vX.Y.Z-test-evidence.zip SELFTEST.txt TEST_NOTES.md SHA256SUMS)`
- Skill zip: curated by the `EXCLUDES` list in `maintainer/make_release.py`
  (repo-only surfaces: brand/, spec/, case studies, tests/, maintainer
  tooling, demo and logo PNG assets, social preview, `.github/`). The script
  builds it and asserts zero PNGs; for a manual fallback, mirror its
  `EXCLUDES` into the `git archive` command (do not keep a second copy here
  to drift).

## 5. Publish + integrity chain

```sh
gh release create vX.Y.Z -R jjjardev/the-artifact-method --verify-tag \
  --title "vX.Y.Z — <one line>" --notes-file release-notes.md \
  the-artifact-method.zip tam-vX.Y.Z-test-evidence.zip
# Contract: compare both downloaded zips to the local builds BEFORE extracting
# any published archive (F3-05); SHA256SUMS paths are relative to the skill folder.
mkdir -p verify/skill verify/evidence
gh release download vX.Y.Z -R jjjardev/the-artifact-method --dir verify --clobber
sha256sum verify/the-artifact-method.zip /tmp/opencode/release-vX.Y.Z/the-artifact-method.zip  # byte-identical
sha256sum verify/tam-vX.Y.Z-test-evidence.zip /tmp/opencode/release-vX.Y.Z/tam-vX.Y.Z-test-evidence.zip  # byte-identical
unzip -qo verify/the-artifact-method.zip -d verify/skill
unzip -qo verify/tam-vX.Y.Z-test-evidence.zip -d verify/evidence
(cd verify/skill/the-artifact-method && sha256sum -c ../../evidence/SHA256SUMS)
```

Release-notes shape: one-line title paragraph, `### Changes`, `### Install`
(`npx skills@1.5.6 add jjjardev/the-artifact-method` + verify `SHA256SUMS`, Node note), `### Assets`,
`### Honest limits` (self-hosting is not independent proof).

## 6. Update the installed copy and verify

```sh
npx skills@1.5.6 update the-artifact-method -g
diff -rq -x .git -x __pycache__ ~/.agents/skills/the-artifact-method .   # expect nothing
(cd ~/.agents/skills/the-artifact-method && sha256sum -c /tmp/opencode/release-vX.Y.Z/evidence/SHA256SUMS)
grep -m1 '^  version:' ~/.agents/skills/the-artifact-method/SKILL.md
python3 ~/.agents/skills/the-artifact-method/scripts/webtap.py selftest   # + uitap, gate-check, spec-diff
```
