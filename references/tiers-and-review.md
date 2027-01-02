# Tiers and review

The tier table and stage names are in `SKILL.md`; this file defines how to
choose and run the gate. Tiers are chosen per change, not per project.

## Choosing a tier

- Default `normal`. Use `quick` only for a small fix, copy change, or script
  that does not touch a risky surface. Use `careful` for security, auth,
  money, migrations, and untrusted input.
- `tam start` proposes `careful` when `[risk] flags` is non-empty, otherwise
  `normal`. The owner may choose another tier with `--tier`; downgrading any
  careful trigger requires `--downgrade-reason` recorded in the delta.
- Confirmed risk flags force `careful` unless the owner records a downgrade,
  and the adversarial security review remains mandatory: record it with
  `tam approve --security-review --by <reviewer>` before `verify --release`.
  The tool cannot prove who ran a review; the owner must ensure the reviewer
  is not the builder.
- `quick` still keeps the simple evidence contract: a test link or explicit
  `human`/`waived` evidence, budgets, and owner scope/acceptance/release
  approval before release. It skips spec review, code review, the structure
  gate, and the human walkthrough requirement.

## Tiers in practice

- `normal`: at most 600-word delta, at most 7 questions, one fresh-context
  spec review pass, one code reviewer, about a 5-minute owner check. Add a
  second code reviewer only if the first finds three or more reproduced
  majors.
- `careful`: delta plus a failure/threat model in `Risk`; at most 7 questions
  per round for 2 rounds; at most 2 spec review passes; 2 code reviewers, one
  adversarial; full owner walkthrough.
- `quick`: commit message plus test; 0 questions; no spec or code review;
  optional walkthrough.

## Questions and defaults

Ask only what changes the design. Apply expert defaults silently, then show
them once as a vetoable list. Stop at 7 questions (or 7 per round for two
rounds in careful). Pure taste decisions are the owner's; never delegate them
or label a preference with a default. Record deliberate answers and
deviations in the delta rather than in a copied decision index.

## Review loop

- A fresh context performs spec and code review: a reviewer without the
  conversation that produced the artifact. The builder's own reread is not a
  review.
- Findings use: `id | severity | where | finding | why it matters | suggested
  resolution`. A **blocker** must name the broken rule/test or an exact
  reproduction; otherwise it is at most a **major**. Nits and minors are
  recorded but never force another pass.
- Reviews stop when a pass finds no blocker. In normal, a second reviewer is
  added only after three or more reproduced majors; in careful, use two
  reviewers with one adversarial. If a blocker recurs or a major remains, run
  another pass (max 2 spec passes in careful).
- Before `tam verify --release`, every open major must be fixed or accepted by
  the owner with a recorded reason. Minors may be deferred with a reason.
  Findings and dispositions are kept in the project notes or delta.
- For a fixed defect, add a regression test reproducing it. A fix round adds
  no scope; if behavior grows, stop and amend the delta.

## Owner approvals and learning

`tam approve <human-rule-id>` records a human check approved by that rule's
current content hash. `tam approve --scope`, `--acceptance`, and `--release`
record owner gates bound to the current change fingerprint (delta hash, or
live spec when there is no delta). Editing a rule or the spec invalidates the
affected approval; `--by NAME` records the approver. `tam approve
--security-review` records the required review for risky changes.

`tam verify --release` requires all three owner gates, the security review
when flagged, no pending human checks, a clean tree, and fresh runs. `tam ship`
runs the configured release command only after that release evidence matches
the current tree. After shipping, `tam learn <continue|change|stop> --outcome
TEXT` records the Stage 6 decision and clears the pending Learn item; if the
outcome is unknown, write `not metered`.
