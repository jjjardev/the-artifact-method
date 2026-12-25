# The Artifact Method v0.8.0 Upgrade, "What's next?" and "Spotless pass" — Normative Specification

| Artifact | The Artifact Method skill: one pipeline, explicit lanes, "What's next?" guidance, and a behavior-preserving spotless refactor |
|---|---|
| Date | 2026-12-26 |
| Status | FROZEN (revision 18) |
| Decisions | 200 (D1 to D200), 0 OPEN |
| Completeness at draft | 100% |
| Skill version | 0.10.1 |
| Author | jjjardev |

## 0. How to Read This Spec

Written for the AI Builder that implements this amendment and for the Oracle who freezes it.

- Status FROZEN means this spec is the single source of truth for the upgrade, the "What's next?" increment and the "Spotless pass" refactor; implementation MUST conform or raise a spec query citing a decision number. (D2) (D135) (D200)
- Lines beginning `NOTE:` are Oracle review annotations; the Scribe enumerates every NOTE and revises. (D48)
- OPEN markers are unresolved; do not implement affected areas while OPEN items exist unless the Oracle records a waiver. (D48)
- MUST, SHOULD, and MAY follow RFC 2119. (D48)
- This is a brownfield-extension amendment seeded from the 2026-12-22 work order: the work order is tasking, not the contract, and no interview history is fabricated. (D1)
- The Skill version stamp records the version current at this amendment. (D56)
- This amendment extends the v0.9.0 contract with the read-only "What's next?" advisory feature; the v0.9.0 full `SWEEP` plus `verify-spec-outputs.sh spec` and `spec-diff.py spec` green, recorded with a receipt, is the baseline pin. (D73) (D112)
- The D38 cold review loop ran three rounds plus one Oracle-extended verification round; findings and dispositions live in `spec/review-findings.md` (non-normative). (D134)
- This amendment adds the behavior-preserving "Spotless pass" refactor as a brownfield-fix increment; the v0.10.0 full `SWEEP` plus `verify-spec-outputs.sh spec` and `spec-diff.py spec` green, recorded with a receipt, is the regression baseline, and both contract headers stay stamped 0.10.0 through freeze until the final AC-50 acceptance gate bumps all live stamps to 0.10.1 in lockstep. (D136) (D140) (D182) (D199)
- `docs/STRUCTURE.md` is the single carved-out new public path for the structure map, with a SKILL.md stub; it supersedes D3's "new depth goes to references/" and D179's "inside existing paths" for that file only, and AGENTS.md plus the refreshed HANDOFF.md declare the `brownfield-fix` lane at freeze. (D192) (D194)
- Invariants from D3, D17, D35, D71 and CHANGELOG.md versioning hold without exception: public paths, markdown-first, stdlib-only, single-file drivers, SKILL.md at or below 280 lines, SWEEP as the single source, and a patch bump for behavior-preserving refactors. (D137)
- Concern areas fixed for the refactor session: 8 applicable (Data model 1.4, Security 1.3, Error and failure behavior 1.3, Usage 1.2, File behavior 1.0, UI 0.9, Performance and observability 0.8, Distribution 0.7; total 8.6); Privacy and Platform are not applicable with recorded reasons. (D138)
- The unified-structure requirement is to make docs, skill and code one coherent, spotless whole, not merely isolated cleanups. (D139)

## 1. Goals and Non-Goals

### 1.1 Goals

- G-1. Ship v0.8.0 with one public version line, no hand-quoted selftest counts, a total sync check, a curated install zip, and maintainer scripts split out. (D4) (D5) (D6) (D7) (D9)
- G-2. Make the gate-to-failure-class matrix machine-readable data while the human reference keeps explaining it. (D12)
- G-3. State one pipeline with explicit lanes and give each lane its entry, pre-freeze abstract, cold review, and handoff. (D15) (D16) (D18) (D19)
- G-4. Offer an opt-in parallel build lane with mechanical scope receipts and a partition gate, with single-agent remaining the default. (D21) (D23) (D28)
- G-5. Keep SKILL.md at or below 280 lines with depth in references/. (D3) (D57)
- G-6. Every stage and gate output closes with a `## What's next?` section naming one primary next step, the exact brief to issue and the required gate or receipt, with exact commands where mechanical. (D78) (D79) (D92) (D93) (D96) (D106) (D108)
- G-7. Invoking the skill with no prompt concisely explains TAM, detects the current stage from the read-scope files, and gives the next step and exact brief within roughly 10 lines and under 150 words. (D76) (D80) (D81) (D88) (D90) (D94) (D104)
- G-8. Make the skill spotless against objective gates: full SWEEP, zero static issues, zero TODO/FIXME/commented-out code, sync/spec gates, security review and a documented inventory. (D141) (D180)
- G-9. Unify docs, skill and code into one coherent structure with single homes for statements, pinned terminology, commands, dates and layering. (D139) (D162) (D166) (D178)

### 1.2 Non-Goals

- NG-1. Nothing on the CUT list is built, scaffolded, or prepared for. (D34)
- NG-2. No new runtime dependency and no build step for prose. (D3)
- NG-3. No scope growth in fix rounds and no push without the Oracle. (D3) (D36)
- NG-4. No full interview for brownfield fixes and no forcing legacy single-file specs into the trio. (D1) (D15)
- NG-5. "What's next?" never auto-advances a gate, adds a CLI, mode or MCP tool, writes state, or introduces a runtime engine; suggestions are advisory and the human owns gates. (D74) (D101)
- NG-6. The refactor introduces no behavior change, no new dependency, no public path move and no rewrite of immutable history; it is strict hygiene and structural unification only. (D143) (D154) (D174) (D179)

## 2. Data Model

- Decision log: append-only bullet entries `- D<nn> [STATUS] text — source: …`, numbers immutable. (D2)
- Open questions: `OQ-<n> [area] question — why it blocks`, mirrored by spec §10 and by OPEN decisions; the file stays a bare header when nothing is open. (D2) (D58) (D69)
- Gate matrix data: references/gate-matrix.json with `classes[<class>] = [gates]` and a sibling `non_gates[<class>] = [actors]`. (D12) (D50)
- Partition table: one row per subagent (id, module, write scope, interfaces, baseline ref) published as an artifact. (D23)
- Scope-check receipt: JSON carrying lane, diff ref, files checked, violations, and verdict. (D23)
- Handoff: HANDOFF.md with lane, stage and gate status, contract ref and SHA-256, open items, next brief, environment facts, and open loops. (D18)
- Version stamps: "live version stamp" is exactly the set pinned by `prompt_sync_check` — SKILL.md frontmatter, references/scribe-protocol.md and assets/stage-0-1-chat.prompt.md draft headers, references/spec-template.md version row, README self-hosted range, The_Artifact_Method.md header and ledger ranges, both driver VERSION constants, and spec/spec.md and spec/decisions.md headers — all one number; frozen target trios are excluded. (D4) (D61) (D111) (D130)
- Install zip: the curated subset of the tag archive defined by D7 and D8. (D7) (D8)
- "What's next?" decision table: a markdown table in `references/whats-next.md` with exactly 15 canonical checkpoint IDs — `0`, `1`, `2`, `3`, `4`, `5`, `6`, `6b`, `7`, `8`, `9`, `phase-gate-0`, `phase-gate-1`, `phase-gate-2`, `phase-gate-3` — and exactly 7 columns: `checkpoint | next step | alternatives | exact brief | gate or receipt | command | decision citation`, where `alternatives` is the sole cell allowed blank and the other six are required. (D78) (D83) (D92) (D102) (D106) (D115) (D119) (D131)
- "What's next?" read scope: HANDOFF.md, AGENTS.md, the spec/ trio and SKILL.md, derived on demand with no new file and no writes; no-prompt primer is TAM's two-sentence core (four ownerships: Intent, Contract, Sequencing, Gates; one pipeline with human-owned gates) followed by the detected-state next step. (D76) (D77) (D90) (D91) (D104)
- Amendment concern-area table: 7 applicable groups (Data model 1.4, Error and failure behavior 1.3, Usage 1.2, File behavior 1.0, UI 0.9, Performance and observability 0.8, Distribution/future-proofing 0.7; total 7.3); Privacy, Security and Platform are not applicable with recorded reasons. (D75)
- Refactor inventory: `spec/refactor-inventory.md` with `finding → decision → receipt` rows (non-normative) and `spec/security-notes.md` carrying security findings, decisions and waivers. (D146) (D147)
- Structure surfaces: `docs/STRUCTURE.md` maps every repo surface (router, references, runtime, maintainer, tests, assets, docs, spec) and its invariants, linked from README and CONTRIBUTING; `The_Artifact_Method.md` owns one terminology section; README owns one canonical command inventory pinned against each runtime script's `--help`. (D162) (D163) (D165)
- Cleanliness conventions: zero TODO/FIXME/commented-out code in shipped/live code and docs (historical CHANGELOG, spec decisions and review records remain immutable); tagged rationale comments `# Why:`, `# Invariant:`, `# Contract:`, `# Trap:`, `# Decision:`; one date source for Method header and CHANGELOG; report titled 'Spotless pass'; unified Oracle guides use second-person imperative voice. (D158) (D167) (D170) (D174) (D178)
- Refactor concern-area table: 8 applicable groups (Data model 1.4, Security 1.3, Error and failure behavior 1.3, Usage 1.2, File behavior 1.0, UI 0.9, Performance and observability 0.8, Distribution 0.7; total 8.6); Privacy and Platform are not applicable with recorded reasons. (D138)

## 3. Normative Behavior

### 3.1 Version and counts (Phase 0)

3.1. SKILL.md frontmatter, The_Artifact_Method.md header, and both driver VERSION constants MUST carry the same single public version, bumped in lockstep; the frontmatter is the source. (D4) (D61) (D65)
3.2. No synced document (README, quickstart, CONTRIBUTING, SKILL, Method) MAY quote a selftest count; counts appear only in command output, and historical documents such as CHANGELOG are exempt. (D5) (D54)
3.3. tests/prompt_sync_check.py MUST also check CONTRIBUTING.md, assets/AGENTS.template.md, README version and scope statements, and lane wording wherever duplicated. (D6)
3.4. A frozen TARGET spec trio (examples, brand) MUST keep the Skill version stamp it was frozen under and MUST NOT be re-stamped by a version bump; this repo's own contract is stamped current because amendments touch it. (D37) (D56) (D61)

### 3.2 Packaging and layout (Phase 0)

3.5. The install zip MUST contain SKILL.md, references/, runtime scripts, assets templates and the chat prompt, driver walkthroughs, examples/, LICENSE, README, and SECURITY.md, and MUST exclude brand/, repo spec/, case studies, CHANGELOG, ROADMAP, POSITIONING, RELEASE.md, tests/, and maintainer scripts. (D7) (D8) (D59)
3.6. README links to excluded files MUST be absolute GitHub URLs. (D7)
3.7. The attested SHA256SUMS set MUST equal the file set shipped in the install zip. (D7)
3.8. Maintainer-only scripts MUST live under maintainer/ and no live document or workflow MAY reference their old scripts/ paths (historical CHANGELOG entries keep them). (D9) (D54)
3.9. brand/logo-spec/open-questions.md MUST gain OQ entries for its two waived taste decisions (palette and personality) so its OPEN decisions and that file agree; its recorded freeze waiver MUST stand and no decision of it is rewritten. (D10)
3.10. ac-runner.py MUST NOT print a bare PASS when zero flows executed and MUST report executed, manual, and waived counts. (D11)

### 3.3 Gate matrix, schema, chat edition (Phase 1)

3.11. gate-check.py MUST read the gate matrix from references/gate-matrix.json by default and MUST keep fail-closed matching. (D12)
3.12. A regression test MUST prove that editing the rationale prose cannot change gate semantics. (D12)
3.13. references/spec-schema.json MUST be enforced at --emit-manifest: the verifier MUST refuse to write a manifest that violates the schema (exit 2), and its selftest MUST cover a valid and an invalid emission. (D13)
3.14. assets/stage-0-1-chat.prompt.md MUST be a chat preamble followed by the verbatim protocol text, and the sync check MUST keep verifying shared constants. (D14)

### 3.4 Lanes and session practice (Phase 2)

3.15. The pipeline MUST be documented as one pipeline with the lanes greenfield, brownfield-fix, brownfield-extension, and legacy single-file. (D15)
3.16. The lane MUST be recorded in AGENTS.md, the handoff, and any parallel partition table. (D15) (D18) (D23)
3.17. A fix that grows new behavior MUST stop, reclassify as an extension, and amend the contract before building. (D1) (D15)
3.18. Before every freeze, the Scribe MUST show a chat-only non-normative abstract shaped per lane and log "abstract shown, Oracle confirmed" (waived for revisions 3-8 under the Oracle's delegations, recorded not fabricated). (D16) (D52) (D68) (D70) (D110)
3.19. Source comments MUST keep why, invariants, contracts, decision citations, and traps, and MUST NOT carry narration, commented-out code, or changelog-in-comments. (D17)
3.20. HANDOFF.md MUST be written at session end, after each gate, and before reset, with the fields in §2, and old handoffs MUST be archived. (D18)
3.21. At least one read-only cold-context spec review MUST run before every freeze, followed by the D38 loop; findings use `id | severity | where | finding | why it matters | suggested resolution`. (D19) (D38) (D49) (D55) (D63) (D68)
3.22. The two Context-Fitted rules MUST be adopted with attribution to jjjardev/Context-Fitted, hypothesis status, and no claimed measured gain. (D20)

### 3.5 Parallel build lane (Phase 3)

3.23. Parallel build MUST be opt-in, MUST default to single-agent, and MUST run parallel proposers with one serial integrator where the harness is the sole writer to shared state and the sole merger. (D21) (manual)
3.24. The skeleton and seams MUST be pinned before fan-out, and work MUST NOT be parallelized when no clean seams exist. (D22) (manual)
3.25. Write scopes MUST be declared, published as a partition table, and mechanically checked; an out-of-scope diff MUST be rejected with a receipt. (D23)
3.26. Shared surfaces MUST be harness-only; subagents MUST request changes instead of editing them. (D24) (manual)
3.27. Interfaces MUST be frozen in the contract before fan-out. (D25) (manual)
3.28. Work MUST run in git worktrees with serial merges, an analyzer after each merge, the full sweep at the end, and recorded per-file authorship. (D26) (manual)
3.29. Every subagent receipt MUST carry lane, diff/ref, files touched, scoped analyzer/test output, interface requests, declared gaps, and evidence per claim. (D27) (manual)
3.30. The partition gate MUST be applied before fan-out, and the never-parallel list MUST hold; a failed gate MUST fall back to single-agent and say so. (D28)
3.31. A subagent MUST receive the full frozen contract, AGENTS.md, and its assignment, and its repo reads MUST be restricted to its scope plus declared interfaces. (D29) (manual)
3.32. Heavy builds and full suites MUST be serialized by the harness, and Stage 7 acceptance MUST be serial. (D30) (manual)
3.33. The lane's surface MUST be references/parallel-build.md, a SKILL.md stub, one AGENTS.template line, and scripts/scope-check.py, with no new mode or CLI. (D31)
3.34. The pilot MUST run at two subagents on the first real project with seams, and MUST fall back to single-agent if more than 2 integration defects occur or rework exceeds 25% of merged diff lines; tokens and wall clock are recorded but not gating. (D32) (D33)

### 3.6 Phase gates

3.35. Each phase MUST end with the full local sweep green, prompt_sync_check green, driver selftests green, and verifier plus spec-diff green on all spec fixtures including this repo's spec/. (D35)
3.36. Phase 0 MUST be net-negative LOC, measured by `git diff --numstat -M <parent> <phase-0 commit> -- . ':(exclude)spec/'` summed as added-minus-deleted (-23 at def4827 with spec/ excluded; -27 if brand/logo-spec is also excluded); spec/ is excluded because the work order creates the contract before Phase 0 begins, even though it is committed with it; if not net-negative, the work MUST stop with the reason reported. (D35) (D51) (D62) (D65)
3.37. Each phase gate report MUST show files changed, LOC delta, what was deleted, the drift class each change kills, lane impact, and open loops. (D35)
3.38. The work MUST stop at each phase gate for the Oracle and MUST NOT push unless the Oracle asks. (D36) (manual)
3.39. No CUT-list item MAY appear in the tree in any form, including scaffolding or "preparation". (D34)
3.40. The cold review MUST loop: after a revision round the same reviewer session re-checks every finding (addressed, partially, or not) and hunts new ones, until no blocker or major remains or 3 rounds pass (the Oracle may extend or freeze with recorded reasons); minors and nits MAY be deferred with a reason. (D38) (D49)
3.41. The first review pass MUST be cold, and disposition rounds MUST reuse the same reviewer session; the roles are named that way. (D39) (manual)
3.42. A blocker finding MUST name the AC or spec statement it breaks, or it is at most a major. (D40) (manual)
3.43. Review findings and their dispositions MUST be saved as a non-normative file next to the spec (spec/review-findings.md here), referenced at the freeze. (D41) (D53) (manual)
3.44. A spec trio is "green" only when both the verifier and spec-diff pass; index-only citations are not normative. (D42)
3.45. A spec MUST NOT cite another spec's decision numbers; it names the other spec in prose. (D43) (manual)
3.46. The pilot threshold MUST count integration defects (merge conflicts, scope violations, duplicated or missing work) separately from declared interface gaps, with rework as harness fix lines over delivered lines. (D44) (manual)
3.47. The partition table MUST be committed before worktrees are created. (D45) (manual)
3.48. `main` MUST be pushed before the release tag, never both in one command. (D46) (manual)
3.49. `verify-spec-outputs.sh --emit-manifest FILE` MUST accept the default spec directory. (D47)
3.50. A deferred finding MUST be recorded with its reason in the findings file or the discovery ledger. (D38) (D60) (D64) (D67)
3.51. A process-only rule is marked `(manual)` and covered by inspection; the traceability test MUST treat it as covered, and it MUST report every rule as AC-covered or manual. (D57) (D71)

### 3.7 "What's next?" advisory layer (extension)

3.52. At every checkpoint — each pipeline stage 0-9 including 6b and every numbered phase gate — every role emitting that stage or gate output MUST append a distinct labelled `## What's next?` section with the checkpoint ID, one primary next step, at most two alternatives, the exact brief to issue, the gate or receipt required, the exact command where one exists for a mechanical gate or receipt, and decision or AC citations, in terse imperative. `(manual)` (D78) (D79) (D92) (D93) (D95) (D96) (D106) (D108) (D119) (D122) (D123) (D129)
3.53. The suggestion MUST be derived on demand from HANDOFF.md, AGENTS.md, the spec/ trio and SKILL.md; it MUST NOT create or write any file, and every suggestion MUST cite its governing decision number or acceptance criterion. `(manual)` (D77) (D83) (D90) (D91)
3.54. Where a command exists for a mechanical gate or receipt, the section MUST include that exact command, not just its name. `(manual)` (D106) (D120)
3.55. Invoking the skill with no prompt, or with an optional stage or phase argument such as `stage 7`, MUST concisely explain TAM in two sentences (the four ownerships: Intent, Contract, Sequencing, Gates; one pipeline with human-owned gates), then give the current next step and exact brief within roughly 10 lines and under 150 words, or answer for the named stage when an argument is supplied. `(manual)` (D76) (D80) (D81) (D94) (D104)
3.56. When no project context exists in the read scope (no spec/, AGENTS.md or HANDOFF.md), the no-prompt spell MUST give the primer plus the `interview me for a spec: <idea>` entry brief; only when context exists but the stage is ambiguous, it MUST state the ambiguity and offer the two most likely stage briefs rather than guessing or refusing. `(manual)` (D88) (D109) (D117)
3.57. When no-prompt is invoked mid-Stage-0/1 interview on a DRAFT spec with active OPEN questions, it MUST answer with the current blocking question or open item and MUST NOT restart the interview. `(manual)` (D105)
3.58. The normative stage-to-next-step mapping MUST be the 15-row, 7-column markdown table in `references/whats-next.md` defined in §2, aligned with D78's numbered phase gates and carrying the `alternatives` field (allowed blank); SKILL.md carries the stub, the no-prompt/primer brief line and a stub link, and README.md carries one short 'What's next?' line pointing to it, while the chat edition and AGENTS.template mention the no-prompt spell. (D82) (D98) (D99) (D102) (D107) (D113) (D115) (D119)
3.59. Verification MUST extend prompt_sync_check to pin the version headers of spec/spec.md and spec/decisions.md and all three no-prompt pointers (README, chat edition, AGENTS.template), and MUST add `tests/whats_next_check.py` to `SWEEP` asserting the exact 15 checkpoint IDs and 7 column headers with only `alternatives` allowed blank; no new runtime dependency or CLI is added. (D74) (D97) (D99) (D101) (D103) (D107) (D111) (D114) (D115) (D118) (D131)
3.60. This increment MUST ship under version 0.10.0 with all live stamps, including spec/spec.md and spec/decisions.md, bumped in lockstep while frozen target trios keep their historical stamps. (D100) (D111)
3.61. The advisory condition rows in §4 (above §4.1) are normative and bound by the §3.52-3.54 block shape; when multiple conditions hold, the stale-handoff warning (D85) is appended only when a frozen spec exists in the read scope (excluding D88 and D105), then the first matching blocking condition applies in order D105, D88, D84, D86, D87, D89, D109, and otherwise the checkpoint table row (D78) applies. `(manual)` (D85) (D84) (D86) (D87) (D89) (D109) (D116) (D127) (D128) (D133)
3.62. At the 0.10.0 gate, the full v0.9.0 `SWEEP` plus `verify-spec-outputs.sh spec` and `spec-diff.py spec` MUST be green and recorded as the baseline regression receipt before the increment is offered for Oracle acceptance. (D73) (D112)
3.63. Every increment decision MUST be cited by a normative rule or acceptance criterion, §7 MUST stay numerically ordered without gaps through the current final AC, and `spec/acceptance-flows.json` MUST map every AC to a flow, manual or waiver so `ac-runner.py coverage spec` is green in `SWEEP`. `(manual)` (D121) (D125) (D126) (D132) (D183) (D184) (D197)

### 3.8 "Spotless pass" refactor (brownfield-fix)

3.64. This increment is a brownfield-fix refactor under the compressed amendment discipline; its regression baseline is the v0.10.0 full `SWEEP` plus `verify-spec-outputs.sh spec` and `spec-diff.py spec` green, recorded with a receipt, and the amendment freezes normally with a pre-freeze abstract and cold review (shown and confirmed for this freeze), with the `brownfield-fix` lane in AGENTS.md and the refreshed HANDOFF.md as freeze evidence. `(manual)` (D136) (D140) (D156) (D181) (D182) (D187) (D194) (D198)
3.65. Scope covers all Python (`scripts/`, `maintainer/`, `tests/`), docs/prose, packaging and spec alignment; all public paths stay fixed with no directory moves or renames. (D142) (D179)
3.66. Behavior preservation is strict: every selftest, parity corpus and CLI verb or flag stays unchanged; snapshot `--help` output, selftest outputs and parity corpus before and after, and any difference follows the single §4.1 path — stop, revert the offending step, keep the baseline green, and record a new decision only if a behavior change is intentionally authorized outside this fix. (D143) (D175) (D195) (D199)
3.67. Topology is a 4-6 lens read-only inventory swarm, a single-context serial refactor for mutex safety, and four independent read-only cold verification lenses (correctness, security, docs/coherence, mechanical hygiene). `(manual)` (D144) (D176)
3.68. The work order is inventory swarm → freeze amendment → mechanical hygiene gates → small reversible structural steps → docs unification → verification swarm; a step that breaks a gate MUST be reverted with its reason recorded, and no red gate is advanced. The six steps are not D35 phase gates and Phase 0 net-negative LOC does not apply; acceptance stops are the Stage 0/1 freeze gate, the hygiene-gate checkpoint after 3.69 lands, and the final AC-50 gate. `(manual)` (D151) (D177) (D193)
3.69. Hygiene enforcement MUST be stdlib-only test(s) in `SWEEP` with no new runtime dependency: zero TODO/FIXME/commented-out code and dead imports in live code and docs (historical CHANGELOG, spec decisions and review records exempt), `check()`-style assertions across `tests/` so `-O` cannot strip them, and a uniform `check()`/failures/exit-code harness and `--selftest` dispatch pattern in each selftest-capable single-file script (non-selftest scripts such as `tests/prompt_sync_check.py` keep their exact CLI), with no shared runtime module. (D141) (D145) (D154) (D159) (D169) (D173) (D174) (D185)
3.70. Dead-code and duplication policy: remove unused internal helpers, imports and variables after AST/grep verification and remove unreferenced classes (such as empty `_R7Session`) while keeping every public CLI symbol and documented environment variable such as `TAM_REFERENCE`; reduce duplication within each single-file driver to zero AST-identical duplicate function bodies with near-duplicates dispositioned in `spec/refactor-inventory.md`, without a shared runtime module. (D148) (D149) (D172) (D186) (D189)
3.71. Comment and generated-artifact cleanliness: use tagged rationale comments (`# Why:`, `# Invariant:`, `# Contract:`, `# Trap:`, `# Decision:`) under D17; the mechanical check enforces zero TODO/FIXME/commented-out code and comment tags with a recorded exemption list in `spec/refactor-inventory.md`, while narration-voice judgment is `(manual)` under the cold verification lens and never a wholesale comment rewrite; render complete `TEST_NOTES.md` and release-notes.md from sweep data with zero TODO placeholders. (D150) (D170) (D171) (D188)
3.72. The dedicated security axis covers `maintainer/`, secrets, `sweep.log` 0600 and `EXCLUDES`/`ATTESTED_FILES`; assert the 0600 discipline mechanically with no secret leakage in receipts, and record findings, decisions and waivers in `spec/security-notes.md`. (D146) (D160)
3.73. Unified structure (D139): add `docs/STRUCTURE.md` as the single carved-out new public path (with a SKILL.md stub) mapping every surface and its invariants, linked from README and CONTRIBUTING, and enforce strict layering — SKILL router at or below 280 lines → `references/` depth → Method human rationale → README install/overview → `docs/` walkthroughs and structure map, with only the chat edition duplicating protocol verbatim. (D162) (D166) (D179) (D192)
3.74. Coherence pins: one terminology section in `The_Artifact_Method.md` with `prompt_sync_check` pinning key terms; one canonical command inventory in README pinned against each runtime script's `--help`; `shipped_links_check.py` extended with stdlib checks of relative links, section anchors and D7 tag-pinned absolute GitHub URL form across shipped `.md` files (no network), while `prompt_sync_check` owns the README `--help` command-inventory pin; one date source where `bump-version.py` sets the Method header date and CHANGELOG date from the same `--date` and `prompt_sync_check` pins equality. (D163) (D164) (D165) (D167) (D196)
3.75. Single-file drivers MUST follow a consistent section order (constants → helpers → core → CLI → selftest) with uniform banners. (D168)
3.76. Gate evidence is the full `SWEEP` receipt, `spec/refactor-inventory.md` finding → decision → receipt rows, per-step analyzer/test output and a local zip checksum chain; never push without being asked. `(manual)` (D147) (D155) (D157) (D180) (D193)
3.77. D67 deferrals remain deferred unless closing one is stdlib-cheap; no scope growth inside fix rounds. `(manual)` (D137) (D161)

## 4. Error-Handling Matrix

| Condition | Required behavior | Decision |
|---|---|---|
| A phase's sweep fails | Fix inside the phase; never advance to the next gate | (D35) |
| Phase 0 is not net-negative | Stop and report why before Phase 1 | (D35) |
| A fix grows new behavior | Stop, reclassify extension, amend, re-freeze | (D1) (D15) |
| A subagent diff writes out of scope | Reject the diff and record the receipt | (D23) |
| No clean seams exist | Fall back to single-agent and say so | (D28) |
| A public path would move | Do not move it; the invariant wins unless the work order names the move | (D3) |
| A NOTE contradicts a locked decision | Ask before revising; the revision is a new decision | (D2) |
| An emitted manifest violates the schema | Refuse to write it and exit 2 | (D13) |
| Spec status is DRAFT or REVIEW with OPEN items or NOTE lines | Cite D84 and the relevant AC, resolve them and freeze, citing the Freeze Gate as prose context | (D83) (D84) (D92) (D124) |
| Spec status is DRAFT with no OPEN items and no NOTE lines | Cite D84 and request freeze before any build | (D84) (D124) (D128) |
| Spec status is REVIEW with no OPEN items and no NOTE lines | Cite D84 and confirm readiness to freeze | (D84) (D124) |
| HANDOFF.md is missing or its contract hash is stale | Flag the drift and, only when a frozen spec exists in the read scope, derive the next step from it; otherwise continue with the matched branch | (D85) (D133) |
| A stage gate sweep is failing | Name the failing gate, fix inside the phase, re-run the full sweep and stop for the Oracle; never suggest the next stage | (D86) |
| Audit or design swarm findings are open | Require gate-check, fix/defer and re-verification before advancing | (D87) |
| Recorded waivers or Oracle overrides exist at the gate | Show them explicitly with their reason and suggest the next stage without re-litigating | (D89) |
| No project context exists in the read scope | Give the two-sentence primer plus the `interview me for a spec: <idea>` entry brief | (D88) (D117) |
| No-prompt invoked mid-Stage-0/1 interview | Report the current blocking question or open item; do not restart the interview | (D105) |
| Context exists but the stage is undetermined from the read-scope files | State the ambiguity and offer the two most likely stage briefs | (D109) (D117) |
### 4.1 Refactor failure handling (not bound by 3.61 advisory precedence)

Refactor failures follow this order: secret or 0600 drift → revert offending
step → behavior-preservation stop → hygiene gate failure; rows below are
evaluated top-to-bottom in table order, with the first D160 row covering
receipt/cache secrets and 0600 and the later D160 row covering release
projection drift. (D190) (D199)

| Condition | Required behavior | Decision |
|---|---|---|
| A secret or 0600 permission drift appears in receipts or cache | Fail closed, redact, and record in `spec/security-notes.md` | (D146) (D160) (D190) |
| A refactor step breaks a gate | Revert that step, keep the baseline green, record why; never advance a red gate | (D151) (D190) |
| CLI `--help`, selftest output or parity corpus differs after a step | Stop, revert the offending step, keep the baseline green, and record a new decision only if a behavior change is intentionally authorized outside this fix | (D143) (D175) (D190) (D195) |
| A TODO/FIXME, commented-out code or dead import appears in live code or docs, or a bare `assert` appears in `tests/` | Hygiene gate fails; delete unused imports, remove TODO/FIXME or commented-out code (or convert to a tagged rationale comment), and replace bare `assert` in `tests/` with `check()` | (D141) (D159) (D170) (D174) (D199) |
| A public CLI symbol is deleted or a shared runtime module is introduced | Revert the step; D3 single-file and D143 preservation invariants win | (D143) (D149) (D190) |
| `TEST_NOTES.md` or release-notes.md contains a TODO placeholder | Notes renderer fails; regenerate from sweep data with zero placeholders | (D171) |
| `EXCLUDES` or `ATTESTED_FILES` shape drifts or an attested file is dropped | Revert the step; zip projection invariant wins | (D153) (D160) |
| Doc layering breaks or SKILL.md exceeds 280 lines | Revert the step; D166 router cap wins | (D166) (D192) |
| A relative link, section anchor, D7 tag-pinned URL or pinned `--help` command is stale, or Method/CHANGELOG dates diverge | Coherence check fails; repair the doc or command pin and re-run `shipped_links_check.py` and `prompt_sync_check.py` | (D164) (D165) (D167) (D196) |
| The local zip checksum chain is missing or unverified | Final gate fails; rebuild and verify the chain before acceptance | (D155) (D180) (D191) |

## 5. Architecture

- SKILL.md is the router with stubs; references/ holds lanes, context-fitting, parallel-build, and the gate matrix data; scripts/ holds runtime tools; maintainer/ holds version, release, and demo tooling; spec/ holds this contract. (D3) (D9) (D12) (D15) (D31)
- Every new reference file gets a SKILL.md stub so progressive disclosure holds. (D3)
- The install zip is a curated projection of the tag archive, built by make_release's exclusions. (D7)
- The parallel lane composes proposer subagents under one serial harness-integrator; it adds no mode or CLI. (D21) (D31)
- `references/whats-next.md` holds the 15-row checkpoint decision table; SKILL.md carries the stub, no-prompt/primer brief line and stub link; README.md carries the one short 'What's next?' line, and the chat edition and AGENTS.template carry sync-checked pointers, all pinned by prompt_sync_check. (D82) (D98) (D99) (D102) (D107) (D111) (D114) (D115)
- The advisory layer reads only HANDOFF.md, AGENTS.md, spec/ and SKILL.md; it adds no state file, CLI or runtime engine. (D74) (D77) (D90) (D91) (D101)
- `docs/STRUCTURE.md` is the canonical structure map, `The_Artifact_Method.md` owns terminology, README owns the command inventory, and `spec/refactor-inventory.md` plus `spec/security-notes.md` hold non-normative findings and dispositions. (D146) (D147) (D162) (D163) (D165)
- Hygiene enforcement lives in stdlib tests inside `SWEEP`; drivers remain single-file with uniform internal section order and `check()`-based selftests. (D145) (D168) (D169) (D173)

## 6. Locked Decisions Log

One line per decision; full entries live in decisions.md.

- D1 brownfield-extension lane for this upgrade
- D2 The Method is the product; spec/ is this repo's own contract
- D3 invariants: public paths, markdown-first, progressive disclosure, single-file drivers, single-agent default, no unasked push
- D4 one public version line (0.8.0), triple and reference coupling retired
- D5 hand-quoted selftest counts deleted
- D6 prompt_sync_check made total
- D7 curated install zip and absolute README links
- D8 SECURITY.md stays in the zip
- D9 maintainer scripts under maintainer/
- D10 brand/logo-spec open-question entries added for its waived taste decisions
- D11 ac-runner executed vs declared PASS
- D12 gate matrix as data plus a prose-edit regression test
- D13 spec-schema enforced at emit time
- D14 chat edition assembled from verbatim protocol text
- D15 lane router, AGENTS Lane field, README line
- D16 pre-freeze abstract per lane
- D17 comment rule
- D18 HANDOFF.md lifecycle
- D19 cold spec review before freeze
- D20 Context-Fitted: two rules only
- D21 parallel proposers, serial integrator
- D22 skeleton and seams first
- D23 declared write scopes and the scope-check receipt
- D24 shared surfaces are harness-only
- D25 interfaces frozen before fan-out
- D26 worktrees, serial merges, authorship record
- D27 fixed subagent receipt
- D28 partition gate and never-parallel list
- D29 subagent context and read scope
- D30 host limits serialized
- D31 lane surface: reference, stub, AGENTS line, scope-check script
- D32 pilot deferred to the first real project with seams
- D33 defects/rework pilot fallback threshold
- D34 CUT list is not built
- D35 phase gates, receipts, Phase 0 net-negative LOC
- D36 stop at each gate; no push unless asked
- D37 frozen trios keep their historical stamps
- D38 spec review is a subagent loop (re-review after each revision)
- D39 review roles: cold first pass, same reviewer for dispositions
- D40 a blocker names the AC it breaks
- D41 findings file saved next to the spec
- D42 green means verifier AND spec-diff
- D43 no foreign spec decision numbers
- D44 pilot threshold counts integration defects, not interface gaps
- D45 partition table committed before worktrees
- D46 push main before the tag
- D47 verifier --emit-manifest accepts the default spec dir
- D48 reading conventions come from the protocol
- D49 D19 superseded by the D38 loop; wording fixed
- D50 gate-matrix shape corrected
- D51 Phase 0 LOC receipt fixed and explained
- D52 abstract waived by delegation (rev 3-5)
- D53 cold-review absence recorded; findings file committed
- D54 count/path rules scoped to live docs
- D55 finding shape inlined
- D56 trio stamp 0.8.1
- D57 AC corrections (zip source, pilot record, both gates, schema seam, cap)
- D58 section 10 mirrors the resolved OQs
- D59 correction: D8 amends D7
- D60 deferred: AC-11 split, foreign-number check, handoff hash gate
- D61 version rules use the shared stamp
- D62 Phase 0 LOC receipt is -23 (command-correct)
- D63 cold-review waiver for rev 3-4 recorded
- D64 deferrals and AC scoping recorded
- D65 supersession corrections for D4/D51
- D66 testability fixes (live stamps, AC-6, cap assertion, split counts, handoff hash)
- D67 deferred: matrix rows, coverage grammar, AC mapping, receipt format, AC-11
- D68 review/abstract waived for revisions 7-8 (no-subagent direction)
- D69 open-questions file stays empty when nothing is open
- D70 abstract waiver covers revision 6
- D71 process-only rules are marked manual and traced
- D72 AC-11 split into four ACs
- D73 brownfield-extension payload with v0.9.0 baseline pin
- D74 existing invariants and laws hold
- D75 seven applicable concern groups, three N/A with reasons
- D76 no-prompt explains TAM and what can be done now concisely (inferred from seed)
- D77 derive state on demand
- D78 checkpoints are stages 0-9, 6b and phase gates
- D79 distinct labelled section at end of output
- D80 no-prompt gives primer, next step and exact brief
- D81 optional stage/phase argument
- D82 canonical no-prompt/primer brief line
- D83 cite governing decision or AC
- D84 unfrozen spec: resolve and freeze
- D85 flag missing or stale handoff, derive from spec
- D86 failing sweep: fix inside phase, never next stage
- D87 open swarm findings: gate-check before advancing
- D88 no context: primer plus greenfield entry brief
- D89 show waivers and overrides explicitly
- D90 bounded read scope
- D91 read-only, no writes
- D92 three-field suggestion block
- D93 one primary plus at most two alternatives
- D94 ~10 lines / under 150 words cap
- D95 heading '## What's next?' (preference)
- D96 terse imperative with citations (preference)
- D97 prompt_sync_check plus decision-table test
- D98 references/whats-next.md plus stub and amendment
- D99 chat edition and AGENTS.template sync
- D100 ship as 0.10.0
- D101 contract-only advisory non-goals
- D102 markdown decision table
- D103 test asserts complete checkpoint coverage
- D104 two-sentence primer core
- D105 mid-interview no-prompt reports blocking item
- D106 exact mechanical commands in block
- D107 one sync-checked README line
- D108 every role emits the block
- D109 undetermined stage: state ambiguity, offer two briefs
- D110 pre-freeze abstract shown and Oracle confirmed
- D111 contract headers are live stamps and sync-checked
- D112 baseline regression gate with receipt, no brittle step count
- D113 README owns the 'What's next?' line, SKILL.md has the stub link
- D114 prompt_sync_check pins all three no-prompt pointers
- D115 canonical 15 checkpoint IDs and exact column headers
- D116 §4 rows normative plus condition precedence
- D117 no-context and ambiguous-stage branches mutually exclusive
- D118 prose rules `(manual)`, mechanical checks named and in SWEEP
- D119 full field set including alternatives column
- D120 single mechanical-command trigger
- D121 missing increment decision citations added to ACs
- D122 'distinct labelled section' wording
- D123 '(preference)' means no expert default, choice is mandatory
- D124 D84 row citations and clean-REVIEW branch
- D125 §7 ACs ordered numerically (1..35); corrected to 1..36 by D126
- D126 acceptance-flows mapping for AC-27..AC-36
- D127 precedence includes D105 and D88
- D128 clean-DRAFT freeze-before-build row
- D129 checkpoint ID in emitted block
- D130 live version stamp set enumerated
- D131 alternatives sole blank cell
- D132 index attribution corrected
- D133 D85 warning scoped to frozen-spec context
- D134 Oracle-extended verification round
- D135 Freeze Gate: revision 15 FROZEN
- D136 brownfield-fix payload and v0.10.0 baseline pin
- D137 invariants and patch-bump policy inherited
- D138 eight applicable concern groups, two N/A
- D139 unified coherent structure requirement (volunteered)
- D140 brownfield-fix lane
- D141 measurable spotless gates
- D142 whole-skill refactor scope
- D143 strict behavior preservation
- D144 multi-lens inventory, solo edits, verification swarm
- D145 stdlib hygiene tests in SWEEP
- D146 dedicated security axis and security-notes
- D147 refactor-inventory finding → decision → receipt
- D148 conservative dead-code removal
- D149 local dedupe inside single-file drivers
- D150 D17 comments plus stale-doc fixes
- D151 revert failing refactor step
- D152 ship as 0.10.1
- D153 zip projection unchanged
- D154 stdlib only
- D155 inventory, receipts and checksum evidence
- D156 normal compressed freeze gate
- D157 stop at each phase gate, no unasked push
- D158 report titled 'Spotless pass' (preference)
- D159 check()-style assertions across tests/
- D160 assert 0600 and no secret leakage
- D161 D67 deferrals unless stdlib-cheap
- D162 docs/STRUCTURE.md structure map
- D163 terminology section and term pins
- D164 link/anchor/command check in live docs
- D165 README command inventory pinned to --help
- D166 strict doc layering
- D167 one date source pinned by prompt_sync_check
- D168 uniform single-file driver section order
- D169 uniform check()-based selftest harness
- D170 tagged comment taxonomy and mechanical ban
- D171 render notes with zero TODOs
- D172 remove unreferenced legacy shims
- D173 standardize selftest dispatch in single files
- D174 zero TODO/FIXME in live code/docs only
- D175 snapshot --help, selftest and parity baseline
- D176 four cold verification lenses
- D177 work order
- D178 second-person imperative voice (preference)
- D179 fixed public paths
- D180 final acceptance gate
- D181 pre-freeze abstract shown and Oracle confirmed
- D182 contract headers stay 0.10.0 until Stage 6 bump
- D183 §3.63 AC-order cap corrected
- D184 acceptance-flows mapping for AC-37..AC-50
- D185 selftest harness scoped to selftest-capable scripts
- D186 TAM_REFERENCE kept, removed from dead-code examples
- D187 `(manual)` markers on process-only §3.8 rules
- D188 mechanical comment proxy, narration `(manual)`
- D189 AST-identical duplicate metric for dedupe
- D190 §4 advisory vs refactor-failure split and precedence
- D191 §4 refactor-failure rows completed
- D192 docs/STRUCTURE.md single carved-out path with stub
- D193 explicit acceptance stops, no D35 phase gates
- D194 AGENTS/HANDOFF lane and hash freeze evidence
- D195 single behavior-preservation stop path
- D196 shipped-links scope and command-pin ownership
- D197 §10 question count corrected
- D198 AC-37 freeze citations completed
- D199 pass-2 cleanup (row 206, precedence order, 3.66, AC-50 bump trigger)
- D200 Freeze Gate: revision 18 FROZEN

## 7. Acceptance Criteria

- AC-1. `verify-spec-outputs.sh spec` and `spec-diff.py spec` both PASS on this trio at freeze. (D2) (D57)
- AC-2. Every LIVE version stamp reads the same version (frozen target trios keep their historical stamp, 3.4) and no synced document carries a selftest count. (D4) (D5) (D61) (D64) (D66)
- AC-3. prompt_sync_check is green and covers CONTRIBUTING, AGENTS.template, and README. (D6)
- AC-4. The install zip matches maintainer/make_release.py's EXCLUDES and README links to excluded files are absolute. (D7) (D57)
- AC-5. Maintainer scripts live in maintainer/ and no live document references the old paths. (D9) (D54) (D64)
- AC-6. brand/logo-spec passes both verify-spec-outputs.sh and spec-diff.py with no OPEN-count warning; DELEGATED advisories are tolerated. (D10) (D66)
- AC-7. ac-runner with zero executed flows never prints a bare PASS and its selftest covers the case. (D11)
- AC-8. gate-check reads the JSON matrix, the prose-edit test passes, and every selftest is green. (D12)
- AC-9. The chat edition contains the verbatim protocol text and the sync check is green. (D14)
- AC-10. Lane wording exists in SKILL/references, AGENTS.template carries a Lane field, and README states TAM works for new and existing apps. (D15)
- AC-11. The pre-freeze abstract is required by the protocol for each lane. (D16) (D72)
- AC-12. references/parallel-build.md, its SKILL stub, the AGENTS line, and scripts/scope-check.py exist; scope-check emits a receipt and rejects an out-of-scope path. (D23) (D31)
- AC-13. The partition gate and never-parallel list are documented and a failed gate states the single-agent fallback. (D28)
- AC-14. Every phase gate has a green sweep receipt and Phase 0's LOC delta is negative. (D35)
- AC-15. No CUT-list item exists in the tree. (D34)
- AC-16. SKILL.md stays at or below 280 lines. (D3)
- AC-17. The verifier refuses an invalid manifest and its selftest covers both outcomes (through the TAM_SPEC_SCHEMA seam). (D13) (D57)
- AC-18. The pilot threshold is recorded and the deferred pilot is an open loop in references/parallel-build.md's Pilot section, not a claimed pilot. (D32) (D33) (D57)
- AC-19. A revised draft is re-reviewed by the same reviewer session with a per-finding disposition and a new-findings section before the freeze. (D38) (D49)
- AC-20. A trio that passes the verifier but fails spec-diff is reported as not green. (D42)
- AC-21. `verify-spec-outputs.sh --emit-manifest FILE` writes a manifest with the default spec directory. (D47)
- AC-22. The traceability report classifies every normative rule as AC-covered or `(manual)`, with none unclassified. (D57) (D71)
- AC-23. The comment rule appears in the AGENTS template and the design-swarm brief. (D17)
- AC-24. The HANDOFF template carries its fields and the AGENTS template requires reading it and verifying the hash. (D18)
- AC-25. The cold review loop is in the protocol with the fixed finding shape. (D19)
- AC-26. The two Context-Fitted rules are in references/context-fitting.md with attribution and in the law text. (D20)
- AC-27. references/whats-next.md's markdown table has exactly the 15 canonical checkpoint IDs and 7 column headers of §2, with `alternatives` as the sole cell allowed blank and the other six non-blank. (D78) (D102) (D103) (D115) (D119) (D131)
- AC-28. SKILL.md carries the stub, the no-prompt/primer brief line and a stub link; README.md carries one short 'What's next?' line, and the chat edition, AGENTS.template and README pointers are sync-checked. (D82) (D95) (D98) (D99) (D107) (D113) (D114)
- AC-29. `tests/whats_next_check.py` is in `SWEEP` and asserts the exact checkpoint ID set and column headers, and prompt_sync_check pins both contract version headers and all three pointers. (D74) (D97) (D103) (D107) (D111) (D114) (D115) (D118)
- AC-30. No-prompt invocation without argument, with a stage/phase argument, with no project context, with an ambiguous stage and context present, and mid-Stage-0/1 interview each follow their specified branch within roughly 10 lines and under 150 words, with the two-sentence primer core. (D76) (D80) (D81) (D88) (D94) (D104) (D105) (D109) (D117)
- AC-31. The feature creates no file and writes nothing, derives from the bounded read scope, cites governing decisions or ACs, and includes exact commands where a command exists for a mechanical gate or receipt. (D77) (D83) (D90) (D91) (D106) (D120)
- AC-32. DRAFT/REVIEW with and without OPEN/NOTE items, stale handoff, failing sweep, open swarm findings, waivers and the D88/D109 branches each produce their specified suggestion under the §3.61 precedence, with no gate auto-advance; the D85 warning applies only when a frozen spec exists. (D84) (D85) (D86) (D87) (D89) (D101) (D116) (D117) (D124) (D133)
- AC-33. Every live version stamp, including spec/spec.md and spec/decisions.md, reads 0.10.0 in lockstep while frozen target trios keep their historical stamps. (D100) (D111)
- AC-34. Every role's stage or gate output ends with a distinct labelled '## What's next?' section carrying the checkpoint ID, one primary next step plus at most two alternatives, the exact brief, gate or receipt, command where applicable, and citations in terse imperative. (D79) (D92) (D93) (D95) (D96) (D108) (D119) (D122) (D123) (D129)
- AC-35. The 7 applicable concern areas are resolved with 0 OPEN and the 3 N/A areas carry recorded reasons. (D75)
- AC-36. At the 0.10.0 gate, the full v0.9.0 `SWEEP` plus `verify-spec-outputs.sh spec` and `spec-diff.py spec` are green and recorded as the baseline regression receipt. (D73) (D112)
- AC-37. The refactor is a brownfield-fix increment with the v0.10.0 full `SWEEP` plus verifier and spec-diff green as baseline (contract headers stay 0.10.0 until the final AC-50 acceptance gate), and it freezes normally with a pre-freeze abstract, cold review and `brownfield-fix` lane in AGENTS.md and HANDOFF.md. (D136) (D140) (D156) (D181) (D182) (D194) (D199) (D38)
- AC-38. Zero TODO/FIXME/commented-out code and dead imports in live code and docs, historical records exempt, enforced by stdlib check(s) in `SWEEP` with no new dependency. (D141) (D145) (D154) (D174)
- AC-39. All public paths stay fixed and every selftest, parity corpus, CLI verb and flag is unchanged; `--help`, selftest output and parity baseline are compared before and after. (D142) (D143) (D175) (D179)
- AC-40. A 4-6 lens read-only inventory swarm precedes edits, stateful refactor is serial, and four cold verification lenses (correctness, security, docs/coherence, mechanical hygiene) follow. (D144) (D176)
- AC-41. Every finding appears in `spec/refactor-inventory.md` with finding → decision → receipt rows; security findings, waivers and 0600/secret checks appear in `spec/security-notes.md`. (D146) (D147) (D160)
- AC-42. Unused internal helpers, imports, variables and unreferenced classes are removed after AST/grep verification while all public CLI symbols and `TAM_REFERENCE` remain; zero AST-identical duplicate function bodies remain within each single-file driver with near-duplicates dispositioned in `spec/refactor-inventory.md`. (D148) (D149) (D172) (D186) (D189)
- AC-43. Comments use tagged rationale (`# Why:`, `# Invariant:`, `# Contract:`, `# Trap:`, `# Decision:`) with a mechanical check for zero TODO/FIXME/commented-out code and tagged comments plus a recorded exemption list, while narration-voice judgment is `(manual)`; `TEST_NOTES.md` and release-notes.md render with zero TODO placeholders. (D150) (D170) (D171) (D188)
- AC-44. `docs/STRUCTURE.md` is the single carved-out new public path with a SKILL.md stub, mapping every surface and its invariants and linked from README and CONTRIBUTING; strict doc layering holds and SKILL.md stays at or below 280 lines. (D162) (D166) (D192)
- AC-45. `The_Artifact_Method.md` carries a terminology section pinned by `prompt_sync_check`; README carries one command inventory pinned against each runtime script's `--help`; `shipped_links_check.py` checks relative links, section anchors and D7 tag-pinned absolute URLs across shipped `.md` files. (D163) (D164) (D165) (D196)
- AC-46. `bump-version.py` sets the Method header date and CHANGELOG date from one `--date`, and `prompt_sync_check` pins their equality. (D167)
- AC-47. Single-file drivers follow constants → helpers → core → CLI → selftest section order with uniform banners, and all selftest-capable scripts use `check()`-based assertions and `--selftest` dispatch inside their own file. (D159) (D168) (D169) (D173)
- AC-48. Version bump to 0.10.1 in lockstep with all live stamps; `EXCLUDES` and `ATTESTED_FILES` keep their shape with no attested file dropped; D67 deferrals remain unless stdlib-cheap. (D152) (D153) (D161)
- AC-49. Work order is inventory → freeze → hygiene gates → reversible structural steps → docs unification → verification; a step breaking a gate is reverted with reason recorded; acceptance stops are freeze, the hygiene checkpoint and the final AC-50 gate (no D35 phase gates), and no push occurs unasked. (D151) (D157) (D177) (D193)
- AC-50. The 'Spotless pass' report and unified Oracle guides use second-person imperative voice; the final gate requires full SWEEP, zero hygiene findings, clean verification swarm and local zip checksum chain. (D155) (D158) (D178) (D180)

## 8. Performance Targets

- PT-1. SKILL.md MUST stay at or below 280 lines. (D3)
- PT-2. No new runtime dependency MAY be added. (D3)
- PT-3. Phase 0 MUST be net-negative in LOC. (D35)
- PT-4. The no-prompt answer stays around 10 lines and under 150 words, and the 'What's next?' section offers one primary step plus at most two alternatives. (D93) (D94)
- PT-5. Hygiene checks are stdlib-only, add no new runtime dependency or build step, and keep the full `SWEEP` green. (D145) (D154)

## 9. Design Conventions

- DC-1. Every new reference file carries a SKILL.md stub. (D3)
- DC-2. One public version line; no method, skill, or driver triple. (D4)
- DC-3. Audit findings and receipts keep the gate-check shape (id, class, author, gate, evidence, decision). (D35)
- DC-4. Prose is markdown-first: assemble the chat edition by hand, not with a generator framework. (D14)
- DC-5. The '## What's next?' section uses the full field set (checkpoint, next step, alternatives, exact brief, gate or receipt, command, decision citation) in terse imperative; the three core fields are next step, exact brief and gate or receipt. (D92) (D95) (D96) (D119)
- DC-6. The 'Spotless pass' inventory uses finding → decision → receipt rows, and unified Oracle guides use second-person imperative voice. (D147) (D158) (D178)

## 10. Open Questions

None; all questions were resolved before freeze by D8, D13, D32, D33, the 41 refactor questions (Q1-Q41, D140-D180), setup D136-D139 and abstract D181. (D58) (D138) (D197)