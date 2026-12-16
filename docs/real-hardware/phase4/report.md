# Phase 4 Milestone Report - Remaining Cash Core Variants & Shared Pickup Sound (Arctic Harbor, Volcanic Canyon, Megapolis Atoll)

**Date:** 2026-12-16
**Project:** `D:\Android development\rocket-game-for-android`
**Governing docs:** [master prompt](../superpowers/prompts/2026-12-15-rocket-arcade-real-hardware-master-prompt.md), [phase 4 prompt](../superpowers/prompts/2026-12-16-rocket-arcade-phase4-prompt.md), [remaining-maps-plan.md](../remaining-maps-plan.md), [manifest.draft.json](../manifest.draft.json)
**Status:** Phase 4 implementation complete. **Gate 4 supervisor round-1 verdict: REVISE (evidence-only: 2 findings, no implementation blocker)** — both addressed in round 2. **Gate 4 supervisor round-2 verdict: REVISE (documentation only, 3 corrections)** — all three applied in this round-3 revision: (1) Arctic AUTO passes 1/2 windows (t=25.03 jank33 1.0% = 3/291 = 1.031% > 1% strict), (2) LOW p90 varies 33.3–33.4 ms (Volcanic t=320.11 and Megapolis t=270.11 report 33.3 ms; all 8 LOW windows pass), (3) Volcanic AUTO offset collection screenshot reads 3148 m (not 2595 m). No implementation, asset or capture change. **Gate 4 supervisor round-3 verdict (gpt-6.3-astra, 2026-12-16): APPROVE GATE 4 — technical approval only; all corrections verified and no outstanding documentation findings.** **Human visual/play/audible-chime sign-off outstanding**; Phase 5 hardening, 20-flight soak, signed-release checklist and final Gate 5 are **not** started/claimed and remain separate.

---

## 0. Summary

- **4/4 Phase 4 manifest entries implemented (`implemented_phase4`)**:
  - 3 authored Bonus Cash Core pickup variants (`pickup.cash_core.arctic_harbor`, `pickup.cash_core.volcanic_canyon`, `pickup.cash_core.megapolis_atoll`) with 2 LODs, 3 material slots, 3,732/5,012/4,684 tris (LOD0) and 1,260 tris (LOD1), collider-free, shadow policy `shadow_lod_max=0` (LOD0 default cast, LOD1 Off - same convention as the approved Desert CashCore).
  - 1 shared original pickup chime (`audio.ui_pickup`): 22.05 kHz / 16-bit / mono WAV, 0.62 s, peak 0.86 (no clipping), synthesized by project-owned `build_phase4_audio.py` (no third-party samples), wired via additive `StageDefinition.PickupClip` into all four Stage01-04 configs (same GUID `bc1557f1f249382469f53bc3cdb55fd4`), fired once per `StageWorld.CollectCore` false->true transition through `CoreCollectedEvent -> GameBootstrap.HandleCoreCollected -> ArcadeAudio.Pickup()`, re-armed by `ResetCourse`.
- **Overall manifest: 94/94 implemented** (Phase 0.5 30 + Phase 1 27 + Phase 2 6 + Phase 3 27 + Phase 4 4), **0 `legacy_placeholder` entries remaining**, **zero legacy exemptions**, **no Phase 4 budget amendments**.
- **Overlay/presenter integration:** each Stage02/03/04 hardware overlay received exactly one appended `CashCore` child (PrefabInstance of the stage `Prefabs/World/CashCore.prefab`) fitted to the untouched legacy `Bonus Cash Core` reward glow bounds and centered on the legacy core position; `StageHardwarePresenter.hardwareCore` references it as a local prefab-instance root. `Apply()` now hides the legacy Cash Core renderers (previously kept), while `world.CashCore` transform/scale/active state, pickup radius `2 * localScale.x + .72`, collection timing, HUD/reward/settlement are unchanged. `TickHardwareCore`/`LateUpdate` mirrors legacy visibility and rotates the hardware core `28 deg/s` around world Y like the Desert presenter. Phase 2/3 overlay children, moving-hazard/details counts, target/debris prefab references and all config wiring were preserved (validator + tests).
- **Validation:** `validate_hardware.py --gate 4` **PASS** (also `--gate 0.5`, `--gate 1`, `--gate 2`, `--gate 3` PASS). Phase 4 negative regressions **7/7** fail as expected; earlier negative suites remain green (Phase 3 9/9, Phase 2 13/13, Phase 1/0.5 suite expected diagnostics true).
- **Tests:** EditMode **134/134** (124 previous + 10 new `Phase4HardwareTests`), PlayMode **42/42** (41 previous + 1 new `Phase4PickupAudioPlayModeTests`), campaign **36/36**, syntax PASS; `ProjectSetup.Validate()` + Addressables content/player build passed during the final APK build.
- **Final APK:** **201,419,373 bytes (192.09 MiB)**, SHA-256 `9DF8DA668E2C46FD13EC3CCF745DBD0D2E2EF19F0DD4279C023C6325B82E7534`; installed with `adb install -r` over the existing save on Redmi Note 8 Pro `cmkr6px47pugmzlv` (1080x2340). Real gameplay captures show the authored Arctic, Volcanic and Megapolis Cash Cores in flight and HUD `CORE` collection evidence on all three stages; saved Unity:V logcats show 0 Unity exceptions/NullReference/FATAL.
- **Audible pickup chime is not machine-verifiable:** automated tests prove asset import/format, shared GUID wiring on all four stages, once-per-pickup event semantics, ResetCourse re-arm, procedural fallback and no-exception playback. Human playtest is required to confirm the chime sounds right on device.

---

## 1. Scope / manifest status

| Entry (4) | Stage | Status | Binding / artifact |
|---|---|---|---|
| `pickup.cash_core.arctic_harbor` | Arctic | `implemented_phase4` | `Assets/Game/Content/Hardware/Arctic/Prefabs/World/CashCore.prefab` (GUID `fce8d4adc425ff648b045f0d700901af`), 2 LODs, tris 3732/1260, 3 slots, 3 local materials |
| `pickup.cash_core.volcanic_canyon` | Volcanic | `implemented_phase4` | `Assets/Game/Content/Hardware/Volcanic/Prefabs/World/CashCore.prefab` (GUID `83b8cbbe94dc1174cbb200a6cb5fa1e5`), 2 LODs, tris 5012/1260, 3 slots, 3 local materials |
| `pickup.cash_core.megapolis_atoll` | Megapolis | `implemented_phase4` | `Assets/Game/Content/Hardware/Megapolis/Prefabs/World/CashCore.prefab` (GUID `279729ba944f2844da6075725a2c0f10`), 2 LODs, tris 4684/1260, 3 slots, 3 local materials |
| `audio.ui_pickup` | shared | `implemented_phase4` | `Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav` (GUID `bc1557f1f249382469f53bc3cdb55fd4`), 22.05 kHz/16-bit/mono 0.62 s, wired as `StageDefinition.PickupClip` on Stage01-04 |

- `phase4_scope`: `required=4, implemented_hardware=3, implemented_artifacts=1, implemented_total=4, pending=[], budgetAmendments=[]`.
- `scopeSummary`: `total=94, implemented_total=94, phase0_5_implemented=30, phase1_implemented=27, phase2_implemented=6, phase3_implemented=27, phase4_implemented=4, legacy_remaining=0`.
- `manifest.status = "phase4-complete-awaiting-gate4"`.
- **Scope discipline:** no flight physics/controls/glide/thrust tuning, stage layouts/distances/launch transforms, hitboxes, hazard paths/timings/warnings, `world.CashCore` position/scale or pickup formula, save schema/progression/HUD/reward/settlement, Desert/Phase 1/2/3 assets or config wiring changed (only additive `StageDefinition.PickupClip`, `StageWorld.CoreCollectedEvent`, `ArcadeAudio.Pickup()`, `StageHardwarePresenter.hardwareCore`, and regenerated overlays/config `PickupClip` fields).

---

## 2. Authored assets & budget stats

### 2.1 Cash Core variants (original Blender-authored, Blender 4.5.9 headless)

Scripts: `Tools/RealHardware/blender/phase4_cash_core_lib.py`, `build_phase4_cash_cores.py`, `build_phase4_lods.py`, `collect_phase4_stats.py`; registries `docs/real-hardware/phase4/model-registry-<stage>.json`.
Outputs: `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/Models/Props/CashCore.fbx` + `Models/LODs/CashCore_LOD1.fbx`; source `.blend` at `D:\RocketHardware\source\{Arctic,Volcanic,Megapolis}\CashCore.blend` (SHA-256 in provenance). 3D object `BonusCashCore`; Unity wrapper root `CashCore_Hardware`, `Model_LOD0`/`Model_LOD1` children with the standard non-rocket `-90 X` conversion; LODGroup 2 levels (thresholds 0.14 / 0).

Family language (approved Desert CashCore precedent): glowing central chamber, dark machined end drums/ribs, gold/ivory clamps, 12-segment orbit ring, 3 pairs of antenna fins/tips. Stage-specific palette and silhouette details:

| Stage | Materials (3 local `.mat` under `Hardware/<Stage>/Materials/`) | Silhouette details | LOD0 / LOD1 tris | Bounds W×H×L (raw prefab) |
|---|---|---|---:|---|
| Arctic | `Core_Dark` frosted gunmetal tint (0.58,0.68,0.78); `Core_Gold` pale ivory-gold (0.96,0.88,0.66); `Core_Emit` ice-cyan base (0.12,0.42,0.56), emission (0.20,0.78,1.0)×2.1 = (0.42,1.638,2.1) | 6 armor ribs + upper/lower ivory-gold clamps + emitters; 3 pairs of faceted ice-crystal fins with cyan base gems; 12 ring segments + ivory nodes + cyan inlays; 3 antenna pairs with cyan tips | **3,732 / 1,260** | 3.76 × 3.58 × 3.76 m |
| Volcanic | `Core_Dark` charcoal gunmetal tint (0.34,0.31,0.30); `Core_Gold` copper (1.0,0.58,0.30); `Core_Emit` ember base (0.32,0.08,0.012), emission (1.0,0.27,0.03)×2.2 = (2.2,0.594,0.066) | 6 vertical dark vent slats over glowing chamber + 6 heavy basalt collar plates + copper ribs/clamps/embers; 3 pairs of copper blade fins with ember tips; 12 ring segments + copper nodes + ember strips; 3 antenna pairs with amber tips | **5,012 / 1,260** | 3.72 × 3.56 × 3.72 m |
| Megapolis | `Core_Dark` graphite/teal dark steel tint (0.38,0.52,0.58); `Core_Gold` warm gold (1.0,0.76,0.36); `Core_Emit` ion-cyan base (0.07,0.22,0.44), emission (0.06,0.46,1.0)×2.0 = (0.12,0.92,2.0) | 16-vert chamber/drums, 6 slim ribs, 6 pairs warm gold clamps, 6 emitter nodes + utility strips; 3 pairs of sleet graphite strake fins with gold tips; double segmented orbit ring (gold outer + graphite inner rail) with 12 cyan utility nodes; 3 gold antenna pairs with cyan tips | **4,684 / 1,260** | 3.81 × 3.62 × 3.81 m |

- Budget compliance (`pickup` profile): `lods=2` exact, `lod0_tris<=8000`, `lod1_tris<=1500`, `materials_max=3` (serialized slot lines counted incl. duplicates: 3/3 each LOD), `primary_texture_px=1024` (materials reuse license-cleared `Resources/Surfaces` URP Lit sets / flat emissive; no new textures), `shadow_lod_max=0` (LOD1 Off; LOD0 default cast, matching Desert CashCore convention), no colliders, no legacy `Generated_`/`UV Box`/built-in primitive mesh references, LOD1 genuinely decimated lighter.
- Emissive calibration: initial 3.6-4.2× intensities clipped the neutral-tonemap/bloom preview to white; intensities were reduced/re-saturated to peak channel ~2.0-2.3 so Arctic reads ice-cyan, Volcanic reads ember-orange/amber and Megapolis reads ion-cyan (verified in Unity preview captures and in-scene renders; EditMode asserts emission enabled, chromatic, peak <8 and >0.5).

### 2.2 Overlay placement (real legacy reward glow fit)

| Stage | Overlay childCount (Phase 3 → Phase 4) | Legacy `Bonus Cash Core` center / size | CashCore localPos / uniform scale | Fitted bounds centerErr | Phase 3 counts preserved |
|---|---|---|---|---|---|
| Arctic | 42 → **43** (+CashCore only) | (5, 43, 1458) / 7.02 × 7.02 × 4.12 | (5, 43, 1458) / 1.864 | 0.000 | moving 0, Details 2 |
| Volcanic | 66 → **67** | (0, 24, 2060) / 6.53 × 6.53 × 3.83 | (0, 24, 2060) / 1.755 | 0.000 | moving 3, Details 0 |
| Megapolis | 331 → **332** | (0, 90, 4420) / 7.99 × 7.99 × 4.68 | (0, 90, 4420) / 2.097 | 0.000 | moving 2, Details 0 |

Overlays remain collider-free; Phase 3 child prefab GUIDs (18/19/23 models), `targetPrefab`/`debrisPrefab` references and the Phase 2/3 presenter fields were verified intact after editing with `PrefabUtility.LoadPrefabContents` (the earlier `Object.Instantiate` attempt flattened nested prefab instances and was discarded/restored by re-running the Phase 3 generator before the final edit). Layer/visibility: hardware core lives in the overlay (not under `world.Details`), so it stays visible in Low quality while legacy `Details` hides; legacy Cash Core renderers are hidden only when `hardwareCore` is wired.

### 2.3 Shared pickup chime (`audio.ui_pickup`)

- `Tools/RealHardware/build_phase4_audio.py` (deterministic pure Python stdlib): two rising chime notes (D6 1174.66 Hz then G6 1567.98 Hz at +85 ms) with four inharmonic partials each, a soft D7 2349.32 Hz shimmer note and a short high partial tail; DC-removed, peak-normalized to 0.86, 50 ms fade-out.
- Output `Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav`: 22,050 Hz, 16-bit, mono, 13,671 frames = 0.620 s, 27,386 bytes, peak amplitude 0.86 (22,276 / 28,179), clipped=False. Importer (from `.meta`): `loadType: 0` (DecompressOnLoad), `compressionFormat: 0` (PCM), `preloadAudioData: 1`. GUID `bc1557f1f249382469f53bc3cdb55fd4`.
- Original project work, no third-party samples; recorded in `THIRD_PARTY_LICENSES.md` and `provenance-shared.json`.

---

## 3. Runtime integration

- **`StageWorld.cs`**: added `public event System.Action CoreCollectedEvent`; invoked once after `CoreCollected = true` + `CashCore.gameObject.SetActive(false)` inside `CollectCore` (early return guards keep it one-shot per reset; `ResetCourse` clears `CoreCollected` and re-activates the legacy core, re-arming the event). No change to the radius formula `2 * CashCore.localScale.x + .72f`, segment-sweep math, settlement or timing.
- **`GameBootstrap.cs`**: in `LoadStage()` subscribes `loader.World.CoreCollectedEvent += HandleCoreCollected` (unsubscribing first to avoid duplicates); `HandleCoreCollected()` calls `audio.Pickup()` (null-safe). No HUD/reward/settlement changes.
- **`ArcadeAudio.cs`**: added procedural fallback pickup clip (built in `Awake`), `ActivePickupClip`, `PickupCount`, `SetStage` selects `stage.PickupClip` or fallback, and `Pickup()` (null-safe; `PlayOneShot(pickupClip, effectVolume)`; fallback procedural chime when a stage has no `PickupClip`). Fallback clip destroyed in `OnDestroy`.
- **`StageDefinition.cs`**: additive `[Header("Phase 4 Audio ...")] public AudioClip PickupClip;`.
- **`StageHardwarePresenter.cs`**: added `public GameObject hardwareCore`, `HardwareCore` getter, `TickHardwareCore(float deltaTime)` (public for deterministic tests). `Apply()` hides legacy Cash Core renderers only when `hardwareCore != null` (`hardwareCore == null && cashCore != null` keep guard), then syncs hardware core active state to `world.CashCore.gameObject.activeSelf`. `LateUpdate()` calls `TickHardwareCore(Time.deltaTime)` before Phase 3 hazard FX logic, mirroring legacy visibility and rotating `28 deg/s` about world Y while active; `world.CashCore` transform/scale are never touched.
- **`ProjectSetup.cs` / `StageAudioAssets.cs`**: `StageAudioAssets.Generate` now preserves existing non-null authored `AmbientLoop`/`VictoryCue` references (only assigns generated fallback clips when unset), so rerunning `Rocket Game > Generate All Stages`/Initialize no longer overwrites Desert/Phase 3 ambience or Phase 4 `PickupClip` while still generating the procedural assets on a clean checkout.

---

## 4. Proof, provenance, validator & negative tests

- **Generator:** `Tools/RealHardware/build_phase4_artifacts.py` writes `docs/real-hardware/phase4/provenance-{arctic,volcanic,megapolis}.json` + `provenance-shared.json`, updates the 4 manifest entries/`phase4_scope`/`scopeSummary`, and records pipeline hashes (Blender `.blend`/FBX/LOD1 FBX, scripts, runtime/editor files, logs, stats, overlay/prefab hashes+GUIDs, material GUIDs/hashes + emission features, overlay placement/presenter local-ref proof, config wiring, audio artifact + importer metadata, 6 Unity preview capture hashes/dims/labels).
  Provenance regeneration order: `build_phase05_artifacts.py` → `build_phase1_artifacts.py` → `build_phase2_artifacts.py` → `build_phase3_artifacts.py` → `build_phase4_artifacts.py`.
- **Validator (`--gate 4`, cumulative):** canonical membership extended with 4 Phase 4 IDs; shared audio checks (file/hash/bytes/GUID, 22.05 kHz/16-bit/mono, 0.45-0.8 s, non-clipping normalized peak, metadata equality, PCM/DecompressOnLoad/preload importer, source-script hash, original/no third-party, manifest artifact consistency, Stage01-04 `PickupClip` live GUID equality, runtime hook tokens, Unity preview record hashes/dims/labels); per-stage CashCore checks (FBX/LOD1/blend hashes+GUIDs, 2 LODs + LODGroup, serialized material slots including duplicates <=3, allowed stage-local 3-material palette, emission rules, LOD0/1 tri budgets 8000/1500, source vs Unity tris, collider-free, no legacy/primitive mesh, shadow policy vs `shadow_lod_max`, raw ~4×4×4 envelope, manifest binding match, unity stats consistency); overlay checks (collider-free, live PrefabInstance count, single appended CashCore child, Phase 3 child counts/MoveToBody/ToDetails preserved, target/debris presenter GUIDs preserved, `hardwareCore` local stripped prefab-instance anchor resolving to the CashCore prefab root with name/position/scale overrides matching legacy reward glow center/coverage, risk-route core centers); config checks (EnvironmentHardware/overlay hash + GUID, PickupClip GUID, rocket/launcher/ambient/victory wiring preserved); scope reconciliation (4/4, 94/94, 0 legacy, empty exemptions, Gate 4 final-mode enforcement); prior Phase 3 world-inventory check excludes the Phase 4 `Prefabs/World/CashCore.prefab` (validated by Phase 4), and Phase 3 scope block accepts `implemented_phase4` entries instead of freezing them as legacy.
- **Gate outputs** (`docs/real-hardware/phase4/validation-report.txt`):
  ```
  PASS Phase 4 shared pickup chime verified: original 22.05 kHz/16-bit/mono non-clipping WAV, hash/importer metadata, Stage01-04 PickupClip GUID wiring and runtime event hook
  PASS Phase 4 [arctic] provenance hashes, CashCore FBX+LOD1+blend, 2-LOD/3-slot/tri/shadow budgets, collider-free prefab, overlay CashCore placement + local presenter ref, Phase 2/3 children/config wiring and shared PickupClip verified
  PASS Phase 4 [volcanic] ...
  PASS Phase 4 [megapolis] ...
  SCOPE required_phase4=4 implemented_total=4 (hardware=3 artifacts=1) pending=0 legacy_remaining=0 total_implemented=94/94
  PASS Phase 4 scope reconciled: 4/4 Phase 4 entries (3 CashCore hardware + 1 shared pickup audio), 94/94 manifest entries implemented, 0 legacy_placeholder entries, zero budget amendments
  RESULT: PASS (...; 94/94 manifest entries implemented, 0 legacy placeholders)
  ```
  `--gate 0.5`, `--gate 1`, `--gate 2`, `--gate 3` all report `RESULT: PASS` (their reports refreshed).
- **Negative regressions (`run_phase4_negative_tests.py`, 7/7 fail as expected; `validator-negative-test.txt`):**
  1. Duplicate material slot on Arctic CashCore prefab (3 → 4 serialized slots > budget 3) fails budget + live/provenance slot mismatch.
  2. Missing/incorrect `PickupClip` GUID in Stage03 config (zeroed) fails shared GUID check, config sha/provenance and stage PickupClip check.
  3. Missing presenter `hardwareCore` reference in Arctic overlay (`fileID: 0`) fails local-object check.
  4. `pickup.cash_core.volcanic_canyon` left `legacy_placeholder` fails Gate 4 final-mode pending, scope mismatch, legacy_remaining and scope summary.
  5. Provenance Arctic CashCore LOD0 tris tampered to 9000 (> 8000) fails LOD0 budget, canonical budget, stats/provenance consistency and binding.
  6. Arctic overlay CashCore `m_LocalPosition.x` override 5 → 9 fails placement vs provenance + hash.
  7. `audio.ui_pickup` manifest artifact sha256 tampered fails artifact hash and shared-provenance consistency.
  Earlier suites still pass: Phase 3 9/9, Phase 2 13/13, Phase 1/0.5 (`run_validator_negative_tests.py`) expected diagnostics true.

---

## 5. Tests

- **EditMode 134/134** (`test-results-editmode.xml`; 124 previous + 10 new `Phase4HardwareTests`):
  - per-stage CashCore prefab: exists, 2 LODs + LODGroup, mesh subassets from the stage authored FBX (no primitive/legacy names), ≤3 allowed stage-local materials (3 used), tri budgets 8000/1500, LOD1 genuinely lighter + shadows Off, emission enabled/chromatic/not white-clipped, collider-free, ~4×4×4 envelope centered;
  - overlay/presenter integration: `CashCore` child local to overlay + bound to CashCore prefab GUID, `hardwareCore` reference to local child, Phase 2 target/debris hardware preserved, legacy target hitbox unchanged, legacy Cash Core renderers hidden after `Apply()`, legacy `world.CashCore` position/rotation/scale untouched, hardware core centered on legacy core and covering legacy glow bounds in XZ, 28°/s world-Y spin via `TickHardwareCore`, active/inactive sync with legacy core, pickup radius formula boundary tests (outside radius does not collect; inside collects exactly once; event fires once, ignores repeated collects; `ResetCourse` re-arms), overlay collider-free;
  - audio/config/manifest: `ui_pickup.wav` imported 22050 Hz mono 0.45-0.8 s with DecompressOnLoad/preload, all Stage01-04 configs reference the same clip GUID via `PickupClip`, prior rocket/launcher/EnvironmentHardware/AmbientLoop/VictoryCue/Desert audio/StageCatalog thumbnails intact, manifest 94/94 implemented with zero `legacy_placeholder`, Phase 4 4/4 + pending empty + bindings/audio artifact present; `CoreCollectedEvent` once-per-pickup/re-arm + exact radius formula (2 * localScale.x + .72); `ArcadeAudio.Pickup()` null-safe in EditMode.
  - Intentional updates to earlier tests: Phase 2/3 presenter tests now expect legacy Cash Core renderers hidden once hardware Core is wired; Phase 3 prefab-budget test skips the Phase 4 `Prefabs/World/CashCore.prefab` (validated in Phase 4 tests).
- **PlayMode 42/42** (`test-results-playmode.xml`; 41 previous + 1 new `Phase4PickupAudioPlayModeTests`): `ArcadeAudio` awakes, selects the shared `PickupClip` via `SetStage`, plays once per `CoreCollectedEvent`, does not double-play across frames, re-arms after `ResetCourse`, and falls back to the procedural clip safely for a stage with null `PickupClip` or null stage.
- **Campaign 36/36**, **syntax PASS**, `ProjectSetup.Validate()` + Addressables content/player build PASS (`addressables-validation.txt`, `apk-build-log.txt`).
- **Repeat-generation check:** re-running `HardwareBuilder.BuildPhase4CashCores` + `Phase4ContentBuilder.BatchPhase4AssetsOnly` kept the 3 CashCore prefabs and all 4 stage configs byte-identical, preserved 43/67/332 overlay prefab instances with exactly one `CashCore` child, one local `hardwareCore` reference, and all Phase 2/3 presenter/children wiring (only Unity-assigned local fileIDs in overlay YAML churn on re-save; provenance was regenerated and `--gate 4` re-verified PASS after the final rebuild).

---

## 6. Unity graphics-enabled preview captures (real prefabs/overlay; NOT device captures)

Command (graphics-enabled, no `-nographics`): `-executeMethod RocketGame.Editor.Phase4PreviewCapture.CapturePhase4Previews`; log `preview-capture-log.txt`. Recorded in `provenance-shared.json → previews` (hashes/dims/labels) and verified by validator.
- `preview-<stage>-cashcore-scene.png` (1080×2340): real `Generated_Environment` + hardware overlay presenter (`Apply()` applied → legacy core renderers disabled, hardware core active) rendered at the authored risk-route core position with stage sky/ambient/post; log confirms `legacyCoreRenderersEnabled=0`, `hardwareCoreRenderersEnabled=2`.
- `preview-<stage>-cashcore-asset.png` (1080×1350): studio close-up of the authored CashCore prefab with its real stage materials under neutral 3-point lighting.

---

## 7. Real-device verification & final APK

**Final APK:** `Builds/Android/RocketGame-Development.apk` — **201,419,373 bytes (192.09 MiB)**, SHA-256 `9DF8DA668E2C46FD13EC3CCF745DBD0D2E2EF19F0DD4279C023C6325B82E7534`, built 2026-12-16 14:25 from the final tree (log `apk-build-log.txt`, console `apk-build-console.txt`; contains `Rocket Game: stage dependency and Addressables validation passed.` and `Android build saved`). Installed via `adb -s cmkr6px47pugmzlv install -r` → `Success` over the existing save (campaign-complete, all four maps unlocked; no schema change, no dev unlock path). Device: Redmi Note 8 Pro `cmkr6px47pugmzlv`, 1080×2340, AUTO quality.

**Controller input for risk-route runs:** an offline Python port of `RocketController` + shader-free flight physics (validated against device `flight_start`/`flight_end` timestamps: straight Arctic 15.98 s predicted vs 15.98 s device; risk profiles matched 16.20-16.22 s Arctic, 19.25-19.34 s Volcanic, 23.38-23.50 s Megapolis) was used to design single `adb shell input swipe` joystick pulses, then executed on the real device. No game code or capture path was added for these flights.

**Captures (`docs/real-hardware/phase4/device_*.png`, all real 1080×2340 `adb exec-out screencap`, AUTO):**
- `device_maps.png` — Maps tab: all 4 maps COMPLETE with Phase 3 thumbnails intact (Desert/Arctic/Volcanic/Megapolis); all DEPLOY buttons enabled on the existing save.
- `device_arctic_hangar.png` — Arctic hangar with Phase 1/3 hardware (Frost Pike, crawler launcher, launch kit).
- **Arctic Cash Core risk flight (collected):** `device_arctic_cashcore.png` — real flight at HUD 1401 m showing the authored Arctic Cash Core ahead beside the frozen trawler/calving arch area (dark/gold body, cyan glowing chamber/ring clearly visible); `device_arctic_cashcore_a.png` (1167 m, core in distance inside arch), `device_arctic_cashcore_b.png` (1691 m, HUD `• CORE`), `device_arctic_cashcore_result.png` (2311 m, HUD `• CORE`), `device_arctic_core_hangar.png` (after auto-return: cash $4,79,588, LAST FLIGHT +$2,500 · 2,500 m).
- **Volcanic Cash Core risk flight (collected):** `device_volcanic_cashcore.png` — at HUD 2028 m entering the volcanic plug/lava tunnel with the risk-route diamonds and tunnel lip ahead (the core at (0,24,2060) sits directly behind the risk-route orange diamond markers from the direct chase camera, so it is partially occluded in this direct-line frame); `device_volcanic_core_flag.png` — HUD 2610 m `• CORE` after pickup; `device_volcanic_core_hangar.png` — after auto-return: cash $4,84,088, LAST FLIGHT +$4,500 · 4,500 m. **Offset-trajectory approach (round-2 revision):** `device_volcanic_low_quality_cashcore.png` (LOW, HUD 1960 m, rocket steered ~3.9 m right of the x=0 route line → perspective separates the core from the orange diamond markers; the Volcanic core with ember/gold glow is clearly visible ahead-left of the rocket) and `device_volcanic_low_quality_core_flag.png` (HUD 2759 m `• CORE`); supplementary AUTO offset captures `device_volcanic_cashcore_offset.png` (HUD 1815 m, core visible ahead in the tunnel at distance) and `device_volcanic_core_flag_offset.png` (HUD 3148 m `• CORE`), `device_volcanic_core_hangar_offset.png`. Route markers and gameplay contracts were not modified — only the flight input trajectory differs.
- **LOW-quality readability captures (QUALITY LOW via SET, `device_settings_low_quality.png` = QUALITY LOW / FPS AUTO / ROUTE GUIDES ON; restored AUTO verified in `device_settings_auto_restored.png`):** all three stages were re-flown on the final APK in LOW quality with risk-route collection and screenshots at gameplay distance:
  - Arctic: `device_arctic_low_quality_cashcore.png` (HUD 1374 m; authored Arctic core clearly visible ahead near the frozen trawler: dark/gold body, cyan glowing chamber/ring), `device_arctic_low_quality_core_flag.png` (HUD 1771 m `• CORE`), `device_arctic_low_quality_hangar_after.png`.
  - Volcanic (offset trajectory): `device_volcanic_low_quality_cashcore.png` (HUD 1960 m; core clearly visible ahead-left of rocket, route diamonds offset to the left), `device_volcanic_low_quality_core_flag.png` (HUD 2759 m `• CORE`), `device_volcanic_low_quality_hangar_after.png`.
  - Megapolis: `device_megapolis_low_quality_hangar.png`, `device_megapolis_low_quality_cashcore.png` (HUD 4385 m; authored Megapolis core directly in front of the rocket with cyan glowing chamber/nodes and gold/graphite ring just before pickup), `device_megapolis_low_quality_core_flag.png` (HUD 5916 m `• CORE`), `device_megapolis_low_quality_hangar_after.png`.
  - LOW logcats also confirm the 30 fps cap: all 8 full flight windows measure p50 33.3 ms / p90 33.3–33.4 ms (six windows 33.4 ms; Volcanic t=320.11 and Megapolis t=270.11 report 33.3 ms) / p99 33.4 ms, jank50 0.0%; all pass the amended Low threshold (§7.1 C).
- **Megapolis Cash Core risk flight (collected):** `device_megapolis_cashcore.png` — real flight at HUD 4351 m showing the authored Megapolis Cash Core (graphite/teal + gold ring + cyan glow nodes) directly ahead above BridgeDeck_4 just before pickup (partially overlapped by a close orange route diamond marker); `device_megapolis_core_flag.png` — HUD 6031 m `• CORE`; `device_megapolis_hangar.png` (pre-flight hangar with Skyline Dart/gantry launcher/skyline), `device_megapolis_core_hangar.png` (after auto-return).
- `device_final_state.png` — final captured device state (Arctic hangar); `logcat_unity_{arctic,volcanic,megapolis}.txt` — raw Unity:V logcats from the three final risk-core flights; `device_logcat_exceptions_check.txt` — **0 Unity exceptions/NullReference/FATAL** across the three logcats. Note: raw logcat for earlier exploratory shots was cleared before each run; the archived logcats correspond to the final risk-core flights per stage.
- **Reward note:** the existing settlement rule pays the Cash Core bonus only when the rocket hits the target; these risk-core capture flights collected the core (HUD `• CORE`) and then flew past/above the target, auto-returning with distance rewards only. Hangar cash deltas above therefore reflect distance rewards, not a missing pickup — collection itself is shown by the HUD `CORE` flag and by the archived tests exercising victory + core settlement (`CampaignTests`, `StageLoaderTests` risk routes).

### 7.1 Performance & memory evidence (added in Gate 4 round-2 revision; full table in `perf-memory-summary.txt`)

All samples below were taken on the final APK (`9DF8DA66…2E7534`) on Redmi Note 8 Pro `cmkr6px47pugmzlv` using the existing dev `Phase0FrameProbe` 5 s windows (`frame` = p50/p90/p99 ms). **No project asset/APK change was made for this revision** — only fresh device measurements/captures and docs. Full 20-flight soak, thermal and stage-transition profiling remain Phase 5.

**A. Clean fresh-process AUTO flights** (force-stop → relaunch → Maps deploy → flight; **no screenshots or meminfo during the flight**, only the single/two joystick swipe pulse(s) steering the risk route; logcats `logcat_perf_{arctic,volcanic,megapolis}.txt`):

| Stage (flight) | Full 100%-flight windows (t) | p50/p90/p99 ms | avg ms (~fps) | jank33 / jank50 | Frames | Provisional 60 fps assessment |
|---|---|---|---:|---|---:|---|
| Arctic (16.31 s) | 20.03 | 16.7/16.8/17.4 | 16.67 (60.0) | 0.0% / 0.0% | 300 | passes |
| | 25.03 | 16.7/16.8/33.3 | 17.18 (58.2) | 1.0% / 0.0% | 291 | **misses jank33** (1.0% = 3/291 = 1.031% > 1% strict); p99 33.3 ms and jank50 0.0% pass |
| Volcanic (19.25 s) | 25.01 | 16.7/16.8/33.4 | 17.24 (58.0) | 2.1% / 0.0% | 290 | **misses p99 (33.4 > 33.3) & jank33 (2.1% > 1%)**; jank50 0% |
| | 30.01 | 16.7/16.8/33.4 | 17.42 (57.4) | 1.7% / 0.0% | 287 | **misses p99 & jank33**; jank50 0% |
| | 35.01 | 16.7/16.8/33.3 | 16.84 (59.4) | 0.3% / 0.0% | 297 | passes |
| Megapolis (23.37 s) | 25.04 | 16.7/33.4/34.1 | 25.09 (39.9) | 23.5% / 0.5% | 200 | **misses p90/p99/jank33**, jank50 0.5% |
| | 30.06 | 33.3/33.4/**83.3** | 26.00 (38.5) | 20.7% / **1.0%** | 193 | **misses p50/p90/p99/jank33/jank50** (83.3 ms p99 disclosed) |
| | 35.06 | 16.7/33.4/34.1 | 24.88 (40.2) | 18.9% / 1.0% | 201 | **misses p90/p99/jank33/jank50** |
| | 40.06 | 16.7/33.3/33.5 | 19.09 (52.4) | 6.1% / 0.0% | 262 | **misses p99/jank33**, jank50 0% |

- **Disclosure:** the clean Megapolis flight still records alternating ~16.7/33.3 ms pacing early (dtAvg 24.9–26.0 ms, ~38–40 fps) and a p99 83.3 ms / jank50 1.0% window at t=30.06; its fourth window improves to 19.09 ms avg (~52.4 fps). This reproduces the Phase 3 Megapolis AUTO pattern and is **not claimed as passing the provisional 60 fps targets**; optimization is a Phase 5 item. Volcanic has 1/3 passing full windows; Arctic has 1/2 passing windows (t=25.03 misses the strict jank33 < 1% target: 1.0% = 3/291 = 1.031%; p99 33.3 ms and jank50 0.0% pass). No blanket AUTO compliance is claimed.

**B. Archived risk-core capture-session logcats (AUTO, `logcat_unity_{arctic,volcanic,megapolis}.txt`):** these flights ran **with adb `screencap` capture and touch-input timing during the flight, so the windows are affected by capture interference** and are reported for disclosure, not as clean performance claims:
- Arctic: 2 full windows (t=910.35, 915.35): 33.3/33.4/33.4 ms, avg 33.34 (30 fps cap — adaptive AUTO had dropped to 30 fps cap after earlier flights in that process), jank50 0.0%, 150 frames.
- Volcanic: 3 full windows (t=670.32, 675.32, 680.32): 33.3/33.4/33.4 ms, avg 33.34 (30 fps cap), jank50 0.0%, 150 frames.
- Megapolis: 4 full windows: t=585.27 16.7/33.3/34.1 ms avg 21.46 jank33 12.9% jank50 0.0%; **t=590.29 33.3/33.5/83.3 ms avg 26.13 (~38.3 fps) jank33 22.9% jank50 1.0% (83.3 ms p99, 1.0% jank50 disclosed — heavy capture interference + first-windows pacing)**; t=595.29 16.7/33.4/34.1 avg 22.42 jank33 14.3% jank50 0.0%; t=600.29 16.7/17.4/33.5 avg 17.67 jank33 2.8% jank50 0.0%.
- Supplemental AUTO Volcanic offset-approach capture flight (`logcat_unity_volcanic_offset.txt`, screenshots during flight): 3 full windows — 16.7/16.8/33.3 (58.8 fps, jank33 0.7%, jank50 0.3%), 16.7/16.9/33.5 (56.4 fps, jank33 2.1%, jank50 0.0%), 16.7/16.8/33.2 (59.2 fps, jank33 0.3%, jank50 0.3%).

**C. LOW-quality flights (QUALITY LOW via SET, 30 fps cap, `logcat_unity_*_low.txt`; screenshots were taken during these flights):** all 8 full 100%-flight windows measure **p50 33.3 ms, p90 33.3–33.4 ms (six windows 33.4 ms; Volcanic t=320.11 and Megapolis t=270.11 report 33.3 ms), p99 33.4 ms, dtAvg 33.34 ms, jank50 0.0%, 150 frames** — Arctic 2 windows (t=375.14, 380.14; p90 33.4/33.4 ms; jank33 34.7/34.0% informational), Volcanic 3 windows (t=320.11, 325.11, 330.11; p90 33.3/33.4/33.4 ms; jank33 38.0%), Megapolis 3 windows (t=265.11, 270.11, 275.11; p90 33.4/33.3/33.4 ms; jank33 36.0/38.0/38.0%). All 8 pass the amended Low threshold (p90 ≤ 34 ms, p99 ≤ 50 ms, frames > 50 ms < 1%).

**D. Memory samples (`dumpsys meminfo`, KB; fresh process per stage, hangar sample before flight, mid-flight sample taken during a separate second flight on the same process via `dumpsys meminfo`, post-flight hangar sample after auto-return):**

| Stage | Hangar PSS / RSS / Graphics | Mid-flight PSS / RSS / Graphics | Post-flight hangar PSS / RSS / Graphics | Δ hangar→flight PSS |
|---|---|---|---|---|
| Arctic (`meminfo_{hangar,flight,hangar_after}_arctic.txt`) | 424,924 / 565,218 / 152,078 | 460,005 / 601,890 / 181,802 | 438,515 / 580,638 / 157,302 | +35,081 KB |
| Volcanic (`meminfo_*_volcanic.txt`) | 442,910 / 583,691 / 162,295 | 473,418 / 615,358 / 188,298 | 506,506 / 648,635 / 220,631 | +30,508 KB |
| Megapolis (`meminfo_*_megapolis.txt`) | 489,994 / 630,807 / 178,527 | 622,729 / 764,663 / 307,279 | 620,400 / 762,527 / 304,191 | +132,735 KB |

- Megapolis mid-flight memory is again the highest (622.7 MB PSS / 307.3 MB Graphics, +132.7 MB PSS over its hangar baseline; matches the Phase 3 concern) and post-flight hangar retains ~620.4 MB PSS / 304.2 MB Graphics after auto-return; Volcanic post-flight hangar sampled 506.5 MB PSS (higher than its flight sample — retained after second flight in the same process). No OOM/crash; flagged for Phase 5 optimization/soak. Arctic/Volcanic flight samples are from the second flight on the same process; Megapolis likewise. `dumpsys meminfo` was issued mid-flight for those samples (not in the clean perf flights above).

**Not measured in Phase 4:** thermal soak, 20-flight/20-transition profiling, quality-tier (MEDIUM/HIGH) runs, per-stage fresh-process memory repeatability and Megapolis draw-call/GPU profiling remain Phase 5. APK grew by **+1,114,679 bytes** vs the Phase 3 final APK (200,304,694 B), still well under the 220 MB base target.

---

## 8. Known limitations / follow-ups

1. **Gate 4 not yet reviewed; human sign-off pending.** No final Gate 5 claim; Phase 5 hardening/soak/signed-release/final human playtest remain.
2. **Audible pickup chime requires human playtest.** Automated evidence covers asset import/format, four-stage GUID wiring, once-per-pickup event + ResetCourse re-arm, procedural fallback, and no-exception playback on device logcats; it cannot judge whether the chime sounds pleasant/audible at device effect volume.
3. **Volcanic device core visibility:** in the direct chase camera the risk-route orange diamond markers pass through/over the core at (0,24,2060), partially occluding the original direct-line frame. Resolved for readability evidence by a slightly offset gameplay trajectory (two joystick swipe pulses, ~3.9 m lateral offset at the core): `device_volcanic_low_quality_cashcore.png` shows the Volcanic core clearly in LOW quality and `device_volcanic_cashcore_offset.png` shows it in AUTO at distance; the Unity in-scene render (`preview-volcanic-cashcore-scene.png`) also shows it clearly, and HUD `• CORE` confirms real pickup on every run. Route markers/gameplay contracts unchanged. A single AUTO offset frame at the closest 30–60 m distance was not captured due to variable adb `screencap` start latency (0.2–2 s) causing late/early frames; LOW offset frame covers the gameplay-distance readability requirement.
4. **Megapolis on device:** the prompt assumed Megapolis was still locked on the dev save; the existing save was already campaign-complete with all maps unlocked (as documented in Phase 3), so a real Megapolis flight capture was possible without changing save schema or adding any dev unlock/capture path. The device save has all 4 maps COMPLETE and ~$4.8M cash; screenshots reflect that existing save.
5. **Shadow policy:** pickup manifest `shadow_lod_max=0` is applied with the existing validator/Desert precedent (LOD0 keeps default cast, LOD1 Off). If the supervisor prefers LOD0 Off as well, it is a one-line builder change + regenerate.
6. **Overlay re-save fileID churn:** re-running the Phase 4 builder preserves structure/names/placement/presenter refs and leaves CashCore prefabs/configs byte-identical, but Unity re-save of the overlay YAML reassigns local fileIDs for the stripped CashCore instance (hashes change); regenerate provenance/validator after any rebuild.
6b. **Performance/memory:** clean fresh-process AUTO flights on the final APK show Megapolis still missing provisional 60 fps targets (windows at ~38–40 fps early, p99 83.3 ms / jank50 1.0% in one window), Volcanic missing p99/jank33 in 2 of 3 full windows, and Arctic missing its second window on the strict jank33 < 1% target (1.0% = 3/291 = 1.031%; p99 33.3 ms passes) — Arctic passes 1/2, Volcanic 1/3, Megapolis 0/4; Megapolis mid-flight PSS 622.7 MB / Graphics 307.3 MB with ~620 MB retained in hangar. Disclosed, not passing; Phase 5 optimization/soak/profiling. Archived capture-session logcats were affected by adb screenshot interference and are not used as clean perf evidence. No thermal/soak/transition profiling in Phase 4.
7. **Preview images are Unity graphics-enabled renders, not device captures** (labeled accordingly in file names/provenance/report); device captures are the `device_*.png` files.

---

## 9. Reproduction commands

```powershell
cd "D:\Android development\rocket-game-for-android"
# 1. Blender authoring + stats + LOD1 (Blender 4.5.9 portable)
& 'D:\Tools\blender-4.5.9-windows-x64\blender.exe' --background --python Tools\RealHardware\blender\build_phase4_cash_cores.py
& 'D:\Tools\blender-4.5.9-windows-x64\blender.exe' --background --python Tools\RealHardware\blender\collect_phase4_stats.py
& 'D:\Tools\blender-4.5.9-windows-x64\blender.exe' --background --python Tools\RealHardware\blender\build_phase4_lods.py
# 2. Shared pickup chime
python Tools\RealHardware\build_phase4_audio.py
# 3. Unity batch (nographics): stage CashCore prefabs + overlay CashCore child/presenter wiring; then audio import + PickupClip wiring
#   -executeMethod RocketGame.Editor.HardwareBuilder.BuildPhase4CashCores
#   -executeMethod RocketGame.Editor.Phase4ContentBuilder.BatchPhase4AssetsOnly
# 4. Unity graphics-enabled batch (no -nographics): CashCore preview renders
#   -executeMethod RocketGame.Editor.Phase4PreviewCapture.CapturePhase4Previews
# 5. Provenance chain (in order) + validator gates + negative regressions
python Tools\RealHardware\build_phase05_artifacts.py
python Tools\RealHardware\build_phase1_artifacts.py
python Tools\RealHardware\build_phase2_artifacts.py
python Tools\RealHardware\build_phase3_artifacts.py
python Tools\RealHardware\build_phase4_artifacts.py
python Tools\RealHardware\validate_hardware.py --gate 4
python Tools\RealHardware\run_phase4_negative_tests.py
# 6. Tests / APK
pwsh -NoProfile -File Tools\Test-Syntax.ps1
pwsh -NoProfile -File Tools\Test-Campaign.ps1
pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor 'C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe' -Action EditMode
pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor 'C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe' -Action PlayMode
pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor 'C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe' -Action APK
```
