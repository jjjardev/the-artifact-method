# Contributing

TAM is developed with TAM (see `RELEASE.md` for the maintainer release
ceremony). Contributors need the same pre-push sweep CI runs:

```sh
python3 -m pip install "ruff==0.17.6" "playwright==1.64.0"
python3 -m playwright install chromium   # only for the live smoke fixture
ruff check scripts tests
python3 -m py_compile scripts/*.py tests/*.py
python3 scripts/uitap.py selftest        # expect: selftest ok (156 checks)
python3 scripts/webtap.py selftest       # expect: selftest ok (287 checks)
python3 scripts/gate-check.py selftest   # expect: selftest ok (33 checks)
python3 scripts/spec-diff.py selftest    # expect: selftest ok (56 checks)
python3 scripts/ac-runner.py selftest    # expect: selftest ok (11 checks)
python3 tests/prompt_sync_check.py       # expect: prompt sync ok (54 checks)
python3 tests/parity_corpus.py           # expect: parity corpus ok (62 checks)
python3 tests/uitap_smoke.py             # fake-adb fixture, no device needed
bash scripts/verify-spec-outputs.sh selftest   # expect: 19/19 cases pass
python3 tests/webtap_smoke.py            # live Chromium; needs Playwright
python3 tests/worked_reference_smoke.py  # live Chromium; needs Playwright
```

Notes:

- Python 3.10+ (CI covers 3.10–3.13). No other runtime dependencies;
  `uitap.py` additionally needs `adb` on PATH for device runs (selftests
  are target-free).
- Keep version stamps consistent: after any selftest-count change, update
  the fact ledger in `The_Artifact_Method.md` §14 in the same commit
  (`tests/prompt_sync_check.py` enforces counts and stamps).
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
