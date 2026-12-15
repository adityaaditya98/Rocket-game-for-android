"""Builds Blender-authored Desert Outpost environment hardware: rocks, arches, wrecks, launch site, radar, towers."""
import bpy
import math
import os
import sys
import random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from hardware_lib import *  # noqa

ROOT = r"D:\Android development\rocket-game-for-android"
MODELS = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert", "Models", "World")
SRC = r"D:\RocketHardware\source\Desert"


def make_materials():
    return {
        'Rock_Sandstone': material('Rock_Sandstone', (0.58, 0.38, 0.24), 0.0, 0.82),
        'Rock_Dark': material('Rock_Dark', (0.33, 0.21, 0.15), 0.0, 0.86),
        'Rock_Light': material('Rock_Light', (0.72, 0.52, 0.36), 0.0, 0.80),
        'Wood_Wreck': material('Wood_Wreck', (0.27, 0.18, 0.11), 0.0, 0.78),
        'Wood_Dark': material('Wood_Dark', (0.12, 0.09, 0.065), 0.0, 0.84),
        'Canvas': material('Canvas', (0.55, 0.50, 0.40), 0.0, 0.88),
        'Metal_Rust': material('Metal_Rust', (0.26, 0.13, 0.075), 0.45, 0.65),
        'Metal_Dark': material('Metal_Dark', (0.055, 0.062, 0.070), 0.86, 0.30),
        'Metal_Steel': material('Metal_Steel', (0.33, 0.35, 0.37), 0.92, 0.24),
        'Concrete_Base': material('Concrete_Base', (0.48, 0.46, 0.42), 0.0, 0.78),
        'Concrete_Dark': material('Concrete_Dark', (0.27, 0.26, 0.24), 0.0, 0.82),
        'Launcher_Sand': material('Launcher_Sand', (0.50, 0.40, 0.24), 0.28, 0.58),
        'Launcher_Olive': material('Launcher_Olive', (0.16, 0.19, 0.10), 0.30, 0.55),
        'Launcher_Dark': material('Launcher_Dark', (0.09, 0.10, 0.09), 0.55, 0.48),
        'Hull_Orange': material('Hull_Orange', (0.55, 0.16, 0.045), 0.30, 0.40),
        'Hull_Ivory': material('Hull_Ivory', (0.80, 0.78, 0.71), 0.35, 0.36),
        'Glass_Dark': material('Glass_Dark', (0.02, 0.035, 0.045), 0.45, 0.10),
        'Emit_Amber': material('Emit_Amber', (0.9, 0.45, 0.08), 0.0, 0.4, (1.0, 0.55, 0.12), 5.0),
        'Emit_White': material('Emit_White', (0.9, 0.9, 0.85), 0.0, 0.4, (1.0, 0.95, 0.85), 4.0),
        'Emit_Red': material('Emit_Red', (0.9, 0.1, 0.05), 0.0, 0.4, (1.0, 0.12, 0.05), 4.0),
    }


def rock_stack(name, height, radius, seed, M, lean=(0.0, 0.0), top_taper=0.42, sides=14):
    rnd = random.Random(seed)
    levels = 11
    rings = []
    for i in range(levels):
        t = i / (levels - 1)
        # stepped erosion profile with bulges and overhang ledges
        bulge = 1.0 + 0.16 * math.sin(t * math.pi * 2.2 + rnd.uniform(-0.4, 0.4)) + rnd.uniform(-0.10, 0.10)
        if i in (3, 4, 7):
            bulge += 0.13
        if i in (2, 6):
            bulge -= 0.10
        taper = 1.0 - (1.0 - top_taper) * t * t
        r = radius * max(0.22, taper) * bulge
        z = height * t
        cx = lean[0] * t * height + rnd.uniform(-0.4, 0.4)
        cy = lean[1] * t * height + rnd.uniform(-0.4, 0.4)
        rings.append((z, cx, cy, r * rnd.uniform(0.9, 1.1), r * rnd.uniform(0.86, 1.08)))
    # topped spire
    rings.append((height * 1.06, lean[0] * height, lean[1] * height, radius * 0.16, radius * 0.14))
    body = loft_rock(name, rings, M['Rock_Sandstone'], sides=sides, seed=seed, noise=0.11)
    parts = [body]
    # mid ledges / broken slabs
    for k in range(3):
        a = rnd.uniform(0, TAU)
        rr = radius * rnd.uniform(0.65, 0.95)
        zz = height * rnd.uniform(0.2, 0.62)
        parts.append(ico("Rock slab", (math.cos(a) * rr, math.sin(a) * rr, zz),
                         (radius * rnd.uniform(0.35, 0.55), radius * rnd.uniform(0.25, 0.45), rnd.uniform(1.2, 3.0)),
                         M['Rock_Dark'] if k == 1 else M['Rock_Sandstone'], seed=seed * 7 + k, subdiv=1, jitter=0.28))
    # base rubble
    for k in range(5):
        a = TAU * k / 5 + rnd.uniform(-0.3, 0.3)
        rr = radius * rnd.uniform(0.75, 1.15)
        s = radius * rnd.uniform(0.25, 0.42)
        parts.append(ico("Rubble", (math.cos(a) * rr, math.sin(a) * rr, s * 0.36),
                         (s, s * rnd.uniform(0.65, 1.0), s * rnd.uniform(0.4, 0.68)),
                         M['Rock_Dark'] if k % 2 == 0 else M['Rock_Sandstone'], seed=seed * 3 + k, subdiv=1, jitter=0.26))
    root = join(parts, name)
    return root


def build_rock(name, height, radius, seed, lean=(0, 0), taper=0.42, sides=14, subdir="Rocks"):
    reset_scene(); M = make_materials()
    root = rock_stack(name, height, radius, seed, M, lean=lean, top_taper=taper, sides=sides)
    root.data.name = name + "_Mesh"
    path = os.path.join(MODELS, subdir, name + ".fbx")
    export_fbx([root], path, os.path.join(SRC, name + ".blend"))
    print("EXPORTED", path)


def arch_tube(name, half_span, spring_z, rise, tube_rx, tube_rz, mat, M, segs=16, ring_sides=10, seed=5):
    rnd = random.Random(seed)
    verts = []
    for s in range(segs + 1):
        th = math.pi * s / segs
        cx = -half_span * math.cos(th)
        cz = spring_z + rise * math.sin(th)
        # tangent in XZ plane
        tx = half_span * math.sin(th)
        tz = rise * math.cos(th)
        tl = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / tl, tx / tl  # normal in XZ
        for i in range(ring_sides):
            a = TAU * i / ring_sides
            k = 1.0 + rnd.uniform(-0.08, 0.08)
            # ellipse: one axis in XZ normal, other along Y
            off_n = math.cos(a) * tube_rz * k
            off_y = math.sin(a) * tube_rx * k
            verts.append((cx + nx * off_n, off_y, cz + nz * off_n))
    faces = []
    for s in range(segs):
        for i in range(ring_sides):
            a = s * ring_sides + i; b = s * ring_sides + (i + 1) % ring_sides
            c = (s + 1) * ring_sides + (i + 1) % ring_sides; d = (s + 1) * ring_sides + i
            faces.append((a, b, c, d))
    faces.append(tuple(reversed(range(ring_sides))))
    faces.append(tuple(segs * ring_sides + i for i in range(ring_sides)))
    obj = mesh_object(name, verts, faces, mat, do_smooth=True)
    # add small rock bosses along the arc
    parts = [obj]
    for k in range(5):
        a = rnd.uniform(0.25, 2.9)
        x = -half_span * math.cos(a); z = spring_z + rise * math.sin(a)
        parts.append(ico("Arch boss", (x, rnd.uniform(-tube_rx * 0.5, tube_rx * 0.5), z + rnd.uniform(-1, 1.2)),
                         (rnd.uniform(2.2, 3.8), rnd.uniform(2.4, 4.0), rnd.uniform(1.8, 3.0)),
                         M['Rock_Dark'], seed=seed * 5 + k, subdiv=1, jitter=0.25))
    return parts


def build_arch(name, half_span, spring_z, rise, tube_rx, tube_rz, pier_radius, pier_height, subdir="Rocks", seed=11, pier_offset=0.35):
    reset_scene(); M = make_materials()
    parts = []
    for sgn in (-1, 1):
        # Piers rise into the arch springing and carry a broad rock corbel so there is no visible gap under the span.
        pier = rock_stack("Arch pier", spring_z + 2.0, pier_radius, seed + (3 if sgn > 0 else 0), M,
                          lean=(-sgn * 0.012, 0), top_taper=0.88, sides=14)
        # widen the pier along Blender Y (Unity Z) to match the 13 m deep gate-pier collider
        pier.scale = (1.0, (tube_rx * 1.85) / (pier_radius * 2.0), 1.0)
        pier.location = (sgn * (half_span + pier_offset), 0, 0)
        parts.append(pier)
        parts.append(ico("Arch springing corbel", (sgn * (half_span + pier_offset * 0.5), 0, spring_z + 0.8),
                         (pier_radius * 0.96, tube_rx * 1.04, tube_rz * 1.22), M['Rock_Sandstone'],
                         seed=seed + 40 + (sgn + 1), subdiv=1, jitter=0.10))
        # footing boulders
        for k in range(3):
            a = TAU * k / 3 + 0.5
            parts.append(ico("Arch footing", (sgn * (half_span + pier_offset) + math.cos(a) * pier_radius * 0.8, math.sin(a) * tube_rx * 0.72, 2.0),
                             (pier_radius * 0.34, tube_rx * 0.36, 3.4), M['Rock_Dark'] if k == 0 else M['Rock_Sandstone'], seed=seed + 20 + k, subdiv=1, jitter=0.22))
    parts += arch_tube("Arch span", half_span, spring_z, rise, tube_rx, tube_rz, M['Rock_Sandstone'], M, seed=seed + 9)
    root = join(parts, name)
    root.data.name = name + "_Mesh"
    path = os.path.join(MODELS, subdir, name + ".fbx")
    export_fbx([root], path, os.path.join(SRC, name + ".blend"))
    print("EXPORTED", path)


def build_cliff(name, width, depth, height, seed, subdir="Rocks"):
    reset_scene(); M = make_materials()
    rnd = random.Random(seed)
    rings = []
    levels = 9
    for i in range(levels):
        t = i / (levels - 1)
        taper = 1.0 - 0.45 * t * t
        rings.append((height * t, rnd.uniform(-width * 0.12, width * 0.12) * t, rnd.uniform(-depth * 0.10, depth * 0.10) * t,
                      width * 0.50 * taper * rnd.uniform(0.86, 1.12), depth * 0.50 * taper * rnd.uniform(0.86, 1.12)))
    rings.append((height * 1.07, rnd.uniform(-2, 2), rnd.uniform(-2, 2), width * 0.08, depth * 0.08))
    body = loft_rock(name, rings, M['Rock_Sandstone'], sides=16, seed=seed, noise=0.14)
    parts = [body]
    for k in range(6):
        a = rnd.uniform(0, TAU)
        rr = rnd.uniform(0.32, 0.55) * width
        parts.append(ico("Cliff outcrop", (math.cos(a) * rr, math.sin(a) * rr * 0.6, height * rnd.uniform(0.12, 0.52)),
                         (width * rnd.uniform(0.18, 0.28), depth * rnd.uniform(0.16, 0.26), height * rnd.uniform(0.18, 0.34)),
                         M['Rock_Dark'] if k % 2 else M['Rock_Sandstone'], seed=seed * 5 + k, subdiv=1, jitter=0.24))
    for k in range(4):
        a = rnd.uniform(0, TAU)
        rr = rnd.uniform(0.5, 0.72) * width
        parts.append(ico("Cliff talus", (math.cos(a) * rr, math.sin(a) * rr * 0.75, 2.2),
                         (width * rnd.uniform(0.08, 0.14), depth * rnd.uniform(0.08, 0.14), 3.6),
                         M['Rock_Dark'] if k % 2 else M['Rock_Sandstone'], seed=seed * 9 + k, subdiv=1, jitter=0.24))
    root = join(parts, name)
    root.data.name = name + "_Mesh"
    path = os.path.join(MODELS, subdir, name + ".fbx")
    export_fbx([root], path, os.path.join(SRC, name + ".blend"))
    print("EXPORTED", path)


def build_wreck(name, mast=False, variant=0, subdir="Wrecks"):
    """Broken trawler hull sized to the existing legacy Shipwreck colliders (approx 14 m beam x 50 m length,
    hull z -6.8..14.6, mast variant reaching z ~31)."""
    reset_scene(); M = make_materials()
    rnd = random.Random(51 + variant * 17)
    objs = []

    # Hull stations along Blender Y (Unity -Z bows toward the approaching rocket): y, half-beam, gunwale z, keel z.
    stations = [
        (-24.0, 4.1, 3.0, -4.1),
        (-21.0, 5.2, 3.2, -5.2),
        (-16.0, 5.95, 3.55, -5.9),
        (-10.0, 6.3, 3.85, -6.1),
        (-4.0, 6.4, 4.0, -6.15),
        (2.0, 6.2, 4.2, -6.05),
        (8.0, 5.85, 4.55, -5.75),
        (14.0, 5.05, 5.15, -4.95),
        (19.0, 3.95, 5.85, -3.6),
        (22.5, 2.55, 6.45, -2.0),
        (24.8, 0.5, 7.0, 0.25),
    ]
    ring_n = 11

    def section(b, dz, kz):
        h = dz - kz
        return [
            (-b, dz),
            (-b * 0.985, dz - h * 0.26),
            (-b * 0.90, dz - h * 0.58),
            (-b * 0.66, kz + h * 0.17),
            (-b * 0.28, kz + 0.12),
            (0.0, kz),
            (b * 0.28, kz + 0.12),
            (b * 0.66, kz + h * 0.17),
            (b * 0.90, dz - h * 0.58),
            (b * 0.985, dz - h * 0.26),
            (b, dz),
        ]

    # Hull shell with broken openings exposing frames.
    verts = []
    for (y, b, dz, kz) in stations:
        verts.extend([(x, y, z) for (x, z) in section(b, dz, kz)])
    shell_faces = []
    for s_idx in range(len(stations) - 1):
        for i in range(ring_n - 1):
            hole = False
            if 1 < s_idx < len(stations) - 2 and i in (1, 2, 3, 7, 8, 9) and rnd.random() < 0.28:
                hole = True
            if 2 < s_idx < len(stations) - 3 and i in (4, 5, 6) and rnd.random() < 0.42:
                hole = True
            if hole:
                continue
            a = s_idx * ring_n + i; b = (s_idx + 1) * ring_n + i
            c = (s_idx + 1) * ring_n + i + 1; d = s_idx * ring_n + i + 1
            shell_faces.append((a, b, c, d))
    hull = mesh_object("Hull shell", verts, shell_faces, M['Wood_Wreck'], do_smooth=False)
    hull.data.materials.append(M['Wood_Dark'])
    for idx, poly in enumerate(hull.data.polygons):
        if idx % 7 == 0:
            poly.material_index = 1
    objs.append(hull)

    # Gunwale rails (with storm damage gaps), frames/ribs, deck beams.
    for sgn in (-1, 1):
        for s_idx in range(len(stations) - 1):
            y0, b0, dz0, _ = stations[s_idx]
            y1, b1, dz1, _ = stations[s_idx + 1]
            if 0 < s_idx < len(stations) - 2 and rnd.random() < 0.22:
                continue
            objs.append(rod_between("Gunwale rail", (sgn * b0, y0, dz0 + 0.04),
                                    (sgn * b1, y1, dz1 + 0.04), 0.17, M['Wood_Dark'], verts=6))
    for idx, (y, b, dz, kz) in enumerate(stations):
        if idx in (0, len(stations) - 1):
            continue
        sec = section(b, dz, kz)
        for sgn in (-1, 1):
            half = [5, 4, 3, 2, 1, 0] if sgn < 0 else [5, 6, 7, 8, 9, 10]
            for k in range(len(half) - 1):
                p0 = sec[half[k]]; p1 = sec[half[k + 1]]
                objs.append(rod_between("Hull frame", (p0[0], y, p0[1]), (p1[0], y, p1[1]),
                                        0.15, M['Wood_Dark'], verts=6))
        objs.append(rod_between("Deck beam", (-b * 0.93, y, dz - 0.16),
                                (b * 0.93, y, dz - 0.16), 0.15, M['Wood_Dark'], verts=6))

    # Keel and raked bow stem.
    objs.append(rod_between("Keel", (0, -23.8, -4.1), (0, 22.0, -2.0), 0.38, M['Wood_Dark'], verts=10))
    objs.append(rod_between("Bow stem", (0, 24.75, 0.3), (0, 24.55, 7.0), 0.30, M['Wood_Dark'], verts=8, radius2=0.16))

    # Partial deck planking and exposed joists.
    for s_idx in range(len(stations) - 1):
        y0, b0, dz0, _ = stations[s_idx]
        y1, b1, dz1, _ = stations[s_idx + 1]
        if rnd.random() < 0.34 or y0 > 19.0:
            continue
        yc = (y0 + y1) * 0.5
        bm = max(b0, b1) * 0.86
        ln = (y1 - y0) * 0.86
        zc = (dz0 + dz1) * 0.5 - 0.03
        objs.append(box("Deck plank", (0, yc, zc), (bm * 2.0, ln, 0.16), M['Wood_Wreck'], 0.03,
                        rot=(0, 0, rnd.uniform(-0.015, 0.015))))
    for k in range(11):
        yy = -21.5 + k * 4.25 + rnd.uniform(-0.5, 0.5)
        if 2 < k < 9 and rnd.random() < 0.42:
            continue
        z_here = 4.2
        b_here = 5.2
        for s_idx in range(len(stations) - 1):
            if stations[s_idx][0] <= yy <= stations[s_idx + 1][0]:
                t = (yy - stations[s_idx][0]) / (stations[s_idx + 1][0] - stations[s_idx][0])
                b_here = stations[s_idx][1] * (1 - t) + stations[s_idx + 1][1] * t
                z_here = stations[s_idx][2] * (1 - t) + stations[s_idx + 1][2] * t
                break
        objs.append(box("Exposed beam", (rnd.uniform(-0.35, 0.35), yy, z_here),
                        (b_here * 1.45, 0.24, 0.24), M['Wood_Dark'], 0.035))

    # Broken wheelhouse / bridge superstructure near Blender +Y 7 (Unity local z -7, matching legacy cabin collider).
    cab_y = 7.0
    deck_z = 4.35
    objs.append(box("Wheelhouse lower", (0, cab_y, deck_z + 1.65), (9.9, 5.6, 3.3), M['Wood_Wreck'], 0.14))
    objs.append(box("Wheelhouse upper", (0, cab_y - 0.25, deck_z + 4.75), (8.4, 4.5, 2.9), M['Wood_Wreck'], 0.14))
    objs.append(box("Wheelhouse roof", (0, cab_y - 0.25, deck_z + 6.38), (9.7, 5.3, 0.30), M['Wood_Dark'], 0.09))
    for sgn in (-1, 1):
        objs.append(box("Cabin side window", (sgn * 4.96, cab_y, deck_z + 1.85), (0.08, 1.5, 0.85), M['Glass_Dark'], 0.02))
        for k in range(3):
            objs.append(box("Bridge side window", (sgn * 4.22, cab_y - 1.5 + k * 1.25, deck_z + 5.15),
                            (0.07, 0.88, 0.95), M['Glass_Dark'], 0.02))
        objs.append(box("Bridge wing", (sgn * 4.85, cab_y - 1.65, deck_z + 5.0), (1.35, 1.3, 0.18), M['Wood_Dark'], 0.03))
    for k in range(4):
        objs.append(box("Bridge front window", (-2.55 + k * 1.7, cab_y + 2.0, deck_z + 5.15),
                        (1.25, 0.07, 0.95), M['Glass_Dark'], 0.02))
    objs.append(box("Cabin door", (-1.2, cab_y + 2.82, deck_z + 1.45), (1.0, 0.08, 2.35), M['Wood_Dark'], 0.03))
    for sgn in (-1, 1):
        objs.append(rod_between("Cabin handrail", (sgn * 4.3, cab_y - 2.75, deck_z + 2.2),
                                (sgn * 4.3, cab_y + 2.75, deck_z + 2.2), 0.05, M['Metal_Rust'], verts=6))

    if variant != 1:
        objs.append(rod_between("Funnel", (1.4, 2.6, 4.2), (1.7, 1.9, 14.35), 0.72, M['Metal_Rust'], verts=12, radius2=0.62))
        objs.append(cylinder("Funnel cap", (1.7, 1.9, 14.42), 0.78, 0.24, M['Metal_Dark'], verts=12))
    else:
        objs.append(rod_between("Broken mast stump", (-0.6, 0.5, 4.2), (-0.9, 0.2, 11.2), 0.26, M['Wood_Dark'], verts=8))

    objs.append(cylinder("Winch drum", (0, -6.5, 4.45), 0.42, 1.7, M['Metal_Rust'], axis='X', verts=10))
    for sx in (-0.95, 0.95):
        objs.append(box("Winch frame", (sx, -6.5, 4.6), (0.18, 1.1, 0.75), M['Metal_Dark'], 0.03))
    for sx in (-3.8, 3.8):
        objs.append(cylinder("Deck bollard", (sx, 12.5, 5.35), 0.20, 0.55, M['Metal_Rust'], verts=8))
    for sx in (-2.5, 2.5):
        objs.append(box("Cargo hatch", (sx, -13.0, 4.35), (2.3, 2.6, 0.22), M['Wood_Dark'], 0.05))
    objs.append(cylinder("Vent cowl", (3.1, -1.5, 5.0), 0.34, 1.1, M['Metal_Rust'], verts=10))
    objs.append(cylinder("Vent cowl", (-3.1, -1.5, 5.0), 0.34, 1.1, M['Metal_Rust'], verts=10))
    for k in range(5):
        t = k / 4.0
        objs.append(rod_between("Anchor chain", (1.2, 21.5 + t * 2.2, 6.0 - t * 2.4),
                                (1.2, 21.9 + t * 2.2, 5.75 - t * 2.4), 0.09, M['Metal_Dark'], verts=6))
    for k in range(5):
        a = rnd.uniform(0, TAU); rr = rnd.uniform(1.2, 4.6)
        yy = rnd.uniform(-19, 16)
        objs.append(box("Deck debris", (math.cos(a) * rr * 0.8, yy, 4.42 + rnd.uniform(0.0, 0.25)),
                        (rnd.uniform(1.0, 2.2), rnd.uniform(0.7, 1.6), 0.16), M['Wood_Wreck'], 0.03,
                        rot=(rnd.uniform(-0.12, 0.12), rnd.uniform(-0.1, 0.1), rnd.uniform(0, 3))))
    objs.append(box("Torn tarp", (-2.2, -9.5, 4.55), (2.8, 3.4, 0.07), M['Canvas'], 0.02,
                    rot=(0.08, -0.05, 0.35)))

    if mast:
        # Blender X maps to -Unity X on FBX import, so the mast base and sail are authored on Blender +X / -X
        # respectively to lean toward Unity +X and sit on the +X side exactly like the legacy mast/sail colliders.
        mast_y = 0.4
        base = (2.96, mast_y, 4.2)
        top = (-1.55, mast_y - 0.45, 31.02)

        def mast_at(z):
            t = (z - base[2]) / (top[2] - base[2])
            return (base[0] + (top[0] - base[0]) * t, base[1] + (top[1] - base[1]) * t, z)

        objs.append(rod_between("Tall mast", base, top, 0.58, M['Wood_Dark'], verts=10, radius2=0.30))
        yard_lo = mast_at(27.05)
        objs.append(rod_between("Yardarm", (-5.75, 0.35, 27.12), (4.35, 0.05, 26.38), 0.15, M['Wood_Dark'], verts=8))
        stay_top = mast_at(24.5)
        objs.append(rod_between("Mast stay bow", (stay_top[0], stay_top[1], stay_top[2]), (0.0, 20.0, 6.2),
                                0.055, M['Wood_Dark'], verts=6))
        objs.append(rod_between("Mast stay port", (stay_top[0], stay_top[1], stay_top[2]), (5.9, -2.0, 4.2),
                                0.055, M['Wood_Dark'], verts=6))
        objs.append(rod_between("Mast stay stbd", (stay_top[0], stay_top[1], stay_top[2]), (-5.9, -2.0, 4.2),
                                0.055, M['Wood_Dark'], verts=6))
        # Tattered sail strips hanging from the yardarm on the Unity +X side (Blender -X), spanning the
        # legacy ragged-sail collider height (~y 17..27) with torn gaps.
        strips = [
            [(-0.50, 26.95, 26.88), (-1.92, 26.78, 26.80), (-1.78, 22.90, 26.70), (-1.35, 20.75, 26.62),
             (-0.62, 21.15, 26.72), (-0.48, 24.4, 26.80)],
            [(-2.14, 26.72, 26.60), (-3.86, 26.50, 26.55), (-3.72, 21.30, 26.60), (-3.25, 18.55, 26.50),
             (-2.55, 19.35, 26.62), (-2.22, 22.6, 26.70)],
            [(-4.08, 26.46, 26.45), (-5.58, 26.22, 26.40), (-5.42, 22.15, 26.35), (-4.95, 20.05, 26.45),
             (-4.25, 20.95, 26.50)],
        ]
        for strip in strips:
            v = [(x, 0.32 + 0.10 * math.sin(i * 1.7), z) for i, (x, z, _) in enumerate(strip)]
            f = []
            if len(v) == 6:
                f = [(0, 1, 2, 5), (5, 2, 3, 4), (0, 5, 4)]
            else:
                f = [(0, 1, 2, 3, 4)]
            objs.append(mesh_object("Tattered sail", v, f, M['Canvas'], do_smooth=False))
        # sail tie ropes around the yardarm
        for bx in (-0.9, -2.3, -3.7, -5.1):
            t = (bx - (-5.75)) / (4.35 - (-5.75))
            bz = 27.12 + (26.38 - 27.12) * t
            objs.append(rod_between("Sail gasket", (bx, 0.20, bz + 0.30), (bx, 0.45, bz - 0.25), 0.042,
                                    M['Wood_Dark'], verts=6))

    root = join(objs, name)
    tilt = 0.0 if mast else (0.075 if variant == 0 else -0.095)
    if abs(tilt) > 1e-5:
        root.rotation_euler = Euler((0.0, tilt, 0.0), 'XYZ')
    activate(root)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    root.data.name = name + "_Mesh"
    path = os.path.join(MODELS, subdir, name + ".fbx")
    export_fbx([root], path, os.path.join(SRC, name + ".blend"))
    print("EXPORTED", path)

def build_launch_shelter():
    reset_scene(); M = make_materials()
    objs = []
    # main concrete building 18 x 13 x 5.2, stepped roof overhang
    objs.append(box("Operations building", (0, 0, 2.6), (18.0, 13.0, 5.2), M['Concrete_Base'], 0.25))
    # lower plinth, retaining wall
    objs.append(box("Plinth", (0, 0, 0.38), (19.2, 14.2, 0.76), M['Concrete_Dark'], 0.10))
    # roof slab with overhang
    objs.append(box("Roof slab", (0, -0.2, 5.42), (19.4, 14.3, 0.42), M['Concrete_Dark'], 0.14))
    objs.append(box("Roof parapet", (0, -6.9, 5.82), (19.4, 0.28, 0.62), M['Concrete_Base'], 0.05))
    for sx in (-9.56, 9.56):
        objs.append(box("Roof side parapet", (sx, -0.2, 5.82), (0.28, 14.3, 0.62), M['Concrete_Base'], 0.05))
    # façade pilasters and shadow recesses
    for k in range(5):
        x = -7.6 + k * 3.8
        objs.append(box("Facade pilaster", (x, -6.58, 2.7), (0.36, 0.28, 5.0), M['Concrete_Dark'], 0.045))
    for yy in (-2.5, 2.5):
        objs.append(box("Side pilaster", (-9.08, yy, 2.7), (0.26, 0.34, 5.0), M['Concrete_Dark'], 0.045))
        objs.append(box("Side pilaster", (9.08, yy, 2.7), (0.26, 0.34, 5.0), M['Concrete_Dark'], 0.045))
    # hangar door (front y=-6.55), roller slats
    objs.append(box("Hangar door frame", (-4.3, -6.62, 2.5), (7.0, 0.20, 4.4), M['Metal_Dark'], 0.10))
    objs.append(box("Hangar door", (-4.3, -6.74, 2.5), (6.2, 0.10, 3.9), M['Launcher_Sand'], 0.04))
    for k in range(10):
        objs.append(box("Roller slat", (-4.3, -6.81, 0.72 + k * 0.39), (6.1, 0.045, 0.075), M['Metal_Dark'], 0.012))
    for sx in (-7.35, -1.25):
        objs.append(box("Door guide", (sx, -6.80, 2.5), (0.24, 0.14, 4.1), M['Metal_Steel'], 0.025))
    objs.append(box("Door hazard stripe", (-4.3, -6.83, 4.38), (6.2, 0.04, 0.20), M['Hull_Orange'], 0.01))
    # operations windows on right bay
    for k, (xx, yy) in enumerate([(3.5, -6.58), (6.5, -6.58)]):
        objs.append(box("Ops window", (xx, yy, 3.1), (2.0, 0.12, 1.25), M['Glass_Dark'], 0.04))
        objs.append(box("Ops window frame", (xx, yy - 0.07, 3.1), (2.2, 0.08, 1.45), M['Metal_Dark'], 0.035))
        objs.append(box("Ops window mullion", (xx, yy - 0.12, 3.1), (0.07, 0.06, 1.25), M['Metal_Dark'], 0.012))
    # side windows
    for sx in (-9.10, 9.10):
        for yy in (-4.2, 0.0, 4.2):
            objs.append(box("Side window", (sx, yy, 3.25), (0.10, 1.35, 0.95), M['Glass_Dark'], 0.035))
    # vents / AC units on roof
    for (xx, yy, w, d, h) in [(-6.6, 1.8, 2.4, 2.0, 1.05), (-3.6, 1.8, 1.7, 1.8, 0.82), (4.6, 1.0, 2.8, 2.2, 1.25), (7.2, 3.7, 1.4, 1.4, 0.7)]:
        objs.append(box("Rooftop plant", (xx, yy, 5.62 + h / 2), (w, d, h), M['Metal_Steel'] if xx < 0 else M['Launcher_Sand'], 0.07))
        for k in range(4):
            objs.append(box("Plant vent", (xx, yy - d / 2 - 0.015, 5.7 + k * (h - 0.25) / 4), (w * 0.78, 0.035, 0.08), M['Metal_Dark'], 0.012))
        objs.append(cylinder("Fan grille", (xx, yy, 5.62 + h + 0.035), min(w, d) * 0.30, 0.06, M['Metal_Dark'], verts=12))
    # roof antenna mast + dish + beacon
    objs.append(rod_between("Roof mast", (5.8, -3.6, 5.5), (5.8, -3.6, 11.2), 0.075, M['Metal_Steel'], verts=8, radius2=0.035))
    objs.append(rod_between("Mast arm", (5.8, -3.6, 9.4), (7.6, -3.6, 9.4), 0.045, M['Metal_Steel'], verts=8))
    objs.append(cylinder("Mast radar", (5.8, -3.6, 10.4), 0.48, 0.22, M['Hull_Ivory'], axis='Y', verts=14))
    objs.append(cylinder("Roof beacon", (5.8, -3.6, 11.30), 0.11, 0.18, M['Emit_Red'], verts=10))
    for sx in (-8.7, 8.7):
        for sy in (-5.8, 5.9):
            objs.append(box("Roof corner light", (sx, sy, 5.85), (0.25, 0.25, 0.22), M['Emit_Amber'], 0.035))
    # exterior yard: generator, fuel tank, crates, sandbags/barriers, cable reels
    objs.append(box("Yard generator", (12.4, 2.2, 1.25), (3.0, 2.3, 2.3), M['Launcher_Sand'], 0.10))
    for k in range(5):
        objs.append(box("Generator louver", (10.88, 2.2, 0.45 + k * 0.38), (0.06, 1.5, 0.18), M['Metal_Dark'], 0.02))
    objs.append(cylinder("Yard fuel tank", (12.6, -2.8, 1.75), 1.15, 4.4, M['Metal_Steel'], axis='X', verts=16))
    for xx in (10.9, 14.3):
        objs.append(cylinder("Fuel tank saddle", (xx, -2.8, 0.75), 0.55, 1.8, M['Concrete_Dark'], axis='X', verts=10))
    for k in range(3):
        objs.append(box("Crate", (-11.5 + k * 1.6, 5.8, 0.72), (1.3, 1.3, 1.35), M['Launcher_Sand'], 0.06, rot=(0, 0, k * 0.3)))
        objs.append(box("Crate strap", (-11.5 + k * 1.6, 5.8, 0.72), (1.36, 0.16, 1.42), M['Metal_Dark'], 0.02, rot=(0, 0, k * 0.3)))
    # concrete barriers along front yard
    for k in range(4):
        objs.append(box("Yard barrier", (-6.6 + k * 4.4, -9.6, 0.55), (3.0, 0.62, 1.1), M['Concrete_Base'], 0.12))
        objs.append(box("Barrier hazard band", (-6.6 + k * 4.4, -9.93, 0.78), (3.0, 0.04, 0.26), M['Hull_Orange'], 0.01))
    # ladder to roof front-left
    for sx in (-0.18, 0.18):
        objs.append(rod_between("Roof ladder", (-8.6 + sx, -6.72, 0.1), (-8.6 + sx, -6.72, 5.6), 0.035, M['Metal_Steel'], verts=6))
    for k in range(12):
        objs.append(rod_between("Ladder rung", (-8.78, -6.72, 0.45 + k * 0.43), (-8.42, -6.72, 0.45 + k * 0.43), 0.028, M['Metal_Steel'], verts=6))
    root = join(objs, "LaunchOperations")
    root.data.name = "LaunchOperations_Mesh"
    path = os.path.join(MODELS, "LaunchSite", "LaunchOperations.fbx")
    export_fbx([root], path, os.path.join(SRC, "LaunchOperations.blend"))
    print("EXPORTED", path)


def build_radar_dish():
    reset_scene(); M = make_materials()
    objs = []
    # concrete pedestal + steel tower + swivel
    objs.append(box("Radar pedestal", (0, 0, 1.7), (3.3, 3.3, 3.4), M['Concrete_Base'], 0.16))
    objs.append(box("Radar pedestal cap", (0, 0, 3.5), (3.5, 3.5, 0.32), M['Concrete_Dark'], 0.07))
    for sx in (-1.25, 1.25):
        for sy in (-1.25, 1.25):
            objs.append(rod_between("Radar leg", (sx, sy, 3.6), (sx * 0.55, sy * 0.55, 8.8), 0.13, M['Metal_Steel'], verts=8))
    for z in (4.8, 6.2, 7.6):
        w = 2.5 - (z - 3.6) * 0.22
        objs.append(box("Radar brace", (0, w, z), (2 * w, 0.10, 0.10), M['Metal_Steel'], 0.02))
        objs.append(box("Radar brace", (0, -w, z), (2 * w, 0.10, 0.10), M['Metal_Steel'], 0.02))
        objs.append(box("Radar brace", (w, 0, z), (0.10, 2 * w, 0.10), M['Metal_Steel'], 0.02))
        objs.append(box("Radar brace", (-w, 0, z), (0.10, 2 * w, 0.10), M['Metal_Steel'], 0.02))
    objs.append(cylinder("Radar swivel", (0, 0, 9.1), 1.15, 0.8, M['Metal_Dark'], verts=14))
    # dish: paraboloid surface built around local Z then rotated tilt 38deg about X
    dish = []
    radius = 6.4
    depth = 1.85
    rings = 5
    sectors = 22
    verts = [(0, 0, 0)]
    for r in range(1, rings + 1):
        rad = radius * r / rings
        z = (rad * rad / (radius * radius)) * depth
        for s in range(sectors):
            a = TAU * s / sectors
            verts.append((math.cos(a) * rad, math.sin(a) * rad, z))
    faces = []
    for s in range(sectors):
        faces.append((0, 1 + s, 1 + (s + 1) % sectors))
    for r in range(1, rings):
        for s in range(sectors):
            a = 1 + (r - 1) * sectors + s
            b = 1 + (r - 1) * sectors + (s + 1) % sectors
            c = 1 + r * sectors + (s + 1) % sectors
            d = 1 + r * sectors + s
            faces.append((a, d, c, b))
    bowl = mesh_object("Radar dish", verts, faces, M['Hull_Ivory'], do_smooth=True)
    # back ribs
    for s in range(0, sectors, 3):
        a = TAU * s / sectors
        p1 = (math.cos(a) * 1.0, math.sin(a) * 1.0, 0.05)
        p2 = (math.cos(a) * radius, math.sin(a) * radius, depth)
        dish.append(rod_between("Dish rib", p1, p2, 0.075, M['Metal_Dark'], verts=6))
    dish.append(bowl)
    # dish rim
    for s in range(sectors):
        a0 = TAU * s / sectors; a1 = TAU * (s + 1) / sectors
        dish.append(rod_between("Dish rim", (math.cos(a0) * radius, math.sin(a0) * radius, depth), (math.cos(a1) * radius, math.sin(a1) * radius, depth), 0.055, M['Metal_Dark'], verts=6))
    # feed horn receiver on tripod
    for s in (0, 2, 4):
        a = TAU * s / sectors
        dish.append(rod_between("Feed strut", (math.cos(a) * radius * 0.72, math.sin(a) * radius * 0.72, depth * 0.52), (0, 0, 4.6), 0.065, M['Metal_Steel'], verts=8))
    dish.append(cylinder("Feed horn", (0, 0, 4.6), 0.42, 0.85, M['Metal_Dark'], verts=12))
    dish.append(cylinder("Feed cap", (0, 0, 5.05), 0.22, 0.22, M['Metal_Steel'], verts=10))
    # dish pivot / yoke
    dish_group = join(dish, "Radar dish assembly")
    dish_group.rotation_euler = Euler((math.radians(-52), 0, math.radians(28)), 'XYZ')
    dish_group.location = (0, 0, 10.6)
    activate(dish_group)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    objs.append(dish_group)
    # support yoke arms from swivel to dish
    for sx in (-1.3, 1.3):
        objs.append(rod_between("Radar yoke", (sx, 0, 9.4), (sx, 0.9, 11.9), 0.16, M['Metal_Dark'], verts=10))
    objs.append(rod_between("Radar feed cable", (0.4, 0.2, 9.5), (0.5, 1.8, 11.2), 0.045, M['Metal_Dark'], verts=6))
    root = join(objs, "RadarArray")
    root.data.name = "RadarArray_Mesh"
    path = os.path.join(MODELS, "LaunchSite", "RadarArray.fbx")
    export_fbx([root], path, os.path.join(SRC, "RadarArray.blend"))
    print("EXPORTED", path)


def build_lookout_tower():
    reset_scene(); M = make_materials()
    objs = []
    base = 2.3; top = 1.45; z_top = 8.8
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(rod_between("Tower leg", (sx * base, sy * base, 0.2), (sx * top, sy * top, z_top), 0.105, M['Metal_Steel'], verts=8))
            objs.append(box("Tower footing", (sx * base, sy * base, 0.22), (0.85, 0.85, 0.45), M['Concrete_Dark'], 0.06))
    for z in (2.2, 4.2, 6.2, 8.2):
        t = (z - 0.2) / (z_top - 0.2)
        w = base + (top - base) * t
        for sgn in (-1, 1):
            objs.append(rod_between("Tower girt x", (-w, sgn * w, z), (w, sgn * w, z), 0.055, M['Metal_Steel'], verts=6))
            objs.append(rod_between("Tower girt y", (sgn * w, -w, z), (sgn * w, w, z), 0.055, M['Metal_Steel'], verts=6))
        z2 = z + 1.6
        t2 = (z2 - 0.2) / (z_top - 0.2)
        w2 = base + (top - base) * t2
        objs.append(rod_between("Tower brace a", (-w, -w, z), (w2, -w2, min(z2, z_top)), 0.045, M['Metal_Steel'], verts=6))
        objs.append(rod_between("Tower brace b", (w, w, z), (-w2, w2, min(z2, z_top)), 0.045, M['Metal_Steel'], verts=6))
        objs.append(rod_between("Tower brace c", (-w, w, z), (-w2, w2, min(z2, z_top)), 0.045, M['Metal_Steel'], verts=6))
        objs.append(rod_between("Tower brace d", (w, -w, z), (w2, -w2, min(z2, z_top)), 0.045, M['Metal_Steel'], verts=6))
    # platform
    objs.append(box("Tower platform", (0, 0, z_top + 0.12), (5.2, 5.2, 0.22), M['Launcher_Dark'], 0.06))
    for sx in (-2.48, 2.48):
        objs.append(rod_between("Platform rail x", (sx, -2.48, z_top + 1.2), (sx, 2.48, z_top + 1.2), 0.055, M['Metal_Steel'], verts=6))
        for k in range(5):
            yy = -2.48 + k * 1.24
            objs.append(rod_between("Rail post", (sx, yy, z_top + 0.2), (sx, yy, z_top + 1.2), 0.04, M['Metal_Steel'], verts=6))
    for sy in (-2.48, 2.48):
        objs.append(rod_between("Platform rail y", (-2.48, sy, z_top + 1.2), (2.48, sy, z_top + 1.2), 0.055, M['Metal_Steel'], verts=6))
        for k in range(5):
            xx = -2.48 + k * 1.24
            objs.append(rod_between("Rail post", (xx, sy, z_top + 0.2), (xx, sy, z_top + 1.2), 0.04, M['Metal_Steel'], verts=6))
    # cabin
    objs.append(box("Lookout cabin", (0, 0, z_top + 1.55), (3.9, 3.9, 2.25), M['Launcher_Sand'], 0.10))
    for sx in (-1.96, 1.96):
        objs.append(box("Cabin side window", (sx, 0, z_top + 1.55), (0.06, 2.6, 0.92), M['Glass_Dark'], 0.03))
    objs.append(box("Cabin front window", (0, -1.96, z_top + 1.55), (2.7, 0.06, 0.92), M['Glass_Dark'], 0.03))
    objs.append(box("Cabin back window", (0, 1.96, z_top + 1.55), (2.2, 0.06, 0.78), M['Glass_Dark'], 0.03))
    for k in range(3):
        objs.append(box("Cabin window frame", (-0.72 + k * 0.72, -2.01, z_top + 1.55), (0.055, 0.035, 0.92), M['Metal_Dark'], 0.01))
    # roof
    objs.append(box("Lookout roof", (0, 0, z_top + 2.80), (4.7, 4.7, 0.22), M['Metal_Dark'], 0.06))
    objs.append(box("Roof lip", (0, -2.42, z_top + 2.70), (4.7, 0.12, 0.26), M['Hull_Orange'], 0.02))
    # roof gear: searchlight, antenna, beacon, loudspeaker
    objs.append(cylinder("Searchlight base", (1.15, -0.8, z_top + 3.12), 0.22, 0.42, M['Metal_Dark'], verts=10))
    objs.append(cylinder("Searchlight head", (1.15, -1.0, z_top + 3.38), 0.33, 0.50, M['Metal_Steel'], axis='Y', verts=12))
    objs.append(cylinder("Searchlight lens", (1.15, -1.27, z_top + 3.38), 0.28, 0.05, M['Emit_White'], axis='Y', verts=12))
    objs.append(rod_between("Tower antenna", (-1.35, 1.1, z_top + 2.9), (-1.5, 1.25, z_top + 5.6), 0.045, M['Metal_Steel'], verts=6, radius2=0.018))
    objs.append(cylinder("Tower beacon", (-1.35, 1.1, z_top + 3.16), 0.10, 0.16, M['Emit_Amber'], verts=8))
    # ladder on back
    for sx in (-0.32, 0.32):
        objs.append(rod_between("Tower ladder rail", (sx, 2.1, 0.25), (sx, 2.1, z_top + 0.3), 0.035, M['Metal_Steel'], verts=6))
        objs.append(rod_between("Ladder stand-off", (sx, 2.1, 4.2), (sx, 2.5, 4.2), 0.035, M['Metal_Steel'], verts=6))
    for k in range(18):
        objs.append(rod_between("Tower ladder rung", (-0.32, 2.1, 0.55 + k * 0.46), (0.32, 2.1, 0.55 + k * 0.46), 0.028, M['Metal_Steel'], verts=6))
    # sandbags / crates at base
    for k in range(4):
        objs.append(box("Supply crate", (-3.1 + k * 1.25, -2.8, 0.55), (1.05, 1.05, 1.05), M['Launcher_Sand'], 0.06, rot=(0, 0, k * 0.25)))
    root = join(objs, "LookoutTower")
    root.data.name = "LookoutTower_Mesh"
    path = os.path.join(MODELS, "LaunchSite", "LookoutTower.fbx")
    export_fbx([root], path, os.path.join(SRC, "LookoutTower.blend"))
    print("EXPORTED", path)


def build_base_props():
    reset_scene(); M = make_materials()
    objs = []
    # Concrete barriers row
    for k in range(4):
        y = -3.0 + k * 2.1
        objs.append(box("Concrete barrier", (0, y, 0.62), (0.62, 1.9, 1.24), M['Concrete_Base'], 0.14))
        objs.append(box("Barrier stripe", (0, y, 0.86), (0.65, 1.2, 0.22), M['Hull_Orange'], 0.02))
    # Supply stack: crates, drums, cable reels
    for k in range(3):
        objs.append(box("Supply crate", (2.4, -2.6 + k * 1.5, 0.65 + (0.0 if k < 2 else 0.0)), (1.2, 1.2, 1.3), M['Launcher_Sand'], 0.07, rot=(0, 0, 0.1 * k)))
        objs.append(box("Crate band", (2.4, -2.6 + k * 1.5, 0.65), (1.26, 0.12, 1.36), M['Metal_Dark'], 0.025))
    objs.append(box("Supply crate upper", (2.4, -1.85, 1.95), (1.1, 1.2, 1.15), M['Launcher_Olive'], 0.07, rot=(0, 0, 0.18)))
    for k in range(3):
        objs.append(cylinder("Fuel drum", (4.2 + k * 0.82, -2.2, 0.62), 0.36, 0.95, M['Launcher_Olive'], verts=12))
        objs.append(cylinder("Drum rim", (4.2 + k * 0.82, -2.2, 0.62), 0.38, 0.06, M['Metal_Steel'], verts=12))
        objs.append(cylinder("Drum band", (4.2 + k * 0.82, -2.2, 0.88), 0.375, 0.05, M['Metal_Dark'], verts=12))
    objs.append(cylinder("Cable reel", (2.6, 3.6, 0.9), 0.9, 0.66, M['Wood_Dark'], axis='X', verts=16))
    objs.append(cylinder("Cable reel core", (2.6, 3.6, 0.9), 0.62, 0.80, M['Metal_Dark'], axis='X', verts=14))
    for xx in (2.28, 2.92):
        objs.append(cylinder("Cable reel flange", (xx, 3.6, 0.9), 0.92, 0.09, M['Wood_Wreck'], axis='X', verts=16))
    root = join(objs, "BaseProps")
    root.data.name = "BaseProps_Mesh"
    path = os.path.join(MODELS, "LaunchSite", "BaseProps.fbx")
    export_fbx([root], path, os.path.join(SRC, "BaseProps.blend"))
    print("EXPORTED", path)


if __name__ == "__main__":
    os.makedirs(MODELS, exist_ok=True)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(args)

    def want(n):
        return not only or n in only or "world" in only

    if want("rocks"):
        build_rock("Rock_SeaStack_A", 25.0, 11.5, 101, lean=(0.025, -0.015), taper=0.36)
        build_rock("Rock_SeaStack_B", 30.0, 10.5, 102, lean=(-0.03, 0.01), taper=0.40)
        build_rock("Rock_SeaStack_C", 33.0, 12.5, 103, lean=(0.012, 0.022), taper=0.34)
        build_rock("Rock_Needle", 27.0, 7.0, 104, lean=(0.05, -0.02), taper=0.24, sides=12)
        build_rock("Rock_Tooth_A", 19.0, 8.0, 105, lean=(0.08, 0.0), taper=0.22, sides=12)
        build_rock("Rock_Tooth_B", 23.0, 9.0, 106, lean=(-0.06, 0.03), taper=0.20, sides=12)
        build_rock("Rock_Tooth_C", 25.0, 8.2, 107, lean=(0.04, -0.04), taper=0.26, sides=12)
    if want("arches"):
        build_arch("Rock_Arch", 23.0, 36.0, 10.4, tube_rx=6.5, tube_rz=4.05, pier_radius=3.85, pier_height=38.0, seed=121, pier_offset=0.25)
        build_arch("Rock_SurveyArch", 13.0, 26.5, 8.2, tube_rx=3.0, tube_rz=2.6, pier_radius=3.2, pier_height=27.0, seed=127)
    if want("cliffs"):
        build_cliff("Cliff_A", 50.0, 46.0, 72.0, 131)
        build_cliff("Cliff_B", 44.0, 40.0, 92.0, 137)
    if want("wrecks"):
        build_wreck("Wreck_Trawler_A", mast=False, variant=0)
        build_wreck("Wreck_Trawler_B", mast=False, variant=1)
        build_wreck("Wreck_Trawler_Mast", mast=True, variant=0)
    if want("launchsite"):
        build_launch_shelter()
        build_radar_dish()
        build_lookout_tower()
        build_base_props()
