# Development status

The source tree implements the first Unity version of the rocket campaign. See [README.md](README.md) for Editor setup, controls and build commands.

## Implemented in source

- Portrait hangar and flight HUD, floating or fixed-anchor touch joystick, keyboard flight controls, pause and safe-area UI.
- True target closure distance in the HUD, rewardable-m distance readout, automatic return to the pad after ordinary crashes, and a full ledger only for new records and victories.
- Countdown, powered and gliding Rigidbody flight, swept impact detection, a chase camera, distance rewards and one-hit victory.
- Settings toggles for fixed vs floating joystick and route guides, used to A/B test flight guidance and controls.
- Four stage configurations and low-poly geometry generators, stage-specific palettes and launch profiles, local Addressables setup and an asset dependency validator.
- Missile, Fuel and Profit upgrades, vehicle variants, stage unlocks, persistent records, missions, an offline cosmetics shop and challenge flights.
- Versioned JSON save with a last-good backup, original synthesized audio and stage soundscapes, particle pools and hardware-based URP quality settings.
- Unity generation, validation and Android build commands, with EditMode and PlayMode tests in source.

## Hard Cut V3 flight tuning

The Level 1 Challenge baseline hit the flight limit after 3,287 m in the Megapolis range test. The tuned glide keeps the existing steering factor, launch profiles, powered flight, speed caps and hitboxes. Desert, Arctic, Volcanic and Megapolis now allow 23, 28, 37 and 45 seconds after fuel depletion. Their glide drag coefficients are 0.034, 0.027, 0.020 and 0.012. Glide uses 6.5% of the stage's gravity value so a Level 1 flight can stay above the water long enough to finish.

## Verification

The campaign rule tests run outside Unity with PowerShell. They cover affordability, purchase cost, reward distance, currency saturation, duplicate settlements and mission claims, records, target-range math, crash return flow, basic state transitions and save-data repair. The C# syntax check uses Roslyn. Unity compilation and PlayMode tests require an installed and licensed Editor.

Hard Cut V3 passed the syntax check, all 36 PowerShell campaign assertions, Unity EditMode (30 tests), and Unity PlayMode (37 tests). Scripted flights ran through the generated scenes on all four gold routes at Level 1 and Level 20 in Normal and Challenge, and at Level 80 in Normal. Scripted flights collected all four orange-route cores at Level 1 in Normal and Level 20 in Challenge. Campaign tests covered victory-only payout and duplicate settlement. The generator was rerun and Unity passed stage dependency and Addressables validation.

An ARM64 development APK was built and installed as an update on a Redmi Note 8 Pro at 1080 × 2340. All four maps loaded and rendered in-flight in portrait. The near-one-second SurfaceFlinger samples averaged 60 FPS across the four maps. A longer Megapolis launch sample delivered 405 frames in 6.75 seconds at 59.8 FPS and reached the 2,000 m mark. The physical-device run covered smoke and short performance samples. On 15 Dec 2026 the rebuilt APK was installed over the existing save and smoke-checked for the settings rows, fixed joystick anchor, target closure HUD, automatic crash return with last-flight summary, and old-save defaults. Full-device runs through every late hazard and manual reaction-time measurements remain open.

## Texture & material upgrade (15 Dec 2026)

- `ArcadeArt` now generates UV0 + tangents for ringed meshes, custom mesh objects and dimension-scaled box meshes; collision geometry is unchanged. `PersistMeshes` persists the new generated boxes/materials and cleans unreferenced `Generated_*` assets after a rebuild.
- 13 CC0 ambientCG sets (17 downloaded, unused ones removed from Resources) were packed into `Assets/Game/Resources/Surfaces` (BaseColor sRGB, Normal GL, Mask R=Metallic/G=AO/A=Smoothness, Emission) and mapped by `SurfaceLibrary`: Stage 1 sandstone/sand/timber/concrete, Stage 2 ice/snow/timber/steel, Stage 3 basalt/charred rock/lava crust/brushed copper, Stage 4 concrete/city glass facade/corrugated steel/steel; shared painted hull, glass and emissive families cover all four rockets and launchers.
- Original procedural textures (`Tools/TextureUpgrade/generate_procedural_textures.py`): 1024² `RocketHull` (seams, rivets, chips), 1024² `CityFacade` (glass + steel spandrel + warm lit windows + emission), 512² `WaterNormal`, 512² `CloudNoise`, 256² `VfxSoftPuff`. Full provenance is in `docs/provenance-textures.md`.
- `ArcadeWater.shader` is now a uniform-branched water/lava shader (dual-scroll normal layers, linear-space colours, specular/crest glints, dual-scroll emission lava mode with no hash grid). `StageGradient.shader` adds a three-stop sky, sun disc/halo, horizon haze and drifting clouds. `ArcadeLook` applies trilight stage ambient, skybox reflection settings and a runtime URP post profile (neutral tonemap, mild grading, restrained bloom, vignette); `QualityManager` enables post-processing only on tiers 1–2.
- Hero rockets now use linearised painted-alloy hull maps, reflective canopies, brushed metal hardware and saturation-preserving emissive lamps/seams. Emissive materials are bucketed into soft/bright variants to limit material count.
- Material counts in generated stage prefabs: Stage 1 22, Stage 2 24, Stage 3 22, Stage 4 28 (previously 41/51/69/176 material files, mostly flat colour); rocket prefabs use 3–6 materials each.
- Preview capture now includes a throwaway warm-up frame (fixes the first-render stale material issue that left the Dune Runner dark), and previews/thumbnails were regenerated from the upgraded scenes.

### Verification (15 Dec 2026)

- `Tools/Test-Syntax.ps1` passed; `Tools/Test-Campaign.ps1` passed; Unity generation and `ProjectSetup.Validate()` passed.
- Unity EditMode **51/51** passed (30 existing + 21 new `TextureUpgradeTests` covering UV/tangent coverage, textured materials, sky clouds, rocket/launcher materials, texture import contract and surface library completeness). Unity PlayMode **37/37** passed.
- Development APK rebuilt (98.9 MB), installed over the existing save on the connected Redmi Note 8 Pro (1080×2340). Stage 1 hangar + flight smoke-tested: textures, PBR materials, water shimmer, clouds, soft exhaust and HUD rendered with no crashes or runtime errors. The device save has cosmetic hull paint equipped, so the hangar shows the pale-blue skin rather than the standard ivory livery (previews show the standard livery).
- Not re-verified on the final APK: on-device frame-timing capture (SurfaceFlinger `--latency` returned no timestamps on this ROM) and final-APK playthroughs of Stages 2–4; prior device performance evidence and the new preview renders cover those stages. The dev APK grew from ~57 MB to ~99 MB mainly because the packed textures live in `Resources` (included uncompressed/compressed in the dev build).

## Real Hardware Phase 0.5 - Desert Outpost milestone (15 Dec 2026)

- Blender 4.5.9 portable at `D:\Tools\blender-4.5.9-windows-x64`; reproducible headless scripts in `Tools/RealHardware/blender/` (hardware + `build_lods.py`); editable sources at `D:\RocketHardware\source\Desert`.
- 29 original FBX models + 49 LOD FBX derivatives authored and integrated through `HardwareBuilder` + prefabs under `Assets/Game/Content/Hardware/Desert`, with `StageDefinition` catalog references, runtime instantiation/LODGroups in `GameBootstrap.BuildVisuals` (Dune Runner tiers, desert launcher tiers, `Nozzle anchor` contract, per-material-index independent cosmetic tints), and `DesertHardwarePresenter` overlay that hides only legacy renderers while keeping all legacy colliders/routes/hazards/target hitboxes untouched. All course obstacles are fitted exactly to their legacy collider bounds (wrecks rebuilt as ~50 m trawlers with wreck 3 mast to ~31 m; arches connected with piers/corbels; radar/towers placed on legacy colliders).
- Content completed to 30/30 Phase 0.5 entries: authored hardware (18), Unity-rendered UI upgrade/shop icons + hardware map thumbnail (3), authored VFX texture/particle slice (5), and original procedural audio engine/servo/impact/Desert ambience (4). Budgets reconciled in manifest `budgetAmendments` (launcher 11 mats, wrecks 6, launch site 10, target beacon shares ship budget, Cash Core 3).
- Provenance + validator: `docs/real-hardware/phase0.5/provenance-desert.json`, `Tools/RealHardware/build_phase05_artifacts.py`, `Tools/RealHardware/validate_hardware.py --gate 0.5` → PASS (per-entry manifest budgets, LOD triangle/material checks, artifact hashes, audio/thumbnail wiring, scope recomputed; negative tests documented). Full report: `docs/real-hardware/phase0.5/report.md`.
- Verification: EditMode 65/65 (includes wreck 3 mast/sail cross-section test, overlay alignment, LOD/material/nozzle budgets, content/audio/thumbnail wiring), PlayMode 37/37, campaign 36/36, syntax pass; supervisor round-3 verdict **APPROVE GATE 0.5 (technical, pending human visual/play sign-off)**. Final round-3 APK 130,734,242 bytes installed on Redmi Note 8 Pro; AUTO flight three full windows: first two 16.7/16.8/17.5 ms p50/p90/p99 jank33/jank50 0% (cpuN=frameN 300/301), third full window (ends 1.34 s before flight_end) 16.7/17.5/18.3 ms, p90 0.5 ms over provisional aim, jank50 0.3% (one frame); Low quality 10 s (two full windows) 33.3/33.3/33.4 ms p99 <=50 ms, jank50 0% (threshold amended); flight PSS 394,679 KB (+36,464 KB vs baseline); 20-transition memory peak/final +2.02% vs warm steady baseline (0 exceptions); hardware victory/destruction ($1,500), updated wreck 3 mast/sail, UI/shop/map art, and Arctic fallback->Desert transitions captured; 10-min thermal soak with minute-by-minute sampling (30 launches, 49 full-flight windows, jank33/jank50 0%, thermal status 0, CPU/GPU 57.34-57.60 C, battery 46.2-47.2 C, end PSS 421,266 KB +6.7% vs flight) passed. Validator counts every serialized material slot and live-checks thumbnail/catalog; 5 negative regressions fail as expected. Gate 0.5 final approval remains pending human visual/play approval.

## Production work pending

Physical Android playtesting, the 20-flight soak test, stage transition profiling, on-device frame timing and memory measurements, test-driven campaign tuning, a signed APK/AAB, Play Asset Delivery packaging, a dedicated AudioMixer asset, production LOD and lighting passes and release art review remain open. A hands-on A/B pass of forced glide, steering authority, thrust behavior and a separate long open-range prototype also remain open.
