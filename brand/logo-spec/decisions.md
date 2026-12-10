# Decisions

Project: The Artifact Method — logo
Started: 2026-12-07
Skill version: 0.6.13
Completeness history: R1 55% → R2 59% → R3 76% → R4 74% → R5 100% → freeze 100% → D47 refinement 100% → D49 hygiene 100%
Status: FROZEN
Decisions: 49 total, 4 OPEN

- D1 [DECIDED] Master artwork is hand-authored vector SVG with no embedded raster images or outlined-font dependency for the mark — source: seed
- D2 [DECIDED] Deliverables are a primary tile mark, a horizontal wordmark lockup, a single-colour mono variant, and a favicon copy of the mark — source: seed
- D3 [DELEGATED] Concept is a frozen spec document carrying a gate checkmark on a deep-navy tile, because document-plus-check reads instantly at favicon size and encodes spec-plus-pass in one glyph — source: setup, round 0
- D4 [DELEGATED] Palette is flat deep navy #16233F, document white #FFFFFF, fold slate #CBD5E1, and check amber #F59E0B with no gradients, because flat fills survive every reproduction size and avoid the generic AI-gradient look — source: setup, round 0
- D5 [DELEGATED] Geometry is a 512-unit grid: rounded tile (radius 112), centred document with folded corner, three spec lines, and a round-capped check stroke, because a strict grid keeps every variant aligned — source: setup, round 0
- D6 [DELEGATED] Wordmark sets in a system sans stack, uppercase, with the tagline FREEZE THE SPEC · PROVE IT BY HAND in the lockup only, because system fonts render everywhere at zero cost — source: setup, round 0
- D7 [OPEN] Final palette and wordmark approval by the Oracle at review — source: review
- D8 [OPEN] Integration approval: README header, repository social preview, and skills.sh avatar use — source: review
- D9 [DELEGATED] Core metaphor stays document + gate check, redrawn better — affirmed expert default (a), Q1 round 1
- D10 [DELEGATED] Execution style is flat geometric shapes — affirmed expert default (a), Q2 round 1
- D11 [DELEGATED] Container is a rounded-square tile — affirmed expert default (a), Q3 round 1
- D12 [DELEGATED] Mark contains no letters; icon only — affirmed expert default (a), Q4 round 1
- D13 [DELEGATED] Exactly one accent colour — affirmed expert default (a), Q6 round 1
- D14 [DELEGATED] Wordmark is bold uppercase sans — affirmed expert default (a), Q7 round 1
- D15 [DELEGATED] Primary lockup is horizontal: icon left, text right — affirmed expert default (a), Q8 round 1
- D16 [DELEGATED] No tagline in the primary lockup — affirmed expert default (a), Q9 round 1
- D17 [DELEGATED] Legibility at tiny sizes (16–32px favicon/avatar) is the hardest constraint — affirmed expert default (a), Q10 round 1
- D18 [DELEGATED] Mark must work on light and dark backgrounds — affirmed expert default (a), Q11 round 1
- D19 [DELEGATED] Custom ownable geometry, no stock clip-art feel — affirmed expert default (a), Q13 round 1
- D20 [DELEGATED] Must not look like generic AI/startup gradient logos — affirmed expert default (a), Q14 round 1
- D21 [DELEGATED] Deliverables are SVG master plus PNG exports — affirmed expert default (a), Q15 round 1
- D22 [DELEGATED] System sans stack for the wordmark, nothing embedded — affirmed expert default (a), Q16 round 1
- D23 [DELEGATED] Variants required: colour, mono, and reversed-for-dark — affirmed expert default (a), Q17 round 1
- D24 [DELEGATED] Colourblind-safe accent pair, contrast-checked — affirmed expert default (a), Q18 round 1
- D25 [DELEGATED] Produce three distinct concepts for the Oracle to pick or mash up — affirmed expert default (a), Q19 round 1
- D26 [DELEGATED] Integrate into README header plus repo avatar/social preview after approval — affirmed expert default (a), Q20 round 1
- D27 [DELEGATED] Project name stays "The Artifact Method"; logo round only — affirmed expert default (a), Q21 round 1
- D28 [DELEGATED] One more design pass, then freeze the spec and rebuild — affirmed expert default (a), Q22 round 1
- D29 [DECIDED] The redesign must be less generic, more dynamic, and must carry meaning — anything stock-looking is rejected; source: volunteered, round 1
- D30 [OPEN] Palette direction unresolved (taste question, no default existed to affirm) — source: Q5, round 1
- D31 [OPEN] Personality unresolved (taste question, no default existed to affirm) — source: Q12, round 1
- D32 [DELEGATED] Dynamic means static implied motion (diagonal thrust, forward lean, unfolding energy) — affirmed expert default (a), Q25 round 2
- D33 [DELEGATED] Primary meaning is "spec frozen, gate passed", executed sharper — affirmed expert default (a), Q26 round 2
- D34 [DELEGATED] Signature device is gate geometry: an "A" built from gate posts plus a freeze bar — affirmed expert default (a), Q27 round 2
- D35 [DELEGATED] Inner geometry is sharp diagonal thrust inside the rounded tile — affirmed expert default (a), Q28 round 2
- D36 [DELEGATED] The single accent live only in the check/action stroke — affirmed expert default (a), Q29 round 2
- D37 [DELEGATED] Three concepts are executions of the one chosen direction, for Oracle pick or mashup — affirmed expert default (a), Q30 round 2
- D38 [DELEGATED] Wordmark shares geometry with the mark (strokes echo check/freeze-bar angles) — affirmed expert default (a), Q31 round 2
- D39 [DECIDED] Concept executions A/B/C (thrust document, gate-A, unfolding spec) rejected by the Oracle as not liked; v1/v2 candidate artwork is superseded, not deleted from history — source: review
- D40 [DECIDED] Primary device becomes the accelerationist triple-arrow (>>>) placed inside the document, prominent rather than subtle — source: review
- D41 [DECIDED] Palette is black and white (monochrome, fold grey permitted) superseding D4/D30; no chromatic accent — source: review
- D42 [DECIDED] The arrow must be in the file: chevrons live inside the document shape as its content/action, not beside or behind it — source: review
- D43 [DECIDED] Concept C (black document silhouette with white triple-arrow row) is selected as the primary execution direction — source: review
- D44 [DECIDED] Personality is bold, minimal, high-contrast (carried by the C selection; supersedes D31) — source: review
- D45 [DELEGATED] Polish the selected execution: fold in visible grey, enlarged arrow row, rebalanced spacing on a wider document, because v2-C's fold vanished on white and its bottom third was empty — source: setup, round 3
- D46 [DECIDED] Final logo approved and frozen: polished Concept C is the final logo; freeze waiver for D7, D8, D30, D31 — integration approved for README header, repo avatar/social preview — source: review
- D47 [DECIDED] Refinement: arrows slimmer and sharper (thinner strokes, mitered apexes, tighter chevron angle; spec lines slimmed to match), superseding the chunky round-capped execution — source: review
- D48 [DELEGATED] Production refinement: crop mark viewBox to the document, widen chevron pitch to 64 with stroke 16, notch the right page edge at the arrow row, shrink the fold, true single-ink mono via even-odd holes, alpha-preserved PNG exports — fresh-eyes audits measured the 32px collapse (AC-1 fail) and flattened PNGs; rationale: make the selected mark pass its own ACs at favicon size — source: review rounds, round 4 logo audit
- D49 [DELEGATED] Repo hygiene: logo spec trio moved `spec/` → `brand/logo-spec/` so this repo's own dogfood trio no longer squats on the Stage 0/1 output path agents write to (`./spec/` resume trap in SKILL modes, verifier default dir); PNG exports remain repo deliverables (D21) but are excluded from the release zip — source: review rounds, round 5 debloat audit
