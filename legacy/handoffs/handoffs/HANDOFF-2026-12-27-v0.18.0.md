# HANDOFF

- Lane: `brownfield-extension` (v0.18.0 software factory pipeline branding + docs trim, D304-D311 on revision-26 contract)
- Risk tier: `Standard` (no promotion trigger; docs, metadata, spec amendment only)
- Stage and gate status: **Stage 9 RELEASED** — v0.18.0 published at https://github.com/jjjardev/the-artifact-method/releases/tag/v0.18.0; FROZEN revision 26 (311 decisions, 0 OPEN); cold review 2 passes closed; full 33-step SWEEP exit 0; installed copy synced and selftests green; GitHub description/topics updated
- Contract: `spec/spec.md` - SHA-256: `8f54c4a94e287e6381931a6678cfd6d77ec32b454c3a3305b67549def25ba3d4` (size 102395 bytes <= 102400; 299 ACs <= 300, no waiver)
- Baseline pin: v0.17.0 (`7c35d60`, tag `v0.17.0`) release sweep exit 0 + both spec gates green, receipt `/tmp/opencode/release-v0.17.0/evidence/SELFTEST.txt`
- Gate receipts: `/tmp/opencode/release-v0.18.0/evidence/SELFTEST.txt` 33/33 steps ok; prompt sync 237; final-report 26; beta-report 35; uitap 174; webtap 293; tam-time 17; verifier 29/29; spec traceability 188 rules, 299 ACs, 83 manual; ac-runner coverage 299 ACs PASS
- Release integrity: tag v0.18.0 -> `361e56d`; `make_release.py 0.18.0 --verify-published` PASS (byte-identical zips, SHA256SUMS chain 56 entries OK); receipt `/tmp/opencode/verify-published-0.18.0.log`
- GitHub metadata: description "The Artifact Method (TAM) is a spec-driven software factory pipeline for shipping real software with AI agents: frozen contracts, gated build, device/browser acceptance, evidence, release."; topics include `software-factory`, `software-factory-pipeline`, `spec-to-release` (20 topics); homepage unchanged; receipt `/tmp/opencode/gh-metadata-v0.18.0.log`
- Open items: none OPEN; installed copy matches repo; docs trimmed to caps README 180, Method 520, POSITIONING 30, SKILL 260, quickstart 70
- Next brief: Oracle review of v0.18.0 software factory pipeline branding + docs trim
- Environment facts: linux, Python 3.12.3, ruff 0.17.6, playwright 1.64.0 + chromium, no Android device attached
- Context estimate: within min(220k, 50% window) budget; reset marker: n/a (no reset this session)
- Open loops: external adoption gaps remain (no third-party run, unrun parallel pilot, 0 stars, no revenue); no independent metered case study; beta/final reports self-hosted only
- Last updated: 2026-12-27 by the opencode agent (Builder, v0.18.0 release)
