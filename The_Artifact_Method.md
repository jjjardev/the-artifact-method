# The Artifact Method
## A Working Reference for Spec-Driven, Human-Orchestrated AI Software Development

**Version:** 0.10.1
**Date:** 2026-12-26
**Practice:** used on jjjardev's projects; the separate-project public case studies (Monofile, `docs/case-study-monofile.md`, and its successor CubbiFile, `docs/case-study-cubbifile.md`) are published — an independent, fully metered one is still owed
**Owner / author:** jjjardev. The repository was created by jjjardev in the GitHub web UI, and TAM is authored by jjjardev.
**Author role:** the human directing the work is the **Oracle** (also called the Artifact Author); §3 is the source for every role name.

---

## TL;DR

> A human who does not write most of the code ships production-grade software by
> owning exactly four things: **intent** (what and why), **contract** (a frozen
> spec), **sequencing** (what runs in what order, with what topology), and **gates**
> (where work is verified). Everything else is delegated to AI agents.
>
> **Pipeline:** elicit decisions → freeze spec → one-shot build → hands-on triage
> → two read-only swarm rounds of 2 subagents each (correctness, then design)
> → solo package (release candidate) → bind a device bridge → black-box device test with an evidence
> bundle → fix loop → re-release. The pipeline is a loop; defects after shipping
> re-enter at fix.
>
> **Laws that do the work:** swarms for reading, solo for shipping; never polish
> pre-audit code; auto-accept only what a gate covers; context lives in files, not
> prompts; the human owns every decision with no deterministic answer.
>
> **Evidence:** TAM is developed with TAM (self-hosted case: this repo) and
> used on jjjardev's projects. An independent, metered case study is still to
> be written; §14 holds the anchors.
>
> **Limits:** no independent published case study yet (Monofile and CubbiFile are
> same-author, §14); the security axis is specified
> (`references/security-axis.md`) but not yet piloted (§13); auto-accept
> is a judgment call. See §13.
>
> **Scope today:** Android mobile apps built with Flutter, the designed and
> driver-tested path, plus web acceptance through the bundled Playwright driver
> (driver-level smoke run only, see §13). The drivers and the method are framework-agnostic by
> design; other stacks are untested and are the intended expansion.
>
> **Stage 0/1 engine:** the method is harness-agnostic. Stages 0/1 are built
> into `the-artifact-method` skill (since v0.5.0): the Scribe interview and Freeze Gate
> produce the same three files, directly consumed by Stage 2. The bundled
> `assets/stage-0-1-chat.prompt.md` is the no-install fallback.
>
> **Audience:** written for the human Artifact Author. Agents execute from
> SKILL.md and consult this reference on demand.

## Terminology

Use these terms consistently across `SKILL.md`, `README.md`, `CONTRIBUTING.md`,
templates and this reference (D163).

- **Oracle**: the human who owns intent, scope, brand, license and gates.
- **Artifact Author**: the Oracle in the role of authoring the specification.
- **Scribe**: the Stage 0/1 interviewer and contract drafter.
- **Builder**: the main-context agent implementing and fixing the artifact.
- **Swarm**: read-only parallel reviewers (audit for correctness, design for aesthetics).
- **Harness**: the tooling and device/browser bridge (drivers, CI, MCP).
- **Gate**: the human acceptance authority plus the evidence it reviews.
- **Lane**: the shape of the pipeline for a project's state (greenfield, brownfield-fix, brownfield-extension, legacy single-file).
- **Checkpoint**: a stage boundary or numbered phase gate where the next step is suggested.
- **Receipt**: verifiable evidence for a claim — command output, test result, screenshot or checksum.
- **SWEEP**: the single pre-push step list in `maintainer/make_release.py`.
>
> **Map:** start §1 what · §3 roles · §4 pipeline · §5 stages · rules §2
> philosophy, §6 laws · use §7 failure taxonomy, §8 requirements, §9
> anti-patterns, §10 templates, §11 costs, §12 kit · status §13 open loops,
> §14 fact ledger, §15 when not to use this method.

---

## 1. What This Method Is

The Artifact Method is a complete software development lifecycle in which a human
who does not write most of the code ships production-grade software by owning four
things exclusively:

1. **Intent**: what should exist and why (elicited, not assumed)
2. **Contract**: a normative specification that is the single source of truth
3. **Sequencing**: what happens next, in what order, with what topology
4. **Gates**: the checkpoints at which work is verified before it advances

Everything else, implementation, review passes, deployment mechanics, tooling
evaluation, device testing, polish, is delegated to AI agents. The method's
core premise:

> **A clear enough contract makes implementation a commodity. The residual human
> value concentrates at stage boundaries and verification gates, not in the
> writing of code.**

Note the tension: races, gesture over-trigger, and layout occlusion are still
caught by hands-on use, not by the contract (§7). So read this as "implementation
is cheap to regenerate and verify", not "the first build is correct".

**In practice.** TAM has been used to build and upgrade projects for jjjardev,
including this repository, which is developed with the method (a self-hosted
case; see §14). For a separate project, this reference records anchors only
when published; the independent write-up is what remains.

---

## 2. Philosophy

1. **Spec first, code second, always.** The specification is the durable asset;
   code is a regenerable byproduct of the spec.
2. **Artifacts carry context; prompts point at them.** Never write a long prompt
   when a file can hold the context. The prompt is a pointer, the artifact is
   the semantics.
3. **Truth before beauty.** Correctness stages precede design stages. Never
   polish surfaces that may still change.
4. **Swarms for breadth, solo for depth.** Parallel agents for independent,
   read-mostly analysis; a single context for sequential, stateful, irreversible work.
5. **Verify at gates, not per-finding.** Auto-accept agent output when, and only
   when, a cheap, strong verification gate stands behind it. Confidence to
   auto-accept is purchased upstream by gate quality.
6. **The human decides what to do next; agents decide how.** Every decision that
   lacks a deterministic answer is human-owned. Every task that has one is delegated.
7. **Reality adjudicates the spec, not the author.** Post-ship defects are spec
   deltas waiting to be written. The pipeline is cyclic, not terminal (§4).

---

## 3. Roles

| Role | Actor | Owns |
|---|---|---|
| **Oracle** (a.k.a. Artifact Author / Author) | Human | Preferences, tradeoffs, the "whatever is best" delegations, final acceptance |
| **Scribe** | AI (interviewer) | Elicitation, forced-choice questions, expert-default proposals, spec drafting |
| **Builder** | AI agent (main context) | One-shot generation, sequential fixes, deployment mechanics, polish |
| **Swarm** | AI subagents (2+ parallel) | Read-mostly audits: correctness and design critique |
| **Harness** | AI tooling + device tooling | `analyze`/tests, pre-push sweep, CI workflows, MCP device bridge, black-box device runs |
| **Gate** | Human + AI tooling | Accept/reject checkpoints; only hands prove behavior |

In a solo run the six roles collapse: Swarm is the Builder's read-only subagents, Harness is its tooling, and Gate is the human accepting the evidence.

---

## 4. The Pipeline

The pipeline is **cyclic**: every release that surfaces a defect re-enters at the
fix stage and exits through release again. Monofile's full traversal is
recorded in `docs/case-study-monofile.md`; its successor CubbiFile's rebrand,
brownfield fix round and public `v1.0.0` release are in
`docs/case-study-cubbifile.md`.

```
PHASE (one per shipped version)

STAGE 0  Elicitation     Human ⇄ AI interview → decision log
STAGE 1  Contract        Normative spec with acceptance criteria
STAGE 2  One-shot        Builder generates the entire app
STAGE 3  Hiccup triage   Human uses the app; obvious defects fixed
STAGE 4  Audit swarm     2 subagents, read-only, correctness axis
STAGE 5  Design swarm    2 subagents, UI/UX/taste axis
STAGE 6  Solo package    Deployment, CI, branding, license; release candidate, not public
STAGE 6b Tooling bind    Target-test harness selected and wired (MCP/adb/Playwright)
STAGE 7  Target test     Black-box acceptance on device or browser; evidence captured
STAGE 8  Fix loop        Defects → diagnosis → fix → re-verify (back to 7 if needed)
STAGE 9  Release         Version bump, tag, CI artifacts, release notes, evidence bundle (the public release)

GATES (cross-cutting): pre-push sweep · CI gate · release CI · integrity
chain — specified under Stage 9 / Gates in §5 below.
```

Stages 4, 5, and 7 are **swarm/harness rounds**; stages 6, 6b, 8, and 9 are
**solo** (stateful, irreversible, credential-adjacent).

---

## 5. Stage Specifications

### Stage 0, Elicitation
Stage 0 runs with **this skill's built-in Scribe protocol**
(`references/scribe-protocol.md`, loaded via SKILL.md's MUST-load stub), with
`assets/stage-0-1-chat.prompt.md` as the no-install chat
edition (paste it into any chat AI). The Oracle arrives
with an idea, not a document, and leaves with a decision log and a drafted
specification.

The built-in protocol (merged from `artifact-spec` v0.1.3 since skill v0.5.0)
encodes the loop below: forced-choice rounds of 15–30 questions with exactly
one expert default on decision questions (pure-taste questions carry none),
a weighted "context completeness" meter recomputed
every round, halt-and-resolve on contradictions, and hard caps of 6 rounds /
90 questions. The heavy content lives in the bundled `references/`:
`question-taxonomy.md` (groups and weights), `expert-defaults.md` (defaults and
deference), `spec-template.md` (spec structure), `scribe-protocol.md` (the
interview protocol itself; SKILL.md carries a MUST-load stub), and
`target-bridge.md` (MCP wiring and driver parity traps). It writes three files —
`spec/spec.md`, `spec/decisions.md`, `spec/open-questions.md` — and freezes only
when no OPEN items remain or each has a recorded waiver.
`scripts/verify-spec-outputs.sh <spec-dir>` checks their structure. With
neither the installed skill nor file access, the chat edition above is the
same loop for a general-purpose chat AI: seed → forced-choice rounds →
draft against the Stage 1 structure below.

**Brownfield lane.** When the target already exists and the work is fixing
what's broken, do not fabricate a Stage 0/1 ceremony. The contract is the
audit findings plus the existing test suite pinned as acceptance: run
Stages 4/5 on the current code, treat each reproduced finding as a scoped
fix item, verify with Stage 7 flows. Freeze Law governs new builds;
brownfield fixes cite the finding/repro instead of a decision number. Work
that grows new behavior re-enters at Stage 0/1. On legacy single-file specs
(dated in-place amendments), amendment discipline stays manual and the
layout scripts (`verify-spec-outputs.sh`, `spec-diff.py`) are N/A unless the
spec migrates to the three-file layout — say so rather than forcing it. A
compressed amendment (a few forced-choice questions as dated, numbered
decisions in the existing spec) is the sanctioned brownfield form; scale
ceremony to stakes.

The interviewer's job is to surface contradictions in the Oracle's answers
(e.g., "keep it simple" vs. "full feature matrix", resolved via a
simple/advanced mode toggle).

**Output:** `spec/decisions.md` (numbered, append-only), `spec/spec.md` (the
drafted normative specification), and `spec/open-questions.md` (unresolved
items). Every later stage traces authority to them; Stage 1 is the review and
freeze.

**Session practice (the operative details live in `references/`).** The
interview runs in one of four lanes (greenfield, brownfield-fix,
brownfield-extension, legacy single-file; `references/lanes.md`), which sets the
entry and how much ceremony the stakes earn. Before every freeze the Scribe
shows a chat-only non-normative abstract and logs the Oracle's confirmation,
then runs the cold spec review: a fresh reviewer's first pass, followed by
disposition rounds in the same session until no blocker or major remains (cap
3, Oracle may extend; `references/scribe-protocol.md`). Findings and
dispositions stay in a file next to the spec. Long sessions carry state in
`HANDOFF.md` (read at start, verify the hash, write at gates) and follow the
context-fitting rules (cold for review, grounded for implementation; reset
after three failed fixes). When work fans out, the opt-in parallel build lane
(`references/parallel-build.md`) applies: the harness owns the skeleton and
shared surfaces, subagents get declared write scopes, and receipts prove the
partition.

### Stage 1, The Contract (Normative Specification)
The spec must contain, at minimum:
- Goals and **explicit non-goals** (scope discipline is a feature list of refusals)
- Data model with field-level detail (types, limits, defaults)
- Normative format rules written in *must* language (e.g., "UTF-8,
  comma-delimited, RFC 4180 quoting, CRLF" — an illustrative rule, not a
  product-specific citation)
- An **error-handling matrix**: scenario → detection → behavior
- Architecture sketch and storage model
- A **locked decisions log** (the "whatever is best" resolutions, attributed)
- **Acceptance criteria**: a numbered, pass/fail checklist written *before* code
  exists. This is the contract's enforcement clause and the final gate's script.
- Performance targets and design conventions (the template's §§8–9: formats,
  naming, visual tokens where applicable) — see `references/spec-template.md`
  for the exact section order the verifier expects.

**Rule:** the spec is frozen before Stage 2 and before release; a build never
starts from a draft. The built-in Freeze Gate (`references/scribe-protocol.md`) produces
this state: open questions empty or each explicitly waived in a recorded
decision. If reality contradicts a frozen spec, the spec is amended
deliberately, never silently, and the amendment is recorded as a new decision
next to a spec diff in the same revision.

### Stage 2, One-Shot Build (The Entry Ritual)
The ritual is deliberately minimal. Short brief (canonical forms in SKILL.md
§"Briefs"):

> "create this application from <SPEC>; do not push it yet"

The artifact carries the semantics; the prompt is a pointer.
**Do not push yet**: the first artifact is never the shipped artifact. The
Builder may work in milestones internally; the Author's jobs during Stage 2 are:
keep the spec reachable, set permission rules, wait.

### Stage 3, Hiccup Triage
- The Author **uses the app by hand**. Hiccups are felt, not read.
- Fix obvious defects in the main context. What this stage is built to catch:
  missing controls, queue collisions, false-conflict dialogs, mislabeled
  fields, and undo reverting the wrong action. Record each one in the project
  notes when observed.
- Do not expand scope here. Fix, don't feature-add.

### Stage 4, Audit Swarm (Correctness)
- **Topology:** 2 subagents, read-mostly, parallel.
- **Security lens:** for projects that touch privacy, files, or credentials,
  one lens runs the security checklist under Gates.
- **Brief:** the canonical audit-swarm brief in SKILL.md §"Briefs".
- **Findings handling: auto-accept.** Findings may pass straight to the Builder
  only when a gate covers their failure class (§5 matrix, §2 principle 5). Do
  not copy auto-accept without copying the gate; record each accepted class in
  the project notes.

### Stage 5, Design Swarm (Aesthetics)
- Same topology, different axis. **Brief:** the canonical design-swarm brief
  in SKILL.md §"Briefs".
- Runs **only after** correctness is settled. Polish on moving code is wasted.
- Typical outcomes: theme tokens consolidated, undo handles introduced, gesture
  hints added, explicit verdicts where the UI was ambiguous, accessibility
  semantics, and icon/brand unification. Record the actual outcomes in the
  project notes.
- **Behavior-changing design findings** (new undo semantics, gesture changes)
  get a lightweight correctness re-check (analyze + tests + one Stage 7 flow)
  before Stage 6. Purely presentational changes do not.

### Stage 6, Solo Package (Release Candidate)
Deployment and polish run in the **main context, no subagents.** Decision rule:
*use the main context when the task is obvious and sequential*, deployment is
stateful, irreversible, and credential-adjacent; polish requires a single
authorial voice. The Builder may initiate **deployment mechanics** (CI guards,
signing, packaging) here; any **product-level** change goes through an
amendment decision and re-freeze (Freeze and Ownership Laws), not Builder
initiative. This stage produces a release candidate; Stage 9 is the public
release.

What Stage 6 typically produces (all in the main context):
- Release signing: a keystore generator (PKCS12, RSA, long validity, random
  password; keystore and `key.properties` gitignored; CI secrets restore the
  same key).
- A release build script: the packaged artifacts plus a `SHA256SUMS` file.
- Brand assets, README, license, and `.gitattributes`.
- Optimizations found by build failure, not design: tune the toolchain's
  memory limits to the host and commit the tuning.
- Workflow fixes discovered in CI: guard steps that touch `secrets` with a
  shell check rather than a step-level `if`, and make release creation
  idempotent.

### Stage 6b, Tooling Bind (Device-Test Harness)
New stage, established by observed need: after releasing, there was no way for
the agent to *see* the app. The Bind stage evaluates and wires the device bridge.

Evaluation (both read-only, no install of the rejected option): **Maestro**
rejected as heavy for this need (bash installer into `~/.maestro`, Java, PATH
edits, Cloud upsell — a test *framework* when the need was agent *hands*);
**mobile-mcp** chosen on leanness grounds (the Author's explicit priority):
`npx` install, device control/tap/type/logcat tools, telemetry opt-out via
one env var. Verified after binding: server handshakes, target device is
addressable. Operative config (pinned version, startup timeout, telemetry
off) lives in `references/target-bridge.md` — the canonical copy.

Honest limitation recorded at bind time: the running session could not use
the newly bound MCP tools (they load at session start), so the first Stage 7
run used a purpose-written **adb + uiautomator driver** (`uitap.py`, since
bundled with its own screenshot/text/clear/key/swipe verbs; Android-only,
framework-agnostic). Both paths are intended to be interchangeable; equivalence has not
yet been re-verified end-to-end (the MCP path remains unexercised, §13).

Web targets bind the same stage to `scripts/webtap.py`, a Playwright driver
with the shared contract (one file, exit codes 0/1/2, browser-free selftest):
storage-state session, `flow` runner, explicit `--dialog
accept` for `confirm()`-gated submits, and a raw `http` verb for status-level
checks (e.g. a CSRF-less POST expecting 419) — full contract in
`references/target-bridge.md`. Exercised at driver level against a local
smoke app, not yet against a shipped web product; see §13.

### Stage 7, Target Test (Black-Box Acceptance)
- Method: install the build on a device or browser, walk every acceptance
  criterion black-box through system UI, not in-app test hooks.
- Evidence bundle: numbered screenshots per flow, a `TEST_NOTES.md` flow → result
  table, and raw outputs the app produced (byte-verified). Record the device or
  browser under test.
- Coverage is driven by the spec's acceptance criteria; never claim coverage of
  flows that were not walked. `scripts/ac-runner.py` mechanizes this:
  `manifest` extracts §7 ACs, `coverage` checks every AC has a flow (or a
  declared manual/waived outcome), `run` executes the flows and verifies
  each evidence `index.json` before calling an AC passed.
- Findings: separate app defects from harness artifacts before entering the fix
  loop (§7, Harness hazards).

### Stage 8, Fix Loop
- The Author reports the observed symptom; the Builder diagnoses before fixing.
- **Amendment check first:** if the defect contradicts the frozen spec, write an
  amendment decision, diff the spec, and re-freeze before the fix
  (`scripts/spec-diff.py --since <last>`). Otherwise fix only the defect, with
  no scope growth inside the round.
- Re-verification repeats the same black-box flow on the same target.
- **Regression mandate:** every fix adds a test that reproduces the field defect
  before the fix is trusted.

### Stage 9, Release
- The release format is project-defined: mirror the previous release's
  asset set, naming, and signing first (download the last release and match
  it); if none exists, record the chosen format in AGENTS.md at first
  release. Ask which signing standard the project uses — release-signed, or
  standardized debug where that is the established practice — never assume
  the ceremony.
- Bump the version, tag, let CI build signed artifacts, write release notes,
  attach the evidence bundle, and publish `SHA256SUMS`.
- Re-verify the integrity chain by downloading a published artifact and
  comparing its SHA-256 against the published file.

### Gates
- **Pre-push sweep** (solo): zero-issue analyzer, full test suite,
  unused-dependency removal, secret and ignore-file audit. The push is the
  payment; the sweep is the price.
- **CI gate**: analyze + tests on every push and PR; pin the toolchain.
- **Release CI**: tag-triggered; restores signing material from secrets
  (debug-signed fallback with a warning when absent), builds signed artifacts,
  publishes notes, and skips creation if the release exists (idempotence guard).
- **Integrity chain**: checksums published with every release and re-verified by
  download-and-compare after publishing.
- **Human acceptance**: hands-on Stage 7 walk; physical-device walks are
  recorded in the Monofile and CubbiFile case studies.

**Security checklist** (swarm lens for projects that touch privacy, files,
or credentials):

- Permission surface: dump the release manifest, verify each permission is
  deliberate; a local-only app should have zero network permissions, verified
  on the signed artifact.
- Backup and export: auto-backup off, or extraction rules that exclude
  secrets (`allowBackup=false` where applicable).
- Exported components: every exported activity, provider, receiver, and
  service justified.
- Secret handling: keystores and credentials gitignored, absent from CI
  logs, backed up off-machine.
- Storage boundaries: app-internal databases, SAF-scoped file access, no
  broad storage permission.
- Lockout behavior: throttled, fail-closed (e.g. a PIN cooldown).

**Gate-to-failure-class matrix** (which gate covers which class from §7,
the working basis for auto-accept): the matrix is data,
`references/gate-matrix.json`, read by `scripts/gate-check.py` (a markdown
table passed with `--matrix` still parses). The rule it encodes:

Auto-accept a swarm finding only when an **independent** gate lists its class.
A finding's own author is not a gate, and "looks obviously fine" is not one
either: record the evidence (test output, reproduced flow, screenshot) that
justifies the accept. An executed reproduction (failing test or flow rerun
on the same target) is a first-class gate receipt — stronger than a class
lookup; `scripts/gate-check.py` mechanizes the class-coverage check over a
findings file when no execution evidence exists.

---

## 6. The Laws (Decision Rules)

These are §2's philosophy turned into decision rules; the terse operative form agents follow is in `SKILL.md` §"Laws". This section is the rationale, not a second rulebook.

1. **The Context Law.** Solo context for obvious, sequential, stateful,
   irreversible work (deploy, polish, integration). Swarm for independent,
   read-mostly, parallel-safe analysis (audits). If parallel agents would touch
   the same mutable state, it is a solo task. Pick the context state on
   purpose (cold for review and spec checks, grounded for implementation), and
   after three failed fixes, growing workarounds, or rationalizing a failing
   case, write the verified state to files and reset rather than pushing on
   (`references/context-fitting.md`).
2. **The Sequencing Law.** Correctness → design → package → test → fix →
   release. Never reorder, never polish pre-audit code, never publish before
   acceptance. The sequence is a
   cycle, not a line.
3. **The Gate Law.** Verification happens at checkpoints (analyzer, tests,
   pre-push sweep, CI, device), not at per-finding triage. Auto-accept is the
   reward for building strong gates, not a shortcut around them. Corollary from
   evidence: a gate only covers the failure *classes* it was built for; check
   class coverage before auto-accepting (§13).
4. **The Artifact Law.** Context lives in files (spec, AGENTS.md, skills), not
   in prompts. A prompt longer than two sentences is a smell: something should
   have been an artifact. Exception: swarm tasking briefs need axis + scope +
   output format (~10 lines) to partition work without overlap — that is
   tasking, not a spec smuggled into a prompt.
5. **The Freeze Law.** The contract is frozen before Stage 2 and before
   release; a build never starts from a DRAFT spec or with OPEN questions
   outstanding. The built-in Freeze Gate (`references/scribe-protocol.md`) is the
   mechanism. Amendments are deliberate, attributed, and re-frozen; no release
   ships from an unfrozen contract. Formalized after a field fix: amendment,
   then spec diff, then a new frozen revision, recorded next to the release it
   produced.
6. **The Stop Law.** A stage ends when its axis is settled, not when output
   stops. Audit ends when findings dry up; polish ends at "would ship this."
7. **The Ownership Law.** The human owns every decision without a deterministic
   answer: what to build, in what order, when it's done, what it becomes
   (product-level calls like brand and license are human-only).

**Oracle override.** The human may explicitly waive any stage or law for a
specific step. The waiver is deliberate and attributed like a freeze waiver:
stated with its reason in the project notes or release notes. Agents never
invent one — an unrecorded bend is a violation, a recorded override is the
process working as owned.

---

## 7. Failure Taxonomy (classes and mitigations; Monofile instances in `docs/case-study-monofile.md`)

### Application defects

| Class | Typical instance | Caught by | General mitigation |
|---|---|---|---|
| Omission | A required control absent from the first build | Stage 3 | Hands-on use; acceptance criteria enumerate every screen element |
| Concurrency/race | Queue collision or undo reverting the wrong action | Stage 3 / audit reports; gate is a deterministic test or Stage 7 reproduction (§5 matrix) | Scope undo to a handle |
| Over-strict validation | Unknown metadata treated as a conflict | Stage 3 | "Forgiving and loud" spec language; compare component-wise, tolerate unknown |
| Labeling/UX drift | A field or action is mislabeled | Stage 3 | Hiccup triage + design swarm |
| Gesture over-trigger | A destructive swipe fires on a short drag | **Stage 7** | Raise thresholds; confirmation gate for destructive gestures |
| Layout occlusion | Floating chrome covers the last row | **Stage 7** | Reserve list bottom padding where floating chrome lives |
| Harness complacency | Agent reading own output calls it done | Prevented | Never skip Stage 3/7, the Author must *feel* the app |
| Context loss on long tasks | Milestone drift on a long build | — | Milestone large builds; swarm topology for breadth |
| Environment OOM | Toolchain heap exceeds host memory | CI/build | Tune toolchain memory to host; commit the tuning |
| Stale source metadata | A fix lands but the repo's recorded source/metadata still describes the old behavior | Repository regression test after the field fix | Fix the field, then pin it with a regression test (§5 matrix) |

### Harness hazards (not app defects; recorded so future runs skip them)

| Hazard | Observed instance | Workaround |
|---|---|---|
| Accessibility persistence | uiautomator's accessibility connection keeps Flutter snackbars from auto-dismissing; they overlay bottom buttons | Dismiss by swipe before tapping under them; judge snackbar timing only on a clean device |
| `pkill` self-match | `pkill -f "gradle"` matched and killed its own shell twice | Bracket pattern: `pkill -f "[G]radleDaemon"` |
| Substring label matching | Driver "click Allow" hit the dialog *title* containing the button word | Tap by explicit bounds for such dialogs, or use `--exact` |
| Coordinate drift | Keyboard show/hide moves fields between dump and tap | Re-dump after every keyboard transition; prefer text-entry + focus traversal (TAB) over tapping fields |

---

## 8. Skill Requirements (Honest)

You do **not** need: syntax fluency, framework memorization, or the ability to
write any of the code.

You **do** need:
- **Spec judgment**: knowing what you want well enough to answer forced-choice
  questions, and recognizing when to delegate ("whatever is best")
- **Context intuition**: the Context Law applied without hesitation
- **Gate discipline**: actually running the sweeps, actually pushing only after
- **Stage discipline**: resisting feature creep during fix rounds; stopping
  stages when their axis is settled
- **Calibration honesty**: knowing which of your decisions are preference and
  which are expertise
- **Test orchestration**: deciding what the device run must prove, reading
  evidence (screenshots, byte-level files) instead of trusting "it works," and
  distinguishing app defects from harness artifacts

---

## 9. Anti-Patterns

- **Prompt essays.** Long prompts where an artifact should be. (Use the Artifact Law.)
- **Per-finding triage without gates.** Reviewing every agent finding by hand
  because your verification tier is weak. Fix the gate instead.
- **Swarm deployment.** Parallel agents on sequential, irreversible work.
- **Design before correctness.** Any polish applied to unaudited code.
- **Prompt-and-pray one-shots.** Skipping Stages 0–1. The one-shot only works
  because a contract exists; without it you get the modal hollow scaffold.
- **Shipping the first artifact.** "Do not push it yet" is load-bearing.
- **Treating "CI is green" as acceptance.** CI proves the build compiles and
  tests pass; a gesture or layout defect is typically found only by Stage 7
  hands-on use.
- **Trusting the harness over the artifact.** A failing tap can be a driver bug;
  verify against the screenshot before "fixing" the app.
- **Human micromanagement inside stages.** If you're directing file-level work,
  the contract wasn't clear enough, go fix the contract.
- **Releasing without the identity ceremony.** The signing keystore is the one
  irreplaceable object in the project; back it up before the first tag.

---

## 10. Templates

Canonical briefs live in `SKILL.md` §"Briefs" (use those, not recollected
wordings). MCP configuration: the canonical snippet in
`references/target-bridge.md` — keeping one copy avoids the two shapes
drifting apart. AGENTS.md mandates: `assets/AGENTS.template.md`.

**Evidence bundle (Stage 7 artifact, reusable shape):**
- Numbered screenshots for every step, named by flow
- `TEST_NOTES.md`: flow → result table; explicit note of harness artifacts
- Raw outputs the app produced during the run (e.g. saved files, byte-verified)
- Web runs (`webtap.py flow`): one directory per flow containing `index.json`,
  `TEST_NOTES.md`, and `step-NN/` screenshots plus JSON receipts
- Bundled as a zip and attached to the release

---

## 11. Cost & Time Model

Metered numbers are pending the new use case. Capture template per phase
(0–1, 2, 3–5, 6, 6b, 7, 8, 9): wall-clock, API spend, and one note on what
dominated. Record the project total in requests and tokens. No counterfactual
(no-method baseline) exists. These are API marginal costs; they exclude human
time, hardware, and infrastructure.

---

## 12. The Reusable Kit (copy to every new project)

1. The spec **template** (§5 Stage 1 structure, goals/non-goals, data model,
   normative formats, error matrix, locked decisions, acceptance criteria) plus
   the **elicitation loop** (§5 Stage 0, `references/scribe-protocol.md` or the
   no-install chat edition): rounds of 15–30 forced-choice questions, capped
   at 6 rounds / 90 questions, then drafting against the template
2. `AGENTS.md` baseline (analyzer loop, permissions, never-push, commit-at-stage)
3. The briefs (canonical short forms in SKILL.md §"Briefs"), including the
   release-packaging and test briefs
4. Permission allowlist configuration
5. Output-compression skill configuration
6. Pre-push sweep habit + **CI gate workflow** (analyze + tests, pinned toolchain)
7. **Release workflow** (signed artifacts from secrets with debug fallback,
   idempotent release creation) + **keystore ceremony** (PKCS12, random password,
   gitignore, off-machine backup) + checksum-in-release + download-and-verify
8. **Target bridge configuration** (mobile-mcp snippet in
   `references/target-bridge.md`; telemetry off; pinned version)
9. **Target driver scripts** sharing one contract (single file, argparse,
   exit codes 0/1/2, selftest with no target needed, evidence receipts):
   Android: `uitap.py` (adb + uiautomator, a `flow` runner plus selectors by label,
   --id, --regex, --exact, position order, --nth); Web: `webtap.py`
   (Playwright, strict-mode multi-match refusal, accessible-name selectors,
   --role, --within, storage-state session, `--dialog accept` for
   confirm()-gated submits, a raw `http` verb for status-level checks, flow
   runner for batched acceptance) and the **evidence-bundle shape** (§10)
10. This document
11. **Built-in Stage 0/1.** This skill runs the interview itself
    (`references/scribe-protocol.md` + `references/`, loaded via SKILL.md
    stubs), producing `spec/spec.md`,
    `spec/decisions.md`, and `spec/open-questions.md` in the frozen state
    Stage 2 expects. The former sister skill is archived and no longer
    required; the no-install chat edition ships in `assets/`.

12. **Lanes, session practice, and the opt-in parallel lane.**
    `references/lanes.md` (project classification), `references/context-fitting.md`
    (cold/grounded, defensive reset), `references/parallel-build.md` plus
    `scripts/scope-check.py` (write-scope receipts), and
    `assets/HANDOFF.template.md` (session state at gates).

**Method v2.0 candidates:** the automated acceptance-runner
(`scripts/ac-runner.py`: AC manifest/coverage, then flow execution with
evidence verification) and the worked example (`examples/worked-reference/`)
shipped in skill 0.7.0. Still not yet practiced: a persistent "model
failure ledger" per project feeding the audit briefs; folding amendment +
diff + re-freeze into one step (`spec-diff.py` covers the diff half); and
piloting the sustained adversarial security axis
(`references/security-axis.md` specifies it; see §13).

---

## 13. Open Loops (Honesty Clause)

- **No independent published case study yet.** Monofile (separate project,
  same author) is published in `docs/case-study-monofile.md` with metafile
  timeframe and evidence anchors, and its successor CubbiFile in
  `docs/case-study-cubbifile.md`; an independently-run, fully metered
  write-up is still to be done, and §14 holds the anchors.
- **Physical-device acceptance is single-device so far.** Monofile's
  acceptance ran on a physical TECNO KL6 (Android 14, System WebView 159);
  broader device coverage — touch-feel, timing, multi-device behavior —
  is still open.
- **Auto-accept remains the weakest load-bearing claim.** The §5
  gate-to-failure-class matrix makes coverage explicit, but applying it remains
  a judgment call, not a rule.
- **Security axis specified, not yet piloted.** `references/security-axis.md`
  turns the §5 checklist into a sustained practice (threat sketch, two-lens
  swarm round, abuse-case flows, regression tests); the claim retires only
  after a pilot run is recorded. Until then: checklist in the swarm round,
  and no security-critical builds on this method (§15).
- **Track record is pending.** Generality is asserted from mechanism, not
  repetition; §15 lists reasoned exclusions, not repeatedly exercised ones.
- **The MCP path is bound but untested in anger.** The bind was verified; the
  Stage 7 run used the bundled driver because MCP tools load at session start.
  Re-run one flow through mobile-mcp against the driver baseline.
- **Per-stage cost attribution is missing.** Meter requests and tokens per
  stage in the new use case; no no-method counterfactual exists.
- **Platform scope is Android plus web at driver level.** `uitap.py` covers
  Android through accessibility labels; `webtap.py` is at driver-smoke level;
  use `flow` for form interactions. iOS and other frameworks are untested.

- **The parallel build lane is unpiloted.** It is specified and selftested; the two-subagent pilot against a single-agent baseline has not run (repo spec D32/D33).

---

## 14. Fact Ledger (Evidence Anchors)

**Repository:** github.com/jjjardev/the-artifact-method (see the header for the
authorship record).

**Self-hosted case study (TAM on TAM).** The skill is developed with its own
method, and that is a real case, recorded here as fact:
- Releases: `v0.6.0` through `v0.10.1` (GitHub releases with the skill zip
  and a test-evidence zip). Per-version history: `CHANGELOG.md` (the single
  source; this ledger keeps only the anchors below).
- Tags: `v0.1.0`–`v0.4.1` and `v0.6.0`–`v0.10.1` (no `v0.5.0` tag; skill v0.5.0
  shipped in commit `3eaf739`).
- Tools: `uitap.py`, `webtap.py`, `gate-check.py`, `spec-diff.py`,
  `ac-runner.py` (run each tool's `selftest` for its checks); the Stage 0/1
  verifier passes on a frozen spec.
- Process: several read-only swarm rounds (audit: correctness, documentation;
  design: information architecture, tooling UX, positioning), each followed by
  a fix loop and gated commits.
- Not metered. Repo CI runs the full local sweep including the live smoke
  fixture on every push/PR (the workflow file is not in the skill zip).

This is self-application: it demonstrates the process on a real artifact. It is
not independent validation, because the same author builds the method and the
artifact.

**Separate-project case studies (same author): Monofile and CubbiFile.**
`github.com/jjjardev/Monofile` — 22 commits 2026-12-12 20:07 → 2026-12-13
12:27 (+08:00), frozen spec rev 9 (85 decisions, 15 ACs), signed release
`v1.0.0` (2026-12-13), physical-device acceptance on TECNO KL6 recorded in
its `VERIFICATION.md`. Full write-up with per-stage metafile and file
inventory: `docs/case-study-monofile.md`. Its successor
`github.com/jjjardev/CubbiFile` (new app identity, same logo; Monofile
archived) carries the contract to frozen revision 28 (116 decisions), a
brownfield crash/hardening round, 12 transferred apps with restored data,
and public GitHub release `v1.0.0` (2026-12-19): `docs/case-study-cubbifile.md`.
Same author as TAM — evidence the process runs end-to-end on separate
products, not independent validation.

**Independent case study:** to be supplied. Record each anchor with its commit
hash, CI run ID, release URL, or bundled evidence file.

---

## 15. When Not To Use This Method

The method's edge comes from spec-completable work. Do not reach for it when:

- **Discovery dominates.** Exploratory research or product-fit probing, where
  requirements are expected to move weekly. A frozen contract fights you; run
  short spikes and fold what you learn into a spec afterward.
- **An adversary is present.** Security-critical work needs the security axis
  run as a sustained practice, not a checklist; this method does not yet
  carry that weight.
- **The spec cannot be linearized.** Real-time systems or heavy concurrency,
  where prose cannot pin behavior; the contract becomes fiction and the
  gates cannot verify fiction.
- **Multiple humans share the build.** The method assumes one Author owning
  sequencing and gates; teams need shared decision logs and merge discipline
  beyond this scope.
- **External compliance owns the lifecycle.** When an auditor dictates the
  process, borrow the gates, not the pipeline.

---

*The app is the artifact. The pipeline is the asset. The document is the
transfer. End of reference.*
