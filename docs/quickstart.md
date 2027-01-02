# Quickstart

TAM vNext uses `tam.toml` and `spec/` in the target project. Below, `tam`
means `python3 <skill-dir>/scripts/tam.py` (or add an alias).

```bash
git init -q
tam init --stack python-cli        # or web / flutter
git add -A && git commit -m "init"
tam start add-theme --tier normal  # scaffolds spec/changes/add-theme.md
# fill the delta and write acceptance tests before building
tam check
tam context add-theme
tam verify --affected
tam merge add-theme
git add -A && git commit -m "merge add-theme"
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
- `tam verify --release` requires a clean git tree; commit changes first and
  keep `.tam/` gitignored (the starters and example include `.gitignore`).
