# Positioning

The Artifact Method is a spec-to-release pipeline for a solo developer shipping real mobile or
web software with an AI agent. The human owns intent, the frozen contract,
sequencing and gates; agents do implementation, audits, packaging and device
testing. Tier 1 (Stage 0/1 only: interview → frozen spec, no driver needed) is for someone who can judge the result hands-on but need not write
code; the full pipeline is for someone who can already build and ship (or an
agent they trust to run the terminal steps while they gate them) and wants
repeatable spec-first discipline plus evidence-based acceptance — not a
beginner tutorial or a team process. It is not a general coding assistant, not an agile methodology,
and not a fit yet for security-critical work.

**Claim:** TAM is an evidence-first method, used on jjjardev's projects. Its
core premise (a clear enough contract makes implementation a commodity) is
stated, not proven; the public separate-project case studies (Monofile,
see `docs/case-study-monofile.md`, and its successor CubbiFile,
`docs/case-study-cubbifile.md`) document full runs, and independent
validation is still owed. It sits in the
spec-anchored layer of spec-driven development: the spec is the source of truth
that guides and gates the work, while code stays the artifact. It is a skill you
run inside an existing agent, not a toolchain or a hosted product.

## How it differs from X

- **Spec Kit:** a toolkit and CLI for the spec-driven workflow across many
  stacks; TAM is one opinionated end-to-end pipeline with gates, device
  acceptance and evidence, aimed at a solo shipper.
- **BMAD:** a full agile methodology with role modules and a large process
  surface; TAM is deliberately small: four owned things, seven laws, one loop.
- **OpenSpec:** a portable spec format for capturing changes; TAM uses its own
  three-file spec and adds the pipeline that builds and accepts from it.
- **Kiro:** an AWS product with specs, deterministic workflows, property-based
  tests and sandbox evidence; TAM is harness-agnostic, open, and lives inside
  whatever agent you already use.
- **Agent OS:** a standards layer that tells agents how to work in a repo; TAM
  is a stage-by-stage method with gates, not a standards file.
