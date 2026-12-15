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
- Failed flights pay for forward progress. The target yields a clear bonus and unlocks the next map.

## Hard Cut V3

The four maps are generated from the ordered obstacle layouts in `Assets/Game/Core/HardCutCourse.cs`. In Unity, **Rocket Game → Generate Stage Presentation** refreshes the scenes, environment and vehicle prefabs, materials and thumbnails. **Rocket Game → Capture Hard Cut Stage Previews** captures new 16:9 previews using the generated environments and rocket prefabs.

- [Desert Outpost · Dune Runner](docs/previews/Stage01_DesertOutpost.png)
- [Arctic Harbor · Frost Pike](docs/previews/Stage02_ArcticHarbor.png)
- [Volcanic Canyon · Cinder Hauler](docs/previews/Stage03_VolcanicCanyon.png)
- [Megapolis Atoll · Skyline Dart](docs/previews/Stage04_MegapolisAtoll.png)

Follow the gold dots for the main route. Orange dashes mark an optional Cash Core route. A collected core pays $50 × the stage number when the rocket hits the target.

## Test and build

Use **Rocket Game → Run Tests** or the Unity Test Runner. To run independent campaign checks, use `pwsh -File Tools/Test-Campaign.ps1`. To check C# syntax, use `pwsh -File Tools/Test-Syntax.ps1`.

In Unity select the Android build profile, then use **Rocket Game → Build Android APK** or **Build Android AAB**. Output and build reports go to `Builds/Android`. For automation, use `Tools/Unity-Project.ps1 -Editor <path-to-Unity.exe> -Action Initialize`, then run the script with `EditMode`, `PlayMode`, `APK`, or `AAB`. Configure your own signing credentials in Unity before publishing. The project targets API 36 and configures IL2CPP, ARM64, Vulkan with OpenGL ES 3 fallback, ETC2/ASTC texture compression targeting, and portrait orientation. Change the Android package identifier under **Project Settings → Player** before publishing.

See [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) for current verification and release work.
