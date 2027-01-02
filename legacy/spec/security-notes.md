# Security notes (spotless refactor)

Append-only record of security-axis findings, decisions and waivers for the
0.10.1 refactor (D146, references/security-axis.md §3). Shape:
`id | class | author | gate | evidence | decision`. `gate-check.py` runs on
this file; no finding is auto-accepted (Gate Law).

| id | class | author | gate | evidence | decision |
|---|---|---|---|---|---|
| S1 | Omission | inventory-5 | Stage 3 use | maintainer/make_release.py `_write_private` now chmods 0600 before and after writing, including pre-existing sweep.log | fix |
| S2 | Omission | inventory-5 | Stage 7 acceptance walk | `DENY_SHIPPED` extended with credential filenames; tests/make_release_check.py ok | fix |
| S3 | Harness complacency | inventory-5 | receipts reviewed by someone other than the agent that produced them | `parse_sweep_log` checks every run and rejects duplicated blocks; make_release check ok (13 checks) | fix |
| S4 | Omission | inventory-5 | Stage 7 acceptance walk | `--verify-published` compares both zips and requires non-empty, complete SHA256SUMS | fix |
| S5 | Omission | inventory-5 | Stage 7 acceptance walk | RELEASE.md §2 secret audit catches quoted 8+ char and PEM secrets plus a tagged-tree `git grep`; zero hits on HEAD | fix |
| S6 | Omission | inventory-5 | Stage 3 use | webtap `info["role"] = redact_text(loc.evaluate(ROLE_JS))`; webtap selftest 287 checks | fix |
| S7 | Omission | inventory-5 | Stage 3 use | `_private_open`, `save_state` and scope-check fail closed on 0600; SECURITY.md updated | fix |
| S8 | Omission | inventory-5 | Stage 7 acceptance walk | README, RELEASE.md, SECURITY.md and make_release notes pin `npx skills@1.5.6` + SHA256SUMS | fix |
| S9 | Harness complacency | inventory-5 | receipts reviewed by someone other than the agent that produced them | `subprocess.run(c, cwd=m.ROOT)` in references/whats-next.md and RELEASE.md §2 | fix |
| S10 | Omission | inventory-5 | Stage 3 use | shell-unsafe placeholders removed from executable cells; whats_next_check ok | fix |
| V2-01 | Omission | verify-2 | Stage 7 acceptance walk | S5 regex narrowed to eliminate 57 test-fixture false positives; HEAD secret grep returns 0 | fix |
| V2-02 | Omission | verify-2 | Stage 7 acceptance walk | Removed remaining unpinned `npx skills add` in README:46, RELEASE.md:136, make_release.py:414, SECURITY.md:40 | fix |
| V2-03 | Concurrency or race | verify-2 | A deterministic test | `_write_private` chmods before writing so a pre-existing loose sweep.log is never written world-readable | fix |
| V2-04 | Omission | verify-2 | Stage 3 use | `save_state` re-raises WebtapError on 0600 failure; scope-check `_private_open` fails closed | fix |

## Waivers and honest limits

- No third-party audit; skills.sh/Snyk W011/W012/W013 inherent-capability flags
  remain documented in `references/security-axis.md` §4.
- No Android device attached; physical-device abuse flows are not exercised in
  this refactor.
