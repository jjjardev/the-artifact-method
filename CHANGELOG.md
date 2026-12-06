# Changelog

All notable changes to The Artifact Method are documented here. Format based on
Keep a Changelog; versioning is semantic.

## [0.6.2] - 2026-12-06

### Changed
- Reframed the docs in active voice: TAM has been used on jjjardev's projects;
  the core claim is stated as a premise, not repeated as a passive
  "unproven/unverified" disclaimer. Reference bumped to 1.7.2.
- Recorded the self-hosted case study (TAM is developed with TAM) as a real but
  non-independent case; an independent, metered write-up is still to be written.
- Consolidated authorship under jjjardev.

## [0.6.1] - 2026-12-06

### Changed
- Removed the in-repo `archive/artifact-spec/` (preserved in the sister repo
  and in git history) and the briefs duplicated between reference §5 and §10.
  No functional change; reference bumped to 1.7.1.

## [0.6.0] - 2026-12-06

First official release of the unified skill under jjjardev.

### Added
- Stage 0/1 interview (Scribe protocol, Freeze Gate, review loop) built into
  `the-artifact-method`; the former `artifact-spec` skill is archived and its
  protocol merged in. `references/` holds the taxonomy, expert defaults, and
  spec template; `assets/stage-0-1-chat.prompt.md` is the no-install edition;
  `scripts/verify-spec-outputs.sh` checks the three outputs.
- Android `flow` runner in `scripts/uitap.py` (0.3.0), matching the web driver's
  contract: JSON step list, per-step evidence and receipts, abort on first
  failure.
- `scripts/gate-check.py`: refuses auto-accept when no independent gate covers a
  finding's failure class.
- `scripts/spec-diff.py`: checks an amendment's citations against the decision
  log before re-freeze.
- `ROADMAP.md` and `POSITIONING.md`.

### Changed
- Stage 6 is a release candidate ("Solo package"); Stage 9 is the public
  release. Sequencing Law updated accordingly.
- Auto-accept requires an independent gate; the audit swarm is no longer its
  own gate. Stage 6 initiative is limited to deployment mechanics; Stage 8 gains
  an amendment step.
- The core claim is stated as an unproven hypothesis, and the docs say so
  plainly.

### Fixed
- Web driver: secrets redacted from evidence receipts, argv, and URLs; regex
  selectors cover aria-label/title/placeholder; `shot --format` extension matches
  the bytes; `dump-labels` works as a flow step; flow `shot` steps stay inside
  their step directory; clearer flow verdicts.
- Android driver: bad regex fails fast (exit 2); negative bounds parsed;
  raw-coordinate taps report their result; `tap` reuses the shared selector.
- Repo ownership and authorship consolidated under jjjardev; the prior case
  study was removed.
