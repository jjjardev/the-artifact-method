# Quickstart

TAM vNext uses `tam.toml` and `spec/` in the target project.

```bash
tam init --stack python-cli        # or web / flutter
tam start add-theme --tier normal  # scaffolds spec/changes/add-theme.md
# fill the delta and write acceptance tests before building
tam check
tam context add-theme
tam verify --affected
tam merge add-theme
tam verify --full
tam approve --scope --acceptance --release --by owner
tam verify --full --release
tam ship --dry-run
tam ship
tam learn continue --outcome "not metered"
```

- Tiers: `quick`, `normal` (default), `careful`. See
  [`../references/tiers-and-review.md`](../references/tiers-and-review.md).
- Rules and deltas: [`../references/spec-format.md`](../references/spec-format.md).
- Flows: [`flow.md`](flow.md); Android: [`uitap.md`](uitap.md); web:
  [`webtap.md`](webtap.md).
- Legacy v0.x specs: `tam check --legacy <spec-dir>` and
  [`../references/migrate.md`](../references/migrate.md).
- Driver selftests: `python3 scripts/uitap.py selftest` and
  `python3 scripts/webtap.py selftest`.
