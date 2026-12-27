# The Artifact Method

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-reversed.svg"><img src="assets/logo-mark.svg" alt="The Artifact Method logo" width="160"></picture></p>

The Artifact Method (TAM) is a spec-driven **software factory pipeline**: a
human who writes little or no code owns intent, a frozen contract, sequencing
and gates, while AI agents build, audit, package, test and release real
software. One pipeline from elicited decisions to an evidenced release.

TAM works for new and existing apps through explicit lanes — greenfield,
brownfield-fix, brownfield-extension, legacy single-file — scaling ceremony to
stakes (`references/lanes.md`). It is for a solo developer with an agent who
can judge results hands-on, not a team process or security-critical work.

> **Not for:** teams, security-critical work, or discovery-first products.
> **Today:** Android (Flutter) is driver-tested; web is driver-level only; iOS
> is untested.
> **Proof:** self-hosted releases, Monofile and CubbiFile case studies, and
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

Start a fresh session after installing, then say:
**`interview me for a spec: <your idea>`**. Round 1 must show a
`Context completeness: <nn>%` meter; if not, invoke the skill explicitly
(e.g. `/the-artifact-method` in opencode) or reinstall. Answer the forced-choice
rounds, clear `NOTE:` lines, freeze, and give the one-shot brief. Try one round
first (`examples/round1-excerpt.md`) or inspect a minimal trio
(`examples/minimal-spec/`).

Without an agent, copy `assets/stage-0-1-chat.prompt.md` into any chat AI and
replace the `SEED:` line with your idea.

Pin a release tag and verify `SHA256SUMS` before use (`SECURITY.md`). The latest
`skills` CLI needs Node.js 22.20+; older Node uses
`npx skills@1.5.6 add jjjardev/the-artifact-method`. Manual install: copy the
folder into `.agents/skills/` (project) or `~/.config/opencode/skills/`
(opencode global), or unzip `the-artifact-method.zip` so `SKILL.md` sits at the
skill folder root. Canonical listing:
https://www.skills.sh/jjjardev/the-artifact-method. If the installer shows a
security report, read it; never pass `--bypass-audit`. The drivers send
nothing except the adb/browser actions you invoke.

**Pick your depth (1-4):** 1 = interview to frozen spec (one sitting); 2 = +
one-shot build + triage; 3 = + audit and design swarms; 4 = + package,
device/browser acceptance, fix, release. Most projects live in depths 1-2.

## What it gives you

- Ordered path from contract to release; parallel reads, single-context
  stateful work, plus an opt-in parallel build lane with write-scope receipts
  and interface preflight (`references/parallel-build.md`, `scripts/scope-check.py`).
- Durable state: `HANDOFF.md` at gates, pre-freeze abstract, cold review, context fitting, receipts.
- A 15-row `## What's next?` guide (`references/whats-next.md`) plus a concise
  primer when invoked with no prompt, and the built-in Stage 0/1 engine
  (`spec/spec.md`, `spec/decisions.md`, `spec/open-questions.md`).

## Demo assets

<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.18.0/assets/demo/demo-round1.gif" alt="Round 1 reenactment: forced-choice questions, expert defaults, Context completeness: 38%" width="480">
<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.18.0/assets/demo/demo-evidence.png" alt="Flow evidence composite with receipt and TEST_NOTES verdict" width="480">
<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.18.0/assets/demo/demo-webtap.gif" alt="webtap confirm flow" width="480"><img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.18.0/assets/demo/cubbifile-library.png" alt="CubbiFile library" width="200"><img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.18.0/assets/demo/cubbifile-weather.png" alt="CubbiFile weather" width="200">

## Scope and requirements

Stage 0/1 needs no driver and works for anything describable in questions.

| Target | Status |
|---|---|
| Android (Flutter first) | Driver-tested via `scripts/uitap.py` (adb + uiautomator) |
| Web | Playwright driver verified at driver level (`scripts/webtap.py`) |
| iOS and other stacks | Untested; accessibility-tree driven with coordinate fallback |

- **Android driver:** python3 3.10+, `adb` on PATH (or `ADB`), a device/emulator
  (`ANDROID_SERIAL`; `UITAP_EVIDENCE_DIR` relocates evidence).
- **Web driver:** python3 3.10+, `python3 -m pip install playwright==1.64.0`,
  `python3 -m playwright install chromium`.
- **Chat edition:** no install (`assets/stage-0-1-chat.prompt.md`); optional
  mobile-mcp wiring (`references/target-bridge.md`); local equivalents cover
  gates when no git host exists.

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

1. Say `interview me for a spec: <idea>`, answer rounds to fixpoint, clear
   `NOTE:` lines, freeze; the Scribe writes `spec/spec.md`, `spec/decisions.md`
   and `spec/open-questions.md` (caps: 6 rounds / 90 questions).
2. Copy `assets/AGENTS.template.md` to `AGENTS.md` and fill placeholders
   (`<PROJECT>`, `<SPEC_FILE>`, `<SKILL_DIR>`, commands, driver paths).
3. Say *"create this application from the spec; do not push it yet."* Follow
   the pipeline and `## What's next?` at each gate.
4. Optional after release or loop end: ask for a beta report (`write a beta
   report on your TAM experience`) or the final report (`write the final
   report`); validate with `check`. Optional, never a release gate; never
   include secrets.

Check the trio structurally (substitute your install path):

```bash
.agents/skills/the-artifact-method/scripts/verify-spec-outputs.sh spec
.agents/skills/the-artifact-method/scripts/spec-diff.py spec
```

PASS means structurally sound (headers, numbering, citations, freeze state,
AC/flow lint), not that the spec is good; quality is the review loop's job.

## Drivers and evidence

Drivers share one contract (single file, exit codes 0/1/2, target-free
`selftest`, per-step evidence receipts). Android: `scripts/uitap.py`; web:
`scripts/webtap.py`. Shared steps: `docs/flow.md`; quickstart:
`docs/quickstart.md`; parity traps: `references/target-bridge.md`.

`scripts/ac-runner.py` maps each acceptance criterion to a flow or declared
manual/waived outcome and verifies evidence (`examples/worked-reference/`).
Keep evidence bundles outside the working tree, attach the zip to the release,
and never commit screenshots or runtime state; `.webtap/` holds session
credentials. Full evidence discipline, failure taxonomy, cost model and open
loops are in `The_Artifact_Method.md`.

## What's inside

| Path | Purpose |
|---|---|
| `SKILL.md` | Router: pipeline, laws, briefs, gates, stubs, `## What's next?` |
| `The_Artifact_Method.md` | Full reference: roles, taxonomy, kit, fact ledger |
| `references/` | Scribe protocol, taxonomy, defaults, spec template, target bridge, security axis, lanes, context fitting, parallel build, gate matrix, spec schema, `whats-next.md` |
| `docs/` | [`docs/STRUCTURE.md`](docs/STRUCTURE.md) map, driver walkthroughs, case studies ([Monofile](https://github.com/jjjardev/the-artifact-method/blob/v0.18.0/docs/case-study-monofile.md), [CubbiFile](https://github.com/jjjardev/the-artifact-method/blob/v0.18.0/docs/case-study-cubbifile.md), [independent study kit](https://github.com/jjjardev/the-artifact-method/blob/v0.18.0/docs/independent-case-study.md)) |
| `examples/` | `minimal-spec/` trio, `worked-reference/` runnable run, `round1-excerpt.md` |
| `assets/` | `AGENTS.template.md`, `HANDOFF.template.md`, `BETA-REPORT.template.md`, chat edition |
| `scripts/` | Runtime tools: `uitap.py`, `webtap.py`, `ac-runner.py`, `gate-check.py`, `spec-diff.py`, `scope-check.py`, `tam-time.py`, `beta-report.py`, `final-report.py`, `verify-spec-outputs.sh` |
| `maintainer/` | Release/version/demo tooling (repo-only) |
| `tests/` | Mechanical gates in `SWEEP` (repo-only) |
| `spec/` | This repo's frozen contract, review records and archive (repo-only) |
| `CHANGELOG.md`, `ROADMAP.md`, `POSITIONING.md`, `RELEASE.md`, `CONTRIBUTING.md` | History, direction, positioning, maintainer checklist |

## Evidence and support

TAM is developed with TAM (v0.6.0 through v0.18.0) — a self-hosted case, not
independent validation: [Monofile](https://github.com/jjjardev/the-artifact-method/blob/v0.18.0/docs/case-study-monofile.md)
and [CubbiFile](https://github.com/jjjardev/the-artifact-method/blob/v0.18.0/docs/case-study-cubbifile.md)
are same-author projects; participant beta runs (Locus Reader v1.0.0/v1.1.0)
exercised parallel builds, the security lens and a 39-file device corpus. An
independent metered case study is still owed; see
[§14](The_Artifact_Method.md#14-fact-ledger-evidence-anchors) and
[§11](The_Artifact_Method.md#11-cost--time-model). Issues and PRs welcome.

Maintained by jjjardev (best-effort). Fork from the latest tagged release
(MIT); releases are verifiable offline against `SHA256SUMS` (integrity only —
detects corruption, not replacement). License: [LICENSE](LICENSE).
Contributing/release: `CONTRIBUTING.md`; security: `SECURITY.md`.
