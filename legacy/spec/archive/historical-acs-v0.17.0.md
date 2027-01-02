# Archived acceptance criteria (v0.10.0 - v0.16.0)

Non-normative archive created by revision 25 (D299) when the active contract
was pruned to stay within the 102,400-byte and 300-AC budgets. Original ids
are preserved; full decision history remains in `spec/decisions.md`.

## Archived ACs (original ids)

- AC-14. Every phase gate has a green sweep receipt and Phase 0's LOC delta is negative. (D35)
- AC-33. (Historical, satisfied at v0.10.0. Current rule 3.147/AC-294.) Every live version stamp including spec/spec.md, spec/decisions.md reads 0.10.0 in lockstep while frozen target trios keep their historical stamps. (D100) (D111) (D220)
- AC-35. At the 0.10.0 gate, the full v0.9.0 `SWEEP` plus `verify-spec-outputs.sh spec` and `spec-diff.py spec` are green and recorded as the baseline regression receipt. (D73) (D112)
- AC-36. The refactor is a brownfield-fix increment with the v0.10.0 full `SWEEP`, verifier, spec-diff green as baseline (contract headers stay 0.10.0 until the final AC-49 acceptance gate). It froze normally with a pre-freeze abstract, cold review, `brownfield-fix` lane in AGENTS.md/HANDOFF.md. (D136) (D140) (D156) (D181) (D182) (D194) (D199) (D38)
- AC-38. (Historical, satisfied for the v0.10.1 spotless refactor; see 3.94.) All public paths stay fixed and every selftest, parity corpus, CLI verb and flag is unchanged; `--help`, selftest output and parity baseline are compared before and after. (D142) (D143) (D175) (D179) (D220)
- AC-39. A 4-6 lens read-only inventory swarm precedes edits, stateful refactor is serial, and four cold verification lenses (correctness, security, docs/coherence, mechanical hygiene) follow. (D144) (D176)
- AC-40. Every finding appears in `spec/refactor-inventory.md` with finding → decision → receipt rows; security findings, waivers and 0600/secret checks appear in `spec/security-notes.md`. (D146) (D147) (D160)
- AC-47. (Historical, satisfied at v0.10.1. Current rule 3.147/AC-294.) Version bump to 0.10.1 moved live stamps in lockstep. `EXCLUDES`/`ATTESTED_FILES` kept shape with no attested file dropped. D67 deferrals remained unless stdlib-cheap. (D152) (D153) (D161) (D220)
- AC-48. Work order was inventory → freeze → hygiene gates → reversible structural steps → docs unification → verification. A step breaking a gate was reverted with reason recorded. Acceptance stops were freeze, hygiene checkpoint, final AC-49 gate (no D35 phase gates), with no push unasked. (D151) (D157) (D177) (D193)
- AC-49. The 'Spotless pass' report and unified Oracle guides use second-person imperative voice; the final gate requires full SWEEP, zero hygiene findings, clean verification swarm and local zip checksum chain. (D155) (D158) (D178) (D180)
- AC-293. `CHANGELOG.md` carries a 0.16.0 entry. (D293)
- AC-294. Every live version stamp reads 0.16.0 after bump in lockstep. (D293)
- AC-295. `spec/review-findings.md` records revision-24 dispositions. (D292)
- AC-296. Revision 24 is FROZEN with 0 OPEN. (D292)
- AC-297. Both spec gates PASS on `spec/`. (D292)
- AC-298. `HANDOFF.md` records the v0.15.0 baseline pin with receipt path. (D288)
- AC-299. `spec.md` records the v0.16.0 concern-area table with 8 applicable groups, 2 N/A reasons. (D292)

## Archived concern-area row (original §2 line)

- v0.16 concern-area table: 8 applicable groups (same weights; total 8.6); Privacy N/A (no secrets or new personal data; operator-chosen path), Platform N/A (no new OS target). (D292)
