# Gate 3 Review Packet (Revised, Round 3 - Supervisor technical APPROVE received) - Phase 3: Remaining Landmarks, Hazards, Environments, Stage FX/Audio & Map Thumbnails (Arctic, Volcanic, Megapolis)

**Date:** 2026-12-16  
**To:** `gpt-6.3-astra` (supervisor) / human owner - **Supervisor outcome (round 3, 2026-12-16): APPROVE GATE 3 (technical, pending human visual/play sign-off).** Human visual/play sign-off remains outstanding; Phase 4 not started.  
**Lead status:** Supervisor round-1 verdict was **REVISE** (2 blocking findings + 1 correction), round-2 verdict was **REVISE** (2 remaining device-evidence findings + minor corrections), and **round-3 verdict is APPROVE GATE 3 (technical, pending human visual/play sign-off)** - both round-2 blockers were verified resolved. Nonblocking round-3 documentation corrections (Megapolis first-window p90 17.4 > 17.0 ms disclosed; soak delay attribution corrected: flight 6 ~2.13 s, flight 1 ~2.7 s; warning-capture raw logcat archived) are applied in Section 0. Final APK SHA-256 `BCE667B8E36B2C5D27B16A7B35A3A0E206B81434BE7BD274C2EF5DA4395175A9` (200,304,694 B) unchanged since round 2. Phase 4 has **not** started; 4 Phase 4 manifest entries remain `legacy_placeholder`.  
**Full report:** `docs/real-hardware/phase3/report.md`. **Manifest:** `docs/real-hardware/manifest.draft.json`.

---

## 0. Resolution of supervisor round-1 findings

| Finding | Resolution | Evidence |
|---|---|---|
| **Blocking 1: Arctic `Falling ice` active colliders invisible** (`StageHardwarePresenter.cs:139-152` disabled all three legacy `Falling ice` renderers; `Phase3HardwareTests.cs:363` enforced it) | `StageHardwarePresenter.DisableLegacyRenderers` now keeps renderers matching `IsKeptHazardVisual(rt)` (`t.name == "Falling ice"`), so the 3 moving `Calving chunks` colliders retain their legacy box visuals in AUTO and Low quality (`world.Details` never parents hazard bodies). No gameplay/timing/collider change. | `Assets/Game/Core/StageHardwarePresenter.cs`; updated presenter test in `Phase3HardwareTests.cs` asserts 3 `Falling ice` renderers enabled; new regression `ArcticCalvingChunksVisualsRemainVisibleWhileActiveMotionRunsAtAutoAndLowQuality` steps real `CourseHazard.Step` through warning/active phases with `Details` visible (AUTO) and hidden (Low), asserting renderers stay `enabled && activeInHierarchy` and visual bounds track moving collider bounds; `Phase2HardwareTests` updated to expect `Falling ice` kept. EditMode **124/124**. |
| **Blocking 2: Required device evidence incomplete** (Volcanic/Megapolis Low captures, Arctic/Volcanic memory, Megapolis thermal, hazard captures incl. airship/maglev, calving hazard/FX, geyser, trawler, buoys) | Recaptured on the post-fix APK: Low-quality settings + flight captures for all 3 stages (plus Megapolis Low victory hangar proof); Arctic calving active hazard/FX + crop, frozen trawler, guide buoys/channel beacon evidence; Volcanic geyser FX/warning vent, plug, arches, teeth; Megapolis cargo dock, bridges/skybridge, skyline, CargoAirship active, MaglevTrain crossing, target; fresh-process memory (hangar+flight) for all 3 stages; Megapolis 8-flight ~4.5-min thermal/memory soak with HAL temps, thermal status, battery, PSS/RSS/Graphics. | Section 6 below; `docs/real-hardware/phase3/device_*.png` (48 files: 46 full captures + 2 labeled crops), `meminfo_*.txt`, `megapolis_thermal_soak.txt`, `thermal_megapolis_*.txt`, `logcat_unity_*.txt`. |
| **Correction: stale LOD figures; Megapolis 21.2% jank33 mixed window** | Corrected every LOD/tri figure from `phase3/asset-stats-summary.txt` (full exact 60-prefab table in section 3; e.g. FrozenTrawler 4142/2394, CargoAirship 4232/2454/1268, SkylineCluster4/5 and CityTower_B corrected). Replaced `logcat_unity_megapolis.txt` with the clean fresh-process victory flight log (22.53 s, 3 full windows; misses disclosed: jank33 3.6%/4.0%/0.7%, jank50 0.7%/0.4%/0.0%, p99 50.0/33.5/17.5 ms). Pre-fix mixed window is superseded. | Section 3 table; Section 6 timing tables; `asset-stats-summary.txt`; `logcat_unity_megapolis.txt`. |

### Round 2 supervisor findings resolution

| Finding | Resolution | Evidence |
|---|---|---|
| **Blocking 1 (round 2): Volcanic geyser warning capture unverified** (both geyser captures showed activation steam/shockwave FX; warning and active phases are mutually exclusive per `CourseHazard.cs:36-40`) | Added a dedicated Volcanic warning-phase device capture on the same final APK: rocket at ~6.0 s flight (~1168 m), GeyserVent dark rock with orange pressure-ring warning dashes, no plume/steam/shockwave (Body inactive). Existing `device_volcanic_geyser_fx*.png` remain the active-phase captures. No timing/code changes. | `docs/real-hardware/phase3/device_volcanic_geyser_warning.png` + zoomed crop `device_volcanic_geyser_warning_crop.png`; raw logcat `logcat_unity_volcanic_warning.txt` (also `TestResults/phase3-volcanic-warning.logcat.txt`, flight_start 12:59:59.410). HUD distance 1168 m corresponds to ~5.9-6.0 s flight elapsed within geyser1 warning window 5.7-6.7 s (offset 0.3, period 6, `CourseHazard` warning phase; Body inactive). |
| **Blocking 2 (round 2): Megapolis soak samples mislabeled as in-flight** (all 8 samples occurred 1.6-2.7 s after `flight_end`; e.g. flight 6 ended 12:36:04.867, 627,320 KB sample at 12:36:07) | Relabeled `megapolis_thermal_soak.txt` rows to `post_flight_N_hangar_sample`, added a header note, and corrected packet/report/budget/status: those 8 samples are **post-flight/hangar** samples, not in-flight. The only genuine mid-flight memory sample is `meminfo_megapolis_flight.txt`: 571,710 KB PSS / 712,278 KB RSS / 258,858 KB Graphics. Post-flight/hangar PSS series: 577,598 / 625,742 / 497,541 / 577,918 / 499,448 / **627,320 (peak, ~2.13 s after flight 6 end)** / 626,667 / 579,224 KB (Graphics peak 310,907 KB); post-soak end-hangar sample 627,388 KB PSS / 310,907 KB Graphics. | `megapolis_thermal_soak.txt`; `meminfo_megapolis_flight.txt`; `logcat_unity_megapolis_soak.txt`; Sections 6-7 below. |
| **Round 2 minor corrections:** Volcanic Low second window; Megapolis AUTO jank50/p90 wording; first soak flight outlier; categorical no-throttling claim | (a) Volcanic Low second full window is **33.3/33.3/33.4 ms** (first 33.3/33.4/33.4 ms), jank50 0.0%, frameN=150. (b) Megapolis AUTO jank50 is 0.7%/0.4%/0.0%, all <1%; the **first window also misses provisional p90 (17.4 > 17.0 ms)** in addition to p99 (50.0 > 33.3 ms) and jank33 (3.6% > 1%); the second misses p99 (33.5 > 33.3 ms) and jank33 (4.0% > 1%) with p90 16.8 ms; the third passes all. (c) Soak first flight window `t=70.06` recorded frame 33.3/33.5/100.0 ms, jank33 24.9%, jank50 3.2%, frameN=185 - documented; soak not used for perf claims. (d) Thermal wording corrected: Thermal Status 0 confirmed throughout, but HAL reports cooling device `mtk-cl-gpu mValue=20` (`thermal_megapolis_flight_mid.txt`, HAL section), so categorical no-throttling is not claimed. | Report/packet/budget/status; `logcat_unity_volcanic_low.txt`; `logcat_unity_megapolis_soak.txt`; `thermal_megapolis_flight_mid.txt`. |

**Post-approval nonblocking corrections (round 4, applied):** (1) Megapolis first clean AUTO window p90 17.4 ms > provisional 17.0 ms target is now explicitly disclosed alongside p99 50.0 ms / jank33 3.6% (jank50 0.7% <1%); second window p90 16.8 ms / p99 33.5 ms / jank33 4.0% / jank50 0.4%; third passes all. (2) Soak sample delay attribution corrected: flight 6 sample is ~2.13 s after `flight_end`; flight 1 is the ~2.7 s case (range 1.6-2.7 s; exact delays 2.70/2.20/1.90/1.62/2.44/2.13/1.99/1.69 s for flights 1-8). (3) Warning-capture raw logcat archived as `logcat_unity_volcanic_warning.txt` (copy `TestResults/phase3-volcanic-warning.logcat.txt`) with flight_start 12:59:59.410; warning-phase timing derived from `CourseHazard` (geyser1 offset 0.3, period 6 -> warning elapsed 5.7-6.7 s; HUD 1168 m ~5.9-6.0 s).

---

## 1. Scope / manifest status

- **27/27 Phase 3 entries implemented (`implemented_phase3`)**: 19 landmark/repeat-prop/environment groups + 2 hazard FX + 3 ambience loops + 3 map thumbnails. Per stage: Arctic 10, Volcanic 8, Megapolis 9. Split: 19 hardware + 8 artifacts.
- **Overall manifest:** 94 total, **90 implemented** (Phase 0.5 30 + Phase 1 27 + Phase 2 6 + Phase 3 27), **4 `legacy_placeholder` remaining for Phase 4** (`pickup.cash_core.arctic_harbor`, `pickup.cash_core.volcanic_canyon`, `pickup.cash_core.megapolis_atoll`, `audio.ui_pickup`) - all four untouched with no bindings/artifacts.
- **`budgetAmendments`:** no new Phase 3 amendments; all prefabs/artifacts are within per-entry manifest budgets. Phase 2 beacon amendments preserved.
- **Scope discipline:** no gameplay/physics/controls/glide/thrust/tuning, stage distances/launch transforms, target hitboxes, obstacle order/clearances, moving-hazard paths/timings/warnings (1 s warning), save schema/progression/HUD or prior Desert/Phase 1/Phase 2 assets changed. Legacy colliders, helpers, hazard warning telegraphs and Cash Core stay on legacy objects; overlays are collider-free visuals.

| Entry (27) | Stage | Hardware bindings / artifacts |
|---|---|---|
| `landmark.arctic.ice_needles` | Arctic | `IceNeedle_A/B/C` (hero) |
| `landmark.arctic.iceberg_slalom` | Arctic | `IcebergSlalom_A/B/C` (hero; 6 placements) |
| `landmark.arctic.calving_arch` | Arctic | `CalvingArch` (hero; 9-facet arch + 5 icicle colliders; separate moving `Calving chunks` hazard retained with visible legacy `Falling ice` chunks + FX) |
| `landmark.arctic.frozen_trawler` | Arctic | `FrozenTrawler` (mid; mast/sail cross-section tested) |
| `landmark.arctic.twin_bergs` | Arctic | `TwinBerg_A/B` (hero) |
| `landmark.arctic.guide_buoys` | Arctic | `GuideBuoy` + `ChannelBeacon` (repeat, 2 mats; 2 course buoys + 2 Details-only beacons) |
| `landmark.arctic.environment` | Arctic | `IceCliff_A/B`, `LaunchOperations`, `RadarArray`, `LookoutTower`, `BaseProps` (hero; 16 cliffs replaced) |
| `fx.ice_calving` | Arctic | `IceCrack.png`, `IceDust.png`, `IceSpray.png` + `FlightEffects.CalvingBurst` on `Calving chunks` rising edge |
| `audio.ambience.arctic_harbor` | Arctic | `ambience_arctic_harbor.wav` -> Stage02 `AmbientLoop` |
| `ui.map_thumbnail.arctic_harbor` | Arctic | `Stage02_ArcticHarbor.png` (1280x720, live StageCatalog) |
| `landmark.volcanic.basalt_arches` | Volcanic | `BasaltArch_1..5` (hero; per-gate authored) |
| `landmark.volcanic.basalt_teeth` | Volcanic | `BasaltTooth_1..5` (mid) |
| `landmark.volcanic.plug_tunnel` | Volcanic | `VolcanicPlug` (hero; portal+lip+west/east peaks) |
| `landmark.volcanic.geysers` | Volcanic | `GeyserPlume` + `GeyserVent` (repeat, 2 mats; 3 synced bodies) |
| `landmark.volcanic.launch_env` | Volcanic | `BasaltCliff_A/B`, `VolcanicLaunchOperations`, `VolcanicRadarArray`, `VolcanicLookoutTower`, `VolcanicBaseProps` (hero; 40 cliffs replaced) |
| `fx.lava_geyser` | Volcanic | `GeyserSteam.png`, `GeyserLava.png`, `GeyserEmber.png` + `FlightEffects.GeyserBurst` on `Lava geyser` rising edge |
| `audio.ambience.volcanic_canyon` | Volcanic | `ambience_volcanic_canyon.wav` -> Stage03 `AmbientLoop` |
| `ui.map_thumbnail.volcanic_canyon` | Volcanic | `Stage03_VolcanicCanyon.png` (1280x720, live StageCatalog) |
| `landmark.megapolis.cargo_dock` | Megapolis | `CargoDock` (hero; ship + containers + crane frames/braces/beam + orange container + lamps) |
| `landmark.megapolis.bridge_decks` | Megapolis | `BridgeDeck_1..6` (mid; 5 x clr71 + final clr83 with crown/gold lights) |
| `landmark.megapolis.skyline` | Megapolis | `DowntownHeroTower`, `SkylineCluster1/3/4/5` (hero; 5 modules / 10 placements) |
| `landmark.megapolis.skybridges` | Megapolis | `FinanceSkybridge`, `DowntownSkybridge` (hero; hanging cyan sign included) |
| `landmark.megapolis.airship` | Megapolis | `CargoAirship` (hero; synced to legacy Body, fitted to collider union) |
| `landmark.megapolis.maglev` | Megapolis | `MaglevTrain` (hero; 5-car + orange cab, synced to legacy Body) |
| `landmark.megapolis.launch_env` | Megapolis | `CityQuay`, `CityTower_A/B` (60+240 backdrop placements), `CityLaunchOperations`, `CityRadarArray`, `CityLookoutTower`, `CityBaseProps` (hero) |
| `audio.ambience.megapolis_atoll` | Megapolis | `ambience_megapolis_atoll.wav` -> Stage04 `AmbientLoop` |
| `ui.map_thumbnail.megapolis_atoll` | Megapolis | `Stage04_MegapolisAtoll.png` (1280x720, live StageCatalog) |

---

## 2. Files changed / added (summary)

- **Blender authoring:** `Tools/RealHardware/blender/phase3_world_lib.py`, `phase3_arctic_models.py`, `phase3_volcanic_models.py`, `phase3_megapolis_models.py`, `build_arctic_world.py`, `build_volcanic_world.py`, `build_megapolis_world.py`, `build_phase3_lods.py`. Outputs: 60 base FBX + 104 LOD FBX in `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/Models/World/` + `Models/LODs/`; 60 source `.blend` files in `D:\RocketHardware\source\{Arctic,Volcanic,Megapolis}`.
- **Unity editor/content:** `HardwareBuilder.Phase3.cs` (`BuildPhase3Worlds`: 60 world prefabs + 3 overlays), `Phase3ContentBuilder.cs` (VFX/audio import, 3 thumbnails + StageCatalog), `Phase3WorldProbe.cs`; rebuilt prefabs/overlays/materials/VFX/audio/thumbnails/StageCatalog.
- **Runtime:** `StageHardwarePresenter.cs` (Phase 3 hide/keep rules including `IsKeptHazardVisual` for `Falling ice`, `MoveToBody::`/`ToDetails::` handling, hazard FX rising-edge sync, `BindEffects`), `FlightEffects.cs` (six VFX systems, `CalvingBurst`, `GeyserBurst`, `Clear`/`Dispose`), `GameBootstrap.cs` (bind overlay presenter to existing effects). `StageWorld.cs`/`CourseHazard.cs` unchanged.
- **Tests:** new `Phase3HardwareTests.cs` (now 17 tests incl. active-motion `Falling ice` AUTO/Low regression) and `Phase3FxPlayModeTests.cs` (3 tests); `Phase2HardwareTests.cs` Phase 3 scope updates (overlay geometry, presenter hide/keep incl. `Falling ice`).
- **Artifacts/generators:** `build_phase3_fx_textures.py`, `build_phase3_audio.py`, `build_phase3_artifacts.py`, `validate_hardware.py --gate 3`, `run_phase3_negative_tests.py`.
- **Docs/evidence:** `docs/real-hardware/phase3/{report.md,gate3-packet.md,validation-report.txt,validator-negative-test.txt,asset-stats-summary.txt,apk-info.txt}`, phase3 logs/stats/previews, 48 final-APK `device_*.png` files (46 full captures + 2 labeled crops), `meminfo_*.txt`, `megapolis_thermal_soak.txt`, `thermal_megapolis_*.txt`, `logcat_unity_*.txt`; updates to `docs/real-hardware/README.md`, `budget-sheet.md`, `DEVELOPMENT_STATUS.md`, `README.md`, `THIRD_PARTY_LICENSES.md`.

---

## 3. Authored assets & budget stats (exact Unity-imported; source `phase3/asset-stats-summary.txt`)

Budgets unchanged: hero 3 LODs <=45,000/12,000/3,000 tris, <=4 material slots (LOD2 shadows off); mid 2 LODs <=20,000/5,000, <=3 slots; repeat 2 LODs <=8,000/2,000, <=2 slots, no shadows. All 60 prefabs pass; every LOD genuinely decimated (mid/repeat have 2 LODs, hero 3 LODs).

| Stage | Prefab | Category | LOD0 / LOD1 / LOD2 tris | Material slots | Materials |
|---|---|---|---:|---:|---|
| Arctic | `IceNeedle_A` | hero | 620 / 358 / 186 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `IceNeedle_B` | hero | 620 / 358 / 186 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `IceNeedle_C` | hero | 676 / 392 / 202 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `IcebergSlalom_A` | hero | 1266 / 734 / 378 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `IcebergSlalom_B` | hero | 1326 / 768 / 396 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `IcebergSlalom_C` | hero | 1386 / 802 / 414 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `CalvingArch` | hero | 5300 / 3074 / 1590 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_Steel |
| Arctic | `FrozenTrawler` | mid | 4142 / 2394 | 3/3 | Arctic_Armor, Arctic_Ice, Arctic_Steel |
| Arctic | `TwinBerg_A` | hero | 990 / 574 / 296 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `TwinBerg_B` | hero | 1020 / 590 / 306 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `GuideBuoy` | repeat | 716 / 414 | 2/2 | Arctic_Ice, Emit_Gold |
| Arctic | `ChannelBeacon` | repeat | 1352 / 784 | 2/2 | Arctic_Ice, Emit_Gold |
| Arctic | `IceCliff_A` | hero | 1552 / 900 / 464 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `IceCliff_B` | hero | 1552 / 900 / 464 | 4/4/4 | Arctic_Emit_Cool, Arctic_Ice, Arctic_IceBlue, Arctic_IceDeep |
| Arctic | `LaunchOperations` | hero | 1924 / 1074 / 510 | 4/4/4 | Arctic_Armor, Arctic_Concrete, Arctic_Emit_Warm, Arctic_Ice |
| Arctic | `RadarArray` | hero | 1284 / 738 / 374 | 3/3/3 | Arctic_Concrete, Arctic_Emit_Cool, Arctic_Steel |
| Arctic | `LookoutTower` | hero | 3428 / 1988 / 1028 | 4/4/4 | Arctic_Armor, Arctic_Emit_Warm, Arctic_Ice, Arctic_Steel |
| Arctic | `BaseProps` | hero | 1312 / 760 / 392 | 4/4/4 | Arctic_Armor, Arctic_Emit_Warm, Arctic_Ice, Arctic_Steel |
| Volcanic | `BasaltArch_1` | hero | 4872 / 2824 / 1460 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `BasaltArch_2` | hero | 4872 / 2824 / 1460 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `BasaltArch_3` | hero | 4872 / 2824 / 1460 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `BasaltArch_4` | hero | 4872 / 2824 / 1460 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `BasaltArch_5` | hero | 4872 / 2824 / 1460 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `BasaltTooth_1` | mid | 1276 / 740 | 3/3 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Emit_Ember |
| Volcanic | `BasaltTooth_2` | mid | 1344 / 778 | 3/3 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Emit_Ember |
| Volcanic | `BasaltTooth_3` | mid | 1344 / 778 | 3/3 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Emit_Ember |
| Volcanic | `BasaltTooth_4` | mid | 1276 / 740 | 3/3 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Emit_Ember |
| Volcanic | `BasaltTooth_5` | mid | 1344 / 778 | 3/3 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Emit_Ember |
| Volcanic | `VolcanicPlug` | hero | 6856 / 3976 / 2056 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `GeyserPlume` | repeat | 824 / 476 | 2/2 | Volcanic_Charred, Volcanic_Emit_Ember |
| Volcanic | `GeyserVent` | repeat | 824 / 476 | 2/2 | Volcanic_Basalt, Volcanic_Emit_Ember |
| Volcanic | `BasaltCliff_A` | hero | 2040 / 1182 / 612 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `BasaltCliff_B` | hero | 2040 / 1182 / 612 | 4/4/4 | Volcanic_Basalt, Volcanic_Charred, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `VolcanicLaunchOperations` | hero | 1888 / 1048 / 488 | 4/4/4 | Volcanic_Armor, Volcanic_Basalt, Volcanic_Concrete, Volcanic_Emit_Ember |
| Volcanic | `VolcanicRadarArray` | hero | 1400 / 798 / 396 | 3/3/3 | Emit_CyanWhite, Volcanic_Concrete, Volcanic_Steel |
| Volcanic | `VolcanicLookoutTower` | hero | 3508 / 2034 / 1052 | 4/4/4 | Volcanic_Armor, Volcanic_Basalt, Volcanic_Emit_Ember, Volcanic_Steel |
| Volcanic | `VolcanicBaseProps` | hero | 1312 / 760 / 392 | 4/4/4 | Volcanic_Concrete, Volcanic_Copper, Volcanic_Emit_Ember, Volcanic_Steel |
| Megapolis | `CargoDock` | hero | 13168 / 7636 / 2580 | 4/4/4 | Emit_Gold, Megapolis_ContainerOrange, Megapolis_DeckSteel, Megapolis_ShipHull |
| Megapolis | `BridgeDeck_1` | mid | 8008 / 4300 | 3/3 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Warm |
| Megapolis | `BridgeDeck_2` | mid | 9328 / 4300 | 3/3 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Warm |
| Megapolis | `BridgeDeck_3` | mid | 7872 / 4300 | 3/3 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Warm |
| Megapolis | `BridgeDeck_4` | mid | 8008 / 4300 | 3/3 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Warm |
| Megapolis | `BridgeDeck_5` | mid | 9328 / 4300 | 3/3 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Warm |
| Megapolis | `BridgeDeck_6` | mid | 10852 / 4300 | 3/3 | Emit_Gold, Megapolis_Concrete, Megapolis_DeckSteel |
| Megapolis | `DowntownHeroTower` | hero | 17236 / 9996 / 2584 | 4/4/4 | Megapolis_Concrete, Megapolis_Emit_Warm, Megapolis_Facade, Megapolis_Glass |
| Megapolis | `SkylineCluster1` | hero | 13944 / 8086 / 2580 | 4/4/4 | Megapolis_Concrete, Megapolis_Emit_Warm, Megapolis_Facade, Megapolis_Glass |
| Megapolis | `SkylineCluster3` | hero | 14648 / 8494 / 2580 | 4/4/4 | Megapolis_Concrete, Megapolis_Emit_Warm, Megapolis_Facade, Megapolis_Glass |
| Megapolis | `SkylineCluster4` | hero | 10256 / 5948 / 2580 | 4/4/4 | Megapolis_Concrete, Megapolis_Emit_Warm, Megapolis_Facade, Megapolis_Glass |
| Megapolis | `SkylineCluster5` | hero | 10212 / 5922 / 2580 | 4/4/4 | Megapolis_Concrete, Megapolis_Emit_Warm, Megapolis_Facade, Megapolis_Glass |
| Megapolis | `FinanceSkybridge` | hero | 12904 / 7484 / 2580 | 4/4/4 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Cool, Megapolis_Glass |
| Megapolis | `DowntownSkybridge` | hero | 9804 / 5686 / 2580 | 4/4/4 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Cool, Megapolis_Glass |
| Megapolis | `CargoAirship` | hero | 4232 / 2454 / 1268 | 4/4/4 | Emit_Gold, Megapolis_Armor, Megapolis_ContainerOrange, Megapolis_DeckSteel |
| Megapolis | `MaglevTrain` | hero | 5884 / 3398 / 1742 | 4/4/4 | Emit_Gold, Megapolis_ContainerOrange, Megapolis_DeckSteel, Megapolis_Emit_Cool |
| Megapolis | `CityQuay` | hero | 1592 / 922 / 476 | 3/3/3 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Warm |
| Megapolis | `CityTower_A` | hero | 8876 / 5148 / 2580 | 3/3/3 | Megapolis_Emit_Warm, Megapolis_Facade, Megapolis_Glass |
| Megapolis | `CityTower_B` | hero | 8560 / 4964 / 2568 | 3/3/3 | Megapolis_Emit_Warm, Megapolis_Facade, Megapolis_Glass |
| Megapolis | `CityLaunchOperations` | hero | 1868 / 1042 / 492 | 4/4/4 | Megapolis_Armor, Megapolis_Concrete, Megapolis_Emit_Warm, Megapolis_Glass |
| Megapolis | `CityRadarArray` | hero | 1372 / 788 / 400 | 4/4/4 | Megapolis_Concrete, Megapolis_DeckSteel, Megapolis_Emit_Cool, Megapolis_Glass |
| Megapolis | `CityLookoutTower` | hero | 3604 / 2090 / 1080 | 4/4/4 | Megapolis_Armor, Megapolis_DeckSteel, Megapolis_Emit_Cool, Megapolis_Glass |
| Megapolis | `CityBaseProps` | hero | 1312 / 760 / 392 | 4/4/4 | Megapolis_Concrete, Megapolis_ContainerOrange, Megapolis_DeckSteel, Megapolis_Emit_Warm |

- Overlays: Arctic 42 children (2 `ToDetails::ChannelBeacon_*`), Volcanic 66 (3 `MoveToBody::Lava geyser::*`), Megapolis 331 (2 `MoveToBody::` hazards; 60 CityQuay + 240 CityTower + Dusk spire + launch kit). Collider-free; deterministic names; idempotent rebuild.
- FX/audio/thumbnails: 6 x 256 px PNG (<=512); 3 x 8.0 s 22.05 kHz/16-bit/mono WAV; 3 x 1280x720 PNG thumbnails with live StageCatalog sprite refs and preview copies in `phase3/`.

---

## 4. Validator / provenance / negative tests

```
$ python Tools/RealHardware/validate_hardware.py --gate 3
PASS Manifest membership verified: 94 entries, 30 canonical Phase 0.5 IDs, 27 canonical Phase 1 IDs, 6 canonical Phase 2 IDs and 27 canonical Phase 3 IDs
...
SCOPE required_phase3=27 implemented_total=27 (hardware=19 artifacts=8) pending=0 legacy_remaining=4
PASS Checked 60 Phase 3 world prefabs (LODGroup levels, serialized material slots incl. duplicates, triangle budgets, mesh bindings, shadow policy, collider-free) against per-entry manifest budgets
RESULT: PASS (Phase 0.5 Desert + Phase 1 vehicles/exhaust + Phase 2 targets/beacons + Phase 3 world landmarks/hazards/environments/FX/audio/thumbnails implemented and budget-verified)
```
`--gate 2`, `--gate 1`, `--gate 0.5` also PASS (`phase3/validation-report.txt`). Provenance regenerated in order (`build_phase05_artifacts.py`, `build_phase1_artifacts.py`, `build_phase2_artifacts.py`, `build_phase3_artifacts.py`) after the presenter/test changes so runtime/config/prefab/content hashes include the fix.

- **Phase 3 negative regressions (`run_phase3_negative_tests.py`) - 9/9 fail as expected** (`phase3/validator-negative-test.txt`): hero LOD0 budget violation (iceberg 800 < 1266); LOD count violation (TwinBerg_A 2 < 3); duplicate slots (IceNeedle_A 3->6 > 4); Stage02 AmbientLoop GUID zeroed; Stage03 thumbnail GUID mutated in StageCatalog; Arctic overlay presenter debrisPrefab mutated; `IceSpray.png` removed from `fx.ice_calving`; `fx.lava_geyser` left `legacy_placeholder` with reconciled counts; CargoDock provenance LOD1 tampered to 99,999 tris. Phase 2 13/13 and Phase 1/0.5 negative suites still pass expected.

---

## 5. Tests

- **EditMode 124/124** (`test-results-editmode.xml`; `test-editmode-console.txt`): 107 previous + **17 `Phase3HardwareTests`** including the new **`ArcticCalvingChunksVisualsRemainVisibleWhileActiveMotionRunsAtAutoAndLowQuality`** (steps real `CourseHazard.Step`; verifies 3 `Falling ice` renderers stay enabled/activeInHierarchy and bounds track moving colliders at AUTO and Low quality with `world.Details` hidden) plus overlay/collider alignment, launch collider containment, cliff/backdrop counts, presenter hide/keep (helpers/warnings/Cash Core/`Falling ice`), Low-quality details semantics, idempotent Apply, trawler mast/sail cross-sections, arch clearance/icicles/separate chunk hazard, plug/portal/peaks, cargo dock braces/beam/container, bridges/crown/gold lights/cyan sign, skyline modules/placements, geyser/airship/maglev Body sync/timings/warnings, 60 prefab budgets/LOD/materials/shadows/collider-free, audio/FX/thumbnail/config/catalog wiring.
- **PlayMode 41/41** (`test-results-playmode.xml`; `test-playmode-console.txt`): 38 previous + 3 `Phase3FxPlayModeTests`.
- **Campaign 36/36** (`test-campaign.txt`), **syntax PASS** (`test-syntax.txt`), `ProjectSetup.Validate()` + Addressables content/player build PASS (`addressables-validation.txt`).

---

## 6. Device evidence - final post-fix APK

**Final APK:** `Builds/Android/RocketGame-Development.apk` - **200,304,694 bytes (191.02 MiB)**, SHA-256 `BCE667B8E36B2C5D27B16A7B35A3A0E206B81434BE7BD274C2EF5DA4395175A9`, built from post-fix tree (`TestResults/phase3-apk-build3.log`, copy `phase3/apk-build-console.txt`); installed `adb -s cmkr6px47pugmzlv install -r` -> `Success` over existing save (campaign-complete, all 4 maps unlocked; no schema change/dev unlock). Device: Redmi Note 8 Pro `cmkr6px47pugmzlv`, 1080x2340, API 36.

**Captures (`phase3/device_*.png`, 48 files = 46 full real 1080x2340 `adb exec-out screencap` captures + 2 labeled crops):**
- `device_maps_thumbnails.png` - Maps tab with 3 new hardware-rendered thumbnails + Desert, all COMPLETE.
- **Arctic AUTO:** `device_arctic_launch_env.png`; `device_arctic_flight_a.png` (187 m: needles/icebergs + details-only `ChannelBeacon_1` on right); `device_arctic_arch_approach.png` (1111 m: CalvingArch ahead, guide buoy bottom-right, `ChannelBeacon_2` left); `device_arctic_calving_hazard_fx.png` (960 m: active tilted `Falling ice` chunks below-right of arch + grey ice-dust FX puff above arch; crop `device_arctic_calving_hazard_fx_crop.png`); `device_arctic_arch_pass.png` (1321 m: under arch piers/icicles); `device_arctic_frozen_trawler.png` (1195 m: FrozenTrawler hull/cabin/mast/sail right-of-centre beyond arch, guide buoy left); `device_arctic_target_approach.png` (2344 m: Icebound Fortress + gold beam); `device_arctic_target_destroyed.png` (2449 m impact); `device_arctic_target_destroyed_modal.png` (TARGET DESTROYED 2,500 m $3,100).
- **Arctic LOW:** `device_arctic_low_quality_settings.png` (QUALITY LOW); `device_arctic_low_quality_flight_a.png` (319 m needles/icebergs); `device_arctic_low_quality_flight_b.png` (1015 m arch approach + guide buoy; channel beacon hidden by Details); `device_arctic_low_quality_flight_c.png` (1223 m under arch, warning/route helpers visible). Low flight cleared 2,500 m (14.57 s).
- **Volcanic AUTO:** `device_volcanic_launch_env.png`; `device_volcanic_flight_a.png` (701 m basalt teeth + arch); `device_volcanic_flight_b.png` (1030 m BasaltArch_2); `device_volcanic_arches.png` (2284 m BasaltArch_3); `device_volcanic_plug.png` (1904 m VolcanicPlug twin peaks + glowing tunnel-lip portal); `device_volcanic_geyser_warning.png` (1168 m, ~6.0 s flight: pre-activation warning phase - orange pressure-ring warning dashes around the dark GeyserVent, Body inactive, no steam/shockwave/plume; crop `device_volcanic_geyser_warning_crop.png`); `device_volcanic_geyser_fx.png` (2688 m active geyser FX shockwave ring + steam puff at GeyserVent) + `device_volcanic_geyser_fx_b.png` (2650 m second geyser FX ring/steam); `device_volcanic_target_approach.png` (4220 m Magma Stronghold + cyan beacon); `device_volcanic_target_destroyed.png` (4445 m impact); `device_volcanic_target_destroyed_modal.png` (4,500 m $5,400).
- **Volcanic LOW:** `device_volcanic_low_quality_settings.png`; `device_volcanic_low_quality_flight_a.png` (626 m teeth/arch); `device_volcanic_low_quality_flight_b.png` (1711 m plug portal glow); `device_volcanic_low_quality_flight_c.png` (2912 m BasaltArch_3). Cleared 4,500 m (18.11 s).
- **Megapolis AUTO:** `device_megapolis_launch_env.png`; `device_megapolis_cargo_dock.png` (424 m CargoDock ship/containers/crane/braces/beam/orange container); `device_megapolis_skybridge.png` (1434 m Finance skybridge approach); `device_megapolis_skybridge_pass.png` (1787 m passing); `device_megapolis_skyline.png` (3816 m city canyon/quays/towers); `device_megapolis_bridges.png` (4126 m bridge ahead); `device_megapolis_airship.png` (4857 m: active CargoAirship large in view - ribbed envelope/orange tail/gondola/engine pods/lamps); `device_megapolis_maglev.png` (5482 m: MaglevTrain 5-car rig + orange cab above bridge deck); `device_megapolis_target_approach.png` (6832 m Offshore Command Citadel + gold beam); `device_megapolis_target_destroyed.png` (6927 m impact); `device_megapolis_campaign_complete_modal.png` (CAMPAIGN COMPLETE 7,000 m $8,200). All real gameplay launches with touch-joystick drags; airship capture used a lateral-detour steering flight so the legacy `CourseHazard` was active/in view; maglev capture flight cleared 7,000 m; no dev capture path.
- **Megapolis LOW:** `device_settings_low_quality.png` (QUALITY LOW); `device_megapolis_low_quality_flight_a.png` (815 m bridge/dock corridor); `device_megapolis_low_quality_flight_b.png` (1466 m Finance skybridge); `device_megapolis_low_quality_flight_c.png` (2556 m downtown towers); `device_megapolis_low_quality_victory.png` (hangar `LAST FLIGHT +$7,000 - 7,000 m` after Low clear). `logcat_unity_megapolis_low.txt`: 3 full 100%-flight windows 33.3/33.4/33.4 ms, jank50 0.0%, frameN=150 (logcat stopped ~15 s; Low flight cleared 7,000 m per victory proof).
- **Settings restored:** `device_settings_auto_restored.png` (QUALITY AUTO).

**Frame timing (dev `Phase0FrameProbe`, 5 s windows, final APK):**
- **Low quality (30 fps cap, screenshots during flights):** Arctic 2 full windows 33.3/33.4/33.4 ms p50/p90/p99, avg 33.34, jank50 0.0%, frameN=150 (`logcat_unity_arctic_low.txt`); Volcanic 2 full windows: first 33.3/33.4/33.4 ms, second 33.3/33.3/33.4 ms, jank50 0.0%, frameN=150 (`logcat_unity_volcanic_low.txt`); Megapolis 3 full windows 33.3/33.4/33.4 ms, jank50 0.0%, frameN=150 (`logcat_unity_megapolis_low.txt`). jank33 30.7-40.7% informational (normal 33.3 ms cadence). All pass amended Low threshold (p90 <=34, p99 <=50, >50 ms <1%).
- **AUTO clean fresh-process flights (no screenshots/meminfo in windows):**
  - Arctic (`logcat_unity_arctic.txt`, 14.70 s victory): full windows `t=35.02`: 16.7/16.8/17.5 ms, avg 16.72 (59.8 fps), jank33 0.3%, jank50 0.0%, frameN=299; `t=40.02`: 16.7/16.8/17.5 ms, avg 16.67 (60.0 fps), jank33 0.0%, jank50 0.0%, frameN=300. Both meet provisional targets.
  - Volcanic (`logcat_unity_volcanic.txt`, 18.12 s victory): full windows `t=30.03`: 16.7/16.8/33.3 ms, avg 17.01 (58.8 fps), jank33 0.7%, jank50 0.0%, frameN=294; `t=35.04`: 16.7/16.8/33.5 ms, avg 17.36 (57.6 fps), jank33 1.7%, jank50 0.0%, frameN=288 - **second window misses p99/jank33; not claimed passing all provisional targets**.
  - Megapolis (`logcat_unity_megapolis.txt`, fresh process, 22.53 s victory): full windows `t=15.01`: 16.7/17.4/50.0 ms, avg 18.25 (54.8 fps), jank33 3.6%, jank50 0.7%, frameN=274; `t=20.01`: 16.7/16.8/33.5 ms, avg 18.05 (55.4 fps), jank33 4.0%, jank50 0.4%, frameN=277; `t=25.01`: 16.7/16.8/17.5 ms, avg 16.78 (59.6 fps), jank33 0.7%, jank50 0.0%, frameN=298. First window misses provisional p90 (17.4 > 17.0 ms), p99 (50.0 > 33.3 ms) and jank33 (3.6% > 1%) with jank50 0.7% <1%; second misses p99 (33.5 > 33.3 ms) and jank33 (4.0% > 1%) with p90 16.8 ms and jank50 0.4% <1%; third passes all. **No blanket 60 fps compliance claimed**. Soak first flight window `t=70.06` recorded 33.3/33.5/100.0 ms p50/p90/p99, jank33 24.9%, jank50 3.2% (documented; soak not used for perf claims). Pre-fix mixed 21.2% jank33 window superseded. Soak log shows adaptive AUTO tier dropping to 30 fps cap after first soak flight; soak used for thermal/memory only.

**Memory (final APK, `dumpsys meminfo`, KB):**

| Stage | Hangar PSS / RSS / Graphics | Mid-flight PSS / RSS / Graphics | Notes |
|---|---|---|---|
| Arctic | 442,902 / 582,134 / 160,542 | 459,104 / 599,486 / 172,430 | fresh process hangar; flight sample ~8 s into Replay flight after one prior victory in same process |
| Volcanic | 462,445 / 601,703 / 165,939 | 468,794 / 609,198 / 167,698 | fresh process hangar; flight sample ~9 s into Replay flight after one prior victory in same process |
| Megapolis | 491,355 / 630,602 / 180,630 (soak-start sampler 494,252 / 634,567 / 182,535) | 571,710 / 712,278 / 258,858 (`meminfo_megapolis_flight.txt`, genuine mid-flight at ~10.5 s into soak flight 1) | The 8 per-flight `megapolis_thermal_soak.txt` rows (now `post_flight_N_hangar_sample`) were taken 1.6-2.7 s AFTER each `flight_end` (hangar, not in flight): PSS 577,598 / 625,742 / 497,541 / 577,918 / 499,448 / **627,320 (peak, ~2.13 s after flight 6 end)** / 626,667 / 579,224; Graphics peak **310,907**; post-soak end-hangar sample **627,388 PSS / 310,907 Graphics** (retained above ~491 MB baseline at 2 s idle). No OOM/crash; flagged Phase 5 risk. |

**Thermal (Megapolis, `megapolis_thermal_soak.txt`, `thermal_megapolis_*.txt`):** 8 flights 12:33:15-12:37:03 (~4 min, each ~22.5 s victory) + sampled follow-up flight 12:37:31-12:38:01. Thermal Status **0 (none)** throughout. HAL current temperatures: CPU/GPU/NPU ~55.0-55.7 C (mid-flight 55.56 C, post-flight 54.96 C), AP 51-52 C, battery 48.9-49.3 C; `dumpsys battery` 489-493 (48.9-49.3 C), level 45%->44% discharging. **Caveat:** HAL lists cooling device `mtk-cl-gpu mValue=20` while other cooling entries read 0 (`thermal_megapolis_flight_mid.txt`, HAL section), so categorical no-throttling is not claimed. Cached `mValue` lines inside the soak sampler are constant cached service readings; realtime HAL temperatures are in `thermal_megapolis_*.txt` and `hal_*` rows. Soak logcat first flight window t=70.06 recorded p99 100.0 ms / jank50 3.2% / jank33 24.9%, and adaptive AUTO drops to 30 fps cap after first soak flight; soak not used for perf claims. No OOM/crash; 0 Unity exceptions. Scope: ~4.5-min repeated-flight soak; 10-min continuous soak/20-transition memory test remain Phase 5.

**Exceptions:** 0 Unity exceptions / NullReference / FATAL across 8 final logcats (`logcat_unity_arctic.txt`, `logcat_unity_arctic_low.txt`, `logcat_unity_volcanic.txt`, `logcat_unity_volcanic_low.txt`, `logcat_unity_volcanic_warning.txt`, `logcat_unity_megapolis.txt`, `logcat_unity_megapolis_low.txt`, `logcat_unity_megapolis_soak.txt`; `device_logcat_exceptions_check.txt`).

---

## 7. Known limitations / risks

1. **No supervisor/human approval claimed; Phase 4 not started** (4 Phase 4 entries remain `legacy_placeholder`; legacy Cash Core visible by design).
2. **AUTO performance not universally at provisional 60 fps targets:** Volcanic second full window p99 33.5 ms / jank33 1.7% (jank50 0.0%); Megapolis first full window misses provisional p90 (17.4 > 17.0 ms), p99 (50.0 > 33.3 ms) and jank33 (3.6% > 1%; jank50 0.7%), second misses p99 (33.5 ms) and jank33 (4.0%; p90 16.8 ms, jank50 0.4%), third passes (p90 16.8, p99 17.5, jank33 0.7%, jank50 0.0%); Arctic 2 full windows pass. One clean fresh-process flight per stage; dedicated Phase 5 profiling required.
3. **Megapolis memory:** genuine mid-flight sample 571.7 MB PSS / 258.9 MB Graphics (`meminfo_megapolis_flight.txt`); 8 per-flight post-flight/hangar samples (1.6-2.7 s after `flight_end`; flight 1 ~2.7 s, flight 6 ~2.13 s; `megapolis_thermal_soak.txt` rows relabeled post_flight_N_hangar_sample) peak 627.3 MB PSS / 310.9 MB Graphics (after flight 6); post-soak end-hangar 627.4 MB PSS / 310.9 MB Graphics retained; Phase 5 optimization/verification. Arctic/Volcanic flight samples are same-process after one prior flight, not fresh per-flight.
4. **Thermal/memory soak scope:** ~4.5 min / 8 Megapolis flights, Thermal Status 0 throughout, HAL CPU/GPU/NPU ~55-56 C, AP 51-52 C, battery ~49 C; HAL `mtk-cl-gpu` cooling value 20 means categorical no-throttling is not claimed; no 10-min continuous soak / 20-transition test yet (Phase 5). Soak first-flight window t=70.06 had p99 100.0 ms / jank50 3.2%, adaptive AUTO dropped to 30 fps cap afterwards.
5. **Low-quality evidence:** all three stages captured with QUALITY LOW + settings proof; Low probe windows pass amended thresholds; captures taken during adb screencaps; Megapolis Low logcat truncated at ~15 s (Low flight cleared 7,000 m per victory hangar proof).
6. **FX model:** one-shot `CalvingBurst`/`GeyserBurst` at legacy hazard Body rising edges (bounded particles; timing/collision owned by legacy `CourseHazard`). `Calving chunks` keeps legacy `Falling ice` box visuals (retained per scope, now visible/regression-tested while moving at AUTO/Low). `GeyserPlume` hardware synced to legacy Body; `device_volcanic_geyser_warning.png` shows pre-activation warning ring dashes around the inactive vent while `device_volcanic_geyser_fx*.png` show active-phase FX (mutually exclusive phases both visible).
7. **Airship capture:** required scripted touch-joystick lateral detour so the distance-gated legacy `CargoAirship` hazard was active/in view; paths/timings/code unchanged; no dev capture path. Legacy backdrop city towers/quays are non-solid visuals (existing design).
8. **Asset detail:** budgets are maxima; actual LOD0s are modest authored hard-surface/faceted meshes (exact table section 3); LODs genuinely lighter; no budget amendments.
9. **Megapolis backdrop:** 60 CityQuay + 240 CityTower replace legacy quays/buildings; legacy Window ribbons hidden with Details; lighting baked. Volcanic Columnar basalt detail hidden with legacy Details (not in manifest scope).
10. **Device state:** existing campaign-complete save, all maps unlocked; no save schema change; quality restored to AUTO (screenshot verified). Thumbnails are Unity renders, not device captures.

---

## 8. Supervisor decision and next steps

**Round 3 supervisor verdict (gpt-6.3-astra, 2026-12-16): APPROVE GATE 3 (technical, pending human visual/play sign-off).** Both round-2 blockers were verified resolved; Gate 3 validator/negative/EditMode/PlayMode/campaign evidence, manifest scope and APK identity independently confirmed. Nonblocking documentation corrections (Megapolis first-window p90 17.4 > 17.0 ms disclosure, soak delay attribution flight 6 ~2.13 s vs flight 1 ~2.7 s, archived warning-capture raw logcat) are applied in this revision.

**Outstanding:** human visual/play sign-off for the Arctic/Volcanic/Megapolis world landmarks, hazards, FX/audio and map thumbnails; Phase 5 performance, thermal and memory follow-up (Volcanic/Megapolis provisional 60 fps misses including Megapolis first-window p90, Megapolis memory peak/retention, 10-minute soak/20-transition test). Phase 4 assets/audio remain `legacy_placeholder` and **not started** pending human sign-off/authorization.
