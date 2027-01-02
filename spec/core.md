# Core

Goal: The Artifact Method (TAM) is a lean, spec-driven software factory
pipeline for shipping software with AI agents.

Users: a solo owner who wants evidence over paperwork and spends human
attention on judgment.

Non-goals: no hosted service, no new platforms in this release, no fabricated
validation or metered numbers.

Invariants:
- [core.evidence] A passing verify writes evidence with per-rule status, command, and duration.
  check: test tests/tam_verify_test.py
- [core.legacy] Legacy v0.x specs remain checkable through the legacy verifier delegation.
  check: test tests/tam_migrate_test.py
- [core.honesty] Unknown metrics stay not metered; open loops are never fabricated.
  check: test tests/tam_docs_test.py
