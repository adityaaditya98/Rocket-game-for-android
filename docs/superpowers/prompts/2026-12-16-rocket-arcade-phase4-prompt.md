# PHASE 4 PROMPT - Rocket Arcade Real Hardware Upgrade: Remaining Cash Core Variants & Shared Pickup Sound

**You are the Lead Engineer & Technical Art Director continuing the approved Real Hardware Upgrade. This prompt covers PHASE 4 ONLY: the final 4 manifest `phase == "4"` entries — three stage Cash Core variants (`pickup.cash_core.arctic_harbor`, `pickup.cash_core.volcanic_canyon`, `pickup.cash_core.megapolis_atoll`) and the shared pickup sound (`audio.ui_pickup`). After Phase 4, all 94 manifest entries are expected to be implemented with zero `legacy_placeholder` entries; do NOT claim final Gate 5 completion — Phase 5 hardening/20-flight soak/signed release checklist/final human sign-off comes next unless separately instructed.**

**Project directory:** `D:\Android development\rocket-game-for-android` - always work here even if your chat workspace points elsewhere (`C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity` is an old unrelated copy; do not edit it).
**Supervisor:** `gpt-6.3-astra` (Codex, high reasoning). Send compact gate packets through the environment delegate mechanism; never fabricate supervisor or human approvals. Only real Unity/device outputs, tests and measured evidence count.

---

## 0. Read these first (in order)

1. `docs\superpowers\prompts\2026-12-15-rocket-arcade-real-hardware-master-prompt.md` - governing master prompt/guardrails.
2. `docs\superpowers\prompts\2026-12-16-rocket-arcade-phase1-prompt.md`, `...phase2-prompt.md`, `...phase3-prompt.md` - prior phase scopes/pipeline context.
3. `docs\real-hardware\remaining-maps-plan.md` - full rollout plan (section 2 pipeline, Gate E/shared, verification, pitfalls).
4. `docs\real-hardware\phase0.5\report.md`, `gate0.5-packet.md`, `docs\real-hardware\art-bible.md`, `budget-sheet.md`, `gate0-packet.md`, `pipeline-proposal.md`.
5. `docs\real-hardware\manifest.draft.json` - all entries with `phase == "4"` (exactly **4**):
   - `pickup.cash_core.arctic_harbor`
   - `pickup.cash_core.volcanic_canyon`
   - `pickup.cash_core.megapolis_atoll`
   - `audio.ui_pickup`
   Read exact per-entry budgets/dimensions: Cash Core entries are pickup class with `lods: 2`, `lod0_tris <= 8000`, `lod1_tris <= 1500`, `materials_max: 3`, `primary_texture_px: 1024`, no/low shadows (verify exact `shadow_lod_max`); dimensions ~4x4x4 m collectible incl. ring, preserve pickup radius/position. `audio.ui_pickup` is fx_audio shared: lods 1, 0 tris/materials, ≤512 texture/audio budget, original/license-cleared.
6. Code: `Assets/Game/Core/StageArt.cs`, `HardCutCourse.cs` (`Routes` creates `Bonus Cash Core` at risk route midpoint; risk arrays: Arctic key point (5,43,1458) scale 2.9; Volcanic (0,24,2060) scale 2.7; Megapolis (0,90,4420) scale 3.3 — verify from generated stage prefabs/colliders), `StageWorld.cs` (`CashCore`, `CoreCollected`, `ResetCourse`, `CollectCore` radius formula `2 * CashCore.localScale.x + .72f`), `GameBootstrap.cs` (core HUD/reward/core flag, `BuildVisuals`, `HandleImpact`), `DesertHardwarePresenter.cs` (Desert Cash Core sync/rotation precedent), `StageHardwarePresenter`/stage presenters from Phase 2/3, `StageDefinition.cs`, `ArcadeAudio.cs`, `ArcadeUI.cs`, `QualityManager.cs`; `Assets/Game/Editor/HardwareBuilder.cs`, `Phase05ContentBuilder.cs`; `Tools/RealHardware/` (Blender scripts incl. Desert `build_cash_core()` in `build_desert_vehicles.py`, `build_phase05_artifacts.py`, `build_phase05_audio.py`, `build_phase05_fx_textures.py`, `validate_hardware.py`, `analyze_soak.py`).

---

## 1. Prerequisite check (do this first)

Phase 4 assumes **Phase 1, Phase 2 and Phase 3 are complete**:
- Expected starting state: Phase 0.5 30 + Phase 1 27 + Phase 2 6 + Phase 3 27 = **90 of 94** manifest entries implemented; remaining legacy = **4** (the three Cash Core entries + `audio.ui_pickup`); `validate_hardware.py --gate 3` PASS; syntax/EditMode/PlayMode/campaign green; Stage02/03/04 configs have `RocketModels`, `LauncherModels`, `EnvironmentHardware` overlays with presenters for target/debris/beacons+landmarks/environment/moving hazards, audio ambience, thumbnails; legacy Cash Core renderers are still visible and whitelisted by the Phase 3 presenter until this phase replaces them.
- If earlier phases are incomplete, stop and tell the owner to finish them first; do not overwrite approved work. Preserve dirty git tree; never reset/revert user work.

---

## 2. Phase 4 scope (4 manifest entries + integration/polish required to close the manifest)

### 2.1 Three Cash Core hardware variants
Author original Blender Cash Core variants matching the Desert precedent (see `build_cash_core()` in `Tools/RealHardware/blender/build_desert_vehicles.py`: machined core body, glowing chamber, gold/dark caps, 6 ribs/clamps/emitters, 12-segment orbit ring, 3 pairs of antenna fins/tips) with stage-specific palettes/silhouette details:
- **`pickup.cash_core.arctic_harbor`** — arctic hazard palette: frosted silver/gunmetal core body, ice-blue/cyan-white glowing chamber/ring, cool accents (e.g., pale ivory/gold clamps or ice crystal-like fins), readable against blue sea/ice at gameplay distance.
- **`pickup.cash_core.volcanic_canyon`** — volcanic palette: charcoal/basalt-dark core with copper/gold clamps, ember-orange/amber glowing chamber/ring/vents, heat-discolored fins, readable against lava/dark basalt.
- **`pickup.cash_core.megapolis_atoll`** — megapolis palette: graphite/teal/dark chromed core with warm gold/gunmetal ring/antenna details and cyan/gold utility glow, readable against dusk skyline.
- Keep the collectible recognizable as the same Cash Core family across stages (ring/orbit + glowing chamber + antenna fins); each variant may tweak geometry details (e.g., arctic frost ribs/fins, volcanic vent slats/armor collar, megapolis sleek segmented rings) while keeping overall collectible bounds ~4×4×4 m incl. ring (scale to legacy glow bounds in overlay as Desert did).
- **Budgets:** 2 LODs (LOD0/LOD1), LOD0 tris ≤8000, LOD1 tris ≤1500, material slots ≤3 per prefab (e.g., Core_Dark, Core_Gold, Emit_<StageAccent>; reuse existing Desert materials/emissives if appropriate or create stage-local material assets; ensure validator allowed-material map includes them and `Emit` intensity reads colored not clipped white under bloom), primary texture ≤1024 (reuse existing `Resources/Surfaces` PBR families / flat/emissive URP Lit), no shadows or per manifest `shadow_lod_max` (set LOD renderers shadow casting Off for pickup), no colliders, no legacy `Generated_`/`UV Box` names, no built-in Unity primitives. 3 LOD? No — manifest pickup = **2 LODs**; validator target LOD count must be exactly 2.
- **FBX/wrapper:** non-rocket FBX → prefab wrapper `localRotation = Euler(-90,0,0)` as Desert Cash Core; root name/wrapper convention like Desert (`Prefabs/World/CashCore.prefab` under each stage content root, e.g., `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/Prefabs/World/CashCore.prefab`); save `.blend` sources under `D:\RocketHardware\source\{Arctic,Volcanic,Megapolis}\CashCore.blend` with SHA-256 in provenance. Use generalized `build_lods.py`/`collect_stats.py` or extend for stage pickup budgets.
- **Package paths:** `Models/Props/CashCore.fbx` + `Models/LODs/CashCore_LOD1.fbx` (or stage equivalents), materials under stage `Materials/`, wrapper prefab under stage `Prefabs/World/CashCore.prefab`. Keep `UV Box`/legacy rules satisfied.

### 2.2 Shared pickup sound (`audio.ui_pickup`)
- Author an original procedural pickup/chime clip (e.g., 0.45-0.8 s synth; 22.05 kHz 16-bit mono WAV using deterministic Python synth like `Tools/RealHardware/build_phase05_audio.py`; bright two-note/chime or shimmer with clean decay, normalized, no clipping; no third-party samples). Save to a shared authored location (e.g., `Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav`, with importer PCM/DecompressOnLoad/preload like Desert audio) and generate/import via Phase4 content builder.
- Wire the clip so **every stage's Cash Core pickup** plays it once when `StageWorld.CollectCore` succeeds:
  - Prefer adding an explicit optional `AudioClip PickupClip` field to `StageDefinition` and assigning the same shared WAV reference in all four stage configs (Stage01-04), or an equivalent shared authored source with validator live GUID checks across all 4 configs. Existing `ArcadeAudio` has `LaunchServo()`/sounds source; add `Pickup()` playing the pickup clip at `effectVolume` with safe null/fallback. `GameBootstrap` or `StageWorld` should trigger once per pickup: e.g., subscribe to a `StageWorld.CoreCollectedEvent` in GameBootstrap/Audio or detect the `CoreCollected` false→true transition, call `audio.Pickup()`, and reset per `Launch`/`ResetCourse`; ensure no double-play across frames/retries and no change to pickup radius/timing/settlement/HUD.
  - Preserve `CoreCollected` save/reward behavior; `audio.ui_pickup` must work for all four stages (Desert + 3 new). Keep fallback safe if clip missing (other callers/tests).
  - Tests verify clip asset imported/valid (duration, rate) and all four stage configs reference the shared pickup clip GUID; EditMode/PlayMode cannot verify audible sound—state clearly in gate packet that audible verification requires human playtest, only asset-load/wiring/no-exception automated evidence.
- Provenance/validator artifact record with WAV hash, duration/rate/format, source script hash; keep prior audio artifacts valid.

### 2.3 Integrate Cash Core variants into overlays/presenters and retire legacy core visuals
- Extend Phase 2/3 `StageHardwarePresenter` (or generalized presenter) with a `hardwareCore` reference and Desert-equivalent behavior for Stage02/03/04:
  - In `Apply()` hide legacy Cash Core renderers (`world.CashCore` hierarchy: `Orange diamond`, `Gold core ring`, `Gold core ring` children / any legacy glow under `world.CashCore`) now that hardware Cash Core exists; leave all colliders/routes/hazards/helpers unchanged.
  - In `LateUpdate`, sync `hardwareCore.SetActive(world.CashCore.gameObject.activeSelf)` and rotate hardware core `28f * Time.deltaTime` around world Y when active (same as Desert presenter). Do not alter `world.CashCore` transform/scale or `StageWorld.CollectCore` radius; no gameplay change.
  - Hardware Cash Core child placement: extend the stage HardwareBuilder Phase4 entry point to instantiate each stage's CashCore prefab into the existing Stage02/03/04 overlay prefab at the legacy `Bonus Cash Core` bounds center, scaled (like Desert `FIT CashCore`) to cover the legacy reward glow bounds (read legacy `FindDeep(legacy.transform, "Bonus Cash Core")` renderer bounds; for Arctic legacy scale 2.9, Volcanic 2.7, Megapolis 3.3 etc; check exact values in generated prefab), name it `CashCore`, wire presenter `hardwareCore` reference. Keep overlay deterministic/collider-free; preserve all existing children/presenter fields from Phases 2/3 and Desert overlay untouched.
  - Ensure Stage01/Desert still uses its existing CashCore hardware/presenter behavior and tests green. Update overlay prefab GUID/hash/provenance and validator checks for phase4.
- Optional minimal polish within manifest scope: ensure UI/map/shop assets remain wired (upgrade/shop icons and all 4 map thumbnails already implemented in Phase 0.5/3); if any stage's Cash Core visual doesn't read well in Low quality/final approach, improve emissive/base contrast, not gameplay. Do not add new unmanifested placeholders or rebuild unrelated UI.

---

## 3. Contracts that must not regress

- No changes to flight physics/controls/glide/thrust/tuning, stage layouts, hitboxes, hazard paths/timings/warnings, `world.CashCore` position/scale or pickup formula (`2 * CashCore.localScale.x + .72f`), save schema/progression/HUD/prior fixes, or Desert/Phase1/2/3 assets/config wiring (except additive `PickupClip`/presenter fields required for Phase4 and regenerated overlay children).
- Overlay/prefabs collider-free; legacy colliders/route guides/helpers untouched; hardware Cash Core visuals fit legacy glow bounds and center on `world.CashCore.position`; 2 LODs, ≤3 material slots, tri budgets, no legacy names/primitives; no new third-party assets/samples or Unity packages without owner approval; tools/downloads on D:; preserve dirty git tree/no destructive resets.
- Preserve existing PBR textures, all prior provenance/validator checks/negative regressions, and existing tests; no fake evidence.

---

## 4. Manifest, provenance, validator, tests

- Extend manifest generator (`build_phase05_artifacts.py` generalized or new `build_phase4_artifacts.py`):
  - set the 3 Cash Core entries + `audio.ui_pickup` to `implemented_phase4` with hardwareBindings for CashCore prefabs (prefab path/GUID, meshSubassets fileIDs/FBX GUIDs, materials, lodLevels=2) and artifact record for audio (`ui_pickup.wav` hash/duration/format); record any budget amendments if needed (prefer staying within pickup budgets ≤3 slots/≤8000/1500 tris).
  - provenance under `docs/real-hardware/phase4/provenance-phase4.json` (or stage-specific + shared): FBX/LOD/source `.blend`/script hashes for 3 Cash Cores, audio WAV/script hashes, overlay prefab hashes/GUIDs, presenter refs, Stage01-04 config wiring including `PickupClip` GUID references, live thumbnail/catalog checks, actual material slot/LOD stats; scope recomputed: **required 4, implemented 4, pending 0**, total manifest implemented **94/94**, legacy placeholders **0** remaining (status e.g. `phase4-complete-awaiting-gate4`/gate5).
- Generalize `validate_hardware.py` with `--gate 4` (cumulative Phase 0.5/1/2/3/4):
  - Keep prior gate modes green; validate Cash Core prefab budgets (per-entry material slot lines counted, exact LOD count 2, LOD0/1 tri bounds, allowed materials, no colliders/legacy names) and overlay wiring for all stages (each stage config EnvironmentHardware overlay, presenter target/debris/hardwareCore local object, overlay collider-free, CashCore child present and bound to manifest prefab; live audio/thumbnail/config references; artifact hashes); recompute Phase 4 scope and confirm total manifest 94/94 implemented / zero legacy placeholder entries when gate 4 final mode; keep zero legacy exemptions required.
  - Add negative regression tests for Phase 4 (e.g., duplicate material slot on new CashCore prefab fails budget; missing/incorrect `PickupClip` GUID in a stage config fails; missing hardwareCore/presenter overlay ref fails; stale scope/pending mismatch fails) in `docs/real-hardware/phase4/validator-negative-test.txt` plus retain earlier regressions.
- Extend EditMode/PlayMode tests (new `Phase4HardwareTests.cs` or extend `HardwareTests.cs`):
  - Each stage CashCore prefab: exists, 2 LOD renderers/LODGroup, allowed materials, material slots ≤3, tris ≤8000/1500, no colliders, no legacy/built-in mesh names, bounds ~4x4x4 collectible envelope/readable; prefab bound in manifest and config overlay child present.
  - Overlay/presenter integration per stage: hardware CashCore child positioned at legacy core center and scaled to cover legacy glow bounds (compare against legacy `Bonus Cash Core` renderer bounds within tolerance); presenter `hardwareCore` references local overlay child; legacy Cash Core renderers disabled after presenter Apply; hardwareCore active synced true/false with legacy Cash Core; rotation updates in LateUpdate; `world.CashCore` transform/scale unchanged; `StageWorld.CollectCore` pickup still triggers radius/`CoreCollected` behavior (use a lightweight test if feasible); overlay collider-free.
  - Audio: `audio.ui_pickup` asset exists/imported with expected format/duration; all four Stage01-04 configs have same pickup clip reference; `ArcadeAudio.Pickup()` null-safe/plays without exception in EditMode/PlayMode or `GameBootstrap` trigger once per pickup reset per launch (test wiring/transition if practical).
  - Config/manifest: all 94 entries no `legacy_placeholder`, phase 4 scope 4/4, `EnvironmentHardware` still wired for all stages, audio/thumbnail refs intact; existing EditMode/PlayMode/campaign/syntax suites stay green (update counts intentionally only).
  - Check `ProjectSetup`/Addressables validate/repeat generation still passes; overlay rebuild doesn't drop Phase2/3 children/presenter refs; update `provenance`/validator report.

---

## 5. Verification and deliverables for Phase 4

1. **Generator/provenance/validator:** regenerate assets/provenance/manifest; `validate_hardware.py --gate 4` **PASS** (Phase 4 4/4 implemented, **94/94 total implemented, 0 legacy placeholders/pending**); prior gate modes (`--gate 0.5`, `--gate 1`, `--gate 2`, `--gate 3`) remain PASS; phase4 negative regressions fail as expected; scope counts match actual statuses.
2. **Tests:** `Tools\Test-Syntax.ps1` pass; EditMode all green (existing + new Phase 4 tests); PlayMode 37/37; campaign 36/36; Addressables/ProjectSetup/Validate Project clean; repeat-generation check; no stale duplicates.
3. **APK/device:**
   - Build APK via `pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor 'C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe' -Action APK`; install over existing save on Redmi Note 8 Pro (`adb` `C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe`, serial `cmkr6px47pugmzlv`, package `com.RocketArcade.RocketArcade`); record exact APK bytes, frame probe/memory if flights practical, no Unity exceptions.
   - Capture real 1080×2340 evidence for new Cash Cores where practical: Arctic/Volcanic risk-route core in flight or Unity in-scene captures of the real overlay; Megapolis still locked on dev save (accepted Gate 0 exception) → request owner unlock/play or provide clearly labeled graphics-enabled Unity renders of the Megapolis core/overlay and mark device capture pending; never change save schema/claim unperformed device evidence. Verify pickup collection still works and audio pickup wiring doesn't error; audible pickup chime requires human playtest (note explicitly).
   - Re-verify prior stages/overlays still show correct hardware target/vehicles/landmarks and no regressions from overlay regenerations (retake at least a Desert/Arctic sanity screenshot or tests).
4. **Docs/report:** `docs/real-hardware/phase4/report.md` + `gate4-packet.md`; update manifest/README/DEVELOPMENT_STATUS/budget-sheet/THIRD_PARTY_LICENSES; record pickup budget compliance/any amendments; ensure links valid; state **94/94 implemented, zero legacy placeholders**, remaining Phase 5 hardening/final Gate 5 work.
5. **Supervisor Gate 4:** send `gpt-6.3-astra` compact packet (files changed, manifest excerpt/statuses 94/94, tri/LOD/material stats, provenance/validator outputs + negative tests, tests, device/Unity evidence/APK bytes, known limitations incl. Megapolis lock/human audio check, explicit Approve/Revise/Stop). Fix findings, request fresh review. Request human visual/play sign-off for Cash Cores/UI; do NOT claim Gate 5 final/sign-off.

---

## 6. Tools, commands and pitfalls

- Work only in `D:\Android development\rocket-game-for-android`; never edit `C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity`; preserve dirty tree (revert only build churn `.utmp/...`/`Assets/AddressableAssetsData/Android/addressables_content_state.bin` if needed).
- Blender `D:\Tools\blender-4.5.9-windows-x64\blender.exe` (sources `D:\RocketHardware\source\<Stage>\`); Unity `C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe`; `Tools\Unity-Project.ps1 -Editor ... -Action EditMode|PlayMode|APK`; batch `-batchmode -nographics -quit` for data, graphics-enabled for Unity renders; occasional shutdown `0xC0000005` after logs.
- adb UI coords 1080×2340: Maps tab (420,2250), Hangar (135,2250), Set (990,200), DEPLOY row1 (873,577) Desert, row2 (873,911) Arctic, row3 (873,1245) Volcanic, row4 (873,1578) Megapolis (locked); launch (540,1515); existing routes/probe logs as in earlier prompts.
- **FBX/axis pitfalls:** Blender +X → Unity −X; non-rocket wrapper `-90 X`; 2 LODs exactly for pickup entries; validator counts every serialized material slot line (duplicates count); keep overlay child scaling/center alignment like Desert `FIT CashCore`.
- **Presenter caution:** Phase 3 presenter already hides replaced legacy environment renderers and preserves water/lava basin/apron/stripe/routes/warning telegraphs. In Phase 4 hide legacy Cash Core renderers only after hardware core exists in overlay; keep legacy `world.CashCore` transform/scale (pickup radius depends on it), keep active sync and rotation; do not break Low-quality visibility (hardware core visible under overlay even though legacy `Details` hidden).
- **Audio caution:** `audio.ui_pickup` shared across all stages; avoid double-playing on repeated frames/retries; keep null-safe fallback; audible verification is human-only. Adding `StageDefinition.PickupClip` is an additive asset-schema change (not player save schema); wire all 4 configs and tests; preserve regenerated configs if `ProjectSetup` rewrites fields.
- **Scope discipline:** Phase 4 = 3 Cash Core variants + `audio.ui_pickup` + presenter/overlay/audio wiring/tests/provenance/docs. Do not add unrelated new features or start Phase 5 release/hardening work beyond confirming manifest 94/94 and Gate 4 review unless owner asks.

---

## 7. Start now

1. Read section 0 docs; verify Phase 1-3 prerequisite statuses (expected 90/94 implemented, 4 legacy remaining), run `--gate 3`/baseline tests, inspect legacy cash core objects/positions/scales in generated stage prefabs.
2. Implement Phase 4 builder/provenance/validator generalization + Cash Core authoring (Arctic → Volcanic → Megapolis) + presenter/overlay wiring + shared pickup audio + tests; verify Desert and all prior phases remain green.
3. Run `--gate 4`, tests, build/install APK, capture evidence (or clearly labeled Unity renders for locked Megapolis), write report/gate4 packet, send `gpt-6.3-astra` review; fix findings and resubmit. Do not claim final Gate 5 — report status and request human visual/play sign-off for Phase 4/remaining final steps.

Begin by briefly confirming your understanding and the Phase 1-3 prerequisite state, then start Phase 4 implementation.
