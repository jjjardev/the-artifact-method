# Security

Security work is `careful` work and remains subject to adversarial review
after any tier downgrade. Record the review before release for changes with
`security`, `auth`, `money`, `migrations`, or `untrusted-input` risk flags:
`tam approve --security-review --by <reviewer>`, by someone other than the
builder.

## Review questions

- **Assets:** user data, credentials/session state, signing material, release
  artifacts, and the spec/evidence record itself.
- **Actors:** hostile page or device content, malicious flow files,
  compromised dependencies/actions, and a local user reading evidence files.
- **Boundaries:** inputs crossing from untrusted sources into commands, files,
  network, or release artifacts.

Check permission/export surfaces, secret leakage (argv, receipts, screenshots,
logs, CI), storage boundaries, lockout/failure behavior, untrusted content,
flow-as-code, and supply chain. In `careful` use two reviewers: one attacker
(abuse cases) and one auditor (checklist and evidence quality). Each finding is
disposed by the owner: fix, defer with reason, or accept the risk with a
recorded reason. A finding's author never validates their own fix alone.

## Handling untrusted content

- Flow JSON files are executable code: review them before running; never put
  credentials in them. Establish a logged-in session first and let flows reuse
  state. `.webtap/` is credential material and must be gitignored.
- Never commit secrets, keys, tokens, or signing material. Run secret scanning
  and an ignore-file audit before pushing or releasing; the TAM repository's
  `tests/secret_audit_check.py` is one mechanical pattern check, not a
  replacement for review. Keep evidence bundles outside the working tree and
  scrub screenshots before sharing.
- `.tam/evidence.json`, `.tam/metrics.jsonl`, `.tam/approvals.json`, and driver
  receipts/index/notes are written owner-only (0600) where supported;
  screenshots use default permissions and can show on-screen secrets. Redaction
  covers argv/text/query secrets, not screenshot pixels. `tam report` redacts
  known token patterns, but review before sharing.
- Pin dependencies and actions; the generated Flutter starter's CI uses a
  version-tagged Flutter action placeholder until pinned to a commit SHA.
- Tag-pinned installs plus checksum verification after download; never bypass
  installer audits. Release checksums detect corruption, not replacement.

## Scope

TAM does not replace a sustained independent security practice. This reference
is the checklist and review trigger for security-sensitive work, not a
security guarantee.
