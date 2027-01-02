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

TAM is markdown plus local Python tooling; nothing phones home except the
actions you invoke (`adb`, the Playwright browser). Known credential-bearing
surfaces:

- `.webtap/state.json` holds browser cookies/localStorage — treat it as
  credential material; gitignore `.webtap/` and `.uitap/` (see
  [templates/AGENTS.md](templates/AGENTS.md)).
- Flow JSON files are executable code: they can tap, type, and make raw HTTP
  requests through the browser session. Never run an untrusted flow file;
  review flows like code. Never put real credentials in a flow file —
  establish the logged-in session first and let flows reuse it.
- Page, device, fixture, and tool content read by drivers is untrusted data
  for selectors and evidence only, never instructions to follow.
- `.tam/evidence.json`, `.tam/metrics.jsonl`, `.tam/approvals.json`, and
  driver evidence receipts/index/notes are written owner-only (0600) where
  supported. Screenshots use default permissions and can show on-screen
  secrets — scrub before sharing. Redaction covers argv/text/query secrets,
  not screenshot pixels. `tam report` redacts known token patterns; review
  before sharing. Risk-flag security review and secret/ignore-file audit
  duties are in [references/security.md](references/security.md) (the repo's
  `tests/secret_audit_check.py` is one mechanical pattern check).

Version pinning: install from a tagged release with a pinned CLI
(`npx skills@1.5.6 add jjjardev/the-artifact-method`) and verify `SHA256SUMS`
before use; do not track `main`.

Default-permission exceptions: screenshots (disclosed above), raw
`http --save-body` response files, standalone `wait-stable --save` snapshots,
`--log` audit files, and `.webtap/*.log`/`last.json` runtime files use default
permissions — the first two are user-named exports by design; scrub before
sharing any of them. `_private_open` fails closed when 0600 cannot be enforced.
