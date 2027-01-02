# Legacy specs and migration

Legacy TAM v0.x specs (detected by `spec.md` + `decisions.md` with no
`tam.toml`) remain checkable through the bundled legacy verifiers:

```bash
tam check --legacy <old-spec-dir>
```

This delegates to `legacy/scripts/verify-spec-outputs.sh <dir>` and
`legacy/scripts/spec-diff.py <dir>`; both must pass. `ac-runner.py` keeps
accepting `ac-mapping/1` files unchanged, so existing acceptance mappings
continue to run. The old method, reference docs, tests, and spec live under
`legacy/` in the repository and are not part of the installed skill payload
except the minimal legacy verifier tools needed for `--legacy`.

## Drafting a vNext spec

```bash
tam migrate <old-spec-dir> --out <new-spec-dir>
```

`tam migrate` is mechanical and non-destructive: it reads the old
`spec.md`/`decisions.md` (and optional `acceptance-flows.json`), writes a new
spec directory with `core.md`, `features/`, `decisions.md`, `changes/`,
`history/`, and `flows/`, and writes `migration-coverage.json` next to them.
It refuses a non-empty output directory and never modifies the source.

- **Account for everything:** every old acceptance criterion (`- AC-<n>.`) and
  every normative line (numbered `<n>.<n>.` rules and `G-<n>`, `NG-<n>`,
  `PT-<n>`, `DC-<n>` bullets) lands in the coverage map as `mapped`, `merged`
  (duplicate text mapped to the same new rule), or `needs-review`. Missing
  items are a migration bug.
- **Evidence mapping:** manual mapping reasons in `acceptance-flows.json` that
  look like a test path or `test ...` become `test <path[::name]>` links.
  Other evidence becomes `human owner` with `needs-review` in the map; flows
  are copied but need step `rules` annotations before use. No old item is
  dropped because it cannot be mapped automatically.
- **Review the draft:** migrated candidate rules live in
  `spec/features/migrated.md`. Compact them, assign real feature files and
  evidence, and resolve each `needs-review` entry before relying on the spec.
  Budgets apply to the new spec; old long rules may need splitting.

## Lazy migration path

Do not migrate every project at once. Migrate a feature only when it is next
touched: run `tam migrate` on the old spec to produce the coverage map, pick
the affected feature slice, replace it with clean rules and real evidence,
and leave the rest in the coverage map until its turn. This keeps the migration
incremental and avoids a big-bang rewrite. The old terminology "Oracle" is an
alias for the owner in the migration guide; use owner, reviewer, and builder
in new specs.
