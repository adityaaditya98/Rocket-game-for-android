"""Builds the Volcanic Canyon Magma Stronghold target + authored destruction debris (Phase 2).

Run: blender --background --python Tools/RealHardware/blender/build_volcanic_targets.py
Outputs:
  Assets/Game/Content/Hardware/Volcanic/Models/Targets/MagmaStronghold.fbx
  Assets/Game/Content/Hardware/Volcanic/Models/Targets/MagmaStrongholdDebris.fbx
  D:\\RocketHardware\\source\\Volcanic\\MagmaStronghold.blend + MagmaStrongholdDebris.blend

Design: hardened volcanic bunker-fortress built into columnar basalt: thick sloped concrete ramparts,
steel blast shutters, cooling vents with ember glow, copper pipe runs, basalt buttress columns, lava-lit
cracks, sensor/antenna array and a cyan-white command beacon mast at the front-center roof
(Blender y=+5 -> Unity local z=-5). Stage-specific exception: beacon is cyan-white, never gold.
"""
import bpy
import math
import os
import sys
import random
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from phase2_target_lib import *  # noqa

STAGE = "Volcanic"
MODELS, SRC = stage_paths(STAGE)
FORTRESS = "MagmaStronghold"
DEBRIS = "MagmaStrongholdDebris"


def make_materials():
    m = {}
    m['Volcanic_Basalt'] = material('Volcanic_Basalt', (0.075, 0.070, 0.068), 0.05, 0.82)
    m['Volcanic_Concrete'] = material('Volcanic_Concrete', (0.24, 0.21, 0.20), 0.05, 0.74)
    m['Volcanic_Armor'] = material('Volcanic_Armor', (0.105, 0.095, 0.095), 0.40, 0.52)
    m['Volcanic_Steel'] = material('Volcanic_Steel', (0.13, 0.12, 0.125), 0.82, 0.36)
    m['Volcanic_Copper'] = material('Volcanic_Copper', (0.46, 0.22, 0.09), 0.88, 0.34)
    m['Volcanic_Glass'] = material('Volcanic_Glass', (0.045, 0.03, 0.025), 0.35, 0.12)
    m['Volcanic_Emit_Ember'] = material('Volcanic_Emit_Ember', (0.62, 0.20, 0.04), 0.0, 0.4, (1.0, 0.42, 0.08), 4.5)
    m['Emit_CyanWhite'] = material('Emit_CyanWhite', (0.42, 0.74, 0.82), 0.0, 0.4, (0.62, 0.95, 1.0), 4.2)
    return m


def basalt_column(objs, name, x, y, r, z0, z1, mat, sides=6, tilt=(0.0, 0.0), cap=True):
    depth = z1 - z0
    if depth <= 0.2:
        return
    objs.append(cylinder(name, (x, y, (z0 + z1) / 2), r, depth, mat, verts=sides, bevel=0.0,
                         rot=(tilt[0], tilt[1], 0.0), do_smooth=False, radius2=r * 0.86 if cap else r))
    if cap:
        objs.append(cylinder(name + " cap", (x, y, z1 + 0.06), r * 0.8, 0.16, mat, verts=sides, do_smooth=False))


def ember_crack(objs, name, start, end, width, mat, segments=3, jitter=0.35, seed=1):
    """Jagged glowing fissure strip between two points (thin beveled boxes) along a wall or deck."""
    rnd = random.Random(seed)
    s = Vector(start)
    e = Vector(end)
    for i in range(segments):
        t0 = i / segments
        t1 = (i + 1) / segments
        a = s.lerp(e, t0)
        b = s.lerp(e, t1)
        mid = (a + b) * 0.5
        d = b - a
        if abs(d.x) >= abs(d.y) and abs(d.x) >= abs(d.z):
            size = (d.length * 0.98, width, width * 0.55)
        elif abs(d.y) >= abs(d.z):
            size = (width, d.length * 0.98, width * 0.55)
        else:
            size = (width, width * 0.55, d.length * 0.98)
        mid = mid + Vector((rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter) * 0.25, rnd.uniform(-jitter, jitter)))
        objs.append(box(name, tuple(mid), size, mat, 0.02))


def vent_bank(objs, name, wall_axis, wall_pos, side, center, span, height, slats, frame_mat, glow_mat, steel_mat):
    mid, zc = center
    sign = 1 if side >= 0 else -1
    depth = 0.62
    face = wall_pos + sign * depth * 0.5
    if wall_axis == 'X':
        # glowing throat behind slats + steel frame + tilted louver slats
        objs.append(box(name + " throat", (mid, wall_pos + sign * 0.16, zc), (span - 0.5, 0.10, height - 0.5), glow_mat, 0.02))
        for dz in (-height / 2, height / 2):
            objs.append(box(name + " frame", (mid, face, zc + dz), (span + 0.5, depth, 0.32), frame_mat, 0.06))
        for dx in (-span / 2, span / 2):
            objs.append(box(name + " frame side", (mid + dx, face, zc), (0.32, depth, height + 0.2), frame_mat, 0.06))
        for k in range(slats):
            zz = zc - height / 2 + height * (k + 0.5) / slats
            objs.append(box(name + " louver", (mid, face + sign * 0.06, zz), (span - 0.7, 0.42, height / slats * 0.48), steel_mat, 0.035,
                            rot=(sign * math.radians(34), 0, 0)))
    else:
        objs.append(box(name + " throat", (wall_pos + sign * 0.16, mid, zc), (0.10, span - 0.5, height - 0.5), glow_mat, 0.02))
        for dz in (-height / 2, height / 2):
            objs.append(box(name + " frame", (face, mid, zc + dz), (depth, span + 0.5, 0.32), frame_mat, 0.06))
        for dy in (-span / 2, span / 2):
            objs.append(box(name + " frame side", (face, mid + dy, zc), (depth, 0.32, height + 0.2), frame_mat, 0.06))
        for k in range(slats):
            zz = zc - height / 2 + height * (k + 0.5) / slats
            objs.append(box(name + " louver", (face + sign * 0.06, mid, zz), (0.42, span - 0.7, height / slats * 0.48), steel_mat, 0.035,
                            rot=(0, -sign * math.radians(34), 0)))


def build_stronghold():
    reset_scene()
    M = make_materials()
    B, C, A, S, CU, G, E, CY = (M['Volcanic_Basalt'], M['Volcanic_Concrete'], M['Volcanic_Armor'], M['Volcanic_Steel'],
                                 M['Volcanic_Copper'], M['Volcanic_Glass'], M['Volcanic_Emit_Ember'], M['Emit_CyanWhite'])
    objs = []
    rnd = random.Random(21)

    # ---------------------------------------------------------------- basalt shelf + charred concrete plinth
    base_pts = [(-32.6, 22.4), (-30.0, 24.0), (30.0, 24.0), (32.6, 22.4), (33.6, 19.2), (33.6, -19.4),
                (30.8, -23.4), (-30.8, -23.4), (-33.6, -19.4), (-33.6, 19.2)]
    objs.append(extrude_xy("Charred plinth hull", base_pts, 10.2, -15.5, C, bevel=0.3))
    bbox(objs, "Plinth steel belt", (0, 0.3, -11.1), (65.0, 46.0, 0.55), S, 0.1)
    panel_seams_x(objs, "Plinth seam", -30.0, 30.0, 24.0, -20.4, -10.6, 10, 2, S, normal_sign=1, thick=0.15)
    bolts(objs, "Plinth bolts", (-29.0, 24.75, -12.6), (29.0, 24.75, -12.6), 20, S, 0.19)
    # lava-lit fissures along the base and plinth edge
    ember_crack(objs, "Base lava fissure", (-30.5, 24.42, -17.0), (-9.0, 24.55, -14.2), 0.42, E, segments=7, jitter=0.3, seed=3)
    ember_crack(objs, "Base lava fissure", (10.0, 24.55, -13.2), (31.0, 24.36, -17.4), 0.44, E, segments=7, jitter=0.32, seed=4)
    ember_crack(objs, "Plinth edge fissure", (-27.0, 24.28, -10.65), (-10.5, 24.28, -10.65), 0.30, E, segments=6, jitter=0.16, seed=5)
    ember_crack(objs, "Plinth edge fissure", (8.5, 24.28, -10.65), (26.5, 24.28, -10.65), 0.30, E, segments=6, jitter=0.16, seed=6)
    # charred basalt shelf rocks around the base corners/sides/back
    shelf_rocks = [
        (-31.2, 20.5, -18.3, 2.4, 2.6, 1.9, 201), (31.2, 20.5, -18.3, 2.4, 2.6, 1.9, 202),
        (-32.8, 7.5, -18.3, 1.7, 3.2, 1.8, 203), (32.8, 7.5, -18.3, 1.7, 3.2, 1.8, 204),
        (-32.4, -9.5, -18.4, 1.9, 3.6, 1.9, 205), (32.4, -9.5, -18.4, 1.9, 3.6, 1.9, 206),
        (-25.0, -23.0, -18.0, 3.4, 1.5, 2.0, 207), (25.0, -23.0, -18.0, 3.4, 1.5, 2.0, 208),
        (-8.0, -23.4, -18.2, 4.0, 1.1, 1.8, 209), (8.0, -23.4, -18.2, 4.0, 1.1, 1.8, 210),
        (-22.5, 22.6, -18.8, 3.0, 1.5, 1.4, 211), (22.5, 22.6, -18.8, 3.0, 1.5, 1.4, 212),
    ]
    for (x, y, z, sx, sy, sz, seed) in shelf_rocks:
        clump(objs, "Basalt shelf rock", (x, y, z), (sx, sy, sz), B, seed=seed, subdiv=2, jitter=0.26)

    # columnar basalt buttress clusters hugging the fortress flanks / front corners / back corners
    column_specs = []
    for s in (-1, 1):
        column_specs += [
            (s * 31.3, 16.5, 1.65, -20.4, 9.6), (s * 32.6, 13.2, 1.40, -20.4, 7.4), (s * 32.0, 18.6, 1.30, -20.2, 6.2),
            (s * 32.7, 2.5, 1.55, -20.4, 8.8), (s * 30.4, 5.6, 1.35, -20.2, 6.0),
            (s * 32.6, -5.8, 1.60, -20.4, 10.2), (s * 31.0, -9.6, 1.40, -20.2, 7.0),
            (s * 31.4, -15.8, 1.65, -20.4, 9.0), (s * 29.2, -20.4, 1.45, -20.2, 6.6),
            (s * 23.8, 22.2, 1.50, -20.2, 5.4), (s * 20.0, 23.2, 1.25, -20.0, 3.4),
            (s * 13.6, -22.4, 1.55, -20.3, 8.2), (s * 9.6, -23.6, 1.25, -20.1, 5.6),
            # short broken column stubs scattered along the base front/sides
            (s * 26.5, 23.4, 1.15, -20.3, -3.0), (s * 16.8, 23.9, 1.05, -20.2, -5.4),
            (s * 33.0, 9.0, 1.05, -20.3, -4.0), (s * 33.1, -10.5, 1.10, -20.3, -2.6),
            (s * 22.0, -22.8, 1.15, -20.3, -3.6), (s * 5.0, -23.8, 1.05, -20.2, -5.2),
        ]
    for i, (x, y, r, z0, z1) in enumerate(column_specs):
        tilt = (rnd.uniform(-0.012, 0.012), rnd.uniform(-0.015, 0.015))
        basalt_column(objs, "Basalt column", x, y, r, z0, z1, B, sides=6, tilt=tilt)
    # glowing lava seams between select basalt column clusters
    for s in (-1, 1):
        ember_crack(objs, "Column glow seam", (s * 32.9, 14.8, -19.0), (s * 32.9, 15.2, -12.6), 0.26, E, segments=5, jitter=0.06, seed=30 + (1 if s > 0 else 0))
        ember_crack(objs, "Column glow seam", (s * 32.4, -6.2, -19.0), (s * 32.6, -6.0, -11.8), 0.24, E, segments=5, jitter=0.06, seed=33 + (1 if s > 0 else 0))

    # deck ember fissure running toward the gate
    ember_crack(objs, "Plaza ember fissure", (-5.5, 22.8, -10.22), (3.0, 19.0, -10.22), 0.34, E, segments=5, jitter=0.35, seed=9)

    # ---------------------------------------------------------------- lower bunker + sloped ramparts
    bbox(objs, "Bunker lower block", (0, 0.5, -4.4), (37.6, 28.0, 11.6), C, 0.34, segments=2)
    # massive sloped front rampart (concrete) with gate housing cut in front
    front_prof = [(15.6, -10.2), (18.2, -10.2), (17.0, 2.9), (15.4, 2.9)]
    objs.append(extrude_yz("Front sloped rampart", front_prof, 38.6, 0.0, C, bevel=0.24))
    for s in (-1, 1):
        # sloped side revetments
        side_prof = [(s * 17.6, -10.2), (s * 21.3, -10.2), (s * 19.0, 3.6), (s * 16.6, 3.6)]
        if s < 0:
            side_prof = list(reversed(side_prof))
        objs.append(extrude_xz("Side sloped revetment", side_prof, 25.8, 0.4, C, bevel=0.22))
        # rampart seam bands / bolts / basalt rubble on the sloped shoulders
        for k in range(3):
            xx = s * (9.5 + k * 4.6)
            bbox(objs, "Rampart shoulder block", (xx, 16.1 - k * 0.02, 2.55), (2.4, 2.0, 0.9), C, 0.12)
            clump(objs, "Rampart ash pile", (s * (23.0 + (k % 2) * 1.6), -8.0 + k * 7.6, 3.5), (1.5, 2.2, 0.55), B, seed=240 + k + (5 if s > 0 else 0), subdiv=2, jitter=0.24)
        # sloped side ember crack
        ember_crack(objs, "Side wall ember crack", (s * 21.2, 6.5, -8.6), (s * 19.4, 6.5, 2.2), 0.24, E, segments=5, jitter=0.08, seed=41 + (1 if s > 0 else 0))
    bolts(objs, "Rampart shoulder bolts", (-15.0, 17.55, -9.4), (-6.2, 17.55, -9.4), 5, S, 0.18)
    bolts(objs, "Rampart shoulder bolts", (6.2, 17.55, -9.4), (15.0, 17.55, -9.4), 5, S, 0.18)
    bolts(objs, "Rampart shoulder bolts upper", (-15.0, 17.12, -1.2), (-6.4, 17.12, -1.2), 5, S, 0.17)
    bolts(objs, "Rampart shoulder bolts upper", (6.4, 17.12, -1.2), (15.0, 17.12, -1.2), 5, S, 0.17)
    # sloped side revetment seam strips + anchor bolts + ember vents
    for s in (-1, 1):
        for k in range(4):
            yy = -9.0 + k * 6.2
            bbox(objs, "Revetment steel strap", (s * 21.15, yy, -3.4), (0.28, 0.65, 12.6), S, 0.06, rot=(0, s * math.radians(-10), 0))
            bolts(objs, "Revetment strap bolts", (s * 21.5, yy, -8.6), (s * 20.0, yy, 1.8), 6, S, 0.17)
            ember_crack(objs, "Revetment ember fissure", (s * 20.6, yy + 2.2, -8.8), (s * 19.2, yy + 2.4, -1.8), 0.18, E, segments=4, jitter=0.08, seed=50 + k + (10 if s > 0 else 0))
        # rear wall cooling grate + pipes
        vent_bank(objs, "Rear cooling vent", 'X', -13.5, -1, (s * 9.2, -5.2), 5.4, 2.7, 5, S, E, S)
        rod(objs, "Rear copper main", (s * 4.6, -13.95, 2.2), (s * 15.0, -13.95, 2.2), 0.2, CU, verts=8)
        for k in range(3):
            cyl(objs, "Rear pipe flange", (s * (6.4 + k * 3.4), -13.95, 2.2), 0.32, 0.28, S, axis='X', verts=10)

    # ---------------------------------------------------------------- armored steel shutters (front)
    gy = 17.6
    # portal frame + hood
    for s in (-1, 1):
        bbox(objs, "Shutter portal pillar", (s * 5.7, gy + 0.75, -4.5), (1.7, 2.3, 10.4), A, 0.18, segments=2)
        bbox(objs, "Portal pillar copper trim", (s * 5.7, gy + 1.92, -4.5), (0.55, 0.16, 9.4), CU, 0.05)
        bolts(objs, "Portal bolt", (s * 5.7, gy + 1.96, -8.6), (s * 5.7, gy + 1.96, -0.4), 10, S, 0.16)
    bbox(objs, "Shutter lintel", (0, gy + 0.8, 0.92), (13.6, 2.5, 2.0), A, 0.18, segments=2)
    bbox(objs, "Shutter lintel crest", (0, gy + 1.0, 2.02), (7.0, 1.5, 0.75), S, 0.1)
    window_band(objs, "Lintel warning lamps", 'X', gy + 2.05, 1, (0, 0.92), 10.0, 0.62, 7, S, G, E, lit_fn=lambda i: i in (0, 2, 3, 5, 6))
    # center steel shutter leaf with heavy slats, lock bars, copper gear wheel
    bbox(objs, "Center shutter leaf", (0, gy + 0.55, -4.65), (9.6, 0.7, 9.0), S, 0.16)
    for k in range(8):
        bbox(objs, "Shutter slat", (0, gy + 0.94, -8.7 + k * 1.16), (9.2, 0.26, 0.44), S, 0.06)
    for s in (-1, 1):
        bbox(objs, "Shutter lock bar", (s * 2.7, gy + 1.0, -4.65), (0.42, 0.28, 8.9), CU, 0.06)
        bbox(objs, "Shutter hinge block", (s * 4.55, gy + 1.0, -7.8), (0.75, 0.5, 1.1), A, 0.1)
        bbox(objs, "Shutter hinge block", (s * 4.55, gy + 1.0, -1.5), (0.75, 0.5, 1.1), A, 0.1)
        bbox(objs, "Shutter ember edge", (s * 5.02, gy + 0.72, -4.65), (0.14, 0.5, 8.8), E, 0.03)
    bbox(objs, "Shutter ember sill", (0, gy + 0.72, -9.22), (9.4, 0.5, 0.14), E, 0.03)
    cyl(objs, "Shutter locking wheel", (0, gy + 1.12, -4.65), 1.05, 0.28, CU, axis='Y', verts=12)
    cyl(objs, "Shutter locking hub", (0, gy + 1.26, -4.65), 0.42, 0.22, S, axis='Y', verts=10)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        rod(objs, "Shutter wheel spoke", (math.cos(a) * 0.4, gy + 1.28, -4.65 + math.sin(a) * 0.4),
            (math.cos(a) * 1.0, gy + 1.28, -4.65 + math.sin(a) * 1.0), 0.11, S, verts=6)
    # side shutters (smaller vent/access shutters on the rampart)
    for s in (-1, 1):
        sx = s * 12.2
        bbox(objs, "Side shutter frame", (sx, gy + 0.36, -5.4), (7.0, 1.1, 7.0), A, 0.16)
        bbox(objs, "Side shutter leaf", (sx, gy + 0.88, -5.4), (6.2, 0.55, 6.2), S, 0.14)
        for k in range(5):
            bbox(objs, "Side shutter slat", (sx, gy + 1.18, -7.9 + k * 1.25), (5.9, 0.22, 0.42), S, 0.06)
        bbox(objs, "Side shutter ember top", (sx, gy + 1.0, -2.02), (6.0, 0.38, 0.15), E, 0.03)
        bbox(objs, "Side shutter ember low", (sx, gy + 1.0, -8.78), (6.0, 0.38, 0.15), E, 0.03)
        for k in range(2):
            bbox(objs, "Side shutter hinge", (sx + (k * 2 - 1) * 2.8, gy + 1.1, -5.4), (0.7, 0.45, 1.0), CU, 0.08)
        # copper conduit run around the shutter
        rod(objs, "Side copper conduit", (sx + s * 3.45, gy + 0.5, -9.4), (sx + s * 3.45, gy + 0.5, -1.4), 0.16, CU, verts=8)
        rod(objs, "Side copper conduit", (sx + s * 3.45, gy + 0.5, -1.4), (sx + s * 2.2, gy + 0.5, -0.2), 0.16, CU, verts=8)
        cyl(objs, "Copper conduit flange", (sx + s * 3.45, gy + 0.5, -6.4), 0.28, 0.25, S, verts=10)
        cyl(objs, "Copper conduit flange", (sx + s * 3.45, gy + 0.5, -3.2), 0.28, 0.25, S, verts=10)
    # gate approach steps + flanking blocks + ember channel
    for k in range(4):
        bbox(objs, "Gate step", (0, 19.15 + k * 0.92, -9.7 - k * 0.16), (10.8, 1.0, 0.42), C, 0.08)
    for s in (-1, 1):
        bbox(objs, "Gate cheek wall", (s * 5.9, 19.9, -9.15), (1.25, 4.2, 2.0), C, 0.14)
        clump(objs, "Gate cheek rubble", (s * 7.4, 20.8, -8.85), (1.1, 1.2, 0.65), B, seed=260 + (1 if s > 0 else 0), subdiv=1, jitter=0.25)
        cyl(objs, "Gate bollard", (s * 5.5, 21.8, -8.8), 0.42, 2.1, S, verts=10)
        bbox(objs, "Gate bollard ember band", (s * 5.5, 21.8, -7.86), (0.92, 0.92, 0.16), E, 0.04)
    ember_crack(objs, "Gate threshold ember", (-4.6, 18.35, -9.18), (4.6, 18.35, -9.18), 0.22, E, segments=5, jitter=0.1, seed=12)

    # ---------------------------------------------------------------- cooling vent banks with ember glow
    for s in (-1, 1):
        # lower side vents on the concrete flanks
        for j, (yy, zz, span, height, slats) in enumerate([(-7.6, -5.4, 5.4, 2.9, 5), (1.2, -5.4, 5.4, 2.9, 5), (-3.2, -0.9, 6.4, 2.4, 4)]):
            vent_bank(objs, "Side cooling vent", 'Y', s * 19.85, s, (yy, zz), span, height, slats, S, E, S)
        # vent ember glow spills on the ground/deck under side vents
        clump(objs, "Vent ash drift", (s * 22.0, -3.2, -9.5), (1.6, 4.4, 0.65), B, seed=270 + (1 if s > 0 else 0), subdiv=2, jitter=0.22)
        # vent stacks (rear flanks of the rampart / lower roof)
        for j, (vx, vy) in enumerate([(s * 10.8, -8.6), (s * 13.4, 4.2)]):
            base_z = 2.9 if vy > 0 else -9.4
            top_z = 9.4 if vy > 0 else 4.6
            h = top_z - base_z
            bbox(objs, "Vent stack housing", (vx, vy, base_z + h * 0.5), (2.8, 2.8, h), A, 0.16)
            bbox(objs, "Vent stack grille low", (vx, vy + 1.45, base_z + h * 0.42), (2.1, 0.16, 1.6), S, 0.06)
            for k in range(4):
                bbox(objs, "Vent stack grille slat", (vx, vy + 1.56, base_z + h * 0.42 - 0.6 + k * 0.4), (2.0, 0.12, 0.18), E if k % 2 == 0 else S, 0.03)
            bbox(objs, "Vent stack cap", (vx, vy, top_z + 0.14), (3.3, 3.3, 0.38), S, 0.1)
            bbox(objs, "Vent stack ember mouth", (vx, vy, top_z + 0.36), (2.0, 1.6, 0.12), E, 0.03)

    # ---------------------------------------------------------------- mid armored citadel tier (z 2.9..8.8)
    bbox(objs, "Citadel mid tier", (0, 0.3, 5.85), (27.0, 21.4, 5.9), A, 0.32, segments=2)
    bbox(objs, "Mid tier belt course", (0, 0.3, 8.85), (28.0, 22.4, 0.62), S, 0.12)
    panel_seams_x(objs, "Mid tier front seam", -12.4, 12.4, 11.0, 3.0, 8.4, 5, 2, S, normal_sign=1, thick=0.14)
    for s in (-1, 1):
        panel_seams_y(objs, "Mid tier side seam", -9.6, 10.2, s * 13.5, 3.0, 8.4, 4, 2, S, normal_sign=s, thick=0.14)
        # sloped corner armor plates
        for yy in (-8.3, 9.0):
            bbox(objs, "Citadel corner armor", (s * 13.0, yy, 5.9), (1.4, 2.4, 6.4), A, 0.16, rot=(0, s * math.radians(-12), 0))
        # vertical armor ribs
        for k in range(4):
            yy = -7.0 + k * 4.6
            bbox(objs, "Mid tier rib", (s * 13.62, yy, 5.8), (0.5, 0.55, 5.4), S, 0.08)
        # firing slits on the front face
        window_band(objs, "Citadel firing slit", 'X', 11.0, 1, (s * 7.7, 6.5), 6.0, 0.85, 6, S, G, E, lit_fn=lambda i: i in (0, 3, 4))
        # side shutter windows / ember slits
        window_band(objs, "Citadel side slit", 'Y', s * 13.5, s, (0.4, 6.6), 8.6, 0.8, 6, S, G, E, lit_fn=lambda i: i in (1, 2, 5))
        # copper pipe manifold on the sides
        rod(objs, "Side copper main", (s * 14.0, -9.4, 4.0), (s * 14.0, 10.4, 4.0), 0.24, CU, verts=8)
        rod(objs, "Side copper main upper", (s * 14.0, -7.6, 7.4), (s * 14.0, 8.8, 7.4), 0.19, CU, verts=8)
        for k in range(4):
            yy = -8.4 + k * 5.6
            cyl(objs, "Copper pipe flange", (s * 14.0, yy, 4.0), 0.36, 0.3, S, axis='Y', verts=10)
            rod(objs, "Copper riser", (s * 14.0, yy + 1.4, 4.0), (s * 14.0, yy + 1.4, 7.4), 0.13, CU, verts=6)
        bolts(objs, "Mid tier bolts", (s * 12.1, 11.24, 8.1), (s * 3.4, 11.24, 8.1), 5, S, 0.15)
        # copper cable/tray drums on the mid-tier roof ledge
        cyl(objs, "Copper drum", (s * 10.4, -6.6, 9.45), 0.9, 1.7, CU, axis='Y', verts=12)
        bbox(objs, "Drum cradle", (s * 10.4, -6.6, 9.25), (2.4, 2.2, 0.7), S, 0.1)

    # ---------------------------------------------------------------- upper sensor tier (z 8.8..12.4)
    bbox(objs, "Sensor tier", (0, -0.6, 10.6), (17.8, 14.6, 3.6), C, 0.28)
    bbox(objs, "Sensor tier roof plate", (0, -0.6, 12.55), (18.8, 15.6, 0.5), S, 0.12)
    bbox(objs, "Sensor tier trim", (0, -0.6, 8.95), (18.6, 15.4, 0.42), S, 0.08)
    for s in (-1, 1):
        window_band(objs, "Sensor slit", 'X', 6.7, 1, (s * 5.0, 10.8), 4.6, 0.85, 4, S, G, E, lit_fn=lambda i: i in (0, 2))
        window_band(objs, "Sensor side slit", 'Y', s * 8.9, s, (-0.6, 10.8), 6.2, 0.85, 5, S, G, E, lit_fn=lambda i: i in (1, 3))
        bbox(objs, "Sensor tier corner rib", (s * 8.8, 6.6, 10.6), (0.6, 0.6, 3.5), A, 0.08)
        bbox(objs, "Sensor tier rear rib", (s * 8.8, -7.8, 10.6), (0.6, 0.6, 3.5), A, 0.08)
    # roof equipment
    # heat exchanger bank (back-left)
    bbox(objs, "Roof heat exchanger", (-5.6, -4.4, 13.35), (4.4, 3.2, 1.15), A, 0.14)
    for k in range(4):
        bbox(objs, "Exchanger fin", (-7.2 + k * 1.05, -4.4, 13.98), (0.32, 2.9, 0.5), S, 0.05)
    for k in range(2):
        rod(objs, "Exchanger copper pipe", (-7.4 + k * 3.6, -5.9, 13.4), (-7.4 + k * 3.6, -2.9, 13.4), 0.15, CU, verts=8)
    # big ember-glowing exhaust stack (back-right)
    cyl(objs, "Roof exhaust stack", (6.2, -4.6, 14.3), 1.25, 3.3, S, verts=12)
    cyl(objs, "Roof exhaust rim", (6.2, -4.6, 16.0), 1.55, 0.5, A, verts=12)
    cyl(objs, "Roof exhaust ember glow", (6.2, -4.6, 16.18), 1.05, 0.22, E, verts=12)
    for k in range(8):
        a = k * math.tau / 8
        bbox(objs, "Stack heat fin", (6.2 + math.cos(a) * 1.36, -4.6 + math.sin(a) * 1.36, 14.2), (0.22, 0.42, 1.9), S, 0.04, rot=(0, 0, a))
    # secondary small stack
    cyl(objs, "Aux exhaust stack", (2.8, -5.6, 13.55), 0.62, 1.9, S, verts=10)
    cyl(objs, "Aux stack ember", (2.8, -5.6, 14.55), 0.44, 0.14, E, verts=10)
    # radar dish on a pedestal (back-left roof, facing front)
    cyl(objs, "Radar pedestal", (-6.8, 1.2, 13.0), 0.7, 0.9, S, verts=10)
    cyl(objs, "Radar dish mount", (-6.8, 1.2, 13.55), 0.48, 0.9, A, verts=10)
    dish(objs, "Radar dish", (-6.8, 2.1, 14.6), 1.85, 0.85, A, S, rot=(math.radians(52), 0, 0))
    # phased-array sensor panel (front-left on the sensor tier roof edge wall)
    bbox(objs, "Phased array frame", (-6.5, 5.6, 13.45), (4.2, 0.55, 1.8), S, 0.1, rot=(math.radians(-16), 0, 0))
    for ix in range(4):
        for iz in range(2):
            bbox(objs, "Phased array element", (-8.0 + ix * 1.0, 5.82 - iz * 0.02, 13.05 + iz * 0.78), (0.72, 0.16, 0.55), A, 0.04,
                 rot=(math.radians(-16), 0, 0))
    # satcom dome (right)
    cyl(objs, "Satcom base", (6.9, 2.8, 13.1), 0.85, 1.05, S, verts=12)
    clump(objs, "Satcom dome", (6.9, 2.8, 14.02), (0.95, 0.95, 0.8), A, seed=287, subdiv=2, jitter=0.03)
    # cable trays / copper coil runs across the sensor roof
    for k in range(3):
        rod(objs, "Roof copper pipe", (-4.4 + k * 0.6, -1.2, 12.9), (-4.4 + k * 0.6, 4.2, 12.9), 0.11, CU, verts=6)
    bbox(objs, "Roof copper manifold", (-3.8, 4.3, 12.95), (2.2, 0.7, 0.7), S, 0.08)
    for k in range(4):
        bbox(objs, "Roof tread plate", (-3.2 + k * 2.1, 0.2, 12.84), (1.7, 2.6, 0.16), A, 0.04)
    # sensor antenna cluster (back)
    lattice_mast(objs, "Sensor mast", 0.6, -5.8, 12.8, 16.6, 0.62, S, levels=4, leg=0.08, brace=0.045, taper=0.55)
    bbox(objs, "Sensor mast yard", (0.6, -5.8, 15.7), (3.6, 0.2, 0.2), A, 0.05)
    for sx in (-1.2, 1.2):
        rod(objs, "Sensor whip", (0.6 + sx, -5.8, 16.0), (0.6 + sx * 1.15, -5.8, 17.6), 0.05, S, verts=6, radius2=0.016)
    bbox(objs, "Sensor mast beacon", (0.6, -5.8, 17.35), (0.45, 0.45, 0.45), E, 0.06)
    # roof-edge ember fissures and ash piles along the sensor tier roof
    ember_crack(objs, "Roof ember fissure", (-7.6, -6.6, 12.84), (-2.2, -6.6, 12.84), 0.22, E, segments=4, jitter=0.18, seed=60)
    ember_crack(objs, "Roof ember fissure", (3.0, 6.4, 12.84), (7.8, 6.4, 12.84), 0.22, E, segments=4, jitter=0.18, seed=61)
    for k in range(4):
        clump(objs, "Roof ash drift", (-8.2 + k * 5.2, 6.7, 12.9), (1.0, 0.5, 0.3), B, seed=310 + k, subdiv=2, jitter=0.24)

    # ---------------------------------------------------------------- cyan-white command beacon (front-center roof)
    beacon_assembly(objs, "Command beacon", BEACON_X, BEACON_Y, 12.8, 19.55, 20.82,
                    pedestal_mat=A, mast_mat=S, housing_mat=CU, lamp_mat=CY,
                    lamp_r=0.98, halo_r=1.9, mast_half=0.98, flood_mat=CY)
    beacon_beam(objs, "Command beacon", BEACON_X, BEACON_Y, BEAM_START_Z, BEAM_TOP_Z, CY)

    # plinth deck details: copper pipe stubs, crates, ash piles, ember braziers
    for s in (-1, 1):
        railing(objs, "Plaza rail", (s * 8.4, 22.0, -10.2), (s * 17.6, 22.0, -10.2), 1.2, 4, S, 0.06)
        for k in range(2):
            bbox(objs, "Supply crate", (s * (10.6 + k * 2.4), 20.8, -9.5), (2.0, 2.1, 1.4), A, 0.12)
            bbox(objs, "Supply crate band", (s * (10.6 + k * 2.4), 20.8, -9.5), (2.08, 0.4, 1.48), CU, 0.04)
        clump(objs, "Ash pile", (s * 14.8, 17.6, -9.9), (1.8, 1.4, 0.55), B, seed=290 + (1 if s > 0 else 0), subdiv=2, jitter=0.22)
        # floor brazier with ember glow near gate
        cyl(objs, "Floor brazier", (s * 7.6, 20.0, -9.6), 0.65, 1.1, S, verts=10)
        cyl(objs, "Brazier ember", (s * 7.6, 20.0, -9.02), 0.5, 0.16, E, verts=10)

    finish_target(objs, "MagmaStronghold", FORTRESS, MODELS, SRC)


def build_debris():
    reset_scene()
    M = make_materials()
    B, C, A, S, CU, G, E, CY = (M['Volcanic_Basalt'], M['Volcanic_Concrete'], M['Volcanic_Armor'], M['Volcanic_Steel'],
                                 M['Volcanic_Copper'], M['Volcanic_Glass'], M['Volcanic_Emit_Ember'], M['Emit_CyanWhite'])
    pieces = []
    # basalt boulders + broken basalt column sections
    for i, (x, y, z, sc) in enumerate([(-25.0, 8.0, 3.0, (4.4, 4.0, 3.2)), (24.0, -7.0, 4.0, (4.2, 4.2, 3.6)),
                                       (-8.0, -13.0, 3.2, (4.6, 3.4, 2.8)), (9.0, 14.0, 4.2, (3.8, 3.6, 3.0)),
                                       (0.0, -4.0, 9.0, (3.2, 2.8, 2.4))]):
        clump(pieces, "Basalt boulder", (x, y, z), sc, B, seed=300 + i, subdiv=2, jitter=0.3)
    for i, (x, y, z, h, rot) in enumerate([(-18.5, -8.0, 3.4, 7.2, (1.25, 0.25, 0.2)), (18.0, 10.0, 2.8, 6.4, (0.4, 1.3, 0.3)),
                                           (5.5, -10.0, 5.4, 6.0, (1.1, 0.5, 0.4))]):
        pieces.append(cylinder("Broken basalt column", (x, y, z), 1.55, h, B, verts=6, rot=rot, radius2=1.3, do_smooth=False))
    # concrete rampart slabs + rebar
    debris_slab(pieces, "Rampart slab", (-14.0, 5.0, 1.6), (10.5, 6.2, 2.5), C, rot=(0.25, -0.3, 0.35), edge_mat=S, rebar_mat=S, seed=31)
    debris_slab(pieces, "Bunker block", (13.5, -3.0, 2.3), (8.6, 6.8, 3.1), C, rot=(-0.3, 0.2, -0.4), edge_mat=A, rebar_mat=S, seed=32)
    debris_slab(pieces, "Revetment slab", (-22.0, -9.0, 2.0), (5.2, 8.0, 4.2), C, rot=(0.35, 0.3, 0.2), edge_mat=B, rebar_mat=S, seed=33)
    # steel shutter wreck pieces
    debris_slab(pieces, "Shutter leaf wreck", (6.0, 9.5, 4.8), (5.6, 0.8, 6.4), S, rot=(0.55, 0.3, -0.25), edge_mat=CU, seed=34)
    for k in range(3):
        bbox(pieces, "Shutter slat wreck", (6.0 + 0.2 * k, 10.1 + 0.1 * k, 3.4 + k * 1.5), (5.2, 0.25, 0.4), S, 0.05, rot=(0.55, 0.3, -0.25))
    cyl(pieces, "Locking wheel wreck", (-9.5, -2.0, 9.0), 1.0, 0.26, CU, axis='Y', verts=12, rot=(0.4, 0.3, 0.5))
    rod(pieces, "Copper pipe wreck", (-16.0, 12.0, 3.0), (-9.0, 14.0, 6.5), 0.26, CU, verts=8)
    rod(pieces, "Copper pipe wreck 2", (-9.0, 14.0, 6.5), (-7.5, 15.5, 5.6), 0.22, CU, verts=8)
    # vent stack chunk with ember throat
    bbox(pieces, "Vent chunk", (17.5, 1.0, 5.0), (2.8, 2.8, 3.4), A, 0.16, rot=(0.35, 0.25, 0.4))
    bbox(pieces, "Vent ember throat", (17.9, 1.6, 6.1), (1.8, 1.4, 0.22), E, 0.04, rot=(0.35, 0.25, 0.4))
    # ember fissure rubble strips
    ember_crack(pieces, "Glowing rubble", (-20.0, -2.0, 1.4), (-12.0, -1.0, 0.8), 0.32, E, segments=4, jitter=0.3, seed=40)
    ember_crack(pieces, "Glowing rubble", (14.0, -11.0, 1.2), (21.0, -9.0, 2.6), 0.28, E, segments=4, jitter=0.3, seed=41)
    # radar / antenna wreck
    bbox(pieces, "Radar panel wreck", (3.0, -11.0, 9.4), (4.6, 0.4, 1.7), A, 0.1, rot=(0.5, 0.35, 0.6))
    rod(pieces, "Antenna mast wreck", (-1.0, -5.5, 7.4), (1.8, -8.2, 13.4), 0.15, S, verts=8)
    rod(pieces, "Antenna yard wreck", (0.4, -6.9, 10.4), (4.2, -6.0, 9.8), 0.09, S, verts=6)
    # beacon lamp + halo wreck (cyan-white)
    cyl(pieces, "Beacon lamp wreck", (-2.0, 5.2, 12.6), 0.7, 1.15, CY, verts=10, rot=(0.5, 0.35, 0.2))
    cyl(pieces, "Beacon halo wreck", (-1.4, 4.8, 11.9), 1.25, 0.14, CY, verts=12, rot=(0.5, 0.35, 0.2))
    bbox(pieces, "Beacon housing wreck", (-2.6, 6.2, 11.5), (1.2, 1.0, 0.7), A, 0.1, rot=(0.5, 0.2, 0.4))
    # glass / sensor shards
    debris_slab(pieces, "Sensor frame wreck", (-12.0, -12.5, 7.6), (4.2, 0.35, 1.5), S, rot=(0.25, 0.5, -0.3), edge_mat=G, seed=35)
    finish_debris(pieces, "MagmaStrongholdDebris", DEBRIS, MODELS, SRC)


if __name__ == "__main__":
    build_stronghold()
    build_debris()
