# Independent case study — participant kit

The one proof TAM still owes (ROADMAP "Now", Method §13/§14): a separate
project, run end-to-end by someone other than the author, with metering.
This kit is the whole protocol. If you run it, publish whatever happens —
a stalled or failed run, written up honestly, still counts as evidence and
must not be suppressed to protect a claim.

## Who this is for

A solo developer with an app idea they already want to ship: spec-completable
(mobile/web/CLI), not security-critical, not discovery-first (Method §15
lists who should not use TAM at all). You need your own agent subscription
that exposes token/request usage, and a device or browser to test on.
Prefer the driver-tested path (Android/Flutter) or a web target.

Independence, defined: you are not the TAM author, an employee/collaborator,
or anyone with a funding stake in TAM; the idea is yours and predates any
coaching. TAM's author may give you this kit and answer questions in a
public thread (which becomes part of the record) — no private spec or
build help, no editing your conclusions.

## What you run (the pipeline, stages 0–9)

1. **Stages 0/1:** interview → frozen spec trio (`spec/spec.md`,
   `decisions.md`, `open-questions.md`), zero OPEN or recorded waivers.
   Verify the freeze: `scripts/verify-spec-outputs.sh spec` PASS.
2. **Stage 2:** one-shot brief verbatim — "create this application from
   \<SPEC\>; do not push it yet." Never ship the first artifact.
3. **Stage 3:** use the app by hand; fix obvious defects only.
4. **Stages 4/5:** two read-only swarm rounds (correctness, then design),
   findings in gate-check shape (`id | class | author | gate | evidence |
   decision`), auto-accept only through an independent gate.
5. **Stages 6/6b:** package a release candidate; bind uitap.py or
   webtap.py; run both drivers' `selftest` and record the counts.
6. **Stage 7:** black-box acceptance on your device/browser; evidence
   bundle (numbered screenshots, `TEST_NOTES.md`, raw outputs).
   `scripts/ac-runner.py run spec` maps ACs to flows mechanically.
7. **Stage 8:** fix loop — amendment before fix if the spec is wrong,
   regression test per fix, re-verify on the same target.
8. **Stage 9:** release — tag, CI, signed artifacts, evidence attached,
   checksums published and re-verified by download.

Commit at every stage. Keep prompts as pointers at artifacts.

## What you record (metering, Method §11)

One row per phase (0–1, 2, 3–5, 6, 6b, 7, 8, 9):

`phase | dates | active human minutes | wall elapsed | host+model+version | requests | tokens in/out | API spend (USD) | dominant-cost note | end-of-stage commit`

Plus a project total (requests + tokens). "Host does not expose tokens" is
an honest entry; claiming "fully metered" without totals is not.

## What "done" looks like (the evidence chain)

- Public repo under your account; frozen spec trio at a named commit with
  verifier PASS output.
- Green CI run ID on the release commit.
- Release URL with artifacts + `SHA256SUMS`, download-and-verify receipt.
- Evidence bundle attached to the release.
- Findings file + gate-check output; AC ledger (pass/fail/open — no AC
  silently dropped).
- Your write-up, in your words, including open loops and where TAM hurt.

## Incentives, stated plainly

A flat, disclosed API-cost stipend (amount in the application issue),
paid on delivering the complete meter + evidence packet — never on a
positive verdict, a shipped app, stars, or a quote. Your IP stays yours.
If the run stalls or fails, that outcome is published with your reasons.

## Apply / report

Open an issue using the **Experience report** template (`.github/`) or use
`docs/independent-case-study.md` as the spec for your run. Questions go in
the public thread, by design.
