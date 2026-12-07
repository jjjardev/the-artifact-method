# The Artifact Method

The Artifact Method (TAM) is a development pipeline for shipping real software
with AI agents while a human owns the decisions that matter. The human defines
intent, freezes a written specification, decides what happens next, and guards
the gates. Agents do the implementation, the audits, the deployment mechanics,
and the device testing. TAM has been used to build and upgrade projects for
jjjardev.

**Who it is for:** a solo developer working with an agent, who can already build
and ship, and wants a repeatable spec-first discipline plus evidence-based
acceptance. It assumes spec judgment, gate discipline, and test orchestration
(§8 of the reference); it is not a beginner tutorial, a team process, or a fit
for security-critical work.

## Quickstart (60 seconds)

With an Agent Skills host (opencode, Claude Code, Codex, Cursor, …):

```bash
npx skills add jjjardev/the-artifact-method
```

then say: **`interview me for a spec: <your idea>`**. Answer the forced-choice
rounds, clear the `NOTE:` lines, freeze, and give the one-shot brief.

Without an agent, paste `assets/stage-0-1-chat.prompt.md` into any chat AI with
your idea on the `SEED:` line.

## Pick your tier

You do not have to run the whole pipeline. Each tier buys a failure class:

| Tier | Run | Buys |
|---|---|---|
| 1 | Stage 0/1 only: interview → frozen spec | Silent-assumption failures, before any code |
| 2 | + one-shot build + hands-on triage | Omissions and obvious UX defects |
| 3 | + audit swarm (correctness, then design) | Races, over-strict validation, design drift |
| 4 | + package, device/browser test, fix, release | Gesture, layout, and field defects; shipped evidence |

Most projects should live in tiers 1–2; go to 3–4 only when you will ship and can gate it.

## What it gives you

- A stage order that works: contract, one-shot build, hands-on triage, two
  read-only swarm rounds (correctness, then design), solo package (release
  candidate), device acceptance, fix loop, re-release.
- Topology rules: parallel agents for reading, one context for stateful or
  irreversible work such as deployments, releases, and secrets.
- Gate discipline: verification at checkpoints (analyzer, tests, pre-push
  sweep, CI, device run), not per-finding review.
- Reusable briefs: short prompts that point at artifacts instead of carrying
  context themselves.
- A built-in Stage 0/1 engine: this skill runs the Scribe interview and writes
  the frozen contract as `spec/spec.md`,
  `spec/decisions.md`, and `spec/open-questions.md`. No second skill needed.

## Scope

Designed for, and driver-tested on, Android mobile apps built with Flutter.
That is the path the bundled Android driver was built for. A second bundled driver covers web
acceptance with Playwright; it is verified at driver level (selftest plus a
local smoke run), not yet on a shipped web product. The method and both drivers are framework-agnostic by design
(accessibility labels with a coordinate fallback), and the intent is to
broaden the skill to iOS and other stacks as new case studies are run.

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
| `The_Artifact_Method.md` | Full reference (v1.7.5) for the human Artifact Author. Agents load `SKILL.md`. |
| `SKILL.md` | The method as an invocable skill: Stages 0/1 Scribe protocol, stages, laws, gates, briefs |
| `references/` | Stage 0/1 deep content: question taxonomy and meter weights, expert defaults, spec template |
| `assets/AGENTS.template.md` | Project governance template. Copy into each repo as `AGENTS.md` and fill the placeholders. |
| `assets/stage-0-1-chat.prompt.md` | No-install chat edition of the Stage 0/1 interview |
| `scripts/uitap.py` | Android device-test driver (adb plus uiautomator), with a `flow` runner. Details below. |
| `scripts/webtap.py` | Web acceptance driver (Playwright), with a `flow` runner. Details below. |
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

## Device driver (`scripts/uitap.py`)

Black-box UI driver for Android device acceptance (stage 7). It talks to the
OS, not to the app: `uiautomator dump` reads the accessibility tree, and
`input tap` sends taps. One file, python3 plus adb only.

- Android only, framework agnostic. Works with any app that exposes
  accessibility labels: Flutter, Jetpack Compose, native Views, React Native.
  Falls back to raw coordinates for canvas only apps. Setup is covered in
  Requirements above.
- Selectors: substring by default, plus `--exact`, `--regex`, `--id`,
  `--package`, `--case-sensitive`, `--nth`, and position ordering
  (`--topmost`, `--bottommost`, `--leftmost`, `--rightmost`).
- Reliability: taps land on the nearest clickable ancestor (the labeled node is
  often not the one that accepts the tap), `--retry` for animated screens,
  `--dry-run` to author safely, `--expect` to assert the next screen, transient
  uiautomator errors tolerated while polling, and gestures hide the open
  keyboard first (opt out with `--no-hide-ime` on swipe and scroll-to;
  `wait`/`wait-gone` fail fast on fatal device errors instead of polling to
  timeout, while `wait-stable` polls to its timeout on dump failures).
- Exit codes: 0 hit or success, 1 miss or timeout, 2 device or usage error.
- Traps found in testing: label matching is substring based, so a tap on
  "Allow" can hit the dialog title first (use `--exact` or coordinates); the
  keyboard moves fields between dump and tap, so re-dump after transitions; the
  first keystroke after a navigation can be swallowed during the focus change,
  so `text --into` now taps and waits for the screen to settle before typing
  (opt out with `--no-settle`); multi-line labels are normalized to
  single spaces, so "#1 Solo" matches a row rendered across lines; `%s`
  is the device-side space token, so literal `%s` input is typed by
  segmenting it, and `--exact` with `--regex` is rejected up front.

Usage:

```bash
python3 scripts/uitap.py dump-labels                    # all labeled nodes
python3 scripts/uitap.py dump-labels --json             # machine readable
python3 scripts/uitap.py find "Save" --exact            # exit 1 on miss
python3 scripts/uitap.py find "#1" --topmost --json     # ordered, structured
python3 scripts/uitap.py tap "Unlock" --expect "Series.csv"
python3 scripts/uitap.py tap "Save" --retry 3
python3 scripts/uitap.py wait-gone "Loading"
python3 scripts/uitap.py wait-stable --save tree.xml
python3 scripts/uitap.py scroll-to "Series Two" --max 4
python3 scripts/uitap.py text --into "Search title or artist" --clear "solo"
python3 scripts/uitap.py text --into "Search title or artist" --no-settle "solo"
python3 scripts/uitap.py clear
python3 scripts/uitap.py key BACK
python3 scripts/uitap.py swipe up --distance 900
python3 scripts/uitap.py shot 07_tracker
python3 scripts/uitap.py flow acceptance.json           # full sequence, one device
python3 scripts/uitap.py -s emulator-5554 --verbose find "In your list"
```

`flow` runs a JSON step list (`[{"cmd": "tap", "label": "Save"}, ...]`), writes
per-step evidence under `.uitap/evidence/flow-*/`, aborts on the first failing
step, and is documented by `python3 scripts/uitap.py flow --help`.

## Web driver (`scripts/webtap.py`)

Black-box UI driver for web targets (stage 7). It talks to the browser, not
to the app: Playwright's accessibility-first locators read roles and
accessible names, and real input events act on the page. One file, python3
plus the `playwright` package.

- Framework agnostic: works with any web app that exposes accessible names
  (text, labels, aria-labels, placeholders). CSS via `--id` and raw
  coordinate taps are the fallbacks.
- Selectors: accessible-name substring by default, plus `--exact`, `--regex`,
  `--case-sensitive`, `--role`, `--id`, `--within`, `--nth`, and position
  ordering (`--topmost`, `--bottommost`, `--leftmost`, `--rightmost`).
- Strict mode: multiple matches are a miss, not a guess
  (`MISS: 2 matches ...; use --nth`), unlike uitap.py which takes the first.
  Documented exceptions: `wait` passes when any match is visible,
  `scroll-to` takes the first match, and `text --into`/`clear --into` pick
  the first form control among matches. Relative URLs (`goto /x`,
  `http /void`) need a `base_url` (`.webtap.json` or `WEBTAP_BASE_URL`).
- Session model: stateless per command with a storage-state file
  (`.webtap/state.json`) so cookies and localStorage survive between
  commands. DOM commands reopen the last visited URL automatically; page
  memory (form fields, JS variables) does not survive between commands. For
  multi-step runs use `flow <file.json>`: one browser, one sequence, first
  non-zero step aborts and propagates its exit code.
- Dialogs: native dialogs are auto-dismissed by default, so a
  `confirm()`-gated submit (e.g. voiding a payslip) cannot complete that
  way. Pass `--dialog accept` globally, or `"dialog": "accept"` on a single
  flow step, to accept them; every dialog is recorded in the receipt and
  the console log either way. Never commit `"dialog": "accept"` in a repo
  `.webtap.json` — it would silently enable blind acceptance for every run
  in that checkout. Same verb names as uitap, some different semantics
  (`wait` visibility, `scroll-to`, `--id`): see SKILL.md's parity table.
- Raw HTTP: `http <url> --method POST --expect-status 419` sends a request
  through the browser context (session cookies included, redirects not
  followed by default so the raw status is reported). Use it when the check
  is about the HTTP status itself — a CSRF-less POST, a redirect, a 404 —
  rather than page behaviour. `--data`/`--form`/`--header` build the
  request; a mismatched `--expect-status`/`--expect-body` exits 1.
- Evidence: state-changing commands write a screenshot and a JSON receipt to
  `.webtap/evidence/`; flow runs write `index.json`, `TEST_NOTES.md`, and one
  evidence directory per step. Console and network activity roll into JSONL
  logs with query-string secrets redacted.
- Exit codes: 0 success, 1 miss/timeout/expect failure, 2 usage or browser
  error. Fatal launch errors (browser not installed) fail fast instead of
  polling.
- Traps found in smoke testing: `networkidle` never fires on pages with
  websockets (dev servers), so it is best-effort after the load event; a
  fresh browser per command means type-then-tap sequences must live in a
  flow; element screenshots of zero-height elements time out; and
  `.webtap/state.json` is credential material, so gitignore `.webtap/`.

Usage:

```bash
python3 scripts/webtap.py goto http://localhost:3000
python3 scripts/webtap.py find "Sign in" --exact
python3 scripts/webtap.py tap "Sign in" --expect "Dashboard"
python3 scripts/webtap.py tap "Sign in" --dry-run
python3 scripts/webtap.py flow acceptance.json
python3 scripts/webtap.py --dialog accept flow acceptance.json   # confirm()-gated submits
python3 scripts/webtap.py http http://localhost:3000/void --method POST --expect-status 419   # raw status check
python3 scripts/webtap.py --headed --browser firefox goto http://localhost:3000/
python3 scripts/webtap.py console --since 30
python3 scripts/webtap.py network --filter api/
python3 scripts/webtap.py selftest
```

Sample flow (`acceptance.json`), the recommended way to run an acceptance
pass: one browser session, per-step evidence, one verdict.

```json
[
  {"cmd": "goto", "url": "http://localhost:3000/"},
  {"cmd": "wait", "label": "Library"},
  {"cmd": "shot", "name": "01-library", "full_page": true},
  {"cmd": "tap", "label": "Add Series"},
  {"cmd": "text", "into": "Title", "value": "Solo Leveling"},
  {"cmd": "tap", "label": "Save"},
  {"cmd": "wait", "label": "Solo Leveling"}
]
```

A step that clicks through a `confirm()` adds `"dialog": "accept"` (that step
only); a status-level check is a step like
`{"cmd": "http", "method": "POST", "url": "http://localhost:3000/void", "expect_status": 419}`
(relative URLs need `base_url` in `.webtap.json`).

## Evidence

TAM is developed with TAM. This repository's own changes ran through the
method: the Stage 0/1 interview and freeze, read-only audit and design swarm
rounds, fix loops, and gated releases (v0.6.0 through v0.6.5). That is a real,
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
