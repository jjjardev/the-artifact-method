# Comparison protocol (document only)

Goal: test whether TAM vNext is worth its process on a tier. This is a
protocol to run later, not a study already completed.

## Design

Run two small projects, each built three ways:

1. **TAM v0.19** (legacy pipeline)
2. **TAM vNext**
3. **Plain agent with tests** (same model, no TAM)

Use the same model, the same written project brief, and hidden acceptance
tests written before the build. Assign each build to a different fresh
context. Grade blind against the hidden tests and a short rubric; do not tell
the grader which method produced the artifact.

## Measure

For each build record: time to first working slice, total wall time, tokens
used (or `not metered`), human minutes, escaped defects found after handoff,
spec size (words/files), and tier selected.

## Decision rule

If TAM vNext does not beat the plain agent on a tier (for example `quick` or
`normal`), simplify that tier or drop its extra ceremony. If it beats the
plain agent only with more human time, report the tradeoff rather than
claiming a win. Publish honest results, including failures and `not metered`
fields.

## Current evidence status

No comparison study has been run. TAM's existing case studies are same-author
or participant runs, not independent proof; external adoption gaps remain
open.
