# Rocket Arcade — Hard Cut V3 design

## Intent

Make all four courses denser and more demanding while giving players room to read the course and steer at portrait Android speeds. Every map gets its own landmark sequence, route choices, target and hero rocket. Level 1 Missile and Fuel must be enough to reach all four targets, including in Challenge. Players can make mistakes and retry without the course timing changing underneath them.

## Approaches

1. **Level 1 completion with measured flight tuning** — selected. Keep the existing distances and targets. Measure reach on the current controller, then make the smallest scoped change needed where the minimum build cannot complete a course. This keeps difficulty in route execution and preserves the benefit of upgrades.
2. **Existing flight tuning with upgrade benchmarks** — makes some late maps depend on Fuel and Missile levels. This would change the requested Level 1 completion requirement.

Use the existing Unity generators and low-poly builders. Put each course's gameplay layout in explicit ordered data or compact per-stage builders. The existing scenery and presentation helpers can supply art that meets the new readability rules.

## Source references

Use the user-supplied **MASTER PROMPT — Rocket Arcade: Hard Cut V3** as the implementation brief. In its linked concept folder, use `rocket-map-design-explainer-hard.png` for the course sequence and `rocket-stage-lineup-hard-cut.png` for V3 rocket shapes and colors. Use the four `assets-*.png` guides for landmark shapes and cues. Where a guide shows a generic rocket, use the V3 lineup. The softer `rocket-map-design-explainer.png` documents the earlier layout.

## Course and flight contract

- Retain stage IDs and Addressables keys, launch positions and pitch, target coordinates and hitboxes, base speed caps, the 0.72 m swept radius and one-hit failure. Keep powered steering, the 0.47 glide steering factor, the Challenge speed and fuel scales, and the upgrade curves. Preserve the save format and Android build settings.
- First measure achievable reach in Unity with Level 1 Missile and Fuel, at both Normal and Challenge settings, using legal controller inputs. Run clearance tests once layouts exist. If baseline reach fails, use a per-stage glide adjustment. Measure the timeout, forward deceleration and sink rate and change only the values needed for a playable run. Keep the altitude bounds and powered flight parameters. The current Level 1 Challenge cap in Megapolis is about 191 m/s. Across 15.12 seconds of fuel plus the current 18-second glide allowance, even holding that cap for the whole flight would only cover about 6,340 m. That stage needs a longer flight allowance under this design. Record exactly which settings change and why. Use the same tuned parameters for all tiers on that stage and verify that upgraded runs stay controllable. Revisit the design if completing a course requires changes beyond that flight-tuning agreement.
- Follow the launch, teach, flow, signature, gauntlet, breather, final gate and target beats in the brief. Treat the strip coordinates as composition cues. Preserve obstacle order and budget, spread beats over the real stage length and place Desert's final rock teeth before the clear approach to the 1,200 m target. Give each new steering decision about 2–3 seconds of readable preview on the intended route. A close pair taught and framed as one combination can share that preview. Use the actual tested speed at each beat. Open up the late gates to account for glide authority.
- Use high-contrast edges and matching collider geometry for obstacles. Scenery and route markers along the playable corridor have no collider. Keep the gold dotted route within view where a decision is needed and mark the optional line with orange dashes. The target stays identifiable through the final quarter to third of the stage with a clear last 80–120 m or longer where the stage calls for it. Reserve gold for the target beacon and route markings on Desert, Arctic and Megapolis. Use cyan-white for the Volcanic target.

| Stage | Course sequence and budget | Route landmark and finish |
| --- | --- | --- |
| Desert Outpost, 1,200 m | Five sandstone stacks, twin arches, one rock needle, three wrecks including the tall mast, three low rock teeth. Total 14. Bank survey arch is scenery. | Gold under the twin arches, orange over them. Command Ship with a gold beacon. |
| Arctic Harbor, 2,500 m | Three launch needles, six-berg slalom, calving arch, frozen wreck with mast, twin bergs. Total 13 static plus timed ice. Two amber guide buoys have no collider. | Gold crosses the wider clear side of the calving arch, orange threads the narrower drop lane during its safe phase. Icebound Fortress with a gold beacon. |
| Volcanic Canyon, 4,500 m | Five basalt arches, five teeth, three sequential geyser fields, one twin-peaked Volcanic Plug. Total 14 including geysers. Preserve the double arch and the rejoin at arch 3. | Gold over the Plug, orange through its tunnel. Magma Stronghold with a cyan-white beacon. |
| Megapolis Atoll, 7,000 m | The dock crane and ship form one obstacle, two hero towers form the downtown trench, plus two skybridges and six bridge decks. Total 11 static plus airship and maglev. Five skyline clusters frame the course. | Gold through the trench and under bridge decks, orange over bridge 4. Bridge 6 frames Offshore Citadel after roughly 200 m of open water. Gold beacon. |

## Hazards and risk rewards

Calving ice, geysers, the cargo airship and the maglev use repeatable flight-relative timing. Each has an idle, warning and active phase. Show the warning about one second before any collider occupies the affected path. Match the brief's cues: crack and dashed drop lines for ice, pressure rings and embers for geysers, dashed drift arrows and lamps for the airship, and headlights and speed streaks for the maglev. Use the existing flight lifecycle to start, pause and reset these objects. Before a course is accepted, prove the marked gold line itself stays clear throughout every hazard phase. Players who follow it should never need to time a crossing or dodge out of the marked lane. Prebuild moving parts, use fixed-step collision checks compatible with the rocket, and reuse effects without per-frame allocations.

Use one optional Bonus Cash Core per stage on its orange line. Provisional payout is $50 × the one-based stage number, paid once through normal flight settlement on victory. Pickups have no physical collision. Test collection at speed and clear all run-local pickup state on retry. Indicate collection during flight and show the amount on the reward screen. Persist it as normal cash, independent of the Profit multiplier and with no effect on distance, records, missions or unlocks. Keep the pickup optional in both modes. Verify each orange route is reachable at Level 1 in Normal and with upgrades in Challenge. The design uses this small fixed amount as a starting balance value.

## Hero rockets, launchers and previews

| Stage rocket | Silhouette and finish | Launcher and exhaust |
| --- | --- | --- |
| Dune Runner | Compact ivory 8-sided hull, orange clipped deltas, dark tips and heat shield, teal canopy, amber nav lights. Wide wings give it the skimmer profile. | Sand-and-teal chassis dressing, amber-to-orange flame and desert dust. |
| Frost Pike | Cream needle hull, navy ID trim and swept fins, cyan leading edges and nozzle ring, skid rails, pitot and frost canopy. | Arctic cradle/submarine dressing, ice-blue to white flame and white vapor. |
| Cinder Hauler | Thick charcoal hexagonal hull, copper nose and three cooling ribs, luminous seams, heavy claw vanes and amber viewport. Broadest fuselage. | Heat-shielded industrial launcher, wide ember-orange flame, smoke and sparks. |
| Skyline Dart | Long graphite hexagonal hull, teal intakes and canards, swept aft blades, pinstripes, low glass canopy and tail markers. Most slender racer profile. | City gantry dressing, twin ion-blue exhaust and electric glow. |

Keep the existing stage dispatch, nozzle contract, cosmetics and Tier 0–3 progression. Preserve boosters starting at Tier 1 and reinforced collars at Tier 3. Generated vehicle variants and portraits use the same rocket builder as flight. Derive the 16:9 stage previews and in-game thumbnails from generated stage geometry and the corresponding rocket and exhaust. Use the concept sheets for palettes and composition. Make preview generation callable from the Unity editor so a graphics-enabled run can produce the images and batch validation can check the resulting assets.

## Generator and verification

- Update the generation path so Hard Cut geometry replaces the previous gameplay layout on a rerun. Preserve the root's `StageWorld.Target`, `Debris` and `Details` contracts, stage config and scene asset identities. Keep the target and debris lifecycle, and preserve scene content outside the generated environment. Regenerate environment and vehicle prefabs, meshes, materials, previews and Addressables through the editor. Rerun the generator and check for duplicate content and stale geometry.
- Run the syntax and campaign scripts, Unity EditMode and PlayMode tests and project validation. Cover route clearances against actual geometry, deterministic hazard warnings and retries, pickup settlement and rocket tier/skin/nozzle wiring. Exercise normal stage loading and stage transitions.
- Record successful flights on all four gold routes in Normal and Challenge with Level 1 and upgraded Missile and Fuel. Sample the high end of the supported upgrade range to check collision and timing at speed. Fly the orange routes and verify pickup payouts. Review target and obstacle readability in portrait, and each rocket with all four tiers and skin off/on.
- Build and exercise an Android APK on the connected portrait test device. Preserve the installed game's progress by using a compatible update or a separate test install. Capture sustained frame timing on each map, including timed hazards, against the 30 FPS target. Capture four updated 16:9 stage/rocket images and report their paths, generator commands, test results, tuning changes and any checks with incomplete evidence.
