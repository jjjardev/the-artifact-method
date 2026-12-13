# Release checklist (maintainer)

The established ceremony, codified. One pass per release; do not improvise
steps. `X.Y.Z` is the new skill version.

§1 is scripted: `python3 scripts/bump-version.py X.Y.Z --dry-run` first,
then without `--dry-run` (it aborts if any expected stamp is missing and
writes nothing; driver `VERSION`s are read live, so bump those first if a
driver changed). The list below remains the spec the script implements —
keep them in sync. `tests/prompt_sync_check.py` pins the Method/README
stamps, driver mirrors, and live selftest counts, so a missed stamp fails
the sweep instead of shipping.

## 1. Version bump (all of these, then grep to confirm)

- `SKILL.md`: frontmatter `version:` and every body `skill version X.Y.Z`
- `references/scribe-protocol.md`: draft-header `skill version X.Y.Z`
- `assets/stage-0-1-chat.prompt.md`: `skill version X.Y.Z`
- `references/spec-template.md`: `| Skill version | X.Y.Z |` row
- `examples/minimal-spec/spec.md` + `decisions.md`: `Skill version`
- `brand/logo-spec/spec.md` + `decisions.md`: `Skill version` (tracks current)
- `README.md`: reference version in the file table + the "v0.6.0 through …" range
- `The_Artifact_Method.md`: Version / Date / Tooling lines + fact-ledger
  Releases range, Tags range, driver-version mirrors (header Tooling line
  and ledger Tools line), the "at vX.Y.Z" tag, and selftest counts
- `CHANGELOG.md`: rename `[Unreleased]` to `[X.Y.Z] - <date>`; open a fresh
  `[Unreleased]` stub above it
- `examples/worked-reference/spec/spec.md` + `decisions.md`: `Skill version`
- Driver versions only if a driver changed: `grep -n VERSION scripts/*.py`
  (`tests/prompt_sync_check.py` pins every stamp above plus the Method/README
  stamps, driver mirrors, and live selftest counts — a missed stamp fails
  the sweep; the list here remains the human-readable spec of the script)

## 2. Pre-push sweep

The sweep's single source of truth is `SWEEP` in `scripts/make_release.py`
(run it with `--dry-run` to print the list; CI mirrors it). In full:

```sh
python3 -m py_compile scripts/*.py tests/*.py
ruff check scripts tests
python3 scripts/uitap.py selftest
python3 scripts/webtap.py selftest
python3 scripts/gate-check.py selftest
python3 scripts/spec-diff.py selftest
python3 scripts/ac-runner.py selftest
python3 tests/prompt_sync_check.py
python3 tests/parity_corpus.py
python3 tests/uitap_smoke.py             # fake-adb fixture, no device needed
python3 tests/webtap_smoke.py            # needs Playwright + Chromium
python3 tests/worked_reference_smoke.py  # needs Playwright + Chromium
scripts/verify-spec-outputs.sh selftest
scripts/verify-spec-outputs.sh brand/logo-spec
scripts/verify-spec-outputs.sh examples/minimal-spec
scripts/verify-spec-outputs.sh examples/worked-reference/spec
python3 scripts/spec-diff.py brand/logo-spec
python3 scripts/spec-diff.py examples/minimal-spec
python3 scripts/spec-diff.py examples/worked-reference/spec
python3 scripts/make_demos.py --check
git add -A                               # stage first: the sweep must see untracked files too
git diff --cached | grep -iE "(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{8,}"  # expect nothing
```

Update the selftest counts in `The_Artifact_Method.md`'s fact ledger (and the
present-tense check count in its §5 Stage 6b driver paragraph) to the actual
numbers output above before committing.

## 3. Commit, tag, push

```sh
git add -A
git commit -m "release: vX.Y.Z" -m "<what changed>"
git tag -a vX.Y.Z -m "The Artifact Method vX.Y.Z — <one line>"
git push origin main && git push origin vX.Y.Z
```

## 4. Build assets in /tmp/opencode/release-vX.Y.Z/

```sh
mkdir -p /tmp/opencode/release-vX.Y.Z/evidence
```

- `evidence/SELFTEST.txt` — date line + one line per tool/verifier result
- `evidence/TEST_NOTES.md` — results table (incl. the live smoke fixture and
  any rendered-inspection notes), "device-free" honesty line if applicable
- `evidence/SHA256SUMS` — over the attested set in
  `scripts/make_release.py` (`ATTESTED_FILES`, the single source; that
  script builds both zips and prints the publish command — use it:
  `python3 scripts/make_release.py X.Y.Z [--publish] [--verify-published]`)
  (core subset by design — the attested set, not a full zip manifest)
- Evidence zip: `(cd evidence && zip ../tam-vX.Y.Z-test-evidence.zip SELFTEST.txt TEST_NOTES.md SHA256SUMS)`
- Skill zip — **PNG exports, `.github/`, `assets/demo/`, and
  `assets/social-preview.png` excluded** (logo spec D49 for the PNGs; demo
  assets and the social preview are repo/marketing surfaces, not skill
  payload; `SECURITY.md` ships in the zip). `make_release.py` builds it and
  asserts zero PNGs; the manual equivalent:

```sh
git archive --format=zip --prefix=the-artifact-method/ \
  -o /tmp/opencode/release-vX.Y.Z/the-artifact-method.zip vX.Y.Z \
  -- . ':(exclude)assets/png/**' ':(exclude).github/**' \
     ':(exclude)assets/demo/**' ':(exclude)assets/social-preview.png'
unzip -l /tmp/opencode/release-vX.Y.Z/the-artifact-method.zip | grep -c png   # expect 0
```

## 5. Publish + integrity chain

```sh
gh release create vX.Y.Z -R jjjardev/the-artifact-method --verify-tag \
  --title "vX.Y.Z — <one line>" --notes-file release-notes.md \
  the-artifact-method.zip tam-vX.Y.Z-test-evidence.zip
# Download the published assets into a fresh verify/ dir and unzip both zips
# (SHA256SUMS paths are relative to the unzipped skill folder, so run it
# from inside that folder):
mkdir -p verify/skill verify/evidence
gh release download vX.Y.Z -R jjjardev/the-artifact-method --dir verify --clobber
unzip -qo verify/the-artifact-method.zip -d verify/skill
unzip -qo verify/tam-vX.Y.Z-test-evidence.zip -d verify/evidence
(cd verify/skill/the-artifact-method && sha256sum -c ../../evidence/SHA256SUMS)
sha256sum verify/the-artifact-method.zip <local skill zip>   # byte-identical
```

Release-notes shape: one-line title paragraph, `### Changes`, `### Install`
(`npx skills add jjjardev/the-artifact-method`, Node note), `### Assets`,
`### Honest limits` (self-hosting is not independent proof).

## 6. Update the installed copy and verify

```sh
npx -y skills update the-artifact-method -g -y
diff -rq -x .git -x __pycache__ ~/.agents/skills/the-artifact-method .   # expect nothing
grep -m1 '^  version:' ~/.agents/skills/the-artifact-method/SKILL.md
python3 ~/.agents/skills/the-artifact-method/scripts/webtap.py selftest   # + uitap, gate-check, spec-diff
```
