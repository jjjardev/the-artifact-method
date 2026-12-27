# Driver quickstart (both drivers, one page)

<img src="https://raw.githubusercontent.com/jjjardev/the-artifact-method/v0.17.0/assets/demo/demo-doctor.gif" alt="webtap doctor and both driver selftests printing selftest ok" width="480">

The two drivers share one contract - single file, argparse, exit codes 0/1/2,
target-free `selftest` - but not identical semantics (parity traps
below). `--help` stays exhaustive; `docs/uitap.md` / `docs/webtap.md` hold the
field traps, `docs/flow.md` is the step reference.

Installed the skill instead of cloning? Run the same commands with
`<skill-dir>/scripts/` in place of `scripts/` (e.g.
`.agents/skills/the-artifact-method/scripts/webtap.py`).

## First run

```bash
# Web: install, then diagnose the stack before blaming a flow
python3 -m pip install playwright==1.64.0 && python3 -m playwright install chromium
python3 scripts/webtap.py doctor        # python + playwright + browser launch
python3 scripts/webtap.py selftest      # logic checks, no browser needed

# Android: python3 3.10+ and adb only
python3 scripts/uitap.py selftest
adb devices                              # must list your device as "device"
```

## The verbs you'll live in

| Verb | Web (`webtap.py`) | Android (`uitap.py`) |
|---|---|---|
| Look | `dump-labels [--json]` | `dump-labels [--json]` (bounds/centers) |
| Act | `tap "Label" [--expect X] [--button right]` | `tap "Label" [--expect X]` (`--strict` misses on ambiguity) |
| Type | `text --into Label value` (dates: `MM/DD/YYYY` ok) | `text --into Label value` (settle-waits after focus) |
| Prove | `assert Label --text-contains/--count/--attr` (`--count 0` passes) | `find Label` (exit 1 on miss, similar-label hints) |
| Capture | `shot name [--save-to PATH]` | `shot name [--scale 0.5] [--receipt]` |
| Stage | - | `shell <command...>` (adb staging/cleanup) |

Read-only helpers: `wait-stable` (settle detection), `notifications` (Android
shade census), `screen`, `doctor` (web).

## Flows for anything multi-step

Standalone commands are stateless per invocation. Anything longer than one
action belongs in `flow <file.json>` - one session, per-step screenshots and
receipts, `latest-flow` symlink at the newest run. Step schema:
[docs/flow.md](flow.md). Treat flow files as executable code; flow selector
labels under `spec/flows/` must appear in the active spec at freeze
(`"_external": true` opts out system-dialog steps).

## Parity traps

- `wait`: **presence** (Android tree) vs **visibility** (web page).
- `scroll-to`: swipe loop until found (Android) vs one-shot scroll-into-view (web).
- `--id`: Android resource-id vs web CSS selector.
- Multiple matches: Android takes the first (`--strict` opts into a miss) vs
  web strict miss by default.
- Full table: `references/target-bridge.md`. Set `TAM_PARITY_HINT=1` for a
  one-line reminder from either driver when switching mid-session.

## Evidence discipline

Defaults `.uitap/evidence`/`.webtap/evidence` and state dirs are gitignored
project runtime; for release set `UITAP_EVIDENCE_DIR`/`evidence_dir` outside
the repo, attach the zip, and never commit screenshots or runtime state
(`.webtap/` holds session credentials; curated `assets/demo/` is regenerated
by `maintainer/make_demos.py`). Scrub screenshots before sharing; physical
confirmations are tracked screenshots or `adb` output, not prose.
