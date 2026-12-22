# The Artifact Method v0.8.0 Upgrade — Normative Specification

| Artifact | The Artifact Method skill: one pipeline, explicit lanes, scoped upgrades |
|---|---|
| Date | 2026-12-22 |
| Status | FROZEN (revision 11) |
| Decisions | 72 (D1 to D72), 0 OPEN |
| Completeness at draft | brownfield amendment (meter not applicable) |
| Skill version | 0.8.1 |
| Author | jjjardev |

## 0. How to Read This Spec

Written for the AI Builder that implements this amendment and for the Oracle who freezes it.

- Status FROZEN means this spec is the single source of truth for the upgrade; implementation MUST conform or raise a spec query citing a decision number. (D2)
- Lines beginning `NOTE:` are Oracle review annotations; the Scribe enumerates every NOTE and revises. (D48)
- OPEN markers are unresolved; do not implement affected areas while OPEN items exist unless the Oracle records a waiver. (D48)
- MUST, SHOULD, and MAY follow RFC 2119. (D48)
- This is a brownfield-extension amendment seeded from the 2026-12-22 work order: the work order is tasking, not the contract, and no interview history is fabricated. (D1)
- The Skill version stamp records the version current at this amendment. (D56)

## 1. Goals and Non-Goals

### 1.1 Goals

- G-1. Ship v0.8.0 with one public version line, no hand-quoted selftest counts, a total sync check, a curated install zip, and maintainer scripts split out. (D4) (D5) (D6) (D7) (D9)
- G-2. Make the gate-to-failure-class matrix machine-readable data while the human reference keeps explaining it. (D12)
- G-3. State one pipeline with explicit lanes and give each lane its entry, pre-freeze abstract, cold review, and handoff. (D15) (D16) (D18) (D19)
- G-4. Offer an opt-in parallel build lane with mechanical scope receipts and a partition gate, with single-agent remaining the default. (D21) (D23) (D28)
- G-5. Keep SKILL.md at or below 280 lines with depth in references/. (D3) (D57)

### 1.2 Non-Goals

- NG-1. Nothing on the CUT list is built, scaffolded, or prepared for. (D34)
- NG-2. No new runtime dependency and no build step for prose. (D3)
- NG-3. No scope growth in fix rounds and no push without the Oracle. (D3) (D36)
- NG-4. No full interview for brownfield fixes and no forcing legacy single-file specs into the trio. (D1) (D15)

## 2. Data Model

- Decision log: append-only bullet entries `- D<nn> [STATUS] text — source: …`, numbers immutable. (D2)
- Open questions: `OQ-<n> [area] question — why it blocks`, mirrored by spec §10 and by OPEN decisions; the file stays a bare header when nothing is open. (D2) (D58) (D69)
- Gate matrix data: references/gate-matrix.json with `classes[<class>] = [gates]` and a sibling `non_gates[<class>] = [actors]`. (D12) (D50)
- Partition table: one row per subagent (id, module, write scope, interfaces, baseline ref) published as an artifact. (D23)
- Scope-check receipt: JSON carrying lane, diff ref, files checked, violations, and verdict. (D23)
- Handoff: HANDOFF.md with lane, stage and gate status, contract ref and SHA-256, open items, next brief, environment facts, and open loops. (D18)
- Version stamps: one number, the same in SKILL.md frontmatter, the Method header, and both driver VERSION constants. (D4) (D61)
- Install zip: the curated subset of the tag archive defined by D7 and D8. (D7) (D8)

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
3.18. Before every freeze, the Scribe MUST show a chat-only non-normative abstract shaped per lane and log "abstract shown, Oracle confirmed" (waived for revisions 3-8 under the Oracle's delegations, recorded not fabricated). (D16) (D52) (D68) (D70)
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

## 5. Architecture

- SKILL.md is the router with stubs; references/ holds lanes, context-fitting, parallel-build, and the gate matrix data; scripts/ holds runtime tools; maintainer/ holds version, release, and demo tooling; spec/ holds this contract. (D3) (D9) (D12) (D15) (D31)
- Every new reference file gets a SKILL.md stub so progressive disclosure holds. (D3)
- The install zip is a curated projection of the tag archive, built by make_release's exclusions. (D7)
- The parallel lane composes proposer subagents under one serial harness-integrator; it adds no mode or CLI. (D21) (D31)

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
- AC-23. The comment rule appears in the AGENTS template and the design-swarm brief. (D17)
- AC-24. The HANDOFF template carries its fields and the AGENTS template requires reading it and verifying the hash. (D18)
- AC-25. The cold review loop is in the protocol with the fixed finding shape. (D19)
- AC-26. The two Context-Fitted rules are in references/context-fitting.md with attribution and in the law text. (D20)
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

## 8. Performance Targets

- PT-1. SKILL.md MUST stay at or below 280 lines. (D3)
- PT-2. No new runtime dependency MAY be added. (D3)
- PT-3. Phase 0 MUST be net-negative in LOC. (D35)

## 9. Design Conventions

- DC-1. Every new reference file carries a SKILL.md stub. (D3)
- DC-2. One public version line; no method, skill, or driver triple. (D4)
- DC-3. Audit findings and receipts keep the gate-check shape (id, class, author, gate, evidence, decision). (D35)
- DC-4. Prose is markdown-first: assemble the chat edition by hand, not with a generator framework. (D14)

## 10. Open Questions

None; all questions were resolved before freeze by D8, D13, D32, and D33. (D58)