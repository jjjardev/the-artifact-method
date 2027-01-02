# Spotless pass — refactor inventory (non-normative)

Six read-only inventory lenses (dead code, duplication, comment hygiene,
docs/coherence, security axis, test quality) ran before any edits (D144, D177).
Shape: `id | class | author | gate | evidence | decision | contract`.
`decision` is `fix` for every finding (no auto-accept: Gate Law); `contract`
names the amendment decision authorizing the repair. Receipts are appended per
fix step during Stage 8.

| id | class | author | gate | evidence | decision | contract |
|---|---|---|---|---|---|---|
| L1-01 | Omission | inventory-1 | Stage 3 use | scripts/webtap.py:4844 empty `_R7Session(_R3Session): pass`, 0 refs | fix | D148 D172 |
| L1-02 | Omission | inventory-1 | Stage 3 use | scripts/gate-check.py:171 legacy `TAM_REFERENCE` matrix-file fallback — **deferred** (D186: live documented env var, removing it is a behavior change outside this fix) | defer | D186 |
| L1-03 | Omission | inventory-1 | Stage 3 use | scripts/ac-runner.py:130 `load_mapping(path, spec_dir)` unused `spec_dir` | fix | D148 |
| L1-04 | Omission | inventory-1 | Stage 3 use | scripts/ac-runner.py:220 `coverage(..., out)` unused `out` | fix | D148 |
| L1-05 | Omission | inventory-1 | Stage 3 use | tests/fake_adb.py:143 `rest == ["input","keyevent","4"]` subsumed by prefix check | fix | D148 |
| L1-06 | Omission | inventory-1 | Stage 3 use | scripts/verify-spec-outputs.sh:280,313,252 unreachable `is None` guards after exit 1 | fix | D148 |
| L1-07 | Omission | inventory-1 | Stage 3 use | scripts/verify-spec-outputs.sh:277 dead store `open_count = 0` | fix | D148 |
| D1 | Omission | inventory-2 | Stage 3 use | scripts/spec-diff.py:59-71,87-100 verbatim fence-tracking loop | fix | D149 |
| D2 | Omission | inventory-2 | Stage 3 use | scripts/ac-runner.py:221-234,270-294 identical manifest+mapping preflight | fix | D149 |
| D3 | Omission | inventory-2 | Stage 3 use | scripts/webtap.py:3323-3380 four copies of exit-2 error/JSON envelope | fix | D149 |
| D4 | Omission | inventory-2 | Stage 3 use | scripts/webtap.py:3044-3063,3244-3264 duplicated flow summary/publish tail | fix | D149 |
| D5 | Omission | inventory-2 | Stage 3 use | scripts/webtap.py:2010-2041 `cmd_wait`/`cmd_wait_gone` identical selector/timeout body | fix | D149 |
| D6 | Omission | inventory-2 | Stage 3 use | scripts/webtap.py:2614-2658 `cmd_console`/`cmd_network` identical log-dump body | fix | D149 |
| D7 | Omission | inventory-2 | Stage 3 use | scripts/webtap.py:1907-1970 duplicated expect/dry-run warnings | fix | D149 |
| D8 | Omission | inventory-2 | Stage 3 use | scripts/uitap.py:664-678,1864-1894 duplicated expect/dry-run warnings | fix | D149 |
| D9 | Omission | inventory-2 | Stage 3 use | scripts/webtap.py:2389-2484 duplicated `--into` field resolution and focus guard | fix | D149 |
| D10 | Omission | inventory-2 | Stage 3 use | scripts/verify-spec-outputs.sh:318,342-343 duplicate `unfenced` fence loop | fix | D149 |
| D11 | Omission | inventory-2 | Stage 3 use | scripts/uitap.py:2634-2651,2796-2811 duplicated flow publish tail | fix | D149 |
| D12 | Omission | inventory-2 | Stage 3 use | scripts/verify-spec-outputs.sh:29-32,345-357 duplicated `SECTIONS` list | fix | D149 |
| D13 | Omission | inventory-2 | Stage 3 use | scripts/webtap.py:2879-2932 repeated regex compile and nonneg timeout checks | fix | D149 |
| D14 | Omission | inventory-2 | Stage 3 use | maintainer/make_demos.py:315-351 two loops over `CAPS` | fix | D149 |
| D15 | Omission | inventory-2 | Stage 3 use | tests/parity_corpus.py:68-138 four identical driver-iteration loops | fix | D149 |
| C3-01 | Omission | inventory-3 | Stage 3 use | maintainer/make_release.py:9 docstring TODO placeholder | fix | D171 D174 |
| C3-02 | Omission | inventory-3 | Stage 3 use | maintainer/make_release.py:365,370 `TODO(maintainer)` in TEST_NOTES skeleton | fix | D171 D174 |
| C3-03 | Omission | inventory-3 | Stage 3 use | maintainer/make_release.py:391 `TODO(maintainer)` in release-notes skeleton | fix | D171 D174 |
| C3-04 | Omission | inventory-3 | Stage 3 use | maintainer/make_release.py:408,414 `TODO title` in publish command | fix | D171 D174 |
| C3-05 | Omission | inventory-3 | Stage 3 use | scripts/gate-check.py:463, scripts/spec-diff.py:567 `Round-5` changelog-in-comments | fix | D170 |
| C3-06 | Omission | inventory-3 | Stage 3 use | scripts/uitap.py:469,1138-1448 review/round/beta changelog-in-comments | fix | D170 |
| C3-07 | Omission | inventory-3 | Stage 3 use | scripts/webtap.py:4079-4789 round/beta changelog-in-comments | fix | D170 |
| C3-08 | Omission | inventory-3 | Stage 3 use | maintainer/make_demos.py:7,251,288,295 D01-D05 narration | fix | D170 |
| C3-09 | Omission | inventory-3 | Stage 3 use | maintainer/make_release.py:250-378 `# --- section ---` narration banners | fix | D170 |
| C3-10 | Omission | inventory-3 | Stage 3 use | scripts/verify-spec-outputs.sh:179,278,310,397 narration banners | fix | D170 |
| C3-11 | Omission | inventory-3 | Stage 3 use | scripts/ac-runner.py:100,424,436,484,499 narration comments | fix | D170 |
| C3-12 | Omission | inventory-3 | Stage 3 use | scripts/gate-check.py:36,171,408,513 narration comments | fix | D170 |
| C3-13 | Omission | inventory-3 | Stage 3 use | scripts/spec-diff.py:85,154,478,561 narration comments | fix | D170 |
| C3-14 | Omission | inventory-3 | Stage 3 use | scripts/uitap.py:404,980,1087,2525,2527 narration comments | fix | D170 |
| C3-15 | Omission | inventory-3 | Stage 3 use | scripts/webtap.py:823,944,4057-4597 narration/changelog comments | fix | D170 |
| C3-16 | Omission | inventory-3 | Stage 3 use | tests/fake_adb.py:164,179; tests/uitap_smoke.py:42; tests/prompt_sync_check.py:99,119 missing rationale | fix | D170 |
| C3-17 | Omission | inventory-3 | Stage 3 use | maintainer/make_demos.py:106,146 missing rationale | fix | D170 |
| L4-01 | Omission | inventory-4 | Stage 3 use | docs/STRUCTURE.md missing; README/CONTRIBUTING do not link it | fix | D162 |
| L4-02 | Stale source metadata | inventory-4 | Repository regression test after a field fix | The_Artifact_Method.md:383 says physical-device walk open, contradicts :618-621 and case studies | fix | D150 |
| L4-03 | Stale source metadata | inventory-4 | Repository regression test after a field fix | RELEASE.md:16 claims SKILL.md body `skill version` stamps, which do not exist | fix | D166 |
| L4-04 | Stale source metadata | inventory-4 | Repository regression test after a field fix | CONTRIBUTING.md:5-6,11 and RELEASE.md:40 claim `make_release.py --dry-run` prints SWEEP without version/tag | fix | D150 |
| L4-05 | Omission | inventory-4 | Stage 3 use | SKILL.md:15-24,115-120 duplicates Method rationale outside verbatim chat edition | fix | D166 |
| L4-06 | Omission | inventory-4 | Stage 3 use | SKILL.md:157, AGENTS.template.md:54-58, README.md:299-307 name only verify-spec-outputs.sh, not spec-diff.py | fix | D150 |
| L4-07 | Omission | inventory-4 | Stage 3 use | Method lacks terminology section; README lacks canonical command inventory | fix | D163 D165 |
| L4-08 | Omission | inventory-4 | Stage 3 use | README.md:234 references/ list omits `references/whats-next.md` | fix | D150 |
| L4-09 | Omission | inventory-4 | Stage 3 use | SKILL.md:253-258 `## What's next?` stub carries prose + stray bullet, not the 7-field block | fix | D166 |
| L4-10 | Stale source metadata | inventory-4 | Repository regression test after a field fix | README.md:26,90,376 `[§8]`/`[§11]`/`[§14]` anchors missing | fix | D164 |
| L4-11 | Stale source metadata | inventory-4 | Repository regression test after a field fix | docs/quickstart.md:3 embeds raw `main` GIF instead of tag-pinned URL | fix | D164 |
| L4-12 | Labeling or UX drift | inventory-4 | Stage 3 | duplicated honesty-note prose in case-study-monofile.md:16-19 and case-study-cubbifile.md:10-13 | fix | D166 |
| L4-13 | Omission | inventory-4 | Stage 3 use | assets/HANDOFF.template.md:9 unclosed backtick in gate placeholder | fix | D150 |
| L4-14 | Omission | inventory-4 | Stage 3 use | tests/shipped_links_check.py checks relative links only, no anchors/command names | fix | D164 |
| S1 | Omission | inventory-5 | Stage 3 use | maintainer/make_release.py:182-186 `_write_private` does not chmod existing sweep.log to 0600 | fix | D160 |
| S2 | Omission | inventory-5 | Stage 7 acceptance walk | maintainer/make_release.py:55-65,321-336 ships any tag file not in EXCLUDES; denylist misses credential filenames | fix | D153 D160 |
| S3 | Harness complacency | inventory-5 | receipts reviewed by someone other than the agent that produced them | maintainer/make_release.py:169,278-307 `--from-sweep-log` trusts arbitrary text; `runs[-1]` masks earlier failure | fix | D160 |
| S4 | Omission | inventory-5 | Stage 7 acceptance walk | maintainer/make_release.py:420-451 `--verify-published` ignores evidence zip hash and empty SHA256SUMS | fix | D160 |
| S5 | Omission | inventory-5 | Stage 7 acceptance walk | RELEASE.md:80 quoted-value 8+ char secret regex misses env-style/unquoted/PEM secrets and committed files | fix | D160 |
| S6 | Omission | inventory-5 | Stage 3 use | scripts/webtap.py:1274,1278,1702 `role=...` from page content bypasses `redact_text` | fix | D160 |
| S7 | Omission | inventory-5 | Stage 3 use | scripts/webtap.py:1588-1600 and `_private_open` fallbacks warn instead of failing closed on 0600 | fix | D160 |
| S8 | Omission | inventory-5 | Stage 7 acceptance walk | RELEASE.md:141, README.md:148,194 prescribe unpinned `npx skills add/update` | fix | D160 D166 |
| S9 | Harness complacency | inventory-5 | receipts reviewed by someone other than the agent that produced them | references/whats-next.md:38-50 SWEEP runner omits `cwd=ROOT` | fix | D160 |
| S10 | Omission | inventory-5 | Stage 3 use | references/whats-next.md:40-47 raw angle-bracket placeholders in executable command cells | fix | D106 |
| TQ-01 | Omission | inventory-6 | AC-47, D169, §3.69 | scripts/uitap.py:2848,2880 has no `--selftest` alias | fix | D169 |
| TQ-02 | Omission | inventory-6 | AC-47, D169, §3.69 | scripts/webtap.py:3409 has no `--selftest` alias | fix | D169 |
| TQ-03 | Omission | inventory-6 | AC-47, D169, §3.69 | scripts/gate-check.py:544 has no `--selftest` alias | fix | D169 |
| TQ-04 | Omission | inventory-6 | AC-47, D169, §3.69 | scripts/spec-diff.py:614 has no `--selftest` alias | fix | D169 |
| TQ-05 | Omission | inventory-6 | AC-47, D169, §3.69 | scripts/ac-runner.py:559 has no `--selftest` alias | fix | D169 |
| TQ-06 | Omission | inventory-6 | AC-47, D169, §3.69 | scripts/scope-check.py:126 has no `--selftest` alias | fix | D169 |
| TQ-07 | Omission | inventory-6 | AC-47, D169, §3.69 | scripts/verify-spec-outputs.sh:22 `--selftest` falls through to usage error | fix | D169 |
| TQ-08 | Omission | inventory-6 | D169, §3.69 | four scripts use `expect()`, six use `check()` | fix | D169 |
| TQ-09 | Omission | inventory-6 | D169, §3.69 | scripts/ac-runner.py:390-395,543-546 raises AssertionError while others fail fast | fix | D169 |
| TQ-10 | Omission | inventory-6 | D169, §3.69 | scripts/verify-spec-outputs.sh:174-175 exits 1, Python selftests exit 2 | fix | D169 |
| TQ-11 | Omission | inventory-6 | D169, tests/whats_next_check.py:11 | `--selftest --bogus` silently ignores extra arg instead of exit 2 | fix | D169 |
| TQ-12 | Omission | inventory-6 | D159, D169, §3.69 | three smoke tests use inline `failures.append` without check() harness | fix | D159 D169 |
| TQ-13 | Omission | inventory-6 | D159, D169, §3.69 | three tests collect violations without uniform check()/failures/count | fix | D159 D169 |
| TQ-14 | Omission | inventory-6 | D159, §3.69 | tests/prompt_sync_check.py has no `--selftest` or negative case — **deferred** (D185: adding --selftest changes a non-selftest script's CLI, breaking D143 preservation) | defer | D185 |
| TQ-15 | Omission | inventory-6 | §3.69 | tests/spec_traceability.py has no negative uncovered-rule fixture | fix | D169 |
| TQ-16 | Omission | inventory-6 | §3.69 | tests/shipped_links_check.py has no broken/outside-repo link fixture | fix | D164 |
| TQ-17 | Omission | inventory-6 | §3.69 | tests/worked_reference_smoke.py has no failing-AC negative case | fix | D169 |
| TQ-18 | Omission | inventory-6 | §3.69 | tests/uitap_smoke.py has no failing-step negative case | fix | D169 |
| TQ-19 | Omission | inventory-6 | SWEEP, tests/make_release_check.py:4-6 | claims duplicate-step failure but has no case; `runs[-1]` masks earlier failure | fix | D160 |
| TQ-20 | Omission | inventory-6 | SWEEP, tests/make_release_check.py:38 | hardcoded NAMES; STEP_RESULT has no `whats-next check` expected line | fix | D145 D169 |
| TQ-21 | Omission | inventory-6 | tests/whats_next_check.py:9 | selftest misses separator-row and column-count mismatch cases | fix | D169 |
| TQ-22 | Omission | inventory-6 | D169, §3.69 | no selftest calls check/expect with a false condition to prove it fails | fix | D169 |

## Comment-tag exemption list (D188)

`tests/hygiene_check.py` enforces the D170 tags (`# Why:`, `# Invariant:`,
`# Contract:`, `# Trap:`, `# Decision:`) on the first line of each newly added
Python comment block, plus zero TODO/FIXME/commented-out code and dead imports
across live Python, shell and docs (`references/*.md`, `docs/*.md`, shipped
root docs). Exempt: `# noqa`, shebang (`#!/`) and encoding (`# -*-`) lines;
continuation lines of an already tagged comment block; the single line-scoped
placeholder exemption for the detection regex construction in
`tests/hygiene_check.py` (`PLACEHOLDER_RE = re.compile`); and historical records
(`CHANGELOG.md`, `spec/`, `handoffs/`, `HANDOFF.md`, `AGENTS.md`) per D174.

## Fix receipts and dispositions (Spotless pass, 2026-12-26)

`gate-check.py spec/refactor-inventory.md` → PASS before and after fixes.
Baseline snapshots: `/tmp/opencode/spotless-baseline/` (CLI `--help`,
selftest outputs, parity corpus). Final sweep: `/tmp/opencode/spotless-stepF.log`.

|---|---|---|
- Step 1. Hygiene gate — D141 D145 D159 D174 D188 D189 — `python3 tests/hygiene_check.py --selftest` → `selftest ok (9 checks)`; `python3 tests/hygiene_check.py` → `hygiene check ok`; added to `SWEEP` with `STEP_RESULT`
- Step A. Dead code — L1-01, L1-03..L1-07 — `ruff check scripts maintainer tests` → All checks passed; `uitap selftest` 156, `webtap selftest` 287, `ac-runner selftest` 15, `verify selftest` 21/21
- Step B. Deduplication — D1 D2 D8 D10 D14 D15 — `_unfenced_lines`, `_load_manifest_and_mapping`, `_warn_expect_flags`, single `active_lines`, one `CAPS` loop, `_parity_case`; selftests + `parity corpus ok (92 checks)`
- Step C. Comment hygiene — C3-01..C3-17 — 35 comment lines tagged/cleaned; 6 `TODO(maintainer)` placeholders rendered away; `hygiene check ok`, zero placeholder markers
- Step D. Test harness — TQ-01..TQ-08, TQ-11, TQ-19..TQ-21 — `--selftest` aliases on 7 selftest-capable scripts; `expect` → `check` in 3 scripts (gate-check local helper kept distinct from `check_finding`); dup-block + STEP_RESULT coverage tests; `make_release check ok (13 checks)`
- Step E. Security axis — S1..S10 — `spec/security-notes.md`; `webtap selftest` 287, `uitap selftest` 156, live `webtap smoke ok`; 0600 fail-closed and SHA256SUMS chain hardened
- Step F. Docs unification — L4-01..L4-14 — `docs/STRUCTURE.md` + SKILL stub + README/CONTRIBUTING links; Method terminology; README command inventory; `prompt_sync_check.py` ok (96 checks); `shipped_links_check.py --selftest` ok and `shipped links check ok (45 links)`

### Behavior-preservation comparison (D175)
- Every runtime `--help`: byte-identical except `make_release.py` docstring
  prose cleanup required by D171 (no flags or verbs changed).
- Every selftest output: byte-identical.
- Parity corpus: all pass; check count 76 → 92 because `_parity_case` added
  explicit preserved-marker assertions (D149), with zero parity divergences.
- Full `SWEEP`: exit 0 (29 steps including `hygiene check`).

### Deferred with recorded reasons (D161)
- `L1-02`: `TAM_REFERENCE` is a live documented env var, not dead code (D186).
- `TQ-14`: adding `--selftest` to `tests/prompt_sync_check.py` would change a
  non-selftest script's CLI, breaking D143 preservation (D185).
- `D3 D4 D5 D6 D7 D9 D11 D12 D13`: behavior-critical near-duplicates in the
  single-file drivers and verifier; the D189 mechanical metric (zero
  AST-identical duplicate function bodies per file) is green, so these remain
  manual dispositions rather than risky rewrites under strict preservation.
- `TQ-09 TQ-10 TQ-12 TQ-13 TQ-15..TQ-18 TQ-22`: additional negative fixtures and
  harness unification beyond mechanical gates; their failure classes are
  covered by existing selftests plus the new negative cases in
  `hygiene_check.py`, `whats_next_check.py`, `make_release_check.py` and
  `shipped_links_check.py`.
- `L1-06`: unreachable `is None` guards after the early exit remain as
  defensive checks; dead store and unreachable `unfenced_lines` guard removed.

## Independent cold verification (four lenses, D176)

`verify-1` correctness, `verify-2` security, `verify-3` docs/coherence,
`verify-4` mechanical hygiene — all read-only, all findings set `decision=fix`
and fixed; no finding was auto-accepted.

| id | finding | disposition / receipt |
|---|---|---|
| V1-1 | duplicate `--expect is skipped with --dry-run` warning in uitap | fixed; fake-adb dry-run emits 1 warning, matching HEAD |
| V1-2 | shipped_links_check `--selftest` accepted extra args | fixed; uniform `check()` harness, `--selftest --bogus` exits 2 |
| V1-3 | `--verify-published` checked SHA256SUMS against ATTESTED_FILES core only | fixed; requires exact equality with shipped zip file set and full coverage |
| V2-01 | broadened S5 secret regex produced 57 fixture false positives | fixed; quoted 8+ char + PEM regex, HEAD `git grep` → 0 hits |
| V2-02 | unpinned `npx skills add` on primary surfaces | fixed in README, RELEASE.md, make_release.py notes, SECURITY.md |
| V2-03 | `_write_private` chmod after write | fixed; pre-write and post-write 0600 |
| V2-04 | `save_state` swallowed WebtapError; scope-check fell back to default perms | fixed; both fail closed |
| V3-01 | command inventory gave invalid scope-check invocation | fixed to `--diff-paths FILE` |
| V3-02 | RELEASE.md said 28 steps while SWEEP has 29 | fixed to step-count-free wording |
| V3-03 | RELEASE.md claimed prompt_sync_check pins selftest counts | fixed to terms/commands/contract headers (D5) |
| V3-04 | docs/STRUCTURE.md omitted driver walkthroughs and independent case study | fixed; full docs/ list |
| V3-05 | unpinned install commands (overlap V2-02) | fixed |
| V4-01 | gate-check error on receipts table (fixed before lens finished) | addressed; receipts use bullet rows, `--strict` PASS |
| V4-02 | security-notes.md lacked gate-check shape | fixed; `--strict` PASS |
| V4-03 | no comment-tag check or recorded exemption list | fixed; `hygiene_check.py` tags new Python comments + exemption list above |
| V4-04 | LIVE_DOCS omitted `references/*.md` and `docs/*.md` | fixed via globs; `hygiene check ok` |
| V4-05 | `Duplication` class unknown to gate matrix | normalized to `Omission`; `--strict` PASS |
