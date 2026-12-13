# Roadmap

Toward the best version of TAM: rigorous, evidence-first, spec-to-release, for
solo mobile/web shippers. Ordered by what makes the method provable and usable,
not by what makes it look big. Today the method is reasoned from mechanism, not
from repetition (`The_Artifact_Method.md` §13).

## Now

- **One independent end-to-end case study with an evidence chain.**
  Why: Monofile (same author) is published, but no independently-run,
  fully-metered write-up exists yet and §14 has no independent numbers.
  Done when: a shipped app by another author has commit hashes, a CI run,
  a release URL, a device/browser evidence bundle and a cost meter
  recorded in §14, in public.

## Done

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

- **AC acceptance runner.**
  Why: named the highest-value addition in §12; the drivers are its prototypes,
  but a human still walks each criterion.
  Done when: it reads the numbered acceptance criteria, drives uitap/webtap
  flows, and emits a pass/fail table tied to AC ids and the evidence bundle.
  Stage 1 (an AC manifest — AC ids extracted from the spec — plus a coverage
  table mapping each AC to a flow) is the first step; execution follows.
- **Worked reference project.**
  Why: the method is learnable by prose, not by example.
  Done when: a small complete project ships with its spec, decisions.md, build
  output and acceptance evidence, walkable end to end.
- **Spec schema.**
  Why: `verify-spec-outputs.sh` checks structure by string matching.
  Done when: a machine-readable schema validates the three outputs and the
  verifier uses it.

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
