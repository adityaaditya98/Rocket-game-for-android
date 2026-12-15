# Texture & material provenance

This file records the origin and licence of every texture shipped by the texture-upgrade pass.

## Third-party CC0 material sets (ambientCG)

All sets below were downloaded on **2026-12-15** from ambientCG (https://ambientcg.com/a/&lt;AssetId&gt;) under the **Creative Commons CC0 1.0 Universal** licence (https://ambientcg.com/license — public-domain dedication; commercial use, modification and redistribution allowed without attribution). Raw 1K ZIPs and extracted JPGs are kept on D: at `D:\RocketTextureUpgrade\source_cc0\`; the URP-ready packed library is at `D:\RocketTextureUpgrade\stage_textures\`.

| Asset ID | In-game role | Maps | Modifications |
|---|---|---|---|
| `Rock029` | Desert sandstone (cliffs, sea stacks, arches, needle, teeth) | BaseColor, NormalGL, AO, Roughness | Renamed; packed Mask RGBA (R=Metallic=0, G=AO, A=Smoothness=1−Roughness) |
| `Ground054` | Wind-rippled sand (crowns, aprons) | BaseColor, NormalGL, AO, Roughness | Packed Mask |
| `Planks037A` | Shipwreck timber | BaseColor, NormalGL, AO, Roughness, Metalness | Packed Mask; imported max 512 |
| `Concrete049` | Launch aprons, quays, plinths | BaseColor, NormalGL, AO, Roughness | Packed Mask |
| `Ice003` | Arctic icebergs, needles, calving arch | BaseColor, NormalGL, Roughness | Packed Mask (AO=white, metallic=0); cyan-tinted in material; low emission subsurface tint |
| `Snow014` | Snow caps, buoys, ice-float | BaseColor, NormalGL, AO, Roughness | Packed Mask |
| `Rock020` | Glacial rock (reserve, optional accents) | BaseColor, NormalGL, AO, Roughness | Packed Mask |
| `Rock051` | Layered grey rock (reserve, optional accents) | BaseColor, NormalGL, AO, Roughness | Packed Mask; imported max 512 |
| `Rock035` | Dark vesicular basalt (volcanic plug, arches, teeth, geyser plume) | BaseColor, NormalGL, AO, Roughness | Packed Mask |
| `Rock031` | Charred volcanic rock (crowns, details) | BaseColor, NormalGL, AO, Roughness | Packed Mask; darkened tint in material |
| `Lava001` | Cooling-crust lava fields, geyser plume, lava basin emission | BaseColor, NormalGL, Roughness, Emission | Packed Mask; emission mapped through the water/lava shader |
| `Lava003` | Molten lava source set (reserve; emission map available) | BaseColor, NormalGL, Roughness, Emission | Packed Mask; shipped library includes it, basin currently uses Lava001_Emission |
| `Metal046B` | Dark brushed steel (pedestals, cranes, radar, reserve gunmetal) | BaseColor, NormalGL, Metalness, Roughness | Packed Mask; imported max 512 |
| `Metal027` | Satin gunmetal (engine bells, heat shields, receivers) | BaseColor, NormalGL, Metalness, Roughness | Packed Mask; imported max 512 |
| `Metal055A` | Brushed aluminium / copper hardware | BaseColor, NormalGL, Metalness, Roughness | Packed Mask; tinted copper for Cinder Hauler; imported max 512 |
| `Metal049A` | Polished steel (reserve/library) | BaseColor, NormalGL, Metalness, Roughness | Packed Mask; imported max 512 |
| `CorrugatedSteel009` | City containers / industrial accents (2:1 source panel) | BaseColor, NormalGL, AO, Metalness, Roughness | Packed Mask; imported max 512 |

Packing convention: `BaseColor` = source Color (sRGB); `Normal` = source NormalGL (OpenGL +Y, imported as Normal Map); `Mask.png` = R: Metallic, G: Ambient Occlusion, B: 0, A: Smoothness (1 − Roughness); `Emission` = source Emission (sRGB). Every surface texture imports with mipmaps, bilinear filtering, Repeat wrap and aniso 4 (`Assets/Game/Editor/ArcadeTexturePostprocessor.cs`).

The packed candidate library lives in `Assets/Game/Resources/Surfaces/` and is mapped by `Assets/Game/Core/SurfaceLibrary.cs`.

## Original procedural textures (generated for this project)

Generated deterministically by `Tools/TextureUpgrade/generate_procedural_textures.py` (numpy + Pillow, FFT periodic noise so every map tiles) into `Assets/Game/Resources/Surfaces/`:

| Files | Purpose |
|---|---|
| `RocketHull_BaseColor.jpg`, `RocketHull_Normal.jpg`, `RocketHull_Mask.png` | Neutral painted-metal hull with panel seams, rivets, service hatch, paint chips and scuffs. Tinted in linear space through `_BaseColor` for every rocket livery and painted structure. |
| `CityFacade_BaseColor.jpg`, `CityFacade_Normal.jpg`, `CityFacade_Mask.png`, `CityFacade_Emission.jpg` | Glass curtain-wall / steel spandrel facade with sparse warm lit windows, mullions and transoms for Megapolis towers. |
| `WaterNormal.png` | Tileable linear RGB wave normal map (periodic FFT noise + crossing periodic swells). |
| `CloudNoise.png` | Tileable cloud noise (R body, G detail, B wisps) for the sky shader. |
| `VfxSoftPuff.png` | Soft RGBA particle sprite (used by `FlightEffects` for exhaust, fire, smoke, dust, vapor, embers). |

Re-run: `python Tools/TextureUpgrade/generate_procedural_textures.py` from the project root.

## Shaders and look files (original)

- `Assets/Game/Core/Shaders/ArcadeWater.shader` — smooth dual-scroll normal water + lava emission mode (uniform `_Lava` branch; no grab/depth pass).
- `Assets/Game/Core/Shaders/StageGradient.shader` — three-stop sky, sun disc/halo, hour-glass horizon haze, drifting layered clouds.
- `Assets/Game/Core/ArcadeLook.cs` — trilight stage ambient, fog/skybox/reflection setup and URP post profile (Neutral tonemap, mild colour grading, restrained bloom, subtle vignette). Post-processing is enabled on quality tiers 1–2 and disabled on tier 0.

## Concept targets (NOT shipped)

The concept images generated in `C:\Users\rockz\.t3\projects\make-assest-for-rocket-game-for-unity\texture-upgrade\concepts\` with local ComfyUI + DreamShaper 8 were used only as internal art-direction references for material feel, lighting and palette. They are not imported into the project and are not shipped assets. Cloud image services were unavailable during this pass (Google free-tier quota exhausted, OpenCode balance empty). A partial SDXL checkpoint download (`DreamShaperXL_Lightning.safetensors.partial`, ~0.61 GB) remains on D: and is not loaded by ComfyUI.
