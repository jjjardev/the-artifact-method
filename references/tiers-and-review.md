# Tiers and review

The tier limits table and the six stages live in `SKILL.md`. This file
defines how to choose and run a tier's review and approval gate.

## Choosing a tier

Default `normal`. Use `quick` only for a small fix, copy change, or script
without a risky surface. Use `careful` for security, auth, money, migrations,
and untrusted input; `[risk] flags` in `tam.toml` propose `careful`
automatically. The owner may choose another tier with `--tier`; downgrading a
careful trigger requires `--downgrade-reason` recorded in the delta.

A risky change keeps the adversarial security review even after a downgrade:
record `tam approve --security-review --by <reviewer>` from someone other
than the builder before release. `quick` still keeps the evidence link,
budgets, and owner release approvals; it skips spec and code review, the
structure gate, and the walkthrough requirement.

## Questions and defaults

Ask only what changes the design. Apply expert defaults silently, then show
them once as a vetoable list. `quick` asks nothing; `normal` asks at most 7;
`careful` asks at most 7 per round for 2 rounds. Pure taste decisions belong
to the owner: never delegate them or label a preference with a default.
Record deliberate answers and deviations in the delta rather than in a copied
decision index; there is no completeness meter or weighted taxonomy.

## Review loop

- A fresh context performs spec and code review: a reviewer without the
  conversation that produced the artifact. The builder's own reread is not a
  review.
- Findings use `id | severity | where | finding | why it matters | suggested
  resolution`. A blocker must name the broken rule/test or an exact
  reproduction; otherwise it is at most a major.
- Reviews stop when a pass finds no blocker; minors never force another round.
  Majors found must be fixed or owner-accepted with a recorded reason before
  ship.
- `normal` runs one spec review pass and one code reviewer; add a second code
  reviewer only after the first finds three or more reproduced majors.
  `careful` allows up to 2 spec review passes and requires 2 code reviewers,
  one adversarial. `quick` runs no spec or code review.
- A fixed defect adds a regression test. A fix round adds no scope; if
  behavior grows, stop and amend the delta first.

## Human checks and owner approvals

`tam approve <rule-id>` records a human check approved by that rule's current
content hash. `tam approve --scope`, `--acceptance`, and `--release` record
owner gates bound to the change identity, live spec hash, and any open delta
hash; `--by NAME` records the approver. Editing a rule, the live spec, or an
open delta invalidates the affected approval. Re-approve after merge if the
state changed. `tam approve --security-review` records the risky-change
review required above. `references/build-and-verify.md` defines which
approvals a release verify consumes.
