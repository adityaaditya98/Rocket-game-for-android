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

## 4c. Phase 1 hardware measurements (Arctic Harbor, Volcanic Canyon, Megapolis Atoll — Redmi Note 8 Pro, final APK 03:37 build)

| Metric | Measured |
|---|---|
| APK size | **148,887,650 bytes (142.0 MiB)** final Phase 1 build, SHA-256 `71054EF83B5EDFB21388A2B3427C676E88E1CC7D48A97E08B07B7FA8225AFED8` (+18,153,408 bytes vs Phase 0.5 130,734,242 B); base target ≤220 MB still met (one intermediate iteration APK measured 164,844,664 B) |
| Geometry authored (Unity-imported LOD0 / LOD1 / LOD2 tris, material slots) | Frost Pike 7,776–10,716 / 4,510–6,214 / 2,176–3,000 (7 slots); Arctic split-pod crawler launchers 14,760–20,884 / 8,532–10,736 / 3,534–3,536 (6); Cinder Hauler 8,108–11,312 / 4,702–6,534 / 2,270–3,120 (7); Volcanic crawler/erectors 18,664–23,388 / 10,800 / 3,598–3,600 (6); Skyline Dart 8,604–11,112 / 4,990–6,418 / 2,408–3,064 (7); Megapolis gantry launchers 13,148–17,544 / 7,624–10,174 / 3,600 (6). 48 LOD FBX; all within manifest budgets; **no budget amendments** (launchers stay at original 6 slots, rockets 7 ≤8) |
| Envelopes (Unity W×H×L) | Rockets: Arctic 3.00×2.32×5.10, Volcanic 3.53×2.84×5.36, Megapolis 3.60×2.19×6.10 (manifest 3.0×2.25×5.1 / 3.5×2.8×5.35 / 3.6×2.2×6.1). Launchers: 4.18–4.24×4.52–4.53×6.36–6.54 (manifest 4.2×4.5×6.5), base at local y=-2.05 on pad; Arctic assembled clearance 16/16 launcher×rocket combinations = 0 intersecting face pairs |
| FX textures | 4 original 256×256 RGBA PNGs (ArcticExhaust 20,833 B, ArcticLaunchVapor 17,592 B, VolcanicExhaust 49,565 B, MegapolisIonExhaust 24,492 B; ≤512 px budget) |
| Flight frame probe (AUTO, 60 fps, final APK) | Arctic 2 full windows: 16.7/17.5/18.3 ms (jank33 0.3%, jank50 0.0%, cpuN=frameN 298) and 16.7/17.0/18.3 ms (jank33 0.0%, jank50 0.0%, 300/300), flight 16.01 s. Volcanic 3 full windows all 16.7/16.8/17.5 ms (jank33 0.7/0.3/0.0%, jank50 0.0%, 297/299/300), flight 19.30 s. Megapolis flight 6.40 s (longer than 5 s) spans the 5 s probe window boundary → two mixed flight-bearing windows (97.9% and 39.0% flight, no 100%-flight window); the 97.9%-flight window measured 16.7/16.8/33.4 ms, jank33 1.4%, jank50 0.3% — **not claimed as passing 60 fps steady-flight target; no universal frame-time compliance claimed**, flagged for Gate D/Phase 5. 0 Unity exceptions. Hangar probe windows on this build show 25.00 ms avg (40 fps alternation, jank50 0.0%, p99 34.1 ms) vs 16.7 ms round-1 — documented for Gate D/Phase 5 profiling |
| Low quality flight (30 fps cap, qualifying ≥10 s) | Arctic Harbor, Low quality, flight 16.00 s: 2 full 100%-flight 5 s windows + 2 partial flight windows (10 s+ sampled), all **33.3/33.4/33.4 ms** p50/p90/p99, avg 33.34, **jank50 0.0%**, frameN=cpuN=150; jank33 34.0/36.7% informational. Passes amended threshold (p90 ≤34 ms, p99 ≤50 ms, frames >50 ms <1%) |
| Flight memory (PSS / RSS / Graphics) | Arctic 392,331 / 533,182 / 129,418 KB; Volcanic 409,637 / 551,466 / 140,790 KB; Megapolis 418,789 / 560,618 / 144,130 KB (vs Phase 0.5 Desert flight 394,679 KB: −2,348 / +14,958 / +24,110 KB) |
| Tests | EditMode **93/93** (65 existing + 28 new `Phase1HardwareTests`), PlayMode **38/38** (37 existing + 1 `Phase1FxPlayModeTests`), campaign **36/36**, syntax pass; `validate_hardware.py --gate 1` PASS (requires all 30 Desert + all 27 Phase 1 entries) and `--gate 0.5` PASS; **21** negative regression cases fail as expected (5 Phase 0.5 + 6 Phase 1 + 3 Gate 1 artifact/FX completeness + 5 canonical membership/tier structure + 2 strict-phase-type bypass cases for both gates) |
| Device content checks | 14 final-APK 1080×2340 captures: Arctic/Volcanic/Megapolis hangars with new Tier 1 hardware (Glacier cosmetic equipped), Arctic launch vapor, flights with cyan-white / amber ember-soot / twin ion-blue exhaust, qualifying Low-quality Arctic hangar/launch/flight; Megapolis already unlocked on save (no schema change); quality restored AUTO |
| Not measured in Phase 1 | 10-minute thermal soak, 20-transition memory test (deferred to Phase 5); device captures of T0/T2/T3 tiers (base-livery Unity previews cover all tiers); Low-quality runs on Volcanic/Megapolis; root cause of hangar 25 ms windows |

## 5. Effort / schedule estimate (planning only; re-baseline at each gate)

| Gate | Scope | Rough effort estimate |
|---|---|---|
| Phase 0.5 | Pipeline setup + validator + full Desert Outpost vertical slice (16 catalog visuals incl. 4 rocket tiers + 4 launcher tiers + ship/debris + desert landmarks + items + FX/audio + tests/device/perf) | 4–6 focused work blocks |
| Phase 1 | Arctic/Volcanic/Megapolis rockets + launchers (12 rocket + 12 launcher prefabs) | 3–4 blocks |
| Phase 2 | Remaining 3 targets + destruction | 2–3 blocks |
| Phase 3 | Remaining landmarks/environment kits | 3–5 blocks |
| Phase 4 | Remaining items, UI, FX/audio polish | 1–2 blocks |
| Phase 5 | Optimization, 20-flight soak, full device passes, release candidate | 2–3 blocks |

A "block" is an agent work session including verification, not a calendar commitment. Scope may be adjusted with supervisor/human approval if quality or budget gates require it.

## 4d. Phase 2 targets, integrated beacons, authored beams & destruction (16 Dec 2026, round 3 - Gate 2 technical APPROVE, human visual/play sign-off pending; assets/APK unchanged)

**Budget amendment (manifest `budgetAmendments.changes` ids `phase2:pickup.target_beacon.{arctic_harbor,volcanic_canyon,megapolis_atoll}` — accepted by supervisor round 1):**

| Entry | Field | From | To | Reason |
|---|---|---|---|---|
| `pickup.target_beacon.arctic_harbor` (gold), `.volcanic_canyon` (cyan-white), `.megapolis_atoll` (gold) | `budget` | pickup profile: 2 LODs / 8,000 / 1,500 tris / 3 materials / 1024 px | `target_capital` profile: 3 LODs / 90,000 / 30,000 / 8,000 tris / 8 materials / 2048 px | Each command beacon (armored pedestal, lattice mast, service platform, lamp drum/crystal/halo, whip and authored beam column) is an integrated sub-assembly of its stage target prefab and shares its 3 LODs and 8 stage material slots — identical reconciliation to Desert's `pickup.target_beacon.desert_outpost` inside `CoastalCommandShip.prefab`. No triangle/material cap was raised and no separate budget was added; actual targets are 38.1k–49.1k / 22.1k–27.3k / 6.84k–6.86k tris with 8 slots. |

**Phase 2 measurements (Redmi Note 8 Pro `cmkr6px47pugmzlv`, final APK 08:41 round-2 build; game assets/APK unchanged in round 3 — validation tests/reporting only):**

| Metric | Measured |
|---|---|
| APK size | **174,983,304 bytes (166.88 MiB)**, SHA-256 `3D87BCC8F833BAD083BC611F5A3446F14AE118046B4A1B05811ECE4419AA5467` (+26,095,654 B vs Phase 1 148,887,650 B); base target ≤220 MB still met |
| Targets (Unity LOD0/1/2 tris, slots, structure bounds W×H×L m; full bounds incl. beam) | Arctic `IceboundFortress` 49,096 / 27,332 / 6,840 tris, 8/8/8 slots, structure 69.53×41.49×50.05 m (max y 20.89), full 69.62×56.60×50.11 m (max y 36.00); Volcanic `MagmaStronghold` 38,140 / 22,120 / 6,864, 8/8/8, structure 69.35×41.49×49.87 (max y 20.89), full 69.35×56.60×49.87 (max y 36.00); Megapolis `OffshoreCommandCitadel` 48,684 / 27,334 / 6,840, 8/8/8, structure 69.24×41.49×49.37 (max y 20.89), full 69.24×56.60×49.37 (max y 36.00). Budgets 90k/30k/8k, ≤8 slots, 3 LODs, LOD2 shadows off — all pass. Structural body fits hitbox `70×42×51` on `world.Target` (collider-free, hitbox unchanged); authored beam columns intentionally rise above the silhouette (top local y 36.00; legacy beam reached y ~80–94) |
| Debris (bound under target entries, moves as one group under `world.Debris`) | `IceboundFortressDebris` 1,540 / 892 / 430 tris (63.50×18.01×37.13 m); `MagmaStrongholdDebris` 1,688 / 978 / 472 (58.80×15.38×34.75 m); `OffshoreCommandCitadelDebris` 988 / 572 / 276 (51.62×15.38×31.96 m); 8/8/8 slots, collider-free, 3 LODs, LOD2 shadows off, inside target volume |
| Materials / textures / beacon colours | 8 slots per target & debris per stage; 24 stage `.mat` reusing existing `Resources/Surfaces` sets (no new textures/imports/third-party assets). `Emit_Gold` serialized `_EmissionColor (2.8, 1.316, 0.196)` (tint (1,0.47,0.07)×2.8) — Arctic & Megapolis. `Emit_CyanWhite` serialized `(0.280, 1.295, 1.750)` (tint (0.16,0.74,1.0)×1.75, base (0.06,0.36,0.50)) — Volcanic, no `Emit_Gold`. Authored beam columns (+108 tris/target, same beacon slot): collar + flare r 0.34→0.62 + taper r 0.62→0.22, max diameter 1.24 m, local y 20.45→36.00, protected through LOD1/LOD2 via `BeaconKeep` (604 tris). Device pixel analysis Volcanic: 115 m capture 1548 bright pixels avg (96.1, 246.9, 246.8), 99.6% cyan-dominant, 2 pure white (0.1%); 64 m capture 3066 px avg (95.7, 251.4, 251.6), 100% cyan-dominant, 0 pure white (round-1: 326 px avg (252.4,252.2,252.2), 94.8% pure white, 0 cyan-dominant) |
| Frame probe AUTO 60 fps (5 s windows, full flight) | Arctic hit flight 14.48 s: 2 full windows 16.7/16.8/17.4–17.5 ms, dtAvg 16.67 ms (60.0 fps), jank33/jank50 0.0%, 301/301. Megapolis hit flight 22.57 s: 4 full windows 16.7/16.8/17.4, 16.7/16.8/17.5, 16.7/16.8/17.4, 16.7/16.8/17.5 ms, dtAvg 16.67 ms (60.0 fps), jank33/jank50 0.0%, 300/300 each. Volcanic perf flight 18.21 s: 3 full windows — 16.7/16.8/17.5 (dtAvg 16.73 ms ≈ 59.8 fps; jank33 0.0%, 299), **16.7/16.8/33.4 (dtAvg 17.24 ms = 58.0 fps; jank33 1.4%, jank50 0.0%, 290/290)**, 16.7/16.8/17.5 (dtAvg 16.67 ms = 60.0 fps; jank33 0.0%, 300). **8 of 9 full AUTO windows met all provisional targets; the single Volcanic mid-flight window failed provisional targets — avg 58.0 fps (dtAvg 17.24 ms), p99 33.4 ms > 33.3 ms and jank33 1.4% > 1% (p90 16.8 ms ok, jank50 0.0%) — reported as measured, not passing, flagged for Phase 5 profiling.** |
| Low quality (30 fps cap, Arctic, 14.40 s flight) | 2 full 100%-flight windows: 33.3/33.4/33.4 ms (jank33 38.0%) and 33.3/33.3/33.4 ms (jank33 37.3%), avg 33.34, **jank50 0.0%**, 150/150; passes amended 30 fps threshold (p90 ≤34 ms, p99 ≤50 ms, >50 ms <1%) |
| Device memory (KB, PSS / RSS / Graphics, final APK; Arctic + Volcanic from shared PID 6922, Megapolis from PID 5847 earlier session — not fresh per-stage processes) | Hangar: Arctic 430,381 / 573,026 / 151,866; Volcanic 413,895 / 555,427 / 142,647; Megapolis 464,395 / 605,898 / 178,426. Mid-flight: Arctic 438,257 / 580,902 / 159,430; Volcanic 411,837 / 554,286 / 137,274; Megapolis 466,829 / 609,362 / 178,874. **Open item:** flight PSS vs Phase 1 references (392,331 / 409,637 / 418,789 KB): +45,926 / +2,200 / +48,040 KB (Graphics +30,012 / −3,516 / +34,744 KB); no OOM/crash; cause not isolated — flagged for Phase 5 profiling alongside 10-min soak and 20-transition memory test |
| Tests / validator | EditMode **107/107** (93 + 14 `Phase2HardwareTests` with structure-vs-beam bounds, beam across 3 LODs, tightened final colour rule matching validator, and `BeaconEmissionRulesRejectRound1WhiteClippingEmission` rejecting the actual round-1 `(0.96, 2.624, 3.2)` emission), PlayMode **38/38**, campaign **36/36**, syntax pass; `validate_hardware.py --gate 2` PASS (cumulative Phase 0.5 + Phase 1 + Phase 2, 6 prefabs budget/mesh/beacon checked, tightened live `.mat` emission rule cyan-white `R≤0.5/G>3R/B>4R/B≥0.85G/peak≤2.0` + gold rule + full provenance emission comparison RGB/tint/alpha-derived intensity/max channel + beam metadata, scope recomputed), `--gate 1` PASS, `--gate 0.5` PASS; Phase 2 negative regressions **13/13** (cases 10–13 guards: stale emission provenance, actual round-1 white-clipping emission with matching provenance, invalid beam metadata, intensity-only stale provenance 3.6 vs 1.75), existing Phase 1/0.5 **21/21** |
| Device content checks | 19 real 1080×2340 final-APK captures: Arctic AUTO approach 80 m (gold beam) / destruction 53 m / modal $3,100; Arctic LOW approach 79 m / destruction 52 m / modal; Volcanic approach 115 m (cyan-white beam/lamp pixel-verified) + 64 m close approach / destruction 37 m / modal $5,550 (risk core); Megapolis approach 97 m (gold beam) / destruction 53 m / CAMPAIGN COMPLETE $8,200 (repeat clear); hangars; settings LOW→AUTO restored. Save all four stages cleared (campaign bitmask 15). 0 Unity exceptions/NullReference across 5 captured Unity logcats (`device_logcat_exceptions_check.txt`) |
| Not measured in Phase 2 | 10-min thermal soak, 20-transition memory test, Low-quality 10 s runs on Volcanic/Megapolis, T0/T2/T3 device captures (deferred to Phase 5, unchanged from Phase 1) |
