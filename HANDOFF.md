# HANDOFF

- Lane: `brownfield-extension` (v0.19.0 release-findings hardening, D312-D320 on revision-27 contract)
- Risk tier: `Standard` (no promotion trigger; docs/tests/script guards only)
- Stage and gate status: Stage 0/1 **FROZEN** revision 27 (D312-D320, 0 OPEN) — cold review loop closed (2 passes, 0 blocker/major); fixes drafted, freeze gates green
- Contract: `spec/spec.md` - SHA-256: `eeb71d2cf266b65f45b3c13d97f4f491cd37d8985dafb800137cdc487dea339a` (size 102388 bytes <= 102400; 299 ACs <= 300, no waiver)
- Baseline pin: v0.18.0 (`1922c57`, tag `v0.18.0`) release sweep exit 0 + both spec gates green, receipt `/tmp/opencode/release-v0.18.0/evidence/SELFTEST.txt`
- Gate receipts: `verify-spec-outputs.sh spec --strict-new-ac` PASS; `spec-diff.py spec` PASS; spec traceability 184 rules, 299 ACs, 77 manual = 41.8% <=45%; ac-runner coverage PASS 299 ACs; prompt sync PASS 241; final-report selftest 29 checks; hygiene ok; shipped links ok
- Open items: none OPEN; cold review loop closed
- Next brief: implement v0.19.0 from FROZEN revision 27, then pre-push sweep and Stage 9 release
- Environment facts: linux, Python 3.12.3, ruff 0.17.6, playwright 1.64.0 + chromium, no Android device attached
- Context estimate: within min(220k, 50% window) budget; reset marker: n/a (no reset this session)
- GitHub metadata receipt: description "The Artifact Method (TAM) is a spec-driven software factory pipeline for shipping real software with AI agents: frozen contracts, gated build, device/browser acceptance, evidence, release."; topics include `software-factory`, `software-factory-pipeline`, `spec-to-release` (20 topics); homepage unchanged; receipt `/tmp/opencode/gh-metadata-v0.18.0.log`
- Open loops: F5 external adoption gaps unchanged (no third-party run, formal pilot, device breadth, adoption, revenue); token metering remains operator-supplied/not metered honestly
- Last updated: 2026-12-27 by the opencode agent (Builder/Scribe, revision-27 FROZEN)
