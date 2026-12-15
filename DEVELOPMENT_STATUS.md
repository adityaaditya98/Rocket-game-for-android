# Development status

The source tree implements the first Unity version of the rocket campaign. See [README.md](README.md) for Editor setup, controls and build commands.

## Implemented in source

- Portrait hangar and flight HUD, floating touch joystick, keyboard flight controls, pause and safe-area UI.
- Countdown, powered and gliding Rigidbody flight, swept impact detection, a chase camera, distance rewards and one-hit victory.
- Four stage configurations and low-poly geometry generators, stage-specific palettes and launch profiles, local Addressables setup and an asset dependency validator.
- Missile, Fuel and Profit upgrades, vehicle variants, stage unlocks, persistent records, missions, an offline cosmetics shop and challenge flights.
- Versioned JSON save with a last-good backup, original synthesized audio and stage soundscapes, particle pools and hardware-based URP quality settings.
- Unity generation, validation and Android build commands, with EditMode and PlayMode tests in source.

## Verification

The campaign rule tests run outside Unity with PowerShell. They cover affordability, purchase cost, reward distance, currency saturation, duplicate settlements and mission claims, records, basic state transitions and save-data repair. The C# syntax check uses Roslyn. Unity compilation and PlayMode tests require an installed and licensed Editor.

## Production work pending

Physical Android playtesting, the 20-flight soak test, stage transition profiling, on-device frame timing and memory measurements, test-driven campaign tuning, a signed APK/AAB, Play Asset Delivery packaging, a dedicated AudioMixer asset, production LOD and lighting passes and release art review remain open.
