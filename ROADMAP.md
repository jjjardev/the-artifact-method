# Roadmap

Toward the best version of TAM: rigorous, evidence-first, spec-to-release, for
solo mobile/web shippers. Ordered by what makes the method provable and usable,
not by what makes it look big. Today the method is reasoned from mechanism, not
from repetition (`The_Artifact_Method.md` §13).

## Now

- **One independent end-to-end case study with an evidence chain.**
  Participant kit (protocol, metering, outreach) landed in
  `docs/independent-case-study.md` (0.7.0); recruitment is the remaining step.
  Why: Monofile (same author) is published, but no independently-run,
  fully-metered write-up exists yet and §14 has no independent numbers.
  Done when: a shipped app by another author has commit hashes, a CI run,
  a release URL, a device/browser evidence bundle and a cost meter
  recorded in §14, in public.

## Done

- **AC acceptance runner, worked reference project, spec manifest** (0.7.0).
  `scripts/ac-runner.py` manifests §7 ACs, checks flow/manual/waived mapping
  coverage, and runs flows with evidence verification; `examples/worked-reference/`
  walks a complete tiny run (trio + app + flows) green in CI; the verifier emits
  a `tam-spec/1` manifest (`references/spec-schema.json` describes the shape —
  verifier-consumes-schema validation itself remains open).

- **CubbiFile follow-up case study** (2026-12-19). Monofile was archived and
  rebranded as CubbiFile (new app id, same logo); `docs/case-study-cubbifile.md`
  records the brownfield fix round, 12 legacy-export transfers, frozen spec
  revision 28, and public v1.0.0 GitHub release. Same author, not independent.

- **First separate-project public case study: Monofile** (2026-12-13).
  End-to-end TAM run on a real Flutter/Android product — frozen spec rev 9
  (85 decisions), spike gate, five amendment rows, device acceptance, signed
  `v1.0.0` release — written up in `docs/case-study-monofile.md` with a
  git-metafile timeframe (22 commits, 15h 39m wall clock). Same author:
  proof of portability to a second product, not independent validation.

- **Android `flow` verb, for parity with the web driver** (skill 0.6.0).
  `uitap.py flow <file.json>` runs a multi-step sequence with per-step
  screenshots and receipts, aborts on the first failure, selftest-covered.
- **Gate-coverage checker** (skill 0.6.0). `scripts/gate-check.py` maps a
  finding's class to an independent gate and refuses auto-accept when none
  covers it.
- **Decision-diff engine** (skill 0.6.0). `scripts/spec-diff.py` lists
  decisions added since a freeze, maps each to the spec sections citing it,
  and flags dangling or uncited amendments.

## Next

- **Two-subagent pilot of the parallel build lane.** The lane is documented in
  `references/parallel-build.md` with its fallback threshold recorded (>2
  integration defects or >25% rework of merged lines ends the pilot). Why: the
  lane is specified and selftested, not yet exercised. Done when a real
  project with seams runs the pilot and meters tokens, wall clock, integration
  defects and rework against a single-agent baseline.

## Later

- **Benchmark harness.** Why: no counterfactual exists (§11). Done when the
  same task runs with and without the method, metered, compared on defects
  caught, cost and time.
- **Spec-as-source.** Why: TAM is spec-anchored today; the spec-as-source rung
  is untried. Done when a spec can regenerate equivalent source that passes the
  same acceptance run.

## Explicitly not

- **Chasing field leadership.** The field differs by layer and enforcement and
  has no single best; star counts are not evidence. Aim: the best version of
  TAM, not the biggest.
- **More multi-agent orchestration.** Swarms already cover reading; the open
  gaps are evidence and verification, not agent count.
- **iOS before proof.** Android is driver-tested and web is smoke-tested; a
  third platform multiplies untested surface before independent repetition.
