# Driver quickstart (both drivers, one page)

The two drivers share one contract — single file, argparse, exit codes
0/1/2, browser/device-free `selftest` — but not identical semantics (see
parity traps below). This page is the collapsed learning path; `--help`
stays exhaustive, `docs/uitap.md` / `docs/webtap.md` hold the field traps,
`docs/flow.md` is the step reference.

## First run (2 minutes each)

Installed the skill instead of cloning? Run the same commands with
`<skill-dir>/scripts/` in place of `scripts/` (e.g.
`.agents/skills/the-artifact-method/scripts/webtap.py`).

```bash
# Web: install, then diagnose the stack before blaming a flow
python3 -m pip install playwright==1.64.0 && python3 -m playwright install chromium
python3 scripts/webtap.py doctor        # python + playwright + browser launch
python3 scripts/webtap.py selftest      # logic checks, no browser needed
# expect: selftest ok (266 checks)

# Android: python3 3.10+ and adb only
python3 scripts/uitap.py selftest
# expect: selftest ok (144 checks)
adb devices                              # must list your device as "device"
```

## The five verbs you'll live in

| Verb | Web (`webtap.py`) | Android (`uitap.py`) |
|---|---|---|
| Look | `dump-labels [--json]` | `dump-labels [--json]` (structured bounds/centers) |
| Act | `tap "Label" [--expect X] [--button right]` | `tap "Label" [--expect X]` (hides IME first; `--strict` misses on ambiguity) |
| Type | `text --into Label value` (dates: `MM/DD/YYYY` ok) | `text --into Label value` (settle-waits after focus) |
| Prove | `assert Label --text-contains/--count/--attr` (`--count 0` passes) | `find Label` (exit 1 on miss, similar-label hints) |
| Capture | `shot name [--save-to PATH]` | `shot name [--scale 0.5] [--receipt]` |

Reads with no target app changes: `wait-stable` (settle detection),
`notifications` (Android shade census), `screen`, `doctor` (web).

## Flows for anything multi-step

Standalone webtap commands are stateless per invocation (page memory does
not survive; DOM verbs reopen the last URL). Anything longer than one
action belongs in `flow <file.json>` — one session, per-step screenshots +
receipts, `latest-flow` symlink at the newest run. Step schema:
[docs/flow.md](flow.md). Treat flow files as executable code.

## Parity traps (the re-read tax, minimized)

- `wait`: **presence** (Android tree) vs **visibility** (web page).
- `scroll-to`: swipe loop until found (Android) vs one-shot scroll-into-view (web).
- `--id`: Android resource-id vs web CSS selector.
- Multiple matches: Android takes the first (warns; `--strict` opts into a miss) vs web strict miss by default.
- Full parity table: `references/target-bridge.md`. Set
  `TAM_PARITY_HINT=1` in the environment to get a one-line reminder from
  either driver when you switch mid-session.

## Evidence discipline

Run flows from a working/evidence directory outside the repo; attach the
evidence zip at release (Stage 9); never commit screenshots or runtime
state (`.webtap/` holds session credentials — gitignore it). Screenshots
can contain personal data redaction can't see — scrub before sharing.
