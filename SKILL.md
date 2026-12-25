---
name: the-artifact-method
description: Runs a spec-driven development pipeline (The Artifact Method, TAM) - a forced-choice interview that freezes a decision-complete spec, then gated build, audit, package, device/browser acceptance, fix and release stages where the human owns the gates. Use when the user says "interview me for a spec", "spec this idea", "draft the spec" or "freeze the spec", asks to build an app from a specification file, or wants TAM stages run on a TAM project. Also use when creating a project's spec, AGENTS.md, release workflow, or device-test evidence. Do not use for ordinary one-off coding tasks outside a spec-driven pipeline.
compatibility: opencode, claude-code, codex, cursor, gemini-cli
license: MIT
metadata:
  audience: artifact-authors
  workflow: spec-driven
  version: 0.10.0
  author: jjjardev
---

# The Artifact Method (TAM)

A complete development lifecycle where a human who does not write most of the
code ships production-grade software by owning four things exclusively:

1. **Intent**: what should exist and why (elicited, not assumed)
2. **Contract**: a normative specification that is the single source of truth
3. **Sequencing**: what happens next, in what order, with what topology
4. **Gates**: checkpoints where work is verified before it advances

Core premise: **a clear enough contract makes implementation a commodity.** The
human's value concentrates at stage boundaries and gates, not in writing code.
TAM has been used in practice on projects for jjjardev — including Monofile,
the first separate-project public case study (`docs/case-study-monofile.md`),
and its successor CubbiFile (`docs/case-study-cubbifile.md`); a fully
independent, metered case study is still owed (§14 of the reference).

**Reference, not required reading:** `The_Artifact_Method.md`, next to this
file, is the full method document, written for the human Artifact Author:
rationale, failure taxonomy, open loops, and the evidence ledger.
This file (SKILL.md) is the operational contract for agents. Consult the
reference on demand: when planning a project's pipeline, when a gate or
auto-accept decision is contested, when diagnosing a failure class, or when
the human asks for the full method. Do not load it for routine stage work.

**Scope today:** the designed and driver-tested path is Android mobile apps built with Flutter.
Web acceptance is exercised at driver level through the bundled Playwright
driver (`scripts/webtap.py`), not yet on a shipped web product. The method and
both drivers are framework-agnostic by design (accessibility-tree driven, with
a coordinate fallback), but iOS and other stacks have not been tested. The
skill is intended to broaden as new case studies are run; treat the current
tooling as Android plus web.

## Pipeline (one pass per shipped version; the loop is mandatory)

| Stage | Name | Actor | Output |
|---|---|---|---|
| 0 | Elicitation | Human + Scribe (this skill) | Interview + drafted spec (decision log) |
| 1 | Contract | Scribe drafts, human freezes | Reviewed, FROZEN spec + acceptance criteria |
| 2 | One-shot build | Builder (main context) | Working app, committed locally, never pushed yet |
| 3 | Hiccup triage | Human uses the app | Obvious defects fixed, no scope growth |
| 4 | Audit swarm | 2 read-only subagents (correctness) | Findings → fix round |
| 5 | Design swarm | 2 read-only subagents (aesthetics) | Findings → polish round |
| 6 | Solo package | Main context | Release candidate: signed artifacts, CI, README, license (not public yet) |
| 6b | Tooling bind | Harness (main context) | Target bridge: mobile-mcp, adb driver, or Playwright web driver (load `references/target-bridge.md`) |
| 7 | Target test | Harness + human | Black-box acceptance + evidence bundle (load `references/target-bridge.md`) |
| 8 | Fix loop | Main context | Diagnosed + fixed defects, re-verified (amendment if the spec is wrong) |
| 9 | Release | Main context | Version bump, tag, CI release, notes, evidence |

Gate order matters: Stage 6 packages a candidate; **Stage 9 is the only public release**, after Stage 7 acceptance. Stages 4/5 read the same axis rules; the "2 subagents" counts are a topology, not a gate.

Gates: pre-push sweep (analyze + tests + secret audit) · CI gate on every
push/PR · release CI (signed, idempotent) · integrity chain (checksums
re-verified by download) · human acceptance. CI and release gates need a git
host; without one, use the local equivalents (full local test suite, locally
signed build, checksum compare against the local artifact).

Roles: **Oracle** = the human owning preferences, scope, and acceptance.
**Scribe** = the Stage 0/1 interviewer/drafter. **Builder** = the main-context
agent doing implementation and fixes. **Swarm** = read-only parallel reviewers.
**Harness** = the tooling and device/browser bridge (drivers, CI, MCP).
**Gate** = the human acceptance authority plus the evidence it reviews.

## Stages 0/1: the Scribe

**MUST READ `references/scribe-protocol.md` in full before any Stage 0/1
work** — before Round 1, before drafting, at review, and at freeze. Do not
run the interview from memory or from this stub. The protocol there covers
the modes, the interview loop, drafting, the review loop, and the Freeze
Gate; the three outputs are `spec/spec.md`, `spec/decisions.md`, and
`spec/open-questions.md`. It refers to `references/question-taxonomy.md`,
`references/expert-defaults.md`, and `references/spec-template.md` as it goes.
No-install chat equivalent: `assets/stage-0-1-chat.prompt.md`.

## Laws

1. Context Law: swarm for read-mostly analysis; solo for stateful,
   irreversible work (deploy, release, secrets). If the harness has no
   subagents, run the audit and design passes sequentially in one context
   and say so; the law is about mutex safety, not agent count. Pick the
   context state on purpose (cold for review, grounded for implementation);
   after three failed fixes or growing workarounds, write the verified state
   to files and reset (`references/context-fitting.md`).
2. Sequencing Law: correctness → design → package → test → fix → release.
   Never polish pre-audit code, and never publish before acceptance.
3. Gate Law: auto-accept agent output only when an independent gate is strong.
   A gate only covers the failure classes it was built for; check coverage
   first. A finding's own author is not a gate.
4. Artifact Law: context lives in files (spec, AGENTS.md, skills). A prompt
   longer than two sentences is a smell — except swarm tasking briefs, which
   need axis + scope + output format (~10 lines) to partition work without
   overlap; that is tasking, not a spec smuggled into a prompt. Artifacts
   accumulate too: index and archive stage histories periodically — an
   ever-growing history wall in AGENTS.md is context tax on every session.
5. Freeze Law: the contract is frozen before Stage 2 and before release.
   Amendments are deliberate and attributed; a build never starts from a draft.
   Before re-freezing, `scripts/spec-diff.py --since <last>` must show the
   amendment cited by a normative statement.
6. Stop Law: a stage ends when its axis is settled, not when output stops.
7. Ownership Law: the human owns product decisions: brand, license, scope,
   acceptance.

**Oracle override.** The human may explicitly waive any stage or law for a
specific step (skip a gate, push before acceptance, rename mid-fix). The
waiver is deliberate and attributed like a freeze waiver: state it and its
reason in the project notes or release notes. Agents never invent one —
an unrecorded bend is a violation, a recorded override is the process
working as owned.

## Briefs (canonical short form; keep them pointer-length)

- Elicitation: "interview me for a spec: <idea>". Answer the forced-choice
  rounds, clear `NOTE:` annotations, and freeze. The Scribe writes
  `spec/spec.md`, `spec/decisions.md`, `spec/open-questions.md`.
- One-shot: "create this application from <SPEC>; do not push it yet"
- Audit swarm: "scan the codebase for anomalies/bugs/needed adjustments; use 2
  read-only subagents". Partition axes explicitly in the brief (scope +
  output format, ~10 lines) and deconflict lenses that overlap in practice
  ("design: UX only — ignore code-level wrongs except as a cross-reference")
  so two agents don't independently file the same finding. Demand findings
  in gate-check-ready shape directly in the brief (see Gates below) —
  reformatting prose findings mid-flow is where the gate gets skipped.
  For projects touching privacy, files, credentials, network/auth, signing,
  or supply chain, dedicate one lens to the security axis
  (`references/security-axis.md`, loaded on demand; Method §5 Gates is its
  checklist floor). If the owner waives the
  swarm, record the waiver (Oracle override) and name the substitute
  independent gates — self-review is not one.
- Design swarm: "review the design/UI/UX for where it can be better overall;
  use subagents" (same schema/deconfliction rules as the audit brief; the
  comment rule applies too: flag narration, commented-out code, and
  changelog-in-comments, keep why/invariants/traps)
- Target test: "start testing the app" (load `references/target-bridge.md` first)
- Fix: "diagnose and fix it" (with the user-observed symptom)
- Release: "bump to <version>, create a release with description notes, attach
  debug and test evidence too"
- No-prompt / primer: `@the-artifact-method` with no brief (or with an optional
  `stage 7` argument) concisely explains TAM and states the current next step
  and exact brief; see `references/whats-next.md`.

## Lanes (one pipeline, four shapes)

Greenfield (no artifact), brownfield-fix (existing artifact, no new behavior), brownfield-extension (existing artifact + new behavior), and legacy single-file specs (old dated in-place amendment form). A lane scales ceremony and sets what the contract is; it never changes the stages or laws. **MUST READ `references/lanes.md` before classifying a project.** The lane is recorded in AGENTS.md, the handoff, and any parallel partition; a fix that grows new behavior stops, reclassifies as an extension, and amends before building.

Starting (any lane): run Stages 0/1 with this skill ("interview me for a spec: <idea>"; compressed by stakes for brownfield), review the draft with `NOTE:` lines, and freeze. It writes `spec/spec.md`, `spec/decisions.md`, and `spec/open-questions.md` (no-install alternative: `assets/stage-0-1-chat.prompt.md`). Keep the spec at `spec/spec.md`; it is the asset. Copy `assets/AGENTS.template.md` to the repo root as `AGENTS.md` and fill the placeholders (`<PROJECT>`, `<SPEC_FILE>`, `<ANALYZE_CMD>`, `<TEST_CMD>`, `<BUILD_CMD>`, `<OTHER_CMDS>`, `<UITAP_CMD>` / `<WEBTAP_CMD>`; `<SKILL_DIR>` = the installed skill folder). Issue the one-shot brief only when the contract is FROZEN with no open questions (or recorded waivers) and the Freeze Gate's `verify-spec-outputs.sh` PASS is confirmed, not just the status line. Never ship the first artifact; never push until the pre-push sweep passes.

**Parallel build (opt-in, single-agent default):** before partitioning work across subagents, **MUST READ `references/parallel-build.md`** (proposers/integrator model, partition gate, scope receipts via `scripts/scope-check.py`).

## Gates & evidence rules

- Zero-issue static analysis is a precondition, not a goal.
- No claim without a receipt: analyzer output, test output, screenshot,
  checksum. "It works" is not evidence.
- Evidence bundle for device runs: numbered screenshots per flow, a test-notes
  table, raw outputs the app produced (e.g. saved files, byte-verified).
- Distinguish app defects from harness artifacts before fixing anything.
- CLI projects: no device profile; the evidence bundle is golden files, an
  exit-code table, and TEST_NOTES.md.
- Record open loops honestly (what was not tested, not metered, not secured).
  Where the host exposes metering, record per-stage token/time spend in the
  evidence bundle (Method §11 template); "not metered" is the honest entry
  when it doesn't.
- Stage 9 format is project-defined: mirror the previous release's asset
  set, naming, and signing first — if none exists, record the chosen format
  in AGENTS.md at first release, including which signing standard the
  project uses (release-signed, or standardized debug where that is the
  project's established practice). Ask; never assume the ceremony.
- Build hygiene on small hosts: stop build daemons after compiles (e.g.
  Gradle `--stop`; bracket patterns like `[G]radleDaemon` for `pkill`) and
  verify none survive an interrupted build; reuse built artifacts instead
  of rebuilding unchanged code.
- A frozen contract and empty (or waived) open questions are the precondition
  for Stage 2; re-check them at the pre-push sweep.
- Before auto-accepting swarm findings, run `scripts/gate-check.py` on the
  findings file (JSON list or markdown table; each finding needs `id`,
  `class`, `author`, and `decision` ∈ {auto-accept, fix, defer} — see its
  `--help`; it finds the matrix via `$TAM_REFERENCE`, `./`, `../`, or
  beside the script (`references/gate-matrix.json`), or pass `--matrix <file>`): a
  finding whose class no independent gate covers is fixed or deferred,
  never auto-accepted. An executed reproduction (a failing test or flow
  rerun on the same target, recorded as evidence) is a first-class gate
  receipt in its own right — stronger than a class lookup; gate-check
  remains the required check when auto-accept rests on class coverage
  rather than execution. Stage 7 coverage is likewise mechanical where
  flows exist: `scripts/ac-runner.py coverage` (every AC mapped to a flow,
  manual, or waiver) and `run` (executes flows, verifies evidence).
- Gate-check-ready finding shape (demand it verbatim in swarm briefs;
  markdown tables with these headers are accepted directly, no JSON
  reformatting needed): columns `id | class | author | gate | evidence |
  decision`, e.g. `F1 | Omission | audit-swarm-1 | Stage 3 use | test
  output | fix`.

## Target bridge (optional, lean)

**MUST READ `references/target-bridge.md` before Stage 6b/7 work** — MCP
wiring, either driver, or any flow/evidence run. It carries the mobile-mcp
config, the shared single-file driver contract (`scripts/uitap.py` Android,
`scripts/webtap.py` web), and the same-verb parity traps. For verbs and
flags, agents read `<driver> --help`.

## Bundled references (load on demand)

- `references/whats-next.md` — **MUST READ** at every stage/gate checkpoint and
  on no-prompt invocation: the 15-row next-step decision table, condition
  precedence, and the `## What's next?` block shape.
- `references/scribe-protocol.md` — **read in full before any Stage 0/1 work.**
- `references/target-bridge.md` — **read before Stage 6b/7 work.**
- `references/lanes.md` — read before classifying a project (lane router).
- `references/parallel-build.md` — read before partitioning work across subagents.
- `references/context-fitting.md` — read when choosing a context state or resetting.
- `references/question-taxonomy.md` — read before composing the first batch.
- `references/expert-defaults.md` — read before Round 1.
- `references/spec-template.md` — read at drafting time.
- `references/security-axis.md` — sustained security practice; load for the
  Stage 4 security lens when the project touches credentials, files,
  network/auth, untrusted content, signing, or supply chain.
- `scripts/ac-runner.py` — Stage 7 AC coverage/execution: maps spec §7
  acceptance criteria to flows (or manual/waived) and runs them with
  evidence verification.
- `assets/stage-0-1-chat.prompt.md` — no-install Stage 0/1 chat edition.
- `scripts/verify-spec-outputs.sh <spec-dir>` — structural check of the three
  outputs (prose normative statements outside the checked forms are the
  Scribe's manual audit, not this script's; the `--emit-manifest` shape is
  `references/spec-schema.json`).
- `scripts/gate-check.py FINDINGS` — refuses auto-accept when no independent
  gate covers a finding's class.
- `scripts/spec-diff.py [SPEC_DIR] --since N` — amendment citation check
  before re-freeze (Stage 8).

## What NOT to do

- Do not skip Stage 3 or 7, only hands prove behavior.
- Do not auto-accept unless a gate covers that failure class.
- Do not put the spec, decisions, or process in chat prompts, artifacts.
- Do not release without the signing-identity ceremony (keystore backup,
  secrets, checksum verification).
- Do not expand scope inside fix rounds.
- Do not start Stage 2 from a DRAFT spec or with OPEN questions outstanding
  (unless waived at the Freeze Gate).

## What's next?

At every stage or gate, close with a distinct labelled `## What's next?`
section derived from `references/whats-next.md`; with no prompt, give the
concise TAM primer plus the current next step and exact brief.
- Do not install or invoke a second Stage 0/1 skill; Stages 0/1 are here.
