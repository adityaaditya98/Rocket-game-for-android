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
- Portable Blender 4.5.9 at `D:\Tools\blender-4.5.9-windows-x64\`; editable source `.blend` files at `D:\RocketHardware\source\Desert\`.
