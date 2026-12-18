# Case study: CubbiFile, rebrand, hardening and public 1.0.0 release with TAM

CubbiFile is the successor to [Monofile](case-study-monofile.md), the first
separate-project public case study for The Artifact Method. Monofile was
archived on 2026-12-19 and its repository now points readers to CubbiFile.
CubbiFile keeps the same logo/icon/splash per owner direction but is a new
application identity (`com.jjjardev.cubbifile`, version line restarted at
`1.0.0+1`) so it installs beside the archived app.

> **Honesty note:** CubbiFile and TAM share an author (jjjardev), so this is
> a separate-*project* case study, not independent validation. The method
> still owes readers a case run and metered by someone else. Where metering
> is missing, it says so.

| | |
|---|---|
| Project | [CubbiFile](https://github.com/jjjardev/CubbiFile) — run single-file AI-generated apps offline on Android |
| Stack | Flutter/Android (minSdk 26), sandboxed WebView, Pyodide 314.0.8 (pinned, hash-verified), per-app SQLite |
| Contract | [`spec/spec.md`](https://github.com/jjjardev/CubbiFile/blob/v1.0.0/spec/spec.md) — FROZEN revision 28, 116 decisions (D1–D116), 15 acceptance criteria |
| Device | TECNO KL6, Android 14 |
| Release | GitHub `v1.0.0` (2026-12-19): universal APK (69.9 MB), arm64 APK (29.3 MB), AAB (58.8 MB), `SHA256SUMS.txt`; new CubbiFile release keystore |
| Evidence | [`docs/screenshots/`](https://github.com/jjjardev/CubbiFile/tree/v1.0.0/docs/screenshots), [`handoff-2026-12-18-cubbifile.md`](https://github.com/jjjardev/CubbiFile/blob/v1.0.0/handoff-2026-12-18-cubbifile.md), CI run [50355845523](https://github.com/jjjardev/CubbiFile/actions/runs/50355845523) |
| Predecessor | [Monofile](https://github.com/jjjardev/Monofile) (archived 2026-12-19), [original case study](case-study-monofile.md) |

## What changed from the Monofile run

- **Full-wipeout identity rebrand (D113).** `com.jjjardev.monofile` became
  `com.jjjardev.cubbifile`; storage roots, bridge namespace, manifest/export/
  backup/move markers and agent-key AAD became `cubbifile` only. Old app
  installs, libraries, keys and backups do not migrate. The old repository's
  history was left in place and later archived with a notice.
- **Brownfield defect loop (Stages 3/4/8).** Post-rebrand device testing
  reproduced a paste-intake crash inherited from the original build:
  `TextEditingController` was disposed while `showDialog`'s route was still
  animating out, triggering `_dependents.isEmpty` and a
  `LateInitializationError` cascade. `DialogOwner` now owns dialog
  controllers/notifiers until route removal; the same fix covers backup
  unlock/protect, tags, rename, duplicate, Convert, New, Improve,
  design-theme, custom-prompt and console-fix dialogs.
- **Audit hardening (D114).** Trust-scan false positives fixed (scan only
  the SQL argument); native intake made async with a bounded ordered queue,
  multi-file SEND_MULTIPLE and no launch-intent replay; quiesce ref-counted
  with Python transaction drain; mounted runners reload upgraded code only
  after the quiesce barrier lifts; move-replace journaled with rollback;
  rollback journals record snapshot metadata; move format v2 authenticates
  header `plainSize` and derives keys off the UI isolate; backup AAD binds
  `appName`/`createdAt`; upgrade dry-run logs a schema diff.
- **Legacy app transfer (D115).** Monofile exports carry old markers and the
  old bridge namespace. Intake now normalizes those files in memory before
  normal validation, so exported apps import with manifest, schema,
  permissions/network declarations, embedded saved data and working bridge
  calls. Old libraries, keys, backups and move bundles still do not migrate.
- **Owner-directed brand decision.** The Monofile logo/icon/splash art is
  kept unchanged as the CubbiFile logo rather than redrawing art. README
  screenshots were recaptured from the CubbiFile build and the old brand
  captures were archived.

## Device acceptance (Stage 7)

On the TECNO KL6 (Android 14) the rebuild was tested with `uitap.py` using
numbered screenshots and receipts (kept as the external evidence bundle;
three curated captures are committed in `docs/screenshots/`):

- HTML app install, run, SQLite write and persistence across reopen.
- Python app through Pyodide: host page, `Run --help`, bridge increments
  1 → 2, and 3 after reopen; hybrid apps also launched (Data Sovereign,
  Chronos, BTC Price, Isekai Index).
- Upgrade while the runner is mounted: schema v1 → v2 migration, dry-run
  summary, automatic reload with data preserved; rollback restored v1.0
  with data preserved.
- Encrypted backup: password prompt, wrong-password retry, correct unlock,
  install as copy, restored app data verified.
- Dialog fixes exercised across tags, rename, duplicate, Improve, backup
  password/unlock, design theme and custom-prompt dialogs; library tag
  filter, grid/list toggle, staged delete + Undo past the purge window.
- **Monofile → CubbiFile transfer:** 12 apps from the user's Monofile install
  were exported with data and shared into CubbiFile, including Hinigaran
  Daily Weather v1.0.4 (confirmed with declared host, restored snapshot and
  live refresh), smoltome, Focus Board, Isekai Index, Habits, Data Sovereign,
  Chronos, PHP to BTC, BTC Price, ASCII Art Paint, Anime Organizer and
  mypass Password Generator. All launched with saved data restored.
- `flutter analyze` clean; `flutter test` 166 passing; spec verifier PASS
  (status FROZEN, 2 OPEN decisions waived: D52/D68, D96/D116).

## Release and gates

- **Contract:** revision 28 is FROZEN. D116 records mechanical verifier
  normalization (D107 status token, D90–D93 numeric order, open-question
  format) plus Oracle freeze waivers for D96 and OQ-3 name clearance *for
  this v1.0.0 public GitHub sideload release only*. Google Play production
  still requires clearance, Play policy re-review, Data safety, closed
  testing and the D88 billing decision.
- **Signing:** a new CubbiFile release identity was generated outside the
  repository (`~/.cubbifile-signing/cubbifile-release.jks`, password files
  mode 600, backup beside the old Monofile backup); old Monofile signing
  material was untouched. Cert SHA-256:
  `3cd90a973e5e6a1bbecc2b0e2cb2bef5b9e8d22e298f6d40606d3eeda4ecc3cc`.
  Release artifacts build fail-closed without `android/key.properties`.
- **Release:** `v1.0.0` annotated tag pushed; release assets published with
  checksums; CI on main and the tag finished green (9m07s on the tag).
- **Repositories:** `jjjardev/CubbiFile` created public;
  `jjjardev/monofile-apps` renamed to `jjjardev/cubbifile-apps`;
  `jjjardev/Monofile` received an archived/superseded notice, description
  update and archive flag.

## Open loops (honest limits)

- AC-2 (20-tester beta, ≥80% first-try) has not run; no measured advantage
  over copy-paste is claimed.
- Move-file receive/apply, multi-file `SEND_MULTIPLE` intake, notification
  permission prompts and pinned-shortcut open intents were not device-tested.
- The test phone stays on the debug build so the transferred test library
  stays intact; the published release APK was signature-verified and
  checksummed but not side-installed over the debug identity.
- Python fresh-process cold start is about 9.5s first load (WASM compile
  dominates); the 256 MB worker cap remains watchdog-enforced (D86/OQ-4).
- No independent metered study has been run; TAM still owes that evidence.

## Evidence anchors

- Contract: [spec.md](https://github.com/jjjardev/CubbiFile/blob/v1.0.0/spec/spec.md),
  [decisions.md](https://github.com/jjjardev/CubbiFile/blob/v1.0.0/spec/decisions.md)
  (D113–D116), [open-questions.md](https://github.com/jjjardev/CubbiFile/blob/v1.0.0/spec/open-questions.md)
- Release: [CubbiFile v1.0.0](https://github.com/jjjardev/CubbiFile/releases/tag/v1.0.0)
- README: [CubbiFile](https://github.com/jjjardev/CubbiFile)
- Original run: [Monofile case study](case-study-monofile.md),
  [archived repository](https://github.com/jjjardev/Monofile)

*Case study written 2026-12-19 from the CubbiFile repository history,
device evidence bundle, and release records. Same author as TAM; not
independent validation.*
