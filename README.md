# The Artifact Method

<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/logo-reversed.svg"><img src="assets/logo-mark.svg" alt="The Artifact Method logo" width="160"></picture></p>

The Artifact Method (TAM) is a lean, spec-driven **software factory pipeline**
for shipping real software with AI agents. One person owns intent, contract,
sequencing, and gates; agents build, review, and verify. Spend effort where
being wrong is expensive; keep everything else cheap.

## Install

```bash
npx skills@1.5.6 add jjjardev/the-artifact-method
```

Pin a release and verify `SHA256SUMS` from the evidence zip
([SECURITY.md](SECURITY.md)). Manual install: unzip
`the-artifact-method.zip` into `.agents/skills/` or
`~/.config/opencode/skills/` so `SKILL.md` sits at the folder root; do not copy
the repo root. Start a fresh agent session after installing.

## Quick start

```bash
tam init --stack python-cli     # or web / flutter
tam start add-theme --tier normal
tam check
tam context add-theme
tam verify --affected
tam merge add-theme
tam verify --full
tam approve --scope --acceptance --release
tam verify --full --release
tam ship --dry-run
tam learn continue --outcome "not metered"
```

The pipeline is six stages: **Frame → Prove → Build → Verify → Ship →
Learn**. Tiers are chosen per change: `quick`, `normal`, `careful`. The spec
layout is `tam.toml` plus `spec/core.md`, `spec/features/`, `spec/decisions.md`,
`spec/changes/`, and `spec/history/`. New here? Read
[SKILL.md](SKILL.md) and [docs/quickstart.md](docs/quickstart.md).

## Commands

Run `tam --help` for flags. Subcommands: `tam init`, `tam check`, `tam
context`, `tam start`, `tam merge`, `tam verify`, `tam approve`, `tam ship`,
`tam learn`, `tam status`, `tam report`, `tam migrate`. Legacy v0.x specs:
`tam check --legacy <spec-dir>` and `tam migrate <old-spec-dir> --out
<new-spec-dir>`.

## Drivers and limits

Android (`uitap.py`, adb) and web (`webtap.py`, Playwright) drivers are
included with selftests; see [docs/uitap.md](docs/uitap.md),
[docs/webtap.md](docs/webtap.md), and [docs/flow.md](docs/flow.md). iOS is
untested. Self-hosting is not independent proof; open loops and the comparison
protocol are in [docs/comparison-protocol.md](docs/comparison-protocol.md).
License: [LICENSE](LICENSE).
