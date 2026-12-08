# The Artifact Method
## A Working Reference for Spec-Driven, Human-Orchestrated AI Software Development

**Version:** 1.7.11
**Date:** 2026-12-08
**Tooling:** skill 0.6.11 (uitap.py 0.3.4, webtap.py 0.2.6), Stage 0/1 interview built in (protocol v0.1.3)
**Practice:** used on jjjardev's projects; a public, metered case study is still to be written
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
> **Limits:** no published case study yet; no security audit axis; auto-accept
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
> `assets/stage-0-1-chat.prompt.md` is the no-install fallback; the manual
> web-chat loop below is the second fallback.
>
> **Audience:** written for the human Artifact Author. Agents execute from
> SKILL.md and consult this reference on demand.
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
fix stage and exits through release again. A full traversal will be recorded as
a case study when the new use case ships.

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

GATES (cross-cutting)
  Pre-push sweep   zero-issue analyze, full test suite, secret/gitignore audit
  CI gate          analyze + tests on every push/PR
  Release CI       signed artifacts, idempotent release creation
  Integrity chain  published SHA-256 re-verified against the uploaded artifact
```

Stages 4, 5, and 7 are **swarm/harness rounds**; stages 6, 6b, 8, and 9 are
**solo** (stateful, irreversible, credential-adjacent).

---

## 5. Stage Specifications

### Stage 0, Elicitation
Stage 0 runs with **this skill's built-in Scribe protocol**
(`references/scribe-protocol.md`, loaded via SKILL.md's MUST-load stub), with
`assets/stage-0-1-chat.prompt.md` as the no-install chat
edition, or manually in a general-purpose **web AI chat**. The Oracle arrives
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
`scripts/verify-spec-outputs.sh <spec-dir>` checks their structure. The manual
web-chat loop below is the second fallback when neither the skill nor the chat
edition is available.

The loop, as practiced:

1. **Seed.** Describe the idea to the web AI in a few paragraphs: what it is,
   who it is for, the rough shape.
2. **Request questions.** Ask for roughly 30 forced-choice questions (choices
   with an expert default, not open essays), grouped by concern: data model,
   privacy, security, error and failure behavior, usage, platform, file
   behavior, UI, performance and observability, distribution/licensing and
   future-proofing — the ten weighted groups in the bundled
   `references/question-taxonomy.md`.
3. **Answer and delegate.** Answer with preferences where taste matters;
   answer "whatever is best" where it does not. (Pure-taste questions carry
   no expert default and cannot be delegated — the built-in protocol states
   this explicitly; the manual loop must honour it too.) This separates
   *preference* from *expertise* and merges them into one decision log.
4. **Iterate.** Feed the answers back and ask for the next round of questions
   that covers the next layer of context. Repeat until the question supply
   dries up; the built-in protocol caps this at 6 rounds / 90 questions.
5. **Draft the spec.** When new questions stop coming, put The_Artifact_Method.md
   into the AI's context and instruct it to draft the specification following
   the Stage 1 structure below (the template's exact order: how-to-read guide,
   goals and non-goals, data model, normative behavior, error-handling matrix,
   architecture, locked decisions log, acceptance criteria, performance
   targets, design conventions, open questions).

The interviewer's job is to surface contradictions in the Oracle's answers
(e.g., "keep it simple" vs. "full feature matrix", resolved via a
simple/advanced mode toggle).

**Output:** `spec/decisions.md` (numbered, append-only), `spec/spec.md` (the
drafted normative specification), and `spec/open-questions.md` (unresolved
items). Every later stage traces authority to them; Stage 1 is the review and
freeze.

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
§"Briefs"; §10 below keeps the historical originals):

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
- **Brief, verbatim:** *"can you scan the codebase if you find any anomalies/bug/and
  need of adjustment? use sub agent for this"*
- **Findings handling: auto-accept.** Findings may pass straight to the Builder
  only when a gate covers their failure class (§5 matrix, §2 principle 5). Do
  not copy auto-accept without copying the gate; record each accepted class in
  the project notes.

### Stage 5, Design Swarm (Aesthetics)
- Same topology, different axis. **Brief, verbatim:** *"now another round of
  subagents, review the Design/UI/UX where where it will be better overall"*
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

Evaluation performed (both read-only, documented, no install of the rejected
option):
- **Maestro**: full YAML test framework with bundled MCP, Flutter support
  documented, but heavy: bash installer into `~/.maestro`, Java required, PATH
  edits to `.bashrc`/`.zshrc`, zip-integrity-only verification, and a Cloud
  upsell. A test *framework* when the immediate need was agent *hands*.
- **mobile-mcp (Mobile Next)**: MCP server for live device control; `npx`
  install; tools for device list, app install/launch, element listing,
  tap/type, logcat, crash reports, batch commands, and screen recording;
  opencode configuration documented upstream; telemetry opt-out via a single
  env var.

Decision: **mobile-mcp only**, on leanness grounds (the Author's explicit
priority). Verified after binding:
- The server handshakes and returns its tool list.
- The target device is discovered and addressable by the driver.
- Older Node versions may emit `EBADENGINE` warnings from a transitive package
  requiring Node ≥22; verify harmless on your host before relying on it.
- Config facts: pin the version, raise the startup timeout (npx cold start
  exceeds the default), set `MOBILEMCP_DISABLE_TELEMETRY=1`, and add
  platform-tools/emulator to PATH.

Honest limitation recorded at bind time: the running agent session could not use
the newly bound MCP tools (they load at session start), so the first Stage 7 run
was executed with a purpose-written **adb + uiautomator driver** instead:
`uitap.py` parses the UI tree, matches labels, and taps (the only part that is
annoying in shell), while install, screenshots, text input, and swipes went
through raw adb calls. The bundled driver has since absorbed screenshot, text,
clear, key, and swipe verbs of its own (v0.2.0). Android-only,
framework-agnostic.
Both paths are harness-equivalent for black-box flows; the MCP path remains to be
exercised in a future session (§13).

Web targets bind the same stage to `scripts/webtap.py` (v0.2.6, bundled since
skill v0.3.0), a Playwright-based driver with the shared contract: one file, argparse
CLI, exit codes 0/1/2, selftest with no browser needed. Session model: stateless
per command with a storage-state file (`.webtap/state.json`); DOM commands
reopen the last visited URL; `flow <file.json>` runs a whole acceptance sequence
in one browser session and writes per-step evidence, with the first non-zero
step aborting. Its `selftest` runs without a browser (208 checks with Playwright,
and on stock python3), and the exit-code contract (0/1/2) covers strict
multi-match, missing-Playwright, bad-CSS, and usage cases. Two driver gaps found
in field use are closed in skill 0.6.3: native dialogs are handled
explicitly (`--dialog accept` or a per-flow-step `"dialog": "accept"`, vs the
auto-dismiss default that silently failed confirm()-gated submits such as a
payslip void), and a raw `http` verb runs requests through the browser context
(cookies included, redirects unfollowed by default) so status checks like a
CSRF-less POST expecting 419 can run through webtap itself instead of a
project-local driver. Exercised at driver
level against a local smoke app, not yet against a shipped web product; see §13.

### Stage 7, Target Test (Black-Box Acceptance)
- Method: install the build on a device or browser, walk every acceptance
  criterion black-box through system UI, not in-app test hooks.
- Evidence bundle: numbered screenshots per flow, a `TEST_NOTES.md` flow → result
  table, and raw outputs the app produced (byte-verified). Record the device or
  browser under test.
- Coverage is driven by the spec's acceptance criteria; never claim coverage of
  flows that were not walked.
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
- **Human acceptance**: hands-on Stage 7 walk; a physical-device walk remains
  open until the new use case supplies one.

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
the working basis for auto-accept):

| Failure class | Primary gate |
|---|---|
| Omission (missing element) | Stage 3 use, Stage 7 acceptance walk |
| Concurrency or race | A deterministic test, or Stage 7 reproduction (the audit swarm is not a gate: it reports the finding) |
| Over-strict validation | Spec language, codec and unit tests, Stage 7 |
| Labeling or UX drift | Stage 3, design swarm, Stage 7 |
| Gesture over-trigger | Stage 7 field use; regression test after fix |
| Layout occlusion | Stage 7 screenshots |
| Harness complacency | Stage 3/7 hands-on use, plus receipts reviewed by someone other than the agent that produced them |
| Context loss on long tasks | Milestone checkpoints; staged review of committed diffs |
| Environment OOM | Build and CI logs |
| Stale source metadata | Repository regression test after a field fix |

Auto-accept a swarm finding only when an **independent** gate lists its class.
A finding's own author is not a gate, and "looks obviously fine" is not one
either: record the evidence (test output, reproduced flow, screenshot) that
justifies the accept. `scripts/gate-check.py` mechanizes this over a findings
file.

---

## 6. The Laws (Decision Rules)

These are §2's philosophy turned into decision rules; the terse operative form agents follow is in `SKILL.md` §"Laws". This section is the rationale, not a second rulebook.

1. **The Context Law.** Solo context for obvious, sequential, stateful,
   irreversible work (deploy, polish, integration). Swarm for independent,
   read-mostly, parallel-safe analysis (audits). If parallel agents would touch
   the same mutable state, it is a solo task.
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
   have been an artifact.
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

---

## 7. Failure Taxonomy (classes and mitigations; instances pending a case study)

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

## 10. Templates (Originals from Practice)

The canonical short briefs live in `SKILL.md` §"Briefs"; the quotes below are the
historical originals, kept for tone and intent, not for copy-paste.

The one-shot, audit and design briefs are quoted beside their stages in §5.

**Target test:**
> "can you start testing the app?"

**Defect fix (user report → diagnosis → fix):**
> "diagnose and fix it: <the symptom the user observed>; add a confirmation
> before anything destructive happens"

**Release packaging:**
> "commit all first then bump it to <version> and create a release with
> description notes, and attach the debug and test evidence too."

**Tooling bind (decision statement):**
> "conclusion, lets just integrate mobile-mcp not maestro, is this a good idea,
> I want my dev set up lean as possible."

**opencode MCP configuration:** see the canonical snippet in
`references/target-bridge.md` (opencode v2 shape, with the legacy flat form noted there).
Keeping one copy avoids the two shapes drifting apart.

**AGENTS.md must mandate (harness-agnostic):**
- Run the static analyzer after every few files; zero issues before continuing;
  report analyzer output verbatim
- Permission allowlist (build/test tools); everything else ask-or-deny
- Never push; never commit signing secrets
- Commit locally when the stage completes; pushing is a human gate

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
   the **elicitation loop** (§5 Stage 0): web AI seed, rounds of about 30
   forced-choice questions until they dry up, then spec drafting with this
   document in the AI's context
2. `AGENTS.md` baseline (analyzer loop, permissions, never-push, commit-at-stage)
3. The briefs (canonical short forms in SKILL.md §"Briefs"; historical
   originals in §10), including the release-packaging and test briefs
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

**Method v2.0 candidates** (not yet practiced): an automated acceptance-runner
that reads the spec's acceptance criteria and drives the uitap.py/webtap.py
flows (the highest-value addition; the drivers are its first prototypes); a
small worked example end to end (a filled spec, decision log, build, and
acceptance bundle) so the method is learnable by example; persistent "model
failure ledger" per project feeding the audit briefs; folding amendment +
diff + re-freeze into one step (`spec-diff.py` covers the diff half); and promoting the §5
security checklist into a sustained adversarial security axis (see §13).

---

## 13. Open Loops (Honesty Clause)

- **No published case study yet.** TAM has been used on jjjardev's projects;
  the metered public write-up is still to be done, and §14 holds its anchors.
- **Physical-device acceptance is unrecorded.** The method's rule "only hands
  prove the behavior" still wants a real-device walk: touch-feel, timing, and
  real-provider behavior.
- **Auto-accept remains the weakest load-bearing claim.** The §5
  gate-to-failure-class matrix makes coverage explicit, but applying it remains
  a judgment call, not a rule.
- **Security is a checklist, not an adversarial practice.** Keep the §5
  checklist in the swarm round and escalate it to a sustained practice before
  any security-critical build.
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

---

## 14. Fact Ledger (Evidence Anchors)

**Repository:** github.com/jjjardev/the-artifact-method (see the header for the
authorship record).

**Self-hosted case study (TAM on TAM).** The skill is developed with its own
method, and that is a real case, recorded here as fact:
- Releases: `v0.6.0`, `v0.6.1` (GitHub releases with the skill zip and a
  test-evidence zip); `v0.6.2` tagged at the active-voice reframing;
  `v0.6.3` the hardening release (webtap dialog + raw HTTP verbs);
  `v0.6.4` round-3 hardening (fail-closed waivers, semantic preflight,
  redaction edges, committed live smoke fixture); `v0.6.5` round-4 hardening
  (waiver negation/multi-target strictness, preflight completion, prompt
  smoke coverage); `v0.6.6` branding/adoption pass (landing restructure,
  driver manuals to `docs/`, minimal example trio); `v0.6.7` logo production
  refinement (cropped viewBox, chevron pitch/stroke, edge notch, true mono,
  alpha PNGs — spec D48/revision 7); `v0.6.8` context debloat (Scribe
  protocol and Target bridge extracted from `SKILL.md` to `references/`
  behind MUST-load stubs, chat-edition prompt sync check, redaction
  flag-table fix; uitap 0.3.1, webtap 0.2.3); `v0.6.9` final-review
  hardening (waiver-negation and verifier-traceability fail-opens closed
  with regression selftests, cookie/`--expect` redaction, preflight
  parity, pointer retargets, first-run fixes; uitap 0.3.2, webtap 0.2.4);
  `v0.6.10` proof/on-ramp pass (Round-1 excerpt, chat save guidance,
  evidence environment identity, repo CI + SECURITY.md; uitap 0.3.3,
  webtap 0.2.5); `v0.6.11` persona re-test fixes (screenshot existence in
  receipts, fuller environment identity, CI SHA pins + Python matrix,
  install-rating guidance order; uitap 0.3.4, webtap 0.2.6).
- Tags: `v0.1.0`–`v0.4.1` and `v0.6.0`–`v0.6.11` (no `v0.5.0` tag; skill v0.5.0
  shipped in commit `3eaf739`).
- Tools: `uitap.py` 0.3.4 and `webtap.py` 0.2.6 plus `gate-check.py` and
  `spec-diff.py` (selftest checks: 113, 208, 28, 43 respectively at v0.6.11);
  the Stage 0/1 verifier passes on a frozen spec.
- Process: several read-only swarm rounds (audit: correctness, documentation;
  design: information architecture, tooling UX, positioning), each followed by
  a fix loop and gated commits.
- Not metered. CI (`.github/workflows/selftest.yml`) runs the full local
  sweep including the live smoke fixture on every push/PR.

This is self-application: it demonstrates the process on a real artifact. It is
not independent validation, because the same author builds the method and the
artifact.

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
