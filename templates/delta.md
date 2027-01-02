# Change: <change-id>
change: <change-id>
tier: normal
owner: <owner>
user: <who benefits>
outcome: <measurable outcome>
stop: <condition that means stop>
riskiest_unknown: <riskiest assumption>
test_author: <reviewer or builder>
base: <live hash from tam start>
spike: <optional spike result or documentation reference>
downgrade_reason: <only when downgrading a risk flag>

## Why
<Why this change exists; one paragraph.>

## Tier
<Tier rationale; this section is rationale only.>

## Risk
<Risk; for careful, include the failure/threat model.>

## ADDED
- [<feature>.<slug>] <New rule.>
  check: test <tests/test_feature.py::test_name>

## MODIFIED
- [<feature>.<slug>] <Replacement rule.>
  check: test <tests/test_feature.py::test_name>

## REMOVED
- [<feature>.<slug>]

## Out of scope
<What this change will not do.>
