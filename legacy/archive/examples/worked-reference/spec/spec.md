# Offline Notes — Normative Specification

| Artifact | Single-page offline notes app (worked reference example) |
|---|---|
| Date | 2026-12-13 |
| Status | FROZEN (revision 1) |
| Decisions | 6 (D1 to D6), 0 OPEN |
| Completeness at draft | 100% |
| Skill version | 0.7.2 |
| Author | fixture |

## 0. How to Read This Spec

Frozen means single source of truth. Implementation MUST conform or raise a spec query citing a decision number. (D1)

## 1. Goals and Non-Goals

- G-1. A user can add, see, and delete short text notes with no network. (D1)
- NG-1. No accounts, sync, or sharing in v1. (D2)

## 2. Data Model

Notes are a JSON array of strings under the localStorage key `tam-notes`. (D3)

## 3. Normative Behavior

3.1. The artifact MUST work fully offline after first load. (D1)
3.2. The artifact MUST persist notes in localStorage across reloads. (D3)
3.3. The artifact MUST delete only the note whose delete control was activated. (D4)

## 4. Error-Handling Matrix

| Condition | Required behavior | Decision |
|---|---|---|
| Empty note text | Add nothing; keep the list unchanged | (D5) |
| Corrupt stored JSON | Start with an empty list; do not crash | (D6) |

## 5. Architecture

Single static page (`app/index.html`), no build step, no dependencies. (D1)

## 6. Locked Decisions Log

- D1 offline-first single page
- D2 no accounts or sync in v1
- D3 localStorage persistence
- D4 per-note delete
- D5 empty notes are ignored
- D6 corrupt storage falls back to empty

## 7. Acceptance Criteria

- AC-1. Given the app open, when a note is added, then the note text is visible in the list. (D1) (D4)
- AC-2. Given a saved note, when the page reloads, then the note is still visible. (D3)
- AC-3. Given a visible note, when its delete control is activated, then the note is gone. (D4)

## 8. Performance Targets

- PT-1. First paint under 2s on a local static server. (D1)

## 9. Design Conventions

- DC-1. Plain native controls with real text labels; no icon-only buttons. (D2)

## 10. Open Questions

None. (D1)
