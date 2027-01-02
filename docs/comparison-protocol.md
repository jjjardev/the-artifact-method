# Comparison protocol (document only)

Goal: test whether TAM vNext is worth its process on a tier. This is a
protocol to run later, not a study already completed.

## Design

Run two small projects, each built three ways:

1. **TAM v0.19** (legacy pipeline)
2. **TAM vNext**
3. **Plain agent with tests** (same model, no TAM)

Use the same model and settings, the same written project brief, and hidden
acceptance tests written before the build. Use a fresh context for every
build. Run **3 independent repetitions per arm per project** (18 builds total)
and report all runs, including stalls. Grade blind against the hidden tests
and a short rubric; do not tell the grader which method produced an artifact.

**Arm setup:** install v0.19 from its tagged skill and follow its documented
pipeline; install vNext from the rc/release skill and run the README
quickstart with the tier chosen from the brief's risk flags (owner may
override); the plain arm gets the same brief and hidden-test requirement with
no TAM skill loaded. Record any deviation.

## Measure

- **Primary outcome:** hidden acceptance tests passed (correctness) and
  escaped defects found after handoff.
- **Secondary:** time to first working slice, total wall time, tokens used (or
  `not metered`), human minutes, spec size (words/files), and tier selected.

## Decision rule

At a given tier, vNext must be **no worse than plain agent on primary outcome**
(hidden tests + escaped defects) and **at least 20% faster on total active
time** (human minutes + agent wall time), with human minutes no higher than
plain agent. If it fails either condition, simplify that tier or drop its
extra ceremony. If it wins only by spending more human time, report the
tradeoff instead of claiming a win. Publish honest results, including
failures and `not metered` fields.

## Current evidence status

No comparison study has been run. Historical case studies are archived
same-author/participant records, not independent vNext proof; external
adoption gaps remain open.
