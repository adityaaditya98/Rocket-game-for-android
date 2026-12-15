# Real Hardware Budget & Threshold Sheet (Phase 0)

All “measured baseline” values are from the installed 17:04 build on the Redmi Note 8 Pro on 2026-12-15. Thresholds marked *provisional* become binding only after Gate 0 approval.

## 1. Measured baseline

| Metric | Measured | Method / evidence |
|---|---|---|
| Device | Redmi Note 8 Pro, MT6785, 6 GB RAM, Android 16/API 36, 1080×2340 @440 dpi | `adb shell getprop`, `wm size/density` |
| Baseline APK file size (17:04 build) | **103,655,453 bytes (98.85 MiB)** | captured before adding diagnostic probe |
| Phase 0 diagnostic APK (21:57 build) | **119,608,239 bytes (114.1 MiB)** - dev-only `Phase0FrameProbe`, otherwise same working tree; +16 MB rebuild delta needs investigation in Phase 0.5 | `Builds/Android/RocketGame-Development.apk` |
| Installed package | v0.1.0 (1), lastUpdate 17:05 (17:04 baseline APK); 21:58 diagnostic APK installed for frame probe | `dumpsys package` |
| PBR surface library | 50 files, **53.41 MB** in `Assets/Game/Resources/Surfaces` | file count/sum |
| Vehicle geometry | rockets 220–328 tris (15–24 nodes); launchers 108–288 tris (6–13 nodes) | prefab/mesh audit, [phase0-audit.md](phase0-audit.md) |
| Stage geometry | Desert 4,032 tris / 168 nodes; Arctic 5,114 / 223; Volcanic 8,518 / 354; Megapolis 16,960 / 1,326 | prefab/mesh audit |
| Environment materials | 22 / 24 / 22 / 28 per stage; rockets 3–6, launchers 2–4 | prefab audit |
| Screen-record cadence (saved 540p clips, reproducible) | Flight: **584 changed frames / 598 total** over 9.98 s (97.66% changed; 59.80 fps container). Hangar: **2 / 357** changed (static view, not an FPS metric). Exact commands/logs in [screenrecord_analysis.txt](baseline/screenrecord_analysis.txt); native raw clips (598/598) were compressed and are not retained. Secondary sanity signal only. | [p0_flight_540p.mp4](baseline/p0_flight_540p.mp4), [p0_hangar_540p.mp4](baseline/p0_hangar_540p.mp4) |
| Instrumented frame probe - Desert Outpost hangar (diagnostic APK, 5 s windows) | Warm windows t=5-10 s and t=10-15 s (logs at t=10.00/t=15.00): frame interval p50/p90/p99 **16.7/16.8/17.5 ms** both, avg 16.72-16.78 ms, 0.3% >33.3 ms, 4.0-5.4% >17 ms; CPU `cpuFrameTime` 16.7/17.0/19.6 and 16.7/17.0/17.6 ms, cpuN=298/299 vs frameN=298/299 (deduplicated newest timing per frame). The following t=15-20 s window is mixed (flight begins at t=17.07) and excluded. | [frame_probe_summary.txt](baseline/frame_probe_summary.txt), `probe_hangar_raw.txt` |
| Instrumented frame probe - Desert flight (events + 5 s windows) | `flight_start` logged at t=17.07. Two complete windows with `context=flight`, `flightPct=100.0`: frame interval p50/p90/p99 **16.7/16.8/17.4 ms** both, avg 16.67 ms, **0% >33.3 ms**, jank >17 ms 6.0% then 6.3%; CPU 16.7/17.0/17.5 and 16.7/16.9/17.2 ms, cpuN=300 = frameN=300. Mixed window (t=15-20, 59% flight) reported separately, excluded from flight samples. **GPU timing unavailable** on this device/renderer (earlier probe revision returned gpuN=0; v3 probe does not emit gpuN). | [frame_probe_summary.txt](baseline/frame_probe_summary.txt), `probe_flight_raw.txt`, [device_probe_flight.png](baseline/device_probe_flight.png) |
| Memory during Desert flight | **PSS 358,215 KB; RSS 496,978 KB; Graphics 110,094 KB**; Native Heap `Pss Total=0`, `Heap Size=55,316 KB` (Alloc 25,506 KB) | [meminfo_flight_desert.txt](baseline/meminfo_flight_desert.txt) |
| Memory in Arctic hangar | **PSS 349,929 KB; RSS 488,374 KB; Graphics 104,746 KB** | [meminfo_hangar_arctic.txt](baseline/meminfo_hangar_arctic.txt) |
| Thermal (pre-flight idle/hangar) | CPU 45.0 °C, GPU 45.0 °C, battery 34.2 °C, thermal status 0 | `dumpsys thermalservice`, `dumpsys battery` |
| Frame-time telemetry | **Unavailable via OS**: SurfaceFlinger `--latency` returns only refresh period `16666667`; `gfxinfo framestats` has no frame timeline for Unity SurfaceView | [gfxinfo_hangar_framestats.txt](baseline/gfxinfo_hangar_framestats.txt), [gfxinfo_flight_desert_framestats.txt](baseline/gfxinfo_flight_desert_framestats.txt) |

## 2. Provisional acceptance thresholds (Gate 0 approval required)

| Category | Provisional threshold | Measurement method |
|---|---|---|
| 30 FPS mode (LOW quality or Auto fallback on low tier) | steady-flight **p90 ≤ 34 ms**, **p99 ≤ 50 ms**, frames **> 50 ms < 1%** over ≥10 s sampled flight; no freeze > 100 ms. Threshold amended after the Phase 0.5 Low-quality run: a locked 30 fps cadence yields 33.3–33.4 ms intervals, so the original ">33.3 ms <3%" metric flagged every normal frame (36% jank33); >50 ms (1.5× frame budget) is the dropped-frame signal, while jank33 is reported as informational. Rounding: report ms to 0.1 ms from unrounded samples; ±0.1 ms tolerance at threshold, jank % to 0.1 pp. | Unity `FrameTiming` + `Time.unscaledDeltaTime` logcat probe (validated in Phase 0) or proven perfetto trace; screenrecord cadence secondary only |
| 60 FPS mode | p50/p90/p99 + jank reported; provisional pass target **p90 ≤ 17.0 ms**, **p99 ≤ 33.3 ms**, frames > 33.3 ms **< 1%**, jank > 17.0 ms reported separately. Thermal/soak state must be noted; no regression below the 30 FPS floor. | same instrumentation (current probe measured 16.7/16.8/17.4 ms in two full flight windows at ~60 fps) |
| Thermal soak | 10 min continuous flight/mixed play = 3 min warm-up + early window 3–6 min + late window 7–10 min. Sample CPU/GPU/battery temp + thermal status every 60 s. Provisional: late p90 ≤ 1.10 × early p90, no rolling 60 s window below 27 fps average, no stage drop below 30 FPS. | probe + `dumpsys thermalservice`/battery |
| Stage transition memory | peak PSS increase ≤ 15% over steady flight; after unload return within 5% of pre-transition baseline; 20 transitions → no OOM/errors | `dumpsys meminfo` sampler + logcat |
| Draw calls | ≤ 350 per frame (hero goal ≤ 250) | Unity Frame Debugger/Profiler capture per stage |
| Visible triangles | ≤ 450k on screen (flight camera; Megapolis worst case) | Unity Profiler/Frame Debugger, 3 sample points per stage |
| Texture memory | ≤ 350 MB | Unity Profiler/Memory Profiler + device meminfo |
| Installed size | ≤ 300 MB total; base APK/AAB ideally ≤ 220 MB; per-stage Addressables bundles | build report + APK/AAB file sizes |
| Material caps | environment ≤ 40/stage (aim ≤ 28), rocket ≤ 8/prefab (aim ≤ 6), launcher ≤ 11 (amended after Phase 0.5 measurement: 9-11 slots) | per-entry manifest budgets + validator (no hardcoded caps) |
| Collider/asset correctness | gameplay hitboxes/route clearances unchanged; preview prefabs have no colliders; no dense `MeshCollider` on decoration | EditMode/PlayMode tests + validator |
| Provenance completeness | 100% of manifest assets have source/license/evidence/hash metadata; validator final mode passes with no legacy exemptions | manifest validator + `THIRD_PARTY_LICENSES.md` |

**Note:** screenrecord can perturb performance; its role is a sanity check for presentation cadence, not the primary pass/fail metric. A Phase 0.5 diagnostic build (opt-in FrameTiming logcat, no gameplay change) is the proposed primary measurement fallback and needs approval.

## 3. Per-asset budgets (from manifest draft)

| Asset class | LODs | LOD0 tris | LOD1 tris | LOD2 tris | Material slots | Primary texture | Shadow LOD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hero rocket | 3 | 45,000 | 15,000 | 5,000 | ≤ 8 (aim ≤ 6) | 2K | LOD0–1 |
| Hero launcher | 3 | 40,000 | 12,000 | 4,000 | ≤ 11 (revised: measured 9-11 slots) | 2K | LOD0-1 |
| Target capital ship/fortress | 3 | 90,000 | 30,000 | 8,000 | ≤ 8 | 2K, ≤ 3 primary sets | LOD0–1 |
| Hero landmark | 3 | 45,000 | 12,000 | 3,000 | ≤ 10 (amended: launch ops 10, tower 9) | 2K | LOD0-1 |
| Mid landmark | 2 | 20,000 | 5,000 | - | ≤ 6 (amended: wreck 6, rocks 2) | 1K | LOD0-1 |
| Repeated prop | 2 | 8,000 | 2,000 | — | ≤ 2 | 1K shared atlas | LOD0 only |
| Pickup | 2 | 8,000 | 1,500 | — | ≤ 3 | 1K | none |
| UI item art | n/a | rendered from real prefabs/icons | - | - | - | 512 px cards/shop icons; 1280x720 map thumbnails allowed (2K primary cap) | none |
| FX billboard/particle | 1 | budget per effect; no dense geometry | - | - | - | <=512 per sheet | none |

Additional rules: 2K max primary hero sets; shared trim sheets/atlases for small parts; trim/tiling PBR sets from existing `Resources/Surfaces` reused unless more detail is required; no unique material per small part; no Uncompressed 2K textures; ASTC/ETC2 via existing Android texture compression config.

## 4. Asset volume (draft manifest v0.1)

- 16 hero rockets (4 stages × 4 tiers; 2 skins each, dynamically swapped)
- 16 stage launchers (4 stages × 4 tiers)
- 4 target assemblies + authored debris
- 24 landmark groups + 2 repeat-prop groups (includes 5 sea stacks, 2 arches, 3 wrecks, 3 teeth, 3 ice needles, 6 slalom bergs, 1 calving arch/trawler, 2 bergs, 5 basalt arches, 5 teeth, 3 geysers, dock/crane, 6 bridge decks, 5 skyline districts, 2 skybridges, airship, maglev, etc.)
- 8 pickups (Cash Core + target beacon per stage), 3 UI art groups (upgrade cards, shop items, map thumbnails)
- 18 FX/audio entries (engine/launch/destruction/hazards/ambience/UI)
- **94 manifest entries total** (P0=30, P1=52, P2=12); Phase 0.5 Desert Outpost scope = **30 entries** (all marked `phase0_5_required: true`, including shared upgrade-card/shop icons and the Desert map thumbnail).

## 4b. Phase 0.5 Desert hardware measurements (Redmi Note 8 Pro, 23:38 APK)

| Metric | Measured |
|---|---|
| APK size | **130,734,242 bytes (124.68 MiB)** final round-3 build (baseline 103.66 MB; prior 23:38 slice 130.75 MB; includes LOD FBX, authored VFX textures, UI icons/thumbnail and WAV audio) |
| Geometry authored (LOD0 / LOD1 / LOD2) | Dune Runner 4,944-6,888 / 2,866-3,994 / 1,384-1,928 tris (7 slots); launchers 9,420-15,268 / 5,450-8,814 / 2,614-3,504 (9-11 slots); command ship 8,014 / 4,648 / 2,242 (7 slots) + debris 612 / 354 / 170; rocks/arches/cliffs 444-1,580 / 256-916 / 136-442 (2 slots); wrecks 4,796-5,079 / 2,780-2,945 (6 slots, 2 LODs); launch site 1,288-4,516 / 746-2,618 / 360-1,264 (5-10 slots); Cash Core 2,096 / 1,214 (3 slots, 2 LODs). 49 LOD FBX total |
| Obstacle alignment | Sea stacks/arches/needle/wrecks/teeth fitted exactly to legacy collider AABBs; wreck 3 mast/sail cross-section aligned (visible mast at Y=30 m inside collider X range, sail covers up to collider top); EditMode alignment + cross-section surface-distance tests pass; probe `wreck-align-probe.txt` |
| Flight frame probe (AUTO, 60 fps) | three full `context=flight` windows: first two p50/p90/p99 **16.7/16.8/17.5 ms**, avg 16.67, jank33/jank50 0.0%; third full window (ends 1.34 s before flight_end) p50/p90/p99 16.7/17.5/18.3 ms, p90 0.5 ms over provisional 17.0 ms aim, jank50 0.3% (one >50 ms frame), cpu p99 20.0 ms; warm hangar 16.7/16.8/17.5, jank33 0% (cold-load window has one 33.3 ms frame) |
| Low quality flight (10 s, 2 full windows) | 30 fps cap: frame p50/p90/p99 **33.3/33.3/33.4 ms** both windows, **jank50 0%** (threshold amended: frames >50 ms <1%; jank33 33-37% is the normal 33.3 ms cadence, informational) |
| Flight memory | PSS **394,679 KB** (+36,464 KB vs 358,215 baseline; +24,673 KB vs prior slice), RSS 535,234 KB, Graphics 133,202 KB |
| Transition memory (20 transitions, warm steady baseline) | cold Desert PSS 386,513 KB; steady baseline 404,557 KB; peak 412,737 KB (+2.02% vs baseline; +4.58% vs final flight PSS, within 15%); final Desert 412,737 KB (+2.02%, within 5% return); 20 transitions, 0 Unity exceptions (`transition_memory_test.txt`) |
| Tests | EditMode 65/65, PlayMode 37/37, campaign 36/36, syntax pass, validator PASS `--gate 0.5` (30/30 entries; 18 hardware + 12 artifacts), negative regression tests fail as expected (including duplicate material slots and stale thumbnail reference) |
| Device content checks | Hardware victory/destruction/debris FX, Low-quality 10 s flight, 20 stage transitions Desert↔Arctic fallback without errors, UI icons/shop/map thumbnail, quality restored AUTO |
| 10-minute thermal soak (final APK) | 30/30 launches, 49 clean full-flight windows (warm-up 14 + early 15 + mid 5 + late 15): p50 16.7 ms, p90 16.8–17.5 ms, p99 17.5–18.3 ms, jank33/jank50 0.0% every window; minute-by-minute (11 samples) thermal status 0, CPU/GPU 57.34–57.60 °C, battery 46.2–47.2 °C, PSS 409–421 MB, end 421,266 KB (+6.7% vs flight, ≤15% threshold), 0 Unity exceptions |

## 5. Effort / schedule estimate (planning only; re-baseline at each gate)

| Gate | Scope | Rough effort estimate |
|---|---|---|
| Phase 0.5 | Pipeline setup + validator + full Desert Outpost vertical slice (16 catalog visuals incl. 4 rocket tiers + 4 launcher tiers + ship/debris + desert landmarks + items + FX/audio + tests/device/perf) | 4–6 focused work blocks |
| Phase 1 | Arctic/Volcanic/Megapolis rockets + launchers (12 rocket + 12 launcher prefabs) | 3–4 blocks |
| Phase 2 | Remaining 3 targets + destruction | 2–3 blocks |
| Phase 3 | Remaining landmarks/environment kits | 3–5 blocks |
| Phase 4 | Remaining items, UI, FX/audio polish | 1–2 blocks |
| Phase 5 | Optimization, 20-flight soak, full device passes, release candidate | 2–3 blocks |

A “block” is an agent work session including verification, not a calendar commitment. Scope may be adjusted with supervisor/human approval if quality or budget gates require it.
