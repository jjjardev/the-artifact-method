# Web driver (`scripts/webtap.py`)

The human walkthrough for the web acceptance driver. For verbs and
flags agents read `webtap.py --help` (first run: [docs/quickstart.md](quickstart.md));
this page collects the traps found in smoke testing.

Paths below use `scripts/` from a repo clone; with the skill installed,
substitute `<skill-dir>/scripts/` (see [docs/quickstart.md](quickstart.md)).

Black-box UI driver for web targets during Stage 4 Verify. It talks to the
browser, not to the app: Playwright's accessibility-first locators read roles
and accessible names, and real input events act on the page. One file, python3
plus the `playwright` package. Setup:

```bash
python3 -m pip install playwright==1.64.0
python3 -m playwright install chromium
```

- Framework agnostic: works with any web app that exposes accessible names
  (text, labels, aria-labels, placeholders). CSS via `--id` and raw
  coordinate taps are the fallbacks.
- Selectors: accessible-name substring by default, plus flags (`--exact`,
  `--regex`, `--role`, `--id`, …) — full list in `webtap.py --help`.
- Strict mode: multiple matches are a miss, not a guess
  (`MISS: 2 matches ...; use --nth`), unlike uitap.py which takes the first.
  Documented exceptions: `wait` passes when any match is visible,
  `scroll-to` takes the first match, and `text --into`/`clear --into` pick
  the first form control among matches. Note `wait` does not narrow
  multiple matches for `find`/`tap` — it answers "at least one visible?",
  while `find`/`tap` count all matches; disambiguate with `--nth` or a
  position flag. Relative URLs (`goto /x`, `http /void`) need a `base_url`
  (`.webtap.json` or `WEBTAP_BASE_URL`).
- Input vocabulary: `upload --into LABEL <file>...` sets files on a file
  input; `tap --button right` opens context menus; `key` accepts any
  single character including punctuation (`/`, `?`, `,`); `swipe` sends a
  CDP touch swipe for mobile handlers (`scroll` remains the wheel).
- Dates and selects: `text --into <label>` fills `<input type=date>` from
  `yyyy-mm-dd` or `MM/DD/YYYY` (segment entry via ISO `fill()`), resolving
  unassociated `<label>` elements to their following control; focused
  typing on a date field takes the same path. `select --into <label>
  <option>...` chooses by option value, falling back to visible label.
  Focused `text` replaces by default (select-all first) — `--append`
  restores cursor-insert; `--into` fills always replaced.
- Mobile emulation: viewport size alone is not mobile testing — combine
  `--viewport 390x844` with `--mobile` (`is_mobile` + `has_touch`, so
  `(pointer: coarse)` rules apply; chromium/webkit). Desktop 390px keeps
  a fine pointer. Both flags also exist as `.webtap.json` `viewport` /
  `mobile` keys and `WEBTAP_MOBILE`.
- Assertions in-flow: `assert <selector> --text-equals/--text-contains/
  --count N/--attr NAME --equals VALUE` exits 1 on mismatch with got/want
  in the receipt — no sidecar probe needed for count/text/attribute checks.
- Session model: stateless per command with a storage-state file
  (`.webtap/state.json`) so cookies and localStorage survive between
  commands. Log in once interactively (e.g. `--headed`) and let the state
  file carry the session — never put passwords in flow JSON (receipts
  redact typed values, but the flow file itself would be plaintext).
  DOM commands reopen the last visited URL automatically; page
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
  (`wait` visibility, `scroll-to`, `--id`): see [uitap.md](uitap.md) and the
  traps below.
- Raw HTTP: `http <url> --method POST --expect-status 419` sends a request
  through the browser context (session cookies included, redirects not
  followed by default so the raw status is reported). Use it when the check
  is about the HTTP status itself — a CSRF-less POST, a redirect, a 404 —
  rather than page behaviour. `--data`/`--form`/`--header` build the
  request; a mismatched `--expect-status`/`--expect-body` exits 1.
- Persistent serve mode: `webtap.py serve` runs the same JSON-lines loop as
  uitap (`{"argv": [...]}` in, `{"exit", "stdout", "stderr"}` out, JSON-only
  stdout, one pooled browser with a fresh context/page per request, relaunch
  after browser death, bad JSON exit 2 keep-alive, EOF closes browser);
  `ac-runner.py run` reuses one serve process per run with one-shot fallback.
- Evidence: state-changing commands write a screenshot (where meaningful) and
  a JSON receipt to `.webtap/evidence/`; flow runs write `index.json`,
  `TEST_NOTES.md`, and one evidence directory per step, with a `latest-flow`
  symlink pointing at the newest run. Full-page screenshots stitch the page:
  fixed/sticky chrome may repeat, and idle-hidden chrome is absent — judge
  chrome from a viewport or `--element` shot, not a full-page capture.
  Console and network activity roll into JSONL logs with query-string
  secrets redacted.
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
python3 scripts/webtap.py upload --into "Import file" ./books.csv
python3 scripts/webtap.py select --into "Holiday type" holiday
python3 scripts/webtap.py text --into "Start date" 12/25/2026
python3 scripts/webtap.py --mobile --viewport 390x844 goto http://localhost:3000/
python3 scripts/webtap.py assert "2 books" --count 2
python3 scripts/webtap.py assert "Maria Santos" --count 0   # absence check passes
python3 scripts/webtap.py doctor   # python/playwright/browser diagnosis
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

Full step reference (every verb's keys, the generic key→CLI translation,
upload/assert/swipe steps): [docs/flow.md](flow.md).

A step that clicks through a `confirm()` adds `"dialog": "accept"` (that step
only); a status-level check is a step like
`{"cmd": "http", "method": "POST", "url": "http://localhost:3000/void", "expect_status": 419}`
(relative URLs need `base_url` in `.webtap.json`).
