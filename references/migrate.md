# Legacy specs and migration

Legacy TAM v0.x specs (detected by `spec.md` + `decisions.md` with no
`tam.toml`) remain checkable through the bundled legacy verifiers:

```bash
tam check --legacy <old-spec-dir>
```

This delegates to `legacy/scripts/verify-spec-outputs.sh <dir>` and
`legacy/scripts/spec-diff.py <dir>`; both must pass. `ac-runner.py` keeps
accepting `ac-mapping/1` files unchanged, so existing acceptance mappings
continue to run. The old method, reference docs, tests, and archived spec live
under `legacy/` in the repository; only the minimal verifier runtime ships in
the install payload.

## Drafting a vNext spec

```bash
tam migrate <old-spec-dir> --out <new-spec-dir>
```

`--out` is the new spec directory (it will contain `core.md`, `features/`,
`decisions.md`, `changes/`, `history/`, `flows/`, and
`migration-coverage.json`). The command is mechanical and non-destructive:
it reads `spec.md` and optional `acceptance-flows.json`, copies referenced
flow files, refuses a non-empty output directory, and refuses an output path
inside the source directory. It never modifies the source.

- **Account for everything:** every old acceptance criterion (`- AC-<n>.`)
  and every normative line (numbered `<n>.<n>.` rules and `G-<n>`, `NG-<n>`,
  `PT-<n>`, `DC-<n>` bullets) lands in the coverage map as `mapped`, `merged`
  (duplicate text mapped to the same new rule), or `needs-review`. Missing
  items are a migration bug.
- **Test-looking manual reasons:** manual reasons in `acceptance-flows.json`
  that look like a test path or `test ...` become `test <path[::name]>` links.
  Waivers carry over; legacy flows are copied but need step `rules` annotations
  and concrete evidence. Other items become `human owner` with `needs-review`.
- **Decisions are not auto-migrated:** `decisions.md` is only counted in the
  coverage summary (`legacy_decisions_total`, `legacy_decisions_migrated: 0`,
  `manual-review`); review the old log and carry only costly-to-reverse
  choices into the new `decisions.md` by hand.
- **Review the draft:** candidate rules live in `spec/features/migrated.md`.
  Compact them, assign real feature files and evidence, resolve every
  `needs-review` entry, and check budgets before relying on the spec.

## Lazy migration path

Do not migrate everything at once. Migrate a feature only when it is next
touched: produce a coverage map, take the affected slice, replace it with
clean rules and real evidence, and leave the rest in the map until its turn.
The old terminology "Oracle" is an alias for the owner in this migration
guide; use owner, reviewer, and builder in new specs.
