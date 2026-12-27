# What's next?

Operational contract for the `## What's next?` advisory layer and the no-prompt
spell (spec §3.7, AC-27..AC-36; D73-D135). Read this at every stage or gate
boundary and on every no-prompt invocation.

## Invariants

- Read only the **target project's** HANDOFF.md, AGENTS.md, the `spec/` trio
  and the installed SKILL.md; never read files under `<SKILL_DIR>` (`spec/`,
  `HANDOFF.md`, `AGENTS.md`, `handoffs/`, `tests/`, `maintainer/`,
  `CHANGELOG.md`) as project state — the skill folder is tooling/templates
  only. Derive state on demand, create no file and write nothing (D77, D90,
  D91).
- No project files in the target project (no `spec/`, `AGENTS.md`,
  `HANDOFF.md`): do not inspect the skill folder for state; return the
  two-sentence primer plus `interview me for a spec: <idea>` (D88, D117).
- Every suggestion cites its governing decision number or acceptance criterion
  (D83). Never auto-advance a gate; the human owns gates (D74, D101).
  Angle-bracket placeholders in commands and receipts MUST be substituted
  before execution; never paste `<...>` verbatim into a shell (D106).
- Every role closes its stage or gate output with a distinct labelled
  `## What's next?` section in terse imperative: checkpoint ID, one primary
  next step, at most two alternatives, exact brief, required gate or receipt,
  exact command where a command exists for a mechanical gate or receipt, and
  decision citations (D79, D92, D93, D95, D96, D106, D108, D119, D122, D123,
  D129).
- No-prompt answer: TAM's two-sentence core (four ownerships: Intent, Contract,
  Sequencing, Gates; one pipeline with human-owned gates), then the current
  next step and exact brief, within roughly 10 lines and under 150 words (D76,
  D80, D94, D104). An optional stage or phase argument such as `stage 7`
  answers for that checkpoint (D81).

## Checkpoint decision table

Phase-gate rows apply to TAM's own phased work; user projects map to stages 0-9/6b.

Canonical set: exactly 15 checkpoint IDs in the order below; exactly 7 columns;
`alternatives` is the sole cell allowed blank (D115, D119, D131). `SWEEP` is
the list in `maintainer/make_release.py`, run mechanically via the command
shown in the phase-gate rows (D35).

| checkpoint | next step | alternatives | exact brief | gate or receipt | command | decision citation |
|---|---|---|---|---|---|---|
| 0 | Run forced-choice rounds (15-30), log decisions, halt at fixpoint |  | `interview me for a spec: <idea>` | decision log appended; Context completeness displayed | n/a - manual gate (D118) | (D78) (D79) (D108) |
| 1 | Resolve NOTE lines, show pre-freeze abstract, cold review, freeze | `go deeper` adversarial round; `draft now` with OPEN gaps | `freeze the spec` | FROZEN trio, 0 OPEN, cold review loop closed | `bash scripts/verify-spec-outputs.sh spec && python3 scripts/spec-diff.py spec` | (D16) (D19) (D42) (D110) |
| 2 | Implement the FROZEN contract in one pass; commit locally, never push | `diagnose and fix it` if broken | `create this application from spec/spec.md; do not push it yet` | local commit; full SWEEP green | `python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c,cwd=m.ROOT).returncode for _,c in m.SWEEP)))"` | (D3) (D35) (D36) |
| 3 | Use the app, fix obvious defects only, no scope growth | `reclassify as extension and amend` if behavior grows | `diagnose and fix it` | regression suite green; no scope growth | n/a - manual gate (test command from AGENTS.md) | (D1) (D15) |
| 4 | 2 read-only subagents for correctness (security lens if sensitive); gate-check findings, fix or defer | waive swarm with recorded substitute gates | `scan the codebase for anomalies/bugs/needed adjustments; use 2 read-only subagents` | gate-check-ready findings; full suite green | `python3 scripts/gate-check.py spec/refactor-inventory.md` | (D35) (Gate Law) |
| 5 | 2 read-only subagents for UX/aesthetics; gate-check findings, polish round | waive swarm with recorded substitute gates | `review the design/UI/UX for where it can be better overall; use subagents` | gate-check-ready findings; full suite green | `python3 scripts/gate-check.py spec/refactor-inventory.md` | (D35) (Gate Law) |
| 6 | Package release candidate: signed artifacts, CI, README, license; not public yet | fix packaging before the gate | `package the release candidate; do not push it yet` | locally signed build; checksum compare; hosted-runner CI smoke | `python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c,cwd=m.ROOT).returncode for _,c in m.SWEEP)))"` | (D35) (D46) |
| 6b | Load target-bridge and bind mobile-mcp, adb driver or Playwright web driver | CLI project: golden files, exit-code table and TEST_NOTES.md | `start testing the app` | driver selftest green | `python3 scripts/uitap.py selftest && python3 scripts/webtap.py selftest` | (D35) (target-bridge) |
| 7 | Black-box acceptance: coverage and flows, numbered evidence bundle | CLI project: golden files and exit-code table | `start testing the app` | every AC mapped and executed or waived; human acceptance; physical-device confirmation is a tracked screenshot/adb artifact | `python3 scripts/ac-runner.py coverage spec && python3 scripts/ac-runner.py run spec` | (D35) (D67) |
| 8 | Diagnose and fix defects, re-verify; amend the contract if the spec was wrong | record Oracle override for a waived step | `diagnose and fix it` | green sweep; verifier and spec-diff green with amendment citation | `bash scripts/verify-spec-outputs.sh spec && python3 scripts/spec-diff.py spec` | (D5) (D42) |
| 9 | Version bump, tag, CI release, notes and evidence; the only public release | defer while human acceptance is unsigned | `bump to <version>, create a release with description notes, attach debug and test evidence too` | push main before tag; signed artifacts; checksums re-verified | `python3 maintainer/bump-version.py X.Y.Z --dry-run` | (D4) (D46) |
| phase-gate-0 | Full local sweep, prompt_sync_check, driver selftests, verifier and spec-diff; stop for Oracle | fix inside the phase; never advance a red gate | `run the phase gate sweep and stop for the Oracle` | green sweep receipt, phase report, Phase 0 net-negative LOC via git diff --numstat -M against the phase-0 parent with spec/ excluded | `python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c,cwd=m.ROOT).returncode for _,c in m.SWEEP)))"` | (D35) (D36) (D62) |
| phase-gate-1 | Full local sweep, prompt_sync_check, driver selftests, verifier and spec-diff; stop for Oracle | fix inside the phase; never advance a red gate | `run the phase gate sweep and stop for the Oracle` | green sweep receipt and phase report | `python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c,cwd=m.ROOT).returncode for _,c in m.SWEEP)))"` | (D35) (D36) |
| phase-gate-2 | Full local sweep, prompt_sync_check, driver selftests, verifier and spec-diff; stop for Oracle | fix inside the phase; never advance a red gate | `run the phase gate sweep and stop for the Oracle` | green sweep receipt and phase report | `python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c,cwd=m.ROOT).returncode for _,c in m.SWEEP)))"` | (D35) (D36) |
| phase-gate-3 | Full local sweep, prompt_sync_check, driver selftests, verifier and spec-diff; stop for Oracle | fix inside the phase; never advance a red gate | `run the phase gate sweep and stop for the Oracle` | green sweep receipt and phase report | `python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c,cwd=m.ROOT).returncode for _,c in m.SWEEP)))"` | (D35) (D36) |

## Optional post-loop reports

After Stage 9 release or at the end of a TAM loop, the AI harness MAY write
optional reports; they are not checkpoint IDs and never gate release.

- Beta report (experience): exact brief `write a beta report on your TAM experience`; `python3 scripts/beta-report.py new reports/beta-report.md --from-handoff HANDOFF.md` then `check`; template `assets/BETA-REPORT.template.md`; use `not metered` when unmetered and never include secrets.
- Final report (run record): exact brief `write the final report`; `python3 scripts/final-report.py build reports/final-report.md --spec-dir spec --handoff HANDOFF.md [--gate-log evidence/gate-times.log] [--meter-log evidence/meter.log]` then `check`; collects contract state, meter timeline, gates, open loops, next brief, evidence; never a gate and never include secrets.

## Condition precedence

The §4 condition rows are normative and bound by the §3.52-3.54 block shape
(D116). When multiple conditions hold, append the D85 stale-handoff warning
only when a frozen spec exists in the read scope (excluding D88 and D105);
then apply the first matching blocking condition in this order (D127, D133):

1. D105 — no-prompt invoked mid-Stage-0/1 interview: report the current
   blocking question or open item; do not restart (D105).
2. D88 — no project context in the read scope: primer plus
   `interview me for a spec: <idea>` (D88, D117).
3. D84 — DRAFT or REVIEW spec: with OPEN/NOTE items, resolve them and freeze;
   clean DRAFT, request freeze before any build; clean REVIEW, confirm
   readiness to freeze; cite D84 plus the relevant AC (D84, D124, D128).
4. D86 — failing stage gate sweep: name the failing gate, fix inside the
   phase, re-run the sweep and stop for the Oracle; never suggest the next
   stage (D86).
5. D87 — open audit/design swarm findings: gate-check, fix or defer, and
   re-verify before advancing (D87).
6. D89 — recorded waivers or Oracle overrides: show them explicitly with
   their reason and suggest the next stage without re-litigating (D89).
7. D109 — context exists but the stage is ambiguous: state the ambiguity and
   offer the two most likely stage briefs (D109, D117).
8. Otherwise emit the matching checkpoint row above (D78).

## Emitted block example

```markdown
## What's next?
- Checkpoint: `1` · Next step: Resolve NOTE lines, show pre-freeze abstract, cold review, freeze.
- Alternatives: `go deeper` adversarial round; `draft now` with OPEN gaps.
- Exact brief: `freeze the spec`
- Gate / receipt: FROZEN trio, 0 OPEN, cold review loop closed.
- Command: `bash scripts/verify-spec-outputs.sh spec && python3 scripts/spec-diff.py spec`
- Citations: (D16) (D19) (D42) (D110)
```
