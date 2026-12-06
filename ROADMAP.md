# Roadmap

Toward the best version of TAM: rigorous, evidence-first, spec-to-release, for
solo mobile/web shippers. Ordered by what makes the method provable and usable,
not by what makes it look big. Today the method is reasoned from mechanism, not
from repetition (`The_Artifact_Method.md` §13).

## Now

- **One public end-to-end case study with an evidence chain.**
  Why: every empirical claim is unverified and §14 is empty of numbers.
  Done when: a shipped app has commit hashes, a CI run, a release URL, a
  device/browser evidence bundle and a cost meter recorded in §14, in public.
- **Android `flow` verb, for parity with the web driver.**
  Why: `webtap.py flow` runs a whole acceptance pass in one session with
  per-step evidence; `uitap.py` had no equivalent, so Android runs were
  hand-driven.
  Done when: `uitap.py flow <file.json>` runs a multi-step sequence with
  per-step screenshots and receipts, aborts on the first failure, and is
  covered by the selftest.
- **Gate-coverage checker.**
  Why: the Gate Law says a gate only covers the failure classes it was built
  for, but the §5 matrix is applied by judgment, not checked (§13).
  Done when: a tool maps a finding's class to an independent gate and refuses
  auto-accept when none covers it.
- **Decision-diff engine.**
  Why: amendment → spec diff → re-freeze is done by hand (Stage 8); §12 lists
  spec-diff folding as a v2.0 candidate.
  Done when: one command lists decisions added since a freeze, maps each to the
  spec sections citing it, and flags dangling or uncited amendments.

## Next

- **AC acceptance runner.**
  Why: named the highest-value addition in §12; the drivers are its prototypes,
  but a human still walks each criterion.
  Done when: it reads the numbered acceptance criteria, drives uitap/webtap
  flows, and emits a pass/fail table tied to AC ids and the evidence bundle.
  Stage 1 (manifest + coverage) is the first step; execution follows.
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
  third platform multiplies untested surface before the first case study.
