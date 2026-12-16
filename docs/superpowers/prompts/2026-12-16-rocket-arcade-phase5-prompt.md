# PHASE 5 PROMPT - Rocket Arcade Real Hardware Upgrade: Hardening, Full-Device Verification, Release Candidate & Final Gate 5

**You are the Lead Engineer & Technical Art Director finishing the approved Real Hardware Upgrade. This prompt covers PHASE 5 ONLY: hardening and release-candidate verification across all four stages after Phases 1-4 are complete. There are no new manifest entries to author in Phase 5 — all 94 manifest entries should already be implemented. Your job is to measure, harden, fix regressions/performance/quality issues without changing gameplay or approved art direction, produce a trustworthy final validator pass, gather full real-device evidence, prepare the release candidate/checklist, and obtain supervisor Gate 5 + human playtest sign-off.**

**Project directory:** `D:\Android development\rocket-game-for-android` - always work here even if your chat workspace points elsewhere (`C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity` is an old unrelated copy; do not edit it).
**Supervisor:** `gpt-6.3-astra` (Codex, high reasoning). Send compact gate packets through the environment delegate mechanism; never fabricate supervisor or human approvals. Only real Unity/device outputs, tests and measured evidence count.

---

## 0. Read these first (in order)

1. `docs\superpowers\prompts\2026-12-15-rocket-arcade-real-hardware-master-prompt.md` - governing master prompt, definition of done, guardrails.
2. Phase 1-4 prompts (`docs\superpowers\prompts\2026-12-16-rocket-arcade-phase1-prompt.md` .. `phase4-prompt.md`) and `docs\real-hardware\remaining-maps-plan.md` - prior phase scopes, pipeline, pitfalls, gate conventions.
3. `docs\real-hardware\phase0.5\report.md`, `gate0.5-packet.md`, `budget-sheet.md`, `art-bible.md`, `gate0-packet.md`, `pipeline-proposal.md` - Phase 0.5 performance/evidence conventions, amended thresholds, known devices/tools pitfalls.
4. `docs\real-hardware\manifest.draft.json` - should show **94/94 entries implemented, zero pending/legacy placeholders** after Phase 4 (verify; if not, stop and complete earlier phases first).
5. Latest phase reports/gate packets under `docs\real-hardware\phase1\`, `phase2\`, `phase3\`, `phase4\` (to know what changed, evidence artifacts, known limitations, budget amendments).
6. Code/tools to verify: `Assets/Game/Core/StageDefinition.cs`, `GameBootstrap.cs`, `StageLoader.cs`, `StageWorld.cs`, `StageArt.cs`, `HardCutCourse.cs`, `DesertHardwarePresenter.cs` and stage presenters, `FlightEffects.cs`, `ArcadeAudio.cs`, `ArcadeUI.cs`, `QualityManager.cs`, `Phase0FrameProbe.cs`, `SaveManager.cs`/`Rules/Campaign.cs`; `Assets/Game/Editor/ProjectSetup.cs`, `HardwareBuilder.cs`, stage content builders, `HardCutPreview.cs`; `Tools/RealHardware/` (`validate_hardware.py`, `analyze_soak.py`, generators, negative tests); `Tools/Unity-Project.ps1`, `Tools/Test-Syntax.ps1`, `Tools/Test-Campaign.ps1`.

---

## 1. Prerequisite check (do this first)

- Confirm expected starting state: all 94 manifest entries implemented across Phase 0.5 (30) + Phase 1 (27) + Phase 2 (6) + Phase 3 (27) + Phase 4 (4); `validate_hardware.py --gate 4` PASS, manifest `pending=[]`, zero `legacy_placeholder` entries; prior phases' gate reports/packets present; Stage01-04 configs have hardware rockets/launchers, environment overlays, audio/thumbnails; presenter apparatus handles targets/debris/landmarks/hazards/Cash Core; tests/syntax/EditMode/PlayMode/campaign green at Phase 4.
- Confirm supervisor/human status: Desert Gate 0.5 technical approval and any phase approvals; pending human visual/play sign-offs should be requested. If any earlier phase is incomplete or has unresolved blocking supervisor findings, stop and resolve those first (or tell the owner which prompt to run); do not rewrite approved assets or silently change budgets/scope.
- Preserve the dirty git tree/user work; do not reset or revert uncommitted texture/hardware changes; revert only build-only churn (`.utmp/...`, `Assets/AddressableAssetsData/Android/addressables_content_state.bin`) when appropriate.

---

## 2. Phase 5 goals / non-negotiable guardrails

1. **Zero gameplay changes**: no changes to flight physics, controls, steering/glide/thrust tuning, stage distances/launch transforms/hitbox sizes, obstacle order/clearances, moving-hazard paths/timings/warnings, pickup radius, save schema/progression/campaign rules, HUD flow/balance, prior fixes (true target-distance HUD, auto-return, hangar summary, RETRY, fixed/floating joystick, route guides). Only performance/diagnostics/evidence/release hardening may change gameplay if a fix is strictly non-gameplay; otherwise stop and ask owner.
2. **Zero unapproved placeholders / exemptions**: final manifest 94/94 implemented, no `legacy_placeholder`, no active legacy exemptions; hardware overlays remain collider-free with legacy colliders/routes/hazards/helpers preserved; warning telegraphs/route guides readable in Low quality.
3. **Real evidence only**: actual Unity/device captures, test logs, measured frame/memory/thermal/storage numbers. GPU timing unavailable on this device/renderer via FrameTiming — document method honestly. Never claim human playtest/audible/visual/feel signoff without the owner's real response.
4. **Preserve approved assets/licences/provenance**: original/license-cleared only; no new third-party assets/packages without explicit owner approval; reuse existing PBR sets; maintain `THIRD_PARTY_LICENSES.md`, provenance hashes, manifest bindings, source `.blend` records on D:.
5. **Reproducible clean generation**: generators/builders/config wiring/prefabs/thumbnails/Addressables must regenerate twice with no stale duplicates from a clean-ish flow; no hand-edited scenes as only copy. Preserve Addressables per-stage isolation/no cross-stage hardware asset dependencies.

---

## 3. Phase 5 work breakdown

### 3.1 Final validator mode & manifest closure
- Extend/harden `Tools/RealHardware/validate_hardware.py` with final `--gate 5` release mode (and keep `--gate 0.5..4` green):
  - requires all 94 entries implemented/verified with zero `legacy_placeholder`/pending/exemptions; recomputes scope from manifest not cached summary.
  - verifies final per-entry budgets for every stage entry (serialized material slot lines counted including duplicates; LOD counts/tri/material checks; mesh subasset GUID/fileID bindings; allowed materials; collider-free/prefab legacy-name checks; artifact hashes/dims/WAV formats/provenance FBX+LOD+blend+scripts; live stage config/overlay/presenter/target/debris/hardwareCore/audio/thumbnail/StageCatalog checks for all four stages; Addressables/wiring evidence where checkable).
  - runs all negative regression tests (from earlier phases + final-mode cases: e.g., stale pending/legacy placeholder, duplicate slot, budget violation, broken config/audio/thumbnail/overlay reference, wrong mesh binding/LOD count/nozzle anchor/target/title) and confirms they fail as expected; records final mode output in `docs/real-hardware/phase5/validation-report-final.txt` and negative test log.
  - Ensure provenance/manifest hashes reflect final repo state for all phase artifacts (if any files changed during hardening, regenerate phase provenance per its generator as appropriate; don't leave stale hashes).
- Verify manifest status (`phase5-hard-candidate-awaiting-gate5` or meaningful final status), phase scope summaries, budget amendments list, zero legacy exemptions, README/status docs current.

### 3.2 Quality-tier and performance validation on all four stages (real device)
Device: Redmi Note 8 Pro (`cmkr6px47pugmzlv`, 1080x2340, Android 16/API 36), adb `C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe`, package `com.RocketArcade.RocketArcade`. Build/install release-candidate development APK via `pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor 'C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe' -Action APK` (`Builds\Android\RocketGame-Development.apk`) over existing save; record exact APK bytes. Verify `Phase0FrameProbe` is `#if DEVELOPMENT_BUILD` dev-only and logs deduplicated frame/CPU p50/p90/p99 + `flight_start`/`flight_end`/context (extend probe only if needed for all-stage/perf logging; no gameplay changes/leaks).
- Per-stage real-device verification for **Desert Outpost, Arctic Harbor, Volcanic Canyon, Megapolis Atoll**:
  - **Quality tiers:** Low (30 fps cap), Auto (default 60 fps behavior), and 60 fps locked (and Medium/High if `QualityManager` exposes them; understand exact option semantics from `QualityManager.cs` and Settings UI — `QUALITY` cycles AUTO/LOW/MEDIUM/HIGH, `FPS` AUTO/30/60). Capture 1080x2340 evidence for each stage: hangar hardware vehicle(s), launch site/flight corridor landmarks/hazards, target approach + victory/destruction, Low-quality flight/approach, Maps/Shop screen with hardware thumbnail; note Megapolis device unlock caveat (owner must unlock/play or explicitly approve dev capture; never change save schema; if still locked, document interim Unity renders and mark device gap honestly).
  - **Frame timing thresholds:** use `budget-sheet.md` approved/amended thresholds: 60 fps mode target p90 ≤17.0 ms, p99 ≤33.3 ms, frames >33.3 ms <1% over ≥10 s sampled flight (report jank>17 ms separately; if p90 ~17.5 ms on this timer resolution, investigate cause and report honestly/seek threshold acceptance rather than hiding); 30 fps/Low mode p90 ≤34 ms, p99 ≤50 ms, frames >50 ms <1% over ≥10 s (two complete 5 s windows preferred), jank33 informational. Collect enough complete `context=flight, flightPct=100%` windows per stage/quality; record raw logs under `docs/real-hardware/phase5/`.
  - **Draw calls / visible triangles / texture memory:** master-prompt budgets draw calls ≤350/frame (hero goal ≤250), visible tris ≤450k on flight camera (Megapolis worst case; 3 sample points per stage), texture memory ≤350 MB. Measure with Unity Profiler/Frame Debugger or a dev-only `ProfilerRecorder` diagnostic logging draw calls/tris/memory per stage/context (do not change shipping gameplay; strip/disable in release if dev-only); record measurement method/limitations and fix real budget violations via optimization (instancing/static batching, LODs, material/texture cleanup, background complexity, particle counts) without changing art direction/readability/gameplay. Re-measure after fixes.
  - **Memory / APK / storage:** record per-stage flight PSS/RSS/Graphics (dumpsys meminfo), native heap if useful; APK size ≤220 MB base target (≤300 MB installed total); verify PBR surface library and stage Addressables bundles sizes/no duplicate blobs; if budgets exceeded, optimize and document.
- **20-flight soak + 10-minute thermal soak:**
  - 20-flight gameplay soak on device (mixed stages/flights, crashes/victories, retries, stage transitions): verify no OOM/crash/Unity exceptions, save/progress integrity, stable performance; log flights/outcomes and memory.
  - 10-minute thermal soak with **minute-by-minute sampling** (CPU/GPU/battery temps, thermal status, battery level, PSS) during continuous flights on at least the worst-case stage (Megapolis if unlocked, otherwise representative stage plus note), early 3-6 min vs late 7-10 min frame probe windows; thresholds: late p90 ≤1.10×early p90, no rolling window below 27 fps avg, no stage below 30 fps, thermal status stable/no throttling; compare to Phase 0.5 baseline; document devices/environment.
- **Stage-transition memory:** 20 transitions across stages (all four if Megapolis unlocked; otherwise Desert↔Arctic↔Volcanic plus documented gap), measuring cold/steady baseline, peak PSS, final return vs pre-transition baseline (threshold: peak increase ≤15% over steady flight, final return within 5%, no OOM/errors), using `dumpsys meminfo` sampling and logcat exception check.
- **Old-save compatibility / progression:**
  - Test/verify existing device save loads and upgrades without data loss after final build (save schema version unchanged; unlocked stages/records/cash/cosmetics/upgrades/settings preserved; temporary-progress fallback behavior intact). Add/extend automated save compatibility tests (old schema fixture load, round-trip, cross-version/newer-save fallback) if not already covered; do not wipe owner's device save or alter progression; if running automated tests changes save/cash, restore/record responsibly.
  - Verify full campaign/unlock rules unaffected (all four stages reachable/clearable in logic tests; Megapolis device lock is a baseline owner-state exception, not a code bug).
- **Generation / Addressables / repeatability:**
  - Re-run applicable generators/builders/config validation and `ProjectSetup.Validate`/Addressables dependency validation for all four stages; build/regenerate twice to confirm no stale duplicate assets, missing catalogs/thumbnails, broken references or cross-stage bundle leaks; confirm all prior fixes/UI/settings still work (target-distance HUD, auto-return, RETRY, joystick modes, guides, cosmetics independent toggles, shop/maps/missions).
  - Full test suite: `Tools\Test-Syntax.ps1`, EditMode (all existing + any Phase 5 regression tests), PlayMode 37/37+ (or current total), `Tools\Test-Campaign.ps1` 36/36+; inspect XML results and log any new test additions. Do not weaken existing tests to pass; fix issues.
- **Release candidate / signed-build checklist:**
  - Produce a real release-build checklist and perform what is possible without owner-only secrets: Unity version/packages/IL2CPP ARM64/API 36, `#if DEVELOPMENT_BUILD` diagnostics (`Phase0FrameProbe`, dev-only logs) excluded from release APK, signing configuration/keystore readiness (owner-provided keystore/passwords only via `request_secret`/file, never in chat or repo), versionCode/versionName, Android manifest permissions/offline requirement, Addressables bundled/local content (no runtime network dependency), obfuscation/Managed Stripping Level sanity if configured, ProGuard/IL2CPP build check, install test on device, final APK/AAB size. Do **not** invent signing secrets or claim a signed store build exists if keystore is unavailable — record exact owner actions pending.
  - Verify `THIRD_PARTY_LICENSES.md`, provenance/manifest, no unapproved third-party assets/trademarks/logos, texture provenance intact, source `.blend`/hashes up to date, no temporary probe/editor/debug files or generated junk accidentally shipped (keep intentional dev tools/evidence in repo docs; remove extraneous temp files if any).
  - Final docs: `docs/real-hardware/phase5/report.md` (full results, per-stage tables, budgets vs measurements, evidence paths, fixes, remaining risks/unverified items) and `gate5-packet.md` (supervisor review request + exact human sign-off questions), update README/DEVELOPMENT_STATUS/budget-sheet as needed, link validation clean.

---

## 4. Supervisor Gate 5 and human final sign-off

- Send `gpt-6.3-astra` a compact **Gate 5 packet** with: changed files, final manifest 94/94 + zero placeholders/exemptions and validator final-mode output + negative tests, complete test results, per-stage/per-quality frame/memory/draw-call/tris/texture metrics, 20-flight + 10-min soak/transition/old-save/repeat-generation/Addressables evidence, release checklist/signing status, device screenshots/paths, known limitations (e.g., Megapolis lock if still unresolved, GPU timing unavailable, any threshold exception) and explicit Approve/Revise/Stop. Fix findings and send a fresh review; never fabricate verdict.
- Request real **human owner playtest/sign-off on the final APK**: launch each map, inspect hardware hangar/flight/target approach/victory/destruction, check Low-quality readability, pickup sound/target readability, UI screenshots, and confirm no regressions. Do not claim final Gate 5/human sign-off until the supervisor approves AND the owner confirms real playtest approval. If owner unavailable, finish all technical evidence and hand back with exact pending human items.

---

## 5. Tools, commands, pitfalls

- Blender `D:\Tools\blender-4.5.9-windows-x64\blender.exe`; Unity `C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe`; adb `C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe`; device serial `cmkr6px47pugmzlv`; package `com.RocketArcade.RocketArcade`; APK `Builds\Android\RocketGame-Development.apk`.
- UI coords 1080x2340: Maps tab (420,2250), Hangar (135,2250), Missions (675,2250), Shop (945,2250), Set (990,200), Maps DEPLOY row1 (873,577) Desert, row2 (873,911) Arctic, row3 (873,1245) Volcanic, row4 (873,1578) Megapolis (locked until unlocked), hangar launch (540,1515); Low/Auto/60 fps settings via SET tabs (Quality cycles AUTO→LOW→MEDIUM→HIGH; FPS cycles AUTO→30→60; restore AUTO/desired state and verify via screenshot after tests).
- Frame probe logs `ROCKET_FRAME_PROBE`; deduplicate frame samples (`cpuN=frameN` ideally); report complete `context=flight, flightPct=100%` windows; exclude mixed part-flight windows from flight percentiles; cold-load transient windows reported separately from warm windows. Low quality = 30 fps locked cadence (33.3-33.4 ms frames; use >50 ms dropped-frame threshold <1%, p90≤34, p99≤50).
- Unity batch sometimes exits `0xC0000005` after writing logs; verify outputs. Tools/downloads stay on D:; no new packages; preserve all user/uncommitted files; don't touch `C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity`.
- Scope discipline: Phase 5 is verification/hardening/release-candidate work, not a license to change approved art, budgets, gameplay or silently defer blockers. Any real issue gets fixed and re-verified; any budget/threshold exception must be explicitly documented and approved by supervisor/owner. If prerequisites are not met, stop and report what earlier phase must be completed first.

---

## 6. Start now

1. Read section 0 docs; verify manifest 94/94 implemented/zero legacy, `--gate 4` PASS, tests/syntax baseline; inspect latest phase reports/gate packets and device/APK state.
2. Implement/extend final validator `--gate 5` + negative regressions; plan per-stage device verification matrix (quality tiers/probe/soak/transitions/old-save), run baseline measurements, optimize real performance issues (especially Megapolis), repeat soak/soak/soak/transition/old-save/repeat-generation/Addressables checks, build/install final APK, collect final screenshots/logs.
3. Write `docs/real-hardware/phase5/report.md` + `gate5-packet.md` with complete evidence; send supervisor Gate 5 review; fix findings and resubmit; request human owner real-device playtest/final sign-off.
4. Do not claim final Gate 5 until supervisor approval and real human sign-off are obtained; hand back with clear status, remaining risks and exact next actions if either is pending.

Begin by briefly confirming your understanding and the Phase 1-4 prerequisite state, then start Phase 5 hardening and final validation.
