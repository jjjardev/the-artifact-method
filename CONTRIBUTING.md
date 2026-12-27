# Contributing

TAM is a spec-driven software factory pipeline, developed with TAM itself. See
`RELEASE.md` for the maintainer release ceremony and `docs/STRUCTURE.md` for
the single home of every statement. Contributors run the same pre-push sweep
CI runs; its source of truth is `SWEEP` in `maintainer/make_release.py` (exact
runner and step list in `RELEASE.md` §2).

```sh
python3 -m pip install "ruff==0.17.6" "playwright==1.64.0" "pillow==10.2.0"
python3 -m playwright install chromium   # only for the live smoke fixture
python3 maintainer/make_release.py X.Y.Z --dry-run   # requires matching tag and version
```

Notes:

- Python 3.10+ (CI covers 3.10–3.13). `uitap.py` needs `adb` on PATH for device
  runs; selftests are target-free.
- Selftest counts are not written in prose; commands print them (repo spec D5).
- Releases are maintainer-cut (`RELEASE.md`); don't bump versions in PRs.
- Security reports: see `SECURITY.md` (private advisories, not public issues).
- Never post real credentials, tokens, cookies, or state files as evidence;
  use placeholders. Be concrete and kind; PRs with receipt output move fastest.

Best-effort response from a solo maintainer; there is no standalone
code-of-conduct file while the project stays solo-maintained.
