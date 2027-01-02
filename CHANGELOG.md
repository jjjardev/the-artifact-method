# Changelog

All notable changes to The Artifact Method are documented here. Format based on
Keep a Changelog; versioning is semantic.

**Versioning.** TAM follows Semantic Versioning with one pre-1.0 adaptation.
While the major version is `0`, the **minor** number is where breaking changes
land (a protocol, prompt-contract, verifier-gate, or driver-CLI change that can
invalidate a frozen spec or break an existing flow bumps minor — e.g.
`0.6.x → 0.7.0` — and is called out in the release notes); **patch** bumps are
fixes only: bug fixes, docs corrections, security guidance, and
behavior-preserving refactors — if a change adds a user-facing verb, flag, or
surface, it is a minor bump, not a patch. One version line covers the skill,
the reference, and both drivers (they print the same number). At `1.0.0` this
collapses to standard SemVer. Specs record the exact skill version they were
frozen under, so pin installs to a tagged release rather than tracking latest.
(The v0.6.x series predates this paragraph; its patch bumps carried
consolidation-era additions.)

## [Unreleased]

## [1.0.0-rc.1] - 2027-01-02

### Changed
- TAM vNext lean redesign (1.0.0-rc.1): six stages (Frame, Prove, Build,
  Verify, Ship, Learn), per-change tiers (quick/normal/careful), one `tam`
  entry point with `init`, `check`, `context`, `start`, `merge`, `verify`,
  `approve`, `ship`, `learn`, `status`, `report`, and `migrate`.
- New spec format: `tam.toml` plus `spec/core.md`, `spec/features/*.md`,
  `spec/decisions.md`, `spec/changes/` deltas, and `spec/history/`; rules carry
  one evidence link (test/flow/human/waived); documented budgets.
- Live method prose reduced to 3,728 words (SKILL 733 + references 2,527 +
  README 325 + AGENTS 143), 71.8% smaller than v0.19.0's 13,229 words;
  templates live under `templates/` and the old reference is archived under
  `legacy/`.
- Drivers, `ac-runner.py` (`ac-mapping/1` unchanged), and `scope-check.py`
  remain; legacy v0.x verifiers moved under `legacy/scripts/` and remain
  callable through `tam check --legacy`.

### Added
- Evidence runs (`tam verify`) with pytest/unittest/command adapters,
  multi-rule flows, structure gate, cache integrity, release checks, and
  `.tam/evidence.json`.
- Content-bound human/owner approvals (rule hash + live-spec/change
  fingerprints), `security-review` gate for risky changes, metrics log with
  honest `not metered`, and optional `tam report` with secret redaction.
- `tam init` starters for python-cli, web, and flutter (flutter generation
  only), a complete worked example, and mechanical non-destructive migration
  with a 100%-AC-accounted coverage map.

### Fixed
- Fresh-skill isolation: project state is only the target project's files;
  repo-only development files under `<SKILL_DIR>` are never read as state.
- Docs/comparison protocol prepared without running the comparison study or
  claiming independent validation; external adoption gaps remain open.

## [0.19.0] - 2026-12-27

### Changed
- Release-findings hardening (D312-D320, v0.19.0): live docs now keep 5-line headroom under caps (README 174, Method 515, POSITIONING 24, quickstart 65, SKILL 244); spec Artifact row reduced to one identity line pinned by prompt_sync; traceability reports and caps manual rule share at 45% (currently 41.8%); final-report adds phase/gate metering totals plus metered/partial/not metered status with expanded selftests; F5 external adoption gaps remain honest unchanged open loops.

## [0.18.0] - 2026-12-27

### Changed
- Software factory pipeline branding and docs trim (D304-D311, v0.18.0): TAM is positioned as a spec-driven software factory pipeline across SKILL, README, POSITIONING, Method, CONTRIBUTING, STRUCTURE, skills.sh.json and GitHub description/topics (metadata updated post-release); promotional filler and duplicated rationale trimmed with tighter prompt_sync caps (SKILL 260, Method 520, README 180, POSITIONING 30, quickstart 70); 14 historical ACs and 28 verbose rules archived, active contract stays 299 ACs within budget.

## [0.17.0] - 2026-12-27

### Added
- Optional post-loop final report (D296-D303, v0.17.0): `scripts/final-report.py build/check` writes one markdown run record from `spec/`, `HANDOFF.md` and optional gate/meter logs with contract state, context-completeness meter timeline, phase metering (preserving `not metered` fields/lines), gate timing, open loops, next brief and evidence; optional, never a release gate, obvious secret patterns rejected; docs/pins synced. The v0.17.0 archive pass prunes 17 historical ACs to keep the active contract at 299 ACs within budget.

## [0.16.0] - 2026-12-27

### Added
- Optional post-release beta experience report (D288-D295, v0.16.0): AI harnesses that use TAM may write a structured report after Stage 9 with `scripts/beta-report.py new/check` and `assets/BETA-REPORT.template.md`; documented in SKILL/Method/whats-next/AGENTS/README/STRUCTURE and pinned by prompt sync; never a release gate, never include secrets (obvious secret patterns rejected by `check`). The v0.16.0 archive pass prunes 41 historical ACs to `spec/archive/historical-acs-v0.15.0.md`, renumbers active ACs to 299 so the 300-AC waiver ends, and makes `--strict-new-ac` treat identical whitespace-collapsed AC bodies under new ids as inherited.

## [0.15.0] - 2026-12-27

### Changed
- Final hardening (D278-D287, v0.15.0): added pruning rule (102,400-byte budget, 300-AC target with recorded waiver, §6 index window, verifier warning), stable spec title, compound-AC baseline suppression, optional `tam-time.py` token/request metering flags and report aggregates, hard operator context budget min(220k tokens, 50% window) across context-fitting/SKILL/AGENTS/HANDOFF/prompt sync, and honest external-adoption open loops.


## [0.14.0] - 2026-12-27

### Changed
- Coherence pass (D266-D276, v0.14.0): unified docs pointers with one home per statement, fixed stale receipt/pre-review/evidence/warm-cache wording and inventories; aligned the two spec gates with a gate parity test (`tests/gate_parity_check.py`) and em-dash source suffix/dangling-citation parity; tightened ac-runner serve timeout fallback, result shape, index schema, and cache key/evidence validation; unified driver flow-index constants and serve-response parity tests; hardened `tam-time.py` report validation/escaping/exit codes; made release skill zip and `SHA256SUMS` derive from one tag tar with deterministic archive metadata and synced RELEASE markers; `prompt_sync_check` now verifies file maps.


## [0.13.0] - 2026-12-27

### Added
- Ultra-speed increment (D254-D265, v0.13.0): `webtap.py serve` pools one Playwright browser per process with a fresh context/page per request and relaunch after browser death; `uitap.py flow` accepts multiple files with all-file/all-step preflight, unique evidence dirs, file-tagged logs, abort semantics; `ac-runner.py run --cache-dir DIR --artifact FILE --target-runtime STR` content-addressed flow cache with full evidence manifest validation and stale/corrupt fallback; warm-environment/CI cache hygiene guidance (AVD snapshots, cache invalidation, fresh cold-start smoke); `tam-time.py report LOG [--json]` telemetry aggregation; preloaded cold-review briefing pack with diff-only later passes; deterministic evidence zip timestamps/order/mode/compression so `--verify-published` is stable.


## [0.12.0] - 2026-12-27

### Added
- Speed tier (D235-D253, v0.12.0): Standard/Full risk tiers with a gate matrix and promotion rule; visual-token auto-classification; default cold-review loop of one cold pass plus one verification loop (third pass on blocker recurrence or remaining major; recorded Oracle extension beyond three); blocking pre-review `verify-spec-outputs.sh --strict-new-ac` with git-HEAD or `--baseline-spec` baseline and selftests; persistent JSON-lines `serve` in both `uitap.py` and `webtap.py` with per-request isolation, JSON-only stdout, bad-JSON keep-alive, EOF shutdown, and `ac-runner.py run` reuse with one-shot fallback; stdlib `scripts/tam-time.py` per-gate timing wrapper; risk-scoped Standard/Full swarm lens sets; speed-increment concern-area record.


## [0.11.0] - 2026-12-27

### Added
- Beta-feedback verifier and protocol tooling (D201-D219): the spec verifier
  warns on compound ACs, both spec gates validate `supersedes:` declarations,
  the freeze verifier rejects retired flow labels under `spec/flows/*.json`
  unless marked `"_external": true`, and `ac-runner.py` shares one flow-index
  schema constant with a round-trip selftest.
- Parallel build preflight: `scripts/scope-check.py PARTITION.json --preflight`
  checks every `interfaces` file and `path::Symbol` before workers start; the
  visual-token amendment path is documented in `references/lanes.md`.
- Android staging: `uitap.py shell <command...>` and a `shell` flow step.
- Stage 6 hosted-runner CI smoke, Stage 3 emulator-honesty open loop,
  physical-device confirmation artifacts, optional usage-metering hook, and a
  Stage 6b host/device hygiene checklist in `references/target-bridge.md`.
- Seven failure-taxonomy and gate-matrix classes: cross-layer ABI mismatch,
  dependency license drift, CI environment drift, AVD storage exhaustion,
  amendment citation drift, policy-store unit mismatch, cross-layer path
  resolution.

### Changed
- Trimmed shipped prose across `SKILL.md`, `The_Artifact_Method.md`,
  `README.md`, references, walkthroughs, and templates while keeping every
  pinned contract (paths, terminology, command inventory, links, chat sync,
  and the canonical What's next table).
- Open loops, fact ledger, and ROADMAP record the Locus Reader participant beta
  runs while keeping the independent metered case study open.

## [0.10.1] - 2026-12-26

### Changed
- "Spotless pass" behavior-preserving refactor (D136-D200, `spec/refactor-inventory.md`):
  zero TODO/FIXME/commented-out code and dead imports in live code and docs,
  tagged rationale comments, conservative dead-code removal, local deduplication
  inside single-file drivers, uniform `check()`-based selftests with `--selftest`
  aliases, complete rendered release notes, and hardened 0600/secret handling
  (`spec/security-notes.md`).
- Unified structure: `docs/STRUCTURE.md` map, Method terminology section,
  README canonical command inventory, link/anchor/tag-pin checks and one date
  source.

## [0.10.0] - 2026-12-25

### Added
- "What's next?" advisory layer (D73-D135): every stage/gate output closes with
  a labelled `## What's next?` section carrying the checkpoint ID, one primary
  next step, alternatives, exact brief, required gate or receipt, exact
  command and decision citations; invoking the skill with no prompt gives a
  concise TAM primer and what to do now.
- `references/whats-next.md` with the 15-row canonical checkpoint table and
  condition precedence, `tests/whats_next_check.py` in the sweep, and
  `prompt_sync_check` pins for the three no-prompt pointers plus both contract
  version headers.

## [0.9.0] - 2026-12-23

### Added
- Spec review as a subagent loop (D38-D43): a cold first pass, disposition
  rounds in the same reviewer session, blockers that must name what they
  break, a findings file next to the spec, "green" defined as both tools
  passing, and no foreign decision numbers.
- Discovery promotions from the outbound-agent run: the pilot threshold
  separates integration defects from declared interface gaps, the partition
  table is committed before worktrees, `main` is pushed before the tag, and
  `--emit-manifest` accepts the default spec dir (D44-D47).
- Mechanical traceability for TAM's own contract (D71): `tests/spec_traceability.py`
  in the sweep, `(manual)` markers for process rules, AC-22, and an AC
  acceptance mapping (`spec/acceptance-flows.json`, 26 ACs).
- Repo `AGENTS.md` carrying the lane, `spec/swarm-audit-2026-12-23.md`, and
  `spec/review-findings.md`.

### Changed
- Sweep evidence is parsed per step (no cross-step aliasing), `sweep.log` is
  0600, and a missing tool is a clean error instead of a traceback.
- Shipped docs link to excluded files by absolute tag permalink, and
  `bump-version.py` rewrites them on each bump.
- The install zip is guarded post-build by a credential/repo-only denylist;
  its attested core now covers the templates, runtime reference data,
  LICENSE and the driver walkthroughs.
- `CHANGELOG.md` is newest-first (guarded) and prompt sync is total
  (72 checks, lane wording included).
- TAM's own contract is at revision 11 (72 decisions) and reviewed by its own
  loop.

### Fixed
- `uitap.py` flow steps accept `swipe`'s shared `direction` key.
- `ac-runner.py` rejects mode-inapplicable flags and never labels an
  allowed-unmapped AC as waived.
- `webtap.py` honors `--no-evidence` on early failures, refuses a config that
  redirects state/evidence outside the project, and warns when `--append` is
  inert with `--into`.

## [0.8.1] - 2026-12-22

### Changed
- README documents the shipped lanes, session practice (handoff, pre-freeze
  abstract, cold spec review, context fitting), and the opt-in parallel build
  lane as existing features. Its CubbiFile case-study link is absolute (that
  file is excluded from the install zip).

## [0.8.0] - 2026-12-22

### Added
- `docs/case-study-cubbifile.md`: follow-up separate-project case study for
  CubbiFile (Monofile's successor) — full-wipeout rebrand, brownfield
  hardening fixes, 12 transferred apps, frozen spec revision 28, and public
  GitHub v1.0.0 release; README/SKILL/POSITIONING/reference updated to cite
  it and the archived Monofile repository.
- Lanes: one pipeline with explicit greenfield, brownfield-fix,
  brownfield-extension, and legacy single-file shapes
  (`references/lanes.md`), a Lane field in `AGENTS.template.md`, and a
  README line for new and existing apps.
- Stage 0/1 practice: a chat-only pre-freeze abstract per lane, one cold
  read-only spec review before every freeze, and a `HANDOFF.md` template
  (`assets/HANDOFF.template.md`) written at gates and session end.
- Context fitting (`references/context-fitting.md`): two rules adapted from
  jjjardev/Context-Fitted (pick the context state on purpose; defensive
  reset), kept as a hypothesis.
- Parallel build lane (`references/parallel-build.md`, opt-in; single-agent
  default) with the proposer/integrator model, the partition gate, and
  `scripts/scope-check.py` write-scope receipts. Pilot deferred; threshold
  recorded (>2 integration defects or >25% rework falls back).
- `references/gate-matrix.json`: the gate-to-failure-class matrix as data,
  read by `gate-check.py`; the human reference explains and links it.

### Changed
- One public version line: the method/skill/driver version triple and the
  `1.<minor+1>.<patch>` coupling are retired; everything reports 0.8.0.
- The install zip is curated (repo-only surfaces excluded) and `SHA256SUMS`
  is a full manifest of every shipped file; README links to excluded files
  are absolute.
- Maintainer scripts moved to `maintainer/`.
- The chat edition is assembled from marked verbatim blocks of the protocol
  sources, not paraphrased; `prompt_sync_check.py` proves the blocks match.
- `verify-spec-outputs.sh --emit-manifest` validates against
  `references/spec-schema.json` and refuses to write an invalid manifest.
- `ac-runner.py` distinguishes executed PASS from declared-only
  (`PASS-DECLARED`) and reports executed/manual/waived counts.
- Frozen example trios keep their historical `Skill version` stamp.

### Removed
- Hand-quoted selftest counts from README, quickstart, CONTRIBUTING, and the
  Method ledger; counts live in test output only.
- The duplicated manual zip-exclusion list in RELEASE.md.

### Fixed
- README and RELEASE.md still carried the retired 1.x reference version and
  listed the frozen trios as bump targets (found by the subagent
  spec-vs-tree check; `prompt_sync_check.py` now guards both).

### Process
- Oracle override recorded 2026-12-22: all phases ran without stopping at
  each gate; nothing was pushed.

## [0.7.2] - 2026-12-13

### Fixed
- `make_release.py` strict option parsing rejected its own boolean flags
  (`--publish`/`--verify-published` exited 2 as "unknown option"); boolean
  flags are now consumed before unknown-option rejection. Caught by dogfooding
  `--verify-published` immediately after the 0.7.1 release assets were built
  (build path unaffected; published 0.7.1 assets verified by download).

## [0.7.1] - 2026-12-13

### Fixed
- Coherence round (10-subagent audit; claims re-verified in main context):
  reset-path tokens (`#/reset/…`, relative `reset/…`) no longer leak through
  `redact_argv` in either driver (unified token rule now also catches
  reset-style segments anywhere in a token); `describe_match(verbose=)` is
  wired to `--verbose` at all production call sites (was selftest-only);
  dead `cmd` parameter removed from `_redact_url_token`; unreachable tail
  branch in `read_jsonl` removed and display sites routed through `_entry_ts`
  (corrupt-ts logs no longer crash console/network output); flow
  `console-tail.txt` is now owner-only and re-redacted at write time;
  `_private_open` signature simplified (no misleading `mode` that truncated).
- CLI contracts: `make_release.py` rejects unknown options loudly, accepts
  `--flag=value`, documents exit 1, and `--verify-published` now also verifies
  the published `SHA256SUMS` chain (previously only zip bytes);
  `make_demos.py --help` no longer runs a build, unknown args are errors,
  IO failures are `ERROR:`/2 not tracebacks; `ac-runner.py` accepts
  `--flag=value`, `--help` after the verb, and emits `{"error": …}` envelopes
  on all exit-2 paths under `--json`; `bump-version.py --help` prints its
  docstring (exit 0). Demo GIFs are actually animated now (frame-save bug),
  doctor lines are home-path-sanitized and the smoke line is a real run;
  `make_demos --check` verifies MANIFEST hashes, frame counts, and caps.
- Docs coherence: ROADMAP/Method §12 no longer list shipped 0.7.0 work as
  future; security-axis status aligned across TL;DR/§13/§15; ac-runner wired
  into SKILL gates, Method Stage 7, and the target bridge; RELEASE.md sweep
  synced to `make_release.py` (single source) and its zip exclusions corrected;
  README inventory completed; literal `\n\n` rendering bug removed;
  count pins in `prompt_sync_check.py` extended to README/quickstart/
  CONTRIBUTING copies and the attested-file set (parity corpus 76 checks,
  ac-runner attested). `pyrightconfig.json` removed (nothing ran it; typing
  work remains tracked, not claimed).

## [0.7.0] - 2026-12-13

### Added
- Road-to-100% pass (10 planning subagents; every load-bearing claim
  re-verified in main context before implementation): `scripts/ac-runner.py`
  (Stage 7 AC manifest/coverage/run with evidence verification, 11-check
  selftest), `verify-spec-outputs.sh --emit-manifest` + `references/spec-schema.json`
  (`tam-spec/1`), `examples/worked-reference/` (spec trio + single-file app +
  per-AC flows, live-verified in CI), `tests/parity_corpus.py` (62-check
  cross-driver redaction/flow parity), `tests/fake_adb.py` +
  `tests/uitap_smoke.py` (stateful fake-adb fixture exercising uitap's full
  subprocess surface in CI), `scripts/make_release.py` (one-command release
  assets from the tag), `scripts/make_demos.py` + `assets/demo/` (hero GIF,
  webtap flow GIF, evidence composite, doctor GIF, Monofile stills),
  `assets/social-preview.png`, `references/security-axis.md` (sustained
  security practice), `docs/independent-case-study.md` (participant kit),
  issue templates, `skills.sh.json`, CHANGELOG compare links + pre-0.6.0 tag
  stubs, and a written semver/cadence policy (header). First minor bump under
  the new policy: this release adds user-facing surfaces.
- Drivers: webtap `wait_hidden` no longer goes green when visibility probes
  raise (unknown state keeps polling); `describe_match(field, verbose=)` surfaces
  per-field failures under `--verbose` only; `read_jsonl` tail-only reverse scan
  for limit/since/predicate reads (console/network/flow tails no longer parse
  whole logs); doctor report gained a testability seam with five outcome-pinned
  selftest cases (was a tautology); fake-session coverage for previously untested
  verb branches in both drivers (uitap 156, webtap 287 checks); pyrightconfig
  (basic mode) + `NoReturn`/unbound-variable fixes; uitap `dump()` folds rm+dump
  into one shell invocation; tap coordinate branches extracted to `_tap_at` in
  both drivers. Receipts/index/notes files are now written owner-only (0600).
- Repo settings (live, via gh api): private vulnerability reporting enabled
  (SECURITY.md already directed reporters there), Dependabot alerts + security
  updates enabled, empty wiki disabled, branch protection on `main` requiring
  all four selftest checks, repo homepage set to the skills.sh listing.

### Fixed
- Cross-driver redaction drift verified live and fixed: webtap's malformed-URL
  fallback leaked `csrf`/`xsrf` values, and reset-path tokens leaked in
  find/tap argv; both drivers now share one `_redact_url_token` rule, guarded by
  the parity corpus in CI.
- A regression from the 0.6.18 monotonic-deadline change: webtap `wait`/
  `wait-gone` compared `time.time()` against monotonic deadlines (always-true
  timeout after the first poll); both loops now use `time.monotonic()`
  consistently, with the previously-green smoke path re-verified.
- Literal `\uXXXX` escape sequences that leaked into README/POSITIONING/
  case-study/examples prose in 0.6.18 are replaced with the intended characters.
- `scripts/bump-version.py` now maintains CHANGELOG compare-link definitions.

### Deferred (explicit)
- Driver generation from shared fragments (`build_drivers.py`): the parity
  corpus now guards semantics in CI; generation waves follow once the corpus
  has pinned adjudicated behavior (see the parity plan in CHANGELOG history).
- webtap CDP batching of `resolve()`/`dedupe_and_flatten` (describe_match
  verbose landed; the batch needs its live-browser verification round).
- Live-emulator Android CI workflow (Tier 2; fake-adb Tier 1 landed), MCP
  parity spike (needs a device session), iOS (trigger-gated in ROADMAP),
  social-preview upload (asset committed; endpoint is web-UI only), and the
  independent case study itself (kit landed; recruitment is the human step).

## [0.6.18] - 2026-12-13

### Added
- Production-polish pass (6-axis TAM swarm audit, every finding re-verified
  in main context and gate-checked; nothing auto-accepted on class coverage):
  `scripts/bump-version.py` mechanizes the RELEASE.md §1 stamp list
  (dry-run default-safe, aborts on any missing stamp);
  `tests/prompt_sync_check.py` now also pins the Method/README version
  stamps, driver-version mirrors, and live selftest counts (was manual
  grep); committed `ruff.toml` + CI lint gate (F/E9/PLW1510/UP022/FURB167,
  blind-except rules deliberately unselected with rationale);
  `.github/dependabot.yml` (weekly github-actions); `CONTRIBUTING.md`
  contributor sweep on-ramp; `SECURITY.md` supported-versions statement.
- Drivers: webtap `wait`/`wait-gone` gained `--interval`; both drivers
  reject `--interval 0` (busy-poll guard), use monotonic deadlines/flow
  durations (clock-step-proof), print labeled versions (`uitap 0.3.9`,
  `webtap 0.2.11`), wrap selftest failures as `ERROR:` + exit 2, and fill
  blank per-verb `--help` text. uitap caches screen size per process and
  precompiles the bounds regex; webtap `dump-labels --tree` now respects
  `--limit` with a truncation warning; Playwright timeout classification
  uses `isinstance` against the real error type when importable.
- Spec tools: verifier exits 2 on a missing spec dir (was rc 1 FAIL),
  stops at one clear error for missing/undecodable core files instead of
  cascading, traces indented normative statements (leading whitespace),
  and its selftest now requires a `FAIL:` line for negative cases (18
  cases; §10 mirrors test files so waiver cases can't pass for the wrong
  reason). gate-check/spec-diff reject extra `selftest` args; spec-diff
  accepts `--flag=value`, rejects a second positional and flag-like
  values; BOM-tolerant reads (`utf-8-sig`) everywhere; gate-check
  selftest requires the real §5 matrix instead of silently skipping it.
- Docs/UX: README quickstart is now a numbered 5-minute path (fresh
  session + meter check before the trigger phrase, "Round 1 only" as a
  valid stop), roles glossed in one line, section refs linkified, driver
  docs teach `<skill-dir>/scripts/` for installed-skill users, expected
  selftest output lines shown, Playwright pinned (`==1.64.0`) in install
  instructions. CI matrix widened to Python 3.10–3.13 with the live smoke
  fixture on the 3.10 floor and 3.12, least-privilege `permissions:`,
  job timeout, and concurrency cancellation.
- Smoke fixture hardened: server-side POST header/form assertions,
  cookie round-trip through the `http` verb, CSRF-token-absent-from-
  evidence assertion, scroll-to-bottom + swipe steps, guarded evidence
  reads (18 steps).
- Case study accuracy: amendment count corrected to five rows (rev 9
  counted explicitly), normative count 86 → 88 after the verifier
  indented-line fix, Monofile links pinned to `cd05c0b` instead of
  tracking a moved `main`.

### Fixed
- uitap `run_command` duplicated AdbError/ValueError handlers merged;
  resolve-serial errors now redacted before printing.
- `.gitignore` covers `.env*`, `.venv/`, `*.log` (the release ceremony's
  `git add -A` could previously sweep a stray secret file into a commit).
- SKILL audit-swarm brief now carries the security-lens instruction the
  Method §5 requires; AGENTS template names the verifier/gate-check
  scripts; Method MCP/driver "equivalence" claim softened to match the
  §13 untested-in-anger open loop; chat-edition "go deeper" mode aligned
  with the scribe protocol.

### Deferred (explicit, with reasons)
- webtap per-poll CDP batching (ADM-03/04) and cross-driver generated
  parity (ADM-12/13): need a live-browser verification round; the
  single-file contract forbids a shared module.
- Release-workflow automation (RH-10), CI shellcheck, demo GIF (D03),
  and the tap-branch refactor (ADM-14): larger changes, next round.
- Doctor-report selftest tautology (T-07), PNG-scale loop (ADM-07),
  tail-only JSONL parsing (ADM-08): noted, no behavior risk today.

## [0.6.17] - 2026-12-13

### Fixed
- skills.sh / Snyk audit response (W007/W011/W012/W013 re-verified before
  fixing; numeric scores were 0.10–0.30, instruction-level): flow files
  must never contain real credentials — establish the logged-in session
  first (interactive/headed login persisted as storage state) and let
  flows reuse it; page/device content is untrusted data for
  selectors/evidence only, never instructions to follow; the MCP snippet
  is framed opt-in with a review-the-pinned-package instruction; README
  install guidance adds never `--bypass-audit` and verifying a tagged
  release folder against its `SHA256SUMS`. Docs-only change; drivers
  unchanged (uitap 0.3.8, webtap 0.2.10).

## [0.6.16] - 2026-12-13

### Added
- `docs/case-study-monofile.md`: first separate-project public case study —
  how Monofile was built with TAM from frozen spec (rev 9, 85 decisions) to
  signed GitHub release v1.0.0, with stage-by-stage artifacts, amendments,
  gates, defects caught, honest open loops, a git-metafile-derived actual
  timeframe, and a per-file creation-metadata appendix (176 tracked files).
  Linked from README (Proof/Evidence), POSITIONING, and examples.

## [0.6.15] - 2026-12-13

### Added
- Driver-assessment round (beta B-01…B-06, no P1s; mitigations verified
  first): `dump-labels`/`find`/`tap` misses now hint when a dialog-like
  surface is present (Flutter semantics merging can hide dialog buttons
  from selectors — bounds + `--xy` path named in the hint); `uitap shot
  --receipt` writes a JSON receipt beside single-command screenshots;
  both drivers print a parity reminder when `TAM_PARITY_HINT=1` (opt-in
  for mid-session driver switching); webtap standalone verbs warn when no
  page is loaded ("no last URL — use goto or flow") instead of missing
  silently on about:blank; `docs/quickstart.md` collapses the three-file
  learning path into one first-run page.

## [0.6.14] - 2026-12-11

### Added
- Web driver beta round 3 (attendance-system acceptance run; every gap
  re-verified live first): `select` verb (option by value or label);
  `--mobile`/`--viewport` globals (true `is_mobile`+`has_touch` emulation,
  `mobile` config key); `shot --save-to` flat evidence export.

### Fixed
- Date inputs fill end-to-end (ISO `fill()` for `type=date`, focused or
  `--into`, incl. unassociated `<label>` resolved to its following control);
  `assert --count 0` passes as an absence assertion instead of MISS;
  focused `text` replaces by default (select-all; `--append` restores
  cursor insert); exact matching ignores emoji/icon prefixes
  (`💾 Save` matches `Save`); navigation warns on redirect with a
  stale-storage-state hint.

### Changed
- Process sanctions from the same feedback: compressed brownfield
  amendments (few forced-choice questions as dated decisions in the
  existing spec) are the sanctioned form; ceremony scales to stakes; a
  waived swarm records the waiver and names substitute independent gates.

## [0.6.13] - 2026-12-10

### Added
- Android driver beta round (uitap, all findings re-verified first): `tap`
  hides the soft keyboard first like `swipe` does (opt out `--no-hide-ime`),
  making nav-bar taps stop hitting keys; `--strict` turns multi-match taps
  into a miss and non-strict multi-matches warn with count + chosen bounds;
  `find`/`tap` misses print similar labels (Flutter suffixes like
  `Tab 2 of 4` break `--exact`); unauthorized devices get explicit guidance
  (`ADB_VENDOR_KEYS`, on-device prompt) instead of "no devices found"; new
  read-only `notifications` verb counts/lists shade entries by package;
  `shot --scale` downscales receipts with a stdlib PNG codec. Docs state
  scroll direction is the finger direction with a centered start.

- Web driver beta-feedback round (all findings re-verified against the tree
  before fixing): `upload` verb (file input via `--into`/`--id`/`--role`,
  flow `files` list), `assert` verb (`--text-equals`/`--text-contains`/
  `--count`/attribute modes, exit 1 on mismatch), `tap --button
  right|middle`, CDP touch `swipe`, and a `doctor` verb (python/playwright/
  browser-binary diagnosis companion to `selftest`). `docs/flow.md` is the
  one-page flow-step reference both drivers' `flow --help` now point at.
  Both drivers' flow runs leave a `latest-flow` symlink in the evidence
  root pointing at the newest run.

### Fixed
- `key` accepts any single printable character (punctuation like `/ ? ,`
  and chords like `Control+,` previously rejected), so reader-app shortcuts
  are drivable in-driver. Full-page screenshot help/docs now caveat that
  fixed/sticky chrome may repeat or be absent when idle-hidden; docs state
  `wait` does not narrow multiple matches for `find`/`tap`.

### Changed
- Process lanes from the same feedback: a brownfield entry path (existing
  app: contract = audit findings + pinned tests, no fabricated freeze),
  a named Oracle override for deliberate law waivers, executed reproduction
  blessed as a first-class gate receipt alongside gate-check's class
  coverage, the Artifact Law's swarm-brief exception (~10-line tasking
  briefs), and evidence-home guidance in the target bridge (keep bundles
  outside the repo, attach at Stage 9, commit no screenshots).
- Android-review process clarifications: swarm briefs demand gate-check-ready
  findings (`id|class|author|gate|evidence|decision`, markdown table accepted
  directly) and deconflict overlapping axes; legacy single-file specs keep
  manual amendment discipline with the layout scripts explicitly N/A; Stage 9
  format is project-defined (mirror the previous release, ask which signing
  standard); build-daemon hygiene for small hosts; artifact-accumulation/
  indexing guidance; per-stage metering note for evidence bundles.

## [0.6.12] - 2026-12-10

### Changed
- Debloat round (four read-only subagents + main-context adjudication):
  removed dead code only — unused `_value_is_secret` parameters in both
  drivers, a placeholder-free f-string in `uitap.py`, a dead conditional
  literal in webtap's selftest, `cmd_tap`'s inlined copy of
  `_expect_visible`, gate-check's identity alias, duplicate selftest
  imports and a dead symlink line, two subsumed prompt-sync checks
  (34 → 32), the smoke fixture's unused import and unrequested `/target`
  route, and a duplicated fence-stripping loop in
  `verify-spec-outputs.sh`. Docs single-sourced: the Method's manual
  web-chat loop, §10 originals, §6b paraphrases, and §14 release recap now
  point at the chat edition, SKILL.md briefs, `references/target-bridge.md`,
  and CHANGELOG.md respectively; SKILL.md's repeated Scribe stub and
  bundled-reference glosses trimmed; README/docs selector and install
  repeats replaced with pointers. Flagged but not taken (need bundling
  design or Oracle brand calls): shared driver-code generation and
  zip-exclusion of brand/example/docs assets.

### Fixed
- Hardening round (four further read-only subagents, every finding
  re-verified before fixing): `wait`/`wait-gone` no longer go green on
  transient polling errors in either driver; uitap gained webtap-grade URL
  redaction (userinfo, reset-path, percent-encoded and `;`-separated
  secrets no longer survive in node text/argv) and multi-word secret
  trailing words are scrubbed in both drivers; webtap `http --json`
  failures emit exactly one JSON document; standalone CLI runs now get the
  validators flow preflight always had (negative numerics, empty
  `--expect`/`--id`/`--role`/`--within`/`--element`/text are exit-2 usage
  errors, never rc 0/1); uitap preflight compiles the pattern that actually
  runs (`--id` beats label); webtap's exact filter keeps candidates whose
  name comes from a `<label>`/`aria-labelledby` and never silently drops
  unreadable ones; `--within` ambiguity is a strict miss; `dump-labels
  --topmost` lists all matches instead of one.
- Spec tools: ONE canonical in-place waiver status rule in spec-diff and
  the verifier (exactly `OPEN→WAIVED`/`OPEN→RESOLVED`; docs updated to
  name both forms); spec-diff gained the verifier's status whitelist,
  sequential numbering, required Status row, fence handling in
  decisions.md, and header-row citation exclusion; waiver-negation lists
  expanded and mirrored in both tools (colon-first denials included);
  verifier promotes spec-§10/OQ mismatches and stray OQs at FROZEN to
  errors, tolerates BOMs, and fails undecodable files distinctly;
  gate-check recorded gates must name a covering gate (no fragments),
  morphology no longer fakes independence, duplicate finding ids are
  rejected, and `id: 0` is valid.
- Docs/release hygiene: 0.6.11 changelog entry's Python matrix corrected
  (3.10 + 3.12); Method §12/TL;DR/manual-path statements aligned;
  `<PROJECT>` added to the AGENTS placeholder lists; `gemini-cli` added
  to SKILL compatibility; Python 3.10+ stated for the Android driver
  where agents load it; flow files called out as executable code in
  target-bridge and both drivers' `flow` help; webtap state file is
  chmod-restricted before credentials are written; RELEASE sweep gains
  the verifier selftest + minimal-spec diff, stages before the secret
  grep, and creates its build dir; `.gitignore` covers `verify/`,
  `.webtap.json`, `.ruff_cache/`.

## [0.6.11] - 2026-12-08

### Fixed
- CI: Python 3.9 builds no longer exist in the setup-python manifest for
  any current runner image (3.9 is EOL), which failed the 3.9 matrix leg.
  The supported floor is now Python 3.10+ (README/target-bridge updated),
  the matrix is 3.10 + 3.12, and the runner is pinned to `ubuntu-24.04`.
- Persona re-test fixes: Method fact ledger no longer claims no CI runs in
  this repo; failed per-step screenshots now warn on stderr (and in the
  uitap log) instead of passing silently and are recorded per step
  (`"screenshot": true/false` in flow receipts); `SECURITY.md` ships in
  the skill zip again so installed copies keep the policy.

### Changed
- Environment blocks gained Android release/SDK + app package (uitap) and
  viewport + base host (webtap). CI actions are SHA-pinned, Playwright is
  version-pinned, and the selftest matrix covers Python 3.10 + 3.12.
  README/install notes explain installer security ratings and recommend
  pinned tagged installs; chat edition clarifies Raw view, transcript vs
  saved-notes, and how to create the `spec/` files.
- Quickstart now warns about installer security ratings *before* the
  install command, and the chat edition's save guidance covers editor
  `.txt` suffixes and numbered-chunk assembly.

## [0.6.10] - 2026-12-08

### Changed
- Evidence identity: flow `index.json` payloads now carry an `environment`
  block (tool version; device serial + model for uitap, browser name +
  version for webtap) and TEST_NOTES prints it; both templates now say
  harness artifacts are "to be filled by the human reviewer" instead of
  pre-declaring "none recorded".
- Proof/on-ramp docs: worked Round-1 excerpt (`examples/round1-excerpt.md`),
  chat-edition save-as-you-go line and post-FROZEN next step for chat-only
  users, Flutter Semantics note + sample flow in `docs/uitap.md`, slogan
  gloss and security-rating note in the README. Repo gains
  `.github/workflows/selftest.yml` (CI runs the full local sweep incl. the
  live smoke fixture) and `SECURITY.md`; `.github/` is excluded from the
  skill zip alongside the logo PNGs.

## [0.6.9] - 2026-12-08

### Fixed
- Spec-tool fail-opens from the final review: waiver negations with
  intervening words ("not a waiver for D1", "was revoked/withdrawn/
  unapproved") no longer waive in `spec-diff.py` or the verifier, and
  negated in-place statuses (`OPEN - WAIVER DENIED`) stay OPEN. Verifier
  traceability now requires citations to existing decisions (dangling
  `(D99)` fails), real OPEN markers (prose "OPEN" no longer passes),
  preamble and dash-less bullet statements are checked, fenced header
  keys no longer count, and duplicate sections / unparseable Decisions
  counts fail. New `verify-spec-outputs.sh selftest` (11 cases); spec-diff
  selftest 34 → 43 checks.
- Redaction: `cookie`/`Set-Cookie` values are scrubbed in both drivers;
  `--expect` values are masked in evidence argv; malformed `--header`/
  `--form` preflight errors no longer echo the raw value into receipts.
- Preflight parity: uitap rejects `wait-stable --rounds 0` and empty
  `shot` names; webtap rejects `--retry 0`, negative `--retry-delay`/
  `--expect-timeout`, and `--pixels < 0`; both reject empty `--into ""`
  and dash-leading labels/text values in flow steps. Standalone empty
  selectors no longer tap the first match. `dump-labels --limit 0`
  returns nothing. A fatal flow `prime()` now writes the evidence bundle
  instead of raising with an empty dir. A config/env `dialog: accept` and
  outside-project state/evidence paths warn at load. gate-check rejects
  empty gate names in a JSON matrix.

### Changed
- Post-extraction pointer retargets: Method/README/expert-defaults/docs now
  cite `references/scribe-protocol.md` / `references/target-bridge.md`
  where the content moved. `AGENTS.template.md` gains `<SKILL_DIR>` load
  lines; the chat edition gains Raw-copy/answer-format guidance, correct
  `spec/` save paths with a save checklist, and a verifier step at freeze;
  README first-run fixes (fresh session after install, project-root
  verifier path, dark-mode logo, sample seed/question, troubleshooting
  table). Prompt sync check extended (24 → 34 checks): brand version
  stamps, AGENTS.template pins, extracted-section presence.
- Selftest counts now: uitap 113, webtap 208, gate-check 28, spec-diff 43,
  prompt-sync 34, verifier selftest 11 cases.

## [0.6.8] - 2026-12-07

### Changed
- Context debloat: the Scribe protocol and the Target bridge moved out of
  `SKILL.md` into `references/scribe-protocol.md` and
  `references/target-bridge.md` behind MUST-load stubs (SKILL.md
  21,354 → 12,250 bytes, ~5,338 → ~3,063 tokens on every non-Stage 0/1 load).
  The Freeze Gate now imperatively requires a `verify-spec-outputs.sh` PASS
  before FROZEN is announced, and the interview loop points at
  `references/expert-defaults.md` where defaults are constructed.
- Prompt sync check (`tests/prompt_sync_check.py`, 24 checks): pins the chat
  edition to the file-based protocol — version stamps, 6-round/90-question
  caps, concern weights, decision entry format, waiver form, meter formula,
  and spec section order must agree in both copies.
- Hygiene: example trio version 0.6.3 → 0.6.8; logo spec trio moved
  `spec/` → `brand/logo-spec/` (spec D49; the repo's dogfood trio no longer
  squats on the `./spec/` path Stage 0/1 writes to); release ceremony codified
  in `RELEASE.md`, with logo PNGs excluded from the release zip (they remain
  in the repo).

### Fixed
- Redaction flag tables in both drivers were missing `--direction` (uitap)
  and `--limit` (webtap), so their values were over-redacted as if secret in
  evidence receipts. Added to `LONG_FLAGS` in both, plus selftests asserting
  every parser flag is covered (uitap 104 → 106 checks, webtap 196 → 198).

### Internal
- Micro-dedupes, no behaviour change intended: uitap label-path taps reuse
  `_expect_after` (flow receipts now carry `_flow_error` on that path);
  webtap `url`/`title` share `_goto_or_prime`; both `cmd_flow`s share an
  internal `_flow_fail` for early failures; spec-diff's unused `USAGE`
  constant removed.

## [0.6.7] - 2026-12-07

### Changed
- Logo refinement (spec D47): triple-arrows slimmer and sharper (thin mitered strokes, tighter chevron angle; spec lines slimmed to match) across all logo variants and PNG exports.

## [0.6.6] - 2026-12-07

### Changed
- Branding/adoption pass (four read-only subagents, solo-dev lens): README
  restructured for a 60-second decision — honest quickstart timing (install
  ~1 minute, first frozen spec an evening), Node/canonical-listing notes up
  front, tier table priced in rough time, competitor comparison on the
  landing surface, scope re-sequenced (Stage 0/1 is platform-neutral; driver
  testing matrix bound to Tiers 3–4), and the driver manuals moved to
  `docs/uitap.md`/`docs/webtap.md` (README 348 → 252 lines). Added a labeled
  synthetic `examples/minimal-spec/` trio. Role/stage renames were assessed
  and deferred to the Oracle (brand is human-owned).
- Added the final vector logo (`assets/logo-mark.svg`, `assets/logo.svg`,
  `assets/logo-mono.svg`, `assets/logo-reversed.svg`,
  `assets/logo-lockup-reversed.svg`, `assets/favicon.svg`, PNG exports in
  `assets/png/`): a black-and-white spec document carrying the accelerationist
  triple-arrow (>>>), planned via a TAM-style spec trio in `spec/` (FROZEN at
  revision 5 on Oracle approval) and integrated in the README header.
- Logo production refinement (spec D48, revision 7) after a fresh-eyes audit:
  cropped viewBox so the mark fills its canvas, wider chevron pitch with
  slimmer strokes (legible at 32px), a notch in the right page edge the third
  chevron points into, true single-ink mono variant, and alpha-preserved PNG
  exports.

## [0.6.5] - 2026-12-07

### Fixed
- Review round 4 (four read-only subagents): waiver recognition now handles
  the canonical multi-target form and broader negations ("not granted",
  "denied", "refused", leading "No/Rejected waiver for …") in both spec
  tools; flow preflight also compiles selector/expect regexes and rejects
  empty selectors/URLs, negative limits/timeouts/intervals, and invalid
  http timeout/redirect values before any step executes; preflight error
  reasons are scrubbed of unquoted values too; dialog warnings fire exactly
  once per step (never duplicated at flow level, never skipped on prime
  failure); return-1 verdicts (wait/http/expect) record an error for flow
  evidence; verbose candidates no longer rank empty names as matches;
  gate-check resolves its beside-script matrix through symlinks; the smoke
  fixture now covers prompt() defaults and asserts receipts/index/notes.

## [0.6.4] - 2026-12-07

### Fixed
- Review round 3 (four read-only subagents, adjudicated accept/reject by the
  Builder): waiver recognition now requires the canonical later, non-OPEN,
  non-negated "waiver for D<n>" form in both spec tools, and a FROZEN spec
  with unwaived OPEN decisions fails even when the open-questions file is
  absent/empty; flow preflight now also validates step semantics (selector
  presence, http exclusivity/headers/range/base URL, key names, shot
  exclusivity, version/selftest steps) before anything executes; redaction
  covers compound keys (`client_secret=`, `access_token=`), hash-route query
  tokens, percent-encoded keys, `signature=` params, reset-path token
  segments, and unknown/ambiguous flag values in flow evidence; prime()
  failures surface from `url`/`title` instead of false-passing on
  about:blank and no longer poison later steps after a successful navigate;
  fatal browser errors classify as exit 2 in tap/text/clear/scroll-to/shot;
  `http` fetch failures are exit 2, expectations evaluate before
  `--save-body`, and `http --json` emits the record; Android focused
  `text`/`clear` with no focused field exits 2 (parity with webtap);
  fence-length tracking in both spec checkers; snapshot text-hash integrity;
  `--save-snapshot` creates parent directories; gate-check fail-closed for
  token-less authors and beside-the-script matrix search.
- Added `tests/webtap_smoke.py`: a committed live smoke fixture (stdlib
  server + real Chromium flow: dialog accept scoping/dismiss, CSRF 419 vs
  200, unfollowed 302, hash-route preservation).

## [0.6.3] - 2026-12-07

### Added
- Web driver: native dialog handling (`--dialog accept|dismiss|auto`, config
  `dialog`, `WEBTAP_DIALOG`, or a flow step's `"dialog": "accept"`). The
  auto-dismiss default silently failed `confirm()`-gated submits (e.g. a
  payslip void); dialogs are now recorded in receipts and the console log.
- Web driver: raw `http` verb through the browser context (cookies and
  storage state included, redirects unfollowed by default) with
  `--expect-status` / `--expect-body` gates, so HTTP-level checks such as a
  CSRF-less POST expecting 419 run through webtap instead of a project-local
  driver. Live-verified against a local server: dialog-accepted void,
  419 without a token, 200 with it, raw 302, cookie persistence.

### Fixed
- Review round 2 (four read-only subagents): flow receipts now use semantic,
  order-independent redaction (text values, `http` data/form/header, focused
  typing, `--into=`/abbreviation forms, JSON/Bearer-shaped secrets in bodies
  and logs); flow steps are pre-flight validated before anything executes,
  with redacted errors recorded in the index; repeatable `http`
  header/form steps work (list per item or dict); per-step `--dialog` is
  scoped to its step and `last_dialog`/`last_http` no longer leak into later
  receipts; hash-route fragments survive URL redaction; prompt dialogs keep
  their page default; malformed JSON/schema inputs exit 2 (no tracebacks,
  no char-split matrix PASS); gate-check actor matching fails closed again;
  waived OPEN decisions have a canonical append-only form both spec tools
  recognise per-item; selector-less Android verbs are usage errors; webtap
  `--verbose` now explains misses; decision entries are documented as the
  bullet lines the parsers require.
- `gate-check.py`: `--json` output no longer carries a trailing prose line;
  bad `--matrix` paths exit 2 cleanly; a typo'd class is reported unknown
  (with a suggestion) instead of being fuzzy-rescued into a real gate;
  missing finding `id` and empty findings files are errors, not passes;
  single-token authors no longer match gates by one generic word.
- `spec-diff.py`: `--strict` now actually promotes warnings to failures;
  missing/invalid flag values exit 2 instead of tracebacking; `--allow-open`
  accepts `D<n>` items; duplicate decisions fail; snapshot status edits fail
  (append-only); `~~~` fences are honored; `--save-snapshot` refuses to
  baseline a violating state.
- `verify-spec-outputs.sh`: section PASS lines gate on their own section;
  fenced examples are excluded from structure/traceability; `FROZENX`-style
  statuses no longer pass; extra/unknown arguments are usage errors (exit 2).
- `uitap.py`: screencap timeouts/missing adb are clean exit-2 errors and
  never leave truncated PNGs; flow receipts/notes redact typed secrets, and
  typed values are no longer echoed to stdout or the audit log;
  `--distance 0` is honored; negative bounds work in the clickable-ancestor
  climb; coordinate taps honor `--expect`; the flow root is created up front
  and receipts record the real device serial.
- `webtap.py`: flow parse failures now append a failed step (TEST_NOTES can
  no longer say "passed" on a failed run); nested `flow` steps are rejected;
  flow roots are uniquified; `wait-stable --save` and `http --save-body` stay
  inside their step directory; role-only selectors resolve; the 40-match cap
  no longer truncates silently; container-dedupe index misalignment and the
  no-bounding-box ordering sentinel are fixed; exact filtering covers the
  aria-label branch; `--lines 0` returns nothing; redaction covers
  `--flag=value`, URL userinfo/fragments, console text, `last.json`, and the
  `url` command output; typed values are no longer echoed to stdout;
  coordinate taps honor `--expect`; a failed `prime()` reopen is retried by
  the next verb; the script is executable again.

### Changed
- Docs drift resolved: ROADMAP's shipped items moved to Done; the §14 fact
  ledger records the `v0.6.2` tag and current selftest counts; the chat
  edition's `decisions.md` header and §6 heading now match the verifier;
  SKILL.md adopts the chat edition's identified-set locking, audit rerun,
  dual OQ forms, and never-delete-waived rules (canonical append-only waiver
  form now recognised per-item by both spec tools); the Method §7 taxonomy
  gained the stale-source-metadata row aligned with the §5 matrix; taxonomy examples distinguish
  open elicitation prompts from forced-choice questions; `.uitap/` joins
  `.webtap/` in `.gitignore`.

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

<!-- Pre-changelog history: stubs reconstructed from tags when compare
links were added; detail lives in each compare link, not here. -->

## [0.4.1] - 2026-11-22

### Added
- docs: remove DSH cockpit, integrate artifact-spec as Stage 0/1 (tag `v0.4.1`; see compare link below).

## [0.4.0] - 2026-11-04

### Added
- docs: add TAM Cockpit integration and post-build freeze (tag `v0.4.0`; see compare link below).

## [0.3.1] - 2026-10-18

### Added
- docs: skill 0.3.1 and webtap 0.1.1 release sync (tag `v0.3.1`; see compare link below).

## [0.3.0] - 2026-10-17

### Added
- chore(webtap): drop the internal feature spec from the repo (tag `v0.3.0`; see compare link below).

## [0.2.2] - 2026-10-16

### Added
- docs: sync ledger to the case study v0.0.4 and close method gaps (1.3 / 0.2.2) (tag `v0.2.2`; see compare link below).

## [0.2.1] - 2026-10-16

### Added
- fix: address all 11 review items in the device driver (0.2.1) (tag `v0.2.1`; see compare link below).

## [0.2.0] - 2026-10-16

### Added
- docs: final drift sweep after the 0.2.0 changes (tag `v0.2.0`; see compare link below).

## [0.1.2] - 2026-10-16

### Added
- feat: expand the device driver to eight verbs (v0.1.2) (tag `v0.1.2`; see compare link below).

## [0.1.1] - 2026-10-16

### Added
- chore: bump skill metadata to 0.1.1 (tag `v0.1.1`; see compare link below).

## [0.1.0] - 2026-10-16

### Added
- docs: add skills.sh install badge (tag `v0.1.0`; see compare link below).

[Unreleased]: https://github.com/jjjardev/the-artifact-method/compare/v1.0.0-rc.1...HEAD
[1.0.0-rc.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.19.0...v1.0.0-rc.1
[0.19.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.15.0...v0.16.0
[0.15.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.14.0...v0.15.0
[0.14.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.10.1...v0.11.0
[0.10.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.7.2...v0.8.0
[0.7.2]: https://github.com/jjjardev/the-artifact-method/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.18...v0.7.0
[0.6.18]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.17...v0.6.18
[0.6.17]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.16...v0.6.17
[0.6.16]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.15...v0.6.16
[0.6.15]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.14...v0.6.15
[0.6.14]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.13...v0.6.14
[0.6.13]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.12...v0.6.13
[0.6.12]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.11...v0.6.12
[0.6.11]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.10...v0.6.11
[0.6.10]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.9...v0.6.10
[0.6.9]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.8...v0.6.9
[0.6.8]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.7...v0.6.8
[0.6.7]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.6...v0.6.7
[0.6.6]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.5...v0.6.6
[0.6.5]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.4...v0.6.5
[0.6.4]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.3...v0.6.4
[0.6.3]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.2...v0.6.3
[0.6.2]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.4.1...v0.6.0
[0.4.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.2.2...v0.3.0
[0.2.2]: https://github.com/jjjardev/the-artifact-method/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/jjjardev/the-artifact-method/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/jjjardev/the-artifact-method/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/jjjardev/the-artifact-method/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/jjjardev/the-artifact-method/releases/tag/v0.1.0
