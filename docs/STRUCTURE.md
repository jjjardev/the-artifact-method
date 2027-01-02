# Structure map

One rule is stated in one place. `SKILL.md` is the entry point; operational
depth lives in `references/`; templates in `templates/`; stack starters in
`stacks/`; runtime tooling in `scripts/`; legacy v0.x material in `legacy/`.

| Surface | Role | Notes |
|---|---|---|
| `SKILL.md` | Method router | Laws, stages, tiers, working rules, reference stubs |
| `references/` | Depth (five files) | `spec-format.md`, `tiers-and-review.md`, `security.md`, `build-and-verify.md`, `migrate.md` |
| `templates/` | Target project files | core, feature, delta, decisions, AGENTS, HANDOFF |
| `stacks/` | Starters | `python-cli`, `web`, `flutter` (generation only for flutter) |
| `scripts/` | Runtime tools | `tam.py` + `tamlib/`, `uitap.py`, `webtap.py`, `ac-runner.py`, `scope-check.py` |
| `docs/` | Walkthroughs | quickstart, drivers, comparison protocol, case-studies pointer |
| `examples/` | Complete vNext example | runnable with `tam check`/`tam verify` |
| `legacy/` | v0.x compatibility | `legacy/scripts/` verifiers, `legacy/references/spec-schema.json`, archived v0.x material (including the old `make_demos.py`) under `legacy/archive/` |
| `maintainer/` | Repo-only tooling | `make_release.py`, `bump-version.py`, `make_demos.py` |
| `tests/` | Repo-only gates | tam tests, drivers selftests/smokes, hygiene, links, manifest |

`tam.toml` + `spec/` is this repo's own vNext spec; `legacy/spec/` is the
frozen v0.19 contract kept checkable through `tam check --legacy`.
