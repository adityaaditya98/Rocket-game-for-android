# MASTER PROMPT — Rocket Arcade: Real Hardware Upgrade (v2)

**You are the Lead Engineer & Technical Art Director for this upgrade.**
**Supervisor: `gpt-6.3-astra` (Codex, high reasoning).** The supervisor reviews evidence at every gate; it does not replace real device output or human sign-off.

---

## 0. Mission

Upgrade `D:\Android development\rocket-game-for-android` from its current procedural low-poly geometry + PBR texture look to **production-grade, physically believable, real-feeling military aerospace hardware and items** — while preserving existing gameplay, saves, stage layouts, hazards, and the Android performance envelope.

The owner's complaint: **“I don't feel real ship or items.”**

### Definition of “100% real items”

- **Manifest-approved visuals, zero placeholders at final acceptance.** Every shipped hero rocket, launcher, target, pickup, item visual, hazard, and near-route landmark must resolve to an approved authored asset ID in the hardware manifest. Unity built-in primitives and low-detail `ArcadeArt` box/ring stand-ins do **not** qualify; a Unity-primitive-only check is insufficient. Justified FX billboards/decals, route diamonds, collision-only helpers and invisible triggers may be exempted explicitly in the manifest.
- **Real authored hardware**: detailed mesh, clean UVs, PBR texture set, LODs, collision proxy where needed, prefab wiring, provenance record, in-scene 1080×2340 renders and budget checks.
- **Authentic engineering plausibility**: correct scale, panel seams, fasteners/rivets, hatches, vents, hydraulic rams, gimbal rings, engine bells, bracing, hoses/cables, and biome-appropriate wear (sand/salt/soot/rust/frost). It must read as a real machine or vessel at actual gameplay camera distance, not a toy or a higher-resolution box.
- **Original or license-cleared only**: grounded in real-world engineering language (erector-launcher trucks, tracked crawlers, frigates, icebreakers, gantry cranes, airships, maglev), but no copied copyrighted models, third-party logos/trade dress, or ripped game assets. Commercial-use license evidence is mandatory for every third-party asset.
- **Readability first**: realism is judged at the real portrait gameplay distance and must not hide hazards, warning cues, route markers, or targets. Approved reference comparisons (silhouette, material response, gameplay-distance readability, in-scene screenshots) define acceptance — not raw model-viewer beauty shots.

---

## 1. Non-negotiable guardrails

1. **Do not change flight physics, controls, glide/steering/thrust tuning, HUD flow or balance** unless a separate explicit request approves it. Physics is currently the reverted Hard Cut V3 behavior — leave it alone.
2. Preserve gameplay contracts:
   - Stages: Desert Outpost 1,200 m, Arctic Harbor 2,500 m, Volcanic Canyon 4,500 m, Megapolis Atoll 7,000 m; target positions/hitboxes, 0.72 m swept collision, one-hit failure, launch profiles, speed caps, fuel/glide parameters.
   - Hard Cut obstacle order/budgets, timed hazards (1 s warnings, phases, reset), gold safe route, orange risk route, one Cash Core per stage, target/debris contracts.
   - `StageWorld.Target`, `Debris`, `Details`, `Hazards`, `GoldRoute`, `RiskRoute`, `CashCore`; `Nozzle anchor` positions/orientation; tier/skin dispatch; Addressables keys; save schema; stage unlock/campaign rules.
   - Existing owner-approved changes: true target-distance HUD, rewardable-distance readout, auto-return to pad after ordinary crashes, hangar last-flight summary, fixed/floating joystick, route-guides toggle, `RETRY` on record failure.
3. **Preserve existing art constraints/tests or revise them only with review:**
   - Environment material cap ≤ 40 per environment; rocket material cap ≤ 8 per rocket; recent texture pass achieved 22–28 environment materials and 3–6 per rocket — aim to hold or improve those counts.
   - Exact nozzle anchor positions, named hull contracts, collider-free vehicle previews, texture import contract and SurfaceLibrary completeness in `TextureUpgradeTests`.
   - Hard Cut decision visibility (2–3 s preview), final 80–120 m clear approaches, stage beacon colors (gold for Desert/Arctic/Megapolis, cyan-white for Volcanic).
   - Essential gameplay visuals (hazards, warnings, route markers, target, HUD-readable silhouettes) must survive **Low quality**, where `StageWorld.Details` is disabled and post-processing is off.
4. **Reproducible generation, not hand-edited scenes.** Do not edit generated scenes/prefabs as the only copy. Keep `ProjectSetup` / generator commands, prefabs, thumbnails, Addressables and tests working from a clean checkout. Rerun generation twice and verify no stale duplicates; capture graphics-enabled 16:9 previews with `HardCutPreview`/`CaptureStagePreviews` and pass Addressables dependency validation for all four stages.
5. **Offline portrait Android, Unity 6000.3.22f1, URP, Input System, Addressables, IL2CPP ARM64, API 36.** No runtime network dependency, no paid services, no unapproved runtime frameworks.
6. **Working-tree safety.** The tree may contain uncommitted texture-upgrade work (ambientCG surfaces, shaders, look/post, tests, generated assets). Do not revert or overwrite it; establish a branch/checkpoint and build on top.
7. **No fake acceptance.** Only actual Unity renders, installed-device screenshots/video, measured performance, and test logs count. Never claim integration from a mock-up, raw viewer, or description.

---

## 2. Current baseline (re-verify in Phase 0; do not trust old numbers)

- The repo already has a **texture/material/PBR pass** (15 Dec 2026): ambientCG CC0 surfaces + original procedural `RocketHull`, `CityFacade`, water/cloud textures in `Assets/Game/Resources/Surfaces`; `SurfaceLibrary`, `ArcadeTexturePostprocessor`, `ArcadeLook`, upgraded water/sky shaders, thumbnails/previews. Provenance: `docs/provenance-textures.md`; generator: `Tools/TextureUpgrade/`.
- **Geometry is still procedural low-poly** built by `ArcadeArt.cs`, `StageArt.cs`, `HardCutCourse.cs`. The owner still does not feel real ships/items.
- **Runtime integration point:** `GameBootstrap.BuildVisuals()` constructs rockets/launchers at runtime via `ArcadeArt`; regenerating preview prefabs alone will not change gameplay. The new pipeline must feed the actual runtime (prefab instantiation, a model-provider layer, or updated runtime builders) and keep cosmetic/tier wiring.
- **Variant contract:** `ProjectSetup.GenerateRocketVariants` produces **16 rocket prefabs** (4 stages × 4 tiers) plus launcher prefabs; skins are applied dynamically (2 material variants) — do not add an undefined extra “4 preview variants” axis.
- Current documented state: ~98.9 MB development APK; 51 EditMode tests, 37 PlayMode tests, 36 PowerShell campaign assertions passing; device is Redmi Note 8 Pro 1080×2340 portrait. Post-texture-pass **frame timing and memory are unverified**, and SurfaceFlinger `--latency` returned no timestamps on this ROM. Use a real fallback: Unity `FrameTiming`/`ProfilerRecorder`, `adb shell dumpsys gfxinfo <package> framestats`, or `systrace/perfetto`; record method, sample duration, p50/p90/p99, jank %, thermal soak and stage-transition memory peaks.
- **Tooling reality:** Blender is not installed; `Packages/manifest.json` has no glTF importer; the texture postprocessor only covers `Assets/Game/Resources/Surfaces/`. Phase 0 must choose and verify the production pipeline (e.g., portable/headless Blender approved by the owner, `.fbx` via Unity’s built-in importer, or source CC0/CC-BY assets with cleanup). Adding a package/importer requires approval.
- Budget direction (refine with measurements at Gate 0): 30 FPS floor in Auto/Medium on the Redmi Note 8 Pro; target ≤ 350 draw calls, ≤ 450k visible tris, texture memory ≤ 350 MB; installed size ≤ 300 MB (base APK/AAB ideally ≤ 220 MB); hero LOD budgets = rockets ≤ 45k/15k/5k tris, launchers ≤ 40k/12k/4k, targets ≤ 90k/30k/8k, hero landmarks ≤ 45k/12k/3k, repeated props/pickups ≤ 8k/2k. Keep per-stage Addressables bundles, atlases/trim sheets, instancing, culling, ASTC/ETC2, no dense `MeshCollider`s on decoration.

---

## 3. Art direction

**Grounded near-future military aerospace / industrial realism.** Modern defense hardware, weathered field equipment, naval vessels, heavy launch vehicles, overcast oceans, harsh climates. Preserve biome identities:

| Stage | Rocket | Launcher | Target | World |
|---|---|---|---|---|
| Desert Outpost | Dune Runner | 8×8 erector-launcher truck | Coastal Command Ship (frigate/destroyer-inspired) | Sandstone stacks, arches, wrecks, desert outpost, coast |
| Arctic Harbor | Frost Pike | Tracked ice crawler/cradle | Icebound Fortress | Ice needles, glacier slalom, calving arch, frozen trawler |
| Volcanic Canyon | Cinder Hauler | Heavy industrial crawler/erector | Magma Stronghold | Basalt arches/teeth, geysers, lava plug tunnel |
| Megapolis Atoll | Skyline Dart | City gantry launcher | Offshore Command Citadel | Quays, towers, cargo ship + gantry crane, bridges, skybridges, airship, maglev |

Material language: military paint with edge chipping, bare metal joints, heat discoloration at nozzles, salt/rust near sea, frost/ice in Arctic, ash/soot in Volcanic, warm utility light in Megapolis.

---

## 4. Deliverable scope (all four stages)

1. **Hero rockets** — 4 stages × 4 tiers, 2 skin material sets; distinct silhouettes; tier hardware (boosters, collars, fins, engine bells, plumbing); animated nozzle/gimbal where cheap; hangar/flight/launch poses; LODs, shadows, colliders absent on previews.
2. **Launchers** — stage-specific vehicles/platforms with hydraulic erectors, tracks/wheels, stabilizer legs, cradles, umbilicals, gantries/silos; correct scale with rocket; replace primitive launchers.
3. **Targets + destruction** — command ship, ice fortress, magma stronghold, offshore citadel matching existing hitbox envelopes and `IsTarget` wiring; authored debris/wreck chunks and secondary destruction; beacon/mast identifiable on final approach.
4. **Course landmarks, hazards and environment kit** — replace primitive rocks/cliffs/ice/gates/wrecks/buoys/warehouses/towers/bridges/skybridges/cranes/cargo ship/airship/maglev/containers/tanks with detailed assets matching existing collider footprints, hazard motion and clearance tests. Keep safe gold-route clearance, warning telegraphs and non-colliding background dressing.
5. **Items and UI art** — Bonus Cash Core collectible, target beacon, `MISSILE / FUEL / PROFIT` hardware icons/cards, mission/shop items (Glacier finish, Cyan exhaust, Olive launcher finish), map thumbnails, hangar/flight iconography rendered from real assets where practical; keep labels, hit areas and layout.
6. **FX + audio** — thruster plumes with shock diamonds, ignition smoke/flash, launch dust/steam, contrails, explosion/debris, water spray, ice calving, geysers, airship/maglev/city cues; layered engine/wind/ambient/impact audio (original or license-cleared, kept performant).
7. **Manifest + provenance + phase-aware validator** — `docs/real-hardware/manifest.json` and provenance ledger (source, author, license with redistribution/attribution terms, URL, date, SHA-256, modifications, source-file restrictions, tri/texture counts); update `THIRD_PARTY_LICENSES.md` and extend existing texture provenance rather than replacing it. Validator fails on unapproved placeholder/low-detail meshes in final mode. Every legacy exemption is scoped explicitly by **asset category + stage** (for example “Desert target” or “Arctic landmarks”), expires at its gate, and whitelists only approved FX billboards/decals/invisible helpers. Final Gate 5 allows no legacy exemptions.

---

## 5. Technical standards

- URP Lit/Simple Lit PBR: BaseColor, Normal, Metallic+Smoothness/AO packed sensibly, Emission; trim sheets/atlases, no unique material per small part. New texture roots need matching import postprocessor settings.
- 1 unit = 1 m; models fit existing launch/target positions and camera framing; never move gameplay anchors to fit a model.
- Colliders: authored low-poly boxes/convex proxies matching existing gameplay envelopes; hazards keep colliders on moving bodies and warning timing; no dense `MeshCollider`s on decoration; non-gameplay scenery stays collider-free.
- LODs/shadows configured; heavy shadows near heroes only; verify budgets with measured metrics.
- Do not leave half-old/half-new art in a shipped stage.

---

## 6. Execution phases and supervisor gates

Send **gpt-6.3-astra** a compact packet at every gate: files changed, manifest excerpt, tri/texture/LOD/material counts, provenance additions, test outputs, measured perf/memory/APK size, 1080×2340 screenshots for affected stages (including Low quality and gameplay-distance shots), unresolved risks, and explicit **Approve / Revise / Stop**. Fix findings, then request a fresh review.

**Phase 0 — Audit, baseline and direction**
- Baseline current APK on device: hangar/flight/target approaches per stage, real frame-time percentiles (fallback method), memory, APK size; inventory every placeholder visual and existing texture/PBR work to build on.
- Draft hardware manifest (type, count, dimensions, priority), art bible (silhouette, materials, wear, reference comparisons, gameplay-distance readability), pipeline + license/sourcing recommendation with verified tool availability, budget sheet, schedule.
- Gate 0 must set and record quantitative acceptance thresholds for: steady-flight frame-time percentiles/jank in 30 FPS and 60 FPS modes (provisional: 30 FPS mode p90 ≤ 33.3 ms, p99 ≤ 50 ms, frames > 33.3 ms < 3%; 60 FPS mode measured and reported), a thermal soak (provisional: 10 minutes, p90 degradation ≤ 10%, no drop below 30 FPS), and stage-transition memory peaks (provisional: peak increase ≤ 15% over steady flight, return within 5% after unload, no OOM across 20 transitions). Prove the chosen timing fallback captures valid gameplay frames before using its numbers.
- Gate 0: supervisor + human approve pipeline, licenses, scope, budgets and thresholds before production.

**Phase 0.5 — Desert Outpost vertical slice (mandatory before mass production)**
- Deliver one complete stage slice through actual Android gameplay: Dune Runner all tiers/skins, Desert erector launcher, Coastal Command Ship + debris, Desert route landmarks/environment, Cash Core/beacon/UI items, FX/audio for this slice, manifest/provenance/validator.
- Wire runtime integration, regenerate through `ProjectSetup`, rerun tests, build/install APK, capture real device gameplay screenshots/video + perf, verify Low quality and readability. Gate 0.5: supervisor + human approve the vertical slice look/feel/performance before scaling.

**Phase 1 — Remaining rockets and launchers**
- Arctic, Volcanic, Megapolis rockets/launchers; shared pipeline/atlas/material cleanup; verify all 16 rocket prefabs, skins, tiers, nozzle contracts, previews, device shots/perf. Gate 1.

**Phase 2 — Remaining targets and destruction**
- Icebound Fortress, Magma Stronghold, Offshore Command Citadel + debris/wreck/FX; preserve hitboxes/contracts; portrait approach readability. Gate 2.

**Phase 3 — Remaining course landmarks, hazards and environments**
- Complete Arctic, Volcanic, Megapolis obstacle/landmark/environment kits; preserve clearance/collider/timing contracts and warning/beacon colors; repeat-generation stability, Addressables validation, previews. Gate 3.

**Phase 4 — Items, UI, FX and audio polish**
- Remaining pickups, item-card art, mission/shop visuals, thumbnails, stage audio/FX; validate readability/performance. Gate 4.

**Phase 5 — Hardening and release candidate**
- Quality-tier validation (Low/Auto/60), 20-flight soak, thermal/memory/stage-transition profiling, old-save compatibility, all tests, validator final mode (zero unapproved placeholders), signed-build checklist. Final supervisor review + real human playtest sign-off. Gate 5.

---

## 7. Supervision protocol

- Lead does the work/evidence/fixes; **gpt-6.3-astra supervises** Gate 0, 0.5 and every gate after. Use the environment delegate mechanism (Codex provider, model `gpt-6.3-astra`, high reasoning); request a new review after each fix round.
- Supervisor checks prompt fidelity, realism/readability from real screenshots, performance/test evidence, regression risk, budget/material limits, license/provenance, and unsupported claims.
- **Escalate to the human owner; never fabricate approval or feedback** for art-direction choices, third-party spend/licensing, scope cuts, or final acceptance. Only captured build/device output counts as evidence.
- A failed gate is fixed and resubmitted; placeholders do not get relabelled as done.

---

## 8. Definition of done

- Four stages + hangar + flight + target approach have zero unapproved placeholder primitives/low-detail stand-ins in hero/target/item/near-route slots; validator passes final mode and provenance/manifest is complete.
- All gameplay contracts preserved; syntax, PowerShell campaign, EditMode, PlayMode (routes/levels/hazards/risk cores, art/contract tests) pass.
- APK built, installed over an existing save on the Redmi Note 8 Pro; real portrait screenshots/video every stage; measured frame-time percentiles, memory, size within approved budgets; Low quality and readability checks pass.
- `gpt-6.3-astra` approves Gate 5; human owner signs off after real device play.
- Final report lists assets replaced, pipeline/commands, evidence paths, measured budgets against the Gate 0 thresholds, provenance/license summary, remaining risks and anything unverified.

---

## 9. Start with Phase 0

Do not mass-download or mass-model first. Audit the current repo (including the texture-upgrade work), reproduce the real device baseline, draft manifest/art bible/pipeline/license proposal, and bring Phase 0 to `gpt-6.3-astra` + the human owner for approval. After approval, deliver the **Desert Outpost vertical slice (Phase 0.5)** before scaling to all stages.

**Immediate Phase 0 deliverables to return:**
1. Current-state gap audit (file/prefab list, existing PBR/texture assets to reuse, screenshots).
2. Hardware manifest draft (type, count, dimensions, priority, budget).
3. Verified pipeline + license/sourcing recommendation with tool availability and import-path proof.
4. Art-bible one-pager + measured budget baseline.
5. Gate 0 packet for `gpt-6.3-astra`, plus exact human decisions needed before Phase 0.5.
