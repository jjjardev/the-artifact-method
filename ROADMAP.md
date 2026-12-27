# Roadmap

Toward the best version of TAM: rigorous, evidence-first, spec-to-release, for
solo mobile/web shippers. Ordered by what makes the method provable and usable,
not by what makes it look big. Today the method is reasoned from mechanism, not
from repetition (`The_Artifact_Method.md` §13).

## Now

- **External adoption gaps.** No third-party run, parallel pilot unrun, 0 stars, no revenue; recorded honestly as open loops, not fabricated.

- **One independent end-to-end case study with an evidence chain.**
  Participant kit (protocol, metering, outreach) landed in
  `docs/independent-case-study.md` (0.7.0); recruitment is the remaining step.
  Why: Monofile/CubbiFile (same author) and the Locus Reader beta runs are
  published anchors, but no independently-run, fully-metered write-up exists
  yet and §14 has no independent numbers. Done when: a shipped app by another
  author has commit hashes, a CI run, a release URL, a device/browser evidence
  bundle and a cost meter recorded in §14, in public.
- **Physical-device breadth and metering.** Beta runs used one emulator AVD and
  exposed no token counter; the metering hook convention in §11 is ready for a
  host that does. Physical-device confirmations must be tracked artifacts.

## Done

- **Release-findings hardening** (0.19.0). Closed F1-F4 with durable guards:
  doc headroom enforcement, identity-only spec header row, 45% manual-rule
  share tracking, and final-report metering totals/status; F5 external adoption
  gaps remain honest open loops.


- **Software factory pipeline branding + docs trim** (0.18.0). TAM is
  documented as a spec-driven software factory pipeline across SKILL, README,
  POSITIONING, Method, CONTRIBUTING, STRUCTURE, skills.sh.json and GitHub
  metadata; live prose trimmed with tighter caps; no behavior change.


- **Optional post-loop final report** (0.17.0). `scripts/final-report.py
  build/check` collects contract state, context-completeness meter timeline,
  phase metering, gate timing, open loops, next brief and evidence into one
  markdown report; optional, never a gate.

- **Optional post-release beta report** (0.16.0). AI harnesses that used TAM
  can write a structured experience report after Stage 9 with
  `scripts/beta-report.py new/check` and `assets/BETA-REPORT.template.md`;
  optional, never a release gate.

- **Participant beta runs (Locus Reader v1.0.0 and v1.1.0)**. Two reports from
  an AI harness using TAM: greenfield run (revision 19, 176 ACs, 8 device
  flows) and brownfield-extension run (revision 31, 401 ACs, 10 parallel
  proposers, 39-file media corpus gate). Field evidence: the parallel build
  lane ran with 8+5 and 10 workers and zero scope violations; the security
  axis ran as a dedicated audit lens and caught real issues; host storage,
  CI-drift, flow-label, and compound-AC frictions drove the 0.11.0 fixes.
  Participant-run, same-ecosystem, not independent TAM validation.

- **AC acceptance runner, worked reference project, spec manifest** (0.7.0).
  `scripts/ac-runner.py` manifests §7 ACs, checks flow/manual/waived mapping
  coverage, and runs flows with evidence verification; `examples/worked-reference/`
  walks a complete tiny run (trio + app + flows) green in CI; the verifier emits
  a `tam-spec/1` manifest validated against `references/spec-schema.json`.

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

- **Controlled single-agent baseline for the parallel build lane.** Field runs
  exercised 8+5 and 10 disjoint-scope workers with zero scope violations and
  the recorded fallback threshold (>2 integration defects or >25% rework ends
  the pilot), but no controlled baseline meters tokens, wall clock, defects,
  and rework against single-agent.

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
