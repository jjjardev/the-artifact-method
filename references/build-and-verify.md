# Build, verify, ship, learn

## Build

Build a thin end-to-end slice on the real target with CI first, then the
rest. Record a spike result or documentation reference for any new dependency
or unproven platform API in the delta's optional `spike:` field. In `normal`
and `careful`, write acceptance tests for the delta before the build, by a
different context when available, and record `test_author` in the delta.

One builder by default. Parallelize only with three or more independent
modules, frozen interfaces, and a logged reason. Run `scope-check.py
PARTITION.json --preflight` before fan-out; the main context is the sole
writer/merger and owns shared surfaces. Never parallelize auth, security,
migrations, or cross-cutting refactors.

After three failed fixes, growing workarounds, or rationalizing a failure,
write the verified state to `HANDOFF.md` and reset into a fresh context.

## Verify and evidence

`tam verify --affected` checks rules touched by open deltas plus core
invariants; `tam verify --full` checks every effective rule. It writes
`.tam/evidence.json` with commit, mode, state hash, per-rule status, command,
and duration. Built-in `pytest` and `unittest` adapters pass only when the
linked test ran and passed; missing, skipped, and zero-collected tests fail. A
`command` template must exit zero only for a real pass. `human` checks stay
pending until approved; `waived` needs a reason.

A flow file is a JSON step list under `spec/flows/`; steps may carry
`"rules": ["feature.slug", ...]`. A flow rule passes only when every step
naming it ran and passed. Flows are executable code; use `uitap.py` or
`webtap.py` and keep evidence bundles outside the working tree.

For non-quick tiers, the structure gate fails files over `[structure]
max_lines` (default 800) and a failing `commands.lint`. Recommended complexity
limits are guidance for the stack, not a homegrown analyzer: keep modules
smaller and lint clean.

`tam verify --release` requires explicit `--full`, a clean git tree, fresh
runs with cache disabled, no failed or pending checks, and the approvals
defined in `references/tiers-and-review.md` (including `security-review` for
risk flags). Evidence is bound to the current files and commit; re-run after
any edit. Partial or stale evidence is reported as unknown by `tam status`.

## Ship

`tam merge <id>` applies a validated delta atomically and archives it under
`spec/history/`; merge before shipping. `tam ship --dry-run` prints the
configured release command after a passing full verify without side effects.
`tam ship` requires passing release evidence matching the current tree and
commit, no open delta, and no cache use; it runs only `commands.release` from
`tam.toml`, records the ship transition, and exits non-zero on failure.

Operator duties that `tam` does not perform: secret scanning, ignore-file
audit, publishing, and downloading published artifacts to verify checksums.
The release is not done until the Learn decision is recorded.

## Learn, metrics, and report

`tam learn <continue|change|stop> --outcome TEXT` records the Stage 6
decision after a ship transition; unknown outcomes are `not metered`. Metrics
append one JSON line per stage transition to `.tam/metrics.jsonl`: change ID,
tier, stage, timestamp, and optional tokens, human minutes, review rounds,
and blockers. Recording needs no commit; absent values are `not metered`.
`tam status` shows current change, blockers, pending human checks, pending
Learn, and metrics. `tam report` writes one optional report and redacts known
secret patterns; never include secrets.
