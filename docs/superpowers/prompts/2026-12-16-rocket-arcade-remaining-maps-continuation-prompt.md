# CONTINUATION PROMPT - Rocket Arcade Real Hardware Upgrade: Remaining Maps (Arctic Harbor, Volcanic Canyon, Megapolis Atoll)

**You are the Lead Engineer & Technical Art Director continuing the approved Real Hardware Upgrade.**
**Project directory:** `D:\Android development\rocket-game-for-android` (always work in this directory even if your chat workspace points somewhere else; `C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity` is an old unrelated copy - do not edit it).
**Supervisor:** `gpt-6.3-astra` (Codex, high reasoning). It reviews every gate via the environment delegate mechanism; never fabricate supervisor or human approvals. Real device/Unity evidence only.

---

## 0. Read these first (in order)

1. `D:\Android development\rocket-game-for-android\docs\superpowers\prompts\2026-12-15-rocket-arcade-real-hardware-master-prompt.md` - governing master prompt and guardrails.
2. `D:\Android development\rocket-game-for-android\docs\real-hardware\remaining-maps-plan.md` - the approved execution plan you are now implementing.
3. `D:\Android development\rocket-game-for-android\docs\real-hardware\phase0.5\report.md` and `gate0.5-packet.md` - what was delivered and verified for Desert Outpost, including pitfalls.
4. `D:\Android development\rocket-game-for-android\docs\real-hardware\manifest.draft.json` - 94-entry manifest; **64 entries remain `legacy_placeholder`** (Arctic 22, Volcanic 20, Megapolis 21, shared 1). Budgets are per entry.
5. `docs\real-hardware\art-bible.md`, `budget-sheet.md`, `gate0-packet.md`, `pipeline-proposal.md`, `README.md`.
6. Code to know before editing: `Assets/Game/Core/StageDefinition.cs`, `GameBootstrap.cs`, `StageArt.cs`, `HardCutCourse.cs`, `StageWorld.cs`, `FlightEffects.cs`, `ArcadeAudio.cs`, `ArcadeUI.cs`, `DesertHardwarePresenter.cs`; `Assets/Game/Editor/HardwareBuilder.cs`, `Phase05ContentBuilder.cs`, `Phase05AlignmentProbe.cs`, `Phase05WreckProbe.cs`; `Tools/RealHardware/` (`blender/hardware_lib.py`, `build_desert_vehicles.py`, `build_desert_world.py`, `build_lods.py`, `collect_stats.py`, `build_phase05_artifacts.py`, `build_phase05_audio.py`, `build_phase05_fx_textures.py`, `validate_hardware.py`, `analyze_soak.py`).

---

## 1. Where things stand

- **Phase 0.5 Desert Outpost vertical slice is complete and technically approved by `gpt-6.3-astra`: APPROVE GATE 0.5 (technical, pending human visual/play sign-off).**
- 30/30 Phase 0.5 entries implemented: Dune Runner T0-3, desert erector launchers T0-3, Coastal Command Ship + debris, rocks/arches/needle/teeth/cliffs, 3 wrecks (including tall mast/sail wreck), launch site/radar/lookouts/base props, Cash Core; Unity-rendered UI upgrade/shop icons + hardware map thumbnail; authored VFX textures/particles; original procedural audio engine/servo/impact/ambience. 29 FBX + 49 LOD FBX + LODGroups.
- Current gates: `validate_hardware.py --gate 0.5` PASS (5 negative regressions fail as intended), EditMode **65/65**, PlayMode **37/37**, campaign **36/36**, syntax pass. Final round-3 APK **130,734,242 bytes** installed on Redmi Note 8 Pro (`cmkr6px47pugmzlv`, 1080x2340, API 36); evidence in `docs/real-hardware/phase0.5/`.
- **Owner instruction now:** the remaining three maps were not upgraded in Phase 0.5; build them to the same authored-hardware standard. A plan and this continuation prompt were created for handoff. The owner may still owe Desert visual/play sign-off; request it at a convenient checkpoint, never fake it.

---

## 2. Mission and guardrails

Close all **64 remaining manifest entries** with original/license-cleared hardware, zero unapproved placeholders at final Gate 5, while preserving gameplay, physics, hitboxes, hazard timing, save schema, progression, the existing PBR texture pass, Addressables keys, existing tests, and all uncommitted work.

**Non-negotiable:**
- Do **not** change flight physics/controls/glide/thrust/balance/HUD flow, stage layouts, collider footprints, target hitboxes, route guides, moving-hazard paths/timings/warnings, save schema or campaign rules. Preserve prior fixes (true target-distance HUD, auto-return, hangar summary, RETRY, joystick modes, route guides).
- Keep legacy colliders, route markers, hazard `CourseHazard` bodies and target hitboxes untouched; hardware overlays hide legacy renderers only and fit replacement silhouettes to legacy colliders. Moving hazards (Volcanic geysers, Megapolis airship/maglev) keep colliders/timing on legacy bodies; only their visuals are synced to hardware.
- Reuse existing `Resources/Surfaces` PBR textures (ambientCG CC0 + original procedural); no new third-party assets/paid packs/new Unity packages unless owner explicitly approves. Tools/downloads go on D:. Editable `.blend` sources stay on D: under `D:\RocketHardware\source\<Stage>` with SHA-256 in provenance.
- Reproducible scripted generation, no hand-edited scenes as only copy. No fake evidence; only Unity/device captures, tests and measured performance count.
- Tree is heavily dirty (texture pass + Phase 0/0.5). Never reset/revert user work; revert only build-only churn (`.utmp/...`, `Assets/AddressableAssetsData/Android/addressables_content_state.bin`) if needed.

---

## 3. How to execute

Follow `docs/real-hardware/remaining-maps-plan.md` in this order, sending `gpt-6.3-astra` a compact gate packet (files changed, manifest excerpt/status, tri/LOD/material budgets, provenance, test outputs, validator pass/negative tests, APK size, device screenshots/perf/memory/thermals, unresolved risks, explicit Approve/Revise/Stop):

1. **Gate A - Foundation:** generalize the pipeline without regressing Desert:
   - stage-aware HardwareBuilder/prefab/LOD/material helpers; content roots `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}`;
   - generic runtime overlay presenter (or extended Desert presenter) with moving-hazard sync support and no colliders; preserve whitelist helpers (`Open water`/`Lava basin`, `Launch apron`, `Painted apron stripe`, route guides);
   - stage-aware LOD/stats scripts, provenance generator + validator (`--gate 1..5`, per-entry budgets, actual serialized material-slot counting, LOD tri/material checks, live config/catalog/thumbnail checks, recomputed scope, negative regression tests);
   - generalize preview/thumbnail renderer, FX texture and audio generators;
   - verify Desert tests/validator remain green.
2. **Gate B - Arctic Harbor (22 entries):** Frost Pike T0-3; tracked arctic crawler/icebreaker launcher T0-3; `fx.exhaust.arctic_harbor`; Icebound Fortress (hitbox `70x42x51` at (0,24,2500)) + gold beacon + debris; ice needles (3), slalom icebergs (6), calving ice arch (gate z1360 w102 clr62 d19; keep `Calving chunks` hazard collider/timing), frozen trawler (asymmetric mast/sail - cross-section tests), twin bergs (2), guide buoys (4: 2 course buoys + 2 HarborBeacons), arctic launch environment/ice cliffs; `fx.ice_calving`; `audio.ambience.arctic_harbor`; arctic Cash Core; arctic map thumbnail.
3. **Gate C - Volcanic Canyon (20 entries):** Cinder Hauler T0-3; industrial crawler erector T0-3; `fx.exhaust.volcanic_canyon`; Magma Stronghold (`70x42x51` at (0,24,4500)) with **cyan-white beacon** + debris; 5 basalt arches, 5 basalt teeth, Volcanic Plug/lava tunnel + peaks, 3 geysers (moving hazard sync), volcanic launch environment/cliffs; `fx.lava_geyser`; `audio.ambience.volcanic_canyon`; volcanic Cash Core; volcanic map thumbnail.
4. **Gate D - Megapolis Atoll (21 entries):** Skyline Dart T0-3 (twin ion exhaust); city gantry launcher T0-3; `fx.exhaust.megapolis_atoll`; Offshore Command Citadel (`70x42x51` at (0,24,7000)) + gold beacon + debris; cargo ship + gantry crane at z450; 6 bridge decks + 2 skybridges (incl. solid Downtown cyan sign box); 5 skyline/quay districts + city launch environment/backdrop; airship & maglev moving hazards synced to legacy bodies; megapolis Cash Core; `audio.ambience.megapolis_atoll`; megapolis map thumbnail. **Megapolis is locked on the current device save** - ask owner to unlock/play or explicitly approve a dev-only capture path; do not alter save schema.
5. **Gate E - Shared + hardening / Gate 5:** implement `audio.ui_pickup` hooked to Cash Core collection without gameplay changes; final validator mode requires **94/94 entries implemented, 0 legacy placeholders, 0 legacy exemptions**; all tests; rebuild/install APK; verify all 4 stages on device (hangar, flight corridors, targets/victory/destruction, Low quality, maps/shop UI, stage transitions incl. Megapolis); AUTO 60 fps and LOW 30 fps (10 s/two full windows) probe; 10-min thermal soak with minute-by-minute thermals; 20-transition memory test; Addressables validation/repeat-generation stability; APK size/memory within budgets; update docs/reports/README/THIRD_PARTY_LICENSES; supervisor Gate 5 + real human playtest sign-off.

Gate packets: after supervisor technical approval you may continue; request human visual/play sign-off at map-complete checkpoints and final Gate 5, but never wait idly if the owner is unavailable - flag the pending approval clearly and proceed with technical work that does not depend on it (except don't claim gate closed).

---

## 4. Current tools / commands / known pitfalls

- Blender: `D:\Tools\blender-4.5.9-windows-x64\blender.exe`; source `.blend` root `D:\RocketHardware\source\`; scripts under `Tools/RealHardware/blender/`. Run headless `--background --python ... -- <args>`.
- Unity: `C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe`; helper `pwsh -NoProfile -File Tools\Unity-Project.ps1 -Editor '<path>' -Action EditMode|PlayMode|APK`; graphics-enabled batch (`-batchmode -quit`, without `-nographics`) needed for UI/thumbnail rendering. Batch shutdown occasionally exits `0xC0000005` after writing logs; verify outputs.
- Tests: `pwsh -NoProfile -File Tools\Test-Syntax.ps1`, `pwsh -NoProfile -File Tools\Test-Campaign.ps1`; XML results in `TestResults/EditMode.xml`, `TestResults/PlayMode.xml`.
- adb: `C:\Users\rockz\AppData\Local\Android\Sdk\platform-tools\adb.exe`; device serial `cmkr6px47pugmzlv`; package `com.RocketArcade.RocketArcade`; APK `Builds\Android\RocketGame-Development.apk`. Useful coords (1080x2340): Maps tab (420,2250), Hangar tab (135,2250), Shop (945,2250), Set (990,200), Maps DEPLOY row1 (873,577), row2 (873,911), hangar launch (540,1515); flying victory pattern: tap launch, wait 10.75 s, `input motionevent DOWN 540 1900`, `MOVE 540 1830`, hold ~8 s. Frame probe logs `ROCKET_FRAME_PROBE` (`event=flight_start/end`, periodic p50/p90/p99 + context). Low quality threshold amended: p90 <=34 ms, p99 <=50 ms, frames >50 ms <1%, >=10 s (jank33 informational at 30 fps cadence).
- FBX pitfalls: **Blender +X maps to Unity -X**; non-rocket prefab wrapper needs `localRotation = Euler(-90,0,0)`; rockets need `Nozzle anchor` local (0,.02,-2.97) Euler (0,180,0); collider bounds alone are insufficient for asymmetric meshes (use point-to-mesh-surface/cross-section tests like `WreckThreeMastAndSailCoverLegacyColliderCrossSections`); moving hazards need transform-sync tests.
- Mandatory validator hardening: count every serialized `m_Materials` slot line per renderer (duplicates count); live-read config/StageCatalog/thumbnail GUIDs instead of cached flags; maintain negative regression tests (including duplicate slots, stale thumbnail, pending/scope mismatch, budget violations, unbound prefabs/nozzle/target issues).
- Performance evidence: final round-3 numbers for reference: flight PSS 394,679 KB; AUTO 3 full windows 16.7/16.8/17.5 (first two clean, third near flight end p90 17.5/jank50 0.3%); final 10-min soak 30 launches, 49 clean windows p50 16.7/p90 16.8-17.5/p99 17.5-18.3, jank33/jank50 0%, minute thermals status 0; 20 transitions +2.02% peak/final, 0 exceptions. Megapolis 7,000 m must be measured carefully (draw calls/tris, instancing, LODs, Low quality readability).
- Stage configs: Stage02_ArcticHarbor_Config, Stage03_VolcanicCanyon_Config, Stage04_MegapolisAtoll_Config currently have only legacy fields populated; wire `RocketModels[4]`, `LauncherModels[4]`, `EnvironmentHardware`, `EngineLoop`, `LaunchServo`, `ImpactClip`, authored `AmbientLoop` (keep VictoryCue). `StageDefinition` already supports these fields. Be careful if `ProjectSetup.GenerateStages()` rewrites configs; verify/re-wire and test.
- Checkout/workspace safety: do not touch `C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity`. Work in `D:\Android development\rocket-game-for-android`.

---

## 5. Start now

1. Read the docs in section 0 and inspect `git status` (preserve dirty files).
2. Confirm the 64 remaining entries/budgets and existing Desert baseline using `python Tools\RealHardware\validate_hardware.py --gate 0.5`, EditMode/PlayMode/syntax checks if needed.
3. Implement **Gate A foundation** per the plan, keeping Desert green; then begin **Gate B Arctic Harbor** using the same Blender -> Unity -> overlay -> provenance/validator -> device workflow as Desert.
4. Maintain progress in `docs/real-hardware/` (plan checklists, gate packets, reports, provenance, validator). If the chat/context resets again, this prompt + plan + manifest + gate packets should be sufficient to resume.
5. Ask the owner for Desert sign-off and per-map visual/play approval at checkpoints; do not block purely technical foundation/coding work on it. Do not claim completion until Gate 5 final validator passes with zero placeholders and human sign-off is real.

Begin by briefly confirming your understanding and starting Gate A.
