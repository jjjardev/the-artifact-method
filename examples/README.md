# Examples

## Real project: Monofile

For a complete, real run of the pipeline — frozen spec (rev 9, 85 decisions),
spike gate, swarm findings, amendments, device acceptance, and signed
GitHub release — see [`docs/case-study-monofile.md`](../docs/case-study-monofile.md).
The entries below are illustrative teaching examples; Monofile is the
evidence.

## worked-reference/ — a complete tiny TAM run

[`worked-reference/`](worked-reference/README.md): frozen spec trio + a real single-file app + one acceptance flow per AC, walkable end-to-end (verifier/spec-diff PASS, `ac-runner coverage` 3/3, live flows PASS via `tests/worked_reference_smoke.py`). Teaching example with synthetic data — illustrative, like minimal-spec below.

## minimal-spec/ — a tiny filled Stage 0/1 trio

[`minimal-spec/`](minimal-spec/spec.md) · first-minutes walkthrough:
[`round1-excerpt.md`](round1-excerpt.md)

A deliberately minimal, **synthetic** example of the three Stage 0/1 outputs
(`spec.md`, `decisions.md`, `open-questions.md`) so you can see the shape of
the payoff before running an interview. It is illustrative only — not a real
project spec and not evidence for the method.

Check it structurally yourself (from the repo root):

```bash
scripts/verify-spec-outputs.sh examples/minimal-spec
python3 scripts/spec-diff.py examples/minimal-spec
```

Both pass on this trio. A real interview produces decision entries with
round-by-round traceability, a fuller data model, and NOTE-driven revisions —
see `references/spec-template.md` for the structure being filled here.
