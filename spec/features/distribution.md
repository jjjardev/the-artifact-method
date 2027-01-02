# Feature: distribution

- [distribution.package] The install payload contains every SKILL reference and no repo-only dev files.
  check: test tests/install_manifest_test.py
- [distribution.init] Init, check, full verify, and ship dry-run work end to end for python-cli and web.
  check: test tests/tam_e2e_test.py
- [distribution.docs] Live docs stay within the word caps and the README command list matches the CLI.
  check: test tests/tam_docs_test.py
