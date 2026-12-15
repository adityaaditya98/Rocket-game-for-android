# Phase 0 Audit — Rocket Arcade Real Hardware Upgrade

**Date:** 2026-12-15 (evening local)  
**Lead:** Phase 0 audit for Gate 0  
**Supervisor:** gpt-6.3-astra (Codex, high reasoning)  
**Status:** Draft evidence packet — Gate 0 approval pending

---

## 1. Executive summary

The repo has already received a strong **texture/material/PBR pass** (ambientCG CC0 surfaces, original procedural `RocketHull` / `CityFacade` / water / cloud maps, upgraded water and sky shaders, `ArcadeLook` post configuration). That pass is visible on device and should be kept.

The gap is now **geometry, hardware believability, target/landmark identity, FX/audio depth and runtime integration**:

- Hero rockets are **220–328 triangles** built at runtime from `ArcadeArt` primitives.
- Launchers are **108–288 triangles** (box vehicles/wheels/gantries).
- Entire stage environments are **4,032–16,960 triangles**; Megapolis has **1,326 nodes**, mostly 12-triangle boxes (`Skyline building` ×240, `Window ribbon` ×720).
- All prefabs reference **0 Unity built-in primitive meshes**, because `ArcadeArt` emits custom 12-tri “UV Box” meshes and simple 8-sided rings. A validator that only checks built-in primitives would falsely pass the current game.
- Runtime rockets/launchers are created in `GameBootstrap.BuildVisuals()` via `ArcadeArt`, not instantiated from the generated preview prefabs; real models must wire through runtime as well as previews/generators.
- Existing PBR textures can be reused as the material base. New hero assets need authored form, real proportions, secondary/tertiary detail, unique/trim textures, LODs and provenance.

A complete quantitative gap table, screenshots and baseline measurements follow.

---

## 2. Device baseline evidence

### Device and build

| Item | Value |
|---|---|
| Device | Redmi Note 8 Pro (`begonia`, MediaTek MT6785, 6 GB RAM), LineageOS Android 16 / API 36 |
| Display | 1080×2340 portrait, 440 dpi |
| Package | `com.RocketArcade.RocketArcade` v0.1.0 (versionCode 1), installed 2026-12-15 17:05 |
| APK | Baseline `Builds/Android/RocketGame-Development.apk`, **103,655,453 bytes (98.85 MiB)**, built 17:04. Phase 0 diagnostic probe APK (dev-only `Phase0FrameProbe`, same working tree) rebuilt 21:57 at **119,608,239 bytes (114.1 MiB)**, installed 21:58 for frame timing. |
| Current save | Desert Outpost + Arctic Harbor complete; Volcanic Canyon unlocked (0 m); Megapolis Atoll locked; CADET LV 1; cash $18,011 after Phase 0 baseline/probe flights; current stage restored to Arctic Harbor |
| Tooling | Unity 6000.3.22f1, Android SDK/adb, connected Redmi; Python 3.15 + Pillow/numpy/scipy/imageio_ffmpeg; no Blender; no glTF importer in `Packages/manifest.json` |

### Screenshots captured from the installed APK (1080×2340)

| Stage | Hangar | Flight (~3 s after launch) |
|---|---|---|
| Desert Outpost | [device_hangar_desert.png](baseline/device_hangar_desert.png) | [device_flight_desert.png](baseline/device_flight_desert.png) |
| Arctic Harbor | [device_hangar_arctic.png](baseline/device_hangar_arctic.png) | [device_flight_arctic.png](baseline/device_flight_arctic.png) |
| Volcanic Canyon | [device_hangar_volcanic.png](baseline/device_hangar_volcanic.png) | [device_flight_volcanic.png](baseline/device_flight_volcanic.png) |
| Megapolis Atoll | Locked on the current device save — use current 16:57 generated preview [Stage04_MegapolisAtoll.png](../previews/Stage04_MegapolisAtoll.png) | Not captured; stage is locked |

Device baseline also includes the earlier texture-pass smoke shots `docs/previews/device_01_hangar.png`, `device_02_flight.png`, `device_03_flight2.png` (16:57–17:06).

### Performance baseline (single 10 s sample; not a soak)

- **SurfaceFlinger `--latency`**: returns only `16666667` (refresh period); no frame timestamps on this ROM.
- **`dumpsys gfxinfo <pkg> framestats`**: no `PROFILEDATA`/frame timeline for the Unity `SurfaceView` on this ROM; raw dumps saved in [gfxinfo_hangar_framestats.txt](baseline/gfxinfo_hangar_framestats.txt), [gfxinfo_flight_desert_framestats.txt](baseline/gfxinfo_flight_desert_framestats.txt).
- **Screen-record cadence (secondary signal, reproducible from saved 540p clips):** with the exact commands logged in [screenrecord_analysis.txt](baseline/screenrecord_analysis.txt), Desert flight gives **584 changed frames / 598 total** over 9.98 s (97.66%; 59.80 fps container; [p0_flight_540p.mp4](baseline/p0_flight_540p.mp4)); Arctic hangar gives **2 / 357** changed over 6.01 s (static view, not an FPS metric; [p0_hangar_540p.mp4](baseline/p0_hangar_540p.mp4)). The native raw clips were compressed and not retained; native counts (598/598, 4/358) are not used for pass/fail.
- **Instrumented frame probe (validated fallback):** added dev-only `Assets/Game/Core/Phase0FrameProbe.cs` (`#if DEVELOPMENT_BUILD`; logs `ROCKET_FRAME_PROBE` every 5 s using `UnityEngine.FrameTiming` + `Time.unscaledDeltaTime`) and enabled `PlayerSettings.enableFrameTimingStats`; diagnostic APK built/installed over the same save. Probe log lines are preserved in [frame_probe_summary.txt](baseline/frame_probe_summary.txt), `probe_hangar_raw.txt`, `probe_flight_raw.txt`:
  - Warm Desert Outpost hangar windows (t=5-10 s and t=10-15 s; logs at t=10.00/t=15.00): frame interval p50/p90/p99 **16.7 / 16.8 / 17.5 ms** both, avg 16.72-16.78 ms, 0.3% >33.3 ms, 4.0-5.4% >17 ms; CPU `cpuFrameTime` 16.7/17.0/19.6 and 16.7/17.0/17.6 ms; cpuN=298/299 vs frameN=298/299 (newest timing per frame, deduplicated by frame timestamps). The following t=15-20 s window is mixed (flight begins t=17.07) and excluded.
  - Desert flight: `flight_start` event at t=17.07. Two complete 5 s windows with `context=flight`, `flightPct=100.0`: frame interval p50/p90/p99 **16.7 / 16.8 / 17.4 ms** both, avg 16.67 ms, **0% >33.3 ms**, jank >17 ms 6.0% then 6.3%; CPU 16.7/17.0/17.5 and 16.7/16.9/17.2 ms, cpuN=300 = frameN=300. The mixed window (t=15-20, 59% flight) is logged but excluded from flight samples.
- **GPU timing is unavailable** on this ROM/device via `FrameTiming`: the earlier probe revision returned `gpuN=0`; the v3 probe does not emit a GPU sample. Report CPU/frame-interval only.
- **Memory:** Desert flight `dumpsys meminfo` ([meminfo_flight_desert.txt](baseline/meminfo_flight_desert.txt)) **TOTAL PSS 358,215 KB**, RSS 496,978 KB, Graphics 110,094 KB; Native Heap `Pss Total=0`, `Heap Size=55,316 KB` (Alloc 25,506 KB). Arctic hangar ([meminfo_hangar_arctic.txt](baseline/meminfo_hangar_arctic.txt)): PSS 349,929 KB, RSS 488,374 KB, Graphics 104,746 KB.
- **Thermals before flight**: CPU/GPU 45.0 °C, battery 34.2 °C, thermal status 0; no thermal soak performed.
- **APK rebuild delta:** the 21:57 diagnostic build is 119.61 MB vs 103.66 MB at 17:04 (approx. +16 MB) while adding only the dev probe; source of delta needs investigation in Phase 0.5 before asserting size budgets. Original 17:04 APK remains the size baseline of record.

### FBX import probe (minimal round trip)

- Copied Unity’s own `Cylinder.fbx` (from the installed URP package resources; not redistributed, removed after probe) into `Assets/Phase0FbxProbe/ProbeCylinder.fbx`, imported it with Unity’s built-in `ModelImporter`, loaded the prefab, inspected mesh stats and instantiated it: **ModelImporter found; mesh `Cylinder` 192 verts / 124 tris / 1 submesh / bounds 1×1×1 m; prefab instantiated; RESULT: PASS**. Log: [fbx_import_probe.txt](baseline/fbx_import_probe.txt).
- Caveat: the batch Editor process wrote the PASS log and then exited with Windows code `0xC0000005` during shutdown (after “Batchmode quit successfully”); persistent CI shutdown behavior should be checked in Phase 0.5. Runtime FBX import itself succeeded.

---

## 3. Current asset inventory (parsed from generated prefabs and mesh assets)

### Vehicles (`Assets/Game/GeneratedCore/Vehicles/Prefabs`, 41 prefabs)

| Asset | Prefabs | Nodes | Triangles | Materials |
|---|---|---:|---:|---:|
| Hero rockets (4 stages × 4 tiers) | 16 | 15–24 | 220–328 | 3–6 |
| Stage launchers (4 stages × 4 tiers) | 16 | 6–13 | 108–288 | 2–4 |
| Legacy generic previews (`Rocket_1..4`, `Launcher_1..4`, `Launcher_Arctic`) | 9 | 6–14 | 128–288 | 2–4 |

- Hero rocket names/contracts: `DuneRunner`, `FrostPike`, `CinderHauler`, `SkylineDart`; skins are applied dynamically (cosmetic flag, 2 material states), not separate prefabs.
- Runtime path: `GameBootstrap.BuildVisuals()` calls `vehicleArt.Launcher(...)` and `vehicleArt.Rocket(...)` (`ArcadeArt`) to build live rocket/launcher. `ProjectSetup.GenerateRocketVariants()` only exports preview/test prefabs from the same `ArcadeArt` functions.

### Stages (`Assets/Game/Levels/*/Prefabs/Generated_Environment.prefab`)

| Stage | Nodes | Triangles | Materials | Colliders | Key node facts |
|---|---:|---:|---:|---:|---|
| Desert Outpost | 168 | 4,032 | 22 | 32 | `Tower column` ×16, `Faceted cliff` near/far ×9, `Broken structure` ×10, 5 sea stacks, 2 arches, 3 wrecks, 3 rock teeth |
| Arctic Harbor | 223 | 5,114 | 24 | 35 | `Ice formation` ×16 + near/far, 6 slalom bergs + 3 needles, `Hanging icicle` ×5, `Falling ice` ×3, 2 buoys, trawler |
| Volcanic Canyon | 354 | 8,518 | 22 | 38 | `Faceted cliff` ×40 + near/far ×40 each, 3 `Lava geyser`, 36 `Pressure ring dash`, 5 basalt arches |
| Megapolis Atoll | 1,326 | 16,960 | 28 | 68 | `Window ribbon` ×720, `Skyline building` ×240, `Offshore quay` ×60, 6 bridge decks, cargo dock, airship, maglev |

- Every prefab resolves **0** Unity built-in primitive mesh references (`guid: 0000000000000000e000000000000000`); placeholder geometry is custom low-detail generated meshes (e.g. `UV Box 7.00x0.04x0.34`: 24 verts / 12 tris; 8-sided ring meshes). See [manifest.draft.json](manifest.draft.json) for per-group inventory.
- Colliders are present on gameplay obstacles/hazards (32/35/38/68) and must keep their envelopes/behavior.

### Reusable existing art / tooling

- **PBR surfaces:** 50 files, **53.41 MB** in `Assets/Game/Resources/Surfaces/` — 13 ambientCG CC0 sets present (Rock029, Ground054, Planks037A, Concrete049, Ice003, Snow014, Rock035, Rock031, Lava001, Metal046B, Metal027, Metal055A, CorrugatedSteel009) + original procedural maps (RocketHull, CityFacade, WaterNormal, CloudNoise, VfxSoftPuff). Details: `docs/provenance-textures.md`.
- **Material/lighting layer:** `SurfaceLibrary.cs`, `ArcadeTexturePostprocessor.cs`, `ArcadeLook.cs`, `ArcadeWater.shader`, `StageGradient.shader`, runtime URP post profile, QualityManager tier rules.
- **Generators/validators/tests:** `ProjectSetup` menu/batch commands, `HardCutPreview`, `ArcadeTexturePostprocessor`, `SurfaceLibrary`, `TextureUpgradeTests`, PlayMode route tests (`StageLoaderTests`), `StagePresentationTests`.
- **Latest documented checks:** EditMode 51/51, PlayMode 37/37, syntax + campaign scripts + ProjectSetup.Validate passed at 16:58–17:04 (latest XML in `TestResults/`). Phase 0 itself did not change code/assets and did not rerun Unity tests.

---

## 4. Gap analysis by category

| Area | Current state | Gap vs “100% real items” |
|---|---|---|
| Hero rockets | 220–328 tris, 15–24 nodes, built-in code primitives; faceted nose/cones and flat fin shapes | No authentic panel breaks, mechanical assemblies, engine bells/plumbing/gimbal detail, secondary hardware or surface break-up; tier add-ons are simple blocks/boosters |
| Launchers | 108–288 tris box chassis/tracks/wheels; simple dark hull slab in Arctic | Not recognizable as real erector-launcher trucks, crawlers, cranes or silos; no hydraulics, stabilizers, clamps, umbilicals, track links |
| Targets | Assembled from boxes/prisms; no authored ship hull/fortress/citadel identity; destruction = 10 generic boxes | Not readable as a command ship, frozen fortress, hardened stronghold or offshore citadel; debris lacks material fidelity and secondary destruction |
| Environment/landmarks | PBR textures over 12-tri boxes / 8-sided rings; Megapolis is 1,326 flat nodes | Rich texture colors, toy silhouette; same brick-shaped cliffs/towers; no authored ship/crane/airship/maglev/bridge structure; prop repetition/material variants |
| Items/pickups/UI art | Flat UI shapes/labels; Cash Core = 8 orange/gold diamonds; simple map previews | No authored tactile hardware for core, beacon, upgrade cards, shop items, thumbnails; UI readable but not “real equipment” |
| FX/audio | Simple particle sprites + synthesized clips | Shallow launch/engine/impact/destruction presence; no layered mechanical/ambient/audio identity |
| Runtime/pipeline | Runtime geometry built in `GameBootstrap` via `ArcadeArt`; preview prefabs are generated copies; no model importer for glTF; no Blender | Replacing previews only will not change gameplay; need runtime model provider/prefab path + reproducible import/build pipeline + validator |
| Provenance | Texture provenance exists; no mesh/model manifest or placeholder validator | Need hardware manifest, third-party license evidence, source/modification/redistribution notes, category+stage-scoped validator |

---

## 5. Evidence gaps / risks to resolve at Gate 0

1. **Megapolis Atoll is locked on the current device save**; its on-device baseline is not captured. Current 16:57 generated preview is the visual reference. Human may unlock it or accept preview + Phase 0.5 device capture after unlock.
2. **Target-approach frames** are not captured for Phase 0 (screenshots are ~3 s after launch); target-flight camera testing is required in Phase 0.5.
3. **Frame timing**: OS paths remain unavailable; the new dev probe provides CPU/frame-interval p50/p90/p99 for one 10 s Desert sample, but **GPU time is unavailable**, and a 10-min thermal soak / all-stage samples still need Phase 0.5 captures. Diagnostic APK is 119.6 MB vs 103.66 MB baseline — investigate delta.
4. **Uncommitted concurrent work**: working tree contains ~3,000 modified/untracked files from the 15 Dec PBR texture pass (generated meshes/materials, shaders, new `SurfaceLibrary`/`ArcadeLook`, tests, previews). Phase 0 added dev probe `Assets/Game/Core/Phase0FrameProbe.cs` and ProjectSettings `enableFrameTimingStats: 1`; no gameplay/physics edits. Do not revert; establish a clean checkpoint/branch before Phase 0.5 asset work.
5. **Tooling**: Blender absent; no glTF importer in `Packages/manifest.json`; Unity built-in FBX import verified by minimal probe; current texture postprocessor only handles `Resources/Surfaces`. See [pipeline-proposal.md](pipeline-proposal.md).
6. **Visual-budget tension**: current APK is already 98.9 MiB with textures in `Resources`; high-detail hero geometry needs per-stage Addressables/per-asset budgets to stay ≤300 MB installed and smooth on the 6 GB / MT6785 phone.
7. **Save side effects from baseline**: baseline deployments/flights used the existing dev save. Current map was restored to Arctic Harbor and settings left unchanged; cash moved `$13,211 → $18,011` from baseline/probe flight settlements. No save file was edited directly. The connected device currently runs the 21:57 diagnostic APK (dev-only probe).

---

## 6. Phase 0 artifacts index

- [manifest.draft.json](manifest.draft.json) — **94-entry** draft hardware manifest (16 rockets, 16 launchers, 4 targets, 24 landmark groups, 2 repeat-prop groups, 8 pickups, 6 UI art entries, 18 FX/audio entries), every entry with count, dimensions, priority P0/P1/P2; **30** Phase 0.5/P0 entries.
- [art-bible.md](art-bible.md) — one-page art direction, material language and readability rules.
- [pipeline-proposal.md](pipeline-proposal.md) — verified tools/network, recommended hybrid Blender+CC0 pipeline, runtime integration and validator design.
- [budget-sheet.md](budget-sheet.md) — measured baseline and provisional thresholds for Gate 0 approval.
- [gate0-packet.md](gate0-packet.md) — supervisor packet and human decisions.
- `baseline/` extras: [frame_probe_summary.txt](baseline/frame_probe_summary.txt), [screenrecord_analysis.txt](baseline/screenrecord_analysis.txt), [fbx_import_probe.txt](baseline/fbx_import_probe.txt), [meminfo_hangar_arctic.txt](baseline/meminfo_hangar_arctic.txt), [device_probe_flight.png](baseline/device_probe_flight.png).
