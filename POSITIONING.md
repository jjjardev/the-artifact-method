# Positioning

The Artifact Method (TAM) is a spec-driven **software factory pipeline** for a
solo developer shipping real mobile or web software with an AI agent. The human
owns intent, the frozen contract, sequencing and gates; agents implement, audit,
package and test. Tier 1 (Stage 0/1 only) turns an idea into a frozen spec with
no driver; the full pipeline adds gated build, acceptance and release. It is
not a general coding assistant, an agile methodology, or yet a fit for
security-critical work.

**Claim:** TAM is an evidence-first method used on jjjardev's projects. Its
core premise — a clear enough contract makes implementation a commodity — is
stated, not proven; public case studies (Monofile,
`docs/case-study-monofile.md`; CubbiFile, `docs/case-study-cubbifile.md`)
document full runs, and independent validation is still owed. The spec is the
source of truth that guides and gates work while code stays the artifact. TAM
is a skill run inside an existing agent, not a toolchain or hosted product.

## How it differs from X

- **Spec Kit:** a toolkit/CLI across many stacks; TAM is one opinionated
  end-to-end software factory pipeline with gates, device acceptance and
  evidence, aimed at a solo shipper.
- **BMAD:** a full agile methodology with role modules; TAM is deliberately
  small: four owned things, seven laws, one loop.
- **OpenSpec:** a portable spec format for changes; TAM adds the pipeline that
  builds and accepts from its three-file spec.
- **Kiro:** an AWS product with specs and sandbox workflows; TAM is
  harness-agnostic, open, and lives inside the agent you already use.
- **Agent OS:** a standards layer; TAM is a gated stage pipeline, not a file.
