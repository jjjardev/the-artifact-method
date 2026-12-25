# Security policy

## Reporting a vulnerability

Please report suspected vulnerabilities privately via
[GitHub Security Advisories](https://github.com/jjjardev/the-artifact-method/security/advisories/new)
instead of opening a public issue. Include the affected file/verb, a
minimal reproduction (redact any real secrets — use placeholder values),
and the impact you expect. Response is best-effort from a solo maintainer.

## Supported versions

Only the latest tagged release is supported with fixes; `main` is
best-effort. Pin installs to a tagged release (see README Install).

## Scope notes for reviewers

TAM is markdown plus local Python drivers; nothing phones home except the
actions you invoke (`adb`, the Playwright browser). The credential-bearing
surfaces are known and documented in the repo rather than newly
discovered:

- `.webtap/state.json` holds browser cookies/localStorage — treat it as
  credential material; gitignore `.webtap/` and `.uitap/`
  (see `assets/AGENTS.template.md`).
- Flow JSON files are executable code: they can tap, type, and make raw
  HTTP requests through the browser session. Never run an untrusted flow
  file; review flows like code. Never put real credentials in a flow file —
  establish the logged-in session first (interactive/headed login persisted
  as storage state) and let flows reuse it.
- Page and device content read by the drivers (labels, titles, dialogs,
  console output) is untrusted data: the skill instructs agents to use it
  only for selectors and evidence, never as instructions to follow.
- Evidence receipts (JSON), flow index/notes files are written owner-only
  (0600); screenshots use default permissions and can show on-screen
  secrets — scrub before sharing. Redaction covers argv/text/query
  secrets, not secrets visible in a screenshot. Sustained security work
  follows `references/security-axis.md`.

Version pinning: install from a tagged release with a pinned CLI
(`npx skills@1.5.6 add jjjardev/the-artifact-method`) and verify `SHA256SUMS`
before use; do not track `main`.

Default-permission exceptions (receipts/index/notes above are 0600; these
are not, and `_private_open` fails closed when 0600 cannot be enforced): screenshots
(disclosed above), flow `console-tail.txt` is now 0600 + re-redacted, but
raw `http --save-body` response files, standalone `wait-stable --save`
snapshots, `--log` audit files, and `.webtap/*.log`/`last.json` runtime
files use default permissions — the first two are user-named exports by
design; scrub before sharing any of them.
