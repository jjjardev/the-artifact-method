# Contributing

TAM vNext lives on `main`. Read `SKILL.md`, `AGENTS.md`, and the relevant
`references/` file first.

- Run the full sweep from the single source of truth:
  `python3 -c "import subprocess,sys; sys.path.insert(0,'maintainer'); import make_release as m; sys.exit(int(any(subprocess.run(c, cwd=m.ROOT).returncode for _, c in m.SWEEP)))"`
- Run `tam check` after spec/rule/delta changes. Legacy v0.x surfaces under
  `legacy/` are archived; check them with `tam check --legacy`.
- Keep live docs within the word caps checked by `tests/tam_docs_test.py` and
  install payload curated (`tests/install_manifest_test.py`).
- Never commit secrets or push without being asked; add a regression test for
  each fixed defect.
