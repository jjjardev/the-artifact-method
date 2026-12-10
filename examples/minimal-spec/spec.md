# Fixture — Normative Specification

| Artifact | Fixture |
|---|---|
| Date | 2026-12-07 |
| Status | FROZEN (revision 1) |
| Decisions | 2 (D1 to D2), 0 OPEN |
| Completeness at draft | 100% |
| Skill version | 0.6.13 |
| Author | fixture |

## 0. How to Read This Spec

Frozen means single source of truth. (D1)

## 1. Goals and Non-Goals

- G-1. Works fully offline. (D1)
- NG-1. No cloud sync in v1. (D2)

## 2. Data Model

Local store only. (D1)

## 3. Normative Behavior

3.1. The artifact MUST work offline. (D1)

## 4. Error-Handling Matrix

| Condition | Required behavior | Decision |
|---|---|---|
| No network | Keep working locally | (D1) |

## 5. Architecture

Single local store. (D1)

## 6. Locked Decisions Log

- D1 offline-first storage
- D2 one core workflow

## 7. Acceptance Criteria

- AC-1. Offline launch succeeds. (D1)

## 8. Performance Targets

- PT-1. Launch under 2s. (D2)

## 9. Design Conventions

- DC-1. Plain local UI. (D2)

## 10. Open Questions

None. (D1)
