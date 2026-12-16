# PHASE 2 PROMPT - Rocket Arcade Real Hardware Upgrade: Remaining Targets, Beacons & Destruction (Arctic, Volcanic, Megapolis)

**You are the Lead Engineer & Technical Art Director continuing the approved Real Hardware Upgrade. This prompt covers PHASE 2 ONLY: the three remaining capital targets + their integrated beacon assemblies + authored debris/destruction visuals. Do not start Phase 3 landmarks/environments or Phase 4 pickups/audio/thumbnails unless something is strictly required to verify Phase 2.**

**Project directory:** `D:\Android development\rocket-game-for-android` - always work in this directory even if your chat workspace points elsewhere (`C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity` is an old unrelated copy; do not edit it).
**Supervisor:** `gpt-6.3-astra` (Codex, high reasoning). Send compact gate packets through the environment delegate mechanism; never fabricate supervisor or human approvals. Only real Unity/device outputs, tests and measured evidence count.

---

## 0. Read these first (in order)

1. `docs\superpowers\prompts\2026-12-15-rocket-arcade-real-hardware-master-prompt.md` - governing master prompt/guardrails.
2. `docs\superpowers\prompts\2026-12-16-rocket-arcade-phase1-prompt.md` - prior phase scope/pipeline context (Phase 2 assumes Phase 1 completed).
3. `docs\real-hardware\remaining-maps-plan.md` - full rollout plan (guardrails, section 2 pipeline, Gate A/C/D target rows, device checklist, pitfalls).
4. `docs\real-hardware\phase0.5\report.md` and `gate0.5-packet.md` - Desert Outpost slice, Coastal Command Ship/debris/presenter precedent, and pitfalls.
5. `docs\real-hardware\manifest.draft.json` - focus on entries with `phase == "2"`: exactly **6 entries**:
   - `target.arctic_harbor.icebound_fortress`
   - `target.volcanic_canyon.magma_stronghold`
   - `target.megapolis_atoll.offshore_command_citadel`
   - `pickup.target_beacon.arctic_harbor`
   - `pickup.target_beacon.volcanic_canyon`
   - `pickup.target_beacon.megapolis_atoll`
6. `docs\real-hardware\art-bible.md`, `budget-sheet.md`, `gate0-packet.md`, `pipeline-proposal.md`.
7. Code: `Assets/Game/Core/StageArt.cs` (`Populate`, `Fortress`, `Beacon` is in `HardCutCourse.Beacon`), `HardCutCourse.cs` (`Beacon`, stage target placement), `StageWorld.cs` (`Target`, `Debris`, `IsTarget`), `GameBootstrap.cs` (`LoadStage`, `HandleImpact`, `ShowReward` debris animation, `BuildVisuals`), `DesertHardwarePresenter.cs`; `Assets/Game/Editor/HardwareBuilder.cs`, `Phase05ContentBuilder.cs`; `Tools/RealHardware/` (`blender/hardware_lib.py`, `build_desert_vehicles.py` target/debris builders, `build_lods.py`, `collect_stats.py`, provenance/validator scripts).

---

## 1. Prerequisite check (do this first)

- Check `manifest.draft.json` statuses and validator. Phase 2 assumes **Phase 1 is complete**: 27 phase-1 entries (`rocket.*`, `launcher.*`, `fx.exhaust.*` for Arctic/Volcanic/Megapolis) implemented and `validate_hardware.py --gate 1` PASS, with the generalized stage vehicle builder/config wiring in place.
- If Phase 1 is not complete, tell the owner and run the Phase 1 prompt first (or confirm the foundation exists); do not silently overwrite/regress approved Phase 1 or Desert assets.
- Baseline checks to confirm starting state: `python Tools\RealHardware\validate_hardware.py --gate 0.5` (or `--gate 1` if present), `Tools\Test-Syntax.ps1`, EditMode/PlayMode/campaign as needed. Preserve the dirty git tree; never reset/revert user work.

---

## 2. Phase 2 scope (6 manifest entries + authored debris visuals)

### 2.1 Targets + destruction
1. **`target.arctic_harbor.icebound_fortress`** — Arctic Harbor (stage id 1, Distance 2500 m, hitbox `70x42x51` centred on `StageDefinition.TargetPosition = (0, TargetHeight=24, 2500)`).
   - Design (art-bible): fortified arctic command base on rock/ice shelf: layered concrete/steel bastions, ice-encrusted sea walls, radar/comm arrays, snow-covered roofs, warm/cool windows, armored gates, tower/mast structure; gold command beacon (Arctic target beacon is **gold**).
   - Authored debris: ice-encrusted concrete/steel chunks, roof/antenna pieces, wall slabs sized for the existing `ShowReward` descent/rotation animation.
2. **`target.volcanic_canyon.magma_stronghold`** — Volcanic Canyon (id 2, Distance 4500 m, same `70x42x51` hitbox at `(0,24,4500)`).
   - Design: hardened volcanic bunker/fortress built into basalt: thick sloped concrete walls, steel shutters, cooling vents with ember glow, sensor/antenna array, lava-lit cracks, basalt buttresses; **cyan-white command beacon** (stage-specific exception; must contrast orange lava, route markers and warning accents).
   - Debris: basalt/concrete/steel chunks with ember/smoke character.
3. **`target.megapolis_atoll.offshore_command_citadel`** — Megapolis Atoll (id 3, Distance 7000 m, same `70x42x51` hitbox at `(0,24,7000)`, behind Bridge 6 at 6760 m → ~240 m open approach).
   - Design: fortified offshore platform/citadel: layered concrete/steel podium, command tower, helipad/antenna masts, defensive emplacements, window lights, bridge links, roof/mechanical details; **gold command beacon** readable against dusk skyline.
   - Debris: platform/tower concrete, steel truss, antenna chunks.

### 2.2 Integrated target beacon entries
- `pickup.target_beacon.arctic_harbor` (gold), `pickup.target_beacon.volcanic_canyon` (cyan-white), `pickup.target_beacon.megapolis_atoll` (gold): authored mast/lamp/housing assembly integrated into each target prefab so the beacon is visible at final 80-120 m approach and survives Low quality (target is under `world.Target`, not `Details`).
- Follow Desert precedent: Desert's `pickup.target_beacon.desert_outpost` is bound to the CoastalCommandShip prefab with a documented budget amendment inheriting `target_capital` profile. Either do the same documented reconciliation for the three new beacon entries (manifest `budgetAmendments` + budget sheet) and bind them to the target prefabs, or provide separately validated beacon sub-prefabs while keeping them visually integrated in the target prefab. Whichever you choose must be consistent across all three and pass the validator.

### 2.3 Budgets (verify exact manifest fields before authoring)
- Target entries `target_capital`: `lods: 3`, `lod0_tris <= 90000`, `lod1_tris <= 30000`, `lod2_tris <= 8000`, `materials_max: 8`, `primary_texture_px: 2048`, `shadow_lod_max: 1`.
- Target beacon entries currently have pickup-profile budgets (`lods: 2`, `lod0_tris <= 8000`, `lod1_tris <= 1500`, `materials_max: 3`); since the beacon is part of the ~90k/8-mat target prefab (Desert precedent), explicitly record the budget amendment in manifest `budgetAmendments` + budget sheet + supervisor packet rather than hiding it. If you instead author separate small beacon prefabs, respect those pickup budgets.
- Debris prefabs are part of each `target.*` entry (bind target + debris prefabs under the target entry like Desert's `target.desert_outpost.coastal_command_ship` binding of `CoastalCommandShip` + `CommandShipDebris`); no separate manifest entry, low tri count, materials subset of allowed palette, 3 LODs if bound under target entry (validator requires prefab LOD count == target entry `lods`).
- Preserve original/license-cleared only; reuse existing `Resources/Surfaces` PBR sets (`Concrete`, `Ice`, `Snow`, `Basalt`, `CharredRock`, `LavaCrust`, `DarkSteel`, `BrushedSteel`, `Gunmetal`, `CorrugatedSteel`, `Painted`, `Glass`, `CityFacade`) with stage palettes; ≤8 material slots per target prefab/debris; no new third-party textures/assets without owner approval/new provenance. New textures if any must be original and follow import/provenance contract (hero ≤2048, else ≤1024/512).

---

## 3. Contracts that must not regress

- **Gameplay/hitbox/layout**: do not move `StageDefinition.TargetPosition`, target hitbox size `70x42x51`, `world.Target` transform, or any collider; `StageWorld.Target`/`Debris`/`IsTarget(collider)` contract stays; `GameBootstrap.HandleImpact` victory branch (`loader.World.Target.gameObject.SetActive(false)`, `Debris` active + localPosition/rotation, `Time.timeScale=.38`, `ShowReward` descent duration/rotation) untouched. Hardware target/debris prefabs must be collider-free; legacy hitbox stays on `world.Target`.
- **Fit/coverage**: hardware target visual should fill the existing hitbox envelope so the player does not hit empty air: target geometric extents should be approximately `35 m` half-width (x), `21 m` half-height (y local around `world.Target`), `25.5 m` half-length (z), with beacon/mast reaching near hitbox top; verify exact expected envelope and renderer bounds vs hitbox/legacy `Fortress` geometry (`Fortress plinth` 70x12x53 at local y-12, command hall 45x27x34, bastions 16x33x42 at x±29, crowns, beacon mast/beam under world.Target). Use tolerances consistent with Desert's `CommandShipFitsExistingHitboxEnvelopeAndKeepsBeacon` test; target prefab must fit `world.Target` at local (0,0,0), no gameplay collider.
- **Beacon colors/readability**: Arctic gold; Volcanic **cyan-white** (never gold); Megapolis gold. Beacon material/mast/beam visible in final approach & Low quality.
- **No physics/controls/glide/thrust/tier/cosmetics/save/HUD changes; no Desert regressions.**
- **Low quality**: `StageWorld.Details` visibility rules preserved; hardware target is under `world.Target` (visible in Low quality); don't rely on post-processing for silhouette/beacon readability.
- **Preserve existing textures/tests/dirty work; no new Unity packages; tools/downloads on D:; editable `.blend` sources on D: under `D:\RocketHardware\source\<Stage>\` with SHA-256 in provenance.**

---

## 4. What to build and wire

### 4.1 Blender authoring
- Add stage target/debris scripts (e.g. extend `build_arctic_world.py`/new `build_arctic_targets.py`, same for Volcanic/Megapolis) reusing `hardware_lib.py` and existing PBR families. Author detailed, believable hardware structures using original geometry (lofted/beveled forms, concrete panels, steel trusses/doors/vents, rails/ladders/hatches, radar/antenna arrays, windows/beacons, ice/snow/soot/ember/lit-window details) with world-metre UV box projection (`join()`).
- Output FBXs under `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/Models/Targets/`:
  - `IceboundFortress.fbx`, `IceboundFortressDebris.fbx`
  - `MagmaStronghold.fbx`, `MagmaStrongholdDebris.fbx`
  - `OffshoreCommandCitadel.fbx`, `OffshoreCommandCitadelDebris.fbx`
  - Save `.blend` sources under `D:\RocketHardware\source\{Arctic,Volcanic,Megapolis}\`.
- Keep target single joined FBX with ≤8 material slots (or multiple renderers if needed but wrapper/test expects budget; Desert uses single MeshRenderer with material slots; validator scans mesh refs/material slots). Run `collect_stats.py`/`build_lods.py` generalized for stage targets/debris budgets (3 LODs: LOD0/LOD1/LOD2, LOD2 shadow off; debris small tri counts, 3 LODs to satisfy target entry binding).
- **FBX axis reminder**: Blender +X maps to Unity -X; non-rocket wrapper prefabs need `localRotation = Euler(-90,0,0)`. Check symmetric composition/bounds and asymmetric details (antenna/masts/beacon) explicitly; add orientation/beacon position tests. No `Nozzle anchor` needed for targets (non-rocket).
- Primary beacon should be distinct material slots (e.g. `Emit_Gold` / cyan-white emissive `Emit_CyanWhite` or stage-equivalent) with intensity tuned so it reads as colored, not clipped white under bloom (see Desert Emit_Gold 2.8 intensity lesson). Ensure target + debris material names are in the validator allowed-material map.

### 4.2 Unity builder & runtime presenter
- Generalize/extend `HardwareBuilder` (from Phase 1 foundation) with a `BuildPhase2Targets()` entry point:
  - import/remap target + debris FBXs and LODs; create wrapper prefabs under `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/Prefabs/Targets/{IceboundFortress,MagmaStronghold,OffshoreCommandCitadel}{,_Debris}.prefab` with LODGroups (3 LODs), root wrapper scale/axes consistent with tests; reuse/create stage materials under stage `Materials/`.
  - build per-stage overlay/presenter prefab under `Assets/Game/Content/Hardware/<Stage>/Prefabs/Environment/<Stage>HardwareOverlay.prefab`, or equivalent minimal overlay, containing a collider-free presenter component with `targetPrefab`, `debrisPrefab` references (and future Phase 3 environment fields null/empty until Phase 3). Wire each stage config's `EnvironmentHardware` to its overlay prefab.
  - **Presenter behavior for Phase 2**: either generalize `DesertHardwarePresenter` carefully without changing Desert behavior, or create `StageHardwarePresenter` for non-Desert stages. It must:
    * disable legacy **target and debris renderers only** (`Renderer` under `world.Target` and `world.Debris`) — do NOT hide the rest of the legacy environment/water/apron/routes/hazards yet (Phase 3 will replace landmarks/environment; Desert presenter's hide-everything-except-whitelist behavior would blank the map if used as-is on Arctic/Volcanic/Megapolis).
    * instantiate hardware target prefab under `world.Target` local position/rotation zero and hardware debris prefab under `world.Debris` local zero; preserve `world.Target`/`world.Debris` transforms and collider/hazard/route helpers; no colliders on overlay/prefabs.
    * Leave legacy Cash Core, route guides, landmarks/targets of other stages, audio/UI untouched in Phase 2; Desert's overlay/presenter/core synchronization remains unchanged and all Desert tests green.
    * Check `Start`/`Apply` ordering in `GameBootstrap.LoadStage` (`Instantiate(stage.EnvironmentHardware, loader.World.transform)` happens after stage load and before Park; `StageWorld` references exist on generated scene root). Ensure no duplicate instantiation across reloads/retries and no errors when `EnvironmentHardware` instantiated for stages 2-4.
  - Verify `Stage04_MegapolisAtoll` runtime target placement: TargetPosition (0,24,7000), hitbox BoxCollider local centered; presenter hides legacy Fortress + Beacon renderers (all under `world.Target`) and shows hardware citadel/beacon; legacy debris hidden and hardware debris shown only on victory.
- **Destruction/VFX/audio**: `FlightEffects.Destruction`/`Burst` already run on any victory (`GameBootstrap.HandleImpact` calls `effects.Destruction` for stage target + `World.Debris` descends). Verify on all three stages; adapt smoke/dust palette per stage if needed inside existing effect system (e.g., arctic icy vapor/dust, volcanic ember/soot, megapolis dust/debris) without changing particle budgets/physics; do not add unmanifested hero geometry. Optional stage-specific audio is Phase 4; keep existing `Impact`/stage cue behavior.

### 4.3 Manifest, provenance, validator, tests
- Update manifest via generator (extend `build_phase05_artifacts.py` or add phase-2 generator):
  - set the 3 target entries and 3 target_beacon entries to `implemented_phase2` (consistent status convention with Phase 1; validator must accept all implemented statuses and gate modes);
  - hardwareBindings for target entries: `[fortressPrefab, debrisPrefab]` with prefab paths, GUIDs, meshSubassets (fileIDs + FBX GUIDs), materials, lodLevels; target_beacon entries: bind to target prefab (with budget amendment to target_capital profile like Desert) or standalone beacon prefabs; record `budgetAmendments` when applicable.
  - provenance under `docs/real-hardware/phase2/provenance-<stage>.json` or unified phase2 file with FBX/LOD/source `.blend`/script hashes, prefab/material bindings, allowed materials, LOD stats, artifact/overlay hashes, Stage02/03/04 config wiring + hash.
  - Ensure `docs/real-hardware/phase2/` contains builder log, stats JSONs, gate packet.
- Generalize `validate_hardware.py` support for `--gate 2` (cumulative: Phase 0.5 + Phase 1 + Phase 2 implemented; remaining legacy = Phase 3 27 + Phase 4 4 = 31 if Phase 1 complete). Keep `--gate 0.5` and `--gate 1` logic green; verify all per-entry budgets, serialized material slot counting, LOD counts/tris/materials, mesh bindings, collider-free/no legacy names, live config & thumbnail checks, artifact hashes, recomputed scope; extend negative regression tests (at least: target LOD2 tri budget violation, duplicate material slot, wrong hitbox/prefab binding or missing target config ref, stale scope/pending mismatch) in `validator-negative-test.txt`/phase2 equivalent.
- Add EditMode tests (e.g. `Phase2HardwareTests.cs` or extend `HardwareTests.cs`):
  - each target prefab: exists, 3 LODs/LODGroup, allowed materials, material slot count ≤8, tri budgets LOD0/1/2 ≤90k/30k/8k, no colliders, no legacy `Generated_`/`UV Box` names or built-in primitives, bounds fit existing target hitbox envelope (70x42x51: extents x≤35.x, z≤25.5.x tolerance, height fits envelope, structure covers hitbox; beacon top); beacon material present and color-specific (Arctic gold, Volcanic cyan-white/emissive distinct from gold, Megapolis gold); beacon recognizable/emissive.
  - debris prefabs: 3 LODs, budget/materials allowed, no colliders, reasonable chunk bounds within target volume.
  - Stage02/03/04 configs: `EnvironmentHardware` wired to stage overlay/presenter, presenter targetPrefab/debrisPrefab not null and bound prefabs; Desert config/presenter unchanged; overlay has no colliders.
  - runtime presenter test (EditMode instantiating stage legacy env + overlay or PlayMode): legacy renderers under `world.Target`/`Debris` disabled, other environment renderers still enabled (for Phase 2), hardware target/debris instantiated under Target/Debris, `IsTarget` hitbox still resolves, target/debris activation contract on victory works; legacy target renderer disabled in Low quality too (not under Details).
  - Existing 65+ EditMode tests, PlayMode 37/37, campaign 36/36, syntax pass remain green; update tests only intentionally.

---

## 5. Verification and deliverables for Phase 2

1. **Authoring/provenance:** Blender scripts rerunnable; FBX/LOD/stats/provenance generated; sources saved on D:; logs under `docs/real-hardware/phase2/`.
2. **Unity build:** builder run log; prefabs/materials/overlays created; Stage02/03/04 configs have `EnvironmentHardware` wired; verify `--gate 2` (new), `--gate 1`/`--gate 0.5` still PASS; negative regression tests fail as expected; scope counts recomputed (remaining legacy = 31 if Phase 1 complete).
3. **Tests:** syntax, EditMode (existing + new Phase 2 tests), PlayMode 37/37, campaign 36/36; Addressables/Validate Project if configs changed; repeat-generation check if generator touched.
4. **APK/device:**
   - Build APK with `pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor 'C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe' -Action APK`; install over existing save on Redmi Note 8 Pro (`adb` `C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe`, serial `cmkr6px47pugmzlv`, package `com.RocketArcade.RocketArcade`).
   - Capture 1080x2340 real-device screenshots: Arctic/Volcanic target approach (final 80-120 m) and victory/destruction (target hardware + debris/effects), Low-quality approach capture, plus hangar if useful. Use actual gameplay (Maps DEPLOY row2 Arctic / row3 Volcanic; frozen probe/coordinates as in Phase 1 prompt; do not change physics or saves). If Megapolis is still locked on the dev save (accepted Gate 0 baseline exception), do not change save schema: request owner unlock/play or explicitly approved capture path; at minimum produce graphics-enabled Unity in-scene captures of the Megapolis citadel/beacon using the real prefab/overlay, clearly label them as Unity renders (not device captures), and mark Megapolis device verification pending owner unlock in the gate packet.
   - Log frame probe/memory if capture is practical; record exact APK bytes; no Unity exceptions/NullReference.
   - Remember legacy environment/landmarks/cash cores/ambience/thumbnails remain legacy in Phase 2 - expected; only target/debris/beacon should be hardware. State clearly in evidence.
5. **Docs/report:** `docs/real-hardware/phase2/report.md` + `gate2-packet.md`; update manifest/README/DEVELOPMENT_STATUS/budget-sheet/THIRD_PARTY_LICENSES as needed; record budget amendments; ensure all image/doc links valid.
6. **Supervisor Gate 2:** send `gpt-6.3-astra` a compact packet: changed files, manifest statuses/counts (Phase 2 6 entries implemented; 31 legacy remain if Phase 1 done), tri/LOD/material stats, provenance/validator output & negative tests, test results, device screenshots/captures + perf/memory/APK bytes, known limitations (Megapolis lock, legacy env pending Phase 3), explicit Approve/Revise/Stop. Fix findings and request a fresh review. Request human visual/play sign-off for targets/beacons; do not start Phase 3/4 until Phase 2 reviewed (or hand back with clear status if waiting).

---

## 6. Tools, commands and pitfalls

- Work only in `D:\Android development\rocket-game-for-android`; never touch `C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity`; preserve dirty tree (revert only build churn `.utmp/...`/`Assets/AddressableAssetsData/Android/addressables_content_state.bin` if needed).
- Blender `D:\Tools\blender-4.5.9-windows-x64\blender.exe`; sources `D:\RocketHardware\source\<Stage>\`; scripts `Tools\RealHardware\blender\`. Run `--background --python ... -- args`.
- Unity `C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe`; batch `-batchmode -nographics -quit -executeMethod ... -logFile ...`; graphics-enabled batch (no `-nographics`) for previews; known occasional shutdown `0xC0000005` after logs are written.
- adb/ui coords 1080x2340: Maps tab (420,2250), Hangar (135,2250), Set (990,200), Maps rows DEPLOY ~ (873,577) row1, (873,911) row2 Arctic, (873,1245) row3 Volcanic, (873,1578) row4 Megapolis (Megapolis currently locked); launch button (540,1515).
- **FBX pitfalls:** Blender +X → Unity −X; non-rocket prefab wrapper `-90 X`; check asymmetric beacon/masts against bounds; LOD prefabs need 3 LOD levels for target entry binding; count every serialized `m_Materials` slot line (duplicates count).
- **Do not** hide the whole legacy environment on Arctic/Volcanic/Megapolis in Phase 2 presenter: only hide legacy target/debris renderers, leave water/apron/routes/hazards/landmarks/cash cores visible until Phase 3/4. Do not repurpose Desert's hide-except-whitelist presenter blindly on other stages.
- **Target hitbox truth:** `StageWorld.Target` transform = `TargetPosition`; `StageArt.Populate` adds `BoxCollider` size 70x42x51 for non-Desert; `IsTarget` checks `collider.transform.IsChildOf(Target)`; legacy target children include Fortress geometry + HardCutCourse.Beacon mast/lens/beam/windows under `world.Target`. Hardware target must sit under `world.Target` local zero, collider-free, hitting target still triggers `HandleImpact` victory (keep collider untouched).
- **Legacy debris:** `world.Debris` group at `TargetPosition` holds legacy broken boxes; `HandleImpact` activates Debris and `ShowReward` animates its localPosition down (desert descent 19, arctic 9, volcanic 13, megapolis 26) + rotation; hardware debris under `world.Debris` local zero will inherit this automatically—test victory flow.
- **Scope discipline:** Phase 2 = the 6 manifest phase-2 entries + their authored debris/destruction visuals + presenter/overlay target wiring. Leave cash cores, landmarks, environments, ambience, thumbnails, `audio.ui_pickup` as `legacy_placeholder` for Phase 3/4. Do not claim remaining maps complete after Phase 2.

---

## 7. Start now

1. Read section 0 docs; check Phase 1 prerequisite status and baseline validator/tests; confirm Manifest phase-2 entries and APIs.
2. Implement Phase 2 foundation: generalized target/debris builder + phase2 provenance/validator gate + tests; then author Arctic Icebound Fortress/beacon/debris and wire its overlay/presenter; then Volcanic Magma Stronghold (cyan-white beacon); then Megapolis Offshore Command Citadel (gold beacon).
3. Run all verification, build/install APK, gather real evidence (or clearly documented Unity captures for locked Megapolis), and send Gate 2 packet to `gpt-6.3-astra`; fix findings and resubmit. Do not start Phase 3+ assets.

Begin by briefly confirming your understanding and the Phase 1 prerequisite state, then start Phase 2 implementation.
