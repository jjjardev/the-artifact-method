# Contributing

TAM is developed with TAM (see `RELEASE.md` for the maintainer release
ceremony). Contributors need the same pre-push sweep CI runs:

```sh
python3 -m pip install "ruff==0.17.6" "playwright==1.64.0"
python3 -m playwright install chromium   # only for the live smoke fixture
ruff check scripts tests
python3 -m py_compile scripts/*.py tests/*.py
python3 scripts/uitap.py selftest        # expect: selftest ok (144 checks)
python3 scripts/webtap.py selftest       # expect: selftest ok (266 checks)
python3 scripts/gate-check.py selftest   # expect: selftest ok (33 checks)
python3 scripts/spec-diff.py selftest    # expect: selftest ok (56 checks)
python3 tests/prompt_sync_check.py       # expect: prompt sync ok (49 checks)
bash scripts/verify-spec-outputs.sh selftest   # expect: 18/18 cases pass
python3 tests/webtap_smoke.py            # live Chromium; needs Playwright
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
