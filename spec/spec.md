# The Artifact Method — Normative Specification

| Artifact | The Artifact Method skill: one pipeline, explicit lanes, "What's next?" guidance, a behavior-preserving spotless refactor, a beta-feedback trim, the v0.12.0 speed tier, the v0.13.0 ultra-speed increment, the v0.14.0 coherence pass, the v0.15.0 final hardening release, and the v0.16.0 optional beta experience report |
|---|---|
| Date | 2026-12-27 |
| Status | FROZEN (revision 24) |
| Decisions | 295 (D1 to D295), 0 OPEN |
| Completeness at draft | 100% |
| Skill version | 0.16.0 |
| Author | jjjardev |

## 0. How to Read This Spec

Written for the AI Builder that implements this amendment and for the Oracle who freezes it.

- The Skill version stamp records the version current at this amendment. (D56)
- Earlier increment baselines, reviews and records live in `spec/decisions.md`; active contract keeps the current rules and recent decisions. (D1) (D56) (D73) (D112) (D134) (D136) (D140) (D182) (D199)
- Status FROZEN: single source of truth for the TAM contract; cite a decision on queries; increment history lives in decisions.md. (D2) (D135) (D200) (D245) (D263) (D273) (D278) (D280) (D284)
- Lines beginning `NOTE:` are Oracle review annotations; the Scribe enumerates every NOTE and revises. (D48)
- OPEN markers are unresolved; do not implement affected areas while OPEN items exist unless the Oracle records a waiver. (D48)
- MUST, SHOULD, and MAY follow RFC 2119. (D48)
- v0.16.0 beta experience report (D288-D295): baseline v0.15.0 release sweep (tag `v0.15.0`, commit `1438b1d`, receipt `/tmp/opencode/baseline-v0.15.0.log`) and both gates green; revision 24 FROZEN, cold review closed. (D288) (D292) (D293)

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
- G-10. Address participant beta-test feedback across protocol, tooling, docs, and evidence, and trim fluff while keeping every pinned contract green. (D202) (D217)
- G-11. Make TAM faster without weakening gates: blocking pre-review lint, Standard/Full tiers, 1+1 cold review default, persistent driver serve reuse for both drivers, timing hooks, and risk-scoped swarms. (D235) (D236) (D238) (D239) (D240) (D241) (D242) (D243)
- G-12. Ultra-speed increment: pooled browser serve, batched device flows, incremental flow cache, warm-environment/CI caching guidance, timing telemetry reports, preloaded cold-review briefs, and deterministic evidence zips. (D254) (D255) (D256) (D257) (D258) (D259) (D260) (D261)
- G-13. Coherence pass: one home per statement, aligned spec gates, consistent runner/driver/release behavior, complete inventories, and deterministic release assets. (D267) (D268) (D269) (D270) (D271)
- G-14. Offer an optional post-release beta experience report for the AI harness that ran TAM, with a template and checker that never gate release. (D289) (D290)

### 1.2 Non-Goals

- NG-1. Nothing on the CUT list is built, scaffolded, or prepared for. (D34)
- NG-2. No new runtime dependency and no build step for prose. (D3)
- NG-3. No scope growth in fix rounds and no push without the Oracle. (D3) (D36)
- NG-4. No full interview for brownfield fixes and no forcing legacy single-file specs into the trio. (D1) (D15)
- NG-5. "What's next?" never auto-advances a gate, adds a CLI, mode or MCP tool, writes state, or introduces a runtime engine; suggestions are advisory and the human owns gates. (D74) (D101)
- NG-6. The refactor introduces no behavior change, no new dependency, no public path move and no rewrite of immutable history; it is strict hygiene and structural unification only. (D143) (D154) (D174) (D179)
- NG-7. No behavior break for existing frozen trios, public paths, or pinned contracts during the trim. (D217)
- NG-8. The beta report is optional after release, never a gate, outside the app contract, and carries no secrets. (D289)

## 2. Data Model

- Decision log: append-only bullet entries `- D<nn> [STATUS] text — source: …`, numbers immutable. (D2)
- Open questions: `OQ-<n> [area] question — why it blocks`, mirrored by spec §10 and by OPEN decisions; the file stays a bare header when nothing is open. (D2) (D58) (D69)
- Gate matrix data: references/gate-matrix.json with `classes[<class>] = [gates]` and a sibling `non_gates[<class>] = [actors]`. (D12) (D50)
- Partition table: one row per subagent (id, module, write scope, interfaces, baseline ref) published as an artifact. (D23)
- Scope-check receipt: JSON carrying lane, diff ref, files checked, violations, and verdict. (D23)
- Handoff: HANDOFF.md with lane, risk tier, stage and gate status, contract ref and SHA-256, open items, next brief, environment facts, context estimate, reset marker, and open loops. (D18) (D283)
- Version stamps: "live version stamp" is exactly the set pinned by `prompt_sync_check` — SKILL.md frontmatter, references/scribe-protocol.md and assets/stage-0-1-chat.prompt.md draft headers, references/spec-template.md version row, README self-hosted range, The_Artifact_Method.md header and ledger ranges, both driver VERSION constants, and spec/spec.md and spec/decisions.md headers — all one number; frozen target trios are excluded. (D4) (D61) (D111) (D130)
- Install zip: the curated subset of the tag archive defined by D7 and D8. (D7) (D8)
- "What's next?" decision table: a markdown table in `references/whats-next.md` with exactly 15 canonical checkpoint IDs — `0`, `1`, `2`, `3`, `4`, `5`, `6`, `6b`, `7`, `8`, `9`, `phase-gate-0`, `phase-gate-1`, `phase-gate-2`, `phase-gate-3` — and exactly 7 columns: `checkpoint | next step | alternatives | exact brief | gate or receipt | command | decision citation`, where `alternatives` is the sole cell allowed blank and the other six are required. (D78) (D83) (D92) (D102) (D106) (D115) (D119) (D131)
- "What's next?" read scope: HANDOFF.md, AGENTS.md, the spec/ trio and SKILL.md, derived on demand with no new file and no writes; no-prompt primer is TAM's two-sentence core (four ownerships: Intent, Contract, Sequencing, Gates; one pipeline with human-owned gates) followed by the detected-state next step. (D76) (D77) (D90) (D91) (D104)
- Amendment concern-area table: 7 applicable groups (Data model 1.4, Error and failure behavior 1.3, Usage 1.2, File behavior 1.0, UI 0.9, Performance and observability 0.8, Distribution/future-proofing 0.7; total 7.3); Privacy, Security and Platform are not applicable with recorded reasons. (D75)
- Refactor inventory: `spec/refactor-inventory.md` with `finding → decision → receipt` rows (non-normative) and `spec/security-notes.md` carrying security findings, decisions and waivers. (D146) (D147)
- Structure surfaces: `docs/STRUCTURE.md` maps every repo surface (router, references, runtime, maintainer, tests, assets, docs, spec) and its invariants, linked from README and CONTRIBUTING; `The_Artifact_Method.md` owns one terminology section; README owns one canonical command inventory pinned against each runtime script's `--help`. (D162) (D163) (D165)
- Cleanliness conventions: zero TODO/FIXME/commented-out code in shipped/live code and docs (historical CHANGELOG, spec decisions and review records remain immutable); tagged rationale comments `# Why:`, `# Invariant:`, `# Contract:`, `# Trap:`, `# Decision:`; one date source for Method header and CHANGELOG; report titled 'Spotless pass'; unified Oracle guides use second-person imperative voice. (D158) (D167) (D170) (D174) (D178)
- Refactor concern-area table: 8 applicable groups (Data model 1.4, Security 1.3, Error and failure behavior 1.3, Usage 1.2, File behavior 1.0, UI 0.9, Performance and observability 0.8, Distribution 0.7; total 8.6); Privacy and Platform are not applicable with recorded reasons. (D138)
- Decision supersedes declaration: an entry suffix may append `; supersedes: D<a>[, D<b>]` after the source clause, naming earlier existing decisions, validated by both spec gates. (D204) (D221)
- Partition `interfaces` entries may be `path` or `path::Symbol`; preflight verifies files and symbols before fan-out. (D206) (D225)
- Driver serve protocol: one JSON object per line on stdin (`{"argv": [...]}`) and one JSON object per line on stdout (`{"exit": int, "stdout": str, "stderr": str}`) in both single-file drivers; per-request fresh-invocation isolation, JSON-only stdout, bad JSON exit 2 keep-alive, EOF exit 0; no shared runtime module. (D240) (D249)
- Risk tier: Standard (default) or Full is recorded in AGENTS.md and HANDOFF.md with the Standard/Full gate matrix in `references/lanes.md`; a recorded promotion reason is required when a Standard project grows new behavior, a data/security surface, or an unknown root cause. (D236) (D251)
- Gate timing: stdlib-only `scripts/tam-time.py LOG --gate-id ID [--tokens N] [--requests N] -- CMD...` appends `{"gate", "elapsed_s", "exit"}` plus optional non-negative integer `tokens`/`requests` keys only when supplied (omitted keys mean unmetered/not metered), creates parent dirs, logs no command arguments, validates ID against `[A-Za-z0-9._:/-]+`, invalid/missing flag values exit 2 without logging, and propagates child streams/exit; no new dependency. (D250) (D253) (D282)
- Beta experience report: optional post-release report rendered from `assets/BETA-REPORT.template.md` with metadata fields Project, Lane, Risk tier, TAM version, Report date, Harness/model, Release/tag, Contract SHA-256 and sections Run summary, What worked, Friction and failures, Metering, Suggestions, Open loops, Evidence; metering lines carry wall_clock_s, tokens, requests values that are non-negative integers or `not metered`. (D289) (D290)
- v0.16 concern-area table: 8 applicable groups (same weights; total 8.6); Privacy N/A (no secrets or new personal data; operator-chosen path), Platform N/A (no new OS target). (D292)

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
3.40. The cold review MUST loop: after a revision round the same reviewer session re-checks every finding (addressed, partially, or not) and hunts new ones, until no blocker or major remains; default is one cold pass plus one verification loop; a third pass runs when a blocker recurs or a major remains; beyond three passes requires a recorded Oracle extension; minors and nits MAY be deferred with a reason. (D38) (D49) (D247)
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
3.66. (Historical, satisfied by the v0.10.1 spotless refactor; see 3.94.) Behavior stayed preserved with CLI/help/selftest/parity snapshots unchanged; regressions followed §4.1. (D143) (D175) (D195) (D199) (D220)
3.67. Topology is a 4-6 lens read-only inventory swarm, a single-context serial refactor for mutex safety, and four independent read-only cold verification lenses (correctness, security, docs/coherence, mechanical hygiene). `(manual)` (D144) (D176)
3.68. (Historical, satisfied by the v0.10.1 spotless refactor; see 3.94.) Work order was inventory swarm → freeze amendment → mechanical hygiene gates → reversible structural steps → docs unification → verification swarm; red gates reverted with recorded reason; acceptance stops were freeze, hygiene checkpoint and final AC-49 gate; no D35 phase gates or Phase 0 LOC rule. `(manual)` (D151) (D177) (D193)
3.69. Hygiene enforcement MUST be stdlib-only test(s) in `SWEEP` with no new runtime dependency: zero TODO/FIXME/commented-out code and dead imports in live code and docs (historical CHANGELOG, spec decisions and review records exempt), `check()`-style assertions across `tests/` so `-O` cannot strip them, and a uniform `check()`/failures/exit-code harness and `--selftest` dispatch pattern in each selftest-capable single-file script (non-selftest scripts such as `tests/prompt_sync_check.py` keep their exact CLI), with no shared runtime module. (D141) (D145) (D154) (D159) (D169) (D173) (D174) (D185)
3.70. Dead-code/duplication policy: remove unused helpers, imports, variables and unreferenced classes after AST/grep checks while keeping public CLI symbols and documented env vars such as `TAM_REFERENCE`; zero AST-identical duplicate function bodies per single-file driver with near-duplicates dispositioned in `spec/refactor-inventory.md`, no shared module. (D148) (D149) (D172) (D186) (D189)
3.71. Comment/artifact cleanliness: use tagged rationale comments (`# Why:`, `# Invariant:`, `# Contract:`, `# Trap:`, `# Decision:`) under D17; mechanical check enforces zero TODO/FIXME/commented-out code and tags with an exemption list in `spec/refactor-inventory.md` (narration judgment is `(manual)`); `TEST_NOTES.md` and release-notes.md render complete with zero TODO placeholders. (D150) (D170) (D171) (D188)
3.72. The dedicated security axis covers `maintainer/`, secrets, `sweep.log` 0600 and `EXCLUDES`/`ATTESTED_FILES`; assert the 0600 discipline mechanically with no secret leakage in receipts, and record findings, decisions and waivers in `spec/security-notes.md`. (D146) (D160)
3.73. Unified structure (D139): add `docs/STRUCTURE.md` as the single carved-out new public path (with a SKILL.md stub) mapping every surface and its invariants, linked from README and CONTRIBUTING, and enforce strict layering — SKILL router at or below 280 lines → `references/` depth → Method human rationale → README install/overview → `docs/` walkthroughs and structure map, with only the chat edition duplicating protocol verbatim. (D162) (D166) (D179) (D192)
3.74. Coherence pins: Method terminology section pinned by `prompt_sync_check`; README canonical command inventory pinned against each runtime script's `--help`; `shipped_links_check.py` stdlib-checks relative links, section anchors and D7 tag-pinned GitHub URLs across shipped `.md` files (no network); one date source where `bump-version.py` sets Method/CHANGELOG dates from `--date` with prompt_sync equality. (D163) (D164) (D165) (D167) (D196)
3.75. Single-file drivers MUST follow a consistent section order (constants → helpers → core → CLI → selftest) with uniform banners. (D168)
3.76. Gate evidence is the full `SWEEP` receipt, `spec/refactor-inventory.md` finding → decision → receipt rows, per-step analyzer/test output and a local zip checksum chain; never push without being asked. `(manual)` (D147) (D155) (D157) (D180) (D193)
3.77. D67 deferrals remain deferred unless closing one is stdlib-cheap; no scope growth inside fix rounds. `(manual)` (D137) (D161)
3.78. In non-strict mode, `verify-spec-outputs.sh` warns (non-fatally) when AC text outside inline code contains a word-boundary `and` or `plus` token or a semicolon; unchanged inherited baseline ACs are suppressed per 3.131; existing frozen trios stay PASS; its selftest covers the warning, a clean AC, non-fatal exit, and a frozen-trio PASS. (D203) (D222) (D234) (D248) (D281)
3.79. Decision entries may append `; supersedes: D<a>[, D<b>]` in the suffix after the source clause; both `verify-spec-outputs.sh` and `spec-diff.py` parse only the semicolon-prefixed declaration and reject targets that do not exist or are not earlier; selftests cover valid and invalid forms; the Scribe protocol documents the form. (D204) (D221)
3.80. `references/lanes.md` documents the visual-token amendment path with WCAG 2.1 AA contrast (4.5:1 normal text, 3:1 large text or UI), compact failure-capable ACs bound to the token table instead of one AC per pixel, same verifier and cold review, retaining Stage 0/1 freeze, pre-freeze abstract, supersedes citation, and no reopening of behavior/data rules. `(manual)` (D205) (D224)
3.81. `scripts/scope-check.py` supports `--preflight [--root DIR]`; every partition `interfaces` entry is `path` or `path::Symbol`; empty `interfaces` is allowed; preflight checks file existence and word-boundary token presence for each named symbol; missing entries exit non-zero; selftest covers success and failure. (D206) (D225)
3.82. `references/target-bridge.md` carries the Stage 6b host/device hygiene checklist (daemons and leaked testers, AVD RAM and Gradle heap, `adb shell df -h /data`, one-file staging, warm AVD reuse, never wipe user data) and `SKILL.md` links it. `(manual)` (D207)
3.83. `The_Artifact_Method.md` Stage 6 and `SKILL.md` gates require a hosted-runner CI smoke before public release, naming deprecated runner setup actions and generated ignore files hiding build wrappers as drift traps. `(manual)` (D208)
3.84. `The_Artifact_Method.md` Stage 3 and `SKILL.md` state emulator/driver substitution is an open loop, not Stage 3 complete. `(manual)` (D209)
3.85. `verify-spec-outputs.sh` scans `<spec-dir>/flows/*.json` selector labels (`label`, `into`, `target`), matching case-insensitively with collapsed whitespace as a substring of active spec text; an absent label fails the freeze unless the step sets `"_external": true` or `"regex": true`; selftest covers match, failure, external opt-out, regex opt-out; `docs/flow.md` documents the rule. (D210) (D223)
3.86. `uitap.py` gains a `shell <command...>` verb and a `{"cmd": "shell", "command": [...]}` flow step for adb staging/cleanup; `command` must be a non-empty list of non-empty strings; empty/non-list/invalid shapes are rejected in preflight; non-zero adb shell exit maps to driver exit 1; selftest, `docs/flow.md`, and `docs/uitap.md` cover it. (D211)
3.87. `ac-runner.py` defines one `FLOW_INDEX_REQUIRED = ("passed", "failed", "steps_total", "steps")` constant shared by receipt validation; selftest round-trips an emitted receipt and rejects a missing key. (D212)
3.88. Metering records one build-time-log entry per phase `{phase, wall_clock_s, tokens, requests}` when the host exposes usage, otherwise the string `not metered`; estimates are forbidden. `(manual)` (D213) (D226)
3.89. `The_Artifact_Method.md` Stage 7 and `SKILL.md` gates require physical-device confirmations as tracked evidence artifacts (screenshot or `adb` output in the bundle), never prose. `(manual)` (D214)
3.90. The failure taxonomy and `references/gate-matrix.json` add seven classes with exact gates: Cross-layer ABI mismatch -> Cross-layer contract test, Stage 7 device run; Dependency license drift -> Dependency license audit, Third-party notice parity check; CI environment drift -> CI smoke run on a hosted runner at Stage 6, Stage 9 green CI; AVD storage exhaustion -> Device storage preflight (adb shell df -h /data); Amendment citation drift -> Cold spec review loop, spec-diff and verify-spec-outputs; Policy-store unit mismatch -> Round-trip test over persisted policy values, Stage 7 device run; Cross-layer path resolution -> Stage 7 device run, Path-resolution unit test; `gate-check.py` selftest asserts the exact mapping. (D215) (D227)
3.91. Method §13/§14 and ROADMAP record participant beta-run evidence (parallel lane exercised, security axis lens) while keeping the independent metered study, physical-device breadth, and metering open. `(manual)` (D216)
3.92. The shipped-prose trim enforces line caps (SKILL.md <=280, The_Artifact_Method.md <=600, README.md <=260, docs/quickstart.md <=70) via `prompt_sync_check`, records duplicated-rationale removal as reviewed at v0.11.0 (archived AC-123), and keeps every pinned contract (public paths, terminology, command inventory, links/anchors, no hand-quoted counts, chat verbatim sync, 15x7 What's next table) and the full SWEEP green. `(manual)` (D217) (D231)
3.93. (Historical, satisfied at v0.11.0; current rule 3.141/AC-294.) Ship as 0.11.0 with a CHANGELOG entry covering beta feedback and trim; all live stamps read 0.11.0 in lockstep via `bump-version.py`. (D218) (D220) (D246)
3.94. Archived acceptance records (v0.10.0-v0.15.0) live in `spec/archive/historical-acs-v0.15.0.md`; AC-33 (v0.10.0), AC-38 (v0.10.1), AC-47 (v0.10.1), 3.66, 3.93, 3.108, 3.118 and 3.126 are historical records satisfied at their releases; current behavior is governed by active rules 3.78-3.92, 3.94-3.107, 3.109-3.117, 3.119-3.142 while selftests and frozen trios stay green. (D220) (D246) (D253) (D264) (D265) (D274) (D275) (D291)
3.95. The baseline pin is the v0.10.1 full SWEEP plus both spec gates green before edits, recorded with its receipt path in `HANDOFF.md`. `(manual)` (D201) (D229)
3.96. Beta increment concern areas: 8 applicable `(manual)` (Data model 1.4, Security 1.3, Error and failure behavior 1.3, Usage 1.2, File behavior 1.0, UI 0.9, Performance and observability 0.8, Distribution/future-proofing 0.7; total 8.6); Privacy N/A (no new personal data or collection surface), Platform N/A (no new OS or platform target). (D228)
3.97. Cold review pass 1 findings are adjudicated and fixed in revision 19 with dispositions in `spec/review-findings.md`, and the same reviewer session re-checks per D38. `(manual)` (D230)
3.98. Freeze Gate: revision 19 is FROZEN with 0 OPEN after pass-4 review dispositions close with no blocker or major and both spec gates PASS, superseding the premature freeze of D219. `(manual)` (D219) (D232) (D233) (D234)
3.99. The two participant beta reports are addressed by this amendment's categories: verifier/protocol linting (3.78-3.80, 3.85), parallel preflight (3.81), host/CI/Stage guidance (3.82-3.84, 3.88-3.89), uitap shell (3.86), receipt schema (3.87), and taxonomy/evidence/trim (3.90-3.92). `(manual)` (D202)
3.100. `references/lanes.md` defines Standard (default) and Full risk tiers with a gate matrix: Full triggers are greenfield, auth/crypto/secrets, migrations/data loss, native ABI, untrusted parsers/media/corpus, a new platform, or a 3.101/3.107 trigger; Standard uses compressed entry, two correctness audit lenses, design lenses only when UI changed, 1 cold plus 1 verification pass, affected corpus during fixes with one full corpus pass at Stage 7 or named pre-release gate with receipt, mechanical hygiene plus one targeted final lens; Full uses full interview, two correctness plus two security-axis attacker/auditor lenses on triggers, two design lenses on any UI surface, up to three review rounds, full corpus at Stage 7, 5-lens spotlessness; promotion on new behavior, schema, security surface or unknown root cause is recorded in AGENTS.md/HANDOFF.md; evidence shape stays identical and only depth changes. (D236) (D251) (D253)
3.101. Visual-token auto-classification applies at Stage 3/0-1 entry when changed lines touch only presentation tokens or metrics (color, spacing, typography, radii, contrast) and no behavior, data, or test-logic lines; classification and any promotion reason are recorded in AGENTS.md or HANDOFF.md; uncertain classification promotes to Full with a recorded reason. `(manual)` (D237) (D251)
3.102. The default cold-review loop is one cold pass plus one verification/disposition loop; a third pass runs when a blocker recurs or a major remains; beyond three passes requires a recorded Oracle extension; a clean machine pre-review precedes the cold pass. `(manual)` (D238) (D247)
3.103. `verify-spec-outputs.sh` supports `--strict-new-ac [--baseline-spec FILE]`: baseline is the FILE if given, otherwise `git show HEAD:<path of <spec-dir>/spec.md relative to repo root>` when available; ACs match by id plus whitespace-collapsed body equality (leading/trailing trim, internal whitespace runs collapsed), and an identical body under a different id is inherited after pruning renumbering; new or changed compound ACs fail; identical inherited compound ACs are suppressed after baseline match; no resolvable baseline treats all compound ACs as new (exit 1); selftests cover baseline pass, changed failure, new-AC failure, missing-baseline failure, inherited-suppression output, whitespace normalization, renumbered-body inheritance, and custom spec-dir resolution; exact pre-review commands are `verify-spec-outputs.sh <spec-dir> --strict-new-ac` and `spec-diff.py <spec-dir>`, required by the Scribe protocol and SKILL before cold review. (D239) (D248) (D253) (D291)
3.104. Both `uitap.py` and `webtap.py` expose a `serve` verb implementing the JSON-lines protocol: request `{"argv": [...]}`; response `{"exit": int, "stdout": str, "stderr": str}`; each request is isolated like a fresh invocation (no state or evidence leakage across requests); stdout carries only JSON responses; diagnostics go to the response `stderr` field; bad JSON returns exit 2 and keeps the loop alive; EOF exits 0; version requests use the normal `version` argv; selftests cover version, bad JSON, repeated requests, EOF shutdown, and per-request isolation; `references/target-bridge.md` documents the protocol. (D240) (D249) (D253)
3.105. `ac-runner.py run` reuses one persistent `serve` process per driver run when available; the failure predicate is start failure, death/EOF, malformed or incomplete response, or timeout; on failure it kills the server and reruns that same flow one-shot once, recording the one-shot result; selftests cover the persistent path, request isolation/stream purity, and fallback through fake drivers. (D241) (D249)
3.106. Gate timing uses `scripts/tam-time.py`: `LOG --gate-id ID [--tokens N] [--requests N] -- CMD...`; LOG parents created; ID `[A-Za-z0-9._:/-]+`; missing/invalid flags, empty CMD, unknown flags exit 2 without writing; appends `{"gate","elapsed_s","exit"}` plus optional non-negative int `tokens`/`requests` only when supplied, without command arguments; streams child output/exit; selftest covers schema/dirs/redaction/CLI; Method §11, SKILL, README document. (D250) (D253) (D282) (D287)
3.107. Risk-scoped swarm templates: Standard audit uses two correctness lenses; design uses two deconflicted lenses only when UI changed; Full uses two correctness lenses plus two security-axis attacker/auditor lenses when security triggers, two design lenses on any UI surface; security-axis triggers promote Standard to Full and `references/security-axis.md` states the attacker/auditor pair; SKILL briefs, Method Stages 4/5, `references/lanes.md`, and `references/security-axis.md` document these defaults; triggers match 3.100 and 3.101. `(manual)` (D243) (D251) (D253)
3.108. (Historical, satisfied at v0.12.0; current rule 3.141/AC-294.) Ship as 0.12.0 (minor): live stamps stay 0.11.0 through baseline and freeze, then `bump-version.py` moves every live stamp to 0.12.0 in lockstep with a `CHANGELOG.md` entry. (D244) (D264)
3.109. Freeze Gate: revision 20 stays REVIEW until the cold-review loop closes with no blocker or major, both spec gates PASS, and 0 OPEN, with the review record in `spec/review-findings.md`. `(manual)` (D245)
3.110. Speed increment concern areas: 8 applicable `(manual)` (Data model 1.4, Security 1.3, Error and failure behavior 1.3, Usage 1.2, File behavior 1.0, UI 0.9, Performance and observability 0.8, Distribution/future-proofing 0.7; total 8.6); Privacy N/A (timing logs carry only gate id/elapsed/exit, no new personal data), Platform N/A (no new OS target; drivers stay Android/web). (D252)
3.111. `webtap.py serve` pools one Playwright browser runtime per serve process keyed by browser/headed config; each request creates a fresh context/page with storage state reloaded; a closed/dead browser is detected between requests and relaunched fresh on the next request; EOF closes browser and Playwright; selftests cover sequential no-leak and browser-death recovery, live smoke covers sequential no-leak flows. (D255) (D264)
3.112. `uitap.py flow` accepts one or more JSON file paths: all file paths and all steps are preflighted before any flow executes (exit 2 on invalid later file/step); sequential execution in one process with one serial resolution; a unique evidence directory per file; abort on first non-zero flow with that exit code; latest-flow points at the final completed file and logs tag entries by file; unchanged single-file behavior; no cross-action tree cache is added because stale trees risk missed defects; selftests/smoke cover batch, evidence separation, preflight-before-execution, abort, latest-flow. (D256) (D264)
3.113. `ac-runner.py run` supports optional `--cache-dir DIR` with `CACHE_SCHEMA = 1` requiring `--artifact FILE` and `--target-runtime STR` (missing/empty exits 2): key is sha256 over spec sha, mapping bytes hash, flow bytes hash, driver name, driver file hash, driver opts, timeout, artifact hash, target runtime and schema; entries store result fields plus `evidence_sha256` covering every file under the evidence dir (sorted relative path + sha256); a hit skips the driver only after cached result schema, manifest file existence/hashes and evidence index schema validate; JSON marks `cached` true/false; missing/corrupt/stale rerun uncached; release acceptance omits `--cache-dir`; selftests cover hit, stale, corrupt, key change, required flags. (D257) (D264) (D265)
3.114. Warm-environment and CI caching guidance: references/target-bridge.md documents AVD snapshot save/load and warm reuse with exact headings "AVD snapshot hygiene" and "Cache invalidation", requires snapshots/caches to exclude credentials, user data and secrets, invalidates on lockfile/SDK/toolchain/driver version change, and requires one fresh-environment cold-start smoke before release; assets/AGENTS.template.md documents Gradle/Flutter/Playwright dependency/build caches, cache invalidation, secret exclusion and off-critical-path R8 caching; prompt_sync_check pins those headings/phrases. `(manual)` (D258) (D264) (D265)
3.115. `scripts/tam-time.py report LOG [--json]` uses schema `tam-time-report/1`: per gate sorted by id with `count`, `min_s`, `median_s` (statistics.median), `p95_s` (nearest-rank index ceil(0.95*n)-1 clamped 0..n-1), `max_s`, `pass_rate` (exit==0 count / count, rounded 4 decimals), `tokens_total` (sum of supplied token values, absent counted 0), `requests_total` (sum of supplied request values, absent counted 0), `metered_entries` (count of valid entries with at least one of tokens/requests present; zero metered entries yield totals 0 and metered_entries 0); JSON fields `tool`, `log`, `entries` (valid lines), `skipped`, `gates`; malformed lines including invalid optional token/request values are skipped and `warning: skipped N malformed line(s)` goes to stderr; zero valid lines emit an empty gates report and exit 0; missing/unreadable log exits 2; selftests cover formulas, metering aggregation, JSON output, malformed skip, zero-valid-line behavior, missing/unreadable log. (D259) (D264) (D282) (D294)
3.116. `references/scribe-protocol.md` defines a preloaded cold-review briefing pack (changed spec sections/AC diff, touched decisions, untouched baseline summary, prior findings ledger with dispositions, exact pre-review commands); later passes receive only the diff since the last pass in the same reviewer session; direct chat-edition mirror; SKILL and Method mention it. (D260)
3.117. `make_release.py` writes evidence zip entries in fixed order (`SELFTEST.txt`, `TEST_NOTES.md`, `SHA256SUMS`), with fixed timestamps (1980-01-01 00:00:00), fixed mode external_attr 0o600<<16, and explicit ZIP_DEFLATED compresslevel=9 so repeated rebuilds with the same inputs are byte-identical and `--verify-published` is stable (scope: same Python/zlib version and identical evidence files); `make_release_check` verifies two builds from identical temp evidence are byte-identical. (D261) (D264)
3.118. (Historical, satisfied at v0.13.0; current rule 3.141/AC-294.) Ship as 0.13.0 (minor): live stamps stay 0.12.0 through baseline and freeze, then `bump-version.py` moves every live stamp to 0.13.0 in lockstep with a `CHANGELOG.md` entry. (D262) (D274)
3.119. Freeze Gate: revision 21 stays REVIEW until the cold-review loop closes with no blocker or major, both spec gates PASS, and 0 OPEN, with the review record in `spec/review-findings.md`. `(manual)` (D263)
3.120. Ultra-speed concern areas: 8 applicable (same weights as 3.110; total 8.6); Privacy N/A (cache keys hold hashes/paths, timing logs omit argv, no new personal data), Platform N/A (no new OS target; drivers stay Android/web). `(manual)` (D263)
3.121. Docs coherence fixes (D267/D274) remain required where AC-225..AC-239 pin them: AGENTS receipt/pre-review lines, SKILL Full triggers and HANDOFF rule, README depth tiers/tam-time/cache rows, uniform lanes/scribe wording, gitignored runtime paths with external release bundles, Method Stage 9 push-main-before-tag and kit/role pointers, quickstart target-free/current tag, whats-next phase-gate note, and pointer-only dedupe preserving required operational fields. (D267) (D274)
3.122. Spec-gate parity: ordinary entries require an em-dash suffix clause containing `source:` (canonical `— source: …` or waiver `— waived …; source: …`), optionally followed by `; supersedes: D<a>[, D<b>]`; a legacy non-source em-dash clause is accepted only when `<spec-dir>` ends with `brand/logo-spec`; both verify-spec-outputs.sh and spec-diff.py reject ordinary entries lacking the em-dash source suffix and dangling D citations on any active line; tests/gate_parity_check.py in SWEEP subprocess-runs both gates over shared fixtures covering missing source, legacy brand/logo-spec acceptance, dangling citation, status whitelist, sequential numbers, duplicate, supersedes valid/invalid, waiver pass/negated, clear/in parity; selftests cover both. (D268) (D274) (D275) (D276) (D277) (D294)
3.123. ac-runner coherence: serve timeout triggers one-shot fallback for the same flow; result includes cached bool; serve stdout/stderr must be strings; index schema requires non-negative int counts (not bool), passed+failed <= steps_total, len(steps) == passed+failed, steps list of dicts; cache validates key match, canonical evidence path match and manifest; selftests cover timeout fallback, malformed envelope, negative/over-sum counts, key/evidence mismatch, tampered cache. (D269) (D274) (D295)
3.124. Driver/tooling coherence: both drivers define FLOW_INDEX_KEYS equal to ac-runner FLOW_INDEX_REQUIRED via parity test; parity corpus asserts serve_response parity and flow-index key equality; clear/in divergence is explicit (webtap clear `--into`/`--in` same clear; uitap rejects both exit 2; redact_argv identical; recorded in parity corpus EXPECTED_DIVERGENCE and target-bridge parity row); tam-time rejects bool/non-finite/negative elapsed, escapes markdown cells backslash→\\, pipe→\|, newline→space, and selftest failures exit 2. (D270) (D274) (D275)
3.125. Release/prompt coherence: make_release builds skill zip/SHA256SUMS from one tag tar via deterministic helper preserving file set, regular-file permission bits, symlink targets/type bits and `the-artifact-method/` prefix while fixing order, 1980 timestamps, create_system/uid-gid/flags, compresslevel 9; make_release_check asserts byte-identical skill zips with equivalent names/perms/symlinks, RELEASE.md §2 `# step:` markers equal SWEEP names in order, no manual zip fallback; prompt_sync_check maps tracked scripts/references/tests/maintainer filenames in docs/STRUCTURE.md and scripts in README inventory. (D271) (D274) (D275) (D295)
3.126. (Historical, satisfied at v0.14.0; current rule 3.141/AC-294.) Ship as 0.14.0 (minor): live stamps stay 0.13.0 through baseline/freeze then `bump-version.py` moves all live stamps to 0.14.0 with a CHANGELOG entry. (D272) (D286) (D266)
3.127. Freeze Gate: revision 22 stays REVIEW until the cold-review loop closes with no blocker or major, both spec gates PASS, and 0 OPEN, with the review record in `spec/review-findings.md`. `(manual)` (D273)
3.128. Coherence concern areas: 8 applicable (same weights as 3.110; total 8.6); Privacy N/A (no new personal data; hashes/paths only), Platform N/A (no new OS target). `(manual)` (D273)

3.129. Pruning rule: active spec.md MUST stay <=102400 bytes and <=300 ACs; every amendment prunes stale/verbose/historical detail to decisions.md or archive single homes; `verify-spec-outputs.sh` warns when either budget is exceeded; this repo's §6 index keeps the recent D288+ window with a full-log pointer; v0.16.0 has no AC-count waiver. (D279) (D291)
3.130. The stable spec title is "# The Artifact Method — Normative Specification"; increment history lives in decisions.md and §0. (D280)
3.131. Compound-AC lint resolves the baseline (git HEAD or --baseline-spec) in both modes, treats identical whitespace-collapsed bodies under new ids as inherited after renumbering, suppresses warnings for unchanged inherited ACs, warns on new/changed ACs in non-strict mode, and fails new/changed ACs under --strict-new-ac; selftests cover suppression and renumber inheritance. (D281) (D291)
3.132. `tam-time.py` accepts optional `--tokens N --requests N` before `--` (non-negative integers, not bool; invalid/missing value exits 2 without executing/logging), stores supplied keys only in the log line, and `report` aggregates `tokens_total`, `requests_total`, `metered_entries` per 3.115; omitted fields remain absent/unmetered and `not metered` stays the honest documentation value. (D282)
3.133. Operator context budget: effective bound is min(220k tokens live context, 50% of host window); exceeding either bound is a process violation; write HANDOFF with current context estimate and reset marker before reset; context-fitting, SKILL, AGENTS template, HANDOFF template and prompt_sync pin the rule. `(manual)` (D283)
3.134. (Historical, satisfied at v0.15.0; current rule 3.141/AC-294.) Ship as 0.15.0 (minor): live stamps stay 0.14.0 through baseline/freeze, then `bump-version.py` moves all live stamps to 0.15.0 in lockstep with a CHANGELOG entry; external adoption gaps (no third-party run, unrun parallel pilot, 0 stars, no revenue) remain open loops and are not fabricated, owned by Method §13 and ROADMAP. `(manual)` (D284) (D291)
3.135. (Historical, satisfied at v0.15.0; current Freeze Gate 3.142.) Freeze Gate: revision 23 stays REVIEW until the cold-review loop closes with no blocker or major, both spec gates PASS, and 0 OPEN; concern areas 8 applicable (total 8.6), Privacy N/A (no new personal data; counters only), Platform N/A (no new OS target). `(manual)` (D285) (D291)

### 3.9 Beta experience report (optional, after Stage 9)

3.136. After Stage 9 release, the AI harness that used TAM MAY write an optional beta experience report; it is never a stage gate, never blocks or changes release, and lives outside the app contract at an operator-chosen path. (D289)
3.137. The report renders from `assets/BETA-REPORT.template.md` with metadata fields Project, Lane, Risk tier, TAM version, Report date, Harness/model, Release/tag, Contract SHA-256 and sections Run summary, What worked, Friction and failures, Metering, Suggestions, Open loops, Evidence; the exact optional brief is `write a beta report on your TAM experience`. (D289)
3.138. `SKILL.md`, `The_Artifact_Method.md` Stage 9, `references/whats-next.md` (outside the 15-row checkpoint table), `assets/AGENTS.template.md`, `README.md` and `docs/STRUCTURE.md` document the optional beta report flow, template, script and non-gate status. (D289)
3.139. `scripts/beta-report.py` is a stdlib-only single-file CLI: `new REPORT [--from-handoff FILE] [--date YYYY-MM-DD] [--force]` writes the template with the TAM version from `SKILL.md` and HANDOFF lane/tier/contract/tag metadata, creates parent dirs, and refuses existing output without `--force` (exit 2); `check REPORT` validates required metadata, headings, placeholder-free content, secrets-free content via obvious-pattern rejection and metering values (non-negative integer or `not metered`), exiting 1 on invalid reports and 2 on usage/IO errors; `selftest` covers new/check round-trip, overwrite refusal, invalid metadata/metering/section/secret pattern failures and exit codes. (D290) (D294) (D295)
3.140. `tests/prompt_sync_check.py` pins the beta-report template, script, brief and non-gate statements across shipped docs; `SWEEP` and `RELEASE.md` include the beta-report selftest, and `make_release.py` `ATTESTED_FILES` includes `scripts/beta-report.py` and `assets/BETA-REPORT.template.md`. (D290)
3.141. Ship as 0.16.0 (minor): live stamps stay 0.15.0 through baseline/freeze, then `bump-version.py` moves all live stamps to 0.16.0 in lockstep with a CHANGELOG entry. `(manual)` (D293)
3.142. Freeze Gate: revision 24 stays REVIEW until the cold-review loop closes with no blocker or major, both spec gates PASS, and 0 OPEN; concern areas 8 applicable (same weights; total 8.6), Privacy N/A (secrets-free report, operator path), Platform N/A (no new OS target). `(manual)` (D292)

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
| A compound AC token or semicolon appears outside inline code | Warn; split to one checkable claim, PASS remains | (D203) (D222) |
| A `; supersedes:` target is missing or not earlier | Fail both spec gates; semicolonless supersedes text is ordinary prose and ignored | (D204) (D221) |
| A flow selector label is absent from active spec text | Fail the freeze verifier unless the step sets `"_external": true` or `"regex": true` | (D210) (D223) |
| A partition interface file or symbol is missing at preflight | Fail preflight; do not fan out | (D206) (D225) |
| A hosted CI run fails or drifts before release | Smoke at Stage 6; fix workflow or ignore rules before Stage 9 | (D208) |
| Baseline pin is missing or red before edits | Stop; record the v0.10.1 baseline receipt in HANDOFF.md | (D201) (D229) |
| A new or changed compound AC would enter cold review | `--strict-new-ac` fails the pre-review; split the AC first | (D239) |
| A Standard-tier project grows new behavior, data/security surface, or unknown root cause | Promote to Full with a recorded reason in AGENTS.md and HANDOFF.md | (D236) |
| A `serve` request fails or times out | Kill the server process; fall back to one-shot driver invocation | (D241) |
| A blocker recurs or a major remains after two review passes | A third pass runs; beyond three passes requires a recorded Oracle extension reason | (D247) (D253) |
| A cache hit has stale/corrupt result or missing/changed evidence manifest | Ignore the cache, rerun that flow uncached, overwrite cache entry | (D257) (D264) |
| A timing report log is missing or unreadable | Exit 2 with a clear error, write no report | (D259) (D264) |
| Evidence zip rebuild bytes differ from published asset | Fail verification; rebuild deterministically from fixed inputs | (D261) (D264) |
| Pooled browser dies between serve requests | Detect, discard runtime, relaunch fresh browser on the next request | (D255) (D264) |
| Beta report has placeholders or invalid metadata/metering/sections | `beta-report.py check` exits 1 listing failures; fix report before sharing; never blocks release | (D290) |
| Beta report output exists without `--force` or inputs are unreadable | Refuse overwrite or exit 2 with a clear error; write nothing | (D290) |
| Pruning renumbers inherited ACs and `--strict-new-ac` sees new ids | Treat unchanged whitespace-collapsed body as inherited; fail only new/changed compound ACs | (D291) |
| A later batch flow file is invalid or a flow fails | Preflight all files/steps first; after execution starts abort on first non-zero file with its exit code | (D256) (D264) |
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
- Beta-feedback additions stay inside existing single-file scripts and references: AC/flow checks in `verify-spec-outputs.sh`, supersedes validation in both `verify-spec-outputs.sh` and `spec-diff.py`, preflight in `scope-check.py`, index schema in `ac-runner.py`, `shell` verb/step in `uitap.py`; no new dependency or shared runtime module. (D203) (D204) (D206) (D210) (D211) (D212)
- Speed-tier additions live inside existing surfaces: `serve` in both single-file drivers, persistent client in `ac-runner.py`, `--strict-new-ac` in `verify-spec-outputs.sh`, stdlib single-file `scripts/tam-time.py` wrapper, and tier rules in references/docs; no shared runtime module or new dependency. (D239) (D240) (D241) (D250) (D251)
- Ultra-speed additions stay in existing surfaces: pooled browser and fresh-context serve in `webtap.py`, batched multi-file flows in `uitap.py`, optional content-addressed cache in `ac-runner.py`, report mode in `tam-time.py`, cold-review briefing pack in `scribe-protocol.md`, deterministic evidence zip in `make_release.py`; no new dependency or shared module. (D255) (D256) (D257) (D259) (D260) (D261) (D264) (D265)
- Beta-report additions stay in one stdlib single-file script, one asset template and existing docs surfaces; no new dependency, stage or mode. (D289) (D290)

## 6. Locked Decisions Log

Full append-only log: `spec/decisions.md`; active index window D288-D295 (historical entries live in decisions.md):

- D288 lane baseline v0.15.0
- D289 optional post-release beta report flow/template/docs
- D290 beta-report.py CLI/validation/selftests and integration pins
- D291 archive 41 historical ACs, renumber to 299, body-inheritance lint
- D292 revision-24 Freeze Gate and concern areas
- D293 ship 0.16.0 lockstep bump
- D294 review pass-1 corrections
- D295 review pass-2 corrections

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
- AC-33. (Historical, satisfied at v0.10.0. Current rule 3.141/AC-294.) Every live version stamp including spec/spec.md, spec/decisions.md reads 0.10.0 in lockstep while frozen target trios keep their historical stamps. (D100) (D111) (D220)
- AC-34. Every role's stage or gate output ends with a distinct labelled '## What's next?' section carrying the checkpoint ID, one primary next step plus at most two alternatives, the exact brief, gate or receipt, command where applicable, and citations in terse imperative. (D79) (D92) (D93) (D95) (D96) (D108) (D119) (D122) (D123) (D129)
- AC-35. At the 0.10.0 gate, the full v0.9.0 `SWEEP` plus `verify-spec-outputs.sh spec` and `spec-diff.py spec` are green and recorded as the baseline regression receipt. (D73) (D112)
- AC-36. The refactor is a brownfield-fix increment with the v0.10.0 full `SWEEP`, verifier, spec-diff green as baseline (contract headers stay 0.10.0 until the final AC-49 acceptance gate). It froze normally with a pre-freeze abstract, cold review, `brownfield-fix` lane in AGENTS.md/HANDOFF.md. (D136) (D140) (D156) (D181) (D182) (D194) (D199) (D38)
- AC-37. Zero TODO/FIXME/commented-out code and dead imports in live code and docs, historical records exempt, enforced by stdlib check(s) in `SWEEP` with no new dependency. (D141) (D145) (D154) (D174)
- AC-38. (Historical, satisfied for the v0.10.1 spotless refactor; see 3.94.) All public paths stay fixed and every selftest, parity corpus, CLI verb and flag is unchanged; `--help`, selftest output and parity baseline are compared before and after. (D142) (D143) (D175) (D179) (D220)
- AC-39. A 4-6 lens read-only inventory swarm precedes edits, stateful refactor is serial, and four cold verification lenses (correctness, security, docs/coherence, mechanical hygiene) follow. (D144) (D176)
- AC-40. Every finding appears in `spec/refactor-inventory.md` with finding → decision → receipt rows; security findings, waivers and 0600/secret checks appear in `spec/security-notes.md`. (D146) (D147) (D160)
- AC-41. Unused internal helpers, imports, variables and unreferenced classes are removed after AST/grep verification while all public CLI symbols and `TAM_REFERENCE` remain; zero AST-identical duplicate function bodies remain within each single-file driver with near-duplicates dispositioned in `spec/refactor-inventory.md`. (D148) (D149) (D172) (D186) (D189)
- AC-42. Comments use tagged rationale (`# Why:`, `# Invariant:`, `# Contract:`, `# Trap:`, `# Decision:`) with a mechanical check for zero TODO/FIXME/commented-out code and tagged comments plus a recorded exemption list, while narration-voice judgment is `(manual)`; `TEST_NOTES.md` and release-notes.md render with zero TODO placeholders. (D150) (D170) (D171) (D188)
- AC-43. `docs/STRUCTURE.md` is the single carved-out new public path with a SKILL.md stub, mapping every surface and its invariants and linked from README and CONTRIBUTING; strict doc layering holds and SKILL.md stays at or below 280 lines. (D162) (D166) (D192)
- AC-44. `The_Artifact_Method.md` carries a terminology section pinned by `prompt_sync_check`; README carries one command inventory pinned against each runtime script's `--help`; `shipped_links_check.py` checks relative links, section anchors and D7 tag-pinned absolute URLs across shipped `.md` files. (D163) (D164) (D165) (D196)
- AC-45. `bump-version.py` sets the Method header date and CHANGELOG date from one `--date`, and `prompt_sync_check` pins their equality. (D167)
- AC-46. Single-file drivers follow constants → helpers → core → CLI → selftest section order with uniform banners, and all selftest-capable scripts use `check()`-based assertions and `--selftest` dispatch inside their own file. (D159) (D168) (D169) (D173)
- AC-47. (Historical, satisfied at v0.10.1. Current rule 3.141/AC-294.) Version bump to 0.10.1 moved live stamps in lockstep. `EXCLUDES`/`ATTESTED_FILES` kept shape with no attested file dropped. D67 deferrals remained unless stdlib-cheap. (D152) (D153) (D161) (D220)
- AC-48. Work order was inventory → freeze → hygiene gates → reversible structural steps → docs unification → verification. A step breaking a gate was reverted with reason recorded. Acceptance stops were freeze, hygiene checkpoint, final AC-49 gate (no D35 phase gates), with no push unasked. (D151) (D157) (D177) (D193)
- AC-49. The 'Spotless pass' report and unified Oracle guides use second-person imperative voice; the final gate requires full SWEEP, zero hygiene findings, clean verification swarm and local zip checksum chain. (D155) (D158) (D178) (D180)
- AC-50. `verify-spec-outputs.sh` emits a compound-AC warning for a word-boundary `and` token outside inline code. (D203) (D222)
- AC-51. `verify-spec-outputs.sh` emits a compound-AC warning for a word-boundary `plus` token outside inline code. (D203) (D222)
- AC-52. `verify-spec-outputs.sh` emits a compound-AC warning for a semicolon outside inline code. (D203) (D222)
- AC-53. In non-strict mode a compound-AC warning stays non-fatal with exit 0 `result: PASS`. (D203) (D222) (D248)
- AC-54. `verify-spec-outputs.sh` selftest covers the compound-AC warning. (D222)
- AC-55. `verify-spec-outputs.sh` rejects a `supersedes:` target that is not an earlier decision. (D204) (D221)
- AC-56. `verify-spec-outputs.sh` rejects a `supersedes:` target that does not exist. (D204) (D221)
- AC-57. `spec-diff.py` rejects a non-earlier `supersedes:` target. (D204) (D221)
- AC-58. `spec-diff.py` rejects a missing `supersedes:` target. (D204) (D221)
- AC-59. `verify-spec-outputs.sh` selftest accepts a valid `; supersedes:` clause. (D221)
- AC-60. `spec-diff.py` selftest accepts a valid `; supersedes:` clause. (D221)
- AC-61. Both spec-gate selftests ignore semicolonless supersedes text. (D221)
- AC-62. `references/lanes.md` documents the visual-token amendment path. (D205) (D224)
- AC-63. `references/lanes.md` states the WCAG 2.1 AA contrast thresholds 4.5:1 normal text, 3:1 large text or UI. (D205) (D224)
- AC-64. `references/lanes.md` states the visual-token path retains Stage 0/1 freeze, pre-freeze abstract, supersedes citation, no reopening behavior/data rules. (D205) (D224)
- AC-65. `scripts/scope-check.py` supports `--preflight` with optional `--root DIR`. (D206) (D225)
- AC-66. `scope-check.py --preflight` fails on a missing interface file. (D206) (D225)
- AC-67. `scope-check.py --preflight` fails on a missing `path::Symbol` word-boundary token. (D206) (D225)
- AC-68. `scope-check.py --preflight` passes when every interface file exists with each named symbol present. (D206) (D225)
- AC-69. `scope-check.py` selftest covers preflight success. (D206) (D225)
- AC-70. `scope-check.py` selftest covers preflight failure. (D206) (D225)
- AC-71. `references/target-bridge.md` carries the Stage 6b host/device hygiene checklist. (D207)
- AC-72. The hygiene checklist names `adb shell df -h /data`, warm AVD reuse, one-file staging, never wiping user data. (D207)
- AC-73. The hygiene checklist names daemon stop, leaked-tester kill, low-memory AVD RAM/Gradle heap sizing. (D207)
- AC-74. `SKILL.md` links the host/device hygiene checklist in `references/target-bridge.md`. (D207)
- AC-75. `The_Artifact_Method.md` Stage 6 requires a hosted-runner CI smoke before public release. (D208)
- AC-76. `SKILL.md` gates rules require the hosted-runner CI smoke at Stage 6. (D208)
- AC-77. `The_Artifact_Method.md` Stage 6 names deprecated runner setup actions as a CI drift trap. (D208)
- AC-78. `The_Artifact_Method.md` Stage 6 names generated ignore files hiding build wrappers as a CI drift trap. (D208)
- AC-79. `The_Artifact_Method.md` Stage 3 records emulator/driver substitution as an open loop, not Stage 3 complete. (D209)
- AC-80. `SKILL.md` gates rules state Stage 3 is not complete on a driver smoke alone. (D209)
- AC-81. `verify-spec-outputs.sh` fails a freeze when a `<spec-dir>/flows/*.json` selector label is absent from active spec text. (D210) (D223)
- AC-82. A flow step with `"_external": true` is exempt from the flow-label check. (D210) (D223)
- AC-83. A flow step with `"regex": true` is exempt from the flow-label check. (D210) (D223)
- AC-84. The flow-label check matches labels case-insensitively with collapsed whitespace against active spec text. (D223)
- AC-85. `verify-spec-outputs.sh` selftest covers flow-label match, retired-label failure, external opt-out, regex opt-out. (D210) (D223)
- AC-86. `docs/flow.md` documents the flow-label rule, `_external: true` opt-out, `regex: true` opt-out. (D210)
- AC-87. `scripts/uitap.py` exposes a `shell <command...>` verb. (D211)
- AC-88. `uitap.py flow` translates `{"cmd": "shell", "command": [...]}` into a shell step. (D211)
- AC-89. `uitap.py` rejects a shell command that is empty, non-list, or contains an empty string. (D211)
- AC-90. `uitap.py` maps a non-zero adb shell exit to driver exit 1. (D211)
- AC-91. `uitap.py` selftest covers shell parser, translation, validation, exit mapping. (D211)
- AC-92. `docs/flow.md` documents the shell flow step. (D211)
- AC-93. `docs/uitap.md` documents the shell verb. (D211)
- AC-94. `scripts/ac-runner.py` defines `FLOW_INDEX_REQUIRED` with keys `passed`, `failed`, `steps_total`, `steps`. (D212)
- AC-95. `ac-runner.py run` validates `index.json` with `FLOW_INDEX_REQUIRED`. (D212)
- AC-96. `ac-runner.py` selftest round-trips an emitted receipt through validation. (D212)
- AC-97. `ac-runner.py` selftest rejects a receipt missing a required key. (D212)
- AC-98. `The_Artifact_Method.md` §11 defines the per-phase metering record format with `not metered` as a first-class value. (D213) (D226)
- AC-99. `The_Artifact_Method.md` §11 forbids estimating unmetered usage. (D213) (D226)
- AC-100. `SKILL.md` gates rules state the metering convention with `not metered` first-class, never estimated. (D213) (D226)
- AC-101. `The_Artifact_Method.md` Stage 7 requires physical-device confirmation as a tracked screenshot or `adb` artifact. (D214)
- AC-102. `SKILL.md` gates rules require physical-device confirmation as a tracked artifact, never prose. (D214)
- AC-103. `The_Artifact_Method.md` §7 taxonomy lists all seven new failure classes. (D215) (D227)
- AC-104. `references/gate-matrix.json` maps the seven new classes to the exact gates in 3.90. (D215) (D227)
- AC-105. `gate-check.py` selftest asserts the exact seven class-to-gate mappings. (D215) (D227)
- AC-106. `The_Artifact_Method.md` §13 records parallel-lane field exercise while keeping the independent metered study open. (D216)
- AC-107. `The_Artifact_Method.md` §14 records the Locus Reader beta-run anchors. (D216)
- AC-108. `ROADMAP.md` Done records the Locus Reader beta runs. (D216)
- AC-109. `prompt_sync_check` enforces shipped-prose line caps: SKILL 280, Method 600, README 260, quickstart 70. (D217) (D231)
- AC-110. The full SWEEP stays green after the trim. (D217)
- AC-111. `verify-spec-outputs.sh` selftest covers a clean single-claim AC without warning. (D222)
- AC-112. `verify-spec-outputs.sh` selftest covers a frozen-trio PASS with a compound-AC warning. (D222)
- AC-113. `scope-check.py --preflight` passes a partition with an empty interfaces list. (D225)
- AC-114. `The_Artifact_Method.md` §13 keeps physical-device breadth open. (D216)
- AC-115. `The_Artifact_Method.md` §13 keeps metering open. (D216)
- AC-116. `ROADMAP.md` Now lists physical-device breadth as open. (D216)
- AC-117. `ROADMAP.md` Now lists metering as open. (D216)
- AC-118. `verify-spec-outputs.sh` selftest covers non-fatal exit 0 on a compound-AC warning. (D234)
- AC-119. `references/lanes.md` documents the Standard/Full risk tiers. (D236)
- AC-120. `references/lanes.md` lists the Full-tier promotion triggers. (D236)
- AC-121. `references/lanes.md` states that tiers keep the same evidence shape. (D236)
- AC-122. `references/lanes.md` defines presentation-token-only auto-classification criteria (color, spacing, typography, radii, contrast, no behavior/data lines). (D237) (D251)
- AC-123. `references/lanes.md` requires visual-token classification recorded in AGENTS.md or HANDOFF.md. (D237) (D251)
- AC-124. `references/scribe-protocol.md` sets the default cold-review loop to one cold pass followed by one verification loop. (D238) (D247)
- AC-125. `references/scribe-protocol.md` allows a third pass on blocker recurrence or a remaining major. (D238) (D247)
- AC-126. `references/scribe-protocol.md` requires clean machine pre-review before a cold pass. (D238) (D239)
- AC-127. `verify-spec-outputs.sh` supports `--strict-new-ac`. (D239)
- AC-128. `--strict-new-ac` fails a new or changed compound AC against `--baseline-spec`. (D239)
- AC-129. `--strict-new-ac` defaults to the git HEAD baseline. (D239)
- AC-130. `--strict-new-ac` suppresses inherited compound AC warnings after baseline match. (D239) (D281)
- AC-131. `verify-spec-outputs.sh` selftest covers strict baseline pass. (D239) (D248)
- AC-132. `uitap.py` exposes a `serve` JSON-lines verb. (D240)
- AC-133. `webtap.py` exposes a `serve` JSON-lines verb. (D240)
- AC-134. Both serve verbs answer one JSON object per line with exit/stdout/stderr fields. (D240)
- AC-135. Both drivers' selftests cover serve version response. (D240) (D249)
- AC-136. `ac-runner.py run` reuses one persistent serve process per driver run. (D241)
- AC-137. `ac-runner.py run` falls back to one-shot driver invocation on serve failure. (D241)
- AC-138. `ac-runner.py` selftest exercises the persistent serve path through the fake driver. (D241)
- AC-139. `references/target-bridge.md` documents both drivers' serve protocol. (D240)
- AC-140. `The_Artifact_Method.md` §11 documents `scripts/tam-time.py` log format with `{"gate", "elapsed_s", "exit"}`, no command arguments. (D250)
- AC-141. `SKILL.md` gates rules document `scripts/tam-time.py` per-gate timing capture. (D250)
- AC-142. `SKILL.md` briefs scope Standard audit lenses to two correctness lenses. (D243) (D251)
- AC-143. `SKILL.md` briefs run design lenses only when UI changed. (D243)
- AC-144. `The_Artifact_Method.md` Stages 4/5 state the risk-scoped swarm defaults. (D243)
- AC-145. A fourth or later cold-review pass requires a recorded Oracle extension reason. (D247)
- AC-146. `scripts/tam-time.py` selftest covers log line schema. (D250)
- AC-147. `ac-runner.py` selftest covers serve-failure fallback to one-shot for the same flow. (D249)
- AC-148. Serve requests are isolated like fresh invocations with separate evidence directories. (D249)
- AC-149. Serve stdout carries only JSON response lines. (D249)
- AC-150. Serve bad JSON returns exit 2. (D249)
- AC-151. `references/security-axis.md` states security triggers promote Standard to Full. (D251)
- AC-152. `references/lanes.md` contains the Standard/Full gate matrix. (D251)
- AC-153. Standard audit uses two correctness lenses. (D251)
- AC-154. Full audit uses two correctness lenses. (D251)
- AC-155. `The_Artifact_Method.md` Stages 4/5 describe the Standard/Full lens sets. (D251)
- AC-156. `references/target-bridge.md` defines serve per-request isolation. (D240) (D249)
- AC-157. `verify-spec-outputs.sh` help documents `--strict-new-ac`. (D248)
- AC-158. `references/scribe-protocol.md` names `verify-spec-outputs.sh --strict-new-ac` as a pre-review command. (D248)
- AC-159. `scripts/tam-time.py` logs gate id, elapsed seconds, exit code. (D250)
- AC-160. README command inventory lists `scripts/tam-time.py`. (D250)
- AC-161. `scripts/tam-time.py` propagates child exit code. (D250)
- AC-162. `references/lanes.md` requires uncertain visual-token promotion reasons recorded in AGENTS.md or HANDOFF.md. (D237) (D251)
- AC-163. `verify-spec-outputs.sh` selftest covers changed compound AC failure. (D248)
- AC-164. `verify-spec-outputs.sh` selftest covers new compound AC failure. (D248)
- AC-165. `verify-spec-outputs.sh` selftest covers missing-baseline failure. (D248)
- AC-166. Both drivers' selftests cover serve bad JSON response. (D249)
- AC-167. Both drivers' selftests cover serve repeated requests. (D249)
- AC-168. Both drivers' selftests cover serve EOF clean exit. (D249)
- AC-169. Both drivers' selftests cover serve per-request isolation. (D249)
- AC-170. `scripts/tam-time.py` selftest covers directory creation. (D250)
- AC-171. `scripts/tam-time.py` selftest covers argument redaction. (D250)
- AC-172. `scripts/tam-time.py` selftest covers CLI parsing rejections. (D250)
- AC-173. Serve diagnostics appear in the stderr field. (D249)
- AC-174. Serve loop stays alive after bad JSON. (D249)
- AC-175. `references/security-axis.md` states Full uses attacker/auditor lenses. (D251)
- AC-176. Standard design lenses run only when UI changed. (D251)
- AC-177. Full audit adds two security attacker/auditor lenses when triggered. (D251)
- AC-178. `references/target-bridge.md` defines serve JSON-only stdout. (D249)
- AC-179. `references/target-bridge.md` defines serve bad-JSON keep-alive. (D249)
- AC-180. `references/target-bridge.md` defines serve EOF shutdown. (D249)
- AC-181. `verify-spec-outputs.sh` help documents baseline resolution. (D248)
- AC-182. `verify-spec-outputs.sh` help documents fail-closed missing baseline. (D248)
- AC-183. `references/scribe-protocol.md` names `spec-diff.py` as a pre-review command. (D248)
- AC-184. `references/scribe-protocol.md` states fail-closed baseline behavior. (D248)
- AC-185. `scripts/tam-time.py` log omits command arguments. (D250)
- AC-186. `scripts/tam-time.py` propagates child stdout. (D250)
- AC-187. `scripts/tam-time.py` propagates child stderr. (D250)
- AC-188. `--strict-new-ac` treats whitespace-collapsed equivalent inherited AC as unchanged. (D248) (D253)
- AC-189. `--strict-new-ac` resolves custom `<spec-dir>/spec.md` baseline relative to repo root. (D248) (D253)
- AC-190. `verify-spec-outputs.sh` selftest covers inherited-compound warning suppression. (D248) (D253) (D281)
- AC-191. `verify-spec-outputs.sh` selftest covers custom spec-dir baseline. (D248) (D253)
- AC-192. `scripts/tam-time.py` rejects invalid gate id or missing `--` with exit 2. (D250) (D253)
- AC-193. Full design lenses run on any UI surface. (D251)
- AC-194. `webtap.py serve` reuses one Playwright browser per serve process, relaunching fresh after death. (D255) (D264) (D265)
- AC-195. `webtap.py serve` creates a fresh context/page per request with storage state reloaded. (D255)
- AC-196. `webtap.py serve` closes the pooled browser, Playwright at EOF. (D255)
- AC-197. `webtap.py` live smoke covers two sequential serve flows with no state leakage. (D255)
- AC-198. `uitap.py flow` accepts multiple flow file paths, preflighting all files, all steps before any execution. (D256) (D264) (D265)
- AC-199. Multi-file `uitap.py flow` runs in one process with one serial resolution. (D256)
- AC-200. Multi-file `uitap.py flow` gives each file a unique evidence directory, latest-flow pointing at the final completed file with file-tagged logs. (D256) (D264) (D265)
- AC-201. Multi-file `uitap.py flow` aborts on first non-zero flow with that exit code. (D256)
- AC-202. `uitap.py` selftest covers multi-file batch behavior, preflight-before-execution, evidence separation, latest-flow. (D256) (D264)
- AC-203. `ac-runner.py run` supports optional `--cache-dir DIR`, requires `--artifact FILE`, `--target-runtime STR` when caching. (D257) (D265)
- AC-204. Cache key includes spec SHA, mapping bytes hash, flow hash, driver name, driver file hash, driver opts, timeout, artifact hash, runtime identity, schema version. (D257) (D264) (D265)
- AC-205. Cache hit skips the driver only after validating cached result, evidence manifest hash over all evidence files, evidence index. (D257) (D264) (D265)
- AC-206. JSON run results mark cached true/false. (D257)
- AC-207. Stale, corrupt, or missing-evidence cache entries fall back to running the flow. (D257)
- AC-208. `ac-runner.py` selftest covers cache hit, stale invalidation, corrupt fallback. (D257)
- AC-209. `references/target-bridge.md` documents AVD snapshot save/load commands, warm reuse, snapshot hygiene, cache invalidation, fresh cold-start smoke. (D258) (D264) (D265)
- AC-210. `assets/AGENTS.template.md` documents Gradle/Flutter/Playwright caches, cache invalidation, secret exclusion, off-critical-path R8 caching. (D258) (D264) (D265)
- AC-211. `prompt_sync_check` pins the warm-environment cache guidance in docs. (D258)
- AC-212. `tam-time.py report` emits per-gate count/min/median/p95/max/pass_rate with median, nearest-rank p95, pass-rate formulas. (D259) (D264)
- AC-213. `tam-time.py report --json` uses schema `tam-time-report/1` fields tool/log/entries/skipped/gates. (D259) (D264)
- AC-214. `tam-time.py report` skips malformed lines with stderr warning count, zero valid lines exit 0 with empty gates. (D259) (D264)
- AC-215. `tam-time.py report` exits 2 on a missing or unreadable log. (D259) (D264)
- AC-216. `tam-time.py` selftest covers report formulas, JSON output, malformed skip, zero-valid-line, missing/unreadable log. (D259) (D264)
- AC-217. `references/scribe-protocol.md` defines the cold-review briefing pack fields. (D260)
- AC-218. `references/scribe-protocol.md` requires later passes to receive only the diff since the last pass. (D260)
- AC-219. The chat edition mirrors the cold-review briefing pack text. (D260)
- AC-220. SKILL.md, The_Artifact_Method.md mention preloaded review briefs. (D260)
- AC-221. `make_release.py` writes evidence zip fixed order, 1980-01-01 timestamps, 0o600 external_attr, compresslevel 9. (D261) (D264) (D265)
- AC-222. `make_release_check.py` verifies two evidence zip rebuilds are byte-identical. (D261)
- AC-223. Release acceptance run omits `--cache-dir` for a fresh uncached run. (D257) (D264) (D265)
- AC-224. `webtap.py` selftest covers browser-death recovery. (D255) (D264) (D265)
- AC-225. `assets/AGENTS.template.md` receipt line names `shot --receipt`. (D267)
- AC-226. `assets/AGENTS.template.md` includes `--strict-new-ac` pre-review. (D267)
- AC-227. `SKILL.md` Full triggers point to `references/lanes.md`. (D267)
- AC-228. `README.md` renames depth tiers "Pick your depth". (D267)
- AC-229. `references/lanes.md` uses uniform verification/disposition loop wording. (D267)
- AC-230. `references/scribe-protocol.md` heading is "Oracle review loop". (D267)
- AC-231. `SKILL.md` states HANDOFF read/hash/write rule. (D267)
- AC-232. `references/target-bridge.md` notes `.uitap/`/`.webtap/`/custom state/evidence paths are gitignored runtime, release bundles external. (D267) (D274) (D275) (D276)
- AC-233. `The_Artifact_Method.md` Stage 9 states push main before tag. (D267)
- AC-234. Method kit/ledger, README scripts row list `tam-time.py`. (D267)
- AC-235. README ac-runner row, target-bridge cache section mention ac-runner cache flags. (D267)
- AC-236. `references/whats-next.md` notes phase-gate rows are TAM-internal. (D267)
- AC-237. Method role header points to Terminology/§3. (D267)
- AC-238. Quickstart uses target-free wording, current tag link. (D267)
- AC-239. Dedupe keeps required operational fields in lanes/SKILL/Method/target-bridge/AGENTS with pinned prompt_sync phrases. (D267) (D274)
- AC-240. `tests/gate_parity_check.py` exists, subprocess-runs both spec gates. (D268)
- AC-241. Gate parity test asserts both reject dangling citations, missing em-dash source clause on ordinary entries, accept canonical waiver source, accept legacy brand/logo-spec em-dash clause. (D268) (D274) (D275) (D276) (D277) (D277)
- AC-242. `spec-diff.py` rejects ordinary decision entries lacking em-dash source clause. (D268) (D274) (D275) (D276) (D277) (D277)
- AC-243. `verify-spec-outputs.sh` rejects dangling D citations on any active line. (D268)
- AC-244. `tests/gate_parity_check.py` is in SWEEP/STEP_RESULT. (D268)
- AC-245. ac-runner serve timeout triggers one-shot fallback for same flow. (D269)
- AC-246. ac-runner results all include cached bool. (D269)
- AC-247. ac-runner rejects non-string serve stdout/stderr. (D269)
- AC-248. ac-runner index schema requires non-negative int counts (not bool), passed+failed<=steps_total, len(steps)==passed+failed. (D269) (D274) (D295)
- AC-249. ac-runner cache validates key match, absolute evidence path match, manifest hash. (D269) (D274)
- AC-250. ac-runner selftests cover timeout fallback, malformed envelope, negative/over-sum counts, key/evidence mismatch, tampered cache. (D269) (D274)
- AC-251. Drivers define FLOW_INDEX_KEYS equal to ac-runner FLOW_INDEX_REQUIRED via parity test. (D270)
- AC-252. Parity corpus asserts serve_response parity. (D270)
- AC-253. Parity corpus records webtap clear --into/--in acceptance, uitap exit-2 rejection, exact identical redact_argv arrays, target-bridge parity row. (D270) (D274) (D275) (D276)
- AC-254. tam-time rejects bool/non-finite/negative elapsed as skipped. (D270)
- AC-255. tam-time report escapes backslash→\\, pipe→\|, newline→space in markdown cells. (D270) (D274)
- AC-256. tam-time selftest failure exits 2. (D270)
- AC-257. make_release builds skill zip, SHA256SUMS from one tag tar with deterministic helper. (D271)
- AC-258. make_release_check verifies deterministic skill zip byte-identical rebuilds with tar file set, regular-file permission bits, symlink targets, `the-artifact-method/` prefix, fixed archive metadata. (D271) (D274) (D275) (D295)
- AC-259. make_release_check asserts RELEASE.md §2 `# step:` markers match SWEEP names in order. (D271) (D274)
- AC-260. RELEASE.md omits manual zip fallback. (D271)
- AC-261. prompt_sync_check verifies tracked source filenames in scripts/*.py, scripts/*.sh, references/*.md, references/*.json, tests/*.py, maintainer/*.py appear in STRUCTURE.md, scripts appear in README inventory. (D271) (D274) (D275)
- AC-262. `verify-spec-outputs.sh` warns when spec.md exceeds 102400 bytes or 300 ACs. (D279) (D286)
- AC-263. This repo's spec.md records the D291 archive pass: 299 ACs, no active AC-count waiver. (D279) (D291)
- AC-264. §6 lists the recent D288+ window with a decisions.md pointer. (D279) (D291)
- AC-265. Spec title is `# The Artifact Method — Normative Specification`. (D280)
- AC-266. Compound lint suppresses unchanged inherited AC warnings, warns/fails new or changed ones. (D281)
- AC-267. This repo's spec produces zero compound-AC warnings. (D281)
- AC-268. `tam-time.py` accepts `--tokens N --requests N` (validated non-negative ints, bad exits 2), logs supplied keys only. (D282)
- AC-269. `tam-time.py report` aggregates tokens_total, requests_total, metered_entries per 3.115. (D282)
- AC-270. Omitted token/request values remain unmetered/not metered. (D282)
- AC-271. `tam-time.py` selftest covers token/request fields, aggregation. (D282)
- AC-272. `references/context-fitting.md` states min(220k token, 50% window) bound as process violation. (D283) (D287)
- AC-273. `SKILL.md` states min(220k token, 50% window) reset bound. (D283) (D287)
- AC-274. `assets/AGENTS.template.md` states min(220k token, 50% window) reset bound. (D283) (D287)
- AC-275. `assets/HANDOFF.template.md` includes context estimate, reset marker fields. (D283)
- AC-276. `prompt_sync_check` pins min(220k token, 50% window) rule. (D283) (D287)
- AC-277. `The_Artifact_Method.md` §13, `ROADMAP.md` record no third-party run, unrun parallel pilot, zero stars, no revenue as open loops. (D284)

- AC-278. `assets/BETA-REPORT.template.md` carries the eight metadata fields with the seven report section headings. (D289)
- AC-279. `SKILL.md` briefs give the optional beta report brief `write a beta report on your TAM experience` with the script path. (D289)
- AC-280. `references/whats-next.md` documents the optional post-release beta report outside the 15-row checkpoint table. (D289)
- AC-281. `The_Artifact_Method.md` Stage 9 states the beta report is optional after release, never a gate. (D289)
- AC-282. `assets/AGENTS.template.md` points harnesses to the optional beta report template with script path. (D289)
- AC-283. `README.md` command inventory lists `scripts/beta-report.py` with `new`, `check`, `selftest`. (D289)
- AC-284. `scripts/beta-report.py new REPORT [--from-handoff FILE] [--date YYYY-MM-DD] [--force]` writes the template with SKILL version, HANDOFF metadata, created parent dirs, refuses overwrite without `--force`. (D290)
- AC-285. `scripts/beta-report.py check REPORT` validates metadata, headings, placeholder-free content, metering values (`not metered` or non-negative integer), secrets-free content via obvious-pattern rejection. (D290) (D294) (D295)
- AC-286. `beta-report.py check` exits 1 listing failures on an invalid report, exits 2 on usage or unreadable files. (D290)
- AC-287. `scripts/beta-report.py selftest` covers prefill, overwrite refusal, valid report pass, invalid metadata/metering/section/secret failures, exit codes. (D290) (D295)
- AC-288. `tests/prompt_sync_check.py` pins the beta-report template/script/brief/optional non-gate statements across shipped docs. (D290)
- AC-289. `SWEEP`, `RELEASE.md` markers, `make_release.py` ATTESTED_FILES include the beta-report script, template, selftest. (D290)
- AC-290. `spec.md` is <=102400 bytes with <=300 ACs without an AC-count waiver. (D291)
- AC-291. `spec/archive/` holds historical-acs-v0.15.0.md (pruned ACs, original ids) with historical-rules-v0.16.md (pruned rule texts). (D291)
- AC-292. `verify-spec-outputs.sh --strict-new-ac` treats an identical whitespace-collapsed AC body under a new id as inherited, with selftest coverage. (D291)
- AC-293. `CHANGELOG.md` carries a 0.16.0 entry. (D293)
- AC-294. Every live version stamp reads 0.16.0 after bump in lockstep. (D293)
- AC-295. `spec/review-findings.md` records revision-24 dispositions. (D292)
- AC-296. Revision 24 is FROZEN with 0 OPEN. (D292)
- AC-297. Both spec gates PASS on `spec/`. (D292)
- AC-298. `HANDOFF.md` records the v0.15.0 baseline pin with receipt path. (D288)
- AC-299. `spec.md` records the v0.16.0 concern-area table with 8 applicable groups, 2 N/A reasons. (D292)

## 8. Performance Targets

- PT-1. SKILL.md MUST stay at or below 280 lines. (D3)
- PT-2. No new runtime dependency MAY be added. (D3)
- PT-3. Phase 0 MUST be net-negative in LOC. (D35)
- PT-4. The no-prompt answer stays around 10 lines and under 150 words, and the 'What's next?' section offers one primary step plus at most two alternatives. (D93) (D94)
- PT-5. Hygiene checks are stdlib-only, add no new runtime dependency or build step, and keep the full `SWEEP` green. (D145) (D154)
- PT-6. Trimmed shipped prose stays pointer-length and SKILL.md stays at or below 280 lines. (D217)

## 9. Design Conventions

- DC-1. Every new reference file carries a SKILL.md stub. (D3)
- DC-2. One public version line; no method, skill, or driver triple. (D4)
- DC-3. Audit findings and receipts keep the gate-check shape (id, class, author, gate, evidence, decision). (D35)
- DC-4. Prose is markdown-first: assemble the chat edition by hand, not with a generator framework. (D14)
- DC-5. The '## What's next?' section uses the full field set (checkpoint, next step, alternatives, exact brief, gate or receipt, command, decision citation) in terse imperative; the three core fields are next step, exact brief and gate or receipt. (D92) (D95) (D96) (D119)
- DC-6. The 'Spotless pass' inventory uses finding → decision → receipt rows, and unified Oracle guides use second-person imperative voice. (D147) (D158) (D178)
- DC-7. Shipped prose stays pointer-length where a single home exists; trimmed docs keep every pinned contract. (D217)

## 10. Open Questions

None (D8) (D13) (D32) (D33) (D58) (D138) (D140) (D181) (D197) (D219) (D232) (D233) (D234) (D245) (D252) (D253) (D263) (D264) (D265) (D273) (D274) (D275) (D285) (D292) (D294) (D295)
