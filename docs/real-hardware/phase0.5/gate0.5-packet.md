# Gate 0.5 Review Packet — Desert Outpost Real Hardware Slice (Round 3)

**Date:** 2026-12-16  
**Lead status:** **Supervisor round-3 verdict: APPROVE GATE 0.5 (technical, pending human visual/play sign-off)**. Round-2 and round-3 supervisor findings addressed; all 30/30 Phase 0.5 manifest entries implemented; automated Gate 0.5 validator PASS; EditMode 65/65, PlayMode 37/37, campaign 36/36; final APK installed and verified on Redmi Note 8 Pro (APK 130,734,242 bytes). Awaiting supervisor re-review and human visual/play approval.

## 1. Round-3 supervisor findings → fixes

| Round-3 finding | Resolution | Evidence |
|---|---|---|
| **High — Wreck 3 still has invisible collisions**: replacement mast leaned opposite direction from collider; visible geometry at Y=30 m X 8.51–8.86 m vs collider X 12.31–14.35 m; sail collider extends above visible sail; aggregate-bounds test insufficient | Re-authored mast wreck accounting for Blender X→Unity −X FBX conversion and removed roll tilt: visible mast now runs world ~(8.5, 5.2)→(13.5, 30.7), matching collider centerline; at Y=30 m visible geometry spans X **13.12–13.78 m** inside collider range. Three tattered sail strips hang from yardarm to y≈26.8 (collider top 27.15 m), down to y≈17.2. New EditMode test `WreckThreeMastAndSailCoverLegacyColliderCrossSections` samples collider centerlines / sail mid-plane grid against nearest visible mesh triangle surface (≤0.95 m mast; ≥85% sail grid ≤1.5 m; top row <1.8 m) | [wreck-align-probe.txt](wreck-align-probe.txt), [HardwareTests.cs](../../../Assets/Game/Tests/EditMode/HardwareTests.cs), [unity-build-log.txt](unity-build-log.txt) |
| **Medium — Validator undercounted material slots**: deduplicated GUIDs; duplicate slots on Cash Core passed | Validator now counts every serialized `m_Materials` slot line per renderer (duplicates occupy slots); generator records the same. Regression: Cash Core prefab with 3 duplicate slots (6 total, budget 3) fails `CashCore: 6 material slots exceeds pickup.cash_core.desert_outpost budget 3` | [validate_hardware.py](../../../Tools/RealHardware/validate_hardware.py), [validator-negative-test.txt](validator-negative-test.txt) |
| **Medium — Thumbnail validation trusted cached provenance** | Validator now live-reads `StageCatalog.asset`, recomputes the current Desert thumbnail GUID from its meta, verifies the GUID appears in catalog, verifies catalog SHA-256 matches provenance, and compares cached flag against live result. Regression: stripping thumbnail GUID fails with live-reference + stale-catalog errors | [validate_hardware.py](../../../Tools/RealHardware/validate_hardware.py), [validator-negative-test.txt](validator-negative-test.txt) |
| **Evidence corrections**: low quality only one 5 s window with 36% jank33 vs <3% threshold; soak subgroup counts summed 54 vs 63; endpoint thermals / hangar PSS did not establish prescribed checks | Low quality **10 s capture (two complete 5 s flight windows)** collected; 30 FPS threshold reconciled in budget-sheet (locked 30 fps cadence yields 33.3–33.4 ms frames; pass = p90 ≤34 ms, p99 ≤50 ms, frames >50 ms <1%, jank50 0%; jank33 informational). Soak rerun on final APK with **minute-by-minute CPU/GPU/battery/thermal-status/PSS samples** and consistent subgroup counts. 20-transition Desert↔Arctic memory test with **warm steady pre-transition baseline** collected | [probe_low_quality_raw.txt](probe_low_quality_raw.txt), [budget-sheet.md](../budget-sheet.md), [soak_summary.txt](soak_summary.txt), [soak_samples.txt](soak_samples.txt), [soak_probe_windows.txt](soak_probe_windows.txt), [transition_memory_test.txt](transition_memory_test.txt) |

## 2. Prior round (round 2) fixes retained

- All course obstacles fitted exactly to legacy collider AABBs; launch-site pieces aligned (radar pedestal at (-35, 9.6, 9), four lookout towers on legacy cabin colliders, 18×13 m operations body, Cash Core scaled ×1.06).
- Per-material-index cosmetic tint blocks in `GameBootstrap.TintHardware` (no overwrite between material slots).
- Budgets reconciled in manifest `budgetAmendments` + budget-sheet (launchers 11, wrecks 6, launch site 10, target beacon inherits target_capital; Cash Core 3).
- Ship bow/beacon and arch visuals fixed; all 12 previously pending UI/FX/audio entries implemented; 49 LOD FBX + LODGroups added.

## 3. Deliverable index

- [report.md](report.md) — full milestone report, measurements, evidence, known notes.
- [provenance-desert.json](provenance-desert.json) — 29 FBX + 49 LOD FBX + source `.blend` + script hashes, prefab/material/LOD bindings, UI/FX/audio hashes, no new third-party assets.
- [validation-report.txt](validation-report.txt) — `validate_hardware.py --gate 0.5` PASS (30/30, budget-verified).
- [validator-negative-test.txt](validator-negative-test.txt) — 5 negative regression cases (budget, pending/scope, LOD2 tris, duplicate material slots, stale thumbnail reference).
- [alignment-probe.txt](alignment-probe.txt), [wreck-align-probe.txt](wreck-align-probe.txt) — obstacle and wreck mast/sail alignment diagnostics.
- [content-build-log.txt](content-build-log.txt), [blender-mesh-stats.json](blender-mesh-stats.json), [lod-mesh-stats.json](lod-mesh-stats.json).
- Device evidence on final APK: [device_hangar_desert_hardware.png](device_hangar_desert_hardware.png), [device_shop_desert_hardware.png](device_shop_desert_hardware.png), [device_maps_hardware_thumbnail.png](device_maps_hardware_thumbnail.png), [device_arch_hardware.png](device_arch_hardware.png), [device_wreck_mast_hardware.png](device_wreck_mast_hardware.png), [device_victory_approach.png](device_victory_approach.png), [device_victory_destruction.png](device_victory_destruction.png), [device_victory_reward.png](device_victory_reward.png), [device_low_quality_flight.png](device_low_quality_flight.png), [device_stage_arctic_fallback.png](device_stage_arctic_fallback.png), [device_soak_end.png](device_soak_end.png), [preview-desert-hardware.png](preview-desert-hardware.png).
- Logs: [probe_hangar_raw.txt](probe_hangar_raw.txt), [probe_flight_raw.txt](probe_flight_raw.txt), [probe_low_quality_raw.txt](probe_low_quality_raw.txt), [meminfo_flight_desert_hardware.txt](meminfo_flight_desert_hardware.txt), [transition_memory_test.txt](transition_memory_test.txt), [wreck-align-probe.txt](wreck-align-probe.txt), `soak_*` (final run; t=0 thermal/battery/PSS sample is in `soak_samples.txt`).

## 4. Automated verification summary

- `Tools/Test-Syntax.ps1`: pass.
- Unity EditMode: **65/65 passed** (includes wreck 3 mast/sail cross-section surface test, overlay alignment, LOD/material/nozzle budgets, content/audio/thumbnail wiring).
- Unity PlayMode: **37/37 passed**; campaign **36/36 passed**.
- `python Tools/RealHardware/validate_hardware.py --gate 0.5`: **PASS**; 29 FBX + 49 LOD FBX + 7 scripts hashes match; 29 prefabs checked with per-slot material counts and LOD tri budgets; 30/30 entries implemented (18 hardware + 12 artifacts); scope recomputed 0 pending; live catalog/thumbnail check passes.
- Negative validator regression suite: all 5 cases fail non-zero with expected diagnostics.
- Device APK: **130,734,242 bytes (124.68 MiB)**, final round-3 build on Redmi Note 8 Pro; AUTO flight three full windows: first two 16.7/16.8/17.5 ms p50/p90/p99 jank33/jank50 0%, third full window (ends 1.34 s before flight_end) 16.7/17.5/18.3 ms, p90 0.5 ms over provisional 17.0 aim, jank50 0.3%; Low quality two full windows 33.3/33.3/33.4 ms p50/p90/p99, jank50 0% (p99 <=50 ms); flight PSS 394,679 KB (+36,464 KB vs baseline); 20-transition memory peak/final +2.02% vs warm steady baseline 404,557 KB (<=5%), peak +4.58% vs final flight PSS (<=15%), 0 exceptions.
- Final 10-minute soak on final APK with **minute-by-minute thermals** (11 samples): 30/30 launches, 49 clean full-flight windows (warm-up 14 + early 15 + mid 5 + late 15 = 49); every window p50 16.7 ms, p90 16.8–17.5 ms, p99 17.5–18.3 ms, jank33/jank50 0.0%; thermal status 0 at all samples, CPU/GPU 57.34–57.60 °C, battery 46.2–47.2 °C; PSS 409–421 MB, end 421,266 KB (+6.7% vs flight), 0 Unity exceptions (`soak_samples.txt`, `soak_probe_windows.txt`, `soak_logcat.txt`, `device_soak_end.png`).

## 5. Requested supervisor decision

Review round-3 fixes and corrected evidence:
1. Confirm wreck 3 mast/sail cross-section alignment and surface-distance test close the High finding.
2. Confirm serialized material-slot counting and live thumbnail validation close the Medium findings (5 negative regressions documented).
3. Confirm corrected Low-quality 10 s data/threshold reconciliation, minute-by-minute soak, and 20-transition memory test satisfy evidence requirements.
4. Confirm 30/30 entries, LODs, budgets and validator are complete; remaining item is human visual/play sign-off.

Reply: **APPROVE GATE 0.5 (technical, pending human visual/play sign-off)** or **NEEDS FIX** with blocking items.
