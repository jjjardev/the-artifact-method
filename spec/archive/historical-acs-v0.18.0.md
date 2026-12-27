# Archived acceptance criteria (v0.10.1 - v0.17.0)

Non-normative archive created by revision 26 (D307) when the active contract
was pruned to stay within the 102,400-byte and 300-AC budgets. Original ids
are preserved; full decision history remains in `spec/decisions.md`.

## Archived ACs (original ids)

- AC-33. Zero TODO/FIXME/commented-out code and dead imports in live code and docs, historical records exempt, enforced by stdlib check(s) in `SWEEP` with no new dependency. (D141) (D145) (D154) (D174)
- AC-34. Unused internal helpers, imports, variables and unreferenced classes are removed after AST/grep verification while all public CLI symbols and `TAM_REFERENCE` remain; zero AST-identical duplicate function bodies remain within each single-file driver with near-duplicates dispositioned in `spec/refactor-inventory.md`. (D148) (D149) (D172) (D186) (D189)
- AC-35. Comments use tagged rationale (`# Why:`, `# Invariant:`, `# Contract:`, `# Trap:`, `# Decision:`) with a mechanical check for zero TODO/FIXME/commented-out code and tagged comments plus a recorded exemption list, while narration-voice judgment is `(manual)`; `TEST_NOTES.md` and release-notes.md render with zero TODO placeholders. (D150) (D170) (D171) (D188)
- AC-36. `docs/STRUCTURE.md` is the single carved-out new public path with a SKILL.md stub, mapping every surface and its invariants and linked from README and CONTRIBUTING; strict doc layering holds and SKILL.md stays at or below 280 lines. (D162) (D166) (D192)
- AC-37. `The_Artifact_Method.md` carries a terminology section pinned by `prompt_sync_check`; README carries one command inventory pinned against each runtime script's `--help`; `shipped_links_check.py` checks relative links, section anchors and D7 tag-pinned absolute URLs across shipped `.md` files. (D163) (D164) (D165) (D196)
- AC-38. `bump-version.py` sets the Method header date and CHANGELOG date from one `--date`, and `prompt_sync_check` pins their equality. (D167)
- AC-39. Single-file drivers follow constants → helpers → core → CLI → selftest section order with uniform banners, and all selftest-capable scripts use `check()`-based assertions and `--selftest` dispatch inside their own file. (D159) (D168) (D169) (D173)
- AC-293. `CHANGELOG.md` carries a 0.17.0 entry. (D301)
- AC-294. Every live version stamp reads 0.17.0 after bump in lockstep. (D301)
- AC-295. `spec/review-findings.md` records revision-25 dispositions. (D300)
- AC-296. Revision 25 is FROZEN with 0 OPEN. (D300)
- AC-297. Both spec gates PASS on `spec/`. (D300)
- AC-298. `HANDOFF.md` records the v0.16.0 baseline pin with receipt path. (D296)
- AC-299. `spec.md` records the v0.17.0 concern-area table with 8 applicable groups, 2 N/A reasons. (D300)

## Archived concern-area row (original §2 line)

- v0.17 concern-area table: 8 applicable groups (same weights; total 8.6); Privacy N/A (no secrets; aggregate metadata and evidence paths only), Platform N/A (no new OS target). (D300)
