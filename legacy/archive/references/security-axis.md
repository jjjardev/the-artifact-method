# Security axis (sustained practice, loaded on demand)

Loaded when a project's security stakes exceed the checklist: load before
Stage 4 (audit swarm) whenever the project touches credentials, files,
network/auth, untrusted content, release signing, or supply chain — or the
Oracle asks for it. These security-axis triggers are Full-tier triggers:
a Standard project hitting any of them promotes to Full with a recorded reason
in `AGENTS.md`/`HANDOFF.md`, and Full runs the attacker/auditor pair below.
Otherwise record a one-line waiver (Oracle override, `SKILL.md` Laws) in the
project notes; the §5 checklist in `The_Artifact_Method.md` remains the floor
for every project.

This file specifies the axis. Participant beta runs exercised it as a
dedicated audit lens (findings → decisions → waivers in the project's
`spec/security-notes.md`); the §13 honesty clause stays until independent
runs repeat it. Same-author threat modeling raises diligence; it is never an
independent audit.

## 1. Threat-model header (drafted at Stage 1, in spec.md)

- **Assets:** user data, credentials/session state, signing material,
  release artifacts, the spec/decision record itself.
- **Actors:** malicious flow file; prompt injection via page/device content
  (labels, titles, dialogs, console output); compromised dependency or
  action pin; curious local user reading evidence files.
- **Trust boundaries:** `.webtap/state.json` (credential material, `0600`),
  flow JSON (executable code — review like code, never run untrusted),
  evidence receipts/screenshots (scrub before sharing; receipts are
  owner-only `0600`, screenshots default perms and can show on-screen
  secrets), MCP/agent config changes (tool-surface changes, opt-in only).

## 2. Mapping: checklist item → axis question → evidence gate

| §5 checklist item | Adversarial question | Required evidence |
|---|---|---|
| Permission surface | What can the signed artifact do that the spec never asked for? | Manifest dump verified on the signed artifact |
| Backup/export | Can secrets be extracted by backup, export, or a second app? | `allowBackup`/extraction rules checked; export paths exercised |
| Exported components | Which entry points can another app (or page) invoke? | Exported-components inventory, each justified |
| Secret handling | Where can a secret leak: argv, receipts, screenshots, logs, CI output? | Redaction corpus (`tests/parity_corpus.py`) + token-absent-from-evidence assertion in the smoke fixture; gitignore audit |
| Storage boundaries | Whose data can the app read beyond its store? | Scoped-storage review; no broad permissions |
| Lockout behavior | What happens under repeated failed attempts? | Throttle/fail-closed test or recorded waiver |
| Untrusted content (TAM) | Can page/device text steer the agent? | Agents treat content as data for selectors/evidence only (AGENTS template, target bridge) |
| Flow-as-code (TAM) | Can a flow file exfiltrate or destroy? | Flow review discipline; credentials never in flow files (session-first login) |
| Supply chain (TAM) | What executes at install/release time? | Tag-pinned installs + `SHA256SUMS` verify; Dependabot on; actions SHA-pinned |

## 3. Protocol

1. **Two deconflicted lenses** in the Stage 4 swarm (SKILL.md brief rules):
   attacker (abuse cases, trust-boundary crossings) and auditor (checklist
   completeness, evidence quality). Partition explicitly; findings in
   gate-check-ready shape (`id | class | author | gate | evidence | decision`).
2. **Auto-accept only through an independent gate** (Gate Law): an executed
   abuse-case flow/test is a first-class receipt; class coverage alone is
   checked with `scripts/gate-check.py`. The finding's author is not a gate.
3. **Abuse-case flows** run in Stage 7 with placeholder/sandbox credentials
   only — never real secrets, never against production data.
4. **Cadence:** threat sketch at Stage 1 → axis round at Stage 4 → abuse
   flows at Stage 7 → regression test per fix at Stage 8 → settings check
   (branch protection, Dependabot, secret scanning) at Stage 9.
5. **Record:** append every finding, decision, and waiver to
   `spec/security-notes.md`; unresolved items become OPEN decisions in the
   decision log, not silent gaps.

## 4. Honest limits

- Skills.sh/Snyk flags W011 (page-content extraction), W012 (install
  provenance from an individual-owned repo), and W013 (optional MCP
  snippet) describe inherent agent capabilities, mitigated by instruction
  and pinning — not eliminated. No third party audits this skill.
- This axis does not make TAM suitable for security-critical work (§15 of
  the reference) until independent runs repeat it.
