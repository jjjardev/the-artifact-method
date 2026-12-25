# The Artifact Method

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-reversed.svg"><img src="assets/logo-mark.svg" alt="The Artifact Method logo" width="160"></picture></p>

<p align="center"><a href="https://www.skills.sh/jjjardev/the-artifact-method"><img src="https://skills.sh/b/jjjardev/the-artifact-method" alt="skills.sh"></a></p>

<p align="center"><img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.10.1/assets/demo/demo-round1.gif" alt="Animated terminal: answering forced-choice Round 1 questions (1-default 2-default 3A 4a) and receiving DELEGATED/DECIDED decisions with Context completeness: 38%" width="720"></p>
<p align="center"><em>Reenactment of the illustrative Round 1 excerpt (<a href="examples/round1-excerpt.md">examples/round1-excerpt.md</a>) — forced choice, expert defaults, completeness meter.</em></p>

The Artifact Method is a development pipeline for shipping real software
with AI agents while a human owns the decisions that matter. The human defines
intent, freezes a written specification, decides what happens next, and guards
the gates. Agents do the implementation, the audits, the deployment mechanics,
and the device testing. It has been used to build and upgrade projects for
jjjardev. The push is the payment; the sweep is the price (you publish only after
the full pre-push sweep — analyze + tests + secret audit — passes).

TAM works for new and existing apps: one pipeline with explicit lanes
(greenfield, brownfield-fix, brownfield-extension, legacy single-file) that
scale ceremony to stakes, documented in `references/lanes.md`.

**Who it is for:** a solo developer (or solo founder) working with an agent,
who doesn't write most of the code but can judge the result hands-on and
answer forced-choice spec questions — and who wants the agent's output checked
against a frozen spec and real evidence before it ships. Tier 1 needs no
coding fluency — spec judgment and hands-on testing are ([§8](The_Artifact_Method.md#8-skill-requirements-honest) of the reference);
tiers 3–4 (device/browser acceptance) need terminal/git comfort, or an agent
you trust to run those steps while you gate them. It is not a team process or
a fit for security-critical work.

> **Not for:** teams, security-critical work, or discovery-first products.
> **Today:** Android is driver-tested; web is driver-level only; iOS untested.
> **Proof:** self-hosted cases, incl. the Monofile separate-project case study ([docs/case-study-monofile.md](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/case-study-monofile.md)) and its successor CubbiFile ([docs/case-study-cubbifile.md](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/case-study-cubbifile.md)); no independent metered study yet.
> **Cost:** one evening of your time plus your agent host's subscription/API
> (the skill itself is MIT).

**Names in one line:** the human is the **Oracle** (also called the Artifact
Author); the agent interviews as **Scribe**, builds as **Builder**, and
audits as the **Swarm** (SKILL.md, Pipeline roles paragraph).

## Start here (5 minutes to Round 1)

With an Agent Skills host (opencode, Claude Code, Codex, Cursor, …):

```bash
npx skills@1.5.6 add jjjardev/the-artifact-method
```

The installer may show security ratings for the skill — if it does, review
the linked report before proceeding (details under Install below).
Node-version fallbacks: see Install below. Canonical listing:
https://www.skills.sh/jjjardev/the-artifact-method — if you found an older
listing elsewhere, ignore it; it points at a deleted repo.

1. **Install** (above), then **start a fresh agent session** — hosts
   discover skills at session start; in the same session the trigger phrase
   silently does nothing.
2. Say: **`interview me for a spec: <your idea>`**. Check Round 1 shows a
   `Context completeness: <nn>%` meter — no meter means the skill didn't
   load: invoke it explicitly (e.g. `/the-artifact-method` in opencode) or
   reinstall.
3. Answer the forced-choice rounds and clear the `NOTE:` lines, then freeze
   and give the one-shot brief. Try just Round 1 first — stopping there is
   a valid outcome (see the excerpt); a full first frozen spec is an
   evening's work (rounds of 15–30 quick questions; later specs are
   faster). What the first minutes look like:
   [`examples/round1-excerpt.md`](examples/round1-excerpt.md). For a feel:
seed `a local-first expense tracker that exports CSV` and Round 1 opens with
e.g. *Where does the data live — (a) local only [expert default], (b) local +
cloud sync, (c) cloud only?* A minimal filled example trio is in
[`examples/minimal-spec/`](examples/minimal-spec/).

Without an agent, open `assets/stage-0-1-chat.prompt.md` in Raw view (the
Raw button above the file on GitHub), copy
everything below its divider into any chat AI, replace the `SEED:` line with
your idea, and answer rounds like `1A 2-default 3B`.

## Pick your tier

You do not have to run the whole pipeline. Each tier buys a failure class:

| Tier | Run | Time (rough, unmetered) | Buys |
|---|---|---|---|
| 1 | Stage 0/1 only: interview → frozen spec | One sitting, an evening first time | Silent-assumption failures, before any code |
| 2 | + one-shot build + hands-on triage | Same day | Omissions and obvious UX defects |
| 3 | + audit swarm (correctness, then design) | An hour or two of review | Races, over-strict validation, design drift |
| 4 | + package, device/browser test, fix, release | Release day | Gesture, layout, and field defects; shipped evidence |

Most projects should live in tiers 1–2; go to 3–4 only when you will ship and
can gate it. (Times are rough first-run estimates, not metered — [§11](The_Artifact_Method.md#11-cost--time-model) of the
reference has the capture template.)

How it compares (full version in [POSITIONING.md](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/POSITIONING.md)):

| Tool | Stops at | TAM adds | You keep |
|---|---|---|---|
| Kiro | Specs + deterministic in-sandbox workflows | Harness-agnostic, open, one-folder skill | Your existing agent (Cursor/Claude Code/OpenCode), no new IDE |
| Spec Kit | Spec → code, many stacks | Depth to release: gates, device/browser acceptance, evidence | Your existing agent/editor, plus the stages around the spec |
| BMAD | Full agile methodology, role modules | Deliberately small: four owned things, seven laws, one loop | A solo-sized process — tiers 1–2 usually enough |
| OpenSpec | Portable spec format for changes | Append-only decision log as traceable authority + the pipeline that builds and accepts from it | The build/accept/release stages around the spec |

Comparison as of Dec 2026, author's reading.

## What it gives you

- A stage order that works: contract, one-shot build, hands-on triage, two
  read-only swarm rounds (correctness, then design), solo package (release
  candidate), device acceptance, fix loop, re-release.
- Topology rules: parallel agents for reading, one context for stateful or
  irreversible work such as deployments, releases, and secrets.
- Lanes instead of two methods: greenfield, brownfield-fix,
  brownfield-extension, and legacy single-file specs share one pipeline, with
  ceremony scaled to stakes and lane drift reclassified before building.
- A session practice that survives long builds: `HANDOFF.md` at every gate, a
  pre-freeze abstract, a cold spec review before each freeze (looped until dispositions settle), and context
  fitting (cold for review, grounded for implementation; reset after three
  failed fixes or growing workarounds).
- An opt-in parallel build lane, single-agent by default: proposer subagents
  under one serial harness integrator, declared write scopes enforced by
  `scripts/scope-check.py`, and a partition gate that falls back when seams
  are absent.
- Evidence before claims: no claim without a receipt (analyzer output, test
  output, screenshot, checksum) — and never ship the first artifact.
- Gate discipline: verification at checkpoints (analyzer, tests, pre-push
  sweep, CI, device run), not per-finding review.
- Reusable briefs: short prompts that point at artifacts instead of carrying
  context themselves. Invoke the skill with no prompt for a concise TAM primer
  and what to do now; every checkpoint closes with `## What's next?`.
- A built-in Stage 0/1 engine: this skill runs the Scribe interview and writes
  the frozen contract as `spec/spec.md`,
  `spec/decisions.md`, and `spec/open-questions.md`. No second skill needed.

## Scope

Stage 0/1 (Tier 1) needs no driver and works for anything you can describe in
questions — web, mobile, CLI, API, or docs. Driver-tested acceptance
(Tiers 3–4) today:

| Target | Status |
|---|---|
| Android (Flutter first) | Driver-tested (the bundled Android driver was built for this path) |
| Web | Playwright driver verified at driver level (selftest + committed localhost smoke fixture), not yet on a shipped web product |
| iOS and other stacks | Untested — the method and drivers are framework-agnostic by design (accessibility labels with a coordinate fallback), and the intent is to broaden as case studies are run |

## Install

```bash
npx skills@1.5.6 add jjjardev/the-artifact-method
```

Pin to a release tag and verify the release's `SHA256SUMS` before use (see
[SECURITY.md](SECURITY.md) and the Install section below).

The latest `skills` CLI requires **Node.js 22.20 or newer** (check
`node --version`); below that, use
`npx skills@1.5.6 add jjjardev/the-artifact-method`, and below Node 18 upgrade
Node first.

Canonical listing: https://www.skills.sh/jjjardev/the-artifact-method. An older
skills.sh listing is stale: its repo was deleted and its install command no
longer works. If the installer shows a security rating for the skill, review
its linked report before proceeding; the skill is markdown plus local
scripts, and the drivers send nothing anywhere except the adb/browser
actions you invoke. Ratings are usually instruction-level (flow files act
through your browser session, third-party web content, MCP config), not
malware findings — read the linked report and decide, and never pass
`--bypass-audit` to skip those ratings. For reproducible installs, copy
the exact tagged release folder you reviewed instead of tracking latest;
you can verify that folder's every shipped file against the `SHA256SUMS` in the
same release's test-evidence zip (unzip both, then from the skill folder
run `sha256sum -c <path-to-unzipped-evidence>/SHA256SUMS`).

Stages 0/1 (interview, draft, review, freeze) are built into this skill.
Install one folder and the whole pipeline is available.

Works with any Agent Skills compatible agent (opencode, Claude Code, Codex,
Cursor, Gemini CLI, and more). In opencode the skill is also invocable as
`/the-artifact-method`. Manual install: copy this whole folder into your
agent's skills directory, for example `.agents/skills/the-artifact-method/`
for a project or `~/.config/opencode/skills/the-artifact-method/` for opencode
global. Manual zip install: from the Releases page download
`the-artifact-method.zip` (not the test-evidence zip), unzip it, and move the
inner `the-artifact-method` folder itself into `.agents/skills/` so `SKILL.md`
sits at `.agents/skills/the-artifact-method/SKILL.md`. (The zip excludes the
logo PNG exports — brand/logo-spec D49; the SVGs carry all function, and `npx`/git
installs include the PNGs.)

## Troubleshooting

| Symptom | Fix |
|---|---|
| Saying "interview me for a spec" does nothing | Start a fresh agent session after installing, or invoke the skill explicitly (e.g. `/the-artifact-method` in opencode); check Round 1 for the `Context completeness:` meter |
| `skills` CLI fails with an engine/Node error | `node --version`: ≥22.20.0 for the latest CLI, otherwise `npx skills@1.5.6 add …`; below 18, upgrade Node first |
| Web driver says Playwright/browser missing | `python3 -m pip install playwright==1.64.0 && python3 -m playwright install chromium` |
| Android driver finds no device | `adb devices` should list your emulator/device (USB debugging on); start the emulator first |
| On Windows | Run the shell verifier under WSL or Git Bash; the drivers need `python3` (the `py` launcher works if aliased) |
| Updating or removing | `npx skills@1.5.6 update the-artifact-method -g` to review the update before confirming, then verify `SHA256SUMS`; delete the skill folder to remove |

## Canonical command inventory

These commands are pinned against each script's `--help`; use them verbatim
(D165).

| Tool | Command | Purpose |
|---|---|---|
| Spec verifier | `scripts/verify-spec-outputs.sh spec` | Check the three Stage 0/1 outputs (also `selftest`, `--emit-manifest FILE`) |
| Amendment check | `scripts/spec-diff.py spec` | Verify amendment citations before re-freeze (also `selftest`) |
| Gate check | `scripts/gate-check.py FINDINGS` | Refuse auto-accept without an independent gate (also `selftest`) |
| Acceptance runner | `scripts/ac-runner.py coverage spec` | Map and execute acceptance flows (also `manifest`, `run`, `selftest`) |
| Scope check | `scripts/scope-check.py PARTITION.json --diff-paths FILE` | Reject out-of-scope parallel diffs (also `--path P`, `selftest`) |
| Android driver | `scripts/uitap.py selftest` | Driver checks, no device (also `version`, `shot`, `flow`, `doctor`) |
| Web driver | `scripts/webtap.py selftest` | Driver checks, no browser (also `version`, `shot`, `flow`, `doctor`) |
| Release builder | `maintainer/make_release.py X.Y.Z --dry-run` | Print/run the `SWEEP` and build release assets |
| Version bump | `maintainer/bump-version.py X.Y.Z --dry-run` | Apply the single version line across all live stamps |

## Requirements

The skill itself is plain markdown: no runtime, no dependencies. It works with
any Agent Skills compatible agent. Tier 1 (Stage 0/1) needs none of the driver
prerequisites below — just an agent host or any chat AI.

For the device driver (`scripts/uitap.py`, the Android acceptance step):

- python3 3.10 or newer
- `adb` on PATH (Android platform tools), or the `ADB` environment variable
  pointing at the binary
- a connected Android device or a running emulator (`ANDROID_SERIAL` selects
  the device without `-s`; `UITAP_EVIDENCE_DIR` relocates flow evidence)

For the web driver (`scripts/webtap.py`, the web acceptance step):

- python3 3.10 or newer
- the Playwright Python package: `python3 -m pip install playwright==1.64.0`
  (the version CI and the smoke fixture are tested with) and
  `python3 -m playwright install chromium` (firefox and webkit are also
  selectable)

For a no-install Stage 0/1 run in any chat AI:
`assets/stage-0-1-chat.prompt.md`. It produces the same three artifacts.

Optional: mobile-mcp wired into the agent for the richer interactive path
(config snippet in `references/target-bridge.md`, loaded via SKILL.md's stub).

For the full pipeline, a git host and GitHub Actions are useful but not
required (CI and release gates have local equivalents); every other step runs
locally.

## What's inside

| Path | Purpose |
|---|---|
| `The_Artifact_Method.md` | Full reference for the human Artifact Author. Agents load `SKILL.md`. |
| `docs/STRUCTURE.md` | Single map of every surface, its role, invariants and layering rule |
| `SKILL.md` | The method as an invocable skill: Stages 0/1 Scribe protocol, stages, laws, gates, briefs |
| `references/` | On-demand deep content: the Scribe protocol itself, question taxonomy and meter weights, expert defaults, spec template, the Target bridge (MCP config, driver parity traps), the security axis, lanes, context fitting, the parallel build lane, the gate matrix data, the spec schema, and `whats-next.md` (MUST-read checkpoint table) |
| `assets/AGENTS.template.md` | Project governance template. Copy into each repo as `AGENTS.md` and fill the placeholders. |
| `assets/HANDOFF.template.md` | Session handoff template (lane, gate status, contract hash, open items, next brief, open loops). |
| `assets/stage-0-1-chat.prompt.md` | No-install chat edition of the Stage 0/1 interview |
| `scripts/uitap.py` | Android device-test driver (adb plus uiautomator), with a `flow` runner. Walkthrough: [docs/uitap.md](docs/uitap.md). |
| `scripts/webtap.py` | Web acceptance driver (Playwright), with a `flow` runner. Walkthrough: [docs/webtap.md](docs/webtap.md). |
| `docs/` | Human walkthroughs for the two drivers, [`docs/flow.md`](docs/flow.md) (step reference), [`docs/quickstart.md`](docs/quickstart.md) (driver quickstart: one-page first run), [`docs/case-study-monofile.md`](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/case-study-monofile.md) (Monofile built end-to-end with TAM), [`docs/case-study-cubbifile.md`](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/case-study-cubbifile.md) (CubbiFile rebrand, hardening and public 1.0.0 release), and [`docs/independent-case-study.md`](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/independent-case-study.md) (participant kit for the independent study still owed) |
| `examples/minimal-spec/` | A tiny filled Stage 0/1 trio (illustrative, not a real project) |
| `examples/worked-reference/` | A complete tiny TAM run: frozen trio + single-file app + per-AC flows (walkable end-to-end) |
| `examples/round1-excerpt.md` | What the first interview round looks like (illustrative) |
| `AGENTS.md` | Repo-level agent rules for working in this repository (lane, commands, context rules) |
| `spec/` | This repo's own frozen TAM contract, the discovery ledger, the acceptance mapping, and the swarm-audit record |
| `tests/webtap_smoke.py` | Committed live smoke fixture for the web driver |
| `tests/prompt_sync_check.py` | Pins the chat edition to the file-based protocol (versions, caps, weights, forms) |
| `tests/spec_traceability.py` · `tests/shipped_links_check.py` · `tests/make_release_check.py` | Mechanical contract checks: rule-to-AC traceability, shipped-doc links, per-step release evidence |
| `RELEASE.md` | Maintainer release checklist |
| `brand/logo-spec/` | The logo's own frozen TAM spec trio |
| `scripts/verify-spec-outputs.sh` | Structural check of the three Stage 0/1 output files (also `--emit-manifest` for the `tam-spec/1` shape in `references/spec-schema.json`) |
| `scripts/ac-runner.py` | Stage 7 acceptance runner: AC manifest/coverage/run with evidence verification |
| `scripts/scope-check.py` | Parallel-build write-scope check: rejects out-of-scope or ambiguous diff paths with a receipt |
| `maintainer/bump-version.py` | Mechanizes the RELEASE.md §1 version-stamp edits (`--dry-run` first) |
| `maintainer/make_release.py` / `maintainer/make_demos.py` | One-command release assets from the tag / regenerates `assets/demo/` |
| `CONTRIBUTING.md` | Contributor on-ramp: the local sweep CI runs |
| `scripts/gate-check.py` | Refuses auto-accept when no independent gate covers a finding's class |
| `scripts/spec-diff.py` | Checks a spec amendment against its decision log before re-freeze |
| `SECURITY.md` | Vulnerability reporting and credential-surface scope notes |
| `ROADMAP.md` | Now / Done / Next / Later toward the best version of TAM |
| `POSITIONING.md` | What TAM is, who it is for, and how it differs from other tools |
| `CHANGELOG.md` | Notable changes per version |
| `LICENSE` | MIT |

## Using it in a new project

1. Run Stage 0/1 with this skill: say "interview me for a spec: <idea>", answer
   the forced-choice rounds until fixpoint, clear the `NOTE:` annotations, and
   freeze. It writes `spec/spec.md`, `spec/decisions.md`, and
   `spec/open-questions.md`. Without an agent, use
   `assets/stage-0-1-chat.prompt.md` (the built-in protocol caps the loop at
   6 rounds / 90 questions).
2. Keep the spec at `spec/spec.md`. The spec is the asset.
3. Copy `assets/AGENTS.template.md` to the repo root as `AGENTS.md` and fill
   the placeholders (`<PROJECT>` name, `<SPEC_FILE>`, `<SKILL_DIR>` — see
   SKILL.md for the full list): spec path, analyze/test/build commands,
   run/lint/format commands, and the driver commands if this project does
   device/web testing.
4. Load the skill and give the one-line brief: *"create this application from
   the spec; do not push it yet."*

Then follow the pipeline in the reference. Every stage ends at a gate, and the
release loop repeats until the acceptance criteria pass on a device.

## Stage 0/1 is built in

Say "interview me for a spec: <idea>" (or "spec this idea: <idea>", "draft the
spec", "freeze the spec"). The Scribe runs forced-choice rounds of 15–30
questions (one expert default on decision questions; pure-taste questions
carry none), shows `Context completeness: <nn>%`
after every round, halts on contradictions, and writes three files under
`spec/`. Review by adding `NOTE:` lines under statements; every revision is
logged as a new numbered decision. Freeze requires zero OPEN questions or a
recorded waiver — Stage 2 never starts from a draft.

Heavy content loads on demand from `references/`: `question-taxonomy.md` (ten
weighted concern groups), `expert-defaults.md` (defaults, deference,
recommendations), `spec-template.md` (spec structure and review markers).
Check a run's three outputs structurally with, from your project root
(substitute your install path — this is the project-local skills layout):

```bash
.agents/skills/the-artifact-method/scripts/verify-spec-outputs.sh spec
.agents/skills/the-artifact-method/scripts/spec-diff.py spec
```

Both must PASS before announcing a freeze (AC-20). PASS means the trio is structurally sound — headers, numbering, citations,
freeze state — not that the spec is good; quality is the review loop's job.

The standalone `artifact-spec` skill was merged into TAM in skill v0.5.0 and
is **archived** as a separate repo. It remains installable and usable for
existing users, but TAM is the canonical, unified skill. Its frozen spec and
decision log stay in that repo; amendment D74 there records the merge and the
supersession of its no-bundling and original-work clauses. TAM and this repo
are authored by jjjardev.

## Drivers (uitap.py / webtap.py)

Black-box acceptance drivers share one contract (single file, exit codes
0/1/2, target-free `selftest`, evidence receipts):

- **Android** (`scripts/uitap.py`, adb + uiautomator): framework-agnostic
  via accessibility labels (Flutter, Compose, Views, React Native) with a
  coordinate fallback. Selectors by substring/exact/regex/id/package/
  position; `flow` runs a whole acceptance pass with per-step evidence.
  Human walkthrough, traps, and usage: [docs/uitap.md](docs/uitap.md).
- **Web** (`scripts/webtap.py`, Playwright): accessible-name selectors in
  strict mode (multiple matches are a miss), storage-state session,
  `--dialog accept` for `confirm()`-gated submits, a raw `http` verb for
  status-level checks (e.g. CSRF-less POST expecting 419), and `flow`
  for multi-step acceptance. Human walkthrough: [docs/webtap.md](docs/webtap.md).
- Committed live fixture: `tests/webtap_smoke.py` (stdlib server + real
  Chromium flow: dialog scoping, http 419/200/302, hash-route handling).

<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.10.1/assets/demo/demo-webtap.gif" alt="Browser on a localhost page: webtap taps Delete expense, a confirm prompt appears, Confirm delete is tapped, and Deleted appears" width="720">

<em>Localhost demo flow (confirm-gated delete) driven by `webtap.py flow` — driver-level proof, not a shipped web product. Per-step screenshots stitch into the loop; the real receipts live in the evidence bundle.</em>

Same verb names, some different semantics (`wait` presence vs visibility,
`scroll-to`, `--id`): see the parity table in `references/target-bridge.md`.
A healthy driver install proves itself target-free: `python3 scripts/webtap.py
selftest` and `scripts/uitap.py selftest` print `selftest ok`. `scripts/ac-runner.py` then maps each spec
acceptance criterion to a flow (or a declared manual/waived outcome) and runs
them with evidence verification — see
[`examples/worked-reference/`](examples/worked-reference/README.md).

## Evidence

<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.10.1/assets/demo/demo-evidence.png" alt="Flow evidence composite: step screenshot showing Deleted beside receipt fields (cmd, exit 0, screenshot) and a TEST_NOTES verdict line" width="720">

<table><tr>
<td><img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.10.1/assets/demo/cubbifile-library.png" alt="CubbiFile on Android: library of installed single-file apps, captured during TAM device acceptance" width="200"></td>
<td><img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.10.1/assets/demo/cubbifile-weather.png" alt="Hinigaran Daily Weather running in CubbiFile with restored saved data and live weather, captured during TAM device acceptance" width="200"></td>
</tr></table>

<em>CubbiFile — successor to Monofile — (separate project, same author — not independent validation) on a real Android device, accepted with `uitap.py`. See the case studies below.</em>

TAM is developed with TAM. This repository's own changes ran through the
method: the Stage 0/1 interview and freeze, read-only audit and design swarm
rounds, fix loops, and gated releases (v0.6.0 through v0.10.1). That is a real,
self-hosted case study, and it is fair to call it one: it shows the process is
usable and coherent on a non-trivial artifact. It is not independent
validation, because the same author builds the method and the artifact.

The first separate-project public case study is written up in
[docs/case-study-monofile.md](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/case-study-monofile.md): Monofile
(Flutter/Android; frozen spec rev 9, 85 decisions) taken from interview
to a signed GitHub release (`v1.0.0`) — spike-gated Python runtime,
five recorded amendment rows, swarm findings, and device-evidence
acceptance, with honest open loops. Its successor **CubbiFile**
([docs/case-study-cubbifile.md](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/case-study-cubbifile.md)) carries the
same contract forward through a full-wipeout identity rebrand, brownfield
crash/hardening fixes, migration of 12 real apps from Monofile, a frozen
revision 28 spec, a new release keystore, and a public GitHub `v1.0.0`
release with HTML/Python/hybrid acceptance on the same TECNO KL6. Both are
still author-run, not independent validation;
[§14](The_Artifact_Method.md#14-fact-ledger-evidence-anchors) holds the anchors. Ran a separate project end-to-end with TAM and metered it?
Issues and PRs are welcome — an independent case is the proof this
method still owes its readers (participant kit:
[`docs/independent-case-study.md`](https://github.com/jjjardev/the-artifact-method/blob/v0.10.1/docs/independent-case-study.md)).

## Support

Maintained by jjjardev, in the open. Issues, reviews, and pull requests are
welcome; response times are best-effort. If jjjardev is unresponsive, fork
from the latest tagged release (MIT): tagged releases are self-contained
and verifiable offline against their `SHA256SUMS` (integrity only: the checksum is not signed, so it detects corruption, not replacement).

## License

MIT, see [LICENSE](LICENSE).
