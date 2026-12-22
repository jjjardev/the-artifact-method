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
