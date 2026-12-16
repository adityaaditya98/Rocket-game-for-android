"""Arctic Harbor Phase 3 authored world models: ice needles, slalom icebergs, calving arch, frozen trawler,
twin bergs, guide buoys/channel beacon, ice cliffs and the launch-site environment kit."""
import math
import random
from mathutils import Vector

from phase3_world_lib import *  # noqa
from phase3_world_lib import _rot_matrix


# --------------------------------------------------------------------------- ice spires / icebergs
def build_ice_needle(objs, M, variant):
    blues = [M["Arctic_IceBlue"], M["Arctic_IceDeep"], M["Arctic_Ice"]]
    blue, deep, snow = blues
    emit = M["Arctic_Emit_Cool"]
    rnd = random.Random(301 + variant * 37)
    H = [34.0, 31.0, 37.0][variant]
    R = [9.6, 8.8, 10.0][variant]
    # main pressure-ridge spire
    main_rings = [
        (-3.0, R * 0.98, R * 1.00),
        (0.5, R * 0.95, R * 0.92),
        (H * 0.18, R * 0.84, R * 0.90),
        (H * 0.36, R * 0.66, R * 0.74),
        (H * 0.55, R * 0.48, R * 0.58),
        (H * 0.74, R * 0.30, R * 0.38),
        (H * 0.90, R * 0.16, R * 0.20),
        (H, R * 0.035, R * 0.045),
    ]
    main_rings = [(y, rx * rnd.uniform(0.94, 1.06), rz * rnd.uniform(0.94, 1.06)) for y, rx, rz in main_rings]
    uloft(objs, "Ice needle main spire", 0.0, 0.0, main_rings, 7, blue, seed=31 + variant, noise=0.12)
    # secondary jagged spires (pressure ridge)
    shards = [
        (3.3, -2.4, H * (0.58 if variant != 1 else 0.72), 3.9, 0),
        (-3.8, 2.1, H * (0.46 if variant == 2 else 0.51), 3.6, 5),
        (0.6, 4.4, H * 0.34, 3.1, 11),
    ]
    if variant == 2:
        shards.append((-2.8, -4.6, H * 0.28, 2.8, 17))
    for i, (sx, sz, h, r, seed) in enumerate(shards):
        rings = [(-3.0, r * 1.08), (0.4, r), (h * 0.36, r * 0.72), (h * 0.70, r * 0.38), (h, r * 0.06)]
        uloft(objs, f"Pressure ridge shard {i}", sx, sz, rings, 6, blue if i % 2 == 0 else deep, seed=seed + variant, noise=0.13)
    # deep blue undercut shelves / fractured base blocks
    for i in range(9):
        a = TAU * i / 9 + variant * 0.4
        rr = R * rnd.uniform(0.72, 0.94)
        px, pz = math.cos(a) * rr, math.sin(a) * rr
        ubox(objs, "Fractured ice shelf", (px, rnd.uniform(0.3, 4.6), pz),
             (rnd.uniform(2.4, 4.6), rnd.uniform(1.0, 2.2), rnd.uniform(2.0, 4.2)),
             deep if i % 3 else blue, 0.25, rot_u=(rnd.uniform(0, 10), rnd.uniform(0, 90), rnd.uniform(0, 10)))
    # vertical fracture cracks (dark seams) on lower faces
    for i in range(8):
        a = TAU * i / 8 + 0.2
        rr = R * rnd.uniform(0.62, 0.8)
        yc = rnd.uniform(H * 0.12, H * 0.48)
        ubox(objs, "Ice fissure", (math.cos(a) * rr, yc, math.sin(a) * rr),
             (0.35, H * rnd.uniform(0.14, 0.28), 0.55), deep, 0.0,
             rot_u=(rnd.uniform(-8, 8), math.degrees(-a), rnd.uniform(-12, 12)))
    # snow caps and rime shelves around the upper third
    for i, (sx, sz, h, r, seed) in enumerate([(0, 0, H, R, 31 + variant)]):
        cap_rings = [(H * 0.86, R * 0.21), (H * 0.93, R * 0.16), (H * 0.99, R * 0.07), (H * 1.005, R * 0.012)]
        uloft(objs, "Snow cap", sx, sz, cap_rings, 6, snow, seed=seed + 7, noise=0.1)
    for i in range(5):
        a = TAU * i / 5 + 0.6
        rr = R * (0.25 + 0.07 * i)
        ubox(objs, "Wind snow ledge", (math.cos(a) * rr, H * (0.42 + 0.09 * i), math.sin(a) * rr),
             (rnd.uniform(1.6, 2.8), 0.45, rnd.uniform(1.2, 2.2)), snow, 0.16,
             rot_u=(rnd.uniform(-8, 8), math.degrees(-a), rnd.uniform(-8, 8)))
    # cold cyan navigation crystals on the rock face (visible runes)
    for k, (yy, xx, zz) in enumerate([(H * 0.62, R * 0.34, -R * 0.15), (H * 0.30, -R * 0.5, 0.2 * R), (H * 0.76, -R * 0.12, 0.22 * R)]):
        ubox(objs, "Ice crystal rune", (xx, yy, zz), (0.42, 2.6, 0.85), emit, 0.04, rot_u=(0, 0, 24 if k % 2 else -24))


def _iceberg_mass(objs, M, name, cx, cz, height, rx, rz, seed, lean=(0.0, 0.0), sides=8, snow_cap=True):
    blue, deep, snow, emit = M["Arctic_IceBlue"], M["Arctic_IceDeep"], M["Arctic_Ice"], M["Arctic_Emit_Cool"]
    rnd = random.Random(seed)
    rings = [
        (-4.0, rx * 1.0, rz * 1.0),
        (-0.5, rx * 1.02, rz * 0.98),
        (height * 0.16, rx * 0.95, rz * 0.90),
        (height * 0.38, rx * 0.82, rz * 0.76),
        (height * 0.60, rx * 0.66, rz * 0.58),
        (height * 0.78, rx * 0.48, rz * 0.40),
        (height * 0.91, rx * 0.30, rz * 0.25),
        (height, rx * 0.11, rz * 0.09),
    ]
    built = []
    for r_i, (y, a, b) in enumerate(rings):
        built.append((y, a * rnd.uniform(0.92, 1.08), b * rnd.uniform(0.92, 1.08)))
    # offset upper rings to lean the mass
    verts_rings = []
    for r_i, (y, a, b) in enumerate(built):
        t = max(0.0, y) / max(1.0, height)
        verts_rings.append((y, cx + lean[0] * t * t, cz + lean[1] * t * t, a, b))
    # custom loft with per-ring center offset
    rnd2 = random.Random(seed + 5)
    verts = []
    for (y, ox, oz, a, b) in verts_rings:
        for i in range(sides):
            ang = TAU * i / sides + (0.08 if r_i % 2 else 0.0)
            k = 1.0 + rnd2.uniform(-0.10, 0.10)
            verts.append((ox + math.cos(ang) * a * k, y, oz + math.sin(ang) * b * k))
    faces = []
    for r_i in range(len(verts_rings) - 1):
        for i in range(sides):
            p = r_i * sides + i
            q = r_i * sides + (i + 1) % sides
            faces.append((p, q, q + sides, p + sides))
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple((len(verts_rings) - 1) * sides + i for i in range(sides)))
    objs.append(umesh(name + " mass", verts, faces, blue))
    # lower dark underwater shelf + fractured outlet
    deep_rings = [(-4.0, rx * 1.04, rz * 1.04), (-2.4, rx * 1.0, rz * 0.98), (-0.2, rx * 0.92, rz * 0.9)]
    uloft(objs, name + " deep shelf", cx, cz, deep_rings, sides, deep, seed=seed + 9, noise=0.07)
    # snow cap plateau
    if snow_cap:
        cap_rings = [(height * 0.86, rx * 0.27, rz * 0.23), (height * 0.94, rx * 0.20, rz * 0.16),
                     (height * 0.995, rx * 0.08, rz * 0.07), (height * 1.005, rx * 0.012, rz * 0.012)]
        uloft(objs, name + " snow cap", cx + lean[0] * 0.85, cz + lean[1] * 0.85, cap_rings, sides, snow,
              seed=seed + 11, noise=0.09)
    return emit, rnd, built


def build_iceberg_slalom(objs, M, variant):
    blue, deep, snow, emit = M["Arctic_IceBlue"], M["Arctic_IceDeep"], M["Arctic_Ice"], M["Arctic_Emit_Cool"]
    rnd = random.Random(410 + variant * 71)
    H = [64.0, 70.0, 76.0][variant]
    # main tabular/angular glacier body
    lean = [(2.0, -1.5), (-2.4, 2.0), (1.2, 2.4)][variant]
    _, _, _ = _iceberg_mass(objs, M, "Glacier", 0.0, 0.0, H, 17.5, 16.0, 410 + variant, lean=lean, sides=9)
    # secondary buttress mass and serac shoulder
    _iceberg_mass(objs, M, "Serac shoulder", [8.5, -8.0, 7.5][variant], [2.5, -3.5, 4.0][variant],
                  H * 0.62, 8.5, 9.0, 520 + variant, lean=(-1.2, 0.8), sides=7)
    _iceberg_mass(objs, M, "Outlet lobe", [-8.2, 7.2, -7.0][variant], [-3.5, 4.0, -4.0][variant],
                  H * 0.44, 7.5, 7.0, 630 + variant, lean=(0.7, -0.5), sides=7)
    # pressure ridge shards across the top shoulder
    for i in range(6 + variant):
        ang = rnd.uniform(0, TAU)
        rad = rnd.uniform(4.0, 11.0)
        px, pz = math.cos(ang) * rad, math.sin(ang) * rad * 0.9
        sh = rnd.uniform(7.0, 15.0)
        rings = [(0.0, 2.6), (sh * 0.42, 1.8), (sh * 0.76, 1.0), (sh, 0.08)]
        uloft(objs, "Pressure ridge serac", px, pz, rings, 5, blue if i % 2 == 0 else snow, seed=700 + i + variant,
              noise=0.18)
        # shift ring base up to the local shoulder
        objs[-1].location = (0, 0, 0)
        for v in objs[-1].data.vertices:
            # vertex coords are Blender; shift in Unity space by b2u -> add height offset then back
            ux, uy, uz = b2u(v.co)
            ub = u2b((ux, uy + H * 0.66, uz))
            v.co = Vector(ub)
    # deep blue vertical crevasse walls around the main faces
    for i in range(10 + variant * 2):
        a = TAU * i / (10 + variant * 2) + rnd.uniform(-0.15, 0.15)
        rr = rnd.uniform(11.5, 15.0)
        yy = rnd.uniform(8.0, H * 0.52)
        ubox(objs, "Crevasse wall", (math.cos(a) * rr, yy, math.sin(a) * rr),
             (rnd.uniform(1.0, 1.8), rnd.uniform(8.0, 18.0), rnd.uniform(1.4, 2.6)), deep, 0.12,
             rot_u=(rnd.uniform(-5, 5), math.degrees(-a) + rnd.uniform(-20, 20), rnd.uniform(-7, 7)))
    # waterline wave-cut terraces (flat shelves) and snow cornices on front/approach face (-Z)
    for i in range(5):
        w = rnd.uniform(8.0, 15.0)
        ubox(objs, "Wave-cut ice terrace", (rnd.uniform(-10, 10), 1.2 + i * 0.8, -15.6 + i * 0.35),
             (w, 0.9, rnd.uniform(1.8, 2.8)), snow if i % 2 == 0 else blue, 0.2,
             rot_u=(rnd.uniform(-2, 2), 0, rnd.uniform(-2, 2)))
    for i in range(7):
        yy = H * (0.42 + 0.065 * i)
        xx = rnd.uniform(-8, 8)
        zz = -12.5 + 0.18 * i * 2
        ubox(objs, "Snow cornice", (xx, yy, zz), (rnd.uniform(5.0, 9.0), 0.8, rnd.uniform(2.0, 3.2)), snow, 0.22,
             rot_u=(rnd.uniform(-6, 6), rnd.uniform(-8, 8), rnd.uniform(-6, 6)))
    # cyan guide runes / fracture glow on the approach face
    for k, (yy, xx) in enumerate([(H * 0.34, -6.0), (H * 0.48, 5.5), (H * 0.58, -1.0)]):
        ubox(objs, "Glacier guide rune", (xx, yy, -15.8 + 0.15 * k), (3.2, 0.55, 0.42), emit, 0.04,
             rot_u=(0, 0, 18 if k == 1 else -12))
    # hanging icicle teeth under upper shelves (front face)
    for i in range(6):
        xx = -9.0 + i * 3.4
        yy = H * 0.53 - (i % 2) * 2.0
        ucyl(objs, "Ice fringe", (xx, yy - 5.0, -13.4 + (i % 2) * 0.8), 0.65, 9.5, snow, axis='Y', verts=5, radius2=0.08)


def build_twin_berg(objs, M, variant):
    blue, deep, snow, emit = M["Arctic_IceBlue"], M["Arctic_IceDeep"], M["Arctic_Ice"], M["Arctic_Emit_Cool"]
    rnd = random.Random(880 + variant * 53)
    H = [48.0, 56.0][variant]
    if variant == 0:
        _iceberg_mass(objs, M, "Twin berg west spire", -5.0, 1.0, H, 13.5, 12.0, 881, lean=(-2.0, 1.0), sides=8)
        _iceberg_mass(objs, M, "Twin berg east spire", 7.0, -2.0, H * 0.68, 11.0, 10.5, 892, lean=(1.5, -1.2), sides=8)
        _iceberg_mass(objs, M, "Twin berg saddle", -1.0, 5.0, H * 0.36, 10.0, 8.5, 903, lean=(0, 0), sides=7)
    else:
        _iceberg_mass(objs, M, "Twin berg main massif", 0.0, 0.0, H, 20.0, 17.0, 911, lean=(2.5, -2.0), sides=9)
        _iceberg_mass(objs, M, "Twin berg eastern tower", 12.0, 2.0, H * 0.80, 9.0, 8.5, 922, lean=(-1.0, 1.5), sides=8)
        _iceberg_mass(objs, M, "Twin berg western blade", -12.0, -2.0, H * 0.62, 7.5, 9.0, 933, lean=(-1.5, -0.5), sides=7)
    # fracture ledges / crevasses around both masses
    for i in range(12):
        a = TAU * i / 12 + rnd.uniform(-0.2, 0.2)
        rr = rnd.uniform(15.0, 20.0) if variant == 1 else rnd.uniform(10.5, 15.0)
        yy = rnd.uniform(2.0, 6.0) if i % 3 == 0 else rnd.uniform(7.0, H * 0.45)
        ubox(objs, "Berg fracture", (math.cos(a) * rr, yy, math.sin(a) * rr),
             (rnd.uniform(2.0, 4.4), rnd.uniform(1.0, 3.0) if i % 3 == 0 else rnd.uniform(5.0, 12.0), rnd.uniform(1.6, 3.0)),
             deep if i % 2 else blue, 0.14, rot_u=(rnd.uniform(-8, 8), math.degrees(-a), rnd.uniform(-8, 8)))
    # snow shelves + cornices on upper shoulders
    for i in range(10):
        a = rnd.uniform(0, TAU)
        rr = rnd.uniform(4.0, 13.0)
        yy = H * rnd.uniform(0.35, 0.78)
        ubox(objs, "Snow shelf", (math.cos(a) * rr, yy, math.sin(a) * rr),
             (rnd.uniform(4.5, 9.0), 0.85, rnd.uniform(2.0, 3.6)), snow, 0.22,
             rot_u=(rnd.uniform(-8, 8), math.degrees(-a) + rnd.uniform(-15, 15), rnd.uniform(-8, 8)))
    # glowing fracture beacons along the approach face (-Z)
    for k in range(3):
        px = [-8.0, 2.0, 10.0][k]
        py = H * [0.34, 0.50, 0.43][k]
        ubox(objs, "Berg signal seam", (px, py, -(17.0 if variant == 0 else 16.5) + k * 1.0),
             (4.2, 0.55, 0.42), emit, 0.04, rot_u=(0, 0, [-16, 22, -10][k]))
        ubox(objs, "Berg dark seam", (px + 1.0, py - 1.2, -(17.1 if variant == 0 else 16.6) + k * 1.0),
             (5.2, 0.5, 0.3), deep, 0.02, rot_u=(0, 0, [-16, 22, -10][k]))


# --------------------------------------------------------------------------- calving arch
def build_calving_arch(objs, M):
    blue, snow, steel, emit = M["Arctic_IceBlue"], M["Arctic_Ice"], M["Arctic_Steel"], M["Arctic_Emit_Cool"]
    rnd = random.Random(1360)
    w, clr, d = CALVING_ARCH["w"], CALVING_ARCH["clr"], CALVING_ARCH["d"]
    add_curved_arch("arctic", "CalvingArch", objs, M, CALVING_ARCH, facets=9)
    # ice buttress blocks / hanging snow shelves along the piers (all within collider bounds)
    for side in (-1, 1):
        pfx = "Calving arch " + ("W" if side < 0 else "E")
        x_in, x_out = side * w * 0.5, side * (w * 0.5 + d * 0.62)
        for k in range(7):
            yy = 6.0 + k * 8.0 + rnd.uniform(-1.5, 1.5)
            if yy > clr - 3.0:
                break
            zf = -d * 0.5 + 0.28 if k % 2 == 0 else d * 0.5 - 0.28
            ubox(objs, pfx + " snow cornice", ((x_in + x_out) * 0.5, yy, zf),
                 (abs(x_out - x_in) * 0.74, 1.35, 0.62), snow, 0.18)
            ubox(objs, pfx + " blue fissure", (x_in + side * 1.6, yy + 2.6, zf),
                 (0.5, 4.8, 0.34), blue, 0.05, rot_u=(0, 0, side * 9))
        for k in range(3):
            yy = clr * (0.22 + 0.24 * k)
            ubox(objs, pfx + " amber safety marker", ((x_in + x_out) * 0.5, yy, -d * 0.5 + 0.12),
                 (abs(x_out - x_in) * 0.28, 1.3, 0.24), emit, 0.04)
    # five solid hanging icicles (cover legacy BoxCollider 3 x 10 x 6 at x -42,-21,0,21,42, y 67, z 0)
    for idx, ix in enumerate((-42.0, -21.0, 0.0, 21.0, 42.0)):
        # main solid icicle core matches collider 3 x 10 x 6 centered at y=67, z=0
        ubox(objs, f"Hanging icicle {idx + 1}", (ix, 67.0, 0.0), (3.0, 10.0, 6.0), blue, 0.28)
        # snow crust and tapered ice fang inside the same box extents
        ubox(objs, "Icicle snow crust", (ix, 69.8, -0.2), (2.4, 4.2, 4.8), snow, 0.35)
        ucyl(objs, "Icicle fang", (ix, 64.6, 0.0), 1.2, 5.4, snow, axis='Y', verts=6, radius2=0.35)
        # connector from icicle top (72) up to the arch intrados where there is vertical room
        x_frac = max(-1.0, min(1.0, ix / (w * 0.5)))
        inner_y = clr + math.sqrt(max(0.0, 1.0 - x_frac * x_frac)) * (w * 0.15)
        if inner_y > 72.3:
            ubox(objs, "Icicle ice bridge", (ix, (72.0 + inner_y + 0.4) * 0.5, 0.0),
                 (2.5, (inner_y - 72.0) + 0.6, 4.6), blue, 0.3)
        # cold cyan fracture inlay at the icicle root/front (inside box z > -3)
        ubox(objs, "Icicle warning seam", (ix, 68.6, -2.86), (1.4, 0.55, 0.2), emit, 0.03)


# --------------------------------------------------------------------------- frozen trawler
def build_frozen_trawler(objs, M):
    armor, steel, ice = M["Arctic_Armor"], M["Arctic_Steel"], M["Arctic_Ice"]
    rnd = random.Random(1535)
    # Hull stations along Unity Z (bow toward -Z / approaching rocket)
    stations = [
        (-25.76, 3.4, 5.2, -0.6), (-22.0, 5.0, 4.8, -3.6), (-16.0, 6.0, 4.4, -5.2),
        (-9.0, 6.45, 4.35, -6.05), (-1.0, 6.5, 4.55, -6.25), (7.0, 6.2, 4.85, -6.0),
        (14.0, 5.4, 5.35, -5.1), (19.0, 4.3, 5.9, -3.5), (22.5, 2.8, 6.4, -1.4),
        (24.77, 0.8, 6.8, 0.8),
    ]
    objs.append(uloft_yz_hull("Frozen trawler hull", stations, armor))
    # ice sheath plates along the hull sides (cover old collision hull, add iced trawler character)
    for s_idx in range(len(stations) - 1):
        z0, b0, ty0, by0 = stations[s_idx]
        z1, b1, ty1, by1 = stations[s_idx + 1]
        zc, bc = (z0 + z1) * 0.5, max(b0, b1)
        tyc = (ty0 + ty1) * 0.5
        for sgn in (-1, 1):
            if rnd.random() < 0.35:
                continue
            ubox(objs, "Hull ice/rivet plate", (sgn * (bc - 0.06), tyc - 1.8 + rnd.uniform(-0.8, 0.8), zc),
                 (0.42, rnd.uniform(1.6, 3.4), (z1 - z0) * 0.62), ice if rnd.random() < 0.45 else steel, 0.10)
    # gunwales and deck beams
    for sgn in (-1, 1):
        prev = None
        for i, (z, b, ty, by) in enumerate(stations):
            p = (sgn * (b - 0.18), ty + 0.22, z)
            if prev is not None:
                urod(objs, "Gunwale rail", prev, p, 0.2, steel, verts=6)
            prev = p
    for i, (z, b, ty, by) in enumerate(stations[1:-1]):
        urod(objs, "Deck beam", (-(b - 0.6), ty - 0.1, z), (b - 0.6, ty - 0.1, z), 0.16, steel, verts=6)
        for sgn in (-1, 1):
            urod(objs, "Hull frame rib", (sgn * (b - 0.4), ty - 0.15, z), (sgn * (b * 0.35), by + 1.2, z), 0.15, steel, verts=6)
    # ice-crusted deck / hatch pieces and broken deck debris
    for i, (zz, xx, sx, sy, sz) in enumerate([
        (-10.0, 0.0, 7.2, 0.9, 8.6), (6.0, -1.2, 6.2, 0.75, 6.5), (15.5, 1.0, 4.0, 0.7, 5.2),
        (-18.5, 0.4, 3.4, 0.55, 4.6),
    ]):
        ubox(objs, "Iced deck slab", (xx, 4.35 + i * 0.08, zz), (sx, sy, sz), ice, 0.2, rot_u=(0, 0, (-3, 2, -4, 3)[i]))
    ubox(objs, "Fore hatch", (0.0, 4.55, -6.0), (5.0, 0.55, 5.4), steel, 0.12)
    ubox(objs, "Fore hatch snow", (0.0, 4.95, -6.0), (4.6, 0.45, 5.0), ice, 0.2, rot_u=(0, 0, 3))
    ucyl(objs, "Anchor winch drum", (-2.2, 5.2, -19.5), 0.8, 2.6, ice, axis='X', verts=10)
    ubox(objs, "Winch frame", (-2.2, 4.9, -19.5), (3.2, 1.0, 2.4), steel, 0.12)
    # protruding ice / frozen spray clumps along hull sides (reach exact port x = -6.67)
    for i in range(12):
        sgn = -1 if i % 2 == 0 else 1
        zz = rnd.uniform(-22.5, 22.0)
        band = next((s for s in stations if s[0] >= zz), stations[-1])
        b_here = band[1]
        xx = sgn * (b_here - 0.72)
        if sgn < 0:
            xx = max(-7.0, xx)
        ubox(objs, "Hull ice accretion", (xx, rnd.uniform(1.0, 5.2), zz),
             (rnd.uniform(0.7, 0.95), rnd.uniform(1.6, 3.8), rnd.uniform(1.8, 3.2)), ice, 0.28,
             rot_u=(rnd.uniform(-12, 12), rnd.uniform(-8, 8), rnd.uniform(-15, 15)))
    # port ice shelf reaches exact legacy hull local x min (-6.67)
    ubox(objs, "Port ice shelf", (-6.38, 3.6, 1.5), (0.58, 2.4, 12.0), ice, 0.18)
    # keel skeg reaches exact bottom y=-6.77
    ubox(objs, "Ice-keeled skeg", (0.0, -6.42, -4.0), (1.4, 0.7, 24.0), steel, 0.16)
    ubox(objs, "Keel ice keel", (0.0, -6.55, 6.0), (0.9, 0.44, 12.0), ice, 0.12, rot_u=(0, 0, 0))

    # ---- broken deck cabin / wheelhouse tower: fills legacy collider local center (0, 13.34, -7), size 11 x 23 x 12
    # box spans x -5.5..5.5, y 1.84..24.84, z -13..-1
    ubox(objs, "Wheelhouse lower tier", (0.0, 6.3, -7.0), (10.6, 8.9, 11.4), armor, 0.35)
    ubox(objs, "Wheelhouse mid tier", (0.0, 13.4, -7.1), (10.2, 5.9, 10.6), armor, 0.3)
    ubox(objs, "Wheelhouse upper tower", (0.0, 19.3, -7.25), (9.4, 6.0, 9.6), armor, 0.3)
    ubox(objs, "Wheelhouse collapsed roof", (0.0, 23.6, -7.0), (10.2, 2.1, 10.4), steel, 0.28, rot_u=(0, 0, 1.5))
    ubox(objs, "Roof snow load", (0.0, 24.4, -7.2), (10.0, 0.8, 9.2), ice, 0.32, rot_u=(0, 2, -1.5))
    # ice sheet draped over front/back/side of tower + icicles
    for k, (xx, yy, zz, sx, sy, sz) in enumerate([
        (-4.9, 17.0, -12.4, 1.0, 12.0, 1.0), (4.8, 19.5, -12.3, 1.0, 9.0, 1.0),
        (0.0, 12.0, -12.35, 7.8, 9.5, 0.9), (-2.0, 22.0, -12.2, 5.2, 4.2, 0.9),
    ]):
        ubox(objs, "Tower rime sheet", (xx, yy, zz), (sx, sy, sz), ice, 0.28, rot_u=(0, 0, (-4, 6, 2, -2)[k]))
    # bridge windows (dark recessed steel frames + ice glass panes, all inside collider box)
    for row, yy in enumerate((17.0, 20.2)):
        for col, xx in enumerate((-3.0, 0.0, 2.2)):
            if (row + col) % 3 == 1:
                continue
            ubox(objs, "Bridge window", (xx, yy, -12.95), (1.55, 1.45, 0.34), steel, 0.08)
            ubox(objs, "Bridge ice pane", (xx, yy, -13.10), (1.2, 1.1, 0.2), ice, 0.06)
    for yy in (8.4, 11.2):
        for xx in (-3.6, -0.2, 3.2):
            if (int(yy) + int(xx)) % 2 == 0:
                ubox(objs, "Cabin window", (xx, yy, -12.9), (1.7, 1.55, 0.38), steel, 0.08)
                ubox(objs, "Cabin ice pane", (xx, yy, -13.08), (1.3, 1.18, 0.2), ice, 0.06)
    # door + exterior ladder + hanging icicles along roof edge (within collider bounds)
    ubox(objs, "Cabin door", (-1.2, 4.4, -12.68), (1.3, 3.4, 0.28), steel, 0.08)
    ubox(objs, "Door ice rime", (-1.2, 5.9, -12.86), (1.5, 0.9, 0.2), ice, 0.12)
    for k in range(6):
        yy = 2.6 + k * 3.6
        urod(objs, "Cabin ladder rail", (4.5, yy, -12.7), (4.5, yy + 3.6, -12.7), 0.07, steel, verts=5)
    # tower ribs / rivets / exposed frame
    for sgn in (-1, 1):
        for yy in (3.5, 9.2, 15.5, 21.8):
            ubox(objs, "Tower armor belt", (sgn * 5.25, yy, -7.0), (0.55, 1.05, 11.3), steel, 0.1)
    for k in range(5):
        ucyl(objs, "Roof icicle", (-4.2 + k * 2.1, 22.6 - (k % 2) * 0.7, -12.35), 0.34, 3.4, ice, axis='Y', verts=5, radius2=0.06)

    # ---- tall leaning mast: legacy center local (0, 29, 0), Euler(0,0,-11), size 2 x 26 x 2
    # centerline base=(-2.48, 16.24, 0), top=(+2.48, 41.76, 0) (leans toward Unity +X)
    base = Vector((-2.48, 16.2, 0.0))
    top = Vector((2.48, 41.55, 0.0))
    urod(objs, "Tall leaning mast", tuple(base), tuple(top), 0.62, steel, verts=10, radius2=0.36)
    # ice sleeves and mast bands along the lean
    for i, t in enumerate((0.08, 0.28, 0.50, 0.73, 0.92)):
        p = base.lerp(top, t)
        ucyl(objs, "Mast rime collar", tuple(p), 0.78 - t * 0.28, 1.2, ice if i % 2 == 0 else steel, axis='Y', verts=8, do_smooth=False)
    # top cap reaches exact collider top 41.95
    ubox(objs, "Mast truck cap", (2.36, 41.62, 0.0), (1.2, 0.66, 1.2), ice, 0.14)
    # yardarm crossing near y=33.2, slight rake, plus gaff
    urod(objs, "Mast yardarm", (-4.9, 33.7, 0.1), (5.2, 32.7, -0.1), 0.16, steel, verts=7, radius2=0.11)
    urod(objs, "Mast gaff", (2.6, 37.4, 0.0), (6.2, 35.4, 0.0), 0.1, steel, verts=6)
    # shrouds / stays (bow stay toward cabin, port/starboard stays down to deck)
    urod(objs, "Mast stay fore", (1.5, 35.6, 0.0), (-4.6, 23.5, -6.0), 0.06, steel, verts=5)
    urod(objs, "Mast stay aft", (2.1, 39.0, 0.0), (5.6, 8.8, 8.5), 0.055, steel, verts=5)
    urod(objs, "Mast stay port", (-0.4, 32.0, 0.0), (-6.2, 5.4, -1.0), 0.06, steel, verts=5)
    urod(objs, "Mast stay stbd", (-0.4, 32.0, 0.0), (6.2, 5.0, 1.8), 0.06, steel, verts=5)
    # ladder rungs on the mast
    for k in range(9):
        t = 0.1 + k * 0.075
        p = base.lerp(top, t)
        urod(objs, "Mast rung", (p.x - 0.42, p.y, p.z + 0.55), (p.x + 0.42, p.y, p.z + 0.55), 0.045, ice, verts=5)

    # ---- tattered sail: matches legacy collider local center (4, 33, 0), Euler(0, 25, 12), size 7 x 9 x 0.6
    sail_c = Vector((4.0, 33.0, 0.0))
    R = _rot_matrix((0.0, 25.0, 12.0))
    cols, rows = 5, 5
    u0, u1 = -3.6, 3.6
    v0, v1 = -4.58, 4.55
    sverts = []
    for r_i in range(rows + 1):
        v = v0 + (v1 - v0) * r_i / rows
        for c_i in range(cols + 1):
            u = u0 + (u1 - u0) * c_i / cols
            # slight torn/ragged bottom edge and frozen billow along plane normal
            vv = v
            if r_i == 0:
                vv += [0.55, -0.25, 0.35, -0.4, 0.3, 0.6][c_i]
            billow = 0.16 * math.sin((c_i / cols) * math.pi) * math.sin(r_i / rows * math.pi)
            p = sail_c + R @ Vector((u, vv, billow))
            sverts.append(tuple(p))
    sfaces = []
    for r_i in range(rows):
        for c_i in range(cols):
            a = r_i * (cols + 1) + c_i
            b = a + 1
            d = a + cols + 1
            c = d + 1
            sfaces.append((a, b, c, d))
    objs.append(umesh("Ice-caked tattered sail", sverts, sfaces, ice))
    # sail corner bolt-rope / yard lace lines
    for c_i in (0, cols):
        u = u0 + (u1 - u0) * c_i / cols
        p_top = sail_c + R @ Vector((u, v1, 0.0))
        p_bot = sail_c + R @ Vector((u, v0, 0.0))
        urod(objs, "Sail bolt rope", tuple(p_top), tuple(p_bot), 0.055, steel, verts=5)
    # sail gaskets near the yardarm
    for u in (-2.4, -0.8, 0.8, 2.4):
        p = sail_c + R @ Vector((u, v1 + 0.1, 0.0))
        urod(objs, "Sail gasket", tuple(p + Vector((0, -0.35, 0))), tuple(p + Vector((0, 0.5, 0))), 0.075, ice, verts=5)
    # a few ice/snow chunks at the mast base and rail edges
    for k in range(6):
        xx = -5.8 + k * 2.3
        ubox(objs, "Rail ice rime", (xx, 5.15 + (k % 2) * 0.4, -20.0 + k * 7.6), (1.5, 0.8, 2.2), ice, 0.25,
             rot_u=(0, 0, -6 + k * 3))


# --------------------------------------------------------------------------- buoys and channel beacon
def build_guide_buoy(objs, M):
    ice, gold = M["Arctic_Ice"], M["Emit_Gold"]
    # 10 x 11.4 x 9 envelope centered at root (legacy rBounds center y 5.7, size 10 x 11.4 x 9)
    # faceted ice float hull x +-5, z +-4.5, y 0..2.6
    rings = [(0.0, 3.4, 3.0), (0.35, 4.7, 4.15), (1.15, 5.0, 4.5), (1.9, 4.3, 3.9), (2.45, 3.2, 2.8)]
    uloft(objs, "Ice floe float", 0.0, 0.0, rings, 8, ice, seed=655, noise=0.04)
    # beveled ice blocks / winter floe chunks around the float
    for i in range(8):
        a = TAU * i / 8
        rr = 4.35
        ubox(objs, "Floe pack chunk", (math.cos(a) * rr, 1.25 + (i % 2) * 0.35, math.sin(a) * rr * 0.88),
             (2.0, 1.3, 1.8), ice, 0.28, rot_u=(0, math.degrees(-a), 12 if i % 2 else -12))
    # white signal pole tower + tripod braces
    ucyl(objs, "Signal pole lower", (0.0, 4.3, 0.0), 0.62, 4.0, ice, axis='Y', verts=8, radius2=0.48, do_smooth=False)
    ucyl(objs, "Signal pole upper", (0.0, 7.5, 0.0), 0.44, 2.6, ice, axis='Y', verts=8, radius2=0.34, do_smooth=False)
    ubox(objs, "Pole base collar", (0.0, 2.55, 0.0), (2.2, 0.6, 2.2), ice, 0.16)
    for k in range(3):
        a = TAU * k / 3 + 0.5
        urod(objs, "Pole tripod brace", (math.cos(a) * 2.9, 2.3, math.sin(a) * 2.75),
             (math.cos(a) * 0.4, 6.5, math.sin(a) * 0.4), 0.14, ice, verts=6)
    for yy in (4.4, 5.9, 7.4):
        urod(objs, "Pole ladder rung", (-0.55, yy, -0.62), (0.55, yy, -0.62), 0.06, ice, verts=5)
    # amber lantern cage + big bright crystal lamp (clearly readable in low quality)
    ucyl(objs, "Lantern gallery", (0.0, 8.85, 0.0), 1.55, 0.42, ice, axis='Y', verts=8, do_smooth=False)
    ubox(objs, "Amber lantern crystal", (0.0, 9.85, 0.0), (2.0, 1.8, 2.0), gold, 0.38)
    ucyl(objs, "Amber lantern cap", (0.0, 10.95, 0.0), 1.45, 0.7, ice, axis='Y', verts=8, radius2=0.42, do_smooth=False)
    # lantern cage posts (ice) around the amber crystal
    for k in range(4):
        a = math.pi * 0.25 + k * math.pi * 0.5
        px, pz = math.cos(a) * 1.35, math.sin(a) * 1.35
        urod(objs, "Lantern cage post", (px, 9.0, pz), (px * 0.82, 10.75, pz * 0.82), 0.11, ice, verts=5)
    # amber halo rings + top finial + side reflector
    ucyl(objs, "Amber halo ring", (0.0, 9.85, 0.0), 1.7, 0.3, gold, axis='Y', verts=12)
    ucyl(objs, "Lantern finial", (0.0, 11.25, 0.0), 0.22, 0.32, ice, axis='Y', verts=6, radius2=0.04, do_smooth=False)
    urod(objs, "Lantern whip", (0.0, 11.1, 0.0), (0.0, 11.4, 0.0), 0.06, ice, verts=5)
    # ice bollards + mooring ring
    for sx in (-2.8, 2.8):
        ucyl(objs, "Mooring bollard", (sx, 3.0, -2.8), 0.35, 0.9, ice, axis='Y', verts=7, do_smooth=False)
    ubox(objs, "Buoy name plate", (0.0, 3.3, -2.55), (2.4, 0.8, 0.3), gold, 0.08)


def build_channel_beacon(objs, M):
    ice, gold = M["Arctic_Ice"], M["Emit_Gold"]
    # Envelope: x +-18, z +-18, y -1..31 (pack ice, shaft, amber lantern)
    # layered pack ice layers (hex rings): (-1,16),(2,18),(6,12),(8,8)
    for i, (yy, rad, ph, h) in enumerate([
        (-1.0, 16.0, 0.0, 2.2), (0.2, 17.6, 0.3, 2.0), (1.2, 16.4, 0.1, 2.0), (2.2, 13.0, 0.45, 2.5),
        (3.4, 11.2, 0.25, 2.4), (4.8, 9.2, 0.6, 2.2), (6.2, 5.8, 0.15, 2.2),
    ]):
        ucyl(objs, f"Layered pack ice {i + 1}", (0.0, yy, 0.0), rad, h, ice, axis='Y', verts=6 if i < 3 else 8, do_smooth=False)
    # broken ice floes around the perimeter (fills the 18 m base footprint)
    rnd = random.Random(615)
    for i in range(14):
        a = TAU * i / 14 + rnd.uniform(-0.1, 0.1)
        rr = rnd.uniform(13.2, 16.6)
        ubox(objs, "Beacon floe slab", (math.cos(a) * rr, rnd.uniform(0.0, 1.4), math.sin(a) * rr),
             (rnd.uniform(3.6, 6.0), rnd.uniform(1.0, 2.0), rnd.uniform(3.2, 5.2)), ice, 0.3,
             rot_u=(rnd.uniform(-6, 6), math.degrees(-a) + rnd.uniform(-20, 20), rnd.uniform(-6, 6)))
    # beacon shaft rings: (5,3.5),(21,2.5),(26,2.4) -> tapered white/icy tower
    ucyl(objs, "Beacon shaft lower", (0.0, 11.0, 0.0), 3.5, 12.0, ice, axis='Y', verts=8, radius2=2.9, do_smooth=False)
    ucyl(objs, "Beacon shaft upper", (0.0, 22.0, 0.0), 2.9, 10.0, ice, axis='Y', verts=8, radius2=2.4, do_smooth=False)
    # shaft rings, access door, ladder, railings, service platform
    for yy, rad in ((8.0, 3.45), (13.2, 2.95), (18.5, 2.75), (23.3, 2.6), (25.6, 2.55)):
        ucyl(objs, "Shaft armor band", (0.0, yy, 0.0), rad, 0.75, ice if int(yy) % 2 else gold, axis='Y', verts=10, do_smooth=False)
    ubox(objs, "Beacon access door", (0.0, 6.1, -3.3), (1.7, 3.2, 0.45), ice, 0.12)
    ubox(objs, "Beacon door amber slit", (0.0, 6.2, -3.55), (0.55, 1.5, 0.2), gold, 0.05)
    for k in range(10):
        yy = 6.5 + k * 1.6
        urod(objs, "Beacon ladder rung", (-0.75, yy, -3.22 - (yy - 6.5) * 0.048), (0.75, yy, -3.22 - (yy - 6.5) * 0.048), 0.07, ice, verts=5)
    ucyl(objs, "Lantern service gallery", (0.0, 23.0, 0.0), 4.6, 0.5, ice, axis='Y', verts=10, do_smooth=False)
    for k in range(10):
        a = TAU * k / 10
        urod(objs, "Gallery railing post", (math.cos(a) * 4.35, 23.3, math.sin(a) * 4.35),
             (math.cos(a) * 4.35, 24.5, math.sin(a) * 4.35), 0.09, ice, verts=5)
    # amber lantern rings (24,3.5),(29,3.5),(31,1.2) -> big faceted lantern drum + crystal crown
    ucyl(objs, "Amber beacon lantern", (0.0, 26.75, 0.0), 3.5, 5.2, gold, axis='Y', verts=10, do_smooth=False)
    ucyl(objs, "Amber lantern crown", (0.0, 30.0, 0.0), 2.9, 2.0, gold, axis='Y', verts=10, radius2=1.15, do_smooth=False)
    ucyl(objs, "Lantern top ice cap", (0.0, 30.75, 0.0), 1.05, 0.5, ice, axis='Y', verts=8, radius2=0.25, do_smooth=False)
    # ice cage mullions around amber lantern
    for k in range(6):
        a = TAU * k / 6 + math.pi / 6
        px, pz = math.cos(a) * 3.62, math.sin(a) * 3.62
        urod(objs, "Lantern ice rib", (px, 24.2, pz), (px, 29.35, pz), 0.18, ice, verts=5)
    # amber lens halos & visible light bar inlay (keeps amber readable from afar/Low quality)
    for yy in (25.3, 28.2):
        ucyl(objs, "Amber lantern halo", (0.0, yy, 0.0), 3.78, 0.55, gold, axis='Y', verts=12)
    for k in range(3):
        yy = 7.5 + k * 5.6
        ubox(objs, "Shaft amber signal slit", (2.7 - k * 0.25, yy, -1.6), (0.55, 2.3, 0.4), gold, 0.05, rot_u=(0, -18, 0))
    ubox(objs, "Beacon top whip", (0.0, 30.98, 0.0), (0.75, 0.04, 0.75), ice, 0.0)


# --------------------------------------------------------------------------- cliffs / environment kit
def build_ice_cliff(objs, M, variant):
    blue, deep, snow, emit = M["Arctic_IceBlue"], M["Arctic_IceDeep"], M["Arctic_Ice"], M["Arctic_Emit_Cool"]
    rnd = random.Random(1200 + variant * 97)
    H = [78.0, 86.0][variant]
    # large glacier cliff wall with several peaks
    peaks = [(-18.0, 4.0, H, 23.0, 27.0), (12.0, -3.0, H * 0.82, 21.0, 24.0), (34.0, 6.0, H * 0.62, 17.0, 20.0), (-38.0, -2.0, H * 0.56, 16.0, 19.0)]
    for i, (px, pz, h, rx, rz) in enumerate(peaks):
        rings = [(-6.0, rx * 1.0, rz * 1.0), (-1.0, rx * 1.02, rz * 0.98), (h * 0.16, rx * 0.92, rz * 0.9),
                 (h * 0.36, rx * 0.78, rz * 0.72), (h * 0.58, rx * 0.60, rz * 0.54), (h * 0.78, rx * 0.42, rz * 0.36),
                 (h * 0.93, rx * 0.24, rz * 0.20), (h, rx * 0.07, rz * 0.06)]
        uloft(objs, f"Cliff massif {i}", px, pz, rings, 8, blue if i % 2 == 0 else deep, seed=1210 + variant * 13 + i, noise=0.13)
        # snow cap plateau
        cap = [(h * 0.87, rx * 0.27, rz * 0.22), (h * 0.95, rx * 0.17, rz * 0.14), (h * 0.995, rx * 0.06, rz * 0.05)]
        uloft(objs, "Cliff snow cap", px + rnd.uniform(-2, 2), pz + rnd.uniform(-2, 2), cap, 7, snow, seed=1230 + i, noise=0.10)
    # stratified ledges & fracture bands across the wall (front face z = -)
    for i in range(26):
        px = rnd.uniform(-46.0, 46.0)
        py = rnd.uniform(2.0, H * 0.72)
        pz = rnd.uniform(-26.0, -8.0) if variant == 0 else rnd.uniform(-24.0, 4.0)
        w = rnd.uniform(6.0, 15.0)
        ubox(objs, "Glacier strata ledge", (px, py, pz), (w, rnd.uniform(1.1, 2.4), rnd.uniform(3.0, 6.0)),
             snow if i % 3 == 0 else (blue if i % 3 == 1 else deep), 0.28,
             rot_u=(rnd.uniform(-5, 5), rnd.uniform(-12, 12), rnd.uniform(-8, 8)))
    # vertical blue crevasse columns / seracs along ridge
    for i in range(16):
        px = rnd.uniform(-40.0, 40.0)
        pz = rnd.uniform(-18.0, 14.0)
        h = rnd.uniform(12.0, 28.0)
        base_y = rnd.uniform(10.0, H * 0.48)
        if abs(px) > 38:
            h *= 0.6
        ubox(objs, "Ice serac column", (px, base_y + h * 0.5, pz), (rnd.uniform(2.4, 4.6), h, rnd.uniform(2.6, 4.8)),
             blue if i % 2 == 0 else snow, 0.26, rot_u=(rnd.uniform(-6, 6), rnd.uniform(-18, 18), rnd.uniform(-8, 8)))
    # frozen ship/outpost lights? use cyan navigation runes along cliff base
    for k, (px, py, pz) in enumerate([(-26.0, 15.0, -22.5), (-4.0, 21.0, -23.5), (20.0, 12.0, -22.0), (36.0, 18.0, -18.0)]):
        ubox(objs, "Cliff beacon seam", (px, py, pz), (3.6, 0.55, 0.42), emit, 0.05, rot_u=(0, 0, -14 + k * 11))
    # snow drifts at the foot (fills base width)
    for i in range(8):
        px = -44.0 + i * 10.6
        ubox(objs, "Foot snow drift", (px, rnd.uniform(0.2, 1.0), rnd.uniform(-18.0, -4.0)),
             (rnd.uniform(7.0, 11.5), rnd.uniform(1.4, 2.6), rnd.uniform(5.0, 8.0)), snow, 0.6)


def build_launch_operations(objs, M):
    conc, armor, warm, ice = M["Arctic_Concrete"], M["Arctic_Armor"], M["Arctic_Emit_Warm"], M["Arctic_Ice"]
    # local origin at collider center; exact box 18 x 7 x 13 (x +-9, y +-3.5, z +-6.5)
    ubox(objs, "Operations armored core", (0.0, 0.0, 0.0), (18.0, 7.0, 13.0), conc, 0.32)
    # roof snow cornice & overhanging eave flush to the collider envelope
    ubox(objs, "Roof snow mantel", (0.0, 3.0, -6.05), (18.0, 0.85, 0.9), ice, 0.22)
    ubox(objs, "Roof snow cap", (-1.4, 3.28, -0.2), (13.2, 0.44, 11.4), ice, 0.24, rot_u=(0, 0, 0.7))
    ubox(objs, "Roof armor cornice", (7.7, 2.85, 0.0), (2.6, 0.95, 13.0), armor, 0.14)
    # front facade (faces -Z): hangar door, warm operations windows, hazard stripes, canopy
    ubox(objs, "Front armor fascia", (0.0, 2.65, -6.35), (17.6, 1.3, 0.3), armor, 0.08)
    ubox(objs, "Hangar door frame", (0.0, -0.92, -6.42), (5.7, 4.7, 0.16), armor, 0.10)
    ubox(objs, "Hangar roller door", (0.0, -0.92, -6.48), (4.9, 4.1, 0.12), conc, 0.05)
    for k in range(7):
        ubox(objs, "Hangar door slat", (0.0, -2.6 + k * 0.56, -6.56), (4.8, 0.16, 0.05), armor, 0.0)
    for side in (-1, 1):
        ubox(objs, "Operations window frame", (side * 5.6, 0.34, -6.46), (4.75, 2.0, 0.10), armor, 0.08)
        ubox(objs, "Operations warm window", (side * 5.6, 0.34, -6.53), (4.15, 1.5, 0.08), warm, 0.04)
        ubox(objs, "Window mullion", (side * 5.6, 0.34, -6.58), (0.18, 1.55, 0.06), armor, 0.0)
        for k in range(3):
            ubox(objs, "Door hazard chevron", (side * 3.25, -2.5 + k * 0.9, -6.57), (0.55, 0.52, 0.06), warm if k == 1 else armor, 0.0)
    # side armor ribs, heat exchangers and structural buttresses (inside box)
    for side in (-1, 1):
        for k in range(5):
            zz = -5.2 + k * 2.6
            ubox(objs, "Side armor buttress", (side * 8.72, -0.6, zz), (0.58, 5.2, 1.15), armor, 0.12)
            ubox(objs, "Side upper ice rime", (side * 8.68, 2.5, zz), (0.56, 1.1, 1.55), ice, 0.16, rot_u=(0, 0, side * 6))
        ubox(objs, "Side vent bank", (side * 8.9, 0.7, 1.6), (0.3, 2.2, 3.4), armor, 0.06)
        for k in range(4):
            ubox(objs, "Side vent louver", (side * 8.98, -0.2 + k * 0.56, 1.6), (0.12, 0.18, 3.0), ice, 0.0)
        urod(objs, "Roof downpipe", (side * 8.68, 3.0, 5.6), (side * 8.68, -2.9, 5.6), 0.16, armor, verts=6)
        ucyl(objs, "Wall floodlight", (side * 8.55, 2.45, -6.2), 0.38, 0.5, warm, axis='Z', verts=8, do_smooth=False)
    # roof mechanical units / vents / antenna stubs constrained inside y top 3.5
    for k, (xx, zz, sx, sz) in enumerate([(-4.8, 3.4, 3.2, 2.8), (2.2, 3.8, 2.6, 3.4), (6.0, 1.6, 2.2, 2.6), (-6.4, -2.2, 2.6, 2.2)]):
        ubox(objs, "Roof HVAC unit", (xx, 3.16, zz), (sx, 0.64, sz), armor, 0.10)
        ucyl(objs, "HVAC fan cowl", (xx, 3.32, zz), min(sx, sz) * 0.28, 0.36, ice, axis='Y', verts=8, do_smooth=False)
    for k in range(3):
        urod(objs, "Roof antenna", (7.3, 3.2, -3.5 - k * 0.5), (7.3, 3.48, -3.9 - k * 0.55), 0.06, armor, verts=5)
    # rear service apron/buttress wall (fits exact back bound)
    ubox(objs, "Rear armor bulkhead", (0.0, -0.9, 6.28), (15.8, 4.9, 0.42), armor, 0.14)
    ubox(objs, "Rear exhaust stack", (-5.2, 1.2, 6.22), (1.2, 3.0, 0.5), ice, 0.10)
    ubox(objs, "Rear service door", (4.8, -1.4, 6.44), (2.4, 3.6, 0.16), armor, 0.08)
    for k in range(5):
        ucyl(objs, "Roof snow icicle", (-7.8 + k * 3.7, 2.25 - (k % 2) * 0.3, -6.38), 0.26, 2.0, ice, axis='Y', verts=5, radius2=0.05)


def build_radar_array(objs, M):
    steel, conc, emit = M["Arctic_Steel"], M["Arctic_Concrete"], M["Arctic_Emit_Cool"]
    # local origin = pedestal collider center; pedestal box 3.5 x 9.6 x 3.5 (x +-1.75, y +-4.8, z +-1.75)
    ubox(objs, "Radar pedestal core", (0.0, 0.0, 0.0), (3.5, 9.6, 3.5), conc, 0.22)
    # armor buttresses and service ladder inside pedestal envelope
    for sx in (-1, 1):
        for sz in (-1, 1):
            ubox(objs, "Pedestal corner buttress", (sx * 1.52, -0.4, sz * 1.52), (0.95, 7.8, 0.95), steel, 0.12)
            ubox(objs, "Pedestal footing", (sx * 1.42, -4.35, sz * 1.42), (1.3, 0.9, 1.3), steel, 0.10)
    for k in range(4):
        ubox(objs, "Pedestal steel belt", (0.0, -3.2 + k * 2.1, -1.74), (3.2, 0.45, 0.2), steel, 0.04)
        ubox(objs, "Pedestal belt side", (-1.74, -3.2 + k * 2.1, 0.0), (0.2, 0.45, 3.0), steel, 0.04)
    ubox(objs, "Pedestal service door", (0.0, -2.2, -1.78), (1.25, 2.6, 0.12), steel, 0.06)
    for k in range(6):
        urod(objs, "Radar ladder rung", (-0.55, -1.8 + k * 0.6, 1.82), (0.55, -1.8 + k * 0.6, 1.82), 0.055, steel, verts=5)
    # swivel turret + dish assembly above pedestal top y 4.8
    ucyl(objs, "Radar turret ring", (0.0, 5.15, 0.0), 1.65, 0.7, steel, axis='Y', verts=12, do_smooth=False)
    ubox(objs, "Radar yoke", (0.0, 5.9, 0.0), (1.2, 1.1, 2.3), steel, 0.12)
    # parabolic dish rotated toward approach (-Z), built from truncated cone + back ribs + receiver feed
    ucyl(objs, "Radar dish reflector", (0.0, 7.2, -0.8), 3.2, 1.4, conc, axis='Z', verts=16, radius2=0.95, do_smooth=True)
    # rotate? cylinder axis Z is Unity Z; dish faces -Z/front; shift tilt by rod struts + feed
    urod(objs, "Radar feed arm", (0.0, 7.2, -1.4), (0.0, 7.2, -3.3), 0.14, steel, verts=7)
    ucyl(objs, "Radar feed receiver", (0.0, 7.2, -3.35), 0.38, 0.45, steel, axis='Z', verts=8, do_smooth=False)
    for k in range(4):
        a = TAU * k / 4 + 0.4
        urod(objs, "Dish support strut", (math.cos(a) * 1.6, 5.4 + math.sin(a) * 0.7, math.sin(a) * 1.6),
             (0.0, 7.2, -1.2), 0.09, steel, verts=5)
    # back bracing + ice rime + cool cyan beacon
    urod(objs, "Dish back brace", (-2.4, 6.9, 0.6), (2.4, 6.9, 0.6), 0.12, steel, verts=5)
    ucyl(objs, "Radar beacon lamp", (0.0, 8.95, 0.0), 0.36, 0.5, emit, axis='Y', verts=8, do_smooth=False)
    urod(objs, "Radar antenna whip", (0.0, 5.1, 1.2), (0.0, 10.8, 1.2), 0.06, steel, verts=5, radius2=0.025)
    ubox(objs, "Dish snow rim", (0.0, 6.6, 0.35), (3.6, 0.45, 0.7), conc, 0.16)
    ubox(objs, "Pedestal side conduit", (1.55, 1.4, -1.0), (0.38, 4.6, 0.5), steel, 0.08)


def build_lookout_tower(objs, M):
    armor, steel, ice, warm = M["Arctic_Armor"], M["Arctic_Steel"], M["Arctic_Ice"], M["Arctic_Emit_Warm"]
    # local origin = legacy Lookout cabin collider center (cabin 5.2 x 2.5 x 5.2 around origin); legs extend down to -27
    # cabin body inset slightly, frame + roof cladding reach exact collider edges
    ubox(objs, "Lookout cabin core", (0.0, 0.0, 0.0), (4.95, 2.3, 4.9), armor, 0.16)
    # snow roof + armor cornice (larger than cabin, still covers collider top)
    ubox(objs, "Lookout roof slab", (0.0, 1.28, 0.0), (5.95, 0.34, 5.95), armor, 0.12)
    ubox(objs, "Lookout snow roof", (0.0, 1.58, -0.25), (5.5, 0.34, 5.2), ice, 0.20, rot_u=(0, 0, 1.2))
    ubox(objs, "Lookout roof rim", (0.0, 1.45, -2.98), (6.0, 0.38, 0.22), armor, 0.04)
    # front window band (faces approach -Z), side windows, door
    ubox(objs, "Lookout front window frame", (0.0, 0.28, -2.55), (4.65, 1.4, 0.24), steel, 0.06)
    ubox(objs, "Lookout front warm glass", (0.0, 0.28, -2.66), (4.1, 1.05, 0.12), warm, 0.03)
    for xx in (-1.35, 0.0, 1.35):
        ubox(objs, "Lookout window mullion", (xx, 0.28, -2.72), (0.14, 1.1, 0.08), armor, 0.0)
    for side in (-1, 1):
        ubox(objs, "Lookout side window", (side * 2.54, 0.32, 0.25), (0.16, 1.15, 2.35), steel, 0.05)
        ubox(objs, "Lookout side warm pane", (side * 2.62, 0.32, 0.25), (0.08, 0.85, 1.85), warm, 0.02)
        ubox(objs, "Lookout side armor panel", (side * 2.55, -0.35, -1.9), (0.22, 1.5, 0.9), armor, 0.04)
    ubox(objs, "Lookout cabin door", (0.0, -0.2, 2.52), (1.15, 1.95, 0.16), steel, 0.05)
    # cabin floor platform + railings
    ubox(objs, "Lookout deck platform", (0.0, -1.25, 0.0), (6.4, 0.35, 6.4), steel, 0.10)
    for side in (-1, 1):
        for k in range(5):
            xx = -3.0 + k * 1.5
            urod(objs, "Lookout rail post", (xx, -1.08, side * 3.1), (xx, -0.2, side * 3.1), 0.065, armor, verts=5)
        urod(objs, "Lookout rail top", (-3.05, -0.18, side * 3.1), (3.05, -0.18, side * 3.1), 0.08, armor, verts=5)
        urod(objs, "Lookout rail mid", (-3.05, -0.65, side * 3.1), (3.05, -0.65, side * 3.1), 0.06, armor, verts=5)
    # lattice steel legs + cross braces down to ground (height ~27 m below cabin center)
    leg_top, leg_bot = -1.25, -27.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            p_top = (sx * 2.35, leg_top, sz * 2.35)
            p_bot = (sx * 3.1, leg_bot, sz * 3.1)
            urod(objs, "Lookout tower leg", p_top, p_bot, 0.22, steel, verts=8)
            for k in range(5):
                t = 0.08 + k * 0.2
                p = Vector(p_top).lerp(Vector(p_bot), t)
                ubox(objs, "Leg gusset plate", tuple(p), (0.62, 0.5, 0.62), armor, 0.06)
            ubox(objs, "Tower footing", (sx * 3.1, leg_bot + 0.4, sz * 3.1), (1.3, 0.9, 1.3), ice, 0.18)
    # horizontal ring beams and X braces between legs at 4 levels
    for lv in range(5):
        y = leg_top - 2.4 - lv * 5.1
        t = (leg_top - y) / (leg_top - leg_bot)
        half = 2.35 + (3.1 - 2.35) * t
        for sgn in (-1, 1):
            urod(objs, "Tower ring beam", (-half, y, sgn * half), (half, y, sgn * half), 0.13, steel, verts=6)
            urod(objs, "Tower ring beam", (sgn * half, y, -half), (sgn * half, y, half), 0.13, steel, verts=6)
        if lv < 4:
            y2 = y - 5.1
            t2 = (leg_top - y2) / (leg_top - leg_bot)
            half2 = 2.35 + (3.1 - 2.35) * t2
            for sgn in (-1, 1):
                urod(objs, "Tower X brace", (-half, y, sgn * half), (half2, y2, sgn * half2), 0.085, steel, verts=5)
                urod(objs, "Tower X brace", (half, y, sgn * half), (-half2, y2, sgn * half2), 0.085, steel, verts=5)
                urod(objs, "Tower X brace side", (sgn * half, y, -half), (sgn * half2, y2, half2), 0.085, steel, verts=5)
                urod(objs, "Tower X brace side", (sgn * half, y, half), (sgn * half2, y2, -half2), 0.085, steel, verts=5)
    # ladder up the tower front
    for sx in (-0.45, 0.45):
        urod(objs, "Tower ladder rail", (sx, leg_bot + 1.0, -2.5), (sx, leg_top - 0.2, -3.05), 0.07, steel, verts=5)
    for k in range(20):
        t = (k + 0.5) / 20.0
        y = (leg_bot + 1.0) + (leg_top - leg_top - 0.2 - (leg_bot + 1.0)) * 0 + (leg_top - 0.2 - (leg_bot + 1.0)) * t
        z = -2.5 + (-3.05 + 2.5) * t
        urod(objs, "Tower ladder rung", (-0.45, y, z), (0.45, y, z), 0.045, steel, verts=5)
    # searchlight + antenna mast on roof within compact bounds (don't blow budget)
    ucyl(objs, "Lookout searchlight", (1.9, 1.95, -1.7), 0.42, 0.8, warm, axis='Z', verts=8, do_smooth=False)
    ubox(objs, "Searchlight bracket", (1.9, 1.78, -1.7), (0.65, 0.42, 0.75), armor, 0.06)
    urod(objs, "Lookout antenna", (-2.2, 1.7, 1.9), (-2.2, 4.6, 1.9), 0.075, steel, verts=5, radius2=0.025)
    ubox(objs, "Lookout antenna arm", (-2.2, 3.9, 1.9), (1.2, 0.12, 0.12), steel, 0.02)
    ucyl(objs, "Lookout roof beacon", (-2.2, 4.72, 1.9), 0.2, 0.3, warm, axis='Y', verts=6, do_smooth=False)


def build_base_props(objs, M, stage_key="arctic"):
    """Shared prop cluster geometry themed per stage; local origin at ground (y=0)."""
    if stage_key == "arctic":
        a, b, c = M["Arctic_Armor"], M["Arctic_Steel"], M["Arctic_Ice"]
        e = M["Arctic_Emit_Warm"]
    elif stage_key == "volcanic":
        a, b, c = M["Volcanic_Concrete"], M["Volcanic_Steel"], M["Volcanic_Copper"]
        e = M["Volcanic_Emit_Ember"]
    else:
        a, b, c = M["Megapolis_ContainerOrange"], M["Megapolis_DeckSteel"], M["Megapolis_Concrete"]
        e = M["Megapolis_Emit_Warm"]
    rnd = random.Random(909 + sum(ord(ch) for ch in stage_key))
    # fuel/water tanks on cradles
    for k, (xx, zz) in enumerate([(-6.2, 2.8), (-2.4, 3.6)]):
        ucyl(objs, "Storage tank", (xx, 2.0, zz), 1.45, 4.6, c if k == 0 else a, axis='Y', verts=10, radius2=1.45, bevel=0.0, do_smooth=False)
        ubox(objs, "Tank cradle", (xx, 0.25, zz), (3.4, 0.6, 2.2), b, 0.10)
        ubox(objs, "Tank band", (xx, 2.2, zz), (3.05, 0.45, 3.05), b, 0.10)
        ucyl(objs, "Tank dome", (xx, 4.4, zz), 1.25, 0.65, a, axis='Y', verts=10, radius2=0.55, do_smooth=False)
    # generator / power unit with vents + glowing status panel
    ubox(objs, "Generator housing", (2.4, 1.35, 2.9), (3.6, 2.7, 2.6), a, 0.18)
    ubox(objs, "Generator frame", (2.4, 0.2, 2.9), (4.0, 0.4, 3.0), b, 0.08)
    for k in range(4):
        ubox(objs, "Generator louver", (1.1 + k * 0.58, 2.1, 4.24), (0.42, 0.16, 0.12), b, 0.0)
    ubox(objs, "Generator status glow", (3.5, 1.95, 4.25), (0.6, 0.42, 0.1), e, 0.03)
    ucyl(objs, "Generator exhaust", (3.6, 3.2, 2.5), 0.26, 1.2, b, axis='Y', verts=7, do_smooth=False)
    # cargo crates / drums / cable reels
    crates = [(6.8, 1.0, 2.6, 2.6, 1.9, 2.4, 0.1), (6.2, 0.65, 0.2, 1.9, 1.3, 1.8, -0.2),
              (7.6, 1.55, 1.8, 1.5, 1.3, 1.4, 0.35)]
    for i, (xx, yy, zz, sx, sy, sz, yaw) in enumerate(crates):
        ubox(objs, "Equipment crate", (xx, yy, zz), (sx, sy, sz), c if i == 0 else (a if i == 1 else b), 0.14, rot_u=(0, yaw * 40, 0))
        ubox(objs, "Crate strap", (xx, yy, zz), (sx + 0.08, sy + 0.06, 0.28), b, 0.03, rot_u=(0, yaw * 40, 0))
    for k in range(3):
        ucyl(objs, "Fuel drum", (-7.4 + k * 0.95, 0.75, -2.4 - (k % 2) * 0.5), 0.42, 1.5, c if k % 2 == 0 else a, axis='Y', verts=9, do_smooth=False)
    ucyl(objs, "Cable reel", (1.2, 1.05, -2.9), 1.05, 0.85, c, axis='X', verts=12, do_smooth=False)
    ubox(objs, "Cable reel stand", (1.2, 0.35, -2.9), (1.2, 0.7, 1.5), b, 0.08)
    urod(objs, "Cable run", (1.6, 0.35, -2.9), (4.2, 0.25, 1.2), 0.075, b, verts=5)
    # floodlight mast + beacon (bounded < 5.2 m)
    urod(objs, "Floodlight mast", (-8.2, 0.0, -3.6), (-8.2, 4.7, -3.6), 0.12, b, verts=6, radius2=0.07)
    ubox(objs, "Floodlight head", (-8.2, 4.72, -3.6), (1.1, 0.5, 1.0), a, 0.08)
    ubox(objs, "Floodlight lens", (-8.2, 4.72, -4.12), (0.85, 0.32, 0.12), e, 0.03)
    # hazard barrier rails and ice/snow drift
    for k in range(4):
        ubox(objs, "Barrier block", (-5.4 + k * 3.1, 0.55, -4.2), (2.0, 1.1, 0.9), c if k % 2 == 0 else a, 0.16)
        ubox(objs, "Barrier stripe", (-5.4 + k * 3.1, 0.56, -4.66), (1.2, 0.35, 0.08), e, 0.02)
    ubox(objs, "Snow drift", (-8.0, 0.45, 1.2), (4.6, 0.9, 3.8), c if stage_key != "volcanic" else a, 0.45, rot_u=(0, 0, 8))
    ubox(objs, "Ground duckboard", (0.0, 0.12, 0.0), (10.5, 0.22, 2.4), b, 0.06)


BUILDERS = {
    "arctic": {
        "IceNeedle_A": lambda o, M: build_ice_needle(o, M, 0),
        "IceNeedle_B": lambda o, M: build_ice_needle(o, M, 1),
        "IceNeedle_C": lambda o, M: build_ice_needle(o, M, 2),
        "IcebergSlalom_A": lambda o, M: build_iceberg_slalom(o, M, 0),
        "IcebergSlalom_B": lambda o, M: build_iceberg_slalom(o, M, 1),
        "IcebergSlalom_C": lambda o, M: build_iceberg_slalom(o, M, 2),
        "CalvingArch": lambda o, M: build_calving_arch(o, M),
        "FrozenTrawler": lambda o, M: build_frozen_trawler(o, M),
        "TwinBerg_A": lambda o, M: build_twin_berg(o, M, 0),
        "TwinBerg_B": lambda o, M: build_twin_berg(o, M, 1),
        "GuideBuoy": lambda o, M: build_guide_buoy(o, M),
        "ChannelBeacon": lambda o, M: build_channel_beacon(o, M),
        "IceCliff_A": lambda o, M: build_ice_cliff(o, M, 0),
        "IceCliff_B": lambda o, M: build_ice_cliff(o, M, 1),
        "LaunchOperations": lambda o, M: build_launch_operations(o, M),
        "RadarArray": lambda o, M: build_radar_array(o, M),
        "LookoutTower": lambda o, M: build_lookout_tower(o, M),
        "BaseProps": lambda o, M: build_base_props(o, M, "arctic"),
    }
}
