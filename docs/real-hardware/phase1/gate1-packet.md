# Gate 1 Review Packet — Phase 1: Remaining Rockets, Launchers & Stage Exhaust (Round 4 — APPROVED GATE 1 technical)

**Date:** 2026-12-16 (round 4 — supervisor technical approval recorded; non-blocking notes applied)  
**To:** `gpt-6.3-astra` (supervisor) / human owner — **supervisor round-4 verdict: APPROVE GATE 1 (technical, pending human visual/play sign-off)**. Human visual/play sign-off remains pending; **Phase 2 is on HOLD pending human sign-off and authorization to proceed**. Non-blocking round-4 notes applied: hangar note now records 4/5 qualifying full-flight windows meeting every provisional 60 fps target (Arctic window 1 p90 17.5 ms, 0.5 ms over the 17.0 ms aim; p99 18.3 ms; >33.3 ms 0.3%), peak jank33 0.7% (Volcanic window 1); negative cases 20–21 strengthened to require **both** the strict-phase rejection and final-mode pending diagnostics.  
**Lead status:** Round-3 blocker fixed and re-verified: strict canonical string phases everywhere (numeric `phase: 0.5`/`1` rejected), Desert completeness derived directly from the 30 canonical IDs (not phase-filtered lists), numeric-phase bypass regressions added for **both** `--gate 0.5` and `--gate 1` (**21** negative cases total), remaining blanket flight-compliance wording qualified to qualifying full-flight windows only, stale 14-case reference corrected. Phase 1 structure/Arctic clearance/Low-quality/timing fixes from earlier rounds retained. Assets/runtime/APK are unchanged from the round-2 build (only validator, negative-test script, provenance/manifest hashes and docs changed). **27/27 Phase 1 manifest entries implemented** (24 vehicles + 3 stage exhaust FX), **57/94 total implemented**, **37 legacy_placeholder remaining** (Phases 2–4). `validate_hardware.py --gate 1` PASS, `--gate 0.5` PASS, **21/21 negative regressions** fail as expected, EditMode **93/93**, PlayMode **38/38**, campaign **36/36**, syntax pass. Final APK **148,887,650 bytes**, SHA-256 `71054EF83B5EDFB21388A2B3427C676E88E1CC7D48A97E08B07B7FA8225AFED8`, installed over save and captured on device. **Supervisor decision (round 4): APPROVE GATE 1 (technical, pending human visual/play sign-off).**

Full report: [report.md](report.md).

---

## 0. Round-3 (third) findings → fixes

| Round-3 finding | Severity | Resolution | Evidence |
|---|---|---|---|
| Desert phase-type inconsistency: membership check converted phases to strings while scope checks required literal `"0.5"`; Desert exhaust set to numeric `phase: 0.5` (legacy_placeholder, artifacts removed, counters reconciled) passed both gates with 29 Desert entries | High | Manifest membership now rejects any entry whose `phase` is not a canonical string (`"0.5"`, `"1"`, `"2"`, `"3"`, `"4"`) and requires the 30 canonical Desert IDs to remain literal string `"0.5"` and 27 Phase 1 IDs literal string `"1"`. Desert scope completeness is derived directly from the 30 canonical IDs with a strict `phase == "0.5"` string check (non-string/missing entries count as pending). New regressions run the numeric `phase: 0.5` bypass with all counters reconciled against both `--gate 0.5` (case 20) and `--gate 1` (case 21); both fail with strict-phase + final-mode pending diagnostics | `validate_hardware.py`; `validator-negative-test.txt` cases 20–21 |
| Blanket flight-compliance statements in report/gate1-packet; stale 14-case reference | Doc | Both blanket statements now apply to **qualifying full-flight windows only** (Arctic 2 / Volcanic 3; Megapolis mixed 97.9%/39.0% windows are not qualifying and no universal frame-time compliance is claimed). Negative report count updated from 14 to 21. Round-4 non-blocking refinement applied: of the five qualifying full-flight windows, **4 of 5 met every provisional 60 fps target**; Arctic window 1 (t=35.04) had p90 **17.5 ms** (0.5 ms over the provisional 17.0 ms aim) with p99 18.3 ms and >33.3 ms 0.3%; p99 ≤18.3 ms in all five; **peak jank33 0.7%** (Volcanic window 1); no universal compliance claim | `report.md`, `gate1-packet.md` |

---

## 0b. Round-2 (second) findings → fixes

| Round-2 finding | Severity | Resolution | Evidence |
|---|---|---|---|
| Desert scope validation derived mandatory membership from the mutable manifest: moving Desert exhaust to Phase 4 as legacy_placeholder and reconciling counters passed with 29 Desert entries (94 total) | High | Added `validate_manifest_membership()` with fixed canonical membership independent of counters: total 94 entries, unique IDs, 30 canonical Phase 0.5 Desert IDs required to exist with `phase == "0.5"`, 27 canonical Phase 1 IDs required with `phase == "1"`; extra/unexpected phase 0.5/1 IDs, reassigned IDs and duplicate IDs fail. New negative regressions: (15) Desert entry removed with counters reconciled 29/93; (16) Desert exhaust reassigned to phase 4 legacy_placeholder with reconciled counters; (17) duplicate Desert entry appended with reconciled counters 31/95 — all fail as expected | `validate_hardware.py`; `validator-negative-test.txt` cases 15–17 |
| Phase 1 FX validation checked artifact sets only for entries encountered: replacing Megapolis exhaust with an extra launcher binding and reconciling hardware/artifact counts 25/2 passed with 27 entries and 9 per stage | High | `validate_phase1()` now enforces canonical per-stage structure: exactly 9 canonical entries per stage (canonical rocket t0..t3 IDs, launcher t0..t3 IDs, canonical exhaust ID); each vehicle entry must have exactly one hardware binding whose prefab path/model matches the canonical tier prefab; 4 distinct rocket tier GUIDs and 4 distinct launcher tier GUIDs; canonical exhaust must be category `fx_audio`, carry no hardware bindings, and carry the complete canonical `Assets/Game/Resources/Vfx/<name>` artifact set; unexpected/substituted entries fail. New negative regressions: (18) Megapolis exhaust replaced by an extra launcher binding with counts reconciled 25/2 and 9 per stage; (19) Cinder Hauler t0/t1 prefab bindings swapped (all prefabs still bound, counts unchanged) — both fail as expected | `validate_hardware.py`; `validator-negative-test.txt` cases 18–19 |
| Megapolis timing documentation said flight was shorter than 5 s | Doc | Corrected in report/packet/budget/status: Megapolis flight lasted **6.40 s** (longer than 5 s) and spanned the 5 s probe window boundary, yielding two mixed flight windows (**97.9%** and **39.0%** flight), no 100%-flight window; 97.9% window 16.7/16.8/33.4 ms, jank33 1.4%, jank50 0.3%; universal frame-time compliance not claimed | `report.md`, `budget-sheet.md`, `DEVELOPMENT_STATUS.md` |

---

## 1. Round-1 findings → fixes (verified in round 2, retained)

| Round-1 finding | Severity | Resolution | Evidence |
|---|---|---|---|
| Gate 1 only rejected pending Desert entries in Gate 0.5 mode; Desert 29/30 with reconciled counters passed `--gate 1` | High | `--gate 1` now fails on any pending Phase 0.5 entry (`Gate 1 final mode: N required Phase 0.5 entries are still pending`), independent of scope counters. New negative case reproduces 29/30 Desert with reconciled `phase0_5_scope` + `scopeSummary` and fails as expected | `validate_hardware.py`; `validator-negative-test.txt` case 12 |
| Missing FX bindings passed: removing Megapolis exhaust artifacts (artifact count reconciled to 2) or removing Arctic vapor alone still passed | High | Validator requires every `implemented_phase1` entry to carry bindings/artifacts; vehicles exactly one hardware binding and no artifacts; each `fx.exhaust.*` entry must carry its complete expected artifact filename set (`arctic`: `ArcticExhaust.png` + `ArcticLaunchVapor.png`; `volcanic`: `VolcanicExhaust.png`; `megapolis`: `MegapolisIonExhaust.png`); stage provenance `fx` records must match the same set. Two new negative cases (Megapolis artifacts removed; Arctic vapor removed) fail with the required-set diagnostics | `validate_hardware.py`; `validator-negative-test.txt` cases 13–14 |
| Arctic hangar/preview showed Frost Pike disappearing into crawler; parked anchor world Y 6.062 below apron 6.600; verify assembled clearance + visible launch vapor | Medium | Presentation-only redesign of the Arctic crawler (no gameplay transform/anchor changes): split front/rear track pods (4-pod crawler-transporter layout) forming an **open central launch bay** (1.97 × 1.78 m through hull/deck), bridge rails above the fin sweep, rear lower chassis split around the dorsal-fin slot, rear-only cradle saddles on the far-side mast, rams moved outboard, side jaws removed where they crossed boosters/canards. **BVH clearance check: 0 intersecting face pairs for all 16 launcher T0–T3 × rocket T0–T3 combinations at the parked pose.** Frost Pike now reads fully (fins/skids/boosters to nose) in `device_hangar_arctic.png` and `preview-arctic-hardware.png`. Arctic launch vapor moved above apron/deck (48 particles, 1.0–2.6 s lifetime, authored `ArcticLaunchVapor` sheet); new PlayMode test verifies nonzero particles above apron + material; `device_arctic_launch_vapor.png` shows Frost Pike at 18 m after liftoff with the frost-vapor cloud trailing below | `build_arctic_vehicles.py`; `check_arctic_clearance.py`; `arctic-clearance-check.txt`; `FlightEffects.cs`; `Phase1FxPlayModeTests.cs`; screenshots |
| Low-quality PASS claimed without ≥10 s sampled flight (Megapolis probe had 6.43 s across two mixed windows) | Medium | Qualifying Low-quality run on **Arctic Harbor** (30 fps cap, 16.00 s flight): **2 full 100%-flight windows + 2 partial flight windows (10 s+ sampled)** all `33.3/33.4/33.4 ms` p50/p90/p99, avg 33.34, **jank50 0.0%**, frameN=cpuN=150; jank33 34.0/36.7% informational. Old 6.43 s Megapolis Low-quality capture removed; Megapolis Low quality no longer claimed as qualifying. Low-quality captures updated to final-APK Arctic (`device_low_quality_hangar/launch/flight/flight_b_arctic.png`) | `probe_low_arctic.txt`, `logcat_unity_low_arctic.txt`, `budget-sheet.md` |
| File counts understated; `device_flight_megapolis_a.png` misdescribed as building/gate vs gold route-marker diamond | Low | Corrected counts: **8 base FBX + 16 LOD FBX per stage** (24 base + 48 LOD total), **14 device screenshots**, **9 Unity previews**. Round-1 Megapolis flight_a really showed a close-up gold route-marker diamond; the round-2 final-APK recapture shows the Skyline Dart approaching a legacy bridge gate with gold markers | this packet, report, `docs/real-hardware/phase1/` |
| Human note: Skyline Dart twin trails faint at gameplay distance | Non-blocking | Stage-3 ion exhaust size raised 0.31–0.80 → 0.42–1.05 with full-white tint; recaptured `device_flight_megapolis_b.png` shows twin ion puffs behind the rocket; cosmetic Cyan override unchanged (neutral sheet + cyan tint) | `FlightEffects.cs`, screenshot |

---

## 2. Files changed (new/modified in `D:\Android development\rocket-game-for-android`)

**New content roots** (`Assets/Game/Content/Hardware/{Arctic,Volcanic,Megapolis}/`): **8 base FBX per stage** in `Models/Vehicles` (4 rockets + 4 launchers; 24 total), **16 LOD FBX per stage** in `Models/LODs` (48 total), `Materials` 13/12/12 `.mat`, `Prefabs/Vehicles` 8 prefabs per stage (24 total). Source `.blend` files: `D:\RocketHardware\source\{Arctic,Volcanic,Megapolis}\*.blend` (24; SHA-256 in provenance).

**Blender/pipeline scripts:**
- New: `Tools/RealHardware/blender/phase1_lib.py`, `build_arctic_vehicles.py`, `build_volcanic_vehicles.py`, `build_megapolis_vehicles.py`, `check_arctic_clearance.py`.
- Modified: `Tools/RealHardware/blender/collect_stats.py`, `build_lods.py` (add `--stage`; no-arg Desert behavior preserved; Desert provenance refreshed — no Desert assets touched).
- New: `Tools/RealHardware/build_phase1_fx_textures.py`, `build_phase1_artifacts.py`, `run_validator_negative_tests.py`.
- Modified: `Tools/RealHardware/validate_hardware.py` (`--gate 1`, `--stage`, `--report`; all Phase 0.5 checks preserved; new Gate 1 Desert-completeness + Phase 1 FX/binding coverage checks).

**Unity / runtime / tests:**
- `Assets/Game/Core/FlightEffects.cs` — authored stage exhaust/vapor materials, Arctic launch vapor above deck at visible framing, larger stage-3 ion exhaust, twin/cosmetic overrides kept independent, edit-mode-safe `Dispose`; Desert stage 0 unchanged.
- `Assets/Game/Editor/HardwareBuilder.cs` (`partial`), new `HardwareBuilder.Phase1.cs` (stage materials, FBX/LOD import + remap + LODGroup prefab builder, config wiring, `BuildPhase1Vehicles`, `unity-mesh-stats.json`), new `Phase1PreviewCapture.cs` (9 base-livery Unity previews).
- Configs wired (`RocketModels[4]` + `LauncherModels[4]` only): `Stage02_ArcticHarbor_Config.asset`, `Stage03_VolcanicCanyon_Config.asset`, `Stage04_MegapolisAtoll_Config.asset` (`EnvironmentHardware` stays null; audio/thumbnails untouched).
- New `Assets/Game/Tests/EditMode/Phase1HardwareTests.cs` (28 cases); new `Assets/Game/Tests/PlayMode/Phase1FxPlayModeTests.cs` (1 case).
- New VFX: `Assets/Game/Resources/Vfx/{ArcticExhaust,ArcticLaunchVapor,VolcanicExhaust,MegapolisIonExhaust}.png` (256×256 RGBA; ≤512 budget) + metas.

**Docs/manifest/evidence:** `docs/real-hardware/manifest.draft.json` (27 entries `implemented_phase1`, bindings/artifacts, `phase1_scope`, `scopeSummary`, status), `docs/real-hardware/phase1/*` (3 provenance ledgers, validation report, 21-case negative report, asset stats, clearance check log, build/LOD/probe/meminfo logs, 9 previews, 14 final-APK device screenshots, test summary/XMLs), `docs/real-hardware/phase0.5/provenance-desert.json` + `validation-report.txt` refreshed (hashes only, still PASS), `docs/real-hardware/README.md`, `budget-sheet.md`, `DEVELOPMENT_STATUS.md`, `THIRD_PARTY_LICENSES.md`.

---

## 3. Manifest excerpt / statuses

- `status`: `phase1-vehicles-exhaust-implemented-awaiting-gate1`
- `phase1_scope`: required **27**, implemented_hardware **24**, implemented_artifacts **3**, implemented_total **27**, pending **[]**; stages `arctic_harbor` 9/9, `volcanic_canyon` 9/9, `megapolis_atoll` 9/9.
- `scopeSummary`: total 94, implemented_total **57** (Phase 0.5 30 + Phase 1 27), legacy_remaining **37**.
- Phase 1 entries (`implemented_phase1`): Frost Pike t0..t3, Arctic launcher t0..t3, `fx.exhaust.arctic_harbor` (artifacts: `ArcticExhaust.png`, `ArcticLaunchVapor.png`); Cinder Hauler t0..t3, Volcanic launcher t0..t3, `fx.exhaust.volcanic_canyon` (`VolcanicExhaust.png`); Skyline Dart t0..t3, Megapolis launcher t0..t3, `fx.exhaust.megapolis_atoll` (`MegapolisIonExhaust.png`). Each vehicle entry carries `hardwareBindings` (prefab path/GUID, 3 mesh subassets fileID+FBX GUID, materials, `lodLevels: 3`).
- **No budget amendments** required: rockets 7 slots (≤8), launchers 6 slots (≤6), 3 LODs each.

---

## 4. Asset counts / budgets (actual Unity-imported mesh stats; Blender stats agree within a few triangles)

| Group | Slots | LOD0 tris | LOD1 tris | LOD2 tris | Bounds W×H×L (m) | Budgets (L0/L1/L2/slots) |
|---|---:|---:|---:|---:|---|---|
| Arctic Frost Pike T0–T3 | 7 | 7,776–10,716 | 4,510–6,214 | 2,176–3,000 | 3.00 × 2.32 × 5.10 | 45k/15k/5k/8 ✓ |
| Arctic split-pod crawler launchers T0–T3 | 6 | 14,760–20,884 | 8,532–10,736 | 3,534–3,536 | 4.23 × 4.52 × 6.54 | 40k/12k/4k/6 ✓ |
| Volcanic Cinder Hauler T0–T3 | 7 | 8,108–11,312 | 4,702–6,534 | 2,270–3,120 | 3.53 × 2.84 × 5.36 | 45k/15k/5k/8 ✓ |
| Volcanic crawler/erectors T0–T3 | 6 | 18,664–23,388 | 10,800 | 3,598–3,600 | 4.18–4.24 × 4.53 × 6.39 | 40k/12k/4k/6 ✓ |
| Megapolis Skyline Dart T0–T3 | 7 | 8,604–11,112 | 4,990–6,418 | 2,408–3,064 | 3.60 × 2.19 × 6.10 | 45k/15k/5k/8 ✓ |
| Megapolis gantry launchers T0–T3 | 6 | 13,148–17,544 | 7,624–10,174 | 3,600 | 4.20 × 4.52 × 6.36 | 40k/12k/4k/6 ✓ |

- 48 LOD FBX, 24 prefabs with LODGroup (.14/.045/0), LOD2 shadows off, collider-free, authored meshes only (no Unity primitives / `ArcadeArt` / `UV Box` / `Generated_`).
- Every rocket: exactly one `Nozzle anchor` at `(0, 0.02, -2.97)`, `Euler(0, 180, 0)`, forward −Z; nose +Z; tail plane −2.97. Stage 3 twin nozzles at x = ±0.23 match `GameBootstrap.secondExhaust` offsets.
- Launchers: base local y = −2.05 (rest on pad at `LaunchPosition.y - 2.4` with launcher root `LaunchPosition + (0,-0.35,0)`); Stage02 y=9 / Stage03/04 y=12 verified.
- **Arctic assembled clearance:** 16/16 launcher T0–T3 × rocket T0–T3 combinations at the parked 82° pose have **0 intersecting face pairs** (Blender BVH overlap); `arctic-clearance-check.txt`.
- Exhaust FX: 4 authored 256×256 sheets (`ArcticExhaust`, `ArcticLaunchVapor`, `VolcanicExhaust`, `MegapolisIonExhaust`); original numpy/Pillow; `FlightEffects` binds per stage; cosmetic Cyan override uses neutral `DesertExhaust` + cyan tint on every stage incl. twin stage 3.

---

## 5. Provenance / validator / tests

- `validate_hardware.py --gate 1` → **PASS** (`validation-report.txt`): manifest membership PASS (94 entries, 30 canonical Phase 0.5 IDs, 27 canonical Phase 1 IDs, unique IDs, strict canonical string phases independent of counters; Desert completeness derived directly from the 30 canonical IDs); all Phase 0.5 checks PASS; Phase 1 `[arctic]/[volcanic]/[megapolis]` each PASS (8 FBX + 16 LOD FBX + source `.blend` + scripts/runtime + complete FX artifact set + config wiring hashes); `SCOPE required_phase1=27 implemented_total=27 (hardware=24 artifacts=3) pending=0 legacy_remaining=37`; 24 Phase 1 prefabs budget/mesh/anchor/collider verified. `--gate 0.5` → **PASS**.
- Provenance: `docs/real-hardware/phase1/provenance-{arctic,volcanic,megapolis}.json`; `unity-mesh-stats.json` records actual Unity-imported tris/slots/bounds/anchor.
- Negative regressions: **21/21 fail as expected** (`validator-negative-test.txt`): 5 preserved Phase 0.5 cases + 6 original Phase 1 cases + 3 Gate 1 artifact/FX completeness cases (12–14) + 5 canonical membership/structure cases (15–19) + **2 numeric-phase bypass cases (20–21)**: Desert exhaust phase set to numeric `0.5` with legacy_placeholder, artifacts removed and counters reconciled fails both `--gate 0.5` and `--gate 1` and strengthened to require **both** the strict-phase rejection and final-mode pending diagnostics.
- Tests: syntax PASS; EditMode **93/93**; PlayMode **38/38** (incl. `ArcticLaunchBurstEmitsVisibleFrostVaporAboveApron`); campaign **36/36**; `test-summary.txt`, XMLs in `phase1/`. `ProjectSetup.Validate()` + Addressables content build succeeded.

---

## 6. Device evidence, performance, memory, APK (final build)

- **Final APK:** **148,887,650 bytes (142.0 MiB)**, SHA-256 `71054EF83B5EDFB21388A2B3427C676E88E1CC7D48A97E08B07B7FA8225AFED8`; installed `-r` over existing save on Redmi Note 8 Pro `cmkr6px47pugmzlv` (1080×2340 @440, API 36); under 220 MB target. (An intermediate iteration APK measured 164,844,664 bytes; the final reviewed APK is the 148,887,650-byte build above.)
- **Final-APK device captures (14 real 1080×2340 screenshots):**
  - Arctic: `device_hangar_arctic.png` (Frost Pike fully visible in open bay), `device_arctic_launch_vapor.png` (liftoff at 18 m with visible pale frost-vapor cloud below + cyan exhaust trail), `device_flight_arctic_a.png` (171 m flown; exhaust + vapor puffs), `device_flight_arctic_b.png`, `device_low_quality_hangar_arctic.png`, `device_low_quality_launch_arctic.png`, `device_low_quality_flight_arctic.png` (762 m flown, rocket + exhaust/vapor readable), `device_low_quality_flight_arctic_b.png`.
  - Volcanic: `device_hangar_volcanic.png`, `device_flight_volcanic_a.png`, `device_flight_volcanic_b.png`.
  - Megapolis: `device_hangar_megapolis.png`, `device_flight_megapolis_a.png` (Skyline Dart approaching legacy bridge gate with gold markers), `device_flight_megapolis_b.png` (twin ion exhaust puffs in city corridor).
  - Base-livery/tier previews (Unity batch renders, **not device**): 9 files `preview-{arctic,volcanic,megapolis}-{hardware,rockets,launchers}.png`.
- **Device observations:** Megapolis accessible on existing save (UNLOCKED • 0 m); Missile Lv 9 → Tier 1 shown; Glacier cosmetic equipped (pale-blue hulls on device; base palettes in previews); LOW quality used for qualifying run and restored AUTO (screenshot-verified); legacy terrain/targets remain (Phase 1 scope); 0 Unity exceptions across captured runs; no save schema change.
- **Frame probe (AUTO 60 fps, 5 s windows, final APK):**
  - Arctic: 2 full flight windows — 16.7/17.5/18.3 ms (jank33 0.3%, jank50 0.0%, 298/298) and 16.7/17.0/18.3 ms (jank33 0.0%, jank50 0.0%, 300/300); flight 16.01 s. p90 ≤17.0 aim met in window 2, exceeded by 0.5 ms in window 1; p99 ≤18.3, >33.3 ms ≤0.3%.
  - Volcanic: 3 full flight windows all 16.7/16.8/17.5 ms (jank33 0.7/0.3/0.0%, jank50 0.0%, 297/299/300 = cpuN); flight 19.30 s.
  - Megapolis: flight 6.40 s (crash auto-return; longer than 5 s) spans the 5 s probe window boundary → two mixed flight-bearing windows (97.9% flight at t=300.09; 39.0% flight at t=305.11), no 100%-flight window. The 97.9%-flight window measured 16.7/16.8/33.4 ms p50/p90/p99, jank33 1.4%, jank50 0.3%; **not claimed as passing 60 fps steady-flight target and no universal frame-time compliance is claimed**; flagged for Gate D/Phase 5 with steered/longer flight.
  - **Hangar note:** hangar windows across all stages measured dtAvg 25.00 ms (40 fps alternation 16.7/33.3 ms, jank50 0.0%, p99 34.1 ms) vs 16.7 ms round-1; thermals normal (thermal status 0, CPU/GPU 45 °C, battery 47.8 °C); cause not isolated in Phase 1; documented for Gate D/Phase 5 profiling. **Only the five qualifying full-flight windows (Arctic 2, Volcanic 3) are considered, and 4 of 5 met every provisional 60 fps target (p90 ≤17.0 ms, p99 ≤33.3 ms, >33.3 ms <1%); Arctic window 1 (t=35.04) had p90 17.5 ms (0.5 ms over the provisional aim) with p99 18.3 ms and >33.3 ms 0.3%; p99 ≤18.3 ms in all five and peak jank33 0.7% (Volcanic window 1). The Megapolis mixed windows are non-qualifying and universal frame-time compliance is not claimed.**
  - **Low quality Arctic (qualifying ≥10 s):** flight 16.00 s; 2 full 100%-flight windows + 2 partial flight windows; all **33.3/33.4/33.4 ms** p50/p90/p99, avg 33.34, **jank50 0.0%**, frameN=cpuN=150; jank33 34.0/36.7% informational; passes amended 30 fps threshold (p90 ≤34, p99 ≤50, >50 ms <1%).
- **Memory in flight:** Arctic PSS 392,331 KB / RSS 533,182 / Graphics 129,418; Volcanic 409,637 / 551,466 / 140,790; Megapolis 418,789 / 560,618 / 144,130 (vs Phase 0.5 Desert flight 394,679 KB: −2,348 / +14,958 / +24,110 KB).
- Not run in Phase 1 (Phase 5): 10-min thermal soak, 20-transition memory test, Low-quality 10 s runs on Volcanic/Megapolis, device captures of T0/T2/T3 tiers.

---

## 7. Known limitations / risks

1. Device save uses Glacier livery (pale-blue tint on hull slots); standard Arctic cream/navy, Volcanic charcoal/copper and Megapolis graphite/teal are shown in the 9 Unity previews, along with T0/T2/T3 (device shows Tier 1 only).
2. Legacy environments/targets/audio/thumbnails remain for these maps (Phase 1 scope; 37 legacy entries for Phases 2–4).
3. Megapolis AUTO flight lasts 6.40 s and spans the 5 s probe window boundary → two mixed windows (97.9% and 39.0% flight, no 100%-flight window), with jank33 1.4% and one >50 ms frame in the 97.9% window; universal frame-time compliance is not claimed. Low-quality qualifying run is on Arctic; Megapolis Low quality not measured.
4. Hangar probe windows show 25 ms avg (40 fps alternation) across stages on the final APK; of the qualifying full-flight windows (Arctic 2, Volcanic 3), 4 of 5 met every provisional 60 fps target, while Arctic window 1 exceeded the p90 aim by 0.5 ms (17.5 ms) with p99 18.3 ms and >33.3 ms 0.3%; peak jank33 0.7%; the Megapolis mixed windows are non-qualifying and no universal frame-time compliance is claimed; cause of the hangar regression not yet isolated (documented for Gate D/Phase 5).
5. At 82° pitch the parked nozzle anchor is 0.54 m below the apron plane (anchor contract/gameplay transform preserved); the open-bay crawler keeps the rocket visually clear with zero launcher–rocket mesh intersections, and the tail below the apron plane is hidden inside the open bay.
6. No budget amendments; 7 rocket slots / 6 launcher slots. No third-party assets added (original Blender meshes + procedural Python textures; existing ambientCG CC0/procedural surface sets reused).
7. Human visual/play sign-off requested separately; never fabricated. Build churn in `.utmp/` and `addressables_content_state.bin` reverted at handoff.

---

## 8. Requested supervisor decision

Review the round-4 fixes and fresh evidence: strict canonical string phases and canonical-ID-derived Desert completeness (numeric `phase: 0.5` bypass with reconciled counters fails both `--gate 0.5` and `--gate 1`; cases 20–21), canonical manifest membership (fixed 94-entry / 30 Desert ID / 27 Phase 1 ID enforcement; removal/reassignment/duplicate regressions with reconciled counters fail), canonical per-stage Phase 1 structure (4 distinct rocket tiers + 4 distinct launcher tiers + 1 canonical exhaust per stage; substitution and tier-swap regressions fail), **21/21 negative cases** passing, flight-compliance claims restricted to qualifying full-flight windows only (Arctic 2 / Volcanic 3; Megapolis mixed 97.9%/39.0% non-qualifying), corrected Megapolis 6.40 s timing docs and stale 14-case reference; round-2 closures retained (Arctic clearance 16/16 clear + open-bay redesign + visible launch vapor, qualifying ≥10 s Low-quality Arctic run, corrected counts/descriptions, unchanged final APK SHA/size and test results). Supervisor round-4 verdict: **APPROVE GATE 1 (technical, pending human visual/play sign-off)**; human owner visual/play sign-off and Phase 2 authorization remain pending (Phase 2 on HOLD).

**APPROVE GATE 1** (technical; human visual/play sign-off still required) — or **REVISE** with blocking findings — or **STOP**.
