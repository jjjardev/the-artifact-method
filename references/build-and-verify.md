# Build, verify, ship, learn

## Build (Stage 3)

Build a thin end-to-end slice on the real target with CI first, then the rest.
Record a spike or documentation reference for any new dependency or unproven
platform API. Run the analyzer and tests after each small slice; keep the
slice green before expanding.

- One builder by default. Parallelize only with three or more independent
  modules, frozen interfaces, and a logged reason. Use `scope-check.py
  PARTITION.json --preflight` before fan-out; the main context integrates
  serially and owns shared surfaces. Never parallelize auth, security,
  migrations, or cross-cutting refactors.
- Acceptance tests for the delta are written before the build in `normal` and
  `careful`, by a different context when available; record `test_author`.
- Test runners: built-in `pytest` and `unittest` adapters pass only when the
  linked test ran and passed; missing, skipped, and zero-collected tests fail.
  The `command` template must exit zero only for a real pass.
- Structure gate: for non-quick tiers, `tam verify` fails files over
  `[structure] max_lines` (default 800) and a failing `commands.lint`.
  Recommended complexity limits are a guide, not a multi-language analyzer:
  split long modules and keep lint clean for the stack.

## Verify (Stage 4)

Run `tam verify --affected` while iterating; it checks rules touched by open
deltas plus `core.md` invariants. Run `tam verify --full` before release. It
writes `.tam/evidence.json` with commit, per-rule status, command, and
duration; unknown metadata stays `not metered`.

- Flow rules point at `spec/flows/<name>.json`; a flow step lists the rules it
  proves. A rule passes only when every step naming it ran and passed, even if
  a later step for another rule failed. Flows use `uitap.py` or `webtap.py`;
  run their `selftest` and smoke tests as applicable. Keep evidence outside
  the working tree.
- `tam verify --release` requires explicit `--full`, a clean git tree, fresh
  runs with cache disabled, no failed rules, no pending human checks, owner
  `scope` + `acceptance` + `release` approvals, and `security-review` when risk
  flags exist. Re-run after any edit.
- `human` checks are pending until `tam approve <rule-id>`; `waived` needs a
  reason. Both are first-class honest outcomes, not failures.

## Ship (Stage 5)

`tam ship --dry-run` prints the configured `commands.release` after a passing
full verify without side effects. `tam ship` requires release evidence matching
the current tree (commit and clean tree when git is present), no open delta,
and no cache use; it runs the release command from `tam.toml`, records the
ship transition, and exits non-zero on failure. Verify checksums by downloading
the published artifacts; archive the merged delta under `spec/history/`. The
release is not done until the owner approves and the outcome is reviewed.

## Learn (Stage 6) and reports

`tam learn <continue|change|stop> --outcome TEXT` records the decision after a
ship transition; use `not metered` for unknown numbers. `tam status` shows the
current change, blockers, pending Learn, and metrics; `tam report` writes an
optional generated report. Never include secrets. Unknowns and untested
platforms stay visible as honest open loops.
