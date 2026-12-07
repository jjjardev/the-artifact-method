# The Artifact Method

<p align="center"><img src="assets/logo-mark.svg" alt="The Artifact Method logo" width="160"></p>

The Artifact Method is a development pipeline for shipping real software
with AI agents while a human owns the decisions that matter. The human defines
intent, freezes a written specification, decides what happens next, and guards
the gates. Agents do the implementation, the audits, the deployment mechanics,
and the device testing. It has been used to build and upgrade projects for
jjjardev. The push is the payment; the sweep is the price.

**Who it is for:** a solo developer (or solo founder) working with an agent,
who doesn't write most of the code but can judge the result hands-on and
answer forced-choice spec questions — and who wants the agent's output checked
against a frozen spec and real evidence before it ships. No coding fluency is
required; spec judgment and hands-on testing are (§8 of the reference). It is
not a team process or a fit for security-critical work.

## Quickstart

With an Agent Skills host (opencode, Claude Code, Codex, Cursor, …):

```bash
npx skills add jjjardev/the-artifact-method
```

Install takes about a minute (the latest skills CLI needs Node 22.20+; on
Node 20 use `npx skills@1.5.6 add ...`). Canonical listing:
https://www.skills.sh/jjjardev/the-artifact-method — if you found an older
listing elsewhere, ignore it; it points at a deleted repo.

then say: **`interview me for a spec: <your idea>`**. Answer the forced-choice
rounds, clear the `NOTE:` lines, freeze, and give the one-shot brief. Budget
an evening for your first frozen spec (rounds of 15–30 quick questions; later
specs are faster). A minimal filled example trio is in
[`examples/minimal-spec/`](examples/minimal-spec/).

Without an agent, paste `assets/stage-0-1-chat.prompt.md` into any chat AI with
your idea on the `SEED:` line.

## Pick your tier

You do not have to run the whole pipeline. Each tier buys a failure class:

| Tier | Run | Time (rough, unmetered) | Buys |
|---|---|---|---|
| 1 | Stage 0/1 only: interview → frozen spec | One sitting, an evening first time | Silent-assumption failures, before any code |
| 2 | + one-shot build + hands-on triage | Same day | Omissions and obvious UX defects |
| 3 | + audit swarm (correctness, then design) | An hour or two of review | Races, over-strict validation, design drift |
| 4 | + package, device/browser test, fix, release | Release day | Gesture, layout, and field defects; shipped evidence |

Most projects should live in tiers 1–2; go to 3–4 only when you will ship and
can gate it. (Times are rough first-run estimates, not metered — §11 of the
reference has the capture template.)

How it compares (full version in [POSITIONING.md](POSITIONING.md)):

| Tool | Stops at | TAM adds | You keep |
|---|---|---|---|
| Kiro | Specs + deterministic in-sandbox workflows | Harness-agnostic, open, one-folder skill | Your existing agent (Cursor/Claude Code/OpenCode), no new IDE |
| Spec Kit | Spec → code, many stacks | Depth to release: gates, device/browser acceptance, evidence | One opinionated pipeline instead of a toolkit to assemble |
| BMAD | Full agile methodology, role modules | Deliberately small: four owned things, seven laws, one loop | A solo-sized process — tiers 1–2 usually enough |
| OpenSpec | Portable spec format for changes | Append-only decision log as traceable authority + the pipeline that builds and accepts from it | The build/accept/release stages around the spec |

## What it gives you

- A stage order that works: contract, one-shot build, hands-on triage, two
  read-only swarm rounds (correctness, then design), solo package (release
  candidate), device acceptance, fix loop, re-release.
- Topology rules: parallel agents for reading, one context for stateful or
  irreversible work such as deployments, releases, and secrets.
- Evidence before claims: no claim without a receipt (analyzer output, test
  output, screenshot, checksum) — and never ship the first artifact.
- Gate discipline: verification at checkpoints (analyzer, tests, pre-push
  sweep, CI, device run), not per-finding review.
- Reusable briefs: short prompts that point at artifacts instead of carrying
  context themselves.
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
npx skills add jjjardev/the-artifact-method
```

The latest `skills` CLI requires **Node.js 22.20 or newer**. On Node 20, use
`npx skills@1.5.6 add jjjardev/the-artifact-method` instead.

Canonical listing: https://www.skills.sh/jjjardev/the-artifact-method. An older
skills.sh listing is stale: its repo was deleted and its install command no
longer works.

Stages 0/1 (interview, draft, review, freeze) are built into this skill.
Install one folder and the whole pipeline is available.

Works with any Agent Skills compatible agent (opencode, Claude Code, Codex,
Cursor, Gemini CLI, and more). In opencode the skill is also invocable as
`/the-artifact-method`. Manual install: copy this whole folder into your
agent's skills directory, for example `.agents/skills/the-artifact-method/`
for a project or `~/.config/opencode/skills/the-artifact-method/` for opencode
global. Zips are attached to the releases.

## Requirements

The skill itself is plain markdown: no runtime, no dependencies. It works with
any Agent Skills compatible agent.

For the device driver (`scripts/uitap.py`, the Android acceptance step):

- python3 3.9 or newer
- `adb` on PATH (Android platform tools), or the `ADB` environment variable
  pointing at the binary
- a connected Android device or a running emulator (`ANDROID_SERIAL` selects
  the device without `-s`; `UITAP_EVIDENCE_DIR` relocates flow evidence)

For the web driver (`scripts/webtap.py`, the web acceptance step):

- python3 3.9 or newer
- the Playwright Python package: `pip install playwright` and
  `playwright install chromium` (firefox and webkit are also selectable)

For a no-install Stage 0/1 run in any chat AI:
`assets/stage-0-1-chat.prompt.md`. It produces the same three artifacts.

Optional: mobile-mcp wired into the agent for the richer interactive path
(config snippet in SKILL.md).

For the full pipeline, a git host and GitHub Actions are useful but not
required (CI and release gates have local equivalents); every other step runs
locally.

## What's inside

| Path | Purpose |
|---|---|
| `The_Artifact_Method.md` | Full reference (v1.7.6) for the human Artifact Author. Agents load `SKILL.md`. |
| `SKILL.md` | The method as an invocable skill: Stages 0/1 Scribe protocol, stages, laws, gates, briefs |
| `references/` | Stage 0/1 deep content: question taxonomy and meter weights, expert defaults, spec template |
| `assets/AGENTS.template.md` | Project governance template. Copy into each repo as `AGENTS.md` and fill the placeholders. |
| `assets/stage-0-1-chat.prompt.md` | No-install chat edition of the Stage 0/1 interview |
| `scripts/uitap.py` | Android device-test driver (adb plus uiautomator), with a `flow` runner. Walkthrough: [docs/uitap.md](docs/uitap.md). |
| `scripts/webtap.py` | Web acceptance driver (Playwright), with a `flow` runner. Walkthrough: [docs/webtap.md](docs/webtap.md). |
| `docs/` | Human walkthroughs for the two drivers (traps, usage, evidence shape) |
| `examples/minimal-spec/` | A tiny filled Stage 0/1 trio (illustrative, not a real project) |
| `tests/webtap_smoke.py` | Committed live smoke fixture for the web driver |
| `scripts/verify-spec-outputs.sh` | Structural check of the three Stage 0/1 output files |
| `scripts/gate-check.py` | Refuses auto-accept when no independent gate covers a finding's class |
| `scripts/spec-diff.py` | Checks a spec amendment against its decision log before re-freeze |
| `ROADMAP.md` | Now / Done / Next / Later toward the best version of TAM |
| `POSITIONING.md` | What TAM is, who it is for, and how it differs from other tools |
| `CHANGELOG.md` | Notable changes per version |
| `LICENSE` | MIT |

## Using it in a new project

1. Run Stage 0/1 with this skill: say "interview me for a spec: <idea>", answer
   the forced-choice rounds until fixpoint, clear the `NOTE:` annotations, and
   freeze. It writes `spec/spec.md`, `spec/decisions.md`, and
   `spec/open-questions.md`. Without an agent, use
   `assets/stage-0-1-chat.prompt.md`, or run the manual web-chat loop in
   `The_Artifact_Method.md` §5 and draft against the Stage 1 structure (the
   built-in protocol caps the loop at 6 rounds / 90 questions).
2. Keep the spec at `spec/spec.md` (or in the repo root for the manual path).
   The spec is the asset.
3. Copy `assets/AGENTS.template.md` to the repo root as `AGENTS.md` and fill
   the placeholders: spec path, analyze/test/build commands, run/lint/format
   commands, and the driver commands if this project does device/web testing.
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
Check a run's three outputs structurally with:

```bash
scripts/verify-spec-outputs.sh spec
```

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

Same verb names, some different semantics (`wait` presence vs visibility,
`scroll-to`, `--id`): see the parity table in SKILL.md §Target bridge.

## Evidence

TAM is developed with TAM. This repository's own changes ran through the
method: the Stage 0/1 interview and freeze, read-only audit and design swarm
rounds, fix loops, and gated releases (v0.6.0 through v0.6.6). That is a real,
self-hosted case study, and it is fair to call it one: it shows the process is
usable and coherent on a non-trivial artifact. It is not independent
validation, because the same author builds the method and the artifact; a
public, metered write-up of a separate project is still to be written. §14 of
`The_Artifact_Method.md` holds the anchors.

## Support

Maintained by jjjardev, in the open. Issues, reviews, and pull requests are
welcome; response times are best-effort.

## License

MIT, see [LICENSE](LICENSE).
