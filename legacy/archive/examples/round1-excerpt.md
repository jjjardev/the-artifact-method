# Round 1 excerpt — what the first minutes look like

Illustrative excerpt, not a real project spec: it shows the shape and
phrasing of a first interview round so you can judge the time commitment
before starting one. The complete filled trio shape is in
[`minimal-spec/`](minimal-spec/).

## Seed (Oracle)

> SEED: a local-first expense tracker for freelancers that exports CSV for
> my accountant. No account, no sync — I keep losing receipts.

## Round 1 (first four of ~30 questions)

**Q1. Where does the data live?**
(a) local only on the device **[expert default]**
(b) local + cloud sync
(c) cloud only

**Q2. How are expenses captured?**
(a) manual entry + photo of receipt **[expert default]**
(b) photo only, OCR extracts everything
(c) import from bank CSV only

**Q3. Who reads the exported CSV?**
(a) the Oracle's accountant, monthly **[expert default]**
(b) the Oracle only
(c) tax software directly via API

**Q4. Naming and tone for the app?** *(pure preference — no default)*
(a) plain and utilitarian
(b) friendly and playful
(c) minimal and quiet

## Oracle answers

`1-default 2-default 3A 4a — receipts are usually crumpled, photos will be blurry`

## Scribe processing (shown after the round)

- Q1 → **DELEGATED** (a): local only — chosen option stands, rationale: seed says no account, no sync.
- Q2 → **DELEGATED** (a), with the blurry-photo note logged verbatim as a volunteered requirement (follow-up queued for Round 2: minimum readable photo quality).
- Q3 → **DECIDED** (a).
- Q4 → **DECIDED** (a): pure taste, no default existed to delegate.

`Context completeness: 38%` *(illustrative — computed from the fixed
concern-area weights in `references/question-taxonomy.md`)*

Decisions were appended to `spec/decisions.md` before this message was
sent; OPEN items (e.g. "minimum photo quality" until Round 2 answers it)
are listed in `spec/open-questions.md`, never silently resolved.

## At freeze (end of the loop, much later)

> Spec: `spec/spec.md` (FROZEN, revision 1) · Decisions:
> `spec/decisions.md` · Open questions: `spec/open-questions.md` (empty)
>
> Implementation MUST conform to this spec or raise a spec query citing a
> decision number. Structural check: `verify-spec-outputs.sh spec` → PASS.
>
> **Stop.** No implementation until you issue the Stage 2 brief.
