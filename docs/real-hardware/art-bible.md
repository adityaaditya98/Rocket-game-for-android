# Rocket Arcade — Real Hardware Art Bible (Phase 0 draft)

**One-line direction:** *Grounded near-future military aerospace hardware, built by engineers, weathered by the mission — readable on a phone at 1080×2340.*

This is a draft for Gate 0. Human owner + gpt-6.3-astra approve reference comparisons before Phase 0.5 production.

---

## 1. Pillars

1. **Real machine logic, not decorative sci-fi.** Every vehicle and structure has a believable purpose and load path: chassis frame, axles/tracks, hydraulic erector, stabilizer legs, engine bell/gimbal, propellant plumbing, hatch/vent, radar/antenna, crane truss, bridge pier/cable, ship hull/freeboard/deckhouse.
2. **Silhouette first.** At flight distance (roughly 60–250 m in-game, portrait phone), the player must instantly read “fighter-like dart / heavy hauler / frigate / ice fortress / city citadel” from shape alone. Detail must support, not replace, silhouette.
3. **Scale and weight.** 1 Unity unit = 1 m. Real-wear locations: soot above engine bells, chipped leading edges, dust caked in tracks, salt streaks below deck lines, soot/ash in Volcanic, warm windows in Megapolis. No toy-chunky proportions.
4. **Readable realism.** Detail density is tuned for portrait gameplay: hero hardware can be dense in hangar, but near-route hazards, warning cues, route markers and targets must stay high-contrast and uncluttered. Realism is judged in-scene at gameplay distance, not in a raw model viewer.
5. **One coherent world.** Four biomes share a material/PBR language (military paint, bare metal, rubber, glass, concrete, rock, ice) but each has its own palette, weathering and mission identity.

---

## 2. Reference & acceptance method

- At Gate 0, the human owner approves a compact reference board per category (rocket, launcher, command ship, fortress, landscape, city, items) using real-world engineering imagery (public/technical references only; no copyrighted game assets or trademarks copied).
- **Realism acceptance test** for every hero asset gate:
  1. **Silhouette check:** 3 grayscale thumbnails at hangar/close, mid-flight, and far-approach distances — recognizable as the intended machine with no textures.
  2. **Material response check:** same view under the stage’s real `ArcadeLook` lighting — paint vs bare metal vs glass vs rubber/soot must respond differently; no flat “plastic” faces.
  3. **Gameplay-distance check:** 1080×2340 portrait screenshot from the actual flight camera at the target approach and obstacle corridor — asset reads clearly and does not hide hazards/route markers.
  4. **Low-quality check:** same shot in Low quality (post-processing off, render scale 0.65, `StageWorld.Details` hidden, 30 FPS) — all gameplay-critical shapes and colors still read.
- A raw Blender render is **not** acceptance evidence; only Unity in-scene/device captures count for gates.

---

## 3. Per-stage art direction

### Desert Outpost — “Dune Runner over a hostile coast”
- **Rocket (Dune Runner):** compact 8-sided-derived hard-surface hull, ivory/off-white weathered composite or painted alloy with burnt-orange clipped delta wings and dark ceramic heat shield; teal canopy glass; amber nav lights; visible panel seams, rivets, service hatch, engine bell and heat staining. Silhouette: wide-wing skimmer, short/stocky.
- **Launcher:** 8×8 military erector-launcher truck — cab, frame rails, big off-road tires, hydraulic stabilizer legs, tilted launch rail, umbilical/hoses, cable drums, amber warning strobes; sand/dust coating on lower chassis; olive/sand paint with teal accent rails.
- **Target (Coastal Command Ship):** modern frigate/destroyer-inspired command ship (~57 m hitbox length): flared bow, freeboard, deckhouse, bridge windows, main gun-like sensor/antenna array, VLS-style deck panels, hangar bay, CIWS/sensor domes, lifeboats, radar mast, command beacon mast (gold); hull numbers lettering original, no real navy/trademark.
- **World:** sandstone stacks as layered eroded rock (resin/rock strata, undercut bases, rubble skirts, sun-bleached tops), twin sandstone arches with worn lintels, shipwrecks with timber hull ribs/plates/masts/rigging, low rock teeth, survey arch, desert outpost launch site (shelter, radar dish, lookout towers), coastal water. Palette: warm sand/ivory/burnt orange/teal; haze and sun from current ArcadeLook.
- **Readability:** gold route markers and orange risk route must pop against warm rock; target beacon gold beam readable from ≥800 m.

### Arctic Harbor — “Frost Pike at the edge of pack ice”
- **Rocket (Frost Pike):** long needle-like cream/titanium hull, navy trim, swept fins, cyan leading edges, twin skid rails, pitot probe, frost/ice rime on shaded/trailing surfaces, glass canopy, cyan/white engine plume; silhouette: sleek needle with swept fins.
- **Launcher:** tracked arctic crawler/icebreaker cradle — wide tracks/track links with snow/ice packing, armored hull, heated cab, crane/umbilical arm, rail clamps, hazard-orange/cyan trim; seated correctly in snow/ice apron.
- **Target (Icebound Fortress):** fortified arctic command base on rock/ice shelf: layered concrete/steel bastions, ice-encrusted sea walls, radar/comm arrays, snow-covered roofs, glowing warm/cool windows, armored gates, command beacon mast (gold). Hitbox envelope unchanged (70×42×51).
- **World:** faceted natural icebergs with blue subsurface depth, snow caps, pressure ridges; calving arch with hanging icicles; frozen trawler with timber/steel ribs, ice buildup, mast; amber guide buoys with lantern glow; harbor channel beacons; launch ice needles. Palette: glacial blue/white/navy/cyan/amber signal lamps.
- **Readability:** amber warning buoys/lights and hazard warning lines contrast against blue ice; calving warnings must be visible before collider activation.

### Volcanic Canyon — “Cinder Hauler through a furnace”
- **Rocket (Cinder Hauler):** thick charcoal/heat-blackened heavy-lift hull, copper nose cap, three prominent cooling ribs/bands, amber/orange glowing vents/seams, heavy claw vanes, soot streaking and heat discoloration around engine; silhouette: broadest, heaviest rocket.
- **Launcher:** heavy industrial crawler/erector — armored track units/vents, hydraulic struts, heat shielding, copper piping, glowing status lamps, soot/ash coating; sits on charred concrete pad.
- **Target (Magma Stronghold):** hardened volcanic bunker/fortress built into basalt: thick sloped concrete walls, steel shutters, cooling vents with ember glow, sensor/antenna array, lava-lit cracks, command beacon mast in **cyan-white** (stage-specific exception, must contrast with orange lava/route accents).
- **World:** columnar basalt and layered basalt arches/teeth, vesicular rock surfaces, volcanic plug with real tunnel mouth/lava lip, geysers with strong pressure ring/ember/plume telegraph, lava basins with crust plates and bright fissures. Palette: charcoal/basalt, ember orange, copper, cyan-white target cue.
- **Readability:** safe route markers gold and risk route orange must stay distinct from lava; volcanic target cue is cyan-white, never gold.

### Megapolis Atoll — “Skyline Dart through the dusk corridor”
- **Rocket (Skyline Dart):** slender graphite/teal racer hardware — long fuselage, intakes, canards, swept aft blades, low glass canopy, pinstripes, twin ion-blue exhausts; clean but weathered industrial city livery.
- **Launcher:** city gantry launcher — steel lattice/truss tower, gantry arms/clamps/umbilicals, elevated launch cradle, hazard markings, concrete quay base, cable runs, warm/cool utility lights.
- **Target (Offshore Command Citadel):** fortified offshore platform/citadel: layered concrete/steel podium, command tower, helipad/antenna masts, defensive emplacements, window lights, bridge links, gold beacon mast; sits at the 7,000 m target behind Bridge 6 at 6,760 m (roughly 240 m of open-water approach).
- **World:** real skyline instead of repeated blocks — 5 distinct districts (hero tower + 4 clusters) with setback massing, podium/retail levels, glass curtain walls with mullions/lit interiors, rooftop mechanical, antennae, signage/beacons; 6 bridge decks with trusses/piers/suspension or box-girder structure; 2 skybridges; cargo ship + gantry crane with containers/truss; cargo airship with envelope ribs/gondola/tail fins/nav lights; maglev train with 3–5 cars, track/guideway hint, headlights/window strips; 60 quay/platform modules. Palette: dusk indigo/teal/warm window amber/cyan.
- **Readability:** gold bridge lights/target beam and orange risk route must contrast against warm windows; keep flight corridor visually calmer behind gold dots; warning lines for airship/maglev remain obvious.

---

## 4. Technical material language

- Reuse `Assets/Game/Resources/Surfaces` PBR textures where appropriate (rock, sand, snow, ice, basalt, lava, concrete, steel, corrugated metal, wood, rocket hull, city facade) — do not regenerate them by default.
- New hero assets get a dedicated PBR set following existing packing (`BaseColor` sRGB, `Normal` GL, `Mask` R=Metallic G=AO A=Smoothness, optional `Emission`) or atlas into a trim sheet. Primary hero textures max 2K (2048), secondary ≤1K, small props ≤512/1K shared atlases.
- Material separation: **painted alloy/composite**, **bare brushed metal/steel (albedo + metallic/smoothness + anisotropic hint via normal/roughness where possible)**, **dark rubber/track**, **glass/canopy**, **ceramic/heat shield**, **concrete**, **wood/rope**, **emissive lamps**. Each hero asset ≤8 materials; environment ≤40 materials per stage (aim ≤28 current).
- Wear distribution: keep center/route-facing surfaces calm; concentrate chips/soot/rust low, near joints, edges and exhaust; avoid uniform noise over entire hull.
- Normal maps must carry real bolts/seams/vents where geometry budget forbids modeling them; silhouette/mechanical features that matter at distance must be actual geometry.
- No logos/trademarks of real manufacturers, militaries or game IP. Typography: stencil/industrial numbers and original fictional markings only.

---

## 5. Items, UI art and feedback

- **Cash Core:** collectible “reactor/data core” — machined metal cylinder/hexagonal core with warm gold/amber inner energy, electromagnetic rings/segments, subtle rotation/bob and emissive pulse; readable against sea/sky/rock at gameplay distance; capture radius/position unchanged (visual only).
- **Target beacon:** authored mast/lamp assembly; stage colors per existing rules; bright column/beam visible final 80–120 m.
- **Upgrade cards:** `MISSILE`, `FUEL`, `PROFIT` use real hardware visuals (missile cutaway/booster, fuel module/tank, profit cargo/reward crate or coin-hardware hybrid) consistent with current card layout, labels, LV text, affordability state, and hit areas. Never reduce legibility.
- **Shop items:** real material/asset previews for Glacier rocket finish, Cyan exhaust, Olive launcher finish; keep shop row layout and labels.
- **Map thumbnails/previews:** 16:9 captures generated from the real upgraded scenes/prefabs via `HardCutPreview`/`CaptureStagePreviews`, plus 1080×2340 device captures for gate evidence.

---

## 6. FX & audio direction

- **Engine/launch:** multi-layer plume (bright core, shock diamonds, translucent outer flame, heat distortion if cheap), exhaust smoke/contrail, pad ignition flash/dust/steam, stage-specific color/flavor; performance-capped particle pools, no per-frame allocations.
- **Impacts/destruction:** brief flash, fireball core, dark smoke, metal debris chunks, secondary pops; water splashes/spray rings; screen shake remains in engine.
- **Hazards:** calving ice cracks/falls, geyser pressure ring/ember/steam plume, airship/maglev warning lamps and drift/headlight streaks; telegraph must remain ≥1 s before collider.
- **Audio:** layered, real-feeling engine ignition/spool/glide wind/rumble, hydraulic/servo launch clamps, explosion/debris/water impacts, biome ambience beds; original synthesis or license-cleared samples, normalized/looped cleanly for mobile; no clipping, no new audio middleware dependency.
- **Exemptions:** FX billboards/decals/invisible helpers are allowed if listed in the manifest with `fx_billboard`/`decal`/`invisible_helper` category and no legacy hero geometry exemption is claimed.

---

## 7. Anti-goals

- No physics, controls, glide/thrust, stage layout, hitbox, hazard timing, save or HUD-flow changes.
- No generic sci-fi chrome, cartoon proportions, or “detail noise” that hurts readability.
- No unlicensed/copyrighted assets, logos or ripped models.
- No unoptimized high-poly meshes dropped into mobile stages without LODs, proxy colliders and measured frame budget.
- No “done” claims from Blender renders alone; real device gameplay evidence is required.
