# Context fitting (two rules, loaded on demand)

Attribution: adapted from jjjardev/Context-Fitted. Only two rules are
imported; the full spectrum taxonomy is deliberately not part of TAM. This
is a hypothesis, not a measured gain.

## 1. Pick the context state on purpose

Match the context to the job:

- **Cold** for review and spec checks: a fresh reader with the artifact and
  none of the conversation that produced it catches what the author cannot
  (see the cold spec review in `references/scribe-protocol.md`).
- **Grounded** for implementation: the builder works with the contract, the
  baseline, and the receipts in reach.

Say which state a step needs before starting it, and start a fresh context
when the current one has the wrong state.

## 2. Defensive reset

Reset instead of pushing on when any of these appears:

- three failed fixes on the same defect;
- workarounds growing around a problem instead of the fix shrinking it;
- rationalizing a failing case ("it probably passes", "the test is wrong").

Write the verified state to files first (what is known to pass, the exact
failing command, the hypotheses ruled out), then reset into a clean context
that reads those files. A reset without a written state loses the work; a
written state makes the next context cheaper than this one.
