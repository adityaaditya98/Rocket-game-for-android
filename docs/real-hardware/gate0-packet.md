# Gate 0 Packet — Real Hardware Upgrade Phase 0

**From:** Lead (Phase 0 audit)  
**To:** `gpt-6.3-astra` (supervisor) + human owner  
**Date:** 2026-12-15  
**Status:** Gate 0 **technically APPROVED by gpt-6.3-astra (v3 review)**; Phase 0.5 remains blocked on the owner decisions + baseline-exception acceptance in §5/§7

---

## 1. Deliverables checklist (master prompt §9)

| Required Phase 0 deliverable | Artifact | Status |
|---|---|---|
| Current-state gap audit (files/prefabs, existing PBR reuse, screenshots) | [phase0-audit.md](phase0-audit.md), screenshots in [baseline/](baseline/) | Done (Megapolis/target-approach device gaps noted) |
| Hardware manifest draft (type, count, dimensions, priority, budget) | [manifest.draft.json](manifest.draft.json) - **94 entries; 30 Phase 0.5/P0 entries; every entry has count + dimensions + priority** | Draft complete; FBX/mesh-subasset bindings deferred to Phase 0.5 |
| Verified pipeline + license/sourcing recommendation | [pipeline-proposal.md](pipeline-proposal.md) | Done; Blender not installed but portable 4.5.9 zip verified reachable (399 MB) |
| Art-bible one-pager + budget/threshold sheet | [art-bible.md](art-bible.md), [budget-sheet.md](budget-sheet.md) | Done; real reference board and thresholds need approval |
| Gate 0 packet + human decisions | This document | Resubmitted after revision |

---

## 2. Key findings (evidence summary)

1. **PBR texture pass already landed and should be preserved:** 50 surface files (53.41 MB, ambientCG CC0 + original procedural maps), `SurfaceLibrary`, `ArcadeTexturePostprocessor`, `ArcadeLook`, upgraded water/sky; 22–28 env materials, 3–6 rocket materials; latest saved tests EditMode 51/51, PlayMode 37/37. Working tree has ~3,000 uncommitted texture-pass files — checkpoint/branch before Phase 0.5.
2. **Geometry remains low-poly/procedural:** rockets 220–328 tris; launchers 108–288 tris; stage environments 4,032 / 5,114 / 8,518 / 16,960 tris. **0** built-in Unity primitive mesh references because `ArcadeArt` emits custom 12-tri UV boxes/8-sided rings — validator must use a manifest allowlist + phase-aware category/stage exemptions, not a primitive-only check.
3. **Runtime integration gap:** `GameBootstrap.BuildVisuals()` constructs rockets/launchers via `ArcadeArt` at runtime; preview prefabs don't drive gameplay. Phase 0.5 needs a catalog/prefab provider wired into runtime and preview generation.
4. **Variant contract corrected:** 16 rocket prefabs (4 stages × 4 tiers) + 16 stage launcher prefabs (+ 9 legacy generic preview prefabs); skins are dynamic material swaps. No extra “4 variants” axis.
5. **Device baseline + probe evidence (Redmi Note 8 Pro, 1080x2340):**
   - Baseline APK 103,655,453 bytes (98.85 MiB), installed 17:05; diagnostic probe APK rebuilt 21:57 at 119,608,239 bytes (dev-only deduplicated probe, otherwise same source), installed 21:58; +16 MB delta to investigate in Phase 0.5.
   - Hangar + flight screenshots for Desert, Arctic, Volcanic; Megapolis locked on device save (current 16:57 preview placeholder; owner exception/capture requested).
   - Screen-record evidence clips (540p): reproducible mpdecimate counts **584/598 changed** (Desert flight 9.98 s) and **2/357** (static hangar) - secondary sanity signal only; commands/log in [screenrecord_analysis.txt](baseline/screenrecord_analysis.txt).
   - **Validated FrameTiming probe on device (deduplicated, 5 s windows, explicit `flight_start` event at t=17.07):** two complete `context=flight, flightPct=100.0` Desert windows: frame interval p50/p90/p99 **16.7/16.8/17.4 ms** both, avg 16.67 ms, **0% frames >33.3 ms** (jank >17 ms 6.0% then 6.3%), cpuN=300=frameN=300; CPU `cpuFrameTime` 16.7/17.0/17.5 and 16.7/16.9/17.2 ms. Warm hangar windows (t=5-10 s / t=10-15 s): 16.7/16.8/17.5 ms, 0.3% >33.3 ms, CPU 16.7/17.0/19.6 and 16.7/17.0/17.6 ms. Mixed window (t=15-20 s, 59% flight) excluded. **GPU timing unavailable** (earlier probe revision returned gpuN=0; v3 does not emit gpuN). Logs: [frame_probe_summary.txt](baseline/frame_probe_summary.txt). No gameplay code changed.
   - Memory: Desert flight PSS 358,215 KB / RSS 496,978 KB / Graphics 110,094 KB (Native Heap `Pss Total=0`, Heap Size 55,316 KB); Arctic hangar PSS 349,929 KB / RSS 488,374 KB / Graphics 104,746 KB. Pre-flight temps CPU/GPU 45.0 C, battery 34.2 C; no thermal soak yet.
   - SurfaceFlinger --latency and gfxinfo framestats expose no frame stats for this Unity SurfaceView on this ROM; probe is the validated fallback (CPU/frame interval only; GPU time unavailable; 10-min thermal soak/all-stage samples pending Phase 0.5).
6. **Pipeline:** Blender absent; glTF importer absent; built-in FBX import **verified by probe** (Cylinder.fbx: ModelImporter found, 192 verts / 124 tris / 1 submesh / bounds 1x1x1 m, prefab instantiated, RESULT PASS; [fbx_import_probe.txt](baseline/fbx_import_probe.txt); batch Editor shutdown returned 0xC0000005 after writing PASS - CI behavior to check in Phase 0.5). Portable Blender 4.5.9 (HEAD verified 399,051,129 bytes) recommended; ambientCG/Poly Haven APIs reachable (CC0/CC-BY supplement); no paid packs assumed.
7. **Readability/contracts preserved:** Low quality hides `StageWorld.Details` and disables post; gameplay-critical target/hazards/routes are top-level and must stay so. Beacon colors: gold Desert/Arctic/Megapolis, cyan-white Volcanic. Material caps: env ≤40, rocket ≤8, launcher ≤6.

---

## 3. Phase 0.5 proposal (after approval)

**Desert Outpost vertical slice only** — prove the whole pipeline on one complete stage through actual Android gameplay before mass production:

- Install portable Blender 4.5.9 to `D:\Tools\`, create `Tools/RealHardware/` headless scripts/build docs, add provenance ledger + manifest finalization + phase-aware validator.
- Produce: all 4 Dune Runner tiers + 2 skin swaps via catalog; 4 Desert erector-launcher tiers; Coastal Command Ship + debris; Desert sea stacks/arches/needle/wrecks/rock teeth/survey arch/launch site; Desert Cash Core/beacon/UI items; Desert FX/audio slice.
- Wire runtime catalog/prefab path (`BuildVisuals`), regenerate prefabs/scenes/previews via `ProjectSetup`, keep Hard Cut coordinates/colliders/hitboxes unchanged; update tests intentionally with review.
- Run syntax/campaign/EditMode/PlayMode, build/install APK, capture real device hangar/flight/approach screenshots, record p50/p90/p99 frame timing via approved fallback, memory, APK size, Low-quality readability, provenance/validator evidence.
- Gate 0.5: `gpt-6.3-astra` + human review the slice (look/feel/realism/performance) before Phases 1–5.

**Phases 1–5 (scaled):** 1 remaining 12 rockets + 12 launchers → 2 remaining 3 targets/debris → 3 remaining 3 stage landmark/environment kits → 4 items/UI/FX/audio polish → 5 hardening, 20-flight soak, final validator + device passes + release checks. See [budget-sheet.md](budget-sheet.md) for effort estimate.

---

## 4. Supervisor review request (gpt-6.3-astra)

Please review Phase 0 evidence/artifacts for:
1. Correctness/consistency against the actual repo and master prompt.
2. Soundness of the recommended hybrid pipeline, runtime catalog integration, validator design and provenance/license requirements.
3. Whether the provisional thresholds and Phase 0.5 scope are sufficient to start, and what must be fixed before Gate 0 approval.
4. Any missing risks/evidence (including the Megapolis lock and frame-time fallback).

---

## 5. Exact human decisions needed before Phase 0.5

1. **Blender approval:** Allow downloading/extracting portable **Blender 4.5.9 Windows x64** (399 MB zip, verified URL) to `D:\Tools\` and running it headless.
2. **Sourcing/license budget:** Approve hybrid **original Blender + CC0/CC-BY supplement** policy with **no paid asset packs** by default. If you want paid packs, state a budget/approval process.
3. **Editable source storage:** Choose (a) commit `.blend` sources under `ArtSource/RealHardware/` or (b) keep editable `.blend`/reference downloads under `D:\RocketHardware\source\` with hashes/repro notes while committing only runtime FBX/textures. (Repo has no LFS; D: has ~698 GB free.)
4. **Import path:** Approve FBX via Unity built-in importer into `Assets/Game/Content/Hardware/...`; confirm adding a glTF package is out of scope unless separately approved.
5. **Performance thresholds + instrumentation:** Approve revised provisional thresholds in [budget-sheet.md](budget-sheet.md) §2 (rounding tolerance, 60 FPS jank, thermal windows); the dev-only FrameTiming probe (`Phase0FrameProbe.cs`) is already validated and logs percentiles. Confirm keeping it in development builds and extending in Phase 0.5; GPU timing is unavailable on this device.
6. **Art direction & reference board:** Confirm grounded near-future military realism and [art-bible.md](art-bible.md); approve/provide real-world reference priorities (or delegate selection to lead with supervisor check).
7. **Megapolis baseline gap:** Either unlock Megapolis Atoll on the connected device/save, or approve using the current 16:57 preview plus capturing it during Phase 0.5.
8. **Git checkpoint:** Approve creating a checkpoint commit/branch for the current 15 Dec texture pass (dirty tree ~3,000 files) before Phase 0.5 asset work; no destructive git operations will be run.
9. **Go/No-Go Phase 0.5:** Confirm starting the Desert Outpost vertical slice.

---

## 6. Supervisor verdict / revision log

- **Review v1 (gpt-6.3-astra): REVISE BEFORE GATE 0.** Required fixes: correct Native Heap PSS; correct Megapolis target distance (7,000 m, not 6,760 m); manifest counts/dimensions/priority completeness + Phase 0.5 UI scope; reproducible screenrecord counts; FBX import proof; real frame-time percentiles; stage-local Addressables, independent cosmetic flags, mesh-subasset identifiers, validator coverage of runtime/UI assets; Desert exemptions expire at Gate 0.5; threshold rounding/60 FPS/thermal details; all-four-stages/Megapolis/Low-quality baseline exception.
- **Revision applied (this packet):** all factual errors fixed (Native Heap PSS 0/Heap Size 55,316 KB; Megapolis target 7,000 m behind 6,760 m Bridge 6); manifest now 94 entries with count+dimensions+priority and 30 P0 Phase 0.5 entries incl. shared upgrade/shop UI + Desert thumbnail; FBX probe PASS; FrameTiming probe installed on device and CPU/frame percentiles captured (GPU unavailable); saved screenrecord counts reproduced with logs; probe code (dev-only) + `enableFrameTimingStats: 1` added, no gameplay change; pipeline/validator expanded for stage-local Addressables, independent cosmetic flags, FBX mesh-subasset GUID/fileID bindings, runtime/UI coverage and Gate 0.5 Desert exemption expiry; thresholds refined with rounding tolerance, 60 FPS jank and thermal sampling windows. Remaining owner-approved baseline exceptions requested: Megapolis locked, all-four target-approach captures, Low-quality device capture, 10-min thermal soak, reference board approval.
- **Review v2 (gpt-6.3-astra): REVISE AGAIN - one evidence issue.** Previous must-fixes verified; blocking issue: Phase0FrameProbe appended overlapping FrameTiming histories (9600 CPU samples per 300 frames) and logs lacked gameplay-state markers for full flight windows. Also requested explicit owner exceptions and noted 3 nonblocking follow-ups.
- **Revision v3 applied:** probe rewritten to request only newest timing per frame and deduplicate by frame timestamps (cpuN=frameN), polling `RocketController.Flying` to log `flight_start`/`flight_end` events and per-window `context`/`flightPct`; rebuilt diagnostic APK (21:57, 119,608,239 bytes), reinstalled (21:58), recaptured hangar + Desert flight: two complete `context=flight flightPct=100.0` windows p50/p90/p99 16.7/16.8/17.4 ms, cpuN=300=frameN=300 (see baseline/frame_probe_summary.txt). Manifest UI texture budget clarified for 1280x720 thumbnails (primary_texture_px 2048); follow-ups listed below. Owner-approved baseline exceptions requested in section 5.
- **Review v3 (gpt-6.3-astra): APPROVE GATE 0 (technical review passes).** Blocking timing evidence verified fixed (deduplicated CPU samples, 300=300, 100% flight context, both windows meet provisional 60 FPS thresholds). Three nonblocking doc corrections applied after review: warm hangar windows labeled t=5-10 s / t=10-15 s (t=15-20 s is mixed); `gpuN=0` attributed to the earlier probe revision; UI item-art budget row added (512 px cards/shop icons, 1280x720 thumbnails allowed, 2K cap). **Phase 0.5 remains blocked on explicit owner acceptance of §5 decisions + §7 baseline exceptions.**

---

## 7. Requested owner-approved baseline exceptions & nonblocking follow-ups

**Explicit baseline exceptions requested (must be named in Gate 0 approval):**
1. Megapolis Atoll is locked on the current device save: device baseline uses the 16:57 generated 16:9 preview, not on-device 1080x2340 screenshots; on-device capture happens in Phase 0.5 after unlock.
2. Target-approach screenshots for all four stages and Low-quality device captures are deferred to Phase 0.5 (current baseline has hangar + ~3 s post-launch flight captures for Desert/Arctic/Volcanic; Megapolis preview only).
3. Frame timing baseline is one 10 s Desert flight sample + warm hangar windows; remaining stages, 30 FPS floor-forced samples, and 10-minute thermal soak are deferred to Phase 0.5. GPU frame time is unavailable on this device/renderer via FrameTiming.
4. Real-world reference boards and art-bible sign-off are owner approvals before Phase 0.5 asset production.

**Nonblocking follow-ups for Phase 0.5:**
- Investigate the ~16 MB increase between the 17:04 baseline APK (103.66 MB) and 21:57 diagnostic rebuild (119.61 MB) despite only adding the dev-only probe.
- Investigate Unity batch Editor shutdown exception 0xC0000005 after the FBX probe wrote PASS (import itself verified).
- Keep 1280x720 map-thumbnail textures inside the revised UI texture budget (primary_texture_px 2048; manifest updated).
