> **Update (2026-12-19):** Monofile has been archived and rebranded as
> **CubbiFile** (new application identity `com.jjjardev.cubbifile`, same
> logo/icon/splash per owner direction; public release `v1.0.0` at
> https://github.com/jjjardev/CubbiFile). See the follow-up case study:
> [docs/case-study-cubbifile.md](case-study-cubbifile.md). This document
> remains the historical record of the original Monofile v1.0.0 run.

# Case study: Monofile, built end-to-end with TAM

Monofile is the first separate-project public case study for The Artifact
Method: a real Android product taken from a seed idea to a signed GitHub
release (`v1.0.0`, 2026-12-13) entirely through TAM stages, with the
spec trio, swarm findings, spike record, and verification ledger
preserved as artifacts in the project repository.

> **Honesty note:** Monofile and TAM share an author (jjjardev), so this
> is a separate-*project* case study, not independent validation. The
> method still owes readers a case run and metered by someone else.
> Where metering is missing below, it says so.

| | |
|---|---|
| Project | [Monofile](https://github.com/jjjardev/Monofile) — run single-file AI-generated apps offline on Android |
| Stack | Flutter/Android (minSdk 26), sandboxed WebView, Pyodide 314.0.8 (pinned, hash-verified), per-app SQLite |
| Contract | [`spec/spec.md`](https://github.com/jjjardev/Monofile/blob/cd05c0b/spec/spec.md) — FROZEN revision 9, 85 decisions (D1–D85), 15 acceptance criteria |
| Device | TECNO KL6, Android 14, System WebView 159 — the named spike/acceptance device |
| Release | GitHub `v1.0.0`: universal APK (60.0 MB) + AAB (50.9 MB), signed (cert SHA-256 `429af197…747473`), SHA-256 checksums published |
| Verification record | [`VERIFICATION.md`](https://github.com/jjjardev/Monofile/blob/cd05c0b/VERIFICATION.md) |

## Actual timeframe (from repository metafile)

Derived from git author metadata (`git log --format='%h %aI %s'` and
per-path first/last commit dates, +08:00). Commit timestamps only —
interview and hands-on device sessions between commits are real work
the metafile cannot show, and the overnight gap is idle time, not
effort. First commit → release-tag target spans **15h 39m** wall clock
across two evenings.

| When (+08:00) | Commit(s) | TAM stage / event |
|---|---|---|
| 2026-12-12 20:07 | `7d60e86` | Stage 2: HTML MVP slice lands with the frozen spec trio (elicitation/freeze immediately before, uncommitted) |
| 2026-12-12 20:17 | `6a58ec6` | Host fix: Gradle heap cap for the 8 GB host |
| 2026-12-12 20:48–20:56 | `807e3ac`, `58503f8` | Stage 3 triage: preamble sanitizer, header fix, sample repair |
| 2026-12-12 21:06 | `5df1263` | Amendment rev 4 (copy-for-AI) + fullscreen runner |
| 2026-12-12 21:47 | `2c0962f` | Stages 4/5 fixes integrated; **Python spike passes AC-14** (rev 5) |
| 2026-12-12 23:16 | `26f0a1d` | Hybrid runtime, Python UI helpers, notifications (still rev 5) |
| 2026-12-12 23:35 | `baeba67` | Stage 6: signing config, licenses/notices, CI workflow |
| 2026-12-13 00:46 | `f791b15` | Every prompt ends with a user-description slot |
| 2026-12-13 01:16 | `a214d34` | Stage 5 polish round |
| 2026-12-13 01:56–02:04 | `69a8fba`, `ccac350` | App icon from the author's SVG; border-path defect caught and fixed |
| 2026-12-13 09:47 | `242f82b` | Amendment rev 6: host fetch bridge (D82), hybrid race fix, Isekai port device-verified |
| 2026-12-13 09:56 | `a17c89d` | Isekai mobile-native UI v1.1.4 |
| 2026-12-13 10:13 | `7dfd06f` | Amendments rev 7–8: bundled sample (D83), Convert variant (D84) |
| 2026-12-13 10:47 | `1d68ccd` | Rev 9 gap closure (D85): runtime hash verification, policy review, AC-4/11/13 device-verified |
| 2026-12-13 10:54 | `cbccd3d` | README overhaul with device screenshots |
| 2026-12-13 11:27–11:46 | `53d1524`…`ea002e3` | Release cut; CI toolchain pins (SDK/JDK/YAML) until green |
| 2026-12-13 11:52 | — | GitHub Release `v1.0.0` published (`createdAt` 03:52Z; assets built from `53d1524`, tag later moved to `ea002e3`, workflow-only diff) |
| 2026-12-13 12:27 | `cd05c0b` | Post-release comment-only scrub (22nd commit) |

Per-artifact metafile (first → last commit touching the path) tells the
same story in miniature: `spec/spec.md` and `spec/decisions.md`
2026-12-12 20:07 → 2026-12-13 10:47 · `spec/spike-python.md` and
`spec/stage45-findings.md` created once, 2026-12-12 21:47 ·
`VERIFICATION.md` 2026-12-12 23:16 → 2026-12-13 10:47 ·
`PLAY_POLICY_REVIEW.md` created 2026-12-13 10:47 ·
`assets/samples/isekai_index.html` 2026-12-13 10:13 → 12:27.

## Why Monofile is a good TAM test

It exercises the parts of the method most likely to fail on paper:

- **A hard technical risk gated before commitment** — Python via
  Pyodide/WASM on a mid-range phone (cold-start spike, §Stage 8 below).
- **A security-sensitive sandbox** — user-supplied code runs locally;
  the contract has to pin per-app origins, bridge tokens, CSP, and a
  statement-allowlisted SQL surface before any of it is built.
- **A contract that had to change** — scope grew four times after
  freeze (Python CLI support, console copy-for-AI, host fetch bridge,
  bundled sample + file converter). Each change went through the
  amendment path (decision → diff → re-freeze) instead of silent drift.
- **Real device acceptance** — flows were proven on a physical phone
  with black-box drivers, which caught defects unit tests cannot see.

## Stage-by-stage: how Monofile was actually built

### Stage 0/1 — Elicitation and contract

The interview ran the full Scribe protocol: seed idea → forced-choice
rounds with a visible context-completeness meter (0% → 91% → 93%) →
draft → review round with `NOTE:` annotations (findings F1–F12 plus
salvaged themes, preserved in the project repo as
`spec/review-findings.md`) → freeze at revision 2.

Two contract decisions shaped everything after:

- **HTML-first MVP, Python gated fast-follow (D15/D16).** Python was
  not assumed; it had to pass a spike gate on the named device
  (steady-state <5s per PT-2) or defer.
- **Trademark waiver at the freeze gate (D68).** The name "Monofile"
  (D52/OQ-3) was unverified, so the freeze recorded an explicit waiver
  for closed testing while keeping the production-launch gate in force
  (§3.41). One OPEN item legitimately survived freeze — as a waiver,
  not an oversight.

The frozen contract (rev 2) fixed: format detection by content (D3),
one private SQLite database per app (D4), snapshot/dry-run/rollback
upgrades (D7/D27/D34), deny-by-default networking with per-app approved
hosts (D29), per-app WebView origin + unforgeable bridge token (D53),
strict CSP (D57), statement-allowlisted bridge SQL (D54), and the
15 acceptance criteria later used as the shipping ledger.

### Stage 2 — One-shot build

The HTML MVP slice (library, sandboxed runner, bridge, safe upgrades,
Builder prompts) landed as the first commit (`7d60e86`, 2026-12-12),
built from the frozen spec without pushing. The Monofile Builder
prompt kit shipped in the same slice: one copy-paste prompt per
variant, with the header/manifest/schema contract the generated files
must carry (D42–D51).

### Stage 3 — Hiccup triage (human hands-on)

First real-device use produced immediate, unglamorous defects, fixed
without scope growth: pasted AI preambles leaking into the page
(sanitizer), WebResourceResponse header bugs, a broken sample app, and
an 8 GB host OOMing on Gradle's default heap (capped at 1536m as a
recorded host constraint in `AGENTS.md`).

### Stage 4/5 — Audit and design swarms

Two read-only swarm rounds (findings preserved as
`spec/stage45-findings.md` and `spec/stage5-findings.md`) drove two
integrated fix rounds (`2c0962f`, `26f0a1d`) and a later UI/UX polish
pass (`a214d34`): persisted permissions, console redesign, CLI page
accessibility, one-line library rows, branded theme. Findings were
graded against gate coverage before auto-accept — the pattern that
later caught the hybrid-runtime race (below) came from this discipline.

### The Python spike (inside Stage 4/8, recorded at rev 5)

The gated fast-follow earned its gate. On the TECNO KL6: first-load
9.2–9.5s (reported separately per PT-2), warm steady-state run **0.2s**,
AC-14 CLI smoke passing end-to-end including bridge DB rows verified in
the app database (`spec/spike-python.md`, decision D81). Bring-up found
and fixed five harness-class defects on the way (shim exposure, CSP
worker sources, custom-scheme fetch rejection, WASM streaming MIME,
JsProxy cloning) — recorded as spike defects, not silently absorbed.
Pyodide 314.0.8 was pinned by SHA-256 in `assets/pyodide/` (MPL-2.0).

### Stage 6 — Package

Signed release configuration (keystore kept outside the repo, signing
properties gitignored), Apache-2.0 LICENSE, third-party notices, README,
and a CI workflow (analyze → test → AAB + split APKs). Stage 6 produced
a release *candidate*; per the Sequencing Law it was not public yet.

### Stages 6b/7 — Target bridge and device acceptance

The bundled Android driver (`scripts/uitap.py`) drove black-box
acceptance on the physical phone: ~55 numbered evidence screenshots
across the acceptance work (three curated into the Monofile README),
plus flows for HTML persistence, Python CLI/UI helpers, hybrid
JS↔Python calls, notifications, safe upgrade/rollback, and intake
queueing. The full ledger is `VERIFICATION.md` in the Monofile repo;
every row there passed with a receipt (analyzer output, test output,
screenshot, or database read-back), none on assertion.

### Stage 8 — Fix loops and amendments (the contract evolves, on record)

Five post-freeze amendments (rev 9 is the packaging-deviation + policy record, counted here as an amendment row), each decision + diff + re-freeze:

| Rev | Decision | Change | Why |
|---|---|---|---|
| 3 | D70–D77 | Stdlib Python CLI one-shot mode added | Real CLI tools (argparse/stdin/stdout) needed a contract, not a workaround |
| 4 | D78–D80 | Console copy-for-AI in two forms (full / context-light) | Debugging on-device needed a prompt+log hand-off to an external AI |
| 6 | D82 | Host-mediated `monofile.net.post/sleep` for Python | A real tool (the Isekai Indexer port) needed AniList; sockets stay banned, hosts stay allowlist-enforced |
| 7–8 | D83–D84 | Bundled first-use sample; Builder **Convert** variant | First-run experience and brownfield conversion became first-class flows |
| 9 | D85 | PT-4 deviation (AAB-bundled payload + runtime hash verification) + Play policy review written | Closed-testing packaging reality, recorded instead of quietly violated |

Defects the device gate caught that unit tests structurally cannot:

- **Concurrent `py.call` race** — startup stats/state calls clobbered
  shared worker globals ("undefined worlds"); fixed by serializing
  worker calls (generic hybrid-runtime fix, D82-era commit `242f82b`).
- **CSP blocked cover images** — AniList serves posters from a second
  host; approved hosts now feed `img-src` too, and the runner reloads
  after first-run approval.
- **Blank-page race on reopen** and **format-not-updated on upgrade** —
  both found by driving the real UI, both fixed generically.
- **CI toolchain drift** — GitHub runners failed with a cryptic version
  error; pinning JDK 17 + SDK components 36/36.1.0/NDK 28.2 to match
  the known-good local toolchain turned CI green on `main` and the
  `v1.0.0` tag.

A gap-closure pass then device-verified the previously partial criteria
(AC-4 FK migration refusal, AC-11 minHost block, AC-13 permission
re-ask, `ui.button/slider/chart` end-to-end) using throwaway test-copy
apps that were deleted afterward.

### Stage 9 — GitHub release (Play deliberately still gated)

`v1.0.0` shipped via `gh`: public repo (default branch `main`),
universal APK + AAB + `SHA256SUMS.txt` assets, release notes with the
signing fingerprint, repo topics, and CI green on both `main` and the
tag. Google Play closed testing remains the next gate, and production
launch remains gated on trademark clearance (OQ-3) — the spec's own
rules, kept.

## Gates and evidence (the receipts)

- **Contract gates:** `verify-spec-outputs.sh` PASS at every freeze
  (85 decisions, sections in order, 88 normative statements traced (the pre-fix verifier missed 2 indented §3.43/§3.44 lines; counted after the verifier fix));
  `spec-diff.py` amendment-citation checks before each re-freeze — with
  three record/meta decisions (D52 waived trademark gate, D69 attribution
  correction, D81 spike record) cited in the index/open-questions/spike
  records rather than normative sections, i.e. the
  `--allow-uncited` exceptions a full-scope spec-diff run flags by design.
- **Code gates:** `flutter analyze` zero issues and `flutter test`
  30/30 at release HEAD; CI runs the same two on every push.
- **Device gates:** numbered `uitap.py` screenshots per flow
  (library, grid, detail, dialogs, console), database read-backs
  proving persistence (e.g. CLI smoke rows, Isekai Index 1,018 worlds),
  and `apksigner` verification of the release signature.
- **Secret hygiene:** signing material lives outside the repo
  (gitignored `key.properties`, keystore in the author's signing
  folder, backed up separately); tracked-file scans clean.

## Outcomes and honest open loops

| Measure | Value |
|---|---|
| Spec | Rev 9, 85 decisions (D1–D85), 3 files + spike/finding records |
| Acceptance criteria | 13/15 fully verified (AC-2 beta and AC-8 device export receipt remain) |
| Commits | 22 total: 21 to the `v1.0.0` tag target (`ea002e3`), plus one post-release comment scrub — see Actual timeframe above |
| Release artifacts | Universal APK 60.0 MB, AAB 50.9 MB, both signed; Pyodide payload hash-verified at runtime |
| First-run experience | Bundled Isekai Indexer sample: install-through-intake, sync 1,018 anime, works fully offline after |

Still open, on the record in the project repo: the 20-tester beta
(AC-2, a human gate), formal PT-1/PT-5 timing receipts, Play Asset
Delivery (deferred by D85), Pro billing (staged post-traction), and
trademark clearance. Token/time metering per stage was only partially
captured — an honest "not metered" where the host exposes none, per
the method's own evidence rule.

## Lessons TAM users can steal

1. **Gate the scary technology, don't debate it.** The Python spike
   turned an argument ("Pyodide is too slow") into a 0.2s measurement
   and a shipped runtime.
2. **Amendments are normal; drift is the sin.** Four scope changes
   after freeze, each with a decision number, a diff, and a re-freeze —
   the spec stayed trustworthy because it was allowed to change on record.
3. **Device evidence finds what unit tests can't.** The hybrid race,
   CSP host split, and approval-reload bug were all invisible to the
   test suite and obvious on the phone.
4. **Brownfield ports are just new contracts.** Porting the standalone
   Isekai Indexer into Monofile (bridge storage, host fetch, hybrid UI)
   was treated as amendments (D82/D83/D84), not a rewrite in a corner,
   so both editions still share schema v12 and can upgrade in place.
5. **Write the policy review before you need it.** `PLAY_POLICY_REVIEW.md`
   in the Monofile repo maps the interpreter-exception analysis to the
   actual bridge surface — cheaper to write at packaging time than
   during a store review.

## Reading the artifacts

- Contract: [Monofile `spec/spec.md`](https://github.com/jjjardev/Monofile/blob/cd05c0b/spec/spec.md) ·
  [decisions](https://github.com/jjjardev/Monofile/blob/cd05c0b/spec/decisions.md) ·
  [open questions](https://github.com/jjjardev/Monofile/blob/cd05c0b/spec/open-questions.md)
- Spike record: [Monofile `spec/spike-python.md`](https://github.com/jjjardev/Monofile/blob/cd05c0b/spec/spike-python.md)
- Swarm findings: `spec/stage45-findings.md`, `spec/stage5-findings.md` in the Monofile repo
- Acceptance ledger: [Monofile `VERIFICATION.md`](https://github.com/jjjardev/Monofile/blob/cd05c0b/VERIFICATION.md)
- Policy review: [Monofile `PLAY_POLICY_REVIEW.md`](https://github.com/jjjardev/Monofile/blob/cd05c0b/PLAY_POLICY_REVIEW.md)
- Screenshots: `docs/screenshots/` in the Monofile repo (library, sample grid, Builder)
- Release: [Monofile v1.0.0](https://github.com/jjjardev/Monofile/releases/tag/v1.0.0)

## Appendix: file metafile (Monofile repository)

Every tracked file in the Monofile repo with its creation metafile:

Generated 2026-12-13 from Monofile HEAD (`cd05c0b`) git metafile: Created = author date of the first commit touching the path, Last touched = most recent commit touching it (+08:00), Size/Lines = current working tree. 176 tracked files.

| File | Created | Last touched | Size (bytes) | Lines |
|---|---|---|---:|---:|
| `.gitignore` | 2026-12-12 20:07 | 2026-12-12 20:07 | 747 | 51 |
| `.metadata` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1706 | 46 |
| `AGENTS.md` | 2026-12-12 20:07 | 2026-12-12 20:07 | 5454 | 98 |
| `README.md` | 2026-12-12 20:07 | 2026-12-13 10:54 | 7153 | 159 |
| `analysis_options.yaml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1420 | 29 |
| `android/.gitignore` | 2026-12-12 20:07 | 2026-12-12 20:07 | 253 | 15 |
| `android/app/build.gradle.kts` | 2026-12-12 20:07 | 2026-12-12 23:35 | 2269 | 70 |
| `android/app/src/debug/AndroidManifest.xml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 378 | 8 |
| `android/app/src/main/AndroidManifest.xml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 3768 | 74 |
| `android/app/src/main/kotlin/com/jjjardev/monofile/MainActivity.kt` | 2026-12-12 20:07 | 2026-12-12 23:16 | 6382 | 151 |
| `android/app/src/main/res/drawable-v21/launch_background.xml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 438 | 13 |
| `android/app/src/main/res/drawable/launch_background.xml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 434 | 13 |
| `android/app/src/main/res/mipmap-hdpi/ic_launcher.png` | 2026-12-12 20:07 | 2026-12-13 01:56 | 7337 | — |
| `android/app/src/main/res/mipmap-mdpi/ic_launcher.png` | 2026-12-12 20:07 | 2026-12-13 01:56 | 4203 | — |
| `android/app/src/main/res/mipmap-xhdpi/ic_launcher.png` | 2026-12-12 20:07 | 2026-12-13 01:56 | 9673 | — |
| `android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png` | 2026-12-12 20:07 | 2026-12-13 01:56 | 15986 | — |
| `android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png` | 2026-12-12 20:07 | 2026-12-13 01:56 | 21344 | — |
| `android/app/src/main/res/values-night/styles.xml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 995 | 19 |
| `android/app/src/main/res/values/styles.xml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 996 | 19 |
| `android/app/src/profile/AndroidManifest.xml` | 2026-12-12 20:07 | 2026-12-12 20:07 | 378 | 8 |
| `android/build.gradle.kts` | 2026-12-12 20:07 | 2026-12-12 20:07 | 537 | 25 |
| `android/build/reports/problems/problems-report.html` | 2026-12-12 20:07 | 2026-12-12 20:07 | 133746 | 664 |
| `android/gradle.properties` | 2026-12-12 20:07 | 2026-12-12 20:17 | 143 | 3 |
| `android/gradle/wrapper/gradle-wrapper.properties` | 2026-12-12 20:07 | 2026-12-12 20:07 | 201 | 6 |
| `android/settings.gradle.kts` | 2026-12-12 20:07 | 2026-12-12 20:07 | 772 | 27 |
| `ios/.gitignore` | 2026-12-12 20:07 | 2026-12-12 20:07 | 569 | 35 |
| `ios/Flutter/AppFrameworkInfo.plist` | 2026-12-12 20:07 | 2026-12-12 20:07 | 720 | 25 |
| `ios/Flutter/Debug.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 30 | 2 |
| `ios/Flutter/Release.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 30 | 2 |
| `ios/Runner.xcodeproj/project.pbxproj` | 2026-12-12 20:07 | 2026-12-12 20:07 | 24108 | 621 |
| `ios/Runner.xcodeproj/project.xcworkspace/contents.xcworkspacedata` | 2026-12-12 20:07 | 2026-12-12 20:07 | 135 | 8 |
| `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | 2026-12-12 20:07 | 2026-12-12 20:07 | 238 | 9 |
| `ios/Runner.xcodeproj/project.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings` | 2026-12-12 20:07 | 2026-12-12 20:07 | 226 | 9 |
| `ios/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme` | 2026-12-12 20:07 | 2026-12-12 20:07 | 3833 | 102 |
| `ios/Runner.xcworkspace/contents.xcworkspacedata` | 2026-12-12 20:07 | 2026-12-12 20:07 | 152 | 8 |
| `ios/Runner.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | 2026-12-12 20:07 | 2026-12-12 20:07 | 238 | 9 |
| `ios/Runner.xcworkspace/xcshareddata/WorkspaceSettings.xcsettings` | 2026-12-12 20:07 | 2026-12-12 20:07 | 226 | 9 |
| `ios/Runner/AppDelegate.swift` | 2026-12-12 20:07 | 2026-12-12 20:07 | 539 | 17 |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json` | 2026-12-12 20:07 | 2026-12-12 20:07 | 2519 | 123 |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-1024x1024@1x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 10932 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@1x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 295 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@2x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 406 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-20x20@3x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 450 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@1x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 282 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@2x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 462 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-29x29@3x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 704 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@1x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 406 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@2x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 586 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-40x40@3x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 862 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@2x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 862 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-60x60@3x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1674 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@1x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 762 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-76x76@2x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1226 | — |
| `ios/Runner/Assets.xcassets/AppIcon.appiconset/Icon-App-83.5x83.5@2x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1418 | — |
| `ios/Runner/Assets.xcassets/LaunchImage.imageset/Contents.json` | 2026-12-12 20:07 | 2026-12-12 20:07 | 391 | 24 |
| `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 68 | — |
| `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@2x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 68 | — |
| `ios/Runner/Assets.xcassets/LaunchImage.imageset/LaunchImage@3x.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 68 | — |
| `ios/Runner/Assets.xcassets/LaunchImage.imageset/README.md` | 2026-12-12 20:07 | 2026-12-12 20:07 | 336 | 5 |
| `ios/Runner/Base.lproj/LaunchScreen.storyboard` | 2026-12-12 20:07 | 2026-12-12 20:07 | 2377 | 38 |
| `ios/Runner/Base.lproj/Main.storyboard` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1605 | 27 |
| `ios/Runner/Info.plist` | 2026-12-12 20:07 | 2026-12-12 20:07 | 2214 | 71 |
| `ios/Runner/Runner-Bridging-Header.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 38 | 2 |
| `ios/Runner/SceneDelegate.swift` | 2026-12-12 20:07 | 2026-12-12 20:07 | 76 | 7 |
| `ios/RunnerTests/RunnerTests.swift` | 2026-12-12 20:07 | 2026-12-12 20:07 | 285 | 13 |
| `lib/export_block.dart` | 2026-12-12 20:07 | 2026-12-12 20:07 | 2581 | 72 |
| `lib/main.dart` | 2026-12-12 20:07 | 2026-12-13 01:16 | 5064 | 154 |
| `lib/models.dart` | 2026-12-12 20:07 | 2026-12-13 01:16 | 13814 | 390 |
| `lib/prompt_kit.dart` | 2026-12-12 20:07 | 2026-12-13 10:13 | 17311 | 362 |
| `lib/screens/library.dart` | 2026-12-12 20:07 | 2026-12-13 10:13 | 42210 | 1089 |
| `lib/screens/prompt_kit_screen.dart` | 2026-12-12 20:07 | 2026-12-13 10:13 | 11698 | 318 |
| `lib/screens/runner.dart` | 2026-12-12 20:07 | 2026-12-13 10:47 | 48236 | 1238 |
| `lib/storage.dart` | 2026-12-12 20:07 | 2026-12-12 23:16 | 11577 | 332 |
| `linux/.gitignore` | 2026-12-12 20:07 | 2026-12-12 20:07 | 18 | 2 |
| `linux/CMakeLists.txt` | 2026-12-12 20:07 | 2026-12-12 20:07 | 4756 | 129 |
| `linux/flutter/CMakeLists.txt` | 2026-12-12 20:07 | 2026-12-12 20:07 | 2815 | 89 |
| `linux/flutter/generated_plugin_registrant.cc` | 2026-12-12 20:07 | 2026-12-12 20:07 | 434 | 16 |
| `linux/flutter/generated_plugin_registrant.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 303 | 16 |
| `linux/flutter/generated_plugins.cmake` | 2026-12-12 20:07 | 2026-12-12 20:07 | 766 | 26 |
| `linux/runner/CMakeLists.txt` | 2026-12-12 20:07 | 2026-12-12 20:07 | 974 | 27 |
| `linux/runner/main.cc` | 2026-12-12 20:07 | 2026-12-12 20:07 | 180 | 7 |
| `linux/runner/my_application.cc` | 2026-12-12 20:07 | 2026-12-12 20:07 | 5455 | 149 |
| `linux/runner/my_application.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 451 | 22 |
| `macos/.gitignore` | 2026-12-12 20:07 | 2026-12-12 20:07 | 89 | 8 |
| `macos/Flutter/Flutter-Debug.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 48 | 2 |
| `macos/Flutter/Flutter-Release.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 48 | 2 |
| `macos/Flutter/GeneratedPluginRegistrant.swift` | 2026-12-12 20:07 | 2026-12-12 20:07 | 607 | 19 |
| `macos/Runner.xcodeproj/project.pbxproj` | 2026-12-12 20:07 | 2026-12-12 20:07 | 26362 | 706 |
| `macos/Runner.xcodeproj/project.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | 2026-12-12 20:07 | 2026-12-12 20:07 | 238 | 9 |
| `macos/Runner.xcodeproj/xcshareddata/xcschemes/Runner.xcscheme` | 2026-12-12 20:07 | 2026-12-12 20:07 | 3691 | 100 |
| `macos/Runner.xcworkspace/contents.xcworkspacedata` | 2026-12-12 20:07 | 2026-12-12 20:07 | 152 | 8 |
| `macos/Runner.xcworkspace/xcshareddata/IDEWorkspaceChecks.plist` | 2026-12-12 20:07 | 2026-12-12 20:07 | 238 | 9 |
| `macos/Runner/AppDelegate.swift` | 2026-12-12 20:07 | 2026-12-12 20:07 | 311 | 14 |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/Contents.json` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1291 | 69 |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_1024.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 102994 | — |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_128.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 5680 | — |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_16.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 520 | — |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_256.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 14142 | — |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_32.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1066 | — |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_512.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 36406 | — |
| `macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_64.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 2218 | — |
| `macos/Runner/Base.lproj/MainMenu.xib` | 2026-12-12 20:07 | 2026-12-12 20:07 | 23729 | 344 |
| `macos/Runner/Configs/AppInfo.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 605 | 15 |
| `macos/Runner/Configs/Debug.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 77 | 3 |
| `macos/Runner/Configs/Release.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 79 | 3 |
| `macos/Runner/Configs/Warnings.xcconfig` | 2026-12-12 20:07 | 2026-12-12 20:07 | 580 | 14 |
| `macos/Runner/DebugProfile.entitlements` | 2026-12-12 20:07 | 2026-12-12 20:07 | 348 | 13 |
| `macos/Runner/Info.plist` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1060 | 33 |
| `macos/Runner/MainFlutterWindow.swift` | 2026-12-12 20:07 | 2026-12-12 20:07 | 388 | 16 |
| `macos/Runner/Release.entitlements` | 2026-12-12 20:07 | 2026-12-12 20:07 | 240 | 9 |
| `macos/RunnerTests/RunnerTests.swift` | 2026-12-12 20:07 | 2026-12-12 20:07 | 290 | 13 |
| `pubspec.lock` | 2026-12-12 20:07 | 2026-12-13 01:56 | 22524 | 763 |
| `pubspec.yaml` | 2026-12-12 20:07 | 2026-12-13 10:13 | 4538 | 113 |
| `spec/decisions.md` | 2026-12-12 20:07 | 2026-12-13 10:47 | 18359 | 121 |
| `spec/idea.md` | 2026-12-12 20:07 | 2026-12-12 20:07 | 25838 | 287 |
| `spec/open-questions.md` | 2026-12-12 20:07 | 2026-12-12 20:07 | 272 | 4 |
| `spec/review-findings.md` | 2026-12-12 20:07 | 2026-12-12 20:07 | 4709 | 29 |
| `spec/spec.md` | 2026-12-12 20:07 | 2026-12-13 10:47 | 40956 | 323 |
| `test/monofile_test.dart` | 2026-12-12 20:07 | 2026-12-13 10:47 | 13826 | 326 |
| `web/favicon.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 917 | — |
| `web/icons/Icon-192.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 5292 | — |
| `web/icons/Icon-512.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 8252 | — |
| `web/icons/Icon-maskable-192.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 5594 | — |
| `web/icons/Icon-maskable-512.png` | 2026-12-12 20:07 | 2026-12-12 20:07 | 20998 | — |
| `web/index.html` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1521 | 47 |
| `web/manifest.json` | 2026-12-12 20:07 | 2026-12-12 20:07 | 912 | 36 |
| `windows/.gitignore` | 2026-12-12 20:07 | 2026-12-12 20:07 | 291 | 18 |
| `windows/CMakeLists.txt` | 2026-12-12 20:07 | 2026-12-12 20:07 | 4152 | 109 |
| `windows/flutter/CMakeLists.txt` | 2026-12-12 20:07 | 2026-12-12 20:07 | 3742 | 110 |
| `windows/flutter/generated_plugin_registrant.cc` | 2026-12-12 20:07 | 2026-12-12 20:17 | 726 | 21 |
| `windows/flutter/generated_plugin_registrant.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 302 | 16 |
| `windows/flutter/generated_plugins.cmake` | 2026-12-12 20:07 | 2026-12-12 20:17 | 816 | 28 |
| `windows/runner/CMakeLists.txt` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1796 | 41 |
| `windows/runner/Runner.rc` | 2026-12-12 20:07 | 2026-12-12 20:07 | 3031 | 122 |
| `windows/runner/flutter_window.cpp` | 2026-12-12 20:07 | 2026-12-12 20:07 | 2122 | 72 |
| `windows/runner/flutter_window.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 928 | 34 |
| `windows/runner/main.cpp` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1261 | 44 |
| `windows/runner/resource.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 432 | 17 |
| `windows/runner/resources/app_icon.ico` | 2026-12-12 20:07 | 2026-12-12 20:07 | 33772 | — |
| `windows/runner/runner.exe.manifest` | 2026-12-12 20:07 | 2026-12-12 20:07 | 602 | 15 |
| `windows/runner/utils.cpp` | 2026-12-12 20:07 | 2026-12-12 20:07 | 1797 | 66 |
| `windows/runner/utils.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 672 | 20 |
| `windows/runner/win32_window.cpp` | 2026-12-12 20:07 | 2026-12-12 20:07 | 8534 | 289 |
| `windows/runner/win32_window.h` | 2026-12-12 20:07 | 2026-12-12 20:07 | 3522 | 103 |
| `examples/anime-organizer.html` | 2026-12-12 20:56 | 2026-12-12 20:56 | 15891 | 461 |
| `assets/pyodide/SHA256SUMS.txt` | 2026-12-12 21:47 | 2026-12-12 21:47 | 411 | 6 |
| `assets/pyodide/pyodide-lock.json` | 2026-12-12 21:47 | 2026-12-12 21:47 | 119077 | 1 |
| `assets/pyodide/pyodide.asm.mjs` | 2026-12-12 21:47 | 2026-12-12 21:47 | 1250259 | 3 |
| `assets/pyodide/pyodide.asm.wasm` | 2026-12-12 21:47 | 2026-12-12 21:47 | 9597892 | — |
| `assets/pyodide/pyodide.mjs` | 2026-12-12 21:47 | 2026-12-12 21:47 | 17758 | 5 |
| `assets/pyodide/python_stdlib.zip` | 2026-12-12 21:47 | 2026-12-12 21:47 | 2545550 | — |
| `lib/python_host.dart` | 2026-12-12 21:47 | 2026-12-13 10:47 | 22972 | 515 |
| `spec/spike-python.md` | 2026-12-12 21:47 | 2026-12-12 21:47 | 1938 | 27 |
| `spec/stage45-findings.md` | 2026-12-12 21:47 | 2026-12-12 21:47 | 3974 | 29 |
| `VERIFICATION.md` | 2026-12-12 23:16 | 2026-12-13 10:47 | 5462 | 90 |
| `.github/workflows/build.yml` | 2026-12-12 23:35 | 2026-12-13 11:46 | 1198 | 42 |
| `CHANGELOG.md` | 2026-12-12 23:35 | 2026-12-13 11:27 | 1486 | 31 |
| `LICENSE` | 2026-12-12 23:35 | 2026-12-12 23:35 | 11358 | 203 |
| `THIRD_PARTY_NOTICES.md` | 2026-12-12 23:35 | 2026-12-13 10:13 | 1153 | 32 |
| `spec/stage5-findings.md` | 2026-12-13 01:16 | 2026-12-13 01:16 | 2711 | 25 |
| `android/app/src/main/res/drawable-hdpi/ic_launcher_foreground.png` | 2026-12-13 01:56 | 2026-12-13 02:04 | 12612 | — |
| `android/app/src/main/res/drawable-mdpi/ic_launcher_foreground.png` | 2026-12-13 01:56 | 2026-12-13 02:04 | 7447 | — |
| `android/app/src/main/res/drawable-xhdpi/ic_launcher_foreground.png` | 2026-12-13 01:56 | 2026-12-13 02:04 | 16504 | — |
| `android/app/src/main/res/drawable-xxhdpi/ic_launcher_foreground.png` | 2026-12-13 01:56 | 2026-12-13 02:04 | 26666 | — |
| `android/app/src/main/res/drawable-xxxhdpi/ic_launcher_foreground.png` | 2026-12-13 01:56 | 2026-12-13 02:04 | 39551 | — |
| `android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml` | 2026-12-13 01:56 | 2026-12-13 01:56 | 335 | 10 |
| `android/app/src/main/res/values/colors.xml` | 2026-12-13 01:56 | 2026-12-13 01:56 | 120 | 4 |
| `assets/icon.png` | 2026-12-13 01:56 | 2026-12-13 02:04 | 153533 | — |
| `assets/icon.svg` | 2026-12-13 01:56 | 2026-12-13 02:04 | 11860 | 9 |
| `assets/icon_foreground.png` | 2026-12-13 01:56 | 2026-12-13 02:04 | 127667 | — |
| `assets/samples/isekai_index.html` | 2026-12-13 10:13 | 2026-12-13 12:27 | 85898 | 1702 |
| `assets/samples/isekai_indexer.py` | 2026-12-13 10:13 | 2026-12-13 12:27 | 41348 | 1028 |
| `PLAY_POLICY_REVIEW.md` | 2026-12-13 10:47 | 2026-12-13 10:47 | 4008 | 78 |
| `docs/screenshots/builder.png` | 2026-12-13 10:54 | 2026-12-13 10:54 | 279356 | — |
| `docs/screenshots/isekai-grid.png` | 2026-12-13 10:54 | 2026-12-13 10:54 | 575042 | — |
| `docs/screenshots/library.png` | 2026-12-13 10:54 | 2026-12-13 10:54 | 128485 | — |

*Case study written 2026-12-13 from the Monofile repository's own
commits, spec revisions, and verification record. TAM is developed with
TAM (see the Evidence section of `README.md`); Monofile is the first
separate-project run documented here, not independent validation.*
