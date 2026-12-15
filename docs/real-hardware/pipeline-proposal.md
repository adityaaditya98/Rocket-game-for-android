# Real Hardware Pipeline & Licensing Proposal (Phase 0)

**Recommended option: Hybrid portable-Blender headless pipeline + curated CC0/CC-BY supplements, FBX import through Unity’s built-in importer, prefab-based runtime integration, and a manifest-backed validator.** No mass downloads or installs were performed in Phase 0; this document records verified availability and the decisions needed at Gate 0.

---

## 1. Environment actually verified (2026-12-15)

| Capability | Status | Evidence / note |
|---|---|---|
| Unity Editor | Available | `C:\Program Files\Unity\Hub\Editor\6000.3.22f1\Editor\Unity.exe`; project 6000.3.22f1, URP 17.3.0, Addressables 2.10.3, Input System 1.20.2 |
| Android SDK / adb | Available | Device `cmkr6px47pugmzlv` Redmi Note 8 Pro connected and captured |
| Python | Available | Python 3.15 with Pillow, numpy, scipy, imageio_ffmpeg; pip 26.3; PyPI reachable (HTTP 200) |
| Blender | **Not installed** | No `blender` command / Blender Foundation folder found |
| Portable Blender availability | **Verified downloadable** | `https://download.blender.org/release/Blender4.5/blender-4.5.9-windows-x64.zip` HEAD HTTP 200, **399,051,129 bytes (~381 MiB)**, directory listing reachable |
| glTF importer in Unity | **Not present** | `Packages/manifest.json` has no glTF/glb package; use FBX built-in or request package approval |
| FBX round-trip probe | **Passed** | Copied a package `Cylinder.fbx` into a temporary probe folder, imported through Unity `ModelImporter`, read mesh stats (192 verts / 124 tris / 1 submesh / bounds 1×1×1 m) and instantiated the prefab; [fbx_import_probe.txt](baseline/fbx_import_probe.txt). Probe files removed after test. *Editor batch process returned Windows 0xC0000005 at shutdown after writing PASS — investigate CI behavior in Phase 0.5.* |
| Frame timing probe | **Validated on device** | Added dev-only `Assets/Game/Core/Phase0FrameProbe.cs` + `enableFrameTimingStats`; deduplicated logcat `ROCKET_FRAME_PROBE` captured CPU/frame-interval percentiles with flight_start/context markers in hangar & Desert flight; GPU timing unsupported (earlier probe returned gpuN=0). See [phase0-audit.md](phase0-audit.md) section 2. |
| ambientCG | Reachable | Homepage HEAD HTTP 200; models API HTTP 200 (~8.7 KB response); textures already used under CC0 |
| Poly Haven | Reachable | Homepage HEAD HTTP 200; models API HTTP 200 (~550 KB JSON) |
| Winget / curl / tar | Present | `winget`, `curl.exe`, `tar.exe`; portable Blender zip needs no installer/admin if extracted to D: |
| Disk space | Ample on D: | D: ~698 GB free, C: ~54 GB free |
| Repo state | Dirty / concurrent work | ~3,000 modified/untracked files from 15 Dec PBR texture pass; do not reset; checkpoint/branch first |
| Existing asset tooling | Present | `ProjectSetup` generators, `HardCutPreview`, `ArcadeTexturePostprocessor` (only `Resources/Surfaces`), `SurfaceLibrary`, `ArcadeLook`, 51 EditMode + 37 PlayMode tests |

---

## 2. Options considered

| Option | Description | Pros | Cons | Verdict |
|---|---|---|---|---|
| **A. Portable Blender + curated CC0/CC-BY + FBX** | Download Blender 4.5.9 portable to a D: tools folder, run headless Python + authored `.blend` scenes to build hero hardware; supplement with CC0/CC-BY bases/props; export FBX; import with Unity built-in importer | Full control of silhouettes and contracts; reproducible scripts; no new Unity package; license-clean | Requires owner approval to download Blender (~381 MiB); significant modeling effort; `.blend` source storage policy needed | **Recommended** |
| B. Source-only CC0/CC-BY assets | Rely entirely on Poly Haven/ambientCG/other libraries and clean up in Blender | Fastest start, free licenses | Poly Haven/ambientCG have few/no suitable sci-fi launchers, capital ships, hero rockets; harder to match hitboxes/anchors; quality varies | Fallback supplement only |
| C. Paid commercial packs | Buy high-end military/sci-fi vehicle packs | Highest starting fidelity | Cost/budget unknown; style mismatch; license/export constraints; still need contract adaptation | Only if owner explicitly approves budget and licenses |

**No paid packs are assumed or required for the recommended plan.**

---

## 3. Recommended Phase 0.5 pipeline (Desert slice first)

### 3.1 Tools setup (needs Gate 0 approval)

1. Download `blender-4.5.9-windows-x64.zip` to a temp folder, verify SHA-256, extract to `D:\Tools\blender-4.5.9-windows-x64\` (outside git).
2. Confirm `blender.exe --version` and headless Python: `blender --background --python Tools/RealHardware/blender/<script>.py`.
3. Keep third-party raw downloads in `D:\RocketHardware\sources\` (outside repo), with `SHA-256` + source/license records in the manifest/provenance ledger.
4. Optional: use Blender’s glTF/FBX importers to bring CC0 reference/base meshes in, but **export runtime assets as FBX** for Unity’s built-in importer. Adding a glTF package to Unity is out of scope unless separately approved.

### 3.2 Blender authoring approach

- **Procedural hard-surface scripts** in `Tools/RealHardware/blender/` for repeatable parts (rings, engine bells, panel arrays, truss segments, hydraulics, rivets, tracks, bridge modules) plus authored `.blend` hero scenes composed via those scripts/manual editing.
- **Custom hero assets** (Dune Runner all tiers, 8×8 Desert erector truck, Coastal Command Ship, desert rock/arch/wreck kit, Cash Core/beacon) are created originally in Blender based on the approved real-world reference board. CC0 models/surfaces may be used as raw material where quality and license fit.
- Bake/author normal, ambient occlusion/roughness/metalness and emission where needed; use trim sheets/atlases; generate LODs (LOD0/1/2) with measured tri counts; keep collision proxies separate and simple (boxes/convex hulls authored or auto-generated).
- Preserve exact **nozzle anchor** transforms, rocket origin/orientation, launch rail pose, target center/hitbox envelopes, and obstacle collider footprints (read current prefab/scene values from Unity before modeling).
- Store source files in `ArtSource/RealHardware/` if the owner accepts binary source in git, **or** keep `.blend` + reference boards under `D:\RocketHardware\source\` with hashes/repro notes in the manifest. Runtime-required FBX/texture files are committed under `Assets/Game/Content/Hardware/...` (decision needed at Gate 0).

### 3.3 Unity import & material setup

- Runtime content root proposal: `Assets/Game/Content/Hardware/<category>/<asset>/...` with `.fbx`, textures, and prefabs; authored prefabs reference these assets. Avoid `Resources/` for new large hero textures (current `Resources/Surfaces` is already 53.4 MB / 50 files and contributes to the 98.9 MB APK).
- Unity built-in FBX importer; validate scale (1 unit = 1 m), normals/tangents, readable off, mesh compression, animation off unless used.
- Textures: extend import automation with sibling postprocessor rule(s) for the new content root using the existing convention: `BaseColor` sRGB, `Normal` normal map, `Mask` linear (R metallic, G AO, A smoothness); or pack/reuse existing surfaces when appropriate. Keep `ArcadeTexturePostprocessor` behavior for `Resources/Surfaces` and `TextureUpgradeTests` green.
- Materials: URP Lit/Simple Lit, atlased/trim-sheeted; enforce per-rocket ≤8 material slots and per-stage ≤40 environment materials (current 22–28). Emissive materials bucketed (current soft/bright approach) to control variants.
- Addressables: per-stage groups hold that stage’s hardware prefabs/textures/scenes; no cross-stage dependencies; `ProjectSetup.Validate()`/Addressables build must pass.

### 3.4 Runtime integration (the current gap)

Current: `GameBootstrap.BuildVisuals()` calls `vehicleArt.Launcher(...)` and `vehicleArt.Rocket(...)` at runtime (`Assets/Game/Core/GameBootstrap.cs:197–216`); preview prefabs in `GeneratedCore/Vehicles/Prefabs` are only previews.

Proposed:
1. Add a `RocketHardwareCatalog` ScriptableObject (or equivalent) mapping `(stageId, tier)` → rocket prefab, launcher prefab, material-slot descriptors, optional nozzle anchor metadata. **Cosmetic flags stay independent**: Glacier hull paint, Cyan exhaust and Olive launcher finish must each toggle without coupling or selecting a different model prefab (or catalog must explicitly key each independent mask combination).
2. Add a small runtime instantiator used by `GameBootstrap.BuildVisuals()`: instantiate catalog prefabs under the existing `model` / `launcher` groups, apply cosmetic materials by renderer/material-slot descriptors, preserve `Nozzle anchor` lookup for `FlightEffects.AttachExhaust`, keep no colliders on visual models.
3. **Stage-local Addressables loading/release:** hero prefabs/textures must live in their stage’s Addressables group and load/release with that stage (no cross-stage dependency, no permanent `Resources` duplication). Validate dependency closure and memory release per stage.
4. **Mesh subasset identifiers:** for multi-mesh/multi-material FBX, the manifest/validator records FBX GUID + fileID (mesh subasset) + prefab GUID per approved renderer/renderer-root, so approval cannot be bypassed by swapping mesh subassets inside an approved FBX.
5. Replace hero geometry generation in `ProjectSetup.GenerateRocketVariants()` with prefab export/derivation from the catalog (so previews use the same real assets); keep legacy `ArcadeArt` fallback only where needed for helper/icons until replaced, never as the final hero visual.
6. Stage landmarks: change `HardCutCourse`/`StageArt` placement to instantiate authored prefab kits at the same gameplay coordinates; keep root naming and `StageWorld` contracts (`Target`, `Debris`, `Details`, `Hazards`, `GoldRoute`, `RiskRoute`, `CashCore`). Keep gameplay colliders/proxy envelopes exactly as tested; do not attach colliders to decorative children; keep `Details` grouping rules so Low quality hides only non-essential set dressing.
7. `ProjectSetup.PersistMeshes()` must not rewrite/mangle imported FBX meshes; it should only persist runtime-generated helper meshes/materials. Update `HardCutPreview`/thumbnails to use the new prefabs; keep `CaptureStagePreviews` runnable for all four stages.

### 3.5 Asset manifest, provenance & validator

- **Runtime manifest:** promote [manifest.draft.json](manifest.draft.json) to `docs/real-hardware/manifest.json` with final IDs, prefab GUID/path, mesh GUID(s), budget values, license IDs, and stage/category status.
- **Provenance ledger:** `docs/real-hardware/provenance-hardware.json` plus human-readable `.md`; fields per asset: `assetId`, `category`, `stage`, `sourceKind` (original/cc0/cc-by/commercial), `author`, `sourceUrl`, `license`, `licenseEvidence` (URL/screenshot/text path), `downloadedAt`, `sha256` of imported FBX/textures and source archive, `modifications`, `sourceFilesIncluded` + where, `redistributionNotes` (including any source-file restrictions), `triCounts` and `textureSizes`. Update `THIRD_PARTY_LICENSES.md`; append to `docs/provenance-textures.md` for any new textures.
- **Validator (phase-aware):** Editor/batch validator with manifest allowlist. It must not rely on checking Unity built-in primitives:
  - Walk shipped stage prefabs + vehicle catalog prefabs + **runtime catalog/`GameBootstrap` vehicle provider + UI icon/item prefabs**; every renderer must resolve to a manifest-approved asset entry (prefab GUID + FBX GUID + mesh subasset fileID whitelist).
  - When a renderer/mesh is not approved, fail **unless** an explicit legacy exemption exists for that **asset category + stage** (e.g. `{"category":"landmark.desert.arches","stage":"desert_outpost","expiresGate":"0.5"}`). Exemptions expire at the gate that upgrades that category; **all Desert Outpost legacy exemptions expire at Gate 0.5** and **Gate 5 final mode fails on any legacy exemption**.
  - Allow only whitelisted helper categories (`fx_billboard`, `decal`, `route_marker`, `collider_proxy`, `invisible_helper`).
  - Enforce material caps, collider-free previews, exact nozzle anchor check, required license/provenance fields, stage-local Addressables dependency closure, independent cosmetic flags, and no `Resources/` large-hero texture usage.
  - Starter script location: `Tools/RealHardware/validate_hardware.py` or Editor test under `Assets/Game/Editor/HardwareValidator.cs` (decide in Phase 0.5; negative tests required using known current 12-tri box meshes and an unapproved FBX mesh-subasset swap to prove the validator catches both).

### 3.6 Build/version workflow

- Before Phase 0.5: create a checkpoint/branch commit (or at least record current dirty diff) so the 15 Dec PBR pass is preserved; do not use destructive git operations.
- Keep generator commands and tests reproducible from clean checkout: `Rocket Game / Generate All Assets`, `Generate Stage Presentation`, `Generate Rocket Variants`, `Validate Project`, `Capture Hard Cut Stage Previews`, `Build Android APK`, plus syntax/campaign/EditMode/PlayMode scripts.
- Generated assets (`Levels/*/Meshes`, `Materials`, `Vehicles`) should be reproducible from source pipeline; avoid stale duplicates and confirm repeat-generation stability.
- **Diagnostic instrumentation:** Phase 0 added dev-build-only `Assets/Game/Core/Phase0FrameProbe.cs` (`#if DEVELOPMENT_BUILD`; logs deduplicated CPU/frame-interval percentiles + `flight_start`/`flight_end` context every 5 s) and `enableFrameTimingStats: 1`; it is compiled out of release builds. Phase 0.5 should extend/retain it for per-stage and thermal-soak capture and log APK size variance (17:04 baseline 103.7 MB vs 21:57 diagnostic 119.6 MB).

---

## 4. Licensing policy proposal

1. **Original work:** default for hero rockets, launchers, targets and key landmarks; authored in Blender for Rocket Arcade (game owns output).
2. **CC0:** preferred third-party source (ambientCG, Poly Haven); record source + asset ID + URL + date + SHA-256 even though attribution is not required.
3. **CC-BY:** allowed only with attribution text and owner approval; store license evidence; add to `THIRD_PARTY_LICENSES.md`. Avoid CC-BY-SA/NC/ND and unclear licenses.
4. **Commercial/paid:** not assumed; requires explicit owner budget + license review before download.
5. **Source-file restrictions:** record whether the license lets us redistribute editable meshes. If not, commit only exported runtime FBX/textures and keep editable sources externally with hash/reference notes; if redistribution is allowed, owner decides whether to commit `.blend` sources.
6. **No trademarks/trade dress:** no real company logos, real navy markings or copied entertainment IP; use original fictional stencils/markings.

---

## 5. Open decisions for Gate 0

1. Approve downloading/extracting **portable Blender 4.5.9** (399 MB zip) to D:\Tools and using it headless.
2. Approve **hybrid sourcing** (original Blender + CC0/CC-BY supplements; no paid packs unless separately approved).
3. Approve source-storage policy: commit `.blend` sources in `ArtSource/` vs keep editable sources externally with hashes.
4. Approve new content root + FBX import path (and whether adding a glTF package is explicitly out of scope for Phase 0.5).
5. Approve provisional performance thresholds and the Phase 0.5 frame-timing instrumentation method (see `budget-sheet.md`).
6. Approve real-world reference direction/art bible and the **Desert Outpost vertical slice** scope for Phase 0.5.
