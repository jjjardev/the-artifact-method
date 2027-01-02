# Migration pilot (outbound-agent spec)

Mechanical pilot run on a copy target `../outbound-agent/spec` with
`tam migrate ../outbound-agent/spec --out /tmp/opencode/migration-pilot/outbound-spec`.
Source remained untouched (non-destructive).

| Metric | Result |
|---|---|
| Old spec words | 20,852 (`decisions.md` adds 14,893) |
| New draft words | 9,629 (`core.md` + `decisions.md` + `features/migrated.md`) |
| Old ACs | 275, **275 accounted (100%)** |
| Old normative lines | 97 |
| New candidate rules | 372 |
| Coverage | 7 mapped, 0 merged, 365 needs-review |
| Evidence kinds | 372 `human owner` (no test-looking reasons found; no `acceptance-flows.json` in this spec) |

The pilot is a drafting aid, not a finished spec: most rules need concrete
test/flow/human evidence review. No old AC or normative line was dropped.
