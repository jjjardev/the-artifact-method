# Worked reference project — Offline Notes

A complete, tiny TAM run you can walk end-to-end from a clean clone: a frozen spec trio, a real single-file app, and driver flows that prove its acceptance criteria. It is a teaching example with synthetic data — illustrative, not evidence for the method (the evidence is the Monofile case study).

## The shape

| Artifact | Path | TAM stage |
|---|---|---|
| Frozen spec + decisions + open questions | `spec/spec.md`, `spec/decisions.md`, `spec/open-questions.md` | Stages 0/1 |
| App (single static page, no build) | `app/index.html` | Stage 2 (built from the spec) |
| Acceptance flows, one per AC | `flows/ac-1.json`, `ac-2.json`, `ac-3.json` | Stage 7 |
| AC → flow mapping | `spec/acceptance-flows.json` | Stage 7 tooling |

## Walk it

From the repo root:

```bash
# 1. Structural gates on the frozen trio (both must PASS)
scripts/verify-spec-outputs.sh examples/worked-reference/spec
python3 scripts/spec-diff.py examples/worked-reference/spec

# 2. Which ACs have flows? (all three, mechanically)
python3 scripts/ac-runner.py coverage examples/worked-reference/spec

# 3. Serve the app and run the acceptance flows:
python3 -m http.server 8765 --directory examples/worked-reference/app &
python3 scripts/ac-runner.py run examples/worked-reference/spec --json
# expect every AC verdict PASS, each with an evidence directory

# 4. Or drive it by hand with the web driver:
python3 scripts/webtap.py flow examples/worked-reference/flows/ac-1.json
```

Run the three flows **in order, from a clean browser state** (`rm -rf .webtap`
in the serving cwd): AC-2 ("reload keeps the note") and AC-3 precondition on
AC-1's saved note persisting in webtap's storage state — that shared state is
the persistence being proven. The committed flows target
`http://127.0.0.1:8765/`; serve on that port or edit the URLs. `tests/worked_reference_smoke.py` automates the whole run (ephemeral port, rewrites flow URLs, asserts all-PASS) and runs in CI.

What each stage produced is visible in the files: the Scribe interview froze six decisions (D1–D6, none open), the builder implemented exactly §§3–4 of the spec (offline page, localStorage persistence, per-note delete, empty-input and corrupt-storage handling), and Stage 7 walks AC-1..AC-3 black-box through the browser — add, reload-persists, delete — with per-step screenshots and receipts as evidence.
