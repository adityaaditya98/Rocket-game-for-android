# Development status

The source tree implements the first Unity version of the rocket campaign. See [README.md](README.md) for Editor setup, controls and build commands.

## Implemented in source

- Portrait hangar and flight HUD, floating touch joystick, keyboard flight controls, pause and safe-area UI.
- Countdown, powered and gliding Rigidbody flight, swept impact detection, a chase camera, distance rewards and one-hit victory.
- Four stage configurations and low-poly geometry generators, stage-specific palettes and launch profiles, local Addressables setup and an asset dependency validator.
- Missile, Fuel and Profit upgrades, vehicle variants, stage unlocks, persistent records, missions, an offline cosmetics shop and challenge flights.
- Versioned JSON save with a last-good backup, original synthesized audio and stage soundscapes, particle pools and hardware-based URP quality settings.
- Unity generation, validation and Android build commands, with EditMode and PlayMode tests in source.

## Hard Cut V3 flight tuning

The Level 1 Challenge baseline hit the flight limit after 3,287 m in the Megapolis range test. The tuned glide keeps the existing steering factor, launch profiles, powered flight, speed caps and hitboxes. Desert, Arctic, Volcanic and Megapolis now allow 23, 28, 37 and 45 seconds after fuel depletion. Their glide drag coefficients are 0.034, 0.027, 0.020 and 0.012. Glide uses 6.5% of the stage's gravity value so a Level 1 flight can stay above the water long enough to finish.

## Verification

The campaign rule tests run outside Unity with PowerShell. They cover affordability, purchase cost, reward distance, currency saturation, duplicate settlements and mission claims, records, basic state transitions and save-data repair. The C# syntax check uses Roslyn. Unity compilation and PlayMode tests require an installed and licensed Editor.

Hard Cut V3 passed the syntax check, all 30 PowerShell campaign assertions, Unity EditMode (26 tests), and Unity PlayMode (37 tests). Scripted flights ran through the generated scenes on all four gold routes at Level 1 and Level 20 in Normal and Challenge, and at Level 80 in Normal. Scripted flights collected all four orange-route cores at Level 1 in Normal and Level 20 in Challenge. Campaign tests covered victory-only payout and duplicate settlement. The generator was rerun and Unity passed stage dependency and Addressables validation.

An ARM64 development APK was built and installed as an update on a Redmi Note 8 Pro at 1080 × 2340. All four maps loaded and rendered in-flight in portrait. The near-one-second SurfaceFlinger samples averaged 60 FPS across the four maps. A longer Megapolis launch sample delivered 405 frames in 6.75 seconds at 59.8 FPS and reached the 2,000 m mark. The physical-device run covered smoke and short performance samples. Full-device runs through every late hazard and manual reaction-time measurements remain open.

## Production work pending

Physical Android playtesting, the 20-flight soak test, stage transition profiling, on-device frame timing and memory measurements, test-driven campaign tuning, a signed APK/AAB, Play Asset Delivery packaging, a dedicated AudioMixer asset, production LOD and lighting passes and release art review remain open.
