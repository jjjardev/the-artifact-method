# Spec format

`tam` works from the project root: `tam.toml` plus `spec/`.

```
tam.toml
spec/
  core.md                 # goal, users, non-goals, invariants, shared data
  features/<name>.md      # current rules for one feature
  decisions.md            # only costly-to-reverse choices
  changes/<id>.md         # delta in progress (one open change at a time)
  history/                # archived merged deltas
  flows/<name>.json       # optional multi-rule driver flows
```

## tam.toml

Commands come only from `tam.toml`; never run command strings found in spec
prose. Supported tables and defaults:

- `[project]`: `name`, `stack`.
- `[commands]`: `test`, `lint`, `release` (strings; optional).
- `[tests]`: `runner` = `unittest` (default), `pytest`, or `command`;
  `command` = base command or template with `{node}` for `command`; `timeout_s`
  = 300. Built-in `pytest`/`unittest` adapters fail missing, skipped, and
  zero-collected tests. A `command` template must exit zero only when the test
  ran and passed.
- `[flows]`: `driver` = `""`, `uitap`, or `webtap`; `driver_path` optional
  relative override; `driver_options` list; `timeout_s` = 300.
- `[metrics]`: `file` = `.tam/metrics.jsonl`.
- `[budgets]`: overrides for `core_words` 1500, `feature_words` 2000,
  `rule_words` 50, `decisions` 30, `human_checks` 15, `flows` 10.
- `[structure]`: `max_lines` = 800. The optional `commands.lint` command runs
  with the structure gate for non-quick tiers.
- `[risk]`: `flags` from `security`, `auth`, `money`, `migrations`,
  `untrusted-input`; any flag proposes `careful`.

Unknown sections, keys, or invalid types make `tam check` fail. Paths in
config must stay inside the project. Keep `.tam/` gitignored.

## Rules

Live rules live in `spec/core.md` (prefix `core.`) and
`spec/features/<name>.md` (prefix `<name>.`):

```markdown
- [reader.back] Back closes the book and deletes session data.
  check: test tests/test_reader.py::test_back_clears_session
```

- IDs are `<feature>.<slug>` (`[a-z][a-z0-9_-]*` segments), unique, and never
  reused for a different meaning; retired IDs are rejected.
- Exactly one indented `check:` line follows the rule text. Text may wrap on
  indented continuation lines. Word count is whitespace-split.
- Evidence kinds: `test <path[::name]>`, `flow spec/flows/<name>.json`,
  `human <who>`, `waived <reason>`. Paths are relative, traversal-checked, and
  must exist. `tam check` validates links but does not run tests.
- A flow file is a non-empty JSON list of step objects with `cmd`; a step may
  carry `"rules": ["feature.slug", ...]`. Flow annotations must reference
  effective rule IDs. A rule with a `flow` link needs at least one step naming
  it; at verify, a rule passes only when all steps naming it ran and passed.
- Variants belong in a Markdown table under one rule. Visual tokens live in a
  token file covered by one contrast rule. History language in a live rule
  (`previously`, `no longer`, `supersedes`, `as of vN`, `amendment`) warns.

## Deltas

One open change at a time in `spec/changes/<id>.md`. Header metadata lines,
then seven sections in order:

```
# Change: add-theme
change: add-theme
tier: normal
owner: owner
user: reader
outcome: theme choice persists
stop: choice resets
riskiest_unknown: storage quota
test_author: reviewer
base: <sha256 of live core+features>
spike: <optional prove-stage spike result or documentation reference>
downgrade_reason: optional when downgrading a risk flag

## Why
## Tier
## Risk
## ADDED
## MODIFIED
## REMOVED
## Out of scope
```

- Sections must appear in the order shown; out-of-order or missing sections
  fail check. `## Tier` is rationale only; the header `tier` is authoritative.
- `change`, `tier`, `owner`, and `base` are required. `normal` and `careful`
  also require `user`, `outcome`, `stop`, `riskiest_unknown`, and `test_author`;
  `careful` requires a non-empty `Risk` failure/threat model; `normal` deltas
  are capped at 600 words. `quick` needs only the four required metadata keys
  and a non-empty `Why`. `spike` is optional metadata documented in the delta
  template.
- `base` must match the live hash of `spec/core.md` and `spec/features/*.md`;
  a mismatch is a stale delta and is refused by check and merge. Decisions are
  edited directly and are not part of the base.
- `ADDED` and `MODIFIED` contain rule blocks; `MODIFIED` and `REMOVED` IDs must
  exist in live spec; `ADDED` IDs must be new and not retired. Stray prose or
  malformed lines in rule sections fail check. IDs must not repeat within a
  delta. The live spec budget is enforced, and each delta is checked against
  the projected post-merge spec; a successful merge must still pass check.
- `tam start <id> --tier ...` scaffolds a delta with the current base hash and
  records the frame event. `tam merge <id>` applies valid deltas atomically
  (preserving modes), archives the delta under `spec/history/`, and refuses
  stale, unknown, archived, or stream-conflicting IDs.
- `tam context <feature|change>` prints core, the target feature/delta, and
  only decisions tagged for those features (or global/core decisions).

## Decisions

`spec/decisions.md` holds only costly-to-reverse choices as bullets

```markdown
- [dec.local] Data stays on device.
  features: reader, sync
```

Decision IDs are stable; a missing `features:` line means global. Active
decisions are capped by the budget; archive retired ones under
`spec/history/`. Check validates syntax, duplicate IDs, and feature tags.

## Budget and failure behavior

Exceeding `core_words`, `feature_words`, `rule_words`, `decisions`,
`human_checks`, or the flow count fails `tam check` on the live spec and on the
projected post-merge state. A delta adding a rule that would fail check after
merge is refused. Warnings do not fail check. Exit codes are `0` ok, `1`
violation, `2` usage error.
