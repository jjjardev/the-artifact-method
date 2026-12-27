# Lanes

One pipeline, four lanes. A lane sets what the contract is and how much
ceremony the entry needs; it never changes the stages or the laws. Record the
lane in `AGENTS.md`, the handoff, and any parallel partition table. A lane
change mid-project is a recorded decision, never a silent drift.

| Lane | When | Contract | Acceptance |
|---|---|---|---|
| Greenfield | No existing artifact | Full Stage 0/1 → frozen spec trio + ACs → pre-freeze abstract → cold spec review → freeze → build | New ACs |
| Brownfield-fix | Existing artifact, no new behavior | Reproduced findings + the existing test suite pinned + a compressed amendment; no fabricated interview | Regression + the repros |
| Brownfield-extension | Existing artifact + new behavior | Pin the baseline; the increment enters Stage 0/1 (compressed or full by stakes); freeze an amendment/module contract; then build | Baseline regression + new ACs |
| Legacy single-file | Existing spec in the old dated in-place form | Keep dated in-place amendment discipline; the trio layout scripts are N/A unless the spec migrates | As the project defines |

Scale ceremony to stakes: a copy tweak needs fix + target test; payroll or
money semantics earn the full lane.

**Visual-token amendment (brownfield-extension fast path).** Purely
presentational token changes (colors, spacing, type scale, contrast pairs)
still enter Stage 0/1 with the same pre-freeze abstract, cold review, and
freeze gate; the contract is compact: a token table, contrast pairs checked
against WCAG 2.1 AA (4.5:1 normal text, 3:1 large text or UI), and
failure-capable criteria bound to the token table (contrast ratio, token
usage, screenshot check) instead of one AC per pixel. Behavior and data rules
do not reopen. The lane stays brownfield-extension and the amendment cites the
decisions it supersedes with a `supersedes:` declaration.

**Visual-token auto-classification (D237/D251).** A change auto-classifies as
visual-token at Stage 3/0-1 entry when its diff lines touch only presentation
tokens or metrics (color, spacing, typography, radii, contrast) and no
behavior, data, or test-logic lines. Record the classification in `AGENTS.md`
or `HANDOFF.md`; uncertain classification promotes to Full and records the
promotion reason there too.

## Risk tiers: Standard (default) vs Full (D236/D251)

Standard is the default. Full applies to greenfield projects, auth, crypto or
secrets, migrations or data loss, native ABI work, untrusted parsers or media
corpora, a new platform, any security-axis trigger (`references/security-axis.md`),
or any uncertain visual-token classification. Promotion on new behavior,
schema, security surface, or unknown root cause is recorded with a reason in
`AGENTS.md` and `HANDOFF.md`.

| Gate / depth | Standard (default) | Full |
|---|---|---|
| Entry interview | Compressed by stakes | Full Scribe interview |
| Cold review | 1 cold pass + 1 verification/disposition loop (third only on recurrence/major; >3 recorded Oracle extension) | 1 cold pass + 1 verification/disposition loop (third only on recurrence/major; >3 recorded Oracle extension) |
| Audit lenses | 2 correctness lenses | 2 correctness + 2 security-axis attacker/auditor lenses when security triggers |
| Design lenses | 2 deconflicted lenses only when UI changed | 2 deconflicted lenses on any UI surface |
| Corpus scope | Affected subset during fix loops; full corpus once at Stage 7 or a named pre-release gate with receipt | Full corpus at Stage 7 |
| Final verification | Mechanical hygiene + 1 targeted lens | 5-lens spotlessness |

The evidence shape is identical for both tiers; only depth changes. A third
review pass runs when a blocker recurs or a major remains; beyond three passes
requires a recorded Oracle extension reason. Security triggers promote
Standard to Full; Full runs the attacker/auditor pair from
`references/security-axis.md`.

## Lane drift

If a fix grows new behavior, stop, reclassify as an extension, and amend the
contract before building. If a legacy spec migrates to the trio, that
migration is its own decision, not a side effect of a fix.

## Where the lane changes the steps

- **Entry:** greenfield and extension run the Scribe interview (full by
  stakes, compressed for a small increment); a fix runs
  audit/design → fix → target test.
- **Pre-freeze abstract** (chat only, no file): every lane shows one before
  freezing, shaped for the lane (artifact abstract, change abstract,
  increment abstract + baseline pin) and labelled non-normative.
- **Cold spec review:** one cold first pass before the freeze, then the disposition loop (D38),
  reviewing the draft spec, the amendment + pinned acceptance + repros, or
  the increment + baseline regression plan.
- **Handoff:** the lane is a field in `HANDOFF.md`; a reset without a written
  handoff loses the lane and the contract hash.
