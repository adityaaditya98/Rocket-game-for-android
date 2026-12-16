# Rocket Arcade

A portrait Unity 6.3 LTS game for Android. Launch from Desert Outpost, steer along the coast, earn cash by making forward progress, and upgrade your rocket for the four-stage campaign.

## Open and generate

1. Add this folder to Unity Hub with Unity 6.3 LTS. Include **Android Build Support**, **Android SDK & NDK Tools**, and **OpenJDK**.
2. Let the Editor import the packages, then select **Rocket Game → Initialize Project**. This generates the bootstrap scene, four local Addressables stages, materials, meshes, previews and vehicle prefabs. The generators use Unity's asset APIs.
3. Press **Play** in `Assets/Game/Bootstrap/Scene_Bootstrap.unity`. Use the default Addressables Editor play-mode script (**Use Asset Database**) while authoring.

The checked-in version is 6000.3.22f1. The package manifest specifies URP 17.3.0, Input System 1.20.2, Addressables 2.10.3, uGUI 2.0.0 and Unity Test Framework 1.6.0.

## Controls

- Tap **TAP TO LAUNCH**. Touch and drag in the lower part of the display to steer.
- In Unity, use W/S or the arrow keys for pitch and A/D or left/right for yaw. Escape pauses or resumes.
- Use **MAPS** to replay unlocked stages, **MISSIONS** to claim progress rewards, and **SHOP** to spend earned cash on cosmetics.
- Failed flights pay for forward progress and return straight to the pad with a last-flight summary; new crash records and victories open the full reward ledger.
- In **SET**, switch **JOYSTICK** between `FLOATING` and `FIXED`, and toggle **ROUTE GUIDES** for A/B testing against the reference flight feel.
- The target yields a clear bonus and unlocks the next map.

## Hard Cut V3

The four maps are generated from the ordered obstacle layouts in `Assets/Game/Core/HardCutCourse.cs`. In Unity, **Rocket Game → Generate Stage Presentation** refreshes the scenes, environment and vehicle prefabs, materials and thumbnails. **Rocket Game → Capture Hard Cut Stage Previews** captures new 16:9 previews using the generated environments and rocket prefabs.

- [Desert Outpost · Dune Runner](docs/previews/Stage01_DesertOutpost.png)
- [Arctic Harbor · Frost Pike](docs/previews/Stage02_ArcticHarbor.png)
- [Volcanic Canyon · Cinder Hauler](docs/previews/Stage03_VolcanicCanyon.png)
- [Megapolis Atoll · Skyline Dart](docs/previews/Stage04_MegapolisAtoll.png)

Follow the gold dots for the main route. Orange dashes mark an optional Cash Core route. A collected core pays $50 × the stage number when the rocket hits the target.

## Texture & material upgrade

All 3D surfaces now use packed PBR materials (BaseColor, normal, mask with metallic/AO/smoothness, emission) from CC0 ambientCG sets plus original procedural maps. The packed textures live in `Assets/Game/Resources/Surfaces`, are mapped by `Assets/Game/Core/SurfaceLibrary.cs`, and are applied by the UV-generating `ArcadeArt` pipeline. Water/lava use `Assets/Game/Core/Shaders/ArcadeWater.shader`; skies use `Assets/Game/Core/Shaders/StageGradient.shader` with clouds, sun halo and horizon haze. `FlightEffects` uses the generated `VfxSoftPuff.png` sprite. URP post-processing is enabled on quality tiers 1–2 and disabled on tier 0.

- Regenerate procedural textures (deterministic, numpy + Pillow): `python Tools/TextureUpgrade/generate_procedural_textures.py`.
- Regenerate scenes, prefabs, materials, thumbnails and previews: **Rocket Game → Generate Stage Presentation**, then **Rocket Game → Capture Hard Cut Stage Previews** (or in batch: `-executeMethod RocketGame.Editor.ProjectSetup.InitializeBatch`, then `CaptureStagePreviewsBatch` with a graphics device).
- Texture sources, licences and modifications: [docs/provenance-textures.md](docs/provenance-textures.md).

## Test and build

Use **Rocket Game → Run Tests** or the Unity Test Runner. To run independent campaign checks, use `pwsh -File Tools/Test-Campaign.ps1`. To check C# syntax, use `pwsh -File Tools/Test-Syntax.ps1`.

In Unity select the Android build profile, then use **Rocket Game → Build Android APK** or **Build Android AAB**. Output and build reports go to `Builds/Android`. For automation, use `Tools/Unity-Project.ps1 -Editor <path-to-Unity.exe> -Action Initialize`, then run the script with `EditMode`, `PlayMode`, `APK`, or `AAB`. Configure your own signing credentials in Unity before publishing. The project targets API 36 and configures IL2CPP, ARM64, Vulkan with OpenGL ES 3 fallback, ETC2/ASTC texture compression targeting, and portrait orientation. Change the Android package identifier under **Project Settings → Player** before publishing.

See [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) for current verification and release work.

Real Hardware rollout status: Phases 0.5 (Desert), 1 (vehicles/exhaust), 2 (targets/beacons/debris), 3 (world landmarks, hazards, environments, hazard FX, ambience loops and map thumbnails) and 4 (Arctic/Volcanic/Megapolis Bonus Cash Core variants + shared `audio.ui_pickup` pickup chime) are implemented; **94/94 manifest entries are implemented with zero `legacy_placeholder` entries and zero legacy exemptions**, 7 approved budget amendments unchanged. Gate 3 (round 3) and Gate 4 (round 3) technical APPROVE received from supervisor `gpt-6.3-astra` (human visual/play/audio sign-off pending). **Phase 5** hardening, real-device verification, release candidate and final validator (`--gate 5`) are complete: **Gate 5 validator PASS**, 142/142 EditMode, 42/42 PlayMode, 36/36 campaign, 20/20 device quality cells PASS, 20-flight soak, 10-min thermal soak, 20 stage transitions with full logcat, old-save compatibility, installed footprint 281.61 MiB code / 287.97 MiB total (device-measured) and 49 real-device screenshots; final dev APK **200,071,496 bytes** (`7F1EC712...9EF2B33`), release AAB **198,657,453 bytes** (`798A4847...F0BC14`, local debug/test-key signed - not store-signed). **Supervisor round-1 and round-2 verdicts were REVISE (6 + 3 technical evidence/doc corrections + cleanup) - all fixed, evidence hashes refreshed and gate rerun. **Supervisor round-3 verdict (gpt-6.3-astra, 2026-12-16): APPROVE GATE 5 (technical/release-candidate only; no blocking findings).** Human owner playtest/audio sign-off and owner store signing/versioning remain pending (not claimed).** See [docs/real-hardware/phase5/report.md](docs/real-hardware/phase5/report.md) and [docs/real-hardware/phase5/gate5-packet.md](docs/real-hardware/phase5/gate5-packet.md).
