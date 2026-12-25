# Contributing

TAM is developed with TAM (see `RELEASE.md` for the maintainer release
ceremony and `docs/STRUCTURE.md` for the single home of every statement). Contributors need the same pre-push sweep CI runs; its single
source of truth is `SWEEP` in `maintainer/make_release.py` (see `RELEASE.md`
§2 for the exact executable runner and step list). Install the dev tools and
run that runner:

```sh
python3 -m pip install "ruff==0.17.6" "playwright==1.64.0" "pillow==10.2.0"
python3 -m playwright install chromium   # only for the live smoke fixture
python3 maintainer/make_release.py X.Y.Z --dry-run   # requires matching tag and version
```

Notes:

- Python 3.10+ (CI covers 3.10–3.13). No other runtime dependencies;
  `uitap.py` additionally needs `adb` on PATH for device runs (selftests
  are target-free).
- Selftest counts are not written down anywhere: the commands above print
  them, and prose only says "selftest ok" (repo spec D5).
- Releases are maintainer-cut (`RELEASE.md`); please don't bump versions
  in feature PRs.
- Security reports: see `SECURITY.md` (private advisories, please — not
  public issues).

Response is best-effort from a solo maintainer; small, receipt-backed PRs
(command output attached) move fastest.

Conduct: be concrete and kind; never post real credentials, tokens, cookies,
or state files as evidence (placeholder values only); the maintainer may
close threads that cannot be acted on. There is deliberately no standalone
code-of-conduct file while this remains a solo-maintainer project — revisit
if volume outgrows solo triage.
