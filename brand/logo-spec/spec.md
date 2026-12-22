# The Artifact Method Logo — Normative Specification

| Artifact | Vector logo for The Artifact Method (skill/repo branding) |
|---|---|
| Date | 2026-12-07 |
| Status | FROZEN (revision 8) |
| Decisions | 49 (D1 to D49), 4 OPEN |
| Completeness at draft | 100% |
| Skill version | 0.7.2 |
| Author | jjjardev |

## 0. How to Read This Spec

Written for the designer/agent that will produce and refine this logo, and for the Oracle reviewing it.

- Status FROZEN means this spec is the single source of truth. Implementation MUST conform or raise a spec query citing a decision number.
- Lines beginning `NOTE:` are Oracle review annotations. The Scribe enumerates every NOTE and revises; the human does not edit normative text directly.
- OPEN markers are unresolved. Do not integrate the artwork (README header, social preview, avatar) while OPEN items exist unless the Oracle records a waiver.
- MUST, SHOULD, and MAY follow RFC 2119.
- Revision 8 is debloat-round repo hygiene: this trio moved from `spec/` to `brand/logo-spec/` so it no longer squats on the Stage 0/1 output path (`./spec/` resume trap, verifier default dir), and the PNG exports remain repo deliverables but are excluded from the release zip. (D49) Revision 7 applies the measured production refinement: cropped viewBox, wider chevron pitch (64) at stroke 16, a notch in the right page edge the third chevron points into, smaller fold, true single-ink mono, alpha-preserved PNGs. (D48) Revision 6 is an Oracle-directed refinement of the frozen artwork: slimmer, sharper arrows (thinner strokes, mitered apexes, tighter chevron angle; spec lines slimmed to match). (D47) Revision 5 froze this spec: the Oracle approved polished Concept C as the final logo (D46), waiving D7/D8/D30/D31 at freeze. Revision 4 selected Concept C (black document silhouette, white triple-arrow row) and polished it (D43) (D45). Revision 3 superseded the revision-2 executions (rejected, D39) with the triple-arrow direction (D40) (D42) (D34) (D28); palette is decided black-and-white (D41, superseding D30) and personality bold/minimal (D44, superseding D31).

## 1. Goals and Non-Goals

### 1.1 Goals

- G-1. The mark MUST be recognisable as "a frozen spec accelerating through its gate" at favicon size. (D33) (D40)
- G-2. The artwork MUST reproduce cleanly from a single-colour print to a full-colour retina display with no raster assets. (D1) (D41)
- G-3. The lockup MUST say the full name "The Artifact Method" in words a solo developer can repeat after one viewing. (D6)
- G-4. The mark MUST feel dynamic — forward, accelerating energy — and MUST carry its meaning without a caption. (D29) (D32) (D40)

### 1.2 Non-Goals

- NG-1. The logo MUST NOT attempt to depict the whole pipeline (stages, swarms, drivers); one glyph, one idea. (D3)
- NG-2. The artwork MUST NOT depend on a proprietary or downloaded font for the mark itself. (D1)
- NG-3. This pass MUST NOT integrate the logo anywhere (README, social preview, listings) until the Oracle approves placement. (D8)
- NG-4. The mark MUST NOT look like stock clip-art or a generic AI-gradient startup logo. (D19) (D20) (D29)
- NG-5. This redesign MUST NOT rename the project; the name stays The Artifact Method. (D27)

## 2. Data Model

Candidate concepts (exploratory, one direction — triple-arrow in the file — three executions, retired at cleanup after selection (D43); files removed, history in §6 — (D37) (D40)):

| Asset | Canvas | Role |
|---|---|---|
| `assets/concepts/concept-a.svg` | 512×512 tile | Execution A: chevron rows inside the document (D40) (D42) |
| `assets/concepts/concept-b.svg` | 512×512, transparent | Execution B: breakout >>> across an outlined document (D40) (D42) |
| `assets/concepts/concept-c.svg` | 512×512, transparent | Execution C: black silhouette, arrow core (D40) (D42) (D43) |

Final assets (regenerated from the selected Concept C at freeze):

| Asset | Canvas | Role |
|---|---|---|
| `assets/logo-mark.svg` | 512×512, transparent | Primary mark: selected silhouette (D2) (D43) |
| `assets/logo.svg` | 1400×512 lockup | Horizontal lockup, no tagline (D15) (D16) |
| `assets/logo-mono.svg` | 512×512, transparent | Single-colour reproduction (= primary mark) (D2) (D23) |
| `assets/logo-reversed.svg` | 512×512, transparent | White silhouette for dark grounds (D18) (D23) |
| `assets/logo-lockup-reversed.svg` | 1400×512 lockup | Reversed lockup for dark grounds (D18) |
| `assets/favicon.svg` | 512×512 | Favicon copy of the primary mark (D2) |
| `assets/png/logo-mark-{512,256,128}.png`, `assets/png/logo-lockup-1400.png` | raster exports | PNG exports of the above (D21); repo deliverables, excluded from the release zip (D49) |

Colour tokens (black-and-white theme, superseding the navy/amber palette of D4/D30): ink `#000000`, paper `#FFFFFF`, fold grey `#8E9AAF`. (D41) Geometry lives on a 512-unit grid; any tile corner radius is 112 units. (D5) (D11)

## 3. Normative Behavior

3.1. The master mark MUST be hand-authored flat geometric SVG shapes (rect/path/polyline/text only) with no embedded raster, no external references, and no gradient fills. (D1) (D4) (D10)

3.2. The primary mark MUST be the selected execution: a black document silhouette with a visible grey folded corner, two white spec lines, and a white triple-arrow row (pitch 64, stroke 16, mitered) knocked out of the silhouette, the third chevron pointing into a notch cut in the right page edge — the arrow is the document's content/action, not a decoration beside it. (D40) (D42) (D43) (D45) (D48)

3.3. The geometry MUST use diagonal thrust / forward lean; a static centred arrangement does not conform. (D32) (D35)

3.4. The primary meaning MUST read as accelerated, frozen-spec-through-gate without any caption or explanation. (D33) (D40) (D9)

3.5. The artwork MUST use only black, white, and the fold grey in §2; no chromatic accent colour may appear (the one-accent discipline of D13 carried into monochrome). (D41) (D13)

3.6. The wordmark MUST set in bold uppercase system sans, horizontal lockup (icon left, text right), with strokes echoing the mark's arrow angles, and MUST NOT carry a tagline in the primary lockup. (D14) (D15) (D16) (D38)

3.7. The mono variant MUST be a true single-ink file: one black path with even-odd holes for fold, lines, and chevrons (no white or grey paint), legible on a white ground. (D2) (D23) (D41) (D48)

3.8. Clear space around the lockup MUST be at least one quarter of the mark width on every side; nothing may be placed inside the document except its spec lines and the triple-arrow. (D5)

3.9. Personality MUST be bold, minimal, and high-contrast in every variant (superseding D31). (D44) (D31)

3.10. The mark MUST contain no letters; letterforms appear only in the lockup wordmark. (D12)

## 4. Error-Handling Matrix

| Condition | Required behavior | Decision |
|---|---|---|
| Rendered below 32px | Mark must still read as its device; if the chevrons merge, thicken spacing before shipping | (D40) (D17) |
| Single-colour reproduction (print, fax, emboss) | The black-and-white artwork already is single-colour; use the mono/primary file as-is | (D41) |
| Dark background | Use a reversed variant (white document/ink arrows inverted as needed); never place ink-on-transparent directly on dark | (D18) (D23) |
| Wordmark font unavailable | Fall back through the system sans stack; the mark alone must still carry identity | (D6) (D22) |
| Concept reads as generic/clip-art at review | Reject that execution; the next candidate or a mashup replaces it — do not ship stock-feeling geometry | (D29) (D39) |
| Oracle redirects the direction again | Log a new decision and revise the artwork; do not edit these decisions in place | (D7) |

## 5. Architecture

Production sequence (each step gated by the spec, not by taste alone):

1. **Brief and decisions** — this spec trio (Stage 0/1 output). (D1)
2. **Direction** — triple-arrow inside the document, black and white, prominent. (D40) (D41) (D42)
3. **Candidate concepts** — A: triple-arrow rows inside a white document on a black tile; B: outlined document with a breakout >>> row; C: black silhouette with knocked-out lines and >>> row. (D25) (D37)
4. **Selection** — DONE: Oracle selected execution C (D43) and approved the polished artwork at freeze (D46). (D25) (D7)
5. **Final variants** — mark, lockup, mono, reversed, favicon, PNG exports from the selected geometry. (D2) (D21) (D23)
6. **Verification** — XML validity, size-legibility renders, contrast checks. (D1) (D24)
7. **Freeze + integration** — DONE: Oracle approval froze this spec (D46); README header integration applied, social/avatar placement approved. (D7) (D8) (D26)

## 6. Locked Decisions Log

- D1 Vector SVG master, no rasters — source: seed
- D2 Deliverables: tile mark, lockup, mono, favicon — source: seed
- D3 Concept direction: spec + gate — source: setup, round 0
- D4 Palette navy/amber (superseded by D41) — source: setup, round 0
- D5 512-grid geometry, rounded tile — source: setup, round 0
- D6 System-sans wordmark (tagline part superseded by D16) — source: setup, round 0
- D7 OPEN Final artwork approval by Oracle — source: review
- D8 OPEN Integration approval — source: review
- D9–D13 Metaphor/style/container/icon-only/one-accent defaults affirmed — Q1–Q4, Q6 round 1
- D14–D18 Bold sans / horizontal lockup / no tagline / tiny-size priority / light+dark — Q7–Q11 round 1
- D19–D24 Custom geometry, anti-generic-AI, SVG+PNG, system fonts, variants, colourblind-safe — Q13–Q18 round 1
- D25–D28 Three concepts, integration-after-approval, name unchanged, one more pass — Q19–Q22 round 1
- D29 Less generic, more dynamic, must carry meaning — volunteered, round 1
- D30 Palette direction (superseded by D41) — Q5 round 1
- D31 OPEN Personality (taste) — Q12 round 1
- D32–D38 Static thrust, frozen-spec meaning, gate-A signature (superseded as execution by D40), sharp inner geometry, accent discipline (superseded by D41), one-direction executions, shared-geometry wordmark — Q25–Q31 round 2
- D39 Revision-2 executions rejected by Oracle — source: review
- D40 Triple-arrow (>>>) inside the document is the primary device — source: review
- D41 Black-and-white palette supersedes D4/D30 — source: review
- D42 Arrow must be in the file, prominent not subtle — source: review
- D43 Concept C selected as primary execution — source: review
- D44 Personality bold/minimal/high-contrast (supersedes D31) — source: review
- D45 Polish C: visible fold, enlarged arrows, rebalanced spacing — source: setup, round 3
- D46 Final logo approved and frozen; freeze waiver for D7, D8, D30, D31 — source: review
- D47 Slimmer, sharper arrows (mitered, thinner); lines slimmed to match — source: review
- D48 Production refinement: cropped viewBox, pitch 64/stroke 16, edge notch, smaller fold, true mono, alpha PNGs — source: review rounds
- D49 Repo hygiene: trio moved `spec/` → `brand/logo-spec/`; PNGs stay in the repo, excluded from the release zip — source: review rounds

## 7. Acceptance Criteria

- AC-1. Given the selected mark at 32×32, when rendered, then the triple-arrow device remains distinguishable. (D17) (D40)
- AC-2. Given any delivered SVG, when parsed as XML, then it is well-formed and contains no `<image>` element and no external `href`. (D1)
- AC-3. Given the artwork in one colour on white, when printed, then document and arrows remain distinguishable by negative space alone. (D23) (D41)
- AC-4. Given the lockup, when rendered at 512px wide, then no text is clipped by the canvas edge. (D15)
- AC-5. Given the artwork on light and dark grounds (with the reversed variant on dark), when checked, then ink/paper contrast remains legible in both. (D18) (D24)
- AC-6. Given the selected mark at 512px, when shown to a first viewer without caption, then they can name the accelerationist triple-arrow and the document reading. (D29) (D40) (D42)
- AC-7. Given the three candidate concept executions (retired at cleanup after selection), when each existed it parsed and rendered as a valid standalone execution of the direction — verified at selection time. (D25) (D37) (D48)
- AC-8. Given the primary mark on white, when rendered, then the folded corner remains visible (fold grey against paper). (D41) (D45)
- AC-9. Given the reversed variant on black, when rendered, then document, lines, and arrows remain distinguishable. (D18) (D23)

## 8. Performance Targets

- PT-1. The primary mark file MUST be under 4 KB as authored. (D1)
- PT-2. The lockup file MUST be under 8 KB as authored. (D1)

## 9. Design Conventions

- DC-1. Flat fills only; no gradients, shadows, or outlines beyond the folded-corner tint. (D4) (D41)
- DC-2. Monochrome only: black, white, and fold grey; the arrow is the single action element. (D36) (D41)
- DC-3. Minimum sizes: mark 16px (favicon), lockup 120px wide on screen. (D17)
- DC-4. The wordmark never appears without the mark in the lockup. (D15)
- DC-5. Inner geometry thrusts rightward/diagonally; the arrow points the way the brand moves. (D32) (D35) (D42)
- DC-6. Wordmark strokes echo the mark's arrow angles. (D38)

## 10. Open Questions

- OQ-1 (D7): Does the Oracle approve the selected triple-arrow execution and wordmark lockup, or redirect again? — blocks FROZEN; waived by D46 at freeze
- OQ-2 (D8): Where does the mark get integrated first (README header, repo social preview, skills.sh avatar)? — blocks the integration step only; waived by D46 at freeze
- OQ-3 (D30): Palette direction at freeze (taste; superseded by D41) — waived by D46 at freeze
- OQ-4 (D31): Personality at freeze (taste; superseded by D44) — waived by D46 at freeze
