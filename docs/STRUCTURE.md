# Structure map

Read this file to find the single home of each statement in the TAM software
factory pipeline skill. Public paths are API (D3, D179): do not move or rename them.

| Surface | Role | What belongs here | Invariants |
|---|---|---|---|
| `SKILL.md` | Router for agents | Stage table, laws, briefs, stubs, `## What's next?` | ≤260 lines; no human rationale duplicated from Method (D166/D306) |
| `references/` | Depth behind stubs | `scribe-protocol.md`, `spec-template.md`, `question-taxonomy.md`, `expert-defaults.md`, `target-bridge.md`, `lanes.md`, `context-fitting.md`, `parallel-build.md`, `security-axis.md`, `whats-next.md`, `gate-matrix.json`, `spec-schema.json` | Every new reference gets a SKILL.md stub (DC-1) |
| `The_Artifact_Method.md` | Human working reference and rationale | Terminology, failure taxonomy, evidence ledger, method history | Owns the canonical terminology section (D163) |
| `README.md` | Install and overview | Install, canonical command inventory, briefs, links to depth | Absolute tag-pinned links to excluded files (D7) |
| `docs/` | Walkthroughs and structure map | `STRUCTURE.md` (this file), `quickstart.md`, `flow.md`, `uitap.md`, `webtap.md`, `independent-case-study.md`, Monofile and CubbiFile case studies | Tag-pinned embedded assets (D7/D164) |
| `scripts/` | Runtime tools | `tam.py` (+ `tamlib/`), `uitap.py`, `webtap.py`, `ac-runner.py`, `gate-check.py`, `spec-diff.py`, `scope-check.py`, `tam-time.py`, `beta-report.py`, `final-report.py`, `verify-spec-outputs.sh` | Stdlib-only; drivers are single files with selftests; tam uses `tamlib/` (D3/D169/D250/D290/D298); final report optional, never a gate, never include secrets |
| `maintainer/` | Maintainer-only tooling | `bump-version.py`, `make_release.py`, `make_demos.py` | `SWEEP` in `make_release.py` is the single source (D35) |
| `tests/` | Mechanical gates | `prompt_sync_check.py`, `hygiene_check.py`, `whats_next_check.py`, `spec_traceability.py`, `shipped_links_check.py`, `make_release_check.py`, `parity_corpus.py`, `gate_parity_check.py`, `fake_adb.py`, `uitap_smoke.py`, `webtap_smoke.py`, `worked_reference_smoke.py`, `tam_core_test.py`, `tam_verify_test.py` | `check()`-based assertions, no bare `assert` (D159) |
| `assets/` | Templates and chat edition | `AGENTS.template.md`, `HANDOFF.template.md`, `BETA-REPORT.template.md`, `stage-0-1-chat.prompt.md`, demo assets | Chat edition is the sole verbatim protocol duplicate (D14/D166); beta report is optional post-release (never a gate; never include secrets) (D289) |
| `spec/` | This repo's own frozen contract | `spec.md`, `decisions.md`, `open-questions.md`, review/audit records, `archive/historical-acs-v0.15.0.md`, `archive/historical-rules-v0.16.md`, `archive/historical-acs-v0.17.0.md`, `archive/historical-rules-v0.17.0.md`, `archive/historical-acs-v0.18.0.md`, `archive/historical-rules-v0.18.0.md`, `archive/historical-acs-v0.19.0.md`, `archive/historical-rules-v0.19.0.md` | Append-only decisions; archive holds pruned historical ACs/rules; excluded from the install zip (D2/D7/D291) |

## Layering rule (D166)

1. Put the shortest pointer in `SKILL.md`.
2. Put operational depth in `references/` behind a stub.
3. Put rationale, terminology and history in `The_Artifact_Method.md`.
4. Put install and the canonical command inventory in `README.md`.
5. Put walkthroughs in `docs/`.

Only `assets/stage-0-1-chat.prompt.md` duplicates protocol prose verbatim.
Trimmed prose stays pointer-length; one statement has one home. Run
`python3 tests/prompt_sync_check.py` and
`python3 tests/shipped_links_check.py` after edits to any shipped surface.
