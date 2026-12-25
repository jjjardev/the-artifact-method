# Cold review findings (TAM spec)

> Round 1 was a cold single pass on revision 4; rounds 2-3 reused the same reviewer session (D39), and revisions 7-9 were waived for review under D68/D70. The swarm-audit findings (five lenses, 2026-12-23) are summarized in the discovery ledger and the decision log; their full tables are in the session record.

One read-only cold-context pass, 2026-12-22. Shape:
`id | severity | where | finding | why it matters | suggested resolution`.
Disposition is the last column (`D<n>` = addressed by that decision).

| id | sev | where | finding | disposition |
|---|---|---|---|---|
| B1 | blocker | spec.md 3.43; D41 | FROZEN rev 4 but no findings file exists and the freeze references none, though 3.43/D41 require both. | addressed (D53; this file) |
| M1 | major | 3.21, AC-19; D19 vs D38 | D19 says one pass, D38 says a loop; D38 never cites D19; 3.21/AC-19 still say "one" and "same cold reviewer". | addressed (D49) |
| M2 | major | §2; 3.11 | gate-matrix.json described as `classes = {gates, non_gates}` but the shipped file is `classes = [gates]` + sibling `non_gates`. | addressed (D50) |
| M3 | major | 3.36, AC-14, PT-3 | Phase 0 net-negative not reproducible: the commit is positive with spec/, -27 without it, not the recorded -24. | addressed (D51) |
| M4 | major | 3.18; D16 | No "abstract shown, Oracle confirmed" row for any freeze. | addressed (D52: delegation waiver recorded) |
| m1 | minor | 3.40, AC-19, 3.41 | "same cold reviewer" wording contradicts D39. | addressed (D49) |
| m2 | minor | 3.2; D5 | "No prose document" is broader than D5 and already false (CHANGELOG counts). | addressed (D54) |
| m3 | minor | 3.8; D9 | "no document" is broader than D9; CHANGELOG history keeps old paths. | addressed (D54) |
| m4 | minor | AC-11 | One AC bundles D16-D20; the exact AGENTS lines are not enumerated. | deferred (D60) |
| m5 | minor | 3.21 | "fixed finding shape" is undefined in the contract. | addressed (D55) |
| m6 | minor | spec.md:9; D37 | Trio stamps 0.8.0 while the repo is at 0.8.1. | addressed (D56) |
| m7 | minor | 3.5, AC-4 | Zip lists are not exhaustive of what make_release excludes. | addressed (D57) |
| m8 | minor | AC-18 | The pilot open loop names no durable artifact. | addressed (D57) |
| m9 | minor | 3.45 | No check can detect a foreign D number that collides with a local one. | deferred (D60) |
| N1 | nit | §10; open-questions.md | §10 said four questions resolved, the file is a bare header. | addressed (D58) |
| N2 | nit | §0 | NOTE/OPEN/RFC conventions attributed to D2/D3, which do not state them. | addressed (D48) |
| N3 | nit | D8 vs D7 | D8 adds SECURITY.md but does not cite D7. | addressed (D59) |
| N4 | nit | G-5, PT-1, AC-16 | "near 280" vs "at or below 280". | addressed (D57) |
| N5 | nit | AC-17 | The invalid-manifest case is only tested through the schema seam. | addressed (D57: wording) |
| N6 | nit | 3.20; HANDOFF.md | The handoff hash is stale and unchecked. | deferred check (D60); hash refreshed at the gate |

## 2026-12-25: "What's next?" increment (cold pass on revision 12 → revision 13)

Cold read-only first pass in a fresh `explore` session (`ses_d52d94cefffeTOH8EUw7yhbrSw`), reviewing the increment contract (§3.7, §4, AC-27..AC-35) and the baseline regression plan. Shape: `id | severity | where | finding | why it matters | suggested resolution`. All 15 findings were accepted; D111–D125 revise revision 13, and the same reviewer session re-dispositions them below.

| id | severity | where (rev 12) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| F1 | blocker | spec.md:9, §3.4, §3.60, AC-33; decisions.md:5 | Contract headers read 0.9.0 while §3.60/AC-33 require every live stamp at 0.10.0; prompt_sync_check does not check them. | Breaks AC-33 and §3.60 directly. | Stamp both headers to 0.10.0 and pin both in prompt_sync_check. | addressed (D111) |
| F2 | major | §0, AC-1; D73; HANDOFF.md:6 | Baseline regression plan has no normative rule or AC; HANDOFF says 23-step sweep but v0.9.0 SWEEP has 27 steps. | Increment can pass new ACs without running the pinned baseline. | Add normative gate + AC with receipt; drop brittle step count. | addressed (D112; 3.62, AC-36) |
| F3 | major | §3.58 vs §5, AC-28; D107 | §3.58 puts the README line in SKILL.md, D107/AC-28 put it in README.md. | Contradicts D107 and AC-28. | Reword §3.58 to separate SKILL stub link from README line. | addressed (D113) |
| F4 | major | §3.59, AC-28; D99 | Only the README pointer is pinned; chat edition and AGENTS.template pointers lack checks. | Two sync-checked pointers can drift undetected. | Pin all three pointers in prompt_sync_check. | addressed (D114) |
| F5 | major | §3.52, §3.58, AC-27, AC-29; D78, D103 | Phase gates not enumerated; no canonical checkpoint ID set or exact column headers. | Full coverage is untestable. | Define canonical 15 IDs and exact column headers; assert both in the test. | addressed (D115) |
| F6 | major | §4, §3.7, AC-32; traceability | Five §4 rows have no §3.7 counterpart and no precedence when conditions combine. | AC-32 rests on a table outside normative behavior. | Make §4 rows normative, bind to §3.52-3.54, define precedence. | addressed (D116; 3.61) |
| F7 | major | §3.56, §4; D88, D109 | No-context and undetermined-stage branches overlap with no precedence; no §4 row for D88. | Conflicting outputs on a clean context-less invocation. | Make branches mutually exclusive; add D88 row. | addressed (D117) |
| F8 | major | §3.59, AC-30..AC-34; D71, SWEEP | Prose-only rules have no verification path and no `(manual)` marker; new test not in SWEEP. | Prose-only ACs presented as mechanically verified. | Mark prose rules `(manual)`; name mechanical tests and add to SWEEP. | addressed (D118) |
| F9 | major | §2, §3.52, §3.58, AC-34, PT-4, DC-5; D92, D93 | Six-column decision table has no alternatives column required of every emitted block. | Mapping cannot carry the alternatives. | Add alternatives column (allowed blank) and align DC-5 with full field set. | addressed (D119) |
| F10 | minor | AC-31 vs §3.54; D106 | Three different triggers for exact mechanical commands. | Weakens a MUST rule in AC-31. | Align to one trigger. | addressed (D120) |
| F11 | minor | AC-27..AC-33 vs §3.53..§3.59 | D74, D76, D77, D80, D90, D98, D104 cited normatively but in no AC. | Seven increment decisions have no explicit AC coverage. | Add citations to the corresponding ACs. | addressed (D121) |
| F12 | minor | §3.52, AC-34; D79 | "distinct" section could be read as unique prose per checkpoint. | Untestable interpretation. | Use "distinct labelled section". | addressed (D122) |
| F13 | minor | D95, D96; §3.52, AC-34, DC-5 | "(preference)" recorded while heading and tone are MUST. | Register and contract disagree on optionality. | Clarify without rewriting immutable entries. | addressed (D123) |
| F14 | minor | §4; D83, D84 | D84 row lacks a decision citation and is vacuous for a clean REVIEW spec. | Violates universal citation rule. | Cite D84/D83/D92 and add clean-REVIEW branch. | addressed (D124) |
| F15 | nit | §7 | AC-23..AC-26 sit between AC-11 and AC-12, so §7 is non-monotonic. | Readers and range checks may mistake ordering for a gap. | Reorder §7 numerically 1..36. | addressed (D125) |

### Pass 2 (same reviewer session, revision 13)
All 15 rev-12 findings: **addressed** (F1-F15; evidence in the session record). Six new findings on revision 13 → D127-D132 (revision 14):

| id | severity | where (rev 13) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| NEW-1 | blocker | §3.61, §3.56, §3.57, §4, AC-30, AC-32 | Precedence omits D88 and D105; D84-first shadows mid-interview branch. | Breaks AC-30 and AC-32. | Add D105 and D88 to ordered precedence. | addressed (D127) |
| NEW-2 | major | §4, §3.61, AC-32 | Clean-DRAFT status has no row; falls through to checkpoint row despite Freeze Law. | One of four status combinations unspecified. | Add clean-DRAFT freeze-before-build row. | addressed (D128) |
| NEW-3 | major | §3.52, AC-34 vs DC-5, §2, D119 | Emitted block field list omits `checkpoint`. | Implementation passing AC-34 can fail DC-5. | Add `checkpoint` to §3.52 and AC-34. | addressed (D129) |
| NEW-4 | minor | §2, §3.60, AC-33, §3.59 | "Live version stamp" set not enumerated in §2. | AC-33 cannot be verified against an undefined set. | Enumerate the prompt_sync_check stamp set. | addressed (D130) |
| NEW-5 | minor | §2, §3.59, AC-27 | `alternatives` sole blank exemption not explicit in test/AC. | Test must infer the exemption. | State sole exemption in all three. | addressed (D131) |
| NEW-6 | nit | §6, D125, D126 | D125 index line folds D126's 1..36 correction into D125. | Misattributes the correction. | Attribute 1..35 to D125 and 1..36 to D126. | addressed (D132) |

### Pass 3 (same reviewer session, revision 14)
All 6 rev-13 findings (NEW-1..NEW-6): **addressed**. One new major → D127-D132 (revision 14):

| id | severity | where (rev 14) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| NEW-7 | major | §3.61, §4 line 159, §3.56, §3.57, AC-30, AC-32; D127 | "D85 warning is always appended" conflicts with D88 (no context) and D105 (mid-interview), where no frozen spec exists. | Contradicts §3.56/§3.57/D127/AC-30. | Append D85 only when a frozen spec exists in read scope. | addressed (D133) |

### Pass 4 (Oracle-extended verification, same reviewer session, revision 15)
NEW-7: **addressed** (D133; §3.61, §4 D85 row, AC-32). **NO NEW FINDINGS.** D38 loop closed with no blocker or major remaining (D134).

## 2026-12-25/26: "Spotless pass" refactor (cold pass on revision 16 → revision 17)

Cold read-only first pass in a fresh `explore` session (`ses_d52167655ffeZNwyvipnlokzhJ`), reviewing the brownfield-fix amendment (§3.8, §4, AC-37..AC-50) and the v0.10.0 baseline regression plan. Shape: `id | severity | where | finding | why it matters | suggested resolution`. All 17 findings accepted; D182-D198 revise revision 17, and the same reviewer session re-dispositions them below.

| id | severity | where (rev 16) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| CR-01 | blocker | spec.md:9, decisions.md:5, §3.64, AC-37, AC-48 | Contract headers pre-stamped 0.10.1 while other live stamps stay 0.10.0, breaking prompt_sync_check and v0.10.0 baseline | Breaks AC-37 and lockstep rule | Keep 0.10.0 through freeze, bump all in Stage 6 | addressed (D182) |
| CR-02 | blocker | §3.63 vs §7 | Stale `1..36` AC cap while §7 runs to 50 | Breaks 3.63 | Correct cap to current final AC | addressed (D183) |
| CR-03 | blocker | acceptance-flows.json, §3.63, AC-37..AC-50 | 14 new ACs unmapped; ac-runner coverage red | Breaks 3.63 and final SWEEP | Add manual mapping rows | addressed (D184) |
| CR-04 | blocker | §3.69 vs AC-39, AC-47, D169, D143 | Uniform `--selftest` dispatch applied to all single files, including non-selftest scripts | Would change non-selftest CLI | Scope to selftest-capable scripts | addressed (D185) |
| CR-05 | blocker | §3.70 vs §3.66, AC-39 | `TAM_REFERENCE` named as legacy shim though it is a live documented env var | Removing it is behavior change | Drop example, keep `_R7Session` | addressed (D186) |
| CR-06 | major | §3.64, §3.67, §3.68, §3.76, §3.77 | Process-only rules missing `(manual)` markers | Breaks 3.51/D71 and AC-22 honesty | Add `(manual)` | addressed (D187) |
| CR-07 | major | §3.71, AC-43, D170 | "mechanical ban on narration" untestable | Untestable rule in spotless gate | Define mechanical proxy; voice `(manual)` | addressed (D188) |
| CR-08 | major | AC-42, §3.70 | Duplication reduction has no threshold | A no-op passes AC-42 | Zero AST-identical duplicate helper bodies + dispositions | addressed (D189) |
| CR-09 | major | §3.61, §4 | New refactor-failure rows conflated with advisory precedence | Undefined multi-condition precedence | Split §4 advisory vs refactor-failure tables | addressed (D190) |
| CR-10 | major | §4 vs §3.69-3.76 | Missing failure rows for most mechanical hygiene gates | Implementers lack failure behavior | Add complete refactor-failure rows | addressed (D191) |
| CR-11 | major | §3.73, D3, D162, D179 | docs/STRUCTURE.md conflicts with D3 references-only depth and D179 fixed paths | Progressive-disclosure invariant ambiguous | Carve out single path with SKILL stub | addressed (D192) |
| CR-12 | major | §3.68, §3.76, AC-49 | "stop at each phase gate" has no enumerated phases | Untestable process gate | Enumerate three acceptance stops, no D35 phase gates | addressed (D193) |
| CR-13 | major | HANDOFF.md, AGENTS.md, §3.16 | Lane still brownfield-extension, contract hash stale | Breaks 3.16/D18 | Flip lane and refresh hash at freeze | addressed (D194; hash at freeze) |
| CR-14 | minor | §3.66, §4, D175 | Divergent behavior-preservation failure paths | Ambiguity at fail-closed point | One stop/revert/record path | addressed (D195) |
| CR-15 | minor | §3.74, AC-45, D164 | "live docs" scope ambiguous vs shipped-only check | Different pass/fail outcomes | Scope to shipped .md, tag-pinned URLs, anchors, command pin in prompt_sync_check | addressed (D196) |
| CR-16 | minor | §10 | Off-by-one question count | Factual error | Correct to 41 questions + setup/abstract | addressed (D197) |
| CR-17 | nit | AC-37 | Missing D181/D38 citations | Incomplete attribution | Add citations | addressed (D198) |

### Pass 2 (same reviewer session, revision 17)
14 findings **addressed**; CR-10, CR-13, CR-14 **partially** (CR-13's HANDOFF hash refresh deferred to freeze per D194). Three new minors on revision 17 → D199 (revision 18):

| id | severity | where (rev 17) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| NF-01 | minor | §4.1 row 206 vs D191, §3.69, AC-38 | Dead imports omitted from row 206; bare-assert remedy mis-scoped | AC-38 dead-import gate has no failure behavior | Add dead imports and separate remedies | addressed (D199) |
| NF-02 | minor | §4.1, D190 | Rows 5-10 lack priority; D160 appears twice | Multi-condition refactor failures nondeterministic | Evaluate rows top-to-bottom; distinguish D160 conditions | addressed (D199) |
| NF-03 | minor | §0, AC-37, D182 vs §3.68, AC-49 | 0.10.1 bump tied to unnumbered Stage 6 | No trigger within refactor acceptance stops | Tie bump to final AC-50 acceptance gate | addressed (D199) |

### Pass 3 (same reviewer session, revision 18)
CR-10, CR-14, NF-01, NF-02, NF-03: **addressed** (D199). **NO NEW FINDINGS.** D38 loop closed with no blocker or major remaining (D200).
| N7 | nit | AC-1, 3.44 | AC-1 requires only the verifier, not both tools. | addressed (D57) |

Totals: 1 blocker, 4 majors, 9 minors, 7 nits. Adjudication: 17 addressed, 3 deferred with reasons (D60), 1 blocker closed by this file (D53).

Round 2 (dispositions on revision 5) is requested from the same reviewer session.

## Round 2 (revision 5) - dispositions

| id | disposition | note |
|---|---|---|
| B1 | addressed | This file exists and 3.43 names it (D53). |
| M1 | addressed | D49 supersedes D19; 3.40/AC-19 say "reviewer session". |
| M2 | addressed | D50; §2 corrected. |
| M3 | partially → addressed | D62: the stated command yields -23 (spec/ excluded), -27 with brand/logo-spec too; the receipt records -23. |
| M4 | partially → addressed | D52/D63: the abstract and cold-review waivers for revisions 3-4 are recorded under the Oracle's delegation. |
| m1 | addressed | D49. |
| m2, m3 | addressed | D54; AC-2/AC-5 scoped by D64. |
| m4 | deferred | Reason: the abstract and cold review are protocol rules covered by the chat edition's verbatim-block equality check; the AGENTS lines (Lane, comment, handoff, context fitting) are checked by review, not mechanically. The AC-11 split is low value (Z-02 corrected this reason). |
| m5, m6, N2, N3, N4, N5, N7 | addressed | D48, D55, D56, D57, D59. |
| m7 | addressed | D57 (AC-4 uses EXCLUDES). |
| m8 | addressed | D57 (AC-18 cites the Pilot section). |
| m9 | deferred | Reason: no registry distinguishes a foreign decision number from a local one when they collide; the prose-only rule (D43) is the enforceable part. |
| N1 | partially → addressed | D58; the §10 text was reworded to avoid OQ tokens (the verifier's sync rule). |
| N6 | deferred | Reason: HANDOFF.md is a session artifact excluded from the zip; a hard hash gate would fail after every spec edit. The hash is refreshed at gates. |

## Round 3 (revision 6)

Y-01 addressed (D61: rules use the shared stamp, not a literal; frozen target trios vs this repo's contract distinguished). Y-02 addressed (D62). Y-03/Y-04 addressed (D64). Y-05 addressed (D63). Y-06 addressed: the status stayed REVIEW through this round and freezes only when it closes clean.

## Round 3 (revision 6) - final

0 blockers, 0 majors, 2 minors (Z-01, Z-02), 0 nits: converged.

- Z-01 deferred: D4's literal version and D51's number are historical append-only entries; the normative rules (3.1, 3.36) already carry the shared-stamp rule and -23, so implementing from the contract is correct. Appending corrections would itself add entries needing citations and reopen the loop.
- Z-02 addressed: the m4 deferral reason above was corrected.

Freeze: revision 6, closed at the loop cap under the Oracle's 2026-12-22 delegation ("do the best decision"), with both minors recorded.

Post-freeze: Z-01 addressed by D65 (revision 7); Z-02 was already corrected above.
