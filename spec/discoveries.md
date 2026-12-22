# Discoveries (living ledger)

What running TAM on real work taught us, captured as we go. Each entry is a
candidate decision for a later amendment. **Append, never rewrite**: a new
entry supersedes an old one by citing its id. Before a release, promote the
accepted entries into `spec/decisions.md` as numbered decisions and mark them
`amended (<D-number>)` here.

Status: `open` (not yet in the method) · `amended (<D>)` (promoted) · `rejected`.

Seeded 2026-12-22 from the 0.8.0 upgrade, the outbound-agent spec run, and its
review loop.

## Spec trio and tools

| id | area | discovery | evidence | proposal | status |
|---|---|---|---|---|---|
| S-01 | verifier | Two "green" tools can disagree at DRAFT: the verifier said PASS while spec-diff failed on index-only citations. | 0.8.0 upgrade, spec rev 2 | Protocol states "green = both tools"; verifier help states that §6/§10 citations are not normative. | amended (D42) |
| S-02 | decisions | Decision numbers collide across specs: citing brand/logo-spec's numbers in the repo spec made spec-diff report dangling citations. | 0.8.0 upgrade, spec rev 2 | Foreign citations get a syntax (`spec#D<n>`) or a rule "name the other spec in prose, never its D numbers". | amended (D43) |
| S-03 | verifier | `--emit-manifest FILE` is rejected when the spec dir is defaulted, though the flag is advertised and the dir defaults. | outbound-agent spec, R-07 | Accept the 2-arg form. | amended (D47) |
| S-04 | schema | `references/spec-schema.json` was a decorative contract until something enforced it. | 0.8.0 (OQ-2) | Enforce at emit time or delete; enforced since 0.8.0. | amended (0.8.0, D13) |
| S-05 | traceability | The normative-line grammar is implicit, and "every rule is covered by an AC" is circular if ACs count as rules. | outbound-agent spec, S-01/Q-03 | Document the grammar and the coverage relation; rules are §1–§5/§9 lines, ACs are coverage, `(manual)` covers hands-on rules. | open |
| S-06 | ACs | Renumbering ACs orphans decision pointers (`D100 says AC-4` but the fix landed in AC-9). | outbound-agent spec, Q-01 | AC numbers are append-only; pointers are corrected by appended entries. | open |
| S-07 | decisions | A log entry acquired two source suffixes from tooling and had to be corrected by a later entry. | outbound-agent spec, U-01/D121 | A cheap log lint: one `source:` per entry. | open |
| S-08 | error matrix | The §4 matrix omits resource exhaustion, external-dependency loss, malformed inputs and empty/loading states; expanding it is deferred (repo spec D67) because each row needs a behavior decision. | swarm audit 2026-12-23 (testability lens) | Add rows with exit codes and state guarantees once the behavior is decided. | open |

## Review loop

| id | area | discovery | evidence | proposal | status |
|---|---|---|---|---|---|
| R-01 | review | "The same cold reviewer" is a contradiction: reusing the session keeps finding memory but is no longer cold. | outbound loop rounds 2-9 | Name the roles explicitly (cold first pass, then the same reviewer for dispositions) or fork a fresh context per round with the prior report attached. | amended (D39) |
| R-02 | review | "Loop until zero" is unbounded: 9 rounds, no blockers/majors since round 4, yet new minors keep appearing. | outbound loop, rounds 1-9 | Define done as a zero-findings round under a default cap, with an explicit Oracle extension (now recorded). | amended (D38 + Oracle extension) |
| R-03 | review | Severity drifts between rounds: a "blocker" (approval provenance) was later accepted as a policy-level limit. | R-01 → D80 | Every blocker must name the AC it breaks; otherwise it is a major. | amended (D40) |
| R-04 | review | The loop earns its cost: round 1 found 3 blockers and 16 majors in a spec that had passed both structural gates. | outbound spec rev 1 | Keep the loop mandatory before freeze. | amended (D38) |
| R-05 | review | Findings survive only in the session unless written to a file. | spec/review-findings.md | Make the findings artifact a protocol requirement next to the dispositions. | amended (D41) |
| R-06 | review | The reviewer is read-only and cannot run target selftests; its claims need main-context re-verification. | outbound loop (live smokes row) | None - this is the Gate Law working; keep it. | rejected |

## Drivers and release

| id | area | discovery | evidence | proposal | status |
|---|---|---|---|---|---|
| T-01 | release | Five selftests share one result regex, so a missing step can be credited by a sibling's output. | make_release RESULT_PATTERNS | Parse per-step blocks instead of the whole log. | open |
| T-02 | CI | The demo frame-count check silently skips without Pillow, and CI never installs it before that step. | selftest.yml | Install Pillow in the fixtures step or fail when a GIF exists and PIL is absent. | open |
| T-03 | release | A missing sweep executable raises a traceback instead of `ERROR:`/2. | make_release.py | Catch `OSError` per sweep step. | open |
| T-04 | release | A partial push pushed the tag while rejecting `main`, forcing a tag move (no release existed yet). | v0.8.0 push | Push `main` first, then the tag; never push both in one command on a shared remote. | amended (D46) |
| T-05 | packaging | A curated zip plus excluded docs shipped a dead relative link; caught only after release. | v0.8.1 README | The sweep checks every relative link in shipped docs against the zip listing. | open |
| T-06 | packaging | The attested set and the shipped set can silently diverge (tests/prompt_sync shipped before curation). | 0.4 curation | Derive SHA256SUMS from the zip itself; enforced since 0.8.0. | amended (0.8.0, D7) |
| T-07 | versioning | The method/skill/driver triple produced stale stamps (a shipped `v1.8.2` reference version). | v0.8.1 pre-release | One public version line; adopted 0.8.0. | amended (0.8.0, D4) |
| T-08 | versioning | Hand-quoted selftest counts drifted (CONTRIBUTING said 54/62; actual 60/76). | 0.8.0 upgrade | Delete counts from prose; numbers live in test output. | amended (0.8.0, D5) |
| T-09 | freeze | Frozen example trios were re-stamped on every release, falsifying their "frozen under version X" record. | bump-version plan | Frozen trios keep their stamp; only an amendment updates it. | amended (0.8.0, D37) |
| T-10 | packaging | The release zip was the whole repo (context tax, tests and maintainer tooling shipped). | 0.4 curation | Curate the install payload; keep repo-only surfaces out. | amended (0.8.0, D7) |
| T-11 | packaging | Deferred from the 2026-12-23 packaging lens: shipped-doc references to repo-only files (same class as T-05), `--from-sweep-log` ignores exit markers, missing Playwright/Pillow pins, webtap state paths outside the project, `sweep.log` permissions, CONTRIBUTING sweep-list drift, denylist curation, and main-vs-tag doc links. | swarm audit 2026-12-23 (packaging lens) | Fix the doc-link check and the sweep-log parsing first; the rest are design items. | open |

## Parallel build lane

| id | area | discovery | evidence | proposal | status |
|---|---|---|---|---|---|
| P-01 | parallel | A single-file engine is ONE write scope, so the partition gate correctly refuses to fan out engine work. | outbound-agent architecture (HoardCore-style single file) | State the seam rule for single-file projects: the harness owns the file; fan-out covers tests, fixtures, docs, tools. | open |
| P-02 | parallel | The pilot threshold is recorded but no pilot has run; the lane is specified, not measured. | references/parallel-build.md | Run the two-subagent pilot on the first real project with seams. | open |
| P-03 | adapters | MCP tools live in the harness, not in the engine, so a "MCP adapter" is really harness-collected JSON ingested by the CLI. | outbound-agent spec, D14/D69 | Target-bridge guidance says this explicitly. | open |
| P-04 | parallel | The partition artifact must be committed BEFORE worktrees are cut: worktrees created from an earlier commit cannot see `PARTITION.md`. | 5-agent stress run (3 of 5 subagents reported it missing) | Commit the partition table first, then create worktrees. | amended (D45) |
| P-05 | parallel | Interface requests from subagents (8 in the stress run: 6 code gaps, 2 doc gaps) are the lane's most valuable output, and they are not integration defects for the fallback threshold. | 5-agent stress run: 0 scope violations, 0 merge conflicts, 2 fix commits | Separate "integration defects" (merge/scope/duplicate) from "declared interface gaps" when applying the pilot threshold. | amended (D44) |

## Context and session

| id | area | discovery | evidence | proposal | status |
|---|---|---|---|---|---|
| C-01 | context | Two Context-Fitted rules (state on purpose, defensive reset) are usable without the full taxonomy. | 0.8.0 (D20) | Keep two rules; measure later. No gain claimed. | amended (0.8.0, D20) |
| C-02 | session | Handoff discipline only works if the file is actually written at gates and before resets. | HANDOFF.md | Keep the template and the hash-verify step. | amended (0.8.0, D18) |
| C-03 | evidence | Gate receipts live in the chat transcript unless committed. | Phase reports | Commit a gate receipt per phase (the handoff is the current durable trace). | open |

## Docs and versioning

| id | area | discovery | evidence | proposal | status |
|---|---|---|---|---|---|
| V-01 | changelog | The CHANGELOG history order is broken (0.1.x–0.4.1 blocks above 0.6.0). | CHANGELOG.md | Reorder once; keep newest-first. | open |
| V-02 | docs | SKILL.md got SHORTER (264 → 242 lines) while gaining content by moving depth behind MUST-load stubs. | 0.8.0 upgrade | Confirms the progressive-disclosure rule; keep the cap. | amended (0.8.0) |
| V-03 | docs | The chat edition duplicates the protocol, so every protocol edit needs a re-sync. | 0.8.0 + D38 | Keep the verbatim-block sync check (it caught the drift); no generator. | amended (0.8.0, D14) |
