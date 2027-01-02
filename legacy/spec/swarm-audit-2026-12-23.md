# Swarm audit - 2026-12-23 (five read-only lenses)

Run on the TAM repo after the 0.8.x upgrade. Five deconflicted lenses: testability,
self-application, implementability, packaging/security, consistency. Full reports are in
the session record; this file keeps each finding and its disposition. `D<n>` points at the
decision log; "deferred" points at D60/D67/D68 or the discovery ledger.

## Testability (T-01..T-11)

| id | sev | finding | disposition |
|---|---|---|---|
| T-01 | blocker | AC-2 "every version stamp" contradicts 3.4 (frozen trios) | fixed (D66) |
| T-02 | major | ac-runner reports one combined manual/waived count | fixed (D66) |
| T-03 | major | error matrix misses exhaustion, dependency loss, bad input, empty states | deferred (D67; ledger S-08) |
| T-04 | major | PTs name no host/fixtures; PT-2 unmeasured; cap unasserted | cap fixed (D66); rest deferred |
| T-05 | major | no MUST-to-AC coverage rule | fixed (D71, AC-22) |
| T-06 | major | no acceptance mapping for TAM's own ACs | fixed (spec/acceptance-flows.json) |
| T-07 | major | phase-receipt artifact undefined | deferred (D67) |
| T-08 | minor | AC-4 near-tautological; README links unchecked | shipped-links check added; rest deferred |
| T-09 | minor | reviewer session identity not observable | deferred (D68 records the waiver) |
| T-10 | minor | AC-11 bundles five claims | fixed (D72) |
| T-11 | nit | AC-6 names no command | fixed (D66) |

## Self-application (A-01..A-15, lens 1)

| id | sev | finding | disposition |
|---|---|---|---|
| A-01 | blocker | FROZEN while amended after the freeze | waived (D68) |
| A-02 | major | abstract waiver gap for revision 6 | fixed (D70) |
| A-03 | major | findings record incomplete / wrong shape | deferred (this file is the summary; see D60) |
| A-04 | major | handoff stale (sweep count, LOC) | fixed |
| A-05 | major | AC-14 receipt artifact missing | deferred (D67) |
| A-06 | major | TAM's own repo had no AGENTS.md with a lane | fixed (repo AGENTS.md added) |
| A-07 | minor | waiver authority paraphrase | fixed (D68, D70) |
| A-08 | minor | round labels call dispositions "cold" | deferred (D39 names the roles; record kept) |
| A-09 | minor | D58 mirror claim vs bare header | fixed (D69) |
| A-10 | minor | version-target prose (title, G-1, handoff) | partially (handoff fixed; title is the work order's name) |
| A-11 | minor | lanes/README still said one pass | fixed |
| A-12 | minor | Method reference lacks the new practice | deferred (docs pass) |
| A-13 | minor | audit ids collide with the ledger's | deferred (namespacing is a docs pass) |
| A-14 | nit | SKILL reference index incomplete | fixed |
| A-15 | nit | findings file title stale | fixed |

## Implementability (I-01..I-15)

| id | sev | finding | disposition |
|---|---|---|---|
| I-01 | minor | zip not asserted against 3.5 sets | deferred (ledger T-11) |
| I-02 | minor | attested core too narrow | fixed (widened) |
| I-03 | minor | shipped docs point at repo-only files | shipped-links check for links; code spans deferred |
| I-04 | minor | scope-check accepts no lane | fixed |
| I-05 | minor | RELEASE/CONTRIBUTING sweep lists drift | fixed (pointer) |
| I-06 | minor | D67 claimed a ledger entry that did not exist | fixed (ledger S-08) |
| I-07 | minor | chat edition not self-contained | fixed (chat substitutions) |
| I-08 | minor | handoff hash stale | fixed |
| I-09 | minor | missing sweep executable traceback | fixed |
| I-10 | nit | spec-schema undiscoverable | fixed |
| I-11 | nit | AGENTS path lacks SKILL_DIR | fixed |
| I-12 | nit | JSON verdict bare PASS | fixed |
| I-13 | nit | title/G-1 name v0.8.0 | deferred (historical) |
| I-14 | nit | templates seed foreign D numbers | fixed |
| I-15 | nit | verifier edge cases | fixed |

## Packaging/security (P1..P19)

| id | sev | finding | disposition |
|---|---|---|---|
| P1 | minor | shipped docs reference excluded files | links checked; code-span mentions deferred |
| P2 | minor | partition receipt 0644 vs SECURITY.md 0600 | fixed |
| P3 | minor | `--from-sweep-log` crashes without the out dir | fixed |
| P4 | minor | sweep log not parsed per step | fixed |
| P5 | minor | attested core omits runtime data/templates | fixed |
| P6 | minor | scope-check not executable | fixed |
| P7 | minor | Playwright/Pillow pins missing | fixed |
| P8 | minor | "spec D49" ambiguous | fixed |
| P9 | minor | checksum called authenticity | fixed (integrity-only wording) |
| P10 | minor | config can redirect state outside the project | fixed |
| P11 | minor | sweep.log default perms | fixed (0600) |
| P12 | minor | MCP/tool output not named untrusted | fixed |
| P13 | minor | checkout keeps credentials | fixed |
| P14 | minor | bug template hard-codes stale versions/count | fixed |
| P15 | minor | comment overstates the attested guard | fixed (test covers repo membership; zip check is the release's) |
| P16 | minor | CONTRIBUTING sweep list drift | fixed |
| P17 | minor | denylist curation | fixed (post-build deny check + test) |
| P18 | minor | README says "core files" | fixed |
| P19 | minor | absolute links point at main, not the tag | fixed (tag permalinks, bump-version rewrites) |

## Consistency (A-01..A-07, lens 2)

| id | sev | finding | disposition |
|---|---|---|---|
| A-01 | blocker | abstract waiver does not cover revision 6 | fixed (D70) |
| A-02 | major | swarm findings not saved; ids collide | this file records them; collision noted |
| A-03 | minor | 3.21 does not cite D68 | fixed |
| A-04 | minor | three version targets in the contract | partially (handoff/naming fixed) |
| A-05 | minor | HANDOFF template not in the lane-wording sync | fixed |
| A-06 | nit | findings file header incomplete | fixed |
| A-07 | nit | D60 reason corrected outside the log | deferred (append-only correction would reopen the loop) |
