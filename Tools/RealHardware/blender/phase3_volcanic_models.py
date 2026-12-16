"""Volcanic Canyon Phase 3 authored world models: basalt arches/teeth, volcanic plug + lava tunnel, geysers,
basalt cliffs and the charred launch-site environment kit."""
import math
import random
from mathutils import Vector

from phase3_world_lib import *  # noqa
from phase3_world_lib import _rot_matrix
from phase3_arctic_models import build_base_props, build_launch_operations as _unused_arctic_launch


def build_basalt_arch(objs, M, index):
    gate = BASALT_ARCHES[index]
    basalt, charred, conc, ember = M["Volcanic_Basalt"], M["Volcanic_Charred"], M["Volcanic_Concrete"], M["Volcanic_Emit_Ember"]
    w, clr, d = gate["w"], gate["clr"], gate["d"]
    rnd = random.Random(260 + index * 43)
    add_curved_arch("volcanic", f"BasaltArch_{index + 1}", objs, M, gate, facets=9)
    # columnar basalt bundles on the piers (inside collider bounds)
    for side in (-1, 1):
        x_out = side * (w * 0.5 + d * 0.62)
        x_in = side * w * 0.5
        for k in range(10):
            rr = rnd.uniform(0.95, 1.55)
            cx = x_out - side * (rr + 0.08 + rnd.uniform(0.0, 1.8))
            zz = rnd.uniform(-d * 0.5 + rr + 0.25, d * 0.5 - rr - 0.25)
            h = rnd.uniform(clr * 0.25, clr * 0.88)
            y0 = rnd.uniform(0.0, clr * 0.12)
            col_mat = basalt if k % 3 else charred
            hex_column(objs, "Basalt pier column", cx, zz, y0, min(clr - 0.4, y0 + h), rr, col_mat, sides=6, taper=0.80)
            if k % 3 == 0:
                ucyl(objs, "Column ember cap", (cx, min(clr - 0.3, y0 + h) + 0.15, zz), rr * 0.72, 0.28, ember, axis='Y', verts=6, radius2=rr * 0.5, do_smooth=False)
        # stacked basalt flow ledges / lava fissures on the front face
        for k in range(6):
            yy = clr * (0.12 + 0.135 * k) + rnd.uniform(-0.8, 0.8)
            zf = -d * 0.5 + 0.22 if k % 2 == 0 else d * 0.5 - 0.22
            ubox(objs, "Basalt ledge shelf", (x_out - side * (d * 0.12), yy, zf),
                 (d * 0.22, 1.15, 0.44), conc if k % 2 else charred, 0.15)
        for k in range(3):
            yy = clr * (0.24 + 0.23 * k)
            ubox(objs, "Lava fissure warning rail", (x_out - side * d * 0.16, yy, -d * 0.5 + 0.14),
                 (d * 0.27, 1.0, 0.26), ember, 0.03)
    # extra basalt crown chunks over the arch (safe inside 9-facet envelope)
    rise = w * 0.15
    ox = w * 0.5 + d * 0.62
    for k, ang_deg in enumerate((30, 52, 74, 106, 128, 150)):
        ang = math.radians(ang_deg)
        cx = math.cos(ang) * (ox - 4.4)
        cy = clr + math.sin(ang) * (rise + 9.0 - 4.6)
        ubox(objs, "Arch basalt wedge", (cx, cy, 0.0), (5.2, 3.4, d * 0.78), basalt if k % 2 == 0 else charred, 0.28,
             rot_u=(0.0, 0.0, ang_deg - 90.0))
    # central lava keystone on the front of the arch (inside z bounds)
    ubox(objs, "Lava keystone", (0.0, clr + (rise + 9.0) * 0.98480775 - 4.6, -d * 0.5 + 1.0),
         (5.4, 2.2, 1.2), ember, 0.16)
    ubox(objs, "Keystone basalt crown", (0.0, clr + (rise + 9.0) * 0.98480775 - 2.4, 0.0),
         (4.6, 1.6, d * 0.8), basalt, 0.22)


def build_basalt_tooth(objs, M, index):
    basalt, charred, ember = M["Volcanic_Basalt"], M["Volcanic_Charred"], M["Volcanic_Emit_Ember"]
    rnd = random.Random(505 + index * 67)
    H = [54.0, 64.0, 74.0, 47.0, 52.0][index]
    R = [18.0, 18.5, 19.0, 21.0, 21.0][index]
    style = index
    # chunky faceted central core (normalized authoring, fitted to legacy collider bounds in Unity)
    lean = [(3.0, 1.0), (-2.0, 2.0), (1.5, -2.5), (-1.0, 1.0), (2.5, 1.5)][style]
    core_rings = [
        (-3.0, R * 0.95, R * 0.94), (0.0, R * 1.0, R * 0.98), (H * 0.16, R * 0.92, R * 0.90),
        (H * 0.36, R * 0.78, R * 0.76), (H * 0.56, R * 0.62, R * 0.58), (H * 0.74, R * 0.42, R * 0.40),
        (H * 0.88, R * 0.27, R * 0.25), (H, R * 0.08, R * 0.08),
    ]
    core_rings = [(y, rx * rnd.uniform(0.94, 1.06), rz * rnd.uniform(0.94, 1.06)) for y, rx, rz in core_rings]
    uloft(objs, "Basalt tooth core", lean[0] * 0.25, lean[1] * 0.25, core_rings, 7, basalt, seed=511 + index, noise=0.11)
    # tall prongs / columnar basalt cluster around the core
    prongs = [
        (-R * 0.30, -R * 0.18, H * 0.88, R * 0.42),
        (R * 0.32, -R * 0.22, H * 0.76, R * 0.40),
        (R * 0.12, R * 0.34, H * 0.68, R * 0.36),
        (-R * 0.34, R * 0.28, H * 0.58, R * 0.34),
    ]
    if style in (1, 2):
        prongs.append((R * 0.50, R * 0.1, H * 0.50, R * 0.30))
    if style == 4:
        prongs.append((-R * 0.54, -R * 0.1, H * 0.46, R * 0.30))
    for i, (px, pz, ph, pr) in enumerate(prongs):
        rings = [(-3.0, pr * 1.05), (0.5, pr), (ph * 0.30, pr * 0.82), (ph * 0.62, pr * 0.52), (ph * 0.84, pr * 0.28), (ph, pr * 0.08)]
        uloft(objs, f"Basalt prong {i}", px, pz, rings, 6, charred if i % 2 else basalt, seed=530 + i + index * 7, noise=0.12)
    # hexagonal column bundles on lower tiers (flat tops at varying heights)
    for k in range(20):
        a = TAU * k / 20 + rnd.uniform(-0.1, 0.1)
        rr = rnd.uniform(R * 0.56, R * 0.82)
        cx, cz = math.cos(a) * rr, math.sin(a) * rr
        h = rnd.uniform(H * 0.14, H * 0.46)
        y0 = rnd.uniform(-2.4, 2.5)
        rad = rnd.uniform(1.8, 3.0)
        hex_column(objs, "Columnar basalt pipe", cx, cz, y0, y0 + h, rad, basalt if k % 3 else charred, sides=6, taper=0.78)
        if k % 4 == 0:
            ucyl(objs, "Column ember seam", (cx, y0 + h + 0.22, cz), rad * 0.68, 0.36, ember, axis='Y', verts=6, radius2=0.35, do_smooth=False)
    # ledges / strata rings / chunky basalt slabs
    for k in range(12):
        a = TAU * k / 12 + rnd.uniform(-0.2, 0.2)
        rr = rnd.uniform(R * 0.42, R * 0.82)
        yy = rnd.uniform(2.0, H * 0.62)
        ubox(objs, "Basalt chunky ledge", (math.cos(a) * rr, yy, math.sin(a) * rr),
             (rnd.uniform(3.2, 6.6), rnd.uniform(1.2, 2.6), rnd.uniform(2.6, 4.6)),
             charred if k % 2 else basalt, 0.25, rot_u=(rnd.uniform(-8, 8), math.degrees(-a), rnd.uniform(-10, 10)))
    # glowing lava fissures / seams on front faces (-Z / approach side)
    for k in range(6):
        px = rnd.uniform(-R * 0.62, R * 0.62)
        py = rnd.uniform(3.0, H * 0.52)
        pz = -R * (0.86 + rnd.uniform(-0.10, 0.05))
        tilt = rnd.uniform(-18, 18)
        ubox(objs, "Basalt lava fissure", (px, py, pz), (rnd.uniform(0.45, 0.85), rnd.uniform(3.0, 8.5), 0.32), ember, 0.05,
             rot_u=(0, 0, tilt))
        ubox(objs, "Charred fissure lip", (px, py, pz + 0.06), (rnd.uniform(2.2, 4.8), rnd.uniform(5.0, 11.0), 0.28), charred, 0.12,
             rot_u=(0, 0, tilt))
    # charred ash slabs around base
    for k in range(9):
        a = TAU * k / 9 + 0.2
        rr = R * rnd.uniform(0.72, 0.9)
        ubox(objs, "Basalt rubble slab", (math.cos(a) * rr, rnd.uniform(-2.0, 0.8), math.sin(a) * rr),
             (rnd.uniform(3.4, 6.4), rnd.uniform(1.2, 2.2), rnd.uniform(2.8, 4.8)), charred, 0.25,
             rot_u=(rnd.uniform(-12, 12), math.degrees(-a), rnd.uniform(-12, 12)))


def build_volcanic_plug(objs, M):
    basalt, charred, conc, ember = M["Volcanic_Basalt"], M["Volcanic_Charred"], M["Volcanic_Concrete"], M["Volcanic_Emit_Ember"]
    w, clr, d = PLUG_GATE["w"], PLUG_GATE["clr"], PLUG_GATE["d"]  # 64, 40, 68
    rnd = random.Random(2060)
    ox = w * 0.5 + d * 0.62  # 74.16
    # solid gate piers (collider envelope x +-74.16, y 0..40, z +-34)
    for side in (-1, 1):
        gate_pier_core(objs, "Plug " + ("W" if side < 0 else "E"), side, w, clr, d, basalt, inset=0.55, bevel=0.25)
        x_out = side * ox
        # basalt columns flanking the portal face and outer side
        for k in range(12):
            rr = rnd.uniform(1.1, 1.8)
            if k < 6:
                cx = x_out - side * (rr + 0.2 + (k % 3) * 1.8)
                zz = -d * 0.5 + rr + 0.2 + (k // 3) * 2.6
            else:
                cx = side * (w * 0.5 + 3.0 + (k % 4) * 3.2)
                zz = -d * 0.5 + rr + 0.15
            h = rnd.uniform(18.0, 38.0)
            hex_column(objs, "Portal basalt column", cx, zz, 0.0, h, rr, basalt if k % 2 else charred, sides=6, taper=0.82)
            if k % 4 == 0:
                ucyl(objs, "Portal column ember rim", (cx, h + 0.15, zz), rr * 0.7, 0.3, ember, axis='Y', verts=6, radius2=rr * 0.5, do_smooth=False)
        # stepped flow buttresses + molten crack strips on the pier faces
        for k in range(6):
            yy = 3.0 + k * 6.0
            ubox(objs, "Portal pier flow ledge", (x_out - side * 3.7, yy, -d * 0.5 + 0.55),
                 (6.8, 1.25, 0.9), conc if k % 2 else charred, 0.2)
            ubox(objs, "Portal lava fissure", (x_out - side * 8.5, yy + 2.0, -d * 0.5 + 0.18),
                 (0.55, 3.8, 0.28), ember, 0.04, rot_u=(0, 0, side * 10))
        # outer face ribs reaching exact outer x bound
        for zz in (-d * 0.3, 0.0, d * 0.3):
            ubox(objs, "Portal outer buttress", (x_out - side * 0.55, 19.0, zz), (1.2, 37.5, 5.2), basalt, 0.2)
    # solid overhead span 118.4 x 10 x 68 centered y=45; inset core + cladding flush to bounds
    ubox(objs, "Portal span core", (0.0, 45.0, 0.0), (118.4, 9.3, 66.6), conc, 0.35)
    ubox(objs, "Portal span basalt brow", (0.0, 49.55, 0.0), (118.4, 0.9, 68.0), basalt, 0.16)
    for sgn in (-1, 1):
        for k in range(8):
            xx = -52.0 + k * 14.8
            ubox(objs, "Portal span buttress rib", (xx, 44.6, sgn * (d * 0.5 - 0.72)), (5.4, 8.2, 1.3), charred if k % 2 else basalt, 0.18)
            if k % 2 == 0:
                ubox(objs, "Portal span ember inlay", (xx, 45.2, sgn * (d * 0.5 - 0.05)), (2.2, 1.2, 0.2), ember, 0.03)
    # solid glowing lava lip: exact collider box local (0, 45, -33) size 64 x 10 x 5
    ubox(objs, "Lava tunnel lip", (0.0, 45.0, -33.0), (64.0, 10.0, 5.0), ember, 0.25)
    # basalt arch voussoirs flanking the 64 m x 40 m opening (outside the opening)
    for side in (-1, 1):
        for k in range(5):
            yy = 4.0 + k * 8.0
            ubox(objs, "Tunnel portal jamb", (side * (w * 0.5 + 2.4), yy, -d * 0.5 + 1.5), (4.4, 7.2, 2.6),
                 charred if k % 2 == 0 else basalt, 0.22)
        ubox(objs, "Tunnel portal foot", (side * (w * 0.5 + 4.0), 1.1, -d * 0.5 + 2.0), (9.5, 2.2, 3.8), basalt, 0.2)
    for k in range(7):
        xx = -w * 0.5 + 4.0 + k * 9.2
        ubox(objs, "Tunnel portal lintel stone", (xx, clr + 5.2 + (k % 2) * 0.8, -d * 0.5 + 1.3), (8.0, 3.0, 2.4),
             basalt if k % 2 == 0 else charred, 0.22)
    # lava cracks around portal face
    for k in range(7):
        xx = -w * 0.5 + 4.5 + k * 9.0
        yy = 42.2 + (k % 3) * 1.2
        ubox(objs, "Portal lava crack", (xx, yy, -d * 0.5 + 0.1), (3.2, 0.55, 0.25), ember, 0.04, rot_u=(0, 0, -14 + (k % 4) * 8))

    # ---- volcanic peaks (cover legacy west/east peak MeshColliders; bases at y=-3, tops 96 and 105)
    for label, cx, H, R in (("West", -36.0, 96.0, 23.0), ("East", 34.0, 105.0, 24.0)):
        seed = 701 if label == "West" else 809
        rndp = random.Random(seed)
        # core peak loft
        rings = [
            (-3.0, R * 0.98, R * 0.97), (8.0, R * 0.99, R * 0.96), (H * 0.22, R * 0.92, R * 0.88),
            (H * 0.40, R * 0.78, R * 0.74), (H * 0.58, R * 0.62, R * 0.58), (H * 0.74, R * 0.44, R * 0.41),
            (H * 0.88, R * 0.28, R * 0.25), (H, R * 0.075, R * 0.07),
        ]
        rings = [(y, a * rndp.uniform(0.94, 1.05), b * rndp.uniform(0.94, 1.05)) for y, a, b in rings[:7]] + [rings[7]]
        uloft(objs, label + " plug peak", cx, 0.0, rings, 9, basalt, seed=seed, noise=0.10)
        # asymmetric secondary spire welded to the main peak
        sx = cx + (-R * 0.34 if label == "West" else R * 0.34)
        h2 = H * 0.66
        r2 = R * 0.52
        uloft(objs, label + " plug shoulder", sx, 4.5, [(-3.0, r2), (h2 * 0.22, r2 * 0.92), (h2 * 0.48, r2 * 0.68),
              (h2 * 0.72, r2 * 0.40), (h2, r2 * 0.08)], 7, charred, seed=seed + 17, noise=0.12)
        # columnar basalt clusters around the peaks
        for k in range(18):
            a = TAU * k / 18 + rndp.uniform(-0.12, 0.12)
            rr = rndp.uniform(R * 0.58, R * 0.86)
            px, pz = cx + math.cos(a) * rr, math.sin(a) * rr
            # keep inside global x/z and portal bounds
            if abs(px) + 2.8 > ox - 0.2 or abs(pz) + 2.8 > d * 0.5 - 0.2:
                continue
            rad = rndp.uniform(1.8, 2.9)
            y0 = rndp.uniform(-2.6, 2.0) if k % 2 else -3.0
            y1 = y0 + rndp.uniform(H * 0.18, H * 0.54)
            hex_column(objs, label + " peak basalt column", px, pz, y0, y1, rad, basalt if k % 2 else charred, sides=6, taper=0.8)
            if k % 5 == 0:
                ucyl(objs, label + " ember crown", (px, y1 + 0.16, pz), rad * 0.66, 0.3, ember, axis='Y', verts=6, radius2=rad * 0.45, do_smooth=False)
        # wall ledges / strata on the approach side and lava fissure seam lights
        for k in range(14):
            ang = rndp.uniform(-1.25, 1.25)
            yy = rndp.uniform(6.0, H * 0.68)
            frac = 1.0 - (yy / H) * 0.62
            rad_here = R * frac * rndp.uniform(0.62, 0.82)
            px, pz = cx + math.sin(ang) * rad_here, -math.cos(ang) * rad_here
            if abs(px) > ox - 4.5 or abs(pz) > d * 0.5 - 2.0:
                continue
            ubox(objs, label + " peak flow ledge", (px, yy, pz), (rndp.uniform(4.8, 8.0), rndp.uniform(1.2, 2.2), rndp.uniform(2.4, 3.8)),
                 charred if k % 2 else conc, 0.22, rot_u=(0, rndp.uniform(-12, 12), rndp.uniform(-8, 8)))
        for k in range(6):
            px = cx + rndp.uniform(-R * 0.42, R * 0.42)
            py = rndp.uniform(10.0, H * 0.55)
            pz = -R * 0.70 - 1.0
            if abs(pz) > d * 0.5 - 0.6:
                pz = -d * 0.5 + 0.8
            ubox(objs, label + " peak lava fissure", (px, py, pz), (0.65, rndp.uniform(4.0, 9.5), 0.3), ember, 0.04,
                 rot_u=(0, 0, rndp.uniform(-20, 20)))
    # low molten conduit joining the two peaks behind the tunnel crown (inside portal bounds)
    ubox(objs, "Plug summit lava bridge", (0.0, 49.4, 0.0), (26.0, 3.2, 14.0), charred, 0.35)
    ubox(objs, "Plug summit lava glow", (0.0, 50.2, -7.15), (16.0, 1.0, 0.35), ember, 0.08)
    # ground-level basalt boulders covering base y=-3 within portal footprint
    for k in range(10):
        px = -ox + 8.0 + k * 14.0
        pz = rnd.uniform(-26.0, 18.0)
        if abs(px) < w * 0.5 - 3.0 and pz < -d * 0.5 + 6.0:
            pz = d * 0.5 - 6.0
        ubox(objs, "Plug base flow boulder", (px, -0.9, pz), (rnd.uniform(5.0, 8.5), rnd.uniform(1.8, 2.2), rnd.uniform(5.0, 8.0)),
             basalt if k % 2 else charred, 0.35, rot_u=(rnd.uniform(-3, 3), rnd.uniform(0, 45), rnd.uniform(-3, 3)))


def build_geyser_plume(objs, M):
    charred, ember = M["Volcanic_Charred"], M["Volcanic_Emit_Ember"]
    rnd = random.Random(2775)
    # Body-local plume matches the legacy Erupting lava plume collider (local y -37..16, radius ~7..9)
    # charred outer steam/ash shell
    outer = [(-37.0, 5.8), (-32.0, 7.4), (-26.0, 8.5), (-19.0, 8.9), (-11.0, 8.2), (-3.0, 7.2),
             (4.0, 6.0), (10.0, 4.4), (14.5, 2.9), (16.0, 1.7)]
    outer = [(y, r * rnd.uniform(0.92, 1.05)) for y, r in outer]
    uloft(objs, "Geyser charred plume shell", 0.0, 0.0, outer, 8, charred, seed=2775, noise=0.12)
    # glowing lava core column rising through the plume
    core = [(-36.0, 3.4), (-29.0, 4.2), (-20.0, 4.8), (-10.0, 4.2), (0.0, 3.4), (8.0, 2.3), (14.0, 1.2), (15.7, 0.35)]
    uloft(objs, "Geyser molten core", 0.0, 0.0, core, 7, ember, seed=2781, noise=0.14)
    # billowing charred lobes and ember blobs around the column
    for k in range(14):
        a = TAU * k / 14 + rnd.uniform(-0.15, 0.15)
        yy = rnd.uniform(-32.0, 10.5)
        rad = 7.4 - (yy + 37.0) / 47.0 * 4.6
        px, pz = math.cos(a) * rad * 0.82, math.sin(a) * rad * 0.82
        ubox(objs, "Plume billow", (px, yy, pz), (rnd.uniform(3.2, 5.2), rnd.uniform(3.8, 6.4), rnd.uniform(3.2, 5.0)),
             charred, 0.4, rot_u=(rnd.uniform(-14, 14), math.degrees(-a), rnd.uniform(-12, 12)))
    for k in range(10):
        a = TAU * k / 10 + 0.3
        yy = rnd.uniform(-28.0, 9.0)
        rad = 5.4 - (yy + 37.0) / 46.0 * 2.6
        px, pz = math.cos(a) * rad, math.sin(a) * rad
        ubox(objs, "Plume ember vent", (px, yy, pz), (rnd.uniform(1.0, 1.7), rnd.uniform(2.4, 4.8), rnd.uniform(0.8, 1.3)),
             ember, 0.2, rot_u=(rnd.uniform(-10, 10), math.degrees(-a), rnd.uniform(-10, 10)))
    # circular surge ring near the top (part of the plume geometry)
    for k in range(8):
        a = TAU * k / 8
        px, pz = math.cos(a) * 5.6, math.sin(a) * 5.6
        ubox(objs, "Geyser rim splash", (px, 5.8 + (k % 2) * 0.8, pz), (2.7, 1.1, 1.7), ember if k % 2 == 0 else charred, 0.22,
             rot_u=(0, math.degrees(-a), 0))
    # ember shards at the base ring
    for k in range(12):
        a = TAU * k / 12
        ubox(objs, "Base ember shard", (math.cos(a) * 6.9, -34.2 + (k % 2) * 1.2, math.sin(a) * 6.9),
             (1.5, 3.6, 1.2), ember if k % 3 == 0 else charred, 0.22, rot_u=(0, math.degrees(-a), rnd.uniform(-10, 10)))


def build_geyser_vent(objs, M):
    basalt, ember = M["Volcanic_Basalt"], M["Volcanic_Emit_Ember"]
    rnd = random.Random(1370)
    # Static vent assembly radius 10.5, height 0..5.6 around local origin (placed at lava surface under hazard)
    # central molten throat
    ucyl(objs, "Vent molten throat", (0.0, 0.6, 0.0), 3.4, 1.2, ember, axis='Y', verts=12, do_smooth=False)
    ucyl(objs, "Vent throat rim", (0.0, 1.15, 0.0), 3.7, 0.5, basalt, axis='Y', verts=12, radius2=3.3, do_smooth=False)
    ucyl(objs, "Vent throat inner glow", (0.0, 1.42, 0.0), 2.7, 0.28, ember, axis='Y', verts=12, do_smooth=False)
    # radial basalt crust plates / wedges around the throat
    n = 12
    for k in range(n):
        a = TAU * k / n
        ca, sa = math.cos(a), math.sin(a)
        rmid = 7.0
        px, pz = ca * rmid, sa * rmid
        ubox(objs, "Vent crust plate", (px, 0.65 + (k % 3) * 0.12, pz),
             (6.0, 1.5 + (k % 2) * 0.4, 4.2), basalt if k % 3 else ember if k in (2, 10) else basalt, 0.32,
             rot_u=(0, math.degrees(-a), 0))
    # raised jagged basalt rim chunks (outer radius 10.5)
    for k in range(10):
        a = TAU * k / 10 + 0.15
        rr = 8.8
        h = rnd.uniform(2.0, 4.2)
        if k in (2, 7):
            h = 4.0
        px, pz = math.cos(a) * rr, math.sin(a) * rr
        ubox(objs, "Vent basalt rim rock", (px, h * 0.5, pz),
             (min(4.2, 10.1 - rr * 0.55), h, rnd.uniform(2.8, 3.8)), basalt, 0.3,
             rot_u=(rnd.uniform(-8, 8), math.degrees(-a), rnd.uniform(-8, 8)))
    # glowing fissure spokes radiating from throat between plates
    for k in range(8):
        a = TAU * k / 8 + 0.25
        ubox(objs, "Vent ember fissure", (math.cos(a) * 5.4, 1.42, math.sin(a) * 5.4), (3.8, 0.24, 0.6), ember, 0.08,
             rot_u=(0, math.degrees(-a), 0))
        ubox(objs, "Vent pressure ring tooth", (math.cos(a) * 9.9, 1.55, math.sin(a) * 9.9), (1.5, 0.7, 1.25), ember, 0.12,
             rot_u=(0, math.degrees(-a), 0))
    # outer low rock ring segments
    for k in range(12):
        a = TAU * k / 12 + 0.08
        rr = 9.4
        px, pz = math.cos(a) * rr, math.sin(a) * rr
        if k % 3 == 0:
            continue
        ubox(objs, "Vent outer collar rock", (px, 0.45, pz), (2.2, 0.9, 2.7), basalt, 0.2,
             rot_u=(0, math.degrees(-a), 0))
    # central spatter cone around the throat (ember crusted basalt)
    ucyl(objs, "Vent spatter cone", (0.0, 2.25, 0.0), 4.4, 2.2, basalt, axis='Y', verts=10, radius2=2.9, do_smooth=False)
    for k in range(6):
        a = TAU * k / 6 + 0.2
        ubox(objs, "Vent cone ember vein", (math.cos(a) * 3.5, 2.25, math.sin(a) * 3.5), (1.0, 2.4, 0.45), ember, 0.1,
             rot_u=(0, math.degrees(-a), 0))


def build_basalt_cliff(objs, M, variant):
    basalt, charred, conc, ember = M["Volcanic_Basalt"], M["Volcanic_Charred"], M["Volcanic_Concrete"], M["Volcanic_Emit_Ember"]
    rnd = random.Random(3100 + variant * 79)
    H = [80.0, 88.0][variant]
    # chunky basalt canyon wall masses
    peaks = [(-18.0, 2.0, H, 22.0, 24.0), (10.0, -4.0, H * 0.82, 21.0, 23.0), (36.0, 4.0, H * 0.64, 17.0, 20.0), (-40.0, -2.0, H * 0.58, 16.0, 18.0)]
    for i, (px, pz, h, rx, rz) in enumerate(peaks):
        rings = [(-6.0, rx * 1.0, rz * 1.0), (-1.5, rx * 1.02, rz * 0.98), (h * 0.14, rx * 0.94, rz * 0.9),
                 (h * 0.30, rx * 0.82, rz * 0.78), (h * 0.48, rx * 0.68, rz * 0.62), (h * 0.68, rx * 0.48, rz * 0.43),
                 (h * 0.85, rx * 0.28, rz * 0.25), (h, rx * 0.07, rz * 0.07)]
        uloft(objs, f"Basalt wall massif {i}", px, pz, rings, 8, basalt if i % 2 == 0 else charred,
              seed=3110 + variant * 17 + i, noise=0.13)
    # columnar basalt organ-pipe bundles along the wall
    for k in range(46):
        px = rnd.uniform(-46.0, 46.0)
        pz = rnd.uniform(-22.0, 10.0) if variant == 0 else rnd.uniform(-18.0, 14.0)
        rad = rnd.uniform(1.8, 3.2)
        y0 = rnd.uniform(-4.0, 2.0)
        h = rnd.uniform(10.0, 34.0)
        if abs(px) > 40.0:
            h *= 0.68
        hex_column(objs, "Cliff basalt organ pipe", px, pz, y0, y0 + h, rad, basalt if k % 3 else charred, sides=6, taper=0.76)
        if k % 9 == 0:
            ucyl(objs, "Organ pipe ember mouth", (px, y0 + h + 0.2, pz), rad * 0.66, 0.34, ember, axis='Y', verts=6, radius2=rad * 0.44, do_smooth=False)
    # flow strata ledges / ash shelves
    for k in range(24):
        px = rnd.uniform(-45.0, 45.0)
        py = rnd.uniform(4.0, H * 0.72)
        pz = rnd.uniform(-25.0, -7.0) if variant == 0 else rnd.uniform(-22.0, 2.0)
        ubox(objs, "Cliff strata ledge", (px, py, pz), (rnd.uniform(6.0, 13.0), rnd.uniform(1.3, 2.5), rnd.uniform(3.0, 5.5)),
             conc if k % 4 == 0 else (charred if k % 2 else basalt), 0.28, rot_u=(rnd.uniform(-5, 5), rnd.uniform(-10, 10), rnd.uniform(-7, 7)))
    # glowing lava fissures and lava falls down the front faces
    for k in range(8):
        px = rnd.uniform(-40.0, 40.0)
        py = rnd.uniform(8.0, H * 0.55)
        pz = rnd.uniform(-25.0, -15.0) if variant == 0 else rnd.uniform(-22.0, -11.0)
        hgt = rnd.uniform(8.0, 22.0)
        ubox(objs, "Cliff lava fall", (px, py, pz), (rnd.uniform(0.7, 1.3), hgt, 0.42), ember, 0.06,
             rot_u=(0, 0, rnd.uniform(-10, 10)))
    # chunky rubble at base
    for k in range(10):
        px = -42.0 + k * 9.3
        ubox(objs, "Cliff base boulder", (px, rnd.uniform(-1.2, 0.8), rnd.uniform(-17.0, -2.0)),
             (rnd.uniform(7.0, 11.0), rnd.uniform(2.8, 4.8), rnd.uniform(5.0, 8.0)), charred if k % 2 else basalt, 0.4,
             rot_u=(rnd.uniform(-8, 8), rnd.uniform(-20, 20), rnd.uniform(-8, 8)))


def build_volcanic_launch_operations(objs, M):
    conc, armor, basalt, ember = M["Volcanic_Concrete"], M["Volcanic_Armor"], M["Volcanic_Basalt"], M["Volcanic_Emit_Ember"]
    rnd = random.Random(321)
    # exact box 18 x 7 x 13 around local origin (collider center)
    ubox(objs, "Volcanic operations core", (0.0, 0.0, 0.0), (18.0, 7.0, 13.0), conc, 0.35)
    # charred roof slab + basalt roof chunks
    ubox(objs, "Charred roof mantel", (0.0, 3.05, -6.05), (18.0, 0.9, 0.9), basalt, 0.22)
    ubox(objs, "Basalt roof plating", (-1.2, 3.25, 0.2), (13.4, 0.48, 11.2), basalt, 0.25, rot_u=(0, 0, 0.8))
    ubox(objs, "Roof armor cornice", (7.7, 2.9, 0.0), (2.6, 0.95, 13.0), armor, 0.14)
    # front armoured blast facade, blast shutter, ember-lit windows and hazard chevrons
    ubox(objs, "Front armor fascia", (0.0, 2.65, -6.35), (17.6, 1.3, 0.3), armor, 0.08)
    ubox(objs, "Blast shutter frame", (0.0, -0.9, -6.42), (5.7, 4.7, 0.16), basalt, 0.12)
    ubox(objs, "Armored blast shutter", (0.0, -0.9, -6.48), (4.85, 4.05, 0.14), armor, 0.10)
    for k in range(6):
        ubox(objs, "Blast shutter rib", (0.0, -2.45 + k * 0.62, -6.57), (4.7, 0.18, 0.08), conc, 0.0)
    ubox(objs, "Shutter ember lock bar", (0.0, 0.15, -6.6), (4.5, 0.28, 0.08), ember, 0.0)
    for side in (-1, 1):
        ubox(objs, "Operations ember window frame", (side * 5.6, 0.34, -6.46), (4.75, 2.0, 0.10), basalt, 0.08)
        ubox(objs, "Operations ember-lit window", (side * 5.6, 0.34, -6.53), (4.15, 1.5, 0.08), ember, 0.04)
        ubox(objs, "Window mullion", (side * 5.6, 0.34, -6.58), (0.2, 1.55, 0.06), armor, 0.0)
        for k in range(2):
            ubox(objs, "Shutter hazard chevron", (side * 3.3, -2.1 + k * 1.8, -6.56), (0.55, 0.7, 0.06), ember, 0.0,
                 rot_u=(0, 0, side * 32))
    # columnar basalt buttresses along sides and rear
    for side in (-1, 1):
        for k in range(5):
            zz = -5.0 + k * 2.5
            rr = 0.62
            hex_column(objs, "Outpost basalt buttress", side * (9.0 - rr - 0.05), zz, -3.4, 3.3, rr, basalt if k % 2 else armor, sides=6, taper=0.88)
        ubox(objs, "Side cooling vent", (side * 8.92, 0.5, 1.0), (0.28, 2.2, 3.4), armor, 0.06)
        for k in range(4):
            ubox(objs, "Side vent ember slit", (side * 9.0, -0.3 + k * 0.56, 1.0), (0.12, 0.18, 2.8), ember, 0.0)
        ucyl(objs, "Wall ember floodlight", (side * 8.55, 2.45, -6.2), 0.4, 0.5, ember, axis='Z', verts=8, do_smooth=False)
        urod(objs, "Side heat pipe", (side * 8.72, 2.8, 5.6), (side * 8.72, -2.9, 5.6), 0.15, armor, verts=6)
    # roof heat exchangers / vents / antenna cluster (inside top bound y=3.5)
    for k, (xx, zz, sx, sz) in enumerate([(-4.8, 3.2, 3.2, 2.8), (1.8, 3.8, 2.6, 3.2), (5.8, 1.6, 2.2, 2.6), (-6.2, -2.0, 2.6, 2.2)]):
        ubox(objs, "Roof heat exchanger", (xx, 3.14, zz), (sx, 0.62, sz), armor, 0.10)
        ucyl(objs, "Heat exchanger stack", (xx, 3.3, zz), min(sx, sz) * 0.27, 0.36, basalt, axis='Y', verts=8, do_smooth=False)
        if k % 2 == 0:
            ucyl(objs, "Vent stack ember mouth", (xx, 3.47, zz), min(sx, sz) * 0.16, 0.1, ember, axis='Y', verts=8, do_smooth=False)
    for k in range(3):
        urod(objs, "Roof sensor mast", (7.2, 3.1, -3.2 - k * 0.55), (7.2, 3.46, -3.55 - k * 0.62), 0.07, armor, verts=5)
    # rear service bulkhead, twin exhaust stacks, cooling pipes
    ubox(objs, "Rear armored bulkhead", (0.0, -0.9, 6.28), (15.8, 4.9, 0.42), armor, 0.14)
    for sx in (-5.2, -3.7):
        ucyl(objs, "Rear exhaust stack", (sx, 1.1, 6.18), 0.62, 3.2, basalt, axis='Y', verts=8, radius2=0.5, do_smooth=False)
        ubox(objs, "Exhaust soot band", (sx, 2.1, 6.18), (1.3, 0.35, 1.3), armor, 0.05)
    ubox(objs, "Rear service door", (4.7, -1.4, 6.44), (2.4, 3.6, 0.16), basalt, 0.08)
    ubox(objs, "Rear service door glow", (4.7, -0.9, 6.56), (1.2, 0.4, 0.08), ember, 0.02)
    # front steps / bollards / barrier blocks
    for k in range(3):
        ubox(objs, "Blast door step", (0.0, -3.2 - k * 0.0, -6.45), (6.6 + k * 1.2, 0.12, 0.42), basalt, 0.04)
    for sx in (-2.6, 2.6):
        ucyl(objs, "Door bollard", (sx, -2.9, -6.42), 0.35, 1.2, armor, axis='Y', verts=7, do_smooth=False)
    for k in range(4):
        ucyl(objs, "Roof ember icicle/vent", (-7.6 + k * 4.0, 2.3, -6.38), 0.22, 1.6, ember if k % 2 == 0 else basalt, axis='Y', verts=5, radius2=0.08, do_smooth=False)


def build_volcanic_radar_array(objs, M):
    steel, conc, cyan = M["Volcanic_Steel"], M["Volcanic_Concrete"], M["Emit_CyanWhite"]
    # local origin at pedestal collider center; exact pedestal box 3.5 x 9.6 x 3.5
    ubox(objs, "Volcanic radar pedestal core", (0.0, 0.0, 0.0), (3.5, 9.6, 3.5), conc, 0.25)
    for sx in (-1, 1):
        for sz in (-1, 1):
            ubox(objs, "Radar pedestal corner plate", (sx * 1.52, -0.3, sz * 1.52), (0.92, 7.8, 0.92), steel, 0.12)
            ubox(objs, "Radar pedestal footing", (sx * 1.42, -4.35, sz * 1.42), (1.28, 0.9, 1.28), steel, 0.10)
    for k in range(4):
        ubox(objs, "Pedestal armor belt", (0.0, -3.2 + k * 2.1, -1.74), (3.25, 0.48, 0.2), steel, 0.04)
        ubox(objs, "Pedestal armor belt side", (-1.74, -3.2 + k * 2.1, 0.0), (0.2, 0.48, 3.05), steel, 0.04)
    ubox(objs, "Pedestal blast door", (0.0, -2.2, -1.78), (1.28, 2.6, 0.12), steel, 0.06)
    for k in range(6):
        urod(objs, "Radar ladder rung", (-0.55, -1.8 + k * 0.6, 1.82), (0.55, -1.8 + k * 0.6, 1.82), 0.055, steel, verts=5)
    # heat-scorched armor panels and ember/cyan caution lamps (cyan-white remains command cue)
    ubox(objs, "Pedestal scorch plate", (1.0, 1.4, -1.82), (1.3, 3.8, 0.12), steel, 0.06)
    ubox(objs, "Pedestal cyan status bar", (0.0, 3.05, -1.82), (2.2, 0.32, 0.12), cyan, 0.04)
    # turret + dish on top (y >= 4.8)
    ucyl(objs, "Turret ring housing", (0.0, 5.15, 0.0), 1.65, 0.7, steel, axis='Y', verts=12, do_smooth=False)
    ubox(objs, "Turret yoke", (0.0, 5.9, 0.0), (1.2, 1.1, 2.3), steel, 0.12)
    ucyl(objs, "Radar dish reflector", (0.0, 7.2, -0.8), 3.2, 1.4, conc, axis='Z', verts=16, radius2=0.95, do_smooth=True)
    urod(objs, "Radar feed arm", (0.0, 7.2, -1.4), (0.0, 7.2, -3.3), 0.14, steel, verts=7)
    ucyl(objs, "Radar feed receiver", (0.0, 7.2, -3.35), 0.38, 0.45, steel, axis='Z', verts=8, do_smooth=False)
    for k in range(4):
        a = TAU * k / 4 + 0.4
        urod(objs, "Dish support strut", (math.cos(a) * 1.6, 5.4 + math.sin(a) * 0.7, math.sin(a) * 1.6),
             (0.0, 7.2, -1.2), 0.09, steel, verts=5)
    urod(objs, "Dish back brace", (-2.4, 6.9, 0.6), (2.4, 6.9, 0.6), 0.12, steel, verts=5)
    # cyan-white beacon lamp + halo rings (readable, not gold/ember)
    ucyl(objs, "Cyan radar beacon lamp", (0.0, 8.95, 0.0), 0.42, 0.6, cyan, axis='Y', verts=8, do_smooth=False)
    ucyl(objs, "Cyan radar beacon halo", (0.0, 8.95, 0.0), 0.85, 0.26, cyan, axis='Y', verts=12, do_smooth=False)
    urod(objs, "Radar antenna whip", (0.0, 5.1, 1.2), (0.0, 10.8, 1.2), 0.06, steel, verts=5, radius2=0.025)
    ubox(objs, "Dish heat shield rim", (0.0, 6.6, 0.35), (3.6, 0.45, 0.7), steel, 0.16)
    ubox(objs, "Pedestal conduit", (1.55, 1.4, -1.0), (0.38, 4.6, 0.5), steel, 0.08)


def build_volcanic_lookout_tower(objs, M):
    armor, steel, basalt, ember = M["Volcanic_Armor"], M["Volcanic_Steel"], M["Volcanic_Basalt"], M["Volcanic_Emit_Ember"]
    # local origin = cabin collider center; same 5.2 x 2.5 x 5.2 cabin contract as Arctic
    ubox(objs, "Lookout cabin core", (0.0, 0.0, 0.0), (4.95, 2.3, 4.9), basalt, 0.18)
    ubox(objs, "Lookout blast roof slab", (0.0, 1.28, 0.0), (5.95, 0.34, 5.95), armor, 0.12)
    ubox(objs, "Lookout roof basalt cap", (0.0, 1.58, -0.25), (5.5, 0.34, 5.2), basalt, 0.2, rot_u=(0, 0, -1.0))
    ubox(objs, "Lookout roof rim", (0.0, 1.45, -2.98), (6.0, 0.38, 0.22), armor, 0.04)
    # front/side views with ember glow behind armored shutters
    ubox(objs, "Lookout front shutter frame", (0.0, 0.28, -2.55), (4.65, 1.4, 0.24), steel, 0.06)
    ubox(objs, "Lookout front ember glass", (0.0, 0.28, -2.66), (4.1, 1.05, 0.12), ember, 0.03)
    for xx in (-1.35, 0.0, 1.35):
        ubox(objs, "Lookout front mullion", (xx, 0.28, -2.72), (0.16, 1.1, 0.08), armor, 0.0)
    for side in (-1, 1):
        ubox(objs, "Lookout side slit frame", (side * 2.54, 0.32, 0.25), (0.16, 1.15, 2.35), steel, 0.05)
        ubox(objs, "Lookout side ember slit", (side * 2.62, 0.32, 0.25), (0.08, 0.75, 1.85), ember, 0.02)
        ubox(objs, "Lookout side basalt plate", (side * 2.55, -0.35, -1.9), (0.22, 1.5, 0.9), basalt, 0.04)
    ubox(objs, "Lookout blast door", (0.0, -0.2, 2.52), (1.15, 1.95, 0.16), steel, 0.05)
    ubox(objs, "Lookout deck platform", (0.0, -1.25, 0.0), (6.4, 0.35, 6.4), steel, 0.10)
    for side in (-1, 1):
        for k in range(5):
            xx = -3.0 + k * 1.5
            urod(objs, "Lookout rail post", (xx, -1.08, side * 3.1), (xx, -0.2, side * 3.1), 0.065, armor, verts=5)
        urod(objs, "Lookout rail top", (-3.05, -0.18, side * 3.1), (3.05, -0.18, side * 3.1), 0.08, armor, verts=5)
        urod(objs, "Lookout rail mid", (-3.05, -0.65, side * 3.1), (3.05, -0.65, side * 3.1), 0.06, armor, verts=5)
    # tower leg structure (down to local y=-27 like Arctic) with basalt column lower casings
    leg_top, leg_bot = -1.25, -27.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            p_top = (sx * 2.35, leg_top, sz * 2.35)
            p_bot = (sx * 3.1, leg_bot, sz * 3.1)
            urod(objs, "Watchtower leg", p_top, p_bot, 0.23, steel, verts=8)
            # basalt column casing around lower two thirds
            base_pt = Vector(p_top).lerp(Vector(p_bot), 0.28)
            hex_column(objs, "Watchtower basalt pylon", base_pt.x, base_pt.z, leg_bot, leg_top - 6.0, 0.72, basalt, sides=6, taper=0.85)
            for k in range(5):
                t = 0.08 + k * 0.2
                p = Vector(p_top).lerp(Vector(p_bot), t)
                ubox(objs, "Watchtower leg gusset", tuple(p), (0.64, 0.48, 0.64), armor, 0.06)
            ubox(objs, "Watchtower footing", (sx * 3.1, leg_bot + 0.45, sz * 3.1), (1.35, 0.9, 1.35), basalt, 0.18)
    for lv in range(5):
        y = leg_top - 2.4 - lv * 5.1
        t = (leg_top - y) / (leg_top - leg_bot)
        half = 2.35 + (3.1 - 2.35) * t
        for sgn in (-1, 1):
            urod(objs, "Watchtower ring beam", (-half, y, sgn * half), (half, y, sgn * half), 0.13, steel, verts=6)
            urod(objs, "Watchtower ring beam", (sgn * half, y, -half), (sgn * half, y, half), 0.13, steel, verts=6)
        if lv < 4:
            y2 = y - 5.1
            t2 = (leg_top - y2) / (leg_top - leg_bot)
            half2 = 2.35 + (3.1 - 2.35) * t2
            for sgn in (-1, 1):
                urod(objs, "Watchtower X brace", (-half, y, sgn * half), (half2, y2, sgn * half2), 0.085, steel, verts=5)
                urod(objs, "Watchtower X brace", (half, y, sgn * half), (-half2, y2, sgn * half2), 0.085, steel, verts=5)
                urod(objs, "Watchtower side X brace", (sgn * half, y, -half), (sgn * half2, y2, half2), 0.085, steel, verts=5)
                urod(objs, "Watchtower side X brace", (sgn * half, y, half), (sgn * half2, y2, -half2), 0.085, steel, verts=5)
    for sx in (-0.45, 0.45):
        urod(objs, "Watchtower ladder rail", (sx, leg_bot + 1.0, -2.5), (sx, leg_top - 0.2, -3.05), 0.07, steel, verts=5)
    for k in range(20):
        t = (k + 0.5) / 20.0
        y = (leg_bot + 1.0) + (leg_top - 0.2 - (leg_bot + 1.0)) * t
        z = -2.5 + (-3.05 + 2.5) * t
        urod(objs, "Watchtower ladder rung", (-0.45, y, z), (0.45, y, z), 0.045, steel, verts=5)
    # searchlight + warning beacon on roof
    ucyl(objs, "Lookout ember searchlight", (1.9, 1.95, -1.7), 0.42, 0.8, ember, axis='Z', verts=8, do_smooth=False)
    ubox(objs, "Searchlight bracket", (1.9, 1.78, -1.7), (0.65, 0.42, 0.75), armor, 0.06)
    urod(objs, "Watchtower antenna", (-2.2, 1.7, 1.9), (-2.2, 4.6, 1.9), 0.075, steel, verts=5, radius2=0.025)
    ubox(objs, "Watchtower antenna arm", (-2.2, 3.9, 1.9), (1.2, 0.12, 0.12), steel, 0.02)
    ucyl(objs, "Watchtower ember beacon", (-2.2, 4.72, 1.9), 0.22, 0.3, ember, axis='Y', verts=6, do_smooth=False)


def _volcanic_base_props(objs, M):
    build_base_props(objs, M, "volcanic")


BUILDERS = {
    "volcanic": {
        "BasaltArch_1": lambda o, M: build_basalt_arch(o, M, 0),
        "BasaltArch_2": lambda o, M: build_basalt_arch(o, M, 1),
        "BasaltArch_3": lambda o, M: build_basalt_arch(o, M, 2),
        "BasaltArch_4": lambda o, M: build_basalt_arch(o, M, 3),
        "BasaltArch_5": lambda o, M: build_basalt_arch(o, M, 4),
        "BasaltTooth_1": lambda o, M: build_basalt_tooth(o, M, 0),
        "BasaltTooth_2": lambda o, M: build_basalt_tooth(o, M, 1),
        "BasaltTooth_3": lambda o, M: build_basalt_tooth(o, M, 2),
        "BasaltTooth_4": lambda o, M: build_basalt_tooth(o, M, 3),
        "BasaltTooth_5": lambda o, M: build_basalt_tooth(o, M, 4),
        "VolcanicPlug": lambda o, M: build_volcanic_plug(o, M),
        "GeyserPlume": lambda o, M: build_geyser_plume(o, M),
        "GeyserVent": lambda o, M: build_geyser_vent(o, M),
        "BasaltCliff_A": lambda o, M: build_basalt_cliff(o, M, 0),
        "BasaltCliff_B": lambda o, M: build_basalt_cliff(o, M, 1),
        "VolcanicLaunchOperations": lambda o, M: build_volcanic_launch_operations(o, M),
        "VolcanicRadarArray": lambda o, M: build_volcanic_radar_array(o, M),
        "VolcanicLookoutTower": lambda o, M: build_volcanic_lookout_tower(o, M),
        "VolcanicBaseProps": lambda o, M: _volcanic_base_props(o, M),
    }
}
