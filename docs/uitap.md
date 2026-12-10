# Android device driver (`scripts/uitap.py`)

The human walkthrough for the Android acceptance driver. For verbs and
flags agents read `uitap.py --help`; this page collects the traps found
in field use.

Black-box UI driver for Android device acceptance (stage 7). It talks to the
OS, not to the app: `uiautomator dump` reads the accessibility tree, and
`input tap` sends taps. One file, python3 plus adb only.

- Android only, framework agnostic. Works with any app that exposes
  accessibility labels: Flutter, Jetpack Compose, native Views, React Native.
  Falls back to raw coordinates for canvas only apps. Setup: see
  Requirements in the README.
- Selectors: label substring by default, plus flags (`--exact`, `--regex`,
  `--id`, …) — full list in `uitap.py --help`.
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

`flow` runs a JSON step list (`[{"cmd": "tap", "label": "Save"}, ...]`), writes
per-step evidence under `.uitap/evidence/flow-*/` (with a `latest-flow`
symlink at the newest run), aborts on the first failing step, and is
documented by `python3 scripts/uitap.py flow --help` plus the shared step
reference in [docs/flow.md](flow.md).
