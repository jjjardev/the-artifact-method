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

## 2026-12-27: Beta-feedback trim amendment (cold pass on revision 19 → revision 19 revised)

Reviewer: fresh read-only cold session (no conversation history). Scope: the
amendment contract in `spec/spec.md` revision 19 and appended decisions
D201-D232, including accepted-flow mapping.

### Pass 1 findings

| id | severity | where (rev 19) | finding | why it matters | suggested resolution |
|---|---|---|---|---|---|
| B1 | blocker | 3.93, §2, header; D218 | Contract headers pre-stamped 0.11.0 while other live stamps stayed 0.10.1 until bump | Breaks AC-2 and the one-version rule at the baseline pin | Align all live stamps or keep baseline through freeze |
| B2 | blocker | AC-33, AC-48, AC-66, 3.60, 3.93; D218 | AC-66/3.93 require 0.11.0 while old AC-33/AC-48 still require 0.10.0/0.10.1 | Mutually unsatisfiable version ACs | Mark earlier version ACs historical or qualify them |
| B3 | blocker | header, §0, AC-67; D219 | Revision 19 stamped FROZEN with no revision-19 record in review-findings.md while pass 1 found blockers/majors | Freeze claim lacks a review record | Append findings/dispositions, close D38 loop, then freeze |
| M1 | major | 3.66, AC-39; D211/D206/D218 | New shell verb, --preflight flag, verifier rules conflict with AC-39/3.66 strict behavior preservation | Also adds a supersedes clause while the increment declares new behavior | Scope 3.66/AC-39 to the completed spotless pass |
| M2 | major | AC-51..AC-67, 3.78 | New ACs bundle multiple claims with conjunctions/semicolons | Contradicts the increment's own single-claim rule | Split AC-51..AC-119 into one claim each, warning-clean |
| M3 | major | G-10, 3.92, AC-65, PT-6, DC-7 | Trim rules are unmeasurable; zero trimming would pass | Goal G-10 unverifiable | Define measurable line caps and enforce in prompt_sync_check |
| M4 | major | D201, §0, AC-67 | Baseline pin has no normative rule, commands, receipt path or timing | Baseline can be omitted while passing | Add 3.95 rule, AC-118, HANDOFF receipt path |
| M5 | major | 3.88, AC-61; D213 | Metering rule names no artifact/format/hook semantics | Behavioral rule untestable | Define build-time log entry shape and align SKILL/Method/ACs |
| M6 | major | 3.90, AC-63; D215 | Seven new classes have no gate mapping specified | Any gate list passes | Enumerate exact class-to-gate mapping; assert in gate-check selftest |
| M7 | major | 3.80, AC-53; D205 | Visual-token AC "fewer ACs"/"contrast math" has no threshold or retained-gate statement | Unjudgeable and could waive freeze/abstract | Set WCAG 2.1 AA thresholds, token-table-bound ACs, retained gates |
| m1 | minor | §2, 3.79, AC-52; D204 | Supersedes grammar position/separator unspecified | Gate parsers can disagree | Exact `; supersedes:` after source clause; shared parser rule |
| m2 | minor | 3.78, AC-51; D203 | Compound detector lacked word-boundary/inline-code rules | False warnings on words and code spans | Strip inline code; define word-boundary tokens/non-fatal warning |
| m3 | minor | 3.85, AC-58; D210 | Flow-label matching/regex semantics undefined; AC path narrows spec dir | Freeze check can reject valid specs unpredictably | Define normalized match and both opt-outs; use `<spec-dir>` |
| m4 | minor | 3.81, 3.86, 3.87; AC-54/59/60 | ACs omit flag detail, shell edge cases, constant name/keys, symbol detection | Testability gaps | Add exact arguments, constant name/keys, edge cases |
| m5 | minor | 3.83, 3.84, 3.89; AC-56/57/62; mapping | Rules name no exact files; trap wording drifts from D208 | Contract/AC/mapping disagree | Name exact docs/sections; align wording and reasons |
| m6 | minor | §2; D201-D219 | Beta increment has no concern-area table record | Completeness claim unsupported | Add D228 concern-area table with N/A reasons |
| m7 | minor | 3.80, 3.83, 3.84, 3.88, 3.89, 3.91; D71 | Process/prose-only rules lack `(manual)` markers | Traceability misclassifies inspection rules | Mark process/prose rules `(manual)` |
| m8 | minor | acceptance-flows.json AC-51/58/60/67 | Mapping reasons omit cases or claim missing review record | Receipts misstate coverage | Regenerate mapping reasons from final AC text |
| n1 | nit | §0, §6 D201 | Scope sentence omits beta trim; index label says beta-fix | Stale scope/lane wording | Update scope sentence and lane label |
| n2 | nit | §5 bullet | Architecture says all three checks live in both tools | Misstates tool ownership | Split AC/flow checks vs supersedes validation |

### Dispositions (revision 19 revised, decisions D220-D232)

All findings adjudicated as accepted and addressed: B1/B2/M1 (D220; all live
stamps at 0.11.0, baseline v0.10.1 receipt recorded in
`/tmp/opencode/baseline-v0.10.1-sweep.log`), M2 (AC-51..AC-119 split,
warning-clean), M3 (D231; line caps 280/600/260/70 enforced by
`prompt_sync_check`), M4 (D229; 3.95 + AC-118 + HANDOFF), M5 (D226; 3.88 +
Method §11 + SKILL + AC-99..101), M6 (D227; 3.90 mapping + gate-check selftest
+ AC-104..106), M7 (D224; lanes WCAG thresholds + AC-63..65), m1 (D221;
semicolon-prefixed grammar in both parsers and selftests), m2 (D222; inline
code stripped, word-boundary tokens, non-fatal), m3 (D223; normalized match,
`_external`/`regex` opt-outs, `<spec-dir>`), m4 (AC-66/90/95 and 3.81),
m5 (exact docs/sections in rules/ACs, mapping reasons), m6 (D228; §2/3.96/
AC-119), m7 (`(manual)` markers), m8 (mapping regenerated), n1 (§0 scope and
D201 label), n2 (§5 per-tool wording), B3 (this record; pass 2 requested from
the same reviewer session below).

### Pass 2 (same reviewer session, revision 19 revised)

Prior findings: B1, B2, M1-M7, m1-m8, n1, n2 addressed; B3 partially (pass-2
record being appended now); pass 2 found 2 blockers, 0 majors, 7 minors,
1 nit. All accepted and addressed in revision 19 (D233 records conditional
freeze after pass 3):

| id | severity | where (rev 19) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| N1 | blocker | §4 row vs 3.79, AC-62; D221 | §4 required semicolonless supersedes to fail while 3.79/AC-62 required it ignored | Contradictory normative rules | Choose one behavior | addressed: §4 row now fails only missing/non-earlier `; supersedes:` targets and states semicolonless text is ignored |
| N2 | blocker | 3.98, §0, AC-115/116; D232; review-findings.md | FROZEN and pass-2 closure claimed before pass-2 findings/dispositions were recorded | Broken AC-115/3.98/D232 | Keep unfrozen until loop closes | addressed: status set REVIEW for pass 3; pass-2 record appended; D233 supersedes D232 and freezes only after pass-3 closure |
| N3 | minor | 3.78, AC-55; D222 | Decision required frozen-trio PASS selftest fixture not named in rule/AC | Coverage mismatch | Align or split | addressed: 3.78 names all four fixtures; AC-55, AC-120, AC-121 split warning, clean AC, frozen-trio PASS |
| N4 | minor | 3.81, AC-66..71; D225 | Empty `interfaces` allowed by D225 but unstated/untested | Implementation drift | State and test empty list | addressed: 3.81 states empty allowed; scope-check selftest adds explicit empty-list subagent; AC-122 |
| N5 | minor | 3.92, AC-110/111; D231 | Duplicate-rationale removal unmeasured | Rule can be skipped | Add check or narrow to manual criterion | addressed: 3.92 treats it as a manual review criterion; AC-123 manual check; caps remain enforced by AC-110 |
| N6 | minor | G-10, §0; D202 | D202 only in preface/goal, no substantive rule/AC hook | Coverage formal only | Add §3 rule and AC mapping report categories | addressed: §3.99 maps both reports to amendment categories; AC-124 |
| N7 | minor | 3.91, AC-107..109 | Open-loop ACs checked only independent study, not physical-device breadth/metering | Open loops could close silently | Assert all three open loops | addressed: AC-125, AC-126 for Method §13; AC-127, AC-128 for ROADMAP Now |
| N8 | minor | 3.85, AC-87; mapping AC-69/87/96 | AC-87 omitted regex opt-out; mapping reasons drifted | Docs/mapping gaps | Update AC and reasons | addressed: AC-87 names both opt-outs; AC-69/87/96 mapping reasons regenerated from AC text |
| N9 | nit | §10 | §10 still cited D201-D219 | Stale range | Use D201-D232 and D232 | addressed: §10 now D201-D232 and cites D232 |

Status: revision 19 is REVIEW pending pass-3 dispositions from the same
reviewer session (D233). No blocker or major remains open in the contract
text; pass 3 is requested below.

### Pass 3 (same reviewer session, revision 19 still REVIEW)

Prior findings: N1, N2, N4, N5, N6, N7, N8, N9 addressed; N3 partially
(3.78 fixtures and AC-55/120/121 split, but D222 still omitted non-fatal exit
and no AC covered that selftest fixture). Pass 3 found 1 blocker, 0 majors,
1 minor, 0 nits. Both accepted and addressed in revision 19 (D234; one
Oracle-extended pass 4 requested to close the D38 loop):

| id | severity | where (rev 19) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| P1 | blocker | §0 line 29/16, header; D233 | §0 still said D201-D232, two-pass record, FROZEN, and cited D232 while status was REVIEW pending pass 3 | Contradicts REVIEW and D233 freeze gate | Sync §0 to D201-D233/REVIEW/D233 | addressed: §0 now D201-D234, REVIEW pending pass-4 closure, cites D233/D234; line 16 cites D233 |
| P2 | minor | §6, §10; D233 | §6 index omitted D233; §10 still D201-D232 | Stale index/summary | Add D233 and update §10 | addressed: §6 lists D233/D234; §10 D201-D234 cites D233/D234 |
| N3 partial | minor | 3.78, AC-55/120/121; D222 | D222/non-fatal-exit fixture lacked an AC | Selftest coverage incomplete | Add non-fatal-exit AC | addressed: D234 (supersedes D222), 3.78 cites D234, AC-130 covers non-fatal exit selftest |

Status: revision 19 is REVIEW pending pass-4 verification from the same
reviewer session (Oracle-extended D38 round, D234). Duplicate-rationale
removal is a manual review criterion (AC-123); all blockers/majors fixed.

### Pass 4 (Oracle-extended verification, same reviewer session, revision 19)

P1, P2, N3: addressed. **NO NEW FINDINGS.** D38 loop closed with no blocker or
major remaining; revision 19 freezes FROZEN with 0 OPEN (D233/D234).

## 2026-12-27: v0.12.0 speed tier amendment (cold pass on revision 20, status REVIEW)

Reviewer: same cold reviewer session. Scope: revision 20 draft, decisions
D235-D252, acceptance mapping.

### Pass 1 findings

| id | severity | where (rev 20) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| R1 | blocker | 3.93, 3.108, AC-112, AC-159; D244 | 0.12.0 bump requirement conflicted with unamended 0.11.0 live-stamp rules | Contract unsatisfiable after bump | Mark old rule historical or supersede | addressed: D246 marks 3.93/AC-112 historical satisfied at v0.11.0; 3.108/AC-159 current |
| R2 | blocker | 3.102 vs 3.40; D38/D238; AC-137/138 | One-plus-one loop conflicted with 3.40 three-round/major rule | Loop count contradictory | Align 3.40 and protocol; third pass on recurrence or major remains | addressed: 3.40/3.102 aligned; D247 (supersedes D238); AC-164 Oracle extension |
| R3 | blocker | 3.106, §2, §5; D242; PT-2/NG-2 | GNU /usr/bin/time `-f`/`%C` mandated with "no new dependency" and leaks argv into evidence | Dependency contradiction; portability; secret leak risk | Use stdlib/native fallback, define schema, redact command text | addressed: D250 supersedes D242 with stdlib `scripts/tam-time.py` logging only gate/elapsed/exit |
| R4 | major | 3.104-3.105, AC-147/148/151; D240/D241 | Serve protocol lacked isolation, stdout purity, version/bad-JSON/EOF, timeout cleanup | Persistent drivers could mix evidence, corrupt stream or hang | Define isolation, stream purity, diagnostics routing, bad JSON, EOF, cleanup | addressed: D249; 3.104/3.105/§2 updated; AC-167..169,175 |
| R5 | major | 3.103, AC-140-144, AC-54, 3.78; D239 | Strict-new-ac conflicted with non-fatal compound warning; baseline/missing baseline/selftest underspecified | Verifier acceptance ambiguous or inconsistent | Scope non-strict, define matching/baseline/fail-closed, expand selftests | addressed: D248; 3.78/AC-54 scoped; 3.103 defines matching, missing baseline exit 1, exact pre-review commands; AC-144/176/177 |
| R6 | major | 3.100, 3.107, AC-132-134/155-157; D236/D243 | Tiers stated only triggers/depth; no gate matrix or defined full topology | Tiers could label without changing behavior or drop gates silently | Add Standard vs Full gate matrix and testable ACs | addressed: D251; 3.100/3.107/3.110; AC-171-174 |
| R7 | major | 3.107, AC-155-157; D243; security-axis | Two-lens audit conflicted with security-axis two attacker/auditor pair when triggered | Wrong lens counts or missing security pair | Define exact lens sets; reconcile security triggers and update security-axis | addressed: D251; Standard 2 correctness, Full 2 correctness + 2 attacker/auditor when triggered; sec triggers promote to Full; AC-170 |
| R8 | minor | 3.101, AC-135/136; D237 | Visual-token auto-classifier had no criteria/timing/record location | Misclassification risk; untestable | Define criteria, trigger point, recorded location | addressed: D251; 3.101 criteria + AGENTS/HANDOFF record; AC-135/136 |
| R9 | minor | §2, 3.106, AC-153/154; D242 | Timing lacked root/creation/schema/selftest/redaction | Hook could fail or leak argv | Pin paths/fields/verdict, add selftest with fallback | addressed: D250; 3.106/§2; AC-153/154/165/179/181; tam-time selftest |
| R10 | minor | 3.105, AC-149-151; D241 | Fallback had no failure predicate/rerun rule/selftest | Could skip/duplicate receipts or leave fallback dead | Define failure detection, same-flow rerun, selftest | addressed: D249; 3.105 failure predicate, kill/rerun once, AC-166 |
| R11 | minor | §0 lines 16/30, §2; header | §0 scope stale for v0.12 and no speed concern-area/N/A record | Preface stale; completeness unsupported | Update §0 scope/citation and add concern-area record | addressed: §0 updated + D252 (§2/3.110/AC-178) |

Status: revision 20 is REVIEW pending pass 2 from the same reviewer session.
All pass-1 findings accepted and addressed in D246-D252.

### Pass 2 (same reviewer session, revision 20)

Prior findings: R1-R11 all addressed. Pass 2 found 1 major, 7 minors, 0
blockers. All accepted and addressed in revision 20 (D253):

| id | severity | where (rev 20) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| S1 | major | AC-132..181; D251 | New ACs bundled multiple claims with commas/with | Single-claim discipline regressed | Split each multi-clause AC or extend lint | addressed: split into AC-182..AC-212, all new ACs warning-clean |
| S2 | minor | AC-33/48/112, 3.94; D246 | Historical annotations still pointed to historical AC-112; 3.94 mixed historical 3.93 | Misleading chain | Point to AC-159; scope 3.94 | addressed: AC-33/48 point to AC-159; 3.94 excludes historical 3.93 |
| S3 | minor | §5; D242/D250 | Architecture bullet omitted scripts/tam-time.py and cited superseded D242 | Stale surface map | Add tam-time.py and D250 | addressed: §5 updated with tam-time.py and D250/D251 |
| S4 | minor | 3.103, AC-143/144; D248 | Normalization/baseline path unspecified; inherited-warning fixture missing | Strict lint ambiguity/coverage gap | Define normalization/path; add selftests | addressed: whitespace-collapsed equality, repo-relative path; D253; AC-208..211 |
| S5 | minor | 3.100/3.101/3.107; D251 | Trigger list omitted 3.101/3.107; Standard full-corpus gate unpinned | Missed promotions; delayed corpus | Cross-reference triggers and pin corpus gate | addressed: 3.100 includes all triggers and Stage 7 or named pre-release gate receipt |
| S6 | minor | §4 row; D238/D247 | Error row cited superseded D238, covered only blocker | Stale/narrow loop guidance | Cite D247, cover recurrence or major, extension beyond three | addressed: §4 row updated |
| S7 | minor | 3.106, §2, AC-165/179/181; D250 | tam-time CLI grammar/gate-id rules undefined | Misparse or log unintended text | Specify grammar/gate-id validation and selftests | addressed: `LOG --gate-id ID -- CMD...`, ID pattern, rejection selftest; AC-192/212 |
| S8 | minor | 3.104, AC-148/175 | EOF and isolation behavior required but selftest obligations omitted them | Regressions untested | Add EOF/isolation selftests | addressed: 3.104 covers EOF/isolation; AC-188/189 |

Status: revision 20 is REVIEW pending pass 3 from the same reviewer session.

### Pass 3 (same reviewer session, revision 20)

Prior findings: S1-S8 all addressed. Pass 3 found 0 blockers, 0 majors,
3 minors (T1-T3); all accepted and fixed immediately.

| id | severity | where (rev 20) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| T1 | minor | §0 line 30; D253 | Speed increment range still D235-D252 and omitted D253 | Stale preface/range | Update to D235-D253 and cite D253 | addressed: §0 line 30 updated |
| T2 | minor | 3.100/3.107, AC-196 | Full design-lens UI condition ambiguous | Unclear whether Full runs design lenses without UI changes | State condition per tier | addressed: Full design lenses run on any UI surface; AC-213 |
| T3 | minor | acceptance-flows.json AC-136/141/153/173/175/176/177/181/198..207 | Mapping reasons described pre-split bundled claims | Coverage receipts misstated split AC scope | Regenerate reasons from final AC text | addressed: reasons regenerated for all split ACs |

No blocker or major remains. D38 loop closed (3 minor passes plus this pass-3
closure); revision 20 freezes FROZEN with 0 OPEN (D245).

## 2026-12-27: v0.13.0 ultra-speed amendment (cold pass on revision 21, REVIEW)

Reviewer: same cold reviewer session. Scope: revision 21 draft, D254-D264,
acceptance mapping.

### Pass 1 findings

| id | severity | where (rev 21) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| F1 | blocker | 3.108/3.118, AC-159/AC-244; D262 | 0.13.0 bump requirement conflicted with unamended 0.12.0 rule | Contract unsatisfiable after bump | Mark old rule historical, update pointers | addressed: D264 marks 3.108/AC-159 historical at v0.12.0; AC-33/48/112/3.93 pointers -> AC-244 |
| F2 | major | 3.113, AC-224/225; D257 | Cache key omitted artifact, device/browser, schema version, evidence freshness binding | Stale PASS reuse risk | Add hashes/runtime/schema, manifest binding, fresh release run | addressed: 3.113 includes artifact/runtime/schema, evidence_sha256 binding, `--artifact`/`--target-runtime`, release fresh run; AC-250..252 |
| F3 | major | 3.114, 3.120, AC-229..231, §2; D258 | Warm caches/snapshots lacked secret exclusions, invalidation, cold-start smoke, pinned phrases | Privacy leak, stale toolchain, hidden cold-start defects | Add hygiene/exclusion/invalidation/fresh smoke/phrases | addressed: 3.114 headings "AVD snapshot hygiene"/"Cache invalidation", exclusions, invalidation triggers, fresh cold-start smoke, prompt_sync anchored; AC-253..256 |
| F4 | minor | 3.115, AC-232..236; D259 | Report formulas/schema/zero-line/warning/unreadable behavior undefined | Incompatible metrics and rules | Specify formulas/schema/exit and unreadable selftest | addressed: 3.115 tam-time-report/1 schema, median/nearest-rank p95/pass_rate formulas, stderr warning, zero-valid-line exit 0, missing/unreadable exit 2; AC-257..260 |
| F5 | minor | §4 matrix | No v0.13 failure rows | Inconsistent error handling | Add cache/log/zip/browser/batch rows | addressed: §4 rows for stale cache, timing log, zip mismatch, browser death, invalid later flow, batch abort |
| F6 | minor | 3.111, AC-214..217; D255 | Pooled browser crash/death recovery undefined | One dead browser can poison requests | Detect/relaunch fresh runtime; fault selftest | addressed: 3.111 relaunch after death; AC-261/262 |
| F7 | minor | 3.117, AC-241/242; D261 | Determinism only pinned timestamps; order/mode/compression/input scope open | Byte-identical test can fail/under-cover | Pin ZipInfo order/mode/compress and scope | addressed: 3.117 fixed order, 0o600 external_attr, compresslevel 9, same-input scope; AC-263 |
| F8 | minor | 3.112, AC-218..222; D256 | Multi-file flow preflight/latest-flow/log behavior unspecified | Later invalid file can run after partial writes | Preflight all files/steps first; define latest-flow/logs | addressed: 3.112 preflight-before-execution, unique dirs, latest-flow final completed file, logs tagged; AC-264/265 |

Status: revision 21 is REVIEW pending pass 2 from the same reviewer session.

### Pass 2 (same reviewer session, revision 21)

Prior findings: F1, F3-F8 addressed; F2 partially. Pass 2 found 1 blocker, 3 minors; all accepted and addressed in revision 21 (D265):

| id | severity | where (rev 21) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| G1 | blocker | §7 AC order, 3.63 | D264 inserted AC-250..265 before AC-241..249 | Breaks 3.63 numeric ordering | Move AC-241..249 before new ACs | addressed: duplicates consolidated; order AC-1..AC-251 verified numerically ordered |
| G2 | minor | 3.113, AC-252; D264 | evidence_sha256 bound only index.json | Stale referenced artifacts could pass cache hit | Bind manifest hash over all evidence files | addressed: D265 manifest covers every evidence-dir file; AC-225 updated |
| G3 | minor | §0 line 31, 3.94, §5 | Stale D254-D263 range/3.94 range/missing §5 ultra surfaces | Misstates active rules/surfaces | Update range/scope/§5 entries | addressed: §0 D254-D265 cites D265; 3.94 excludes historical 3.108 and includes 3.109-3.120; §5 ultra-speed bullet added |
| G4 | minor | AC-224..242 vs AC-250..265; mapping | D264 new ACs duplicated existing obligations | Drift/maintenance risk | Consolidate or retire duplicates | addressed: duplicates retired; details folded into existing ACs; only AC-250 (fresh run), AC-251 (browser-death selftest) retained; mapping regenerated |

Also F2 partial closed: AC-223/3.113 require `--artifact` and `--target-runtime` whenever `--cache-dir` is used. Status: revision 21 is REVIEW pending pass 3 from the same reviewer session.

### Pass 3 (same reviewer session, revision 21)

Prior findings: G1-G3 addressed; G4/F2 addressed with minor A1/A2/A3; no blockers or majors. Minors fixed immediately:

| id | severity | where (rev 21) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| A1 | minor | acceptance-flows AC-250/251 | Mapping reasons mismatched consolidated ACs | Coverage receipts stale | Regenerate reasons | addressed: AC-250 fresh run, AC-251 browser-death selftest |
| A2 | minor | 3.111, AC-217/251, §4 | Live smoke browser-death coverage ambiguous | Could skip live smoke recovery | Narrow rule to match AC split | addressed: 3.111 selftests cover no-leak+browser-death, live smoke covers no-leak |
| A3 | nit | §0 line 31; D265 | Missing D264/D265 citations in §0 line 31 | Stale citation | Add citations | addressed: §0 cites D264/D265 |

No blocker or major remains; D38 loop closed. Revision 21 FROZEN with 0 OPEN (D263).

## 2026-12-27: v0.14.0 coherence amendment (cold pass on revision 22, REVIEW)

Reviewer: same cold reviewer session. Scope: revision 22 draft, D266-D274, acceptance mapping.

### Pass 1 findings

| id | severity | where (rev 22) | finding | why it matters | suggested resolution | disposition |
|---|---|---|---|---|---|---|
| B1 | blocker | 3.118/3.126, AC-244/290; D272 | 0.14 bump conflicted with current 0.13 version rule | Contract unsatisfiable after bump | Mark old rule historical, update pointers | addressed: D274 marks 3.118/AC-244 historical at v0.13.0, repoints 3.93/3.108/AC-33/48/112/159 to 3.126/AC-290 |
| M1 | minor | §0/header | v0.14 paragraph missing citations/receipt, order stale, Status/Artifact rows omit coherence | Stale preface | Reorder/update rows/citations | addressed: v0.14 paragraph after v0.13 with D266/D272/D273/D274 and receipt; Status/Artifact updated |
| M2 | minor | 3.121, AC-266; D267 | Dedupe scope/pinned phrases undefined | Could remove required fields | Enumerate preserved fields/phrases | addressed: 3.121 lists required operational fields/surfaces and prompt_sync phrases; AC-266 updated |
| M3 | minor | 3.122, AC-268-270; D268 | Em-dash suffix/citation rule ownership undefined | Gates could disagree | Exact grammar/ownership/selftests | addressed: exact `— source:` suffix, optional `; supersedes:`; both gates enforce suffix+dangling scan; parity test fixtures; AC-268-270 updated |
| M4 | minor | 3.123, AC-275-277; D269 | Index schema/cache path rules undefined; selftest gap | Implementation drift | Exact predicates/path compare/selftests | addressed: int non-negative/boolean rules, passed+failed<=steps_total, len(steps)==passed+failed; abspath key/evidence match; selftests listed; AC-275-277 updated |
| M5 | minor | 3.124, AC-280/282; D270 | clear/in divergence and markdown escaping undefined | Parity/doc/report inconsistency | Specify divergence/parity row/escaping | addressed: webtap clear --into canonicalizes/redacts, uitap rejects, target-bridge row + parity corpus; escape `\\`, `|`, newline; AC-280/282 updated |
| M6 | minor | 3.125, AC-285-288; D271 | RELEASE parsing/map scope/zip helper preservation undefined | Tests brittle/zip drops modes/symlinks | Define markers/scope/helper contract | addressed: `# step: <name>` markers matched to SWEEP; prompt_sync filename scope; zip preserves file set/modes/symlinks with equivalence test; AC-285-288 updated |

Status: revision 22 is REVIEW pending pass 2 from the same reviewer session.

### Pass 2 (same reviewer session, revision 22)

Prior B1, M2-M6 addressed; M1 partially (v0.14 §0 paragraph missing); pass 2 found 1 blocker (C1) + 5 minors (C2-C6). Addressed in D275:

| id | severity | where | finding | resolution/disposition |
|---|---|---|---|---|
| C1 | blocker | 3.122, AC-269/270; brand/logo-spec | Source suffix rule broke frozen brand legacy em-dash clauses | addressed: rule is em-dash suffix clause (source or legacy affirmation/audit); both gates require em dash; parity fixture accepts brand legacy |
| C2 | minor | 3.124, AC-280 | clear/in divergence vague | addressed: webtap accepts clear --into/--in, uitap rejects both exit 2, redaction identical; parity corpus + target-bridge row |
| C3 | minor | 3.125, AC-285 | zip mode fixed vs preserved conflict | addressed: preserve per-file permission bits/symlinks, fix archive metadata (dates/flags/uid-gid/create_system/compresslevel 9) |
| C4 | minor | 3.125, AC-288 | filename scan could include cache files | addressed: scope fixed to scripts/*.py, scripts/*.sh, references/*.md, references/*.json, tests/*.py, maintainer/*.py |
| C5 | minor | 3.94 | active rule range stale | addressed: excludes 3.118, includes 3.121-3.128 |
| C6 | minor | 3.121, AC-259 | gitignore/default state wording incomplete | addressed: `.uitap/`/`.webtap/`/custom paths gitignored runtime, release bundles external |
| M1 partial | minor | §0 | v0.14 paragraph missing | addressed: added after v0.13 with receipt and D266/D272/D273/D274/D275 |

Status: revision 22 REVIEW pending pass 3 from same reviewer session.

### Pass 3 (same reviewer session, revision 22)

Prior C1, C3-C5, M1 addressed; C2/C6 partial and N1 minor fixed in D276:
- N1: ordinary entries require exact `— source:`; legacy non-source em-dash allowed only for `brand/logo-spec`; parity fixtures cover both.
- C2: exact redact_argv arrays and parser divergence stated for clear/in.
- C6: AC-259 expanded to `.uitap/`/`.webtap/`/custom gitignored runtime + external evidence and mapping updated.
No blocker or major remains; D38 loop closed. Revision 22 FROZEN with 0 OPEN (D273).

## 2026-12-27: v0.15.0 final hardening amendment (cold pass revision 23, REVIEW)

| id | severity | finding/resolution |
|---|---|---|
| B1 | blocker | 0.15 version conflict: fixed by marking 3.126/AC-290 historical at v0.14.0 and repointing chains to 3.134/AC-312 (D286). |
| B2 | blocker | §6 window mismatch: rebuilt §6 to D284-D286 with decisions.md pointer; AC-298 updated (D286). |
| B3 | blocker | 318 ACs >300 cap and 102KB tight: added D286 one-release AC-count waiver, budget 102400 bytes, spec pruned to 102309 bytes, AC-296/297 updated. |
| M1 | major | tam-time token/request schema/flags/report aggregation defined in §2/3.106/3.115/3.132 and AC-302..305. |
| M2 | minor | context bound effective min(220k, 50% window) process violation + Handoff model fields (3.133, §2, D283). |
| M3 | minor | F5 honesty owned by Method §13/ROADMAP with AC-318. |
| M4 | nit | Artifact row includes v0.15; §0 historical range ends D277. |

Status: revision 23 REVIEW pending pass 2 from same reviewer session.

### Pass 2 (same reviewer session, revision 23)
B1/B2/M1-M4 addressed; B3 partial (count/window/waiver wording) and N1-N3 minor fixed in D287:
- B3: waiver covers 318 ACs (D286 count 317 was pre-AC-318), §6 D284-D287, 3.129 incorporates waiver; spec <=102400 bytes.
- M1: 3.106 includes optional --tokens/--requests and optional fields.
- N1: §2 adds v0.15 hardening concern-area table; 3.135 remains freeze gate.
- N2: AC-311 CHANGELOG-only; AC-318 owns Method §13/ROADMAP honesty loops; mapping updated.
- N3: AC-307/308/310 require min(220k token, 50% window).
No blocker or major remains; revision 23 FROZEN 0 OPEN.

## 2026-12-27: v0.16.0 beta-report + archive increment (cold pass 1, revision 24 REVIEW)

| id | severity | finding/resolution |
|---|---|---|
| B1 | blocker | Stale AC-263 still required D286/D287 waiver for 318 ACs; rewritten to D291 archive pass (299 ACs, no active waiver); mapping updated. (D294) |
| B2 | blocker | Stale AC-264 required §6 D284-D287; rewritten to recent D288+ window with decisions.md pointer; mapping updated. (D294) |
| B3 | blocker | Inherited-compound semantics conflicted across 3.78/3.103/AC-130/AC-190; aligned to D281 suppression and fixed selftest wording. (D294) |
| M1 | major | Stale AC/rule pointers after renumbering; fixed 3.94 (AC-38/AC-47 + active range), 3.121 (AC-225..AC-239), 3.68/AC-36/AC-48 (AC-49 gate), AC-47 and archive pointers to 3.141/AC-294. (D294) |
| M2 | major | 3.115 lost exact report aggregation definitions and defers circularly to 3.132; restored definitions (totals, metered_entries, median, p95, warning text) into 3.115. (D294) |
| M3 | major | HANDOFF.md was stale v0.15.0; refreshed with v0.15.0 baseline pin/receipt, revision-24 contract hash, Standard tier and current increment. (D294) |
| M4 | major | Secrets-free invariant missing from template and doc surfaces; added "never include secrets" to template/SKILL/Method/whats-next/AGENTS/README/STRUCTURE, pinned by prompt_sync_check, and check-time secret rejection in beta-report.py. (D294) |
| m1 | minor | `new --date 20261227` accepted but produced invalid report; DATE_RE enforced before calendar parse plus selftest. (D294) |
| m2 | minor | Non-UTF-8 report/handoff raised traceback; UnicodeDecodeError caught for clean exit 2 plus selftest. (D294) |
| m3 | minor | Release/tag prefilled from first version anywhere; now explicit Release/tag field or Stage 9 RELEASED line preferred, fallback only otherwise, with baseline-before-release selftest. (D294) |
| m4 | minor | Inline placeholders passed section validation; PLACEHOLDER_RE rejects any `<...>`/fill token in section content plus selftest. (D294) |
| m5 | minor | Mapping reasons drifted for AC-284/286/290; regenerated aligned reasons (plus changed AC reasons). (D294) |
| m6 | minor | Archived AC-123 left 3.92 manual criterion ambiguous; 3.92 now scopes duplicated-rationale review at v0.11.0 (archived AC-123). (D294) |
| m7 | minor | Concise 3.122 dropped fixture coverage list; restored explicit parity fixture coverage. (D294) |
| n1 | nit | spec/archive files not mapped; STRUCTURE spec row, README inventory and AC-291 now include both archive files; prompt_sync covers both. (D294) |

Status: pass-1 findings dispositioned as addressed; revision 24 remains REVIEW pending pass 2 from the same reviewer session.

### Pass 2 (same reviewer session, revision 24)

Pass-2 dispositions: B1-B3, M1-M4, m1-m7 addressed; n1 partial (README archive mention added in D295). New findings N1-N7 were minor/nits and are fixed in D295:
- N1 placeholder regex narrowed to template tokens/whole-line only; legitimate "fill in" prose and inline commands pass, selftest added.
- N2 explicit Release/tag parsing accepts backticks/quotes/n/a, no fallback when explicit; backticked/n/a selftests added.
- N3 obvious secret patterns broadened (credential length 6, OpenAI/JWT/Slack/AWS) with per-class selftests; 3.139/AC-285/README describe obvious-pattern rejection; AC-287 covers secret failures; mapping reason aligned.
- N4 restored not-bool index count wording and regular-file permission bits + the-artifact-method/ prefix in 3.123/3.125/AC-248/AC-258.
- N5 STRUCTURE assets row states never a gate; prompt_sync _NONGATE loop includes STRUCTURE; README spec row mentions archive.
- N6 archived 3.68 pointer updated to AC-49.
- N7 root AGENTS.md lane descriptor updated to v0.16.0 beta-report + archive increment.

No blocker or major remains; cold-review loop closed. Revision 24 FROZEN with 0 OPEN.

## 2026-12-27: v0.17.0 final-report + archive increment (cold pass 1, revision 25 REVIEW)

| id | severity | finding/resolution |
|---|---|---|
| B1 | major | Final-report "never includes secrets" lacked enforcement/doc pin coverage; added obvious-pattern secret rejection to check/build with per-class and build-refusal selftests, added never-include-secrets to SKILL/STRUCTURE (and existing surfaces), pinned by prompt_sync, and aligned 3.88/3.144/3.145/AC-290/291. (D302) |
| M1 | minor | 3.94 active rule ranges contradicted historical list; now says all other rules 3.1-3.148 stay active. (D302) |
| M2 | minor | 3.135 still pointed at Freeze Gate 3.142; updated to 3.148. (D302) |
| M3 | minor | Archived AC pointers in v0.15/v0.17 archives pointed at 3.141/AC-294; updated to 3.147/AC-294. (D302) |
| M4 | minor | Meter log rejected not metered wall_clock_s and literal not metered lines; parser now preserves them, selftest added, 3.88/3.144 updated. (D302) |
| m1 | minor | D299 cited archive-map AC-291 after renumbering; clarified as AC-281 in D302 (append-only log). (D302) |
| n1 | nit | Completeness history lacked v0.17 step; appended Final report R1 100%. (D302) |
| n2 | nit | AC-292 mapping reason overstated brief pins; aligned to four brief docs/six script docs. (D302) |
| n3 | nit | 3.129 carried stale v0.16 no-waiver wording; changed to this repo has no active AC-count waiver. (D302) |

Status: pass-1 findings dispositioned as addressed; revision 25 remains REVIEW pending pass 2 from the same reviewer session.

### Pass 2 (same reviewer session, revision 25)

Dispositions: B1, M2-M4, m1, n1-n3 addressed; M1 partially (active-rule wording still omitted seven rules marked Historical). New pass-2 findings N1-N4 (all minor/nits) fixed in D303:
- N1: 3.94 now says all rules not marked historical in their own text stay active.
- N2: 3.113 restored evidence_sha256 construction (sorted relative path + sha256) and manifest file existence/hashes validation.
- N3: §4 adds final-report obvious secret material row (build exit 2 writing nothing, check exit 1).
- N4: 3.135 cites D302.

No blocker or major remains; cold-review loop closed. Revision 25 FROZEN with 0 OPEN.

## 2026-12-27: v0.18.0 software factory branding + docs trim (cold pass 1, revision 26 REVIEW)

| id | severity | finding/resolution |
|---|---|---|
| B1 | blocker | AC-92 still claimed old caps; rewrote to SKILL 260/Method 520/README 180/POSITIONING 30/quickstart 70 and updated mapping reason. (D310) |
| M1 | major | Residual 280-line caps in 3.73, AC-15, PT-6, §4.1 row and STRUCTURE; all updated to 260 with D306/D310 citations and AC-15 mapping. (D310) |
| M2 | major | README lost "new and existing apps" scope; restored phrase within lane sentence and aligned AC-10 mapping. (D310) |
| m1 | minor | 3.94 archive range fixed to v0.10.0-v0.18.0 with self-marked historical wording and D307/D310. (D310) |
| m2 | minor | v0.18 rules archive 3.135/3.142 pointers updated to current Freeze Gate 3.154. (D310) |
| n1 | nit | v0.18 rules archive entries prefixed with list markers. (D310) |
| n2 | nit | Spec trimmed back under 102400 bytes (byte-neutral edits + shorter 3.94) with no contract change. (D310) |

Status: pass-1 findings dispositioned as addressed; revision 26 remains REVIEW pending pass 2 from the same reviewer session.

### Pass 2 (same reviewer session, revision 26)

Dispositions: B1, M2, m1, m2, n1, n2 addressed; M1 partially (G-5 citation missing). Pass-2 finding N1 fixed in D311: G-5 cites D306/D310/D311 and G-5/3.94/3.144 trimmed so spec stays 102,395 bytes <=102400; no blockers or majors remain. Revision 26 FROZEN with 0 OPEN.

## 2026-12-27: v0.19.0 release-findings hardening (cold pass 1, revision 27 REVIEW)

| id | severity | finding/resolution |
|---|---|---|
| R27-01 | blocker | HANDOFF dropped v0.18 GitHub metadata receipt and old handoff not archived; restored metadata receipt line and added handoffs/HANDOFF-2026-12-27-v0.18.0.md. (D319) |
| R27-02 | major | 3.144 compression dropped Run summary content requirements; restored active Run summary sentence. (D319) |
| R27-03 | minor | v0.19 rules archive count/intro/headings off; added pre-change 3.100/3.103 texts (24 entries), normalized headings/markers and intro. (D319) |
| R27-04 | minor | 3.94 archive range stale to v0.18 and omitted D316; updated to v0.10.0-v0.19.0 and D316. (D319) |
| R27-05 | minor | 3.135/3.142/3.148 pointed at historical Freeze Gate 3.154; repointed to current 3.161. (D319) |
| R27-06 | minor | 3.159 claimed wall totals not implemented; corrected to entries, tokens/requests totals, metered entries. (D319) |
| R27-07 | minor | final-report selftest lacked metered status and one-log edge; selftest now 29 checks, status requires both logs for metered and marks one-log metered partial. (D319) |
| R27-08 | major | Artifact identity row not mechanically pinned; prompt_sync_check now asserts exact one-line Artifact row and AC-248/mapping updated. (D319) |
| R27-09 | minor | 10 dropped manual markers included rules without direct ACs; restored (manual) on 3.73/3.96/3.99; share 77/184 = 41.8% <=45%. (D319) |
| R27-10 | minor | Method Stage 6 dropped required CI drift phrases; restored "deprecated runner setup actions" and "generated ignore files hiding build wrappers" and pinned them in prompt_sync at 515 lines. (D319) |

Status: pass-1 findings dispositioned as addressed; revision 27 remains REVIEW pending pass 2 from the same reviewer session.

### Pass 2 (same reviewer session, revision 27)

Dispositions: R27-01..R27-10 addressed. Pass-2 findings P2-1 (stale HANDOFF receipts) and P2-2 (archived v0.18 handoff altered) fixed in D320: HANDOFF updated to 77/184 manual = 41.8%, prompt sync 241, final-report 29 checks, D312-D319; archived handoff restored verbatim from release commit 485dd51 (tag object 361e56d). No blocker or major remains; revision 27 FROZEN with 0 OPEN.
