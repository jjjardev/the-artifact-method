# Android device driver (`scripts/uitap.py`)

The human walkthrough for the Android acceptance driver. For verbs and
flags agents read `uitap.py --help` (first run: [docs/quickstart.md](quickstart.md));
this page collects the traps found in field use.

Paths below use `scripts/` from a repo clone; with the skill installed,
substitute `<skill-dir>/scripts/` (see [docs/quickstart.md](quickstart.md)).

Black-box UI driver for Android acceptance during Stage 4 Verify. It talks to the
OS, not to the app: `uiautomator dump` reads the accessibility tree, and
`input tap` sends taps. One file, python3 plus adb only.

- Android only, framework agnostic. Works with any app that exposes
  accessibility labels: Flutter, Jetpack Compose, native Views, React Native.
  Falls back to raw coordinates for canvas only apps. Setup: python3 3.10+,
  `adb` on PATH (or `ADB`), a device/emulator (`ANDROID_SERIAL`); see
  [quickstart.md](quickstart.md).
- Selectors: label substring by default, plus flags (`--exact`, `--regex`,
  `--id`, …) — full list in `uitap.py --help`.
- Reliability: taps land on the nearest clickable ancestor (the labeled node is
  often not the one that accepts the tap), `--retry` for animated screens,
  `--dry-run` to author safely, `--expect` to assert the next screen, transient
  uiautomator errors tolerated while polling, and taps/gestures hide the open
  keyboard first (opt out with `--no-hide-ime` on tap, swipe, and scroll-to;
  `wait`/`wait-gone` fail fast on fatal device errors instead of polling to
  timeout, while `wait-stable` polls to its timeout on dump failures).
- Multiple matches: substring selectors take the first match — `tap` warns
  prominently with the match count and chosen coordinates, and `--strict`
  turns ambiguity into a miss (exit 1) instead of tapping whichever card or
  button came first. Prefer `--exact`/`--nth`/position flags when a label
  word (e.g. "Watchlist") also appears inside other controls' labels.
- Miss hints: `find`/`tap` misses list similar labels. Flutter semantics
  append suffixes (`Downloads` is really `Downloads Tab 2 of 4`), which
  breaks `--exact`; substring or `--regex` is the reliable form there.
- Scroll direction is the *finger* direction: `scroll-to --direction up`
  (default) swipes up and reveals content below; `down` reveals content
  above. Swipes start at screen center — starting a swipe on a fixed
  header is a no-op, so ensure the center is inside the scrollable.
- `unauthorized` devices: the driver says so explicitly — unlock the device,
  accept the USB-debugging prompt, or set `ADB_VENDOR_KEYS=~/.android` if
  your `adbkey` lives elsewhere. `notifications` counts/lists shade entries
  by package so "0 completion notifications" is checkable in-contract.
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
python3 scripts/uitap.py shot 07_tracker --scale 0.5   # lighter receipt PNG
python3 scripts/uitap.py notifications --package com.example.app
python3 scripts/uitap.py shell df -h /data              # adb staging/space check
python3 scripts/uitap.py flow acceptance.json           # full sequence, one device
python3 scripts/uitap.py -s emulator-5554 --verbose find "In your list"
```

Flutter note: the driver sees only what Flutter exposes to the accessibility
tree — `Semantics(label: ...)` / `tooltip:` on icon buttons and real text
widgets. Unlabeled icon buttons are invisible to label selectors (use `--xy`
coordinates for those, and re-dump after navigation). Merged semantics can
concatenate sibling labels; prefer `--exact` or `--nth` when a row's labels
collide.

Sample flow (`acceptance.json`):

```json
[
  {"cmd": "tap", "label": "Add plant", "expect": "New plant"},
  {"cmd": "text", "into": "Name", "value": "Fern"},
  {"cmd": "tap", "label": "Save", "expect": "Plants"}
]
```

`flow` accepts one or more JSON step lists (preflighting every file and step before execution; each file gets its own evidence directory; abort on the first non-zero flow), writes
per-step evidence under `.uitap/evidence/flow-*/` (with a `latest-flow`
symlink at the newest run), aborts on the first failing step, and is
documented by `python3 scripts/uitap.py flow --help` plus the shared step
reference in [docs/flow.md](flow.md). The `shell` verb (and the matching flow
step, whose `command` must be a non-empty list of non-empty strings) runs an
`adb shell` command for corpus staging and cleanup on the one device; it exits
1 when the device command fails. `uitap.py serve` runs a persistent JSON-lines
loop (one `{"argv": [...]}` request per line, one `{"exit", "stdout", "stderr"}`
response per line, JSON-only stdout, per-request isolation, bad JSON exit 2
keep-alive, EOF exit 0); `ac-runner.py run` reuses one serve process per run
with one-shot fallback.
