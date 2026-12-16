# PHASE 1 PROMPT - Rocket Arcade Real Hardware Upgrade: Remaining Rockets, Launchers & Stage Exhaust (Arctic, Volcanic, Megapolis)

**You are the Lead Engineer & Technical Art Director continuing the approved Real Hardware Upgrade. This prompt covers PHASE 1 ONLY (Gate A foundation + Gate 1 vehicles/exhaust). Do not start Phase 2 targets, Phase 3 landmarks/environments, or Phase 4 pickups/audio/thumbnails unless they are required as minimal stubs for verification.**

**Project directory:** `D:\Android development\rocket-game-for-android` - always work in this directory even if your chat workspace points elsewhere (`C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity` is an old unrelated copy; do not edit it).
**Supervisor:** `gpt-6.3-astra` (Codex, high reasoning). Send gate packets through the environment delegate mechanism; never fabricate supervisor or human approvals. Only real Unity/device output and test logs count as evidence.

---

## 0. Read these first (in order)

1. `docs\superpowers\prompts\2026-12-15-rocket-arcade-real-hardware-master-prompt.md` - governing master prompt and guardrails.
2. `docs\real-hardware\remaining-maps-plan.md` - full rollout plan (especially sections 1-3: guardrails, Gate A foundation, and the vehicle/exhaust rows for Gates B/C/D).
3. `docs\real-hardware\phase0.5\report.md` and `docs\real-hardware\phase0.5\gate0.5-packet.md` - completed Desert Outpost vertical slice and hard-won pitfalls.
4. `docs\real-hardware\manifest.draft.json` - look at all entries where `phase == "1"` (27 entries: 12 rockets, 12 launchers, 3 `fx.exhaust.*`); budgets and dimensions are per entry.
5. `docs\real-hardware\art-bible.md`, `budget-sheet.md`, `gate0-packet.md`, `pipeline-proposal.md`.
6. Code: `Assets/Game/Core/StageDefinition.cs`, `GameBootstrap.cs`, `GameBootstrap.cs` `BuildVisuals`/`TintHardware`, `FlightEffects.cs`, `StageArt.cs`, `HardCutCourse.cs`, `DesertHardwarePresenter.cs`; `Assets/Game/Editor/HardwareBuilder.cs`, `Phase05ContentBuilder.cs`; `Tools/RealHardware/` (`blender/hardware_lib.py`, `build_desert_vehicles.py`, `build_desert_world.py`, `build_lods.py`, `collect_stats.py`, `build_phase05_artifacts.py`, `build_phase05_fx_textures.py`, `build_phase05_audio.py`, `validate_hardware.py`).

---

## 1. Where things stand

- Phase 0.5 Desert Outpost slice is complete and **technically approved by `gpt-6.3-astra` (APPROVE GATE 0.5 technical, pending human visual/play sign-off)**.
- 30/30 Desert entries implemented (29 FBX + 49 LOD FBX + UI/FX/audio artifacts); `validate_hardware.py --gate 0.5` PASS (5 negative regression cases fail as expected); EditMode **65/65**, PlayMode **37/37**, campaign **36/36**, syntax pass; final round-3 APK **130,734,242 bytes** installed on Redmi Note 8 Pro (`cmkr6px47pugmzlv`); evidence in `docs/real-hardware/phase0.5/`.
- Desert existing workflow is the template: Blender 4.5.9 headless -> original FBX (`Assets/Game/Content/Hardware/Desert/Models/...`) -> Unity wrapper prefabs/LODGroups/materials -> `StageDefinition` catalog wiring (`RocketModels[4]`, `LauncherModels[4]`, `EnvironmentHardware`) -> runtime instantiation in `GameBootstrap.BuildVisuals()` -> provenance/validator -> APK + device verification.
- For Arctic/Volcanic/Megapolis, **only rockets, launchers and stage exhaust are in scope for this prompt**. Those stages' target/landmark/environment/pickup/audio/thumbnail entries stay `legacy_placeholder` until later phases; it is expected that flight over these maps still shows legacy terrain/targets behind the new hardware rocket and launcher during Phase 1.

---

## 2. Phase 1 scope (27 manifest entries)

For each of the three stages: **4 rocket tiers + 4 launcher tiers + 1 stage exhaust FX** = 9 entries x 3 stages = **27**. No other manifest entries are required in Phase 1.

### Arctic Harbor (id 1, 2,500 m)
- `rocket.arctic_harbor.frost_pike.t0..t3` — Frost Pike, bounds approx 5.1 x 3.0 x 2.25 m. Long needle cream/titanium hard-surface hull, navy trim, swept fins, cyan leading edges, twin skid rails, pitot/RCS/antennas, canopy glass, frost/rime on shaded/trailing areas; tier hardware T1 boosters, T2 canards/wingtip pods/spine, T3 reinforced collars/armor/louvers/tail fins. 3 LODs; ≤8 material slots (7 preferred); `Nozzle anchor` contract required.
- `launcher.arctic_harbor.t0..t3` — tracked arctic crawler / icebreaker cradle launcher, envelope approx 6.5 x 4.2 x 4.5 m: wide tracks/track links/sprockets with snow-ice packing, armored hull, heated cab, crane/umbilical arm, launch rail/cradles/clamps, hydraulic rams, hazard-orange/cyan trim, lights; tier upgrades T1-T3 (armor, extra track/boom gear, gantry/umbilicals). 3 LODs; ≤6 material slots unless a measured budget amendment is recorded and approved.
- `fx.exhaust.arctic_harbor` — authored arctic exhaust particle texture(s)/tuning (cyan/white plume + frost vapor/condensation; integrate with existing `FlightEffects` stage-0..3 color/vapor hooks; do not alter physics/thrust).

### Volcanic Canyon (id 2, 4,500 m)
- `rocket.volcanic_canyon.cinder_hauler.t0..t3` — Cinder Hauler, bounds approx 5.35 x 3.5 x 2.8 m. Broadest/heaviest rocket: charcoal/heat-blackened heavy-lift hull, copper nose cap, three prominent cooling ribs/bands, amber/orange glowing vents/seams, heavy claw vanes, soot/heat discoloration around engine; tier hardware T1-T3. 3 LODs; ≤8 slots; `Nozzle anchor` contract.
- `launcher.volcanic_canyon.t0..t3` — heavy industrial crawler/erector, envelope approx 6.5 x 4.2 x 4.5 m: armored track units/vents, hydraulic struts, heat shielding, copper piping, glowing status lamps, soot/ash coating; tier upgrades. 3 LODs; ≤6 slots unless approved amendment.
- `fx.exhaust.volcanic_canyon` — authored ember/soot/orange exhaust particle texture(s)/tuning, integrated with `FlightEffects` for stage 2.

### Megapolis Atoll (id 3, 7,000 m)
- `rocket.megapolis_atoll.skyline_dart.t0..t3` — Skyline Dart, bounds approx 6.1 x 3.6 x 2.2 m. Slender graphite/teal racer hardware: long fuselage, intakes, canards, swept aft blades, low glass canopy, pinstripes, twin ion-blue exhaust hardware; tier hardware T1-T3. 3 LODs; ≤8 slots; `Nozzle anchor` contract. Note `GameBootstrap` creates a `secondExhaust` for stage id 3 - keep twin-nozzle attachment working (`FlightEffects.AttachExhaust` called for both, offset ±0.23 x).
- `launcher.megapolis_atoll.t0..t3` — city gantry launcher, envelope approx 6.5 x 4.2 x 4.5 m: steel lattice/truss tower, gantry arms/clamps/umbilicals, elevated launch cradle, hazard markings, concrete quay base, cable runs, warm/cool utility lights; tier upgrades. 3 LODs; ≤6 slots unless approved amendment.
- `fx.exhaust.megapolis_atoll` — authored twin ion-blue exhaust texture(s)/tuning/stage-3 `FlightEffects` branch; keep cosmetic Cyan exhaust override working for stage 3 too.

### Exact per-entry budgets (from manifest, verify before authoring)
- Rockets: `lods: 3`, `lod0_tris <= 45000`, `lod1_tris <= 15000`, `lod2_tris <= 5000`, `materials_max: 8`, `primary_texture_px: 2048` (reuse existing `Resources/Surfaces` PBR sets unless a new original/license-cleared set is properly imported/provenanced; prefer ≤7 slots like Desert).
- Launchers: `lods: 3`, `lod0_tris <= 40000`, `lod1_tris <= 12000`, `lod2_tris <= 4000`, `materials_max: 6` (Desert's entries were amended to 11 after measurement; do not assume new stages inherit that - either stay ≤6 or measure and record an explicit budget amendment in manifest + budget-sheet + supervisor review), `primary_texture_px: 2048`.
- `fx_audio` entries: `lods: 1`, tris/materials 0, texture budget ≤512 per sheet, original/procedural or license-cleared source; no new middleware/dependency.
- Read actual `target`/`dimensions` fields in manifest for each entry before modeling.

### Contracts that must not regress
- Do not change flight physics, controls, glide/thrust, launch position/pitch, tier thresholds, cosmetics flags, save schema, Addressable keys, HUD flow, or stage distances.
- **Nozzle anchor contract** for every rocket: `Nozzle anchor` child with local position `(0f, 0.02f, -2.97f)` and local rotation `Quaternion.Euler(0,180,0)`, forward `-Z`; root/rocket geometry oriented so nose points +Z and bounds/axis match Desert test conventions (`bounds.size.z > 5.5`, etc. per stage dimensions). `HardwareTests` tests expect the prefab bounds/orientation and LODGroup; add stage-equivalent tests rather than weakening Desert tests.
- **Independent cosmetics**: Glacier hull (bit 1) must tint the hull materials on every rocket tier, Cyan exhaust (bit 2) must work on every rocket's exhaust, Olive launcher finish (bit 4) must tint every launcher tier. Existing `GameBootstrap.TintHardware` matches material names `"Hull_Ivory"`/`"Hull_Orange"` for rockets and `"Launcher_Sand"`/`"Launcher_Olive"` for launchers and applies per-material-index property blocks. Either use those material slot names/palette for stage assets or extend tinting cleanly to stage material names while keeping Desert behavior and tests green.
- Legacy previews/formats must remain generator-reproducible: no hand-edited prefabs as only copy; `ProjectSetup`/generators/tests must continue to pass; `Nozzle anchor`/mesh names/UVs must be authored meshes (no built-in Unity primitives or legacy `ArcadeArt` box/ring stand-ins at final acceptance for these 27 entries).
- Preserve existing PBR texture pass (`Resources/Surfaces`, 50 files/53.41 MB), existing tests, and dirty tree work (do not reset/revert).

---

## 3. What to build and wire

### 3.1 Gate A foundation (minimum required for Phase 1, no Desert regressions)
Generalize only what Phase 1 needs, keeping Desert green:
1. **Content roots:** create `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/` with `Models/Vehicles`, `Models/LODs`, `Materials`, `Prefabs/Vehicles`, and stage source scripts in `Tools/RealHardware/blender/`. Keep sources under `D:\RocketHardware\source\{Arctic,Volcanic,Megapolis}\` and record SHA-256 in provenance.
2. **Blender scripts:** add stage vehicle scripts (`build_arctic_vehicles.py`, `build_volcanic_vehicles.py`, `build_megapolis_vehicles.py`) reusing `hardware_lib.py` and existing PBR surfaces; generalize `collect_stats.py` / `build_lods.py` for stage model lists/budgets (per-stage `blender-mesh-stats-<stage>.json` / `lod-mesh-stats-<stage>.json` under `docs/real-hardware/phase1/`). Remember: **Blender +X becomes Unity -X on FBX import**; author asymmetric parts accordingly and test cross-sections where relevant. Non-rocket wrapper prefabs need `localRotation = Euler(-90,0,0)`; rocket FBX exports include `Nozzle anchor`.
3. **Unity builder:** refactor/shared-extend `Assets/Game/Editor/HardwareBuilder.cs` so its material/prefab/LOD/material-remap/overlay/save helpers work per stage (`CreateMaterials(stage/palette)`, `CreatePrefab` with LODGroup, etc.) without changing `BuildDesertPhase05` behavior. Add a Phase-1 builder entry point (e.g. `HardwareBuilder.BuildPhase1Vehicles()`) that imports/remaps all 12 rocket + 12 launcher FBX/LODs, builds wrapper prefabs, captures stats/log to `docs/real-hardware/phase1/unity-build-log.txt`, and wires:
   - `Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset`
   - `Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset`
   - `Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset`
   with `RocketModels[4]` and `LauncherModels[4]` prefab references. (`StageDefinition` already has these fields; `GameBootstrap.BuildVisuals()` already instantiates them and falls back to `ArcadeArt` only when null. Do not populate environment/target/pickups/audio/thumbnail yet.)
   - Note: `ProjectSetup.GenerateStages()` may rewrite configs; check whether it preserves hardware refs and re-wire/add test if needed.
4. **Runtime exhaust FX:** extend `Assets/Game/Core/FlightEffects.cs` and texture generator (`Tools/RealHardware/build_phase05_fx_textures.py` or add `build_phase1_fx_textures.py`) to load authored textures via `Resources/Vfx/...` for stage 1/2/3 exhaust and launch vapor; keep existing Desert/FX behavior and `AttachExhaust` contract; twin exhaust for stage 3 must keep both systems working; cosmetic cyan override remains independent. Add authored PNGs under `Assets/Game/Resources/Vfx/` with proper import settings and include in provenance/validator.
5. **Provenance + validator generalization:** extend `Tools/RealHardware/build_phase05_artifacts.py` or add a phase-1 generator that writes `docs/real-hardware/phase1/provenance-<stage>.json` (or unified) and updates `docs/real-hardware/manifest.draft.json` statuses for these 27 entries to `implemented_phase1` (or an equivalent consistent implemented status) with hardwareBindings/mesh subassets/material lists/lodLevels and artifact hashes. Generalize `Tools/RealHardware/validate_hardware.py` to:
   - accept Phase 1 scope/status (`--gate 1` / stage-scoped checks) while keeping `--gate 0.5` and Desert checks green;
   - verify per-entry budgets against actual prefabs/LOD stats (count every serialized `m_Materials` slot line, not deduped GUIDs; check LOD0/1/2 tris and material counts; mesh bindings; LODGroup levels; collider-free; no legacy generated/built-in primitives);
   - verify provenance hashes for FBX/LOD/source blends/scripts/artifacts; Stage02/03/04 config references for all rocket/launcher prefab GUIDs; recomputed Phase 1 scope counts; keep live catalog/thumbnail checks for Desert; preserve all 5 existing negative regression tests and add Phase 1 negative cases (e.g., missing config prefab ref, wrong LOD count/tri budget, duplicate material slot, missing FBX hash).
6. **Tests:** add EditMode tests per stage/vehicle, e.g. `Phase1HardwareTests.cs` or extend `HardwareTests.cs`:
   - each rocket tier: prefab exists, 3 LOD renderers / LODGroup, allowed materials, material slot budget, triangle budgets, no colliders, bounds/orientation (+Z nose, expected length/width/height ranges), `Nozzle anchor` local position/rotation exact, no UV Box/Generated mesh names; cosmetics tint contract check (or property-block behavior if exposed).
   - each launcher tier: upright/seated bounds, wheels/track bottom expected relative to `LaunchPosition` (compare against Desert convention; Stage02 launch position y=9, Stage03/04 y=12; inspect legacy launcher placement and ensure hardware launcher sits correctly without changing launch transform), 3 LODs, material budget, no colliders, allowed materials.
   - config wiring for Stage02/03/04 arrays all 4 non-null rocket+launcher prefabs; `EnvironmentHardware`/audio fields remain null/legacy for now (do not break); Phase 1 scope validator; FX/resources texture existence.
   - keep existing Desert tests (65 EditMode) and PlayMode 37/37 + campaign 36/36 + syntax pass; update only intentionally.
7. **Do not** build Arctic/Volcanic/Megapolis overlays/environments/targets/pickups/ambience/thumbnails in Phase 1 - leave those `legacy_placeholder` for later prompts. When testing stages on device, expect legacy environments/targets with new hardware rockets/launchers; that's correct Phase 1 scope.

### 3.2 Visual direction & asset design (from art-bible)
- Frost Pike: sleek needle-cream/titanium, navy trim, swept fins, cyan leading edges, twin skid rails, pitot probe, frost/rime, canopy glass, cyan-white engine plume; tier hardware: boosters -> canards/wingtip pods/dorsal fairing -> reinforced collars/armor/louvers/tail fins.
- Arctic launcher: tracked crawler / icebreaker cradle: wide tracks with track links, armored hull, heated cab, crane/umbilical arm, rail clamps, hazard-orange/cyan trim, snow/ice packing; tiers add armor/boom/gantry complexity.
- Cinder Hauler: broadest/heaviest, charcoal/heat-blackened, copper nose cap, three cooling ribs/bands, glowing amber/orange vents/seams, heavy claw vanes, soot/heat staining; tiers add heavy booster/claw/armor bands.
- Volcanic launcher: heavy industrial crawler/erector: armored track units/vents, hydraulic struts, heat shielding, copper piping, glowing status lamps, soot/ash.
- Skyline Dart: slender graphite/teal racer, long fuselage, intakes, canards, swept aft blades, low canopy, pinstripes, twin ion-blue exhausts; tiers add hardware without losing sleek silhouette.
- Megapolis launcher: steel lattice/truss gantry tower, gantry arms/clamps/umbilicals, elevated cradle, hazard markings, concrete quay base, cable runs, warm/cool utility lights.
- All must read as real machines at portrait gameplay distance and use existing PBR surface families (`Ice`, `Snow`, `Painted`, `Basalt`, `CharredRock`, `LavaCrust`, `DarkSteel`, `BrushedSteel`, `Gunmetal`, `CorrugatedSteel`, `Glass`, `CityFacade`, `Concrete`) via `SurfaceLibrary` conventions; if adding new original textures, follow import/provenance contract and keep ≤ budgets; no new third-party assets without owner approval.
- Emissive material naming/keys: keep material names stable/per-stage unique and ensure allowed-material maps in validator/tests include them. Keep LOD generation and shadow policy consistent (`LOD2` shadows off etc.).

---

## 4. Verification and deliverables for Phase 1

1. **Blender:** regenerate all 12 vehicle models + LOD FBXs + stats JSON via scripts; sources `.blend` saved under D: with hashes; logs saved under `docs/real-hardware/phase1/`.
2. **Unity builder:** run batch editor build; log `unity-build-log.txt`; all 24 vehicle prefabs + materials created under stage content roots; Stage02/03/04 configs wired.
3. **Provenance + validator:** run generator then `python Tools\RealHardware\validate_hardware.py --gate 1` (new final Phase 1 mode) -> **PASS** for 27/27 Phase 1 entries + all previously implemented entries; `--gate 0.5` stays PASS; negative regression tests fail as expected; scope recomputed correctly (Phase 1 entries 27 implemented, legacy count 64-27=37 remaining).
4. **Tests:** syntax pass; EditMode all green (existing 65 + new Phase 1 tests); PlayMode 37/37; campaign 36/36. Check `ProjectSetup`/Addressables validation passes for all stages if relevant after config edits; repeat-generation check if generator touched.
5. **APK/device:** build APK via `pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor 'C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe' -Action APK`, install over save on Redmi Note 8 Pro (`adb` path `C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe`, serial `cmkr6px47pugmzlv`), capture real 1080x2340 screenshots:
   - Arctic Harbor hangar hardware Frost Pike on crawler launcher (switch via Maps; Maps tab 420,2250; DEPLOY row2 Arctic 873,911) + in-flight exhaust + Low-quality capture if practical;
   - Volcanic Canyon hangar Cinder Hauler on crawler launcher (Maps DEPLOY row3 ~row center; verify), in-flight exhaust;
   - Megapolis Atoll: **currently locked on device save** (accepted Gate 0 baseline exception). Do not change save schema; verifies via owner unlock/play or explicitly approved capture path/preview; at minimum capture real Unity hangar/preview render using hardware rocket/launcher prefabs for Megapolis if device unlock is unavailable, and state clearly what was/wasn't device-captured. Never claim device evidence that wasn't captured.
   - Temporarily expect legacy terrain/targets in flight; state that in gate packet as Phase 1 scope.
   - Capture frame timing (dev-only `Phase0FrameProbe`) if flight is practical, and memory/APK size; compare against budget sheet (APK base target ≤220 MB, 60 fps p90 aim 17 ms / p99 ≤33.3 ms; current reference numbers in Phase 0.5 report).
6. **Docs:** update `docs/real-hardware/phase1/report.md` (or gate1 packet `gate1-packet.md`), manifest statuses/counts (`phase0_5_scope` remains valid; add Phase 1 scope summary or generalized scope counters in manifest), README/budget sheet/DEVELOPMENT_STATUS/THIRD_PARTY_LICENSES as appropriate; record any budget amendments transparently (manifest `budgetAmendments` + budget sheet).
7. **Supervisor Gate 1 review:** send `gpt-6.3-astra` a compact packet: files changed, manifest excerpt/statuses (27 Phase 1 entries implemented; 37 legacy remaining), asset tri/LOD/material counts, provenance/validator outputs, tests (EditMode/PlayMode/campaign/syntax), device evidence + perf/memory/APK size, known limitations (Megapolis locked, legacy env in Phase 1), explicit Approve/Revise/Stop. Fix findings, resubmit fresh review. Request human visual/play sign-off for vehicle looks at checkpoint; do not proceed into Phase 2/3/4 work until Phase 1 has been reviewed and (if the owner is available) accepted; if continuing requires waiting, stop and hand back with clear status.

---

## 5. Tools, commands and pitfalls

- Always work in `D:\Android development\rocket-game-for-android`.
- Blender binary: `D:\Tools\blender-4.5.9-windows-x64\blender.exe` (portable 4.5.9 LTS). Editable sources: `D:\RocketHardware\source\<Stage>\`. Run `blender --background --python Tools\RealHardware\blender\<script>.py -- <args>`.
- Unity: `C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe`; helper `pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor '<unity>' -Action EditMode|PlayMode|APK`; batch `HardwareBuilder.BuildPhase1Vehicles` via `-batchmode -nographics -quit -executeMethod ... -logFile ...`. Unity batch occasionally exits `0xC0000005` after writing logs; verify outputs/logs.
- Tests: `pwsh -NoProfile -File Tools\Test-Syntax.ps1`, `pwsh -NoProfile -File Tools\Test-Campaign.ps1`; test XML in `TestResults/EditMode.xml`, `PlayMode.xml`.
- adb: `C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe`; package `com.RocketArcade.RocketArcade`; APK `Builds\Android\RocketGame-Development.apk`. UI coordinates 1080x2340: Maps tab (420,2250), Hangar tab (135,2250), Set (990,200), Maps DEPLOY buttons row1 ~ (873,577), row2 ~ (873,911), row3 ~ (873,1245), row4 ~ (873,1578) - verify by screenshot; launch (540,1515). App launches to saved current stage via `monkey -p ... -c android.intent.category.LAUNCHER 1`.
- **FBX/axis rules:** Blender +X -> Unity -X; non-rocket wrapper `localRotation = Euler(-90,0,0)`; rocket FBX carries `Nozzle anchor`; fix anchor to `(0,0.02,-2.97)` / Euler `(0,180,0)`; keep prefab root scale consistent with bounds expectations; check root bounds/orientation like Desert `HardwareTests`.
- **Cosmetics:** `GameBootstrap.TintHardware` uses property blocks per material index and matches material names; ensure Glacier (`Hull_Ivory`, `Hull_Orange`), Olive launcher (`Launcher_Sand`, `Launcher_Olive`) and Cyan exhaust still function for every new stage/tier. Avoid breaking existing Desert material names/GUIDs.
- **Validator hardening:** count every serialized `m_Materials` slot line per renderer (duplicates count), check per-entry budget from manifest, LOD tris/material counts, mesh subassets/fileIDs, LODGroup levels, allowed materials, no colliders/legacy meshes/built-in primitives, hashes for FBX+LOD+blend+scripts+artifacts, live config/StageCatalog references; never trust cached flags; add negative regression cases.
- **Do not** modify Desert approved assets/tests unless required by a shared refactor and prove no regressions; do not touch `C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity`; do not reset the dirty git tree (revert only build churn `.utmp/...` / `Assets/AddressableAssetsData/Android/addressables_content_state.bin` if needed).
- **Scope discipline:** Phase 1 = 27 entries only (12 rockets + 12 launchers + 3 exhaust FX). Leave `pickup`, targets, landmarks, environments, audio ambience, thumbnails, and other legacy entries as `legacy_placeholder` for Phase 2-4. Don't claim all maps are complete after Phase 1.

---

## 6. Start now

1. Read the docs in section 0; inspect `git status` (preserve dirty work) and run the Phase 0.5 baseline (`validate_hardware.py --gate 0.5`, syntax/EditMode/PlayMode if needed) to confirm the starting state.
2. Plan the Phase 1 foundation + Arctic/Frost Pike and launcher first, then Volcanic, then Megapolis; use the same scripted Blender -> Unity FBX/prefab -> provenance/validator -> device workflow proven on Desert.
3. Deliver all 27 Phase 1 entries, generalized checker/tests, device/preview evidence, and a Gate 1 packet to `gpt-6.3-astra`; fix findings and resubmit. Do not start Phase 2+ assets.

Begin by briefly confirming your understanding, then start Gate A foundation and Arctic Harbor vehicles.
