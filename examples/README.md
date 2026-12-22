# Examples

## Real project: Monofile and CubbiFile

For complete, real runs of the pipeline — frozen spec, spike gate, swarm
findings, amendments, device acceptance, and signed GitHub release — see
[`docs/case-study-monofile.md`](https://github.com/jjjardev/the-artifact-method/blob/v0.8.1/docs/case-study-monofile.md) and its
successor [`docs/case-study-cubbifile.md`](https://github.com/jjjardev/the-artifact-method/blob/v0.8.1/docs/case-study-cubbifile.md)
(rebrand, brownfield fix round, legacy app transfer, public v1.0.0 release).
The entries below are illustrative teaching examples; Monofile and CubbiFile
are the evidence.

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
