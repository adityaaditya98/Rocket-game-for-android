# Rocket Arcade — Real Hardware Upgrade (Phase 0 package)

Phase 0 audit and Gate 0 planning artifacts for the Real Hardware Upgrade.

- [phase0-audit.md](phase0-audit.md) — current-state gap audit, device baseline screenshots/metrics, numeric inventory.
- [manifest.draft.json](manifest.draft.json) — draft 94-entry hardware manifest (asset groups, counts, dimensions, priorities, phases, budgets, provenance/exemption policy; 30 Phase 0.5/P0 entries).
- [art-bible.md](art-bible.md) — grounded near-future military realism direction, per-stage language, readability rules.
- [pipeline-proposal.md](pipeline-proposal.md) — verified tool/network availability, recommended Blender + FBX + CC0 hybrid pipeline, runtime integration, validator/provenance design.
- [budget-sheet.md](budget-sheet.md) — measured baseline, provisional performance thresholds, per-asset budgets, effort estimate.
- [gate0-packet.md](gate0-packet.md) — supervisor review request, Phase 0.5 Desert vertical slice proposal, exact human decisions.
- [baseline/](baseline/) — 1080×2340 device screenshots, compressed screen-record clips, reproducible `screenrecord_analysis.txt`, FrameTiming probe logs (`frame_probe_summary.txt`, `probe_*_raw.txt`), memory/gfxinfo dumps and `fbx_import_probe.txt`.

Master prompt: [2026-12-15-rocket-arcade-real-hardware-master-prompt.md](../superpowers/prompts/2026-12-15-rocket-arcade-real-hardware-master-prompt.md).

No gameplay, physics or asset code was modified in Phase 0.

## Phase 0.5 - Desert Outpost hardware slice

- [phase0.5/report.md](phase0.5/report.md) - full milestone report: authoured hardware + LODs, UI/FX/audio slice, supervisor round-2 fixes, device evidence, performance, soak and approval status.
- [phase0.5/provenance-desert.json](phase0.5/provenance-desert.json) - 29 FBX + 49 LOD FBX + source/script hashes, prefab/material/LOD bindings, UI/FX/audio artifact hashes, no new third-party assets.
- [phase0.5/validation-report.txt](phase0.5/validation-report.txt) - `Tools/RealHardware/validate_hardware.py --gate 0.5` result (PASS, 30/30 Phase 0.5 entries implemented and budget-verified); negative tests in [phase0.5/validator-negative-test.txt](phase0.5/validator-negative-test.txt).
- [phase0.5/blender-mesh-stats.json](phase0.5/blender-mesh-stats.json), [phase0.5/lod-mesh-stats.json](phase0.5/lod-mesh-stats.json), [phase0.5/unity-build-log.txt](phase0.5/unity-build-log.txt), [phase0.5/content-build-log.txt](phase0.5/content-build-log.txt), [phase0.5/alignment-probe.txt](phase0.5/alignment-probe.txt), screenshots (`device_*.png`, `preview-desert-hardware.png`) and probe logs in `phase0.5/`.
- Pipeline scripts: `Tools/RealHardware/blender/` (`hardware_lib.py`, `build_desert_vehicles.py`, `build_desert_world.py`, `collect_stats.py`, `build_lods.py`), `Tools/RealHardware/build_phase05_artifacts.py`, `build_phase05_audio.py`, `build_phase05_fx_textures.py`, `validate_hardware.py`, `analyze_soak.py`; Unity builders `Assets/Game/Editor/HardwareBuilder.cs`, `Phase05ContentBuilder.cs`, `Phase05AlignmentProbe.cs`, `Phase05WreckProbe.cs`; runtime `Assets/Game/Core/DesertHardwarePresenter.cs`, `FlightEffects.cs`, `ArcadeAudio.cs`, `ArcadeUI.cs`.
- Diagnostics/evidence: `wreck-align-probe.txt` (wreck 3 mast/sail cross-section), `validator-negative-test.txt` (5 failing regression cases), `transition_memory_test.txt` (20 Desert↔Arctic transitions), `soak_samples.txt` + `soak_probe_windows.txt` (minute-by-minute 10-minute soak), EditMode 65/65, PlayMode 37/37, campaign 36/36.

## Remaining maps rollout (next chat)

- [remaining-maps-plan.md](remaining-maps-plan.md) - plan for Arctic Harbor, Volcanic Canyon, Megapolis Atoll (64 remaining manifest entries), pipeline generalization, gates, per-map scope, verification and pitfalls.
- [Continuation prompt](../superpowers/prompts/2026-12-16-rocket-arcade-remaining-maps-continuation-prompt.md) - self-contained prompt to paste into a fresh chat to resume the remaining-maps rollout without losing context.
- [Phase 1 prompt](../superpowers/prompts/2026-12-16-rocket-arcade-phase1-prompt.md) - focused prompt for Phase 1 (Gate A foundation + 12 rockets, 12 launchers and 3 stage exhaust FX across Arctic/Volcanic/Megapolis; 27 manifest entries).
- [Phase 2 prompt](../superpowers/prompts/2026-12-16-rocket-arcade-phase2-prompt.md) - focused prompt for Phase 2 (Icebound Fortress, Magma Stronghold, Offshore Command Citadel + integrated beacons/debris/destruction wiring; 6 manifest entries).
- Portable Blender 4.5.9 at `D:\Tools\blender-4.5.9-windows-x64\`; editable source `.blend` files at `D:\RocketHardware\source\Desert\`.

## Phase 1 - Remaining rockets, launchers and stage exhaust (Gate A + Arctic/Volcanic/Megapolis vehicles)

- [phase1/report.md](phase1/report.md) - full Phase 1 milestone report: Gate A foundation, 12 rockets + 12 launchers + 3 stage exhaust FX, budgets, provenance/validator, device evidence, performance/memory/APK, limitations and reproduction commands.
- [phase1/gate1-packet.md](phase1/gate1-packet.md) - compact Gate 1 review packet for supervisor `gpt-6.3-astra` (Round 2 — awaiting Gate 1 + human visual/play sign-off).
- [phase1/provenance-arctic.json](phase1/provenance-arctic.json), [provenance-volcanic.json](phase1/provenance-volcanic.json), [provenance-megapolis.json](phase1/provenance-megapolis.json) - 24 FBX + 48 LOD FBX + 24 source `.blend` + scripts/runtime/prefab/config/FX hashes, material GUIDs, Unity+Blender mesh stats, nozzle anchor contract, stage wiring.
- [phase1/validation-report.txt](phase1/validation-report.txt) - `validate_hardware.py --gate 1` PASS (Phase 0.5 checks + Phase 1 27/27 entries; `--gate 0.5` also PASS); [phase1/validator-negative-test.txt](phase1/validator-negative-test.txt) - **21** failing regression cases (5 preserved Phase 0.5 + 6 original Phase 1 + 3 Gate 1 artifact/FX completeness + 5 canonical membership/tier-structure: Desert removal/reassignment/duplicate with reconciled counters, Megapolis exhaust substituted by extra launcher binding, Cinder Hauler t0/t1 binding swap + 2 numeric-phase bypass cases for `--gate 0.5` and `--gate 1`).
- Phase 1 evidence in `phase1/`: `blender-build-*.log`, `blender-mesh-stats-*.json`, `lod-mesh-stats-*.json`, `unity-build-log.txt`, `unity-mesh-stats.json`, `asset-stats-summary.txt`, `arctic-clearance-check.txt` (16/16 launcher x rocket BVH clearance), `preview-*.png` (9 Unity base-livery previews), `device_*.png` (14 final-APK 1080x2340 device captures: Arctic/Volcanic/Megapolis hangars + flights, Arctic launch vapor, qualifying Low-quality Arctic flight), `probe_*.txt`, `meminfo_flight_*.txt`, `test-summary.txt`, `test-results-{editmode,playmode}.xml`, `test-campaign.txt`, `test-syntax.txt`.
- Phase 1 pipeline scripts: `Tools/RealHardware/blender/` (`phase1_lib.py`, `build_arctic_vehicles.py`, `build_volcanic_vehicles.py`, `build_megapolis_vehicles.py`, `check_arctic_clearance.py`, generalized `collect_stats.py` / `build_lods.py`), `Tools/RealHardware/build_phase1_fx_textures.py`, `build_phase1_artifacts.py`, `run_validator_negative_tests.py`, `validate_hardware.py --gate 1`; Unity `Assets/Game/Editor/HardwareBuilder.Phase1.cs`, `Phase1PreviewCapture.cs`, `Assets/Game/Tests/EditMode/Phase1HardwareTests.cs`, `Assets/Game/Tests/PlayMode/Phase1FxPlayModeTests.cs`; runtime `Assets/Game/Core/FlightEffects.cs`.
- Sources: `D:\RocketHardware\source\{Arctic,Volcanic,Megapolis}\` (24 `.blend` files); content roots `Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/`; VFX `Assets/Game/Resources/Vfx/{ArcticExhaust,ArcticLaunchVapor,VolcanicExhaust,MegapolisIonExhaust}.png`.
- Manifest scope: 27/27 Phase 1 entries `implemented_phase1` (24 vehicles + 3 `fx.exhaust.*`); overall 57/94 implemented, 37 `legacy_placeholder` remaining for Phases 2-4. Final Phase 1 APK: 148,887,650 bytes (SHA-256 `71054EF8...AFED8`) installed on Redmi Note 8 Pro; tests: EditMode 93/93, PlayMode 38/38, campaign 36/36.
