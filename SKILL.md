---
name: the-artifact-method
description: Runs The Artifact Method (TAM), a spec-driven software factory pipeline - a forced-choice interview freezes a decision-complete spec, then gated build, audit, package, device/browser acceptance, fix and release stages where the human owns the gates. Use when the user says "interview me for a spec", "spec this idea", "draft the spec" or "freeze the spec", asks to build an app from a specification file, or wants TAM stages run on a TAM project. Also use when creating a project's spec, AGENTS.md, release workflow, or device-test evidence. Do not use for ordinary one-off coding tasks outside a spec-driven pipeline.
compatibility: opencode, claude-code, codex, cursor, gemini-cli
license: MIT
metadata:
  audience: artifact-authors
  workflow: spec-driven
  version: 0.19.0
  author: jjjardev
---

# The Artifact Method (TAM)

The Artifact Method (TAM) is a spec-driven **software factory pipeline** where
a human who writes little or no code ships production-grade software by owning
Intent, Contract, Sequencing and Gates. `The_Artifact_Method.md` is the human
rationale and terminology reference; `docs/STRUCTURE.md` maps every surface.
Load the Method on demand (pipeline planning, contested gates, failure
taxonomy), not for routine stage work.

Tooling today: Android (Flutter) is driver-tested; web is driver-level through
`scripts/webtap.py`; iOS and other stacks are untested.

## Pipeline (one pass per shipped version; the loop is mandatory)

| Stage | Name | Actor | Output |
|---|---|---|---|
| 0 | Elicitation | Human + Scribe | Interview + decision log |
| 1 | Contract | Scribe drafts, human freezes | FROZEN spec + acceptance criteria |
| 2 | One-shot build | Builder (main context) | Working app, committed locally, never pushed yet |
| 3 | Hiccup triage | Human uses the app | Obvious defects fixed, no scope growth |
| 4 | Audit swarm | 2 read-only subagents (correctness) | Findings -> fix round |
| 5 | Design swarm | 2 read-only subagents (aesthetics) | Findings -> polish round |
| 6 | Solo package | Main context | Signed release candidate, CI smoke, README, license (not public) |
| 6b | Tooling bind | Harness | Target bridge (load `references/target-bridge.md`) |
| 7 | Target test | Harness + human | Black-box acceptance + evidence bundle |
| 8 | Fix loop | Main context | Fixed defects, re-verified (amend the spec if it was wrong) |
| 9 | Release | Main context | Version bump, tag, CI release, notes, evidence |

Stage 6 packages a candidate; **Stage 9 is the only public release**, after
Stage 7 acceptance. The subagent counts are a topology, not a gate.

Gates: pre-push sweep (analyze + tests + secret audit) · CI gate on every
push/PR · release CI (signed, idempotent) · integrity chain (checksums
re-verified by download) · human acceptance. Without a git host, use the local
equivalents (full test suite, locally signed build, checksum compare).

Roles: **Oracle** = human owning preferences, scope, acceptance. **Scribe** =
Stage 0/1 interviewer/drafter. **Builder** = main-context agent implementing
and fixing. **Swarm** = read-only parallel reviewers. **Harness** = tooling
and device/browser bridge. **Gate** = human acceptance plus its evidence.

## Stages 0/1: the Scribe

**MUST READ `references/scribe-protocol.md` in full before any Stage 0/1
work** - before Round 1, drafting, review, and freeze. Do not run the
interview from memory. It covers modes, the loop, drafting, the review loop,
and the Freeze Gate; outputs are `spec/spec.md`, `spec/decisions.md`, and
`spec/open-questions.md`, using the references it names. Before cold review,
run `scripts/verify-spec-outputs.sh <spec-dir> --strict-new-ac` and
`scripts/spec-diff.py <spec-dir>`; compound ACs new or changed against the git
`HEAD` baseline fail pre-review (no baseline fails closed). Default cold loop:
one cold pass plus one verification loop; a third pass only on blocker
recurrence or a remaining major; beyond three needs a recorded Oracle
extension. Preload the reviewer with the briefing pack in
`references/scribe-protocol.md`; later passes get diff-only in the same
session. Read the target project's `HANDOFF.md` at session start, verify its
contract hash, and write it at gates and before reset
(`assets/HANDOFF.template.md`). Project state is only the target project's
`HANDOFF.md`, `AGENTS.md` and `spec/` trio; never read repo-only files inside
`<SKILL_DIR>` (`spec/`, `HANDOFF.md`, `AGENTS.md`, `handoffs/`, `tests/`,
`maintainer/`, `CHANGELOG.md`) as project state. A fresh project with no
project files gets the TAM primer plus `interview me for a spec: <idea>`.
Context budget: reset at min(220k tokens, 50% of host window); exceeding either
is a process violation — record the context estimate and reset marker first.
Chat edition: `assets/stage-0-1-chat.prompt.md`.

## Laws

1. Context Law: swarm for read-mostly analysis; solo for stateful,
   irreversible work. No subagents? Run audit and design sequentially in one
   context and say so. Pick the context state on purpose (cold for review,
   grounded for implementation); after three failed fixes or growing
   workarounds, write verified state to files and reset
   (`references/context-fitting.md`).
2. Sequencing Law: correctness -> design -> package -> test -> fix -> release.
   Never polish pre-audit code, never publish before acceptance.
3. Gate Law: auto-accept agent output only when an independent gate covers its
   failure class. A finding's own author is not a gate.
4. Artifact Law: context lives in files, not prompts; a prompt longer than two
   sentences is a smell except ~10-line swarm tasking briefs (axis + scope +
   output format). Index and archive stage histories periodically.
5. Freeze Law: contract frozen before Stage 2 and before release; amendments
   are deliberate, attributed, and cited. Before re-freezing,
   `scripts/spec-diff.py --since <last>` must show each amendment cited by a
   normative statement.
6. Stop Law: a stage ends when its axis is settled, not when output stops.
7. Ownership Law: the human owns product decisions - brand, license, scope,
   acceptance.

**Oracle override.** The human may explicitly waive any stage or law for a
specific step; record the waiver and reason in the project or release notes.
Agents never invent one (`The_Artifact_Method.md`).

## Briefs (canonical short form; keep them pointer-length)

- Elicitation: "interview me for a spec: <idea>". Answer forced-choice rounds,
  clear `NOTE:` annotations, and freeze; the Scribe writes the spec trio.
- One-shot: "create this application from <SPEC>; do not push it yet"
- Audit swarm: "scan the codebase for anomalies/bugs/needed adjustments; use 2
  read-only subagents". Partition axes explicitly (~10 lines), deconflict
  overlapping lenses, and demand gate-check-ready findings verbatim
  (`id | class | author | gate | evidence | decision`). Standard uses two
  correctness lenses; Full adds two security-axis attacker/auditor lenses when
  security triggers (`references/security-axis.md`). If the owner waives the
  swarm, record the waiver and name substitute independent gates.
- Design swarm: "review the design/UI/UX for where it can be better overall;
  use subagents" (two deconflicted lenses only when UI changed in Standard;
  Full runs two design lenses on any UI surface; same schema/deconfliction;
  flag narration, commented-out code, changelog-in-comments).
- Target test: "start testing the app" (load `references/target-bridge.md`)
- Fix: "diagnose and fix it" (with the observed symptom)
- Release: "bump to <version>, create a release with description notes, attach
  debug and test evidence too"
- Beta report (optional, after release): "write a beta report on your TAM
  experience" (never a gate; never include secrets; `scripts/beta-report.py
  new/check`, template `assets/BETA-REPORT.template.md`).
- Final report (optional, after a TAM loop): "write the final report" (never
  a gate; never include secrets; `scripts/final-report.py build/check`
  collects contract state, meter timeline, gates, open loops, next brief,
  evidence).
- No-prompt / primer: `@the-artifact-method` alone (or with an optional stage
  argument such as `stage 7`) gives the concise TAM primer plus the current
  next step and exact brief (`references/whats-next.md`).

## Lanes (one pipeline, four shapes)

Greenfield, brownfield-fix, brownfield-extension, and legacy single-file. A
lane scales ceremony and sets the contract; it never changes stages or laws.
**MUST READ `references/lanes.md` before classifying a project.** Record the
lane in AGENTS.md, the handoff, and any partition table; a fix that grows new
behavior stops, reclassifies, and amends first. Standard risk tier is the default; Full triggers,
visual-token auto-classification, and the gate matrix live in
`references/lanes.md`. Record tier/classification and any promotion reason in
AGENTS.md/HANDOFF.md. Starting: run Stages 0/1, review `NOTE:` lines, freeze,
copy
`assets/AGENTS.template.md` to `AGENTS.md`, and fill placeholders (`<PROJECT>`,
`<SPEC_FILE>`, `<ANALYZE_CMD>`, `<TEST_CMD>`, `<BUILD_CMD>`, `<OTHER_CMDS>`,
`<UITAP_CMD>` / `<WEBTAP_CMD>`; `<SKILL_DIR>` = installed skill folder). Issue
the one-shot brief only when the contract is FROZEN with no open questions (or
recorded waivers) and both spec gates confirmed PASS. Never ship the first
artifact; never push before the pre-push sweep passes.

**Parallel build (opt-in, single-agent default):** before partitioning work,
**MUST READ `references/parallel-build.md`**. Freeze interfaces and run the
interface preflight (`scripts/scope-check.py PARTITION.json --preflight`)
before fan-out; the harness owns shared surfaces and serial integration.

## Gates & evidence rules

- Zero-issue static analysis is a precondition, not a goal.
- No claim without a receipt: analyzer output, test output, screenshot, or
  checksum. "It works" is not evidence.
- Evidence bundle: numbered screenshots per flow, a test-notes table, raw
  outputs the app produced (byte-verified). CLI projects: golden files, an
  exit-code table, TEST_NOTES.md. A physical-device confirmation is a tracked
  screenshot or `adb` artifact, never prose.
- Distinguish app defects from harness artifacts before fixing anything.
- Stage 3 honesty: emulator or driver runs substitute imperfectly for human
  feel. Record that as an open loop; never call Stage 3 complete on a driver
  smoke alone.
- Record open loops honestly (untested, unmet, unsecured). Metering writes one
  build-time log entry per phase `{phase, wall_clock_s, tokens, requests}` when
  the host exposes usage; otherwise `not metered` is the first-class honest
  value - never estimate. Capture per-gate time with
  `python3 scripts/tam-time.py evidence/gate-times.log --gate-id ID -- CMD...`
  (JSON `{gate, elapsed_s, exit}`, no command arguments, exit propagated).
- Stage 6 includes a hosted-runner CI smoke before public release, catching
  runner drift (deprecated runner setup actions) and generated ignore files
  hiding build wrappers such as `gradlew`/`gradle-wrapper.jar`.
- Host/device hygiene and cache rules: `references/target-bridge.md` (stop
  daemons, kill leaked testers, size AVD/Gradle, `adb shell df -h /data`, warm
  AVDs, one-file corpus staging, never wipe user data; cache invalidation and
  fresh cold-start smoke).
- Stage 9 format is project-defined: mirror the previous release first; if
  none exists, record the format and signing standard in AGENTS.md. Ask;
  never assume the ceremony.
- A frozen contract and empty (or waived) open questions are the precondition
  for Stage 2; re-check at the pre-push sweep.
- Before auto-accepting swarm findings, run `scripts/gate-check.py` on the
  findings file (JSON or markdown table with `id`, `class`, `author`, `gate`,
  `evidence`, `decision` in {auto-accept, fix, defer}); a class no independent
  gate covers is fixed or deferred, never auto-accepted. An executed
  reproduction is a first-class receipt; class coverage still requires
  gate-check. Stage 7 coverage/execution: `scripts/ac-runner.py coverage` and
  `run` (every AC mapped to a flow, manual, or waiver; evidence verified).
- Freeze gates also lint: compound ACs (`and`/`plus`/`;`) warn, flow selector
  labels under `spec/flows/*.json` must appear in the active spec (mark OS
  dialog steps `"_external": true`) or the freeze fails, and decision
  `supersedes:` declarations must point to earlier existing decisions.

## Target bridge (optional, lean)

**MUST READ `references/target-bridge.md` before Stage 6b/7 work** - MCP
wiring, either driver, host hygiene, and parity traps. Drivers: single file,
argparse, exit codes 0/1/2, target-free `selftest`; `scripts/uitap.py`
(Android; `shell` verb/step for adb staging) and `scripts/webtap.py` (web,
Playwright). Both expose `serve`, a persistent JSON-lines loop with
per-request isolation, JSON-only stdout, bad-JSON keep-alive, and EOF
shutdown; `ac-runner.py run` reuses one serve process per run with one-shot
fallback. Read `<driver> --help` for verbs and flags.

## Bundled references (load on demand)

- `docs/STRUCTURE.md` - surface map and invariants.
- `references/whats-next.md` - **MUST READ** at every stage/gate checkpoint and
  on no-prompt invocation: the 15-row next-step table and block shape.
- `references/scribe-protocol.md` - read in full before Stage 0/1 work.
- `references/target-bridge.md` - read before Stage 6b/7 work.
- `references/lanes.md` - lane router; `references/parallel-build.md` -
  partitioning; `references/context-fitting.md` - context states/reset;
  `references/security-axis.md` - security-sensitive projects.
- `references/question-taxonomy.md`, `references/expert-defaults.md`,
  `references/spec-template.md` - Stage 0/1 inputs.
- `scripts/verify-spec-outputs.sh <spec-dir>` - structural verifier, AC/flow
  lint, `--emit-manifest`; `scripts/spec-diff.py [SPEC_DIR] --since N` -
  amendment citation check; `scripts/gate-check.py FINDINGS`;
  `scripts/ac-runner.py`; `scripts/scope-check.py`; `references/spec-schema.json`,
  `references/gate-matrix.json`, `assets/stage-0-1-chat.prompt.md`.

## What NOT to do

- Do not skip Stage 3 or 7; only hands prove behavior.
- Do not auto-accept unless a gate covers that failure class.
- Do not put the spec, decisions, or process in chat prompts instead of files.
- Do not release without the signing-identity ceremony (keystore backup,
  secrets, checksum verification).
- Do not expand scope inside fix rounds.
- Do not build from a DRAFT spec or with OPEN questions outstanding unless
  waived at the Freeze Gate.

## What's next?

At every stage or gate, close with a distinct labelled `## What's next?`
section carrying checkpoint ID, next step, alternatives, exact brief, gate or
receipt, command, and decision citations from `references/whats-next.md`. With
no prompt, give the concise TAM primer plus the current next step and exact
brief. Do not install or invoke a second Stage 0/1 skill; Stages 0/1 are here.
