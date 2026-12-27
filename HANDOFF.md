# HANDOFF

- Lane: `brownfield-extension` (v0.17.0 optional post-loop final report + archive pass, D296-D303 on revision-25 contract)
- Risk tier: `Standard` (no promotion trigger; docs, one stdlib script, generated markdown report)
- Stage and gate status: **Stage 9 RELEASED** — v0.17.0 published at https://github.com/jjjardev/the-artifact-method/releases/tag/v0.17.0; FROZEN revision 25 (303 decisions, 0 OPEN); cold review 2 passes closed; full 33-step SWEEP exit 0; installed copy synced and selftests green
- Contract: `spec/spec.md` - SHA-256: `86556235d42d3dd502ec5e894450b4f9a52db5e1a7960ad719773be7d00e709a` (size 102364 bytes <= 102400; 299 ACs <= 300, no waiver)
- Baseline pin: v0.16.0 (`50dbe1f`, tag `v0.16.0`) release sweep exit 0 + both spec gates green, receipt `/tmp/opencode/release-v0.16.0/evidence/SELFTEST.txt`
- Gate receipts: `/tmp/opencode/release-v0.17.0/evidence/SELFTEST.txt` 33/33 steps ok; prompt sync 227; final-report 26; beta-report 35; uitap 174; webtap 293; tam-time 17; verifier 29/29; spec traceability 179 rules, 299 ACs, 72 manual; ac-runner coverage 299 ACs PASS
- Release integrity: tag v0.17.0 -> `7c35d60`; `make_release.py 0.17.0 --verify-published` PASS (byte-identical zips, SHA256SUMS chain 56 entries OK); receipt `/tmp/opencode/verify-published-0.17.0.log`
- Open items: none OPEN; installed copy matches repo
- Next brief: Oracle review of v0.17.0 final report
- Environment facts: linux, Python 3.12.3, ruff 0.17.6, playwright 1.64.0 + chromium, no Android device attached
- Context estimate: within min(220k, 50% window) budget; reset marker: n/a (no reset this session)
- Open loops: final-report self-hosted only; no phase/gate logs in this repo release so its self-report marks those sections not metered; beta-report not yet collected from an external harness; F5 external adoption gaps remain open
- Last updated: 2026-12-27 by the opencode agent (Builder, v0.17.0 release)
