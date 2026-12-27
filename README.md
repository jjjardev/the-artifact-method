# The Artifact Method

The Artifact Method (TAM) is a spec-driven development pipeline for shipping
real software with AI agents while a human owns the decisions that matter: the
human defines intent, freezes a written specification, decides what happens
next, and guards the gates. Agents do implementation, audits, deployment
mechanics, and device testing. The push is the payment; the sweep is the price.

TAM works for new and existing apps: one pipeline with explicit lanes
(greenfield, brownfield-fix, brownfield-extension, legacy single-file) that
scale ceremony to stakes (`references/lanes.md`). It is for a solo developer
working with an agent who can judge the result hands-on and answer
forced-choice questions, not a team process or security-critical work.

> **Not for:** teams, security-critical work, or discovery-first products.
> **Today:** Android (Flutter) is driver-tested; web is driver-level only; iOS
> is untested.
> **Proof:** self-hosted releases, the Monofile and CubbiFile case studies, and
> participant beta runs; no independent metered study yet
> ([§14](The_Artifact_Method.md#14-fact-ledger-evidence-anchors)).
> **Cost:** an evening of your time plus your agent host's subscription/API
> (the skill is MIT).

**Names in one line:** the human is the **Oracle**; the agent interviews as
**Scribe**, builds as **Builder**, and audits as the **Swarm**.

## Start here

With an Agent Skills host (opencode, Claude Code, Codex, Cursor, …):

```bash
npx skills@1.5.6 add jjjardev/the-artifact-method
```

Start a fresh agent session after installing, then say:
**`interview me for a spec: <your idea>`**. Round 1 must show a
`Context completeness: <nn>%` meter; if it does not, invoke the skill
explicitly (e.g. `/the-artifact-method` in opencode) or reinstall. Answer the
forced-choice rounds, clear `NOTE:` lines, freeze, and give the one-shot brief.
Try one round first if you only want to see the method
(`examples/round1-excerpt.md`); a minimal filled trio is in
`examples/minimal-spec/`.

Without an agent, copy `assets/stage-0-1-chat.prompt.md` into any chat AI and
replace the `SEED:` line with your idea.

Pin a release tag and verify its `SHA256SUMS` before use (see `SECURITY.md`).
The latest `skills` CLI needs Node.js 22.20+; older Node uses
`npx skills@1.5.6 add jjjardev/the-artifact-method`; below Node 18 upgrade
first. Manual install: copy the folder into `.agents/skills/` (project) or
`~/.config/opencode/skills/` (opencode global), or unzip the release's
`the-artifact-method.zip` so `SKILL.md` sits at the skill folder root. Ignore
stale skills.sh listings; the canonical listing is
https://www.skills.sh/jjjardev/the-artifact-method. If the installer shows a
security rating, read its linked report before proceeding and never pass
`--bypass-audit`; the drivers send nothing except the adb/browser actions you
invoke.

**Pick your depth (1-4):** 1 = Stage 0/1 only (interview -> frozen spec,
one sitting); 2 = + one-shot build + hands-on triage (same day); 3 = + audit
and design swarms (~an hour or two of review); 4 = + package, device/browser
acceptance, fix, release. Most projects live in depths 1-2; use 3-4 to ship.
Times are rough, unmetered first-run estimates.

## What it gives you

- A stage order that works: contract, one-shot build, hands-on triage, two
  read-only swarm rounds, solo package, device acceptance, fix, release.
- Topology rules: parallel agents for reading, one context for stateful or
  irreversible work.
- Lanes instead of two methods, with ceremony scaled to stakes.
- A session practice that survives long builds: `HANDOFF.md` at gates, a
  pre-freeze abstract, a cold spec review loop, context fitting, and an opt-in
  parallel build lane with write-scope receipts and an interface preflight
  (`references/parallel-build.md`, `scripts/scope-check.py --preflight`).
- Evidence before claims: receipts, numbered device screenshots, a 15-row
  `## What's next?` checkpoint guide (`references/whats-next.md`), and a
  concise primer with no prompt when you invoke the skill with no brief.
- A built-in Stage 0/1 engine (`spec/spec.md`, `spec/decisions.md`,
  `spec/open-questions.md`) with verifiers and amendment checks.

## Demo assets

<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.17.0/assets/demo/demo-round1.gif" alt="Round 1 reenactment: forced-choice questions, expert defaults, Context completeness: 38%" width="480">
<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.17.0/assets/demo/demo-webtap.gif" alt="webtap flow tapping confirm-gated delete on a localhost page" width="480">
<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.17.0/assets/demo/demo-evidence.png" alt="Flow evidence composite with receipt and TEST_NOTES verdict" width="480">
<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.17.0/assets/demo/cubbifile-library.png" alt="CubbiFile library captured during TAM device acceptance" width="200">
<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.17.0/assets/demo/cubbifile-weather.png" alt="CubbiFile weather app with restored data" width="200">

## Scope and requirements

Stage 0/1 needs no driver and works for anything describable in questions.
Driver-tested acceptance today:

| Target | Status |
|---|---|
| Android (Flutter first) | Driver-tested via `scripts/uitap.py` (adb + uiautomator) |
| Web | Playwright driver verified at driver level (`scripts/webtap.py`), not yet a shipped web product |
| iOS and other stacks | Untested; the design is accessibility-tree driven with a coordinate fallback |

- **Android driver:** python3 3.10+, `adb` on PATH (or `ADB` env var), a
  connected device or emulator (`ANDROID_SERIAL` selects one;
  `UITAP_EVIDENCE_DIR` relocates flow evidence).
- **Web driver:** python3 3.10+, `python3 -m pip install playwright==1.64.0`,
  `python3 -m playwright install chromium` (firefox/webkit selectable).
- **Chat edition:** no install; `assets/stage-0-1-chat.prompt.md`.
- **Optional:** mobile-mcp wiring for an interactive device path (snippet in
  `references/target-bridge.md`). A git host/GitHub Actions helps but local
  equivalents exist for every gate.

## Canonical command inventory

Commands are pinned against each script's `--help`; use them verbatim.

| Tool | Command | Purpose |
|---|---|---|
| Spec verifier | `scripts/verify-spec-outputs.sh spec` | Check the three Stage 0/1 outputs (also `selftest`, `--emit-manifest FILE`) |
| Amendment check | `scripts/spec-diff.py spec` | Verify amendment citations before re-freeze (also `selftest`) |
| Gate check | `scripts/gate-check.py FINDINGS` | Refuse auto-accept without an independent gate (also `selftest`) |
| Acceptance runner | `scripts/ac-runner.py coverage spec` | Map and execute acceptance flows; `run --cache-dir DIR --artifact FILE --target-runtime STR` caches verified evidence (also `manifest`, `selftest`) |
| Scope check | `scripts/scope-check.py PARTITION.json --diff-paths FILE` | Reject out-of-scope parallel diffs; `--preflight` checks interfaces (also `--path P`, `selftest`) |
| Gate timing | `scripts/tam-time.py LOG --gate-id ID [--tokens N] [--requests N] -- CMD` | Append `{gate, elapsed_s, exit}` plus optional metering keys; `report LOG [--json]` aggregates (also `selftest`) |
| Beta report | `scripts/beta-report.py new REPORT --from-handoff HANDOFF.md` | Optional post-release TAM experience report; `check REPORT` validates and rejects obvious secret patterns (also `selftest`) |
| Final report | `scripts/final-report.py build REPORT --spec-dir spec --handoff HANDOFF.md` | Optional post-loop run record from contract, meter timeline, gates, open loops, evidence; `check REPORT` validates (also `selftest`) |
| Android driver | `scripts/uitap.py selftest` | Driver checks, no device (also `version`, `shot`, `flow`, `shell`, `serve`) |
| Web driver | `scripts/webtap.py selftest` | Driver checks, no browser (also `version`, `shot`, `flow`, `doctor`, `serve`) |
| Release builder | `maintainer/make_release.py X.Y.Z --dry-run` | Print/run the `SWEEP` and build release assets |
| Version bump | `maintainer/bump-version.py X.Y.Z --dry-run` | Apply the single version line across all live stamps |

## Using it in a new project

1. Run Stage 0/1: say "interview me for a spec: <idea>", answer the rounds to
   fixpoint, clear `NOTE:` lines, and freeze. The Scribe writes
   `spec/spec.md`, `spec/decisions.md`, and `spec/open-questions.md` (caps:
   6 rounds / 90 questions). Review by adding `NOTE:` lines; every revision is
   a new numbered decision.
2. Keep the spec at `spec/spec.md`; the spec is the asset.
3. Copy `assets/AGENTS.template.md` to `AGENTS.md` and fill the placeholders
   (`<PROJECT>`, `<SPEC_FILE>`, `<SKILL_DIR>`, commands, driver paths).
4. Give the one-shot brief: *"create this application from the spec; do not
   push it yet."* Then follow the pipeline and `## What's next?` at each gate.
5. Optional after release or loop end: ask the harness to `write a beta report
   on your TAM experience` or `write the final report`; validate with the
   matching `check` command. Optional, never a release gate; never include
   secrets in a report.

Check the trio structurally from your project root (substitute your install
path):

```bash
.agents/skills/the-artifact-method/scripts/verify-spec-outputs.sh spec
.agents/skills/the-artifact-method/scripts/spec-diff.py spec
```

PASS means structurally sound (headers, numbering, citations, freeze state,
AC/flow lint), not that the spec is good; quality is the review loop's job.
The archived `artifact-spec` skill was merged into TAM in v0.5.0; TAM is the
canonical skill.

## Drivers and evidence

Both drivers share one contract (single file, exit codes 0/1/2, target-free
`selftest`, per-step evidence receipts):

- **Android** (`scripts/uitap.py`): label/id/regex/position selectors,
  `flow` for acceptance passes, `shell` for adb staging (`docs/uitap.md`).
- **Web** (`scripts/webtap.py`): strict accessible-name selectors,
  storage-state session, `--dialog accept` for confirm()-gated submits, raw
  `http` status checks, `flow` (docs/webtap.md).
- Shared step reference: `docs/flow.md`; quickstart: `docs/quickstart.md`;
  parity traps: `references/target-bridge.md`. Committed live fixture:
  `tests/webtap_smoke.py`.

`scripts/ac-runner.py` maps each acceptance criterion to a flow or a declared
manual/waived outcome and runs with evidence verification
(`examples/worked-reference/`). Keep evidence bundles outside the repo working
tree, attach the zip to the release, and never commit screenshots or runtime
state; `.webtap/` holds session credentials. Full evidence discipline,
failure taxonomy, cost model, and open loops are in `The_Artifact_Method.md`.

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | Router: pipeline, laws, briefs, gates, stubs, `## What's next?` |
| `The_Artifact_Method.md` | Full human reference: roles, taxonomy, kit, fact ledger |
| `references/` | Scribe protocol, taxonomy, defaults, spec template, target bridge, security axis, lanes, context fitting, parallel build, gate matrix, spec schema, `whats-next.md` |
| `docs/` | [`docs/STRUCTURE.md`](docs/STRUCTURE.md) surface map, driver walkthroughs, case studies (absolute links: [Monofile](https://github.com/jjjardev/the-artifact-method/blob/v0.17.0/docs/case-study-monofile.md), [CubbiFile](https://github.com/jjjardev/the-artifact-method/blob/v0.17.0/docs/case-study-cubbifile.md), [independent study kit](https://github.com/jjjardev/the-artifact-method/blob/v0.17.0/docs/independent-case-study.md)) |
| `examples/` | `minimal-spec/` trio, `worked-reference/` runnable run, `round1-excerpt.md` |
| `assets/` | `AGENTS.template.md`, `HANDOFF.template.md`, `BETA-REPORT.template.md`, chat edition |
| `scripts/` | Runtime tools: `uitap.py`, `webtap.py`, `ac-runner.py`, `gate-check.py`, `spec-diff.py`, `scope-check.py`, `tam-time.py`, `beta-report.py`, `final-report.py`, `verify-spec-outputs.sh` |
| `maintainer/` | Release/version/demo tooling (repo-only) |
| `tests/` | Mechanical gates in `SWEEP` (repo-only) |
| `spec/` | This repo's own frozen contract, review records and archive (repo-only) |
| `CHANGELOG.md`, `ROADMAP.md`, `POSITIONING.md`, `RELEASE.md`, `CONTRIBUTING.md` | History, direction, positioning, maintainer checklist |

## Evidence and support

TAM is developed with TAM (v0.6.0 through v0.17.0). That is a self-hosted case,
not independent validation: [Monofile](https://github.com/jjjardev/the-artifact-method/blob/v0.17.0/docs/case-study-monofile.md)
(Flutter/Android, frozen spec rev 9, signed v1.0.0) and
[CubbiFile](https://github.com/jjjardev/the-artifact-method/blob/v0.17.0/docs/case-study-cubbifile.md)
(rebrand, hardening, 12 transferred apps, rev 28, public v1.0.0) are separate
projects by the same author; participant beta runs (Locus Reader v1.0.0 and
v1.1.0) exercised parallel builds, the security lens, and a 39-file device
corpus. An independent metered case study is still owed; see
[§14](The_Artifact_Method.md#14-fact-ledger-evidence-anchors) and
[§11](The_Artifact_Method.md#11-cost--time-model). Issues and PRs are welcome;
remember an independent case is the proof this method still owes its readers.

Maintained by jjjardev in the open (best-effort response). If unresponsive,
fork from the latest tagged release (MIT): tagged releases are self-contained
and verifiable offline against their `SHA256SUMS` (integrity only - detects
corruption, not replacement). License: [LICENSE](LICENSE). Contributing and
release steps: `CONTRIBUTING.md`; security: `SECURITY.md`.
