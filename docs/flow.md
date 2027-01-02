# Flow step reference (both drivers)

One JSON list of step objects, run in one session (`webtap.py flow` /
`uitap.py flow`). First non-zero step aborts and propagates its exit code;
every step gets a screenshot + JSON receipt under a timestamped evidence
directory (`latest-flow` symlink in the evidence root points at the newest
run). Full preflight validates every step before anything executes.

## The translation rule (read this, skip the source)

Each step is `{"cmd": "<verb>", ...}`. Every other key becomes the verb's
CLI form automatically:

- **Positional keys** (table below) are placed where the CLI takes them.
- **Any other key** becomes `--key_name` → `--key-name <value>`:
  booleans emit the flag only when `true`, `null` emits nothing, a list
  emits `--flag v1 v2…`. So CLI flags need no per-verb schema — if a flag
  exists on the verb's `--help`, the same key works in a step.
- Keys starting with `_`, plus `note`/`comment`, are ignored.
- Repeatable flags (`--header`, `--form` on webtap `http`) take a list
  (one flag per item) or a dict (`{"form": {"a": "1"}}`).
- Shot/`--save`/`--save-body` paths are confined (basename) to the step's
  evidence directory.
- Webtap only: a step may set `"dialog": "accept"` for a `confirm()`-gated
  action on that step only (never commit it in `.webtap.json`).
- UITAP only: a `shell` step runs `adb shell` on the one device for staging
  or cleanup, e.g. `{"cmd": "shell", "command": ["rm", "-f", "/sdcard/x"]}`.
  `command` must be a non-empty list of non-empty strings; pass shell
  operators through `["sh", "-c", "..."]`.
- vNext flow rules: flows live at `spec/flows/<name>.json`; a step may add
  `"rules": ["feature.slug", ...]` to name the rules it proves. A rule passes
  only when every step naming it ran and passed (see
  [../references/build-and-verify.md](../references/build-and-verify.md)).
  Legacy v0.x flow-label freeze checks remain in the archived legacy tools.

## Positional keys by verb

| Verb | Positional key(s) | Notes |
|---|---|---|
| `goto`, `url`, `title`, `http` | `url` | Relative needs `base_url` (webtap) |
| `find`, `dump-labels`, `wait`, `wait-gone`, `scroll-to`, `assert` | `label` | Plus selector flags (`--id` etc. as keys) |
| `tap` | `label` (alias `target`) | Or `xy: [x, y]`; `button: "right"` for context menus (webtap) |
| `text` | `value` | `--into` is a flag key on webtap `text`/`clear` |
| `upload` (webtap) | `files` (list) | Selector via `into` (alias `label`), `--id`, or `--role` |
| `select` (webtap) | `values` (list) | Each token tried as option value, then visible label; selector via `into` (alias `label`), `--id`, or `--role` |
| `key` | `name` | Single characters incl. punctuation (`/`, `?`, `,`) work |
| `shot` | `name` | |
| `scroll` (webtap) | `direction` | Wheel-scroll the viewport |
| `swipe` | `direction` or `coords` | Webtap: CDP touch; uitap: adb gesture |
| `shell` (uitap) | `command` (list) | non-empty list of non-empty adb shell words; `["sh", "-c", "..."]` for operators |
| `flow` | `file` | Nested flows are rejected |

Uitap positional keys mirror the above (`value`, `name`, `coords` for
`swipe`, `name` for `shot`); where semantics differ (wait presence vs
visibility, `--id`, multiple matches), see [uitap.md](uitap.md) and
[webtap.md](webtap.md).

## Assertion, upload, swipe steps (webtap)

```json
[
  {"cmd": "goto", "url": "http://localhost:3000/"},
  {"cmd": "wait", "label": "Library"},
  {"cmd": "assert", "label": "2 books", "count": 2},
  {"cmd": "assert", "label": "Progress", "text_equals": "2/6"},
  {"cmd": "assert", "label": "Progress", "text_contains": "2/"},
  {"cmd": "assert", "label": "Open", "attr": "aria-expanded", "equals": "true"},
  {"cmd": "upload", "into": "Import file", "files": ["./books.csv"]},
  {"cmd": "select", "into": "Holiday type", "values": ["holiday"]},
  {"cmd": "text", "into": "Start date", "value": "12/25/2026"},
  {"cmd": "tap", "label": "Book card", "button": "right"},
  {"cmd": "swipe", "direction": "down", "distance": 900},
  {"cmd": "shot", "name": "after-import"}
]
```

`assert` takes exactly one mode (`text_equals`, `text_contains`, `count`,
or `attr` + `equals`); a mismatch exits 1 with got/want in the receipt.
`count: 0` is a passing absence assertion, not a miss. Date fields take
`yyyy-mm-dd` or `MM/DD/YYYY` in `text` (focused or `--into`, associated or
not); focused `text` replaces by default (`append: true` keeps the legacy
cursor-insert). Mobile emulation is a run flag, not a step:
`webtap.py --mobile --viewport 390x844 flow …`.
`wait` only proves *at least one* match is visible — it does not narrow
multiple matches for `find`/`tap`, which stay strict (`--nth` or a
position flag disambiguates).

## Evidence layout

Per run: `index.json` (verdict + environment), `TEST_NOTES.md`, and
`step-NN/` per step (screenshot, `receipt.json`, step artifacts).
`latest-flow` in the evidence root symlinks to the newest run directory.
Keep bundles outside the repo working tree; scrub secrets and attach the
desired evidence zip to the release (Stage 5 Ship); do not commit screenshots
or runtime state.
