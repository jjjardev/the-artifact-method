# Release checklist (maintainer)

`X.Y.Z` (or prerelease `X.Y.Z-rc.N`) is the package version. Stamps are
reduced to `SKILL.md` frontmatter, `scripts/tam.py VERSION`, the two driver
`VERSION` constants, and the CHANGELOG section/link rename; run
`python3 maintainer/bump-version.py X.Y.Z-rc.N --dry-run` first.

## 1. Preflight

1. Full sweep green (`SWEEP` in `maintainer/make_release.py`).
2. Changelog section `## [<version>] - YYYY-MM-DD` filled in.
3. Commit locally; generate `1.0.0-rc.1` notes/changelog and run the full sweep
   before tagging. `make_release.py --dry-run` preflights the tag/tree, so tag
   (`git tag -a v<version>`) only after the release commit is final, then run
   `python3 maintainer/make_release.py <version> --dry-run`, then
   `python3 maintainer/make_release.py <version> --publish`, and finally
   `--verify-published`. Prerelease versions automatically pass
   `--prerelease --latest=false` to `gh release create`.

The install payload is curated by `make_release.EXCLUDES`: repo-only surfaces
(spec, tests, maintainer, legacy archive/spec, dev docs) stay out; legacy
runtime verifiers ship under `legacy/` for `tam check --legacy`.

## 2. Sweep steps

```sh
# step: py_compile
# step: ruff
# step: uitap selftest
# step: webtap selftest
# step: ac-runner selftest
# step: scope-check selftest
# step: tam core tests
# step: tam verify tests
# step: tam migrate tests
# step: tam e2e tests
# step: tam docs test
# step: install manifest test
# step: uitap smoke (fake adb)
# step: webtap smoke (live)
# step: worked reference smoke (live)
# step: legacy verifier selftest
# step: legacy verify spec/
# step: legacy spec-diff spec/
# step: legacy verify minimal-spec
# step: legacy verify worked-reference
# step: ac-runner legacy coverage
# step: make_release check
# step: shipped links check
# step: hygiene check
# step: secret audit
```

Run the exact list from the single source of truth:

```sh
python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c, cwd=m.ROOT).returncode for _, c in m.SWEEP)))"
```
