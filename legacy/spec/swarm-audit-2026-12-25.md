# Stage 4 audit swarm findings (2026-12-25, v0.10.0 increment)

Two deconflicted read-only lenses were planned, but both subagent sessions hit
the provider's free usage limit (`Free usage limit reached`), so the audit ran
sequentially in one context under Context Law (SKILL.md Law 1). Lens A =
correctness/auditor, Lens B = attacker/security axis (`references/security-axis.md`).
Shape: `id | class | author | gate | evidence | decision`. No finding is
auto-accepted (Gate Law); `scripts/gate-check.py` is run on this file.

| id | class | author | gate | evidence | decision |
|---|---|---|---|---|---|
| A1 | Stale source metadata | audit-swarm-A (sequential) | Repository regression test after a field fix | `RELEASE.md` §1 lists version stamps but omits `spec/spec.md` and `spec/decisions.md` headers, though `tests/prompt_sync_check.py` now pins them (81 checks) and `maintainer/bump-version.py` updates them; RELEASE.md §1 explicitly requires the list to match the script. | fix |
| A2 | Stale source metadata | audit-swarm-A (sequential) | Repository regression test after a field fix | `RELEASE.md` §2 "In full" sweep block omits `maintainer/` from py_compile/ruff and misses 8 of the 28 steps in `maintainer/make_release.py` `SWEEP` (`python3 -c "import sys; sys.path.insert(0,'maintainer'); import make_release; print(len(make_release.SWEEP))"` → 28), including `whats-next check`, `spec traceability`, `spec AC coverage`, `make_release check`, `shipped links check`, `verify spec/`, `spec-diff spec/`, `scope-check selftest`. | fix |
| A3 | Stale source metadata | audit-swarm-A (sequential) | Repository regression test after a field fix | `maintainer/bump-version.py` docstring lines 6-8 lists the stamps moved together but omits the two contract headers added at lines 103-110. | fix |
| A4 | Omission | audit-swarm-A (sequential) | Stage 3 use | `references/whats-next.md` row `0` command cell `n/a - manual gate (D75)` cites D75 (concern-area weights), not a decision supporting manual gates; misleading citation under D83. | fix |
| A5 | Omission | audit-swarm-A (sequential) | A deterministic test | `tests/whats_next_check.py` `selftest()` uses bare `assert`, so `python3 -O` strips every assertion; surrounding checks (`tests/make_release_check.py`) use `check()` + exit 1. | fix |
| A6 | Harness complacency | audit-swarm-A (sequential) | Stage 3 use | `tests/prompt_sync_check.py` new check uses generic `"MUST READ" in skill` rather than pinning the `references/whats-next.md` MUST-read stub line, so the check can pass via an unrelated MUST READ. | fix |
| B1 | Stale source metadata | audit-swarm-B (sequential) | Stage 9 release | `maintainer/bump-version.py` rewrote README.md and examples/README.md absolute links to `/v0.10.0/` before tag `v0.10.0` exists; tag-pinned links are dead until Stage 9 (security-axis §2 supply-chain provenance). Established D7/D46 ceremony bumps stamps before the tag. | defer |
| B2 | Omission | audit-swarm-B (sequential) | Stage 3 use | `references/whats-next.md` phase-gate-0 gate cell contains `<parent>` and `<phase-0 commit>` placeholders; if pasted literally into a shell, `<parent>` is input redirection (fails or reads a local file) rather than the intended git diff. | fix |

Security-axis checks with no findings: secret audit on the staged diff clean
(`SECRET_AUDIT_CLEAN`), `EXCLUDES` and `ATTESTED_FILES` unchanged, no new
runtime dependency or MCP surface, no credentials in the decision table.
