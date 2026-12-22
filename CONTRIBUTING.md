# Contributing

TAM is developed with TAM (see `RELEASE.md` for the maintainer release
ceremony). Contributors need the same pre-push sweep CI runs; its single
source of truth is `SWEEP` in `maintainer/make_release.py` (run it with
`--dry-run` to print the list). In full:

```sh
python3 -m pip install "ruff==0.17.6" "playwright==1.64.0"
python3 -m playwright install chromium   # only for the live smoke fixture
ruff check scripts maintainer tests
python3 -m py_compile scripts/*.py maintainer/*.py tests/*.py
python3 scripts/uitap.py selftest        # expect: selftest ok
python3 scripts/webtap.py selftest       # expect: selftest ok
python3 scripts/gate-check.py selftest   # expect: selftest ok
python3 scripts/spec-diff.py selftest    # expect: selftest ok
python3 scripts/ac-runner.py selftest    # expect: selftest ok
python3 tests/prompt_sync_check.py       # expect: prompt sync ok
python3 tests/parity_corpus.py           # expect: parity corpus ok
python3 tests/uitap_smoke.py             # fake-adb fixture, no device needed
bash scripts/verify-spec-outputs.sh selftest   # expect: all cases pass
python3 tests/webtap_smoke.py            # live Chromium; needs Playwright
python3 tests/worked_reference_smoke.py  # live Chromium; needs Playwright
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
