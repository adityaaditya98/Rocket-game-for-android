"""Builds the Arctic Harbor Icebound Fortress target + authored destruction debris (Phase 2).

Run: blender --background --python Tools/RealHardware/blender/build_arctic_targets.py
Outputs:
  Assets/Game/Content/Hardware/Arctic/Models/Targets/IceboundFortress.fbx
  Assets/Game/Content/Hardware/Arctic/Models/Targets/IceboundFortressDebris.fbx
  D:\\RocketHardware\\source\\Arctic\\IceboundFortress.blend + IceboundFortressDebris.blend

Design: fortified arctic command base on an ice-encrusted rock shelf: layered concrete sea walls + plinth,
armored side bastions with sloped glacis, crenellated crowns and observation cupolas, central stepped
command keep with armored blast gate, lit window bands, radar/comm arrays and snow-covered roofs, and an
integrated gold command beacon mast at the front-center roof (Blender y=+5 -> Unity local z=-5).
Blender coords: +X right (Unity -X), +Y front/approach (Unity -Z), +Z up (Unity +Y).
Envelope: |x|<=34.95, |y|<=25.2, z in [-20.75, 20.9].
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

STAGE = "Arctic"
MODELS, SRC = stage_paths(STAGE)
FORTRESS = "IceboundFortress"
DEBRIS = "IceboundFortressDebris"


def make_materials():
    m = {}
    m['Arctic_Concrete'] = material('Arctic_Concrete', (0.34, 0.40, 0.46), 0.05, 0.72)   # frost-stained concrete
    m['Arctic_Armor'] = material('Arctic_Armor', (0.16, 0.24, 0.34), 0.35, 0.46)        # navy-grey armor paint
    m['Arctic_Steel'] = material('Arctic_Steel', (0.16, 0.19, 0.22), 0.82, 0.34)         # gunmetal structural steel
    m['Arctic_Ice'] = material('Arctic_Ice', (0.74, 0.86, 0.94), 0.05, 0.62)             # snow pack + blue-white ice
    m['Arctic_Glass'] = material('Arctic_Glass', (0.025, 0.055, 0.08), 0.40, 0.10)       # heated dark glass
    m['Arctic_Emit_Warm'] = material('Arctic_Emit_Warm', (0.55, 0.28, 0.08), 0.0, 0.4, (1.0, 0.60, 0.24), 4.0)
    m['Arctic_Emit_Cool'] = material('Arctic_Emit_Cool', (0.20, 0.48, 0.58), 0.0, 0.4, (0.36, 0.86, 1.0), 4.5)
    m['Emit_Gold'] = material('Emit_Gold', (0.62, 0.34, 0.06), 0.0, 0.4, (1.0, 0.52, 0.10), 4.0)
    return m


def front_y(x):
    """Front sea-wall face y at x (matches chamfered footprint)."""
    return 24.8 if abs(x) <= 31.5 else 24.8 - (abs(x) - 31.5) * (1.0 / 1.6)


def build_fortress():
    reset_scene()
    M = make_materials()
    C, A, S, I, G, W, K, GOLD = (M['Arctic_Concrete'], M['Arctic_Armor'], M['Arctic_Steel'], M['Arctic_Ice'],
                                  M['Arctic_Glass'], M['Arctic_Emit_Warm'], M['Arctic_Emit_Cool'], M['Emit_Gold'])
    objs = []

    # ---------------------------------------------------------------- sea wall, rock/ice shelf & plinth
    sea_pts = [(-33.5, 23.8), (-31.5, 24.8), (31.5, 24.8), (33.5, 23.8), (34.4, 22.0), (34.4, -20.5),
               (32.5, -24.0), (-32.5, -24.0), (-34.4, -20.5), (-34.4, 22.0)]
    objs.append(extrude_xy("Sea wall bastion hull", sea_pts, 7.0, -17.1, C, bevel=0.28))
    plank(objs, "Sea wall ice boot", (0, 0.2, -20.15), (67.4, 46.8, 0.9), I)
    # Frost-stained wall panel bands and steel reinforcement belts around the sea wall
    for zz, mat in ((-15.2, S), (-13.9, A)):
        bbox(objs, "Sea wall belt", (0, 0.4, zz), (66.8, 47.6, 0.36), mat, 0.08)
    panel_seams_x(objs, "Sea wall seam", -31.0, 31.0, 24.8, -20.4, -13.7, 10, 2, S, normal_sign=1, thick=0.16)
    for s in (-1, 1):
        panel_seams_y(objs, "Sea wall side seam", -22.0, 21.0, s * 34.4, -20.2, -13.8, 8, 2, S, normal_sign=s, thick=0.16)
        bolts(objs, "Sea wall bolt row", (s * 33.9, 23.05, -14.25), (s * 12.0, 24.75, -14.25), 8, S, 0.20)
    bolts(objs, "Sea wall front bolts", (-30.0, 25.0, -15.6), (30.0, 25.0, -15.6), 22, S, 0.18)
    # sloped concrete sea-wall buttresses along the front and sides
    for i, bx in enumerate((-28.0, -17.0, -6.0, 6.0, 17.0, 28.0)):
        prof = [(23.0, -13.6), (25.05, -13.6), (25.05, -17.0), (24.35, -20.4), (22.9, -20.4)]
        objs.append(extrude_yz("Sea wall buttress", prof, 3.1, bx, C, bevel=0.14))
        objs.append(box("Buttress steel cap", (bx, 25.06, -14.1), (2.5, 0.28, 0.72), S, 0.08))
        clump(objs, "Buttress ice cap", (bx + 0.2, 23.55, -12.9), (1.8, 1.2, 1.0), I, seed=31 + i, subdiv=2, jitter=0.2)
        for k in range(3):
            cyl(objs, "Buttress icicle", (bx - 1.0 + k * 1.0, 24.95, -14.7), 0.20, 1.5, I, verts=6, radius2=0.02,
                rot=(math.pi, 0, 0), do_smooth=False)
    for s in (-1, 1):
        for i, by in enumerate((-15.5, -5.5, 4.5, 14.5)):
            prof = [(by - 2.2, -13.6), (by + 2.2, -13.6), (by + 2.6, -18.2), (by + 1.5, -20.4), (by - 2.0, -20.4)]
            objs.append(extrude_yz("Side sea-wall buttress", prof, 1.0, s * 34.2, C, bevel=0.10))
            clump(objs, "Side buttress ice", (s * 33.5, by + 0.2, -12.9), (0.85, 1.5, 1.0), I, seed=70 + i + (3 if s > 0 else 0), subdiv=2, jitter=0.2)

    # shelf rock/ice outcrops hugging the base corners and back (stays inside hitbox)
    ice_outcrops = [
        (-31.0, 21.5, -18.2, 2.4, 2.6, 1.9, 101), (31.0, 21.5, -18.2, 2.4, 2.6, 1.9, 102),
        (-32.8, 8.0, -18.5, 1.6, 3.1, 1.55, 103), (32.8, 8.0, -18.5, 1.6, 3.1, 1.55, 104),
        (-32.6, -9.0, -18.4, 1.7, 3.4, 1.7, 105), (32.6, -9.0, -18.4, 1.7, 3.4, 1.7, 106),
        (-26.0, -23.2, -18.3, 3.4, 1.2, 1.8, 107), (26.0, -23.2, -18.3, 3.4, 1.2, 1.8, 108),
        (-10.0, -23.6, -18.4, 4.0, 1.0, 1.7, 109), (10.0, -23.6, -18.4, 4.0, 1.0, 1.7, 110),
        (-20.0, 23.1, -18.9, 3.2, 1.35, 1.2, 111), (20.0, 23.1, -18.9, 3.2, 1.35, 1.2, 112),
    ]
    for (x, y, z, sx, sy, sz, seed) in ice_outcrops:
        clump(objs, "Ice shelf outcrop", (x, y, z), (sx, sy, sz), I, seed=seed, subdiv=2, jitter=0.26)
        clump(objs, "Ice shelf shard", (x * 0.94, y * 0.96, z + sz * 0.8), (sx * 0.5, sy * 0.5, sz * 0.85), I,
              seed=seed + 40, subdiv=1, jitter=0.3)

    # upper concrete plinth deck (top z=-9.0)
    plinth_pts = [(-33.0, 22.4), (33.0, 22.4), (33.7, 20.4), (33.7, -19.6), (31.2, -23.2), (-31.2, -23.2),
                  (-33.7, -19.6), (-33.7, 20.4)]
    objs.append(extrude_xy("Fortress plinth", plinth_pts, 4.4, -11.4, C, bevel=0.26))
    bbox(objs, "Plinth steel fascia", (0, 22.45, -9.35), (65.8, 0.5, 0.9), A, 0.1)
    for s in (-1, 1):
        bbox(objs, "Plinth side fascia", (s * 33.65, 0.4, -9.35), (0.5, 45.4, 0.9), A, 0.1)
    panel_seams_x(objs, "Plinth seam", -31.0, 31.0, 22.4, -13.2, -9.4, 12, 2, S, normal_sign=1, thick=0.14)
    bolts(objs, "Plinth bolt row", (-30.0, 22.9, -10.0), (30.0, 22.9, -10.0), 20, S, 0.17)
    # deck snow drifts along the plinth edge
    rnd = random.Random(7)
    for i in range(16):
        x = -30.0 + i * 4.0
        clump(objs, "Deck snow drift", (x + rnd.uniform(-0.8, 0.8), 21.4 + rnd.uniform(-0.5, 0.5), -9.1),
              (rnd.uniform(1.5, 2.3), rnd.uniform(0.8, 1.2), rnd.uniform(0.35, 0.55)), I, seed=200 + i, subdiv=2, jitter=0.2)
    # hanging icicles under the plinth front lip
    for i in range(26):
        x = -31.0 + i * 2.45 + rnd.uniform(-0.4, 0.4)
        h = rnd.uniform(0.9, 1.9)
        cyl(objs, "Plinth icicle", (x, 22.9, -13.55 - h * 0.5), 0.16, h, I, verts=6, radius2=0.02,
            rot=(math.pi, 0, 0), do_smooth=False)

    # ---------------------------------------------------------------- side bastions
    for s in (-1, 1):
        bx = s * 27.4
        # lower concrete bastion + armored upper battery
        bbox(objs, "Bastion lower", (bx, -1.0, -3.7), (13.6, 38.2, 11.2), C, 0.32)
        bbox(objs, "Bastion glacis", (bx + s * 0.25, -1.0, 5.9), (12.9, 37.2, 9.0), A, 0.34)
        # sloped outer armor skirt plates angled outward from the glacis top to lower wall
        for k in range(4):
            yy = -14.0 + k * 8.6
            bbox(objs, "Bastion angle plate", (bx + s * 6.25, yy, 4.6), (0.70, 7.4, 6.8), A, 0.14,
                 rot=(0, s * math.radians(-10), 0))
            bolts(objs, "Bastion plate bolts", (bx + s * 6.82, yy - 2.8, 7.2), (bx + s * 6.82, yy + 2.8, 7.2), 5, S, 0.16)
        # vertical steel ribs on outer face
        for k in range(7):
            yy = -16.5 + k * 5.4
            bbox(objs, "Bastion rib", (bx + s * 6.62, yy, 1.4), (0.55, 0.42, 14.0), S, 0.08)
        # lower concrete seams + bolts
        panel_seams_x(objs, "Bastion front seam", bx - 6.2, bx + 6.2, 18.1, -9.0, 1.8, 3, 2, S, normal_sign=1, thick=0.13)
        bolts(objs, "Bastion front bolt", (bx - 5.4, 18.5, -7.9), (bx + 5.4, 18.5, -7.9), 7, S, 0.16)
        # front firing-slit windows (lower + upper)
        window_band(objs, "Bastion lower slit", 'X', 18.1, 1, (bx, -3.8), 7.4, 1.25, 4, S, G, W,
                    lit_fn=lambda i: i % 2 == 0)
        window_band(objs, "Bastion battery window", 'X', 17.6, 1, (bx, 5.8), 8.2, 1.55, 5, S, G, W,
                    lit_fn=lambda i: i in (1, 2, 4))
        # side observation windows on outer armor
        window_band(objs, "Bastion side window", 'Y', s * 34.1, s, (-1.0, 5.4), 15.0, 1.5, 7, S, G, W,
                    lit_fn=lambda i: i in (0, 3, 4, 6))
        window_band(objs, "Bastion side slit", 'Y', s * 34.1, s, (-1.0, -3.6), 11.0, 1.05, 6, S, G, W,
                    lit_fn=lambda i: i in (1, 4))
        # crown parapet around the bastion roof (roof z=10.4)
        for e in (-1, 1):
            bbox(objs, "Bastion parapet front", (bx, -1.0 + e * 18.4, 11.45), (13.7, 1.25, 2.1), A, 0.2)
            bbox(objs, "Bastion parapet side", (bx + e * 6.35, -1.0, 11.45), (1.25, 37.0, 2.1), A, 0.2)
        bbox(objs, "Bastion roof deck", (bx, -1.0, 10.52), (11.6, 35.2, 0.32), S, 0.08)
        # crenellations along the front parapet + outer side
        for k in range(5):
            bbox(objs, "Bastion merlon front", (bx - 5.2 + k * 2.6, 17.4, 13.0), (1.6, 1.3, 1.15), A, 0.14)
        for k in range(8):
            bbox(objs, "Bastion merlon side", (bx + s * 6.35, -15.0 + k * 4.0, 13.0), (1.3, 1.9, 1.15), A, 0.14)
        # snow caps along parapet and roof
        for k in range(6):
            yy = -16.0 + k * 6.4
            clump(objs, "Bastion parapet snow", (bx + s * 6.3 + rnd.uniform(-0.2, 0.2), yy, 12.75),
                  (0.85, rnd.uniform(1.5, 2.4), 0.42), I, seed=300 + k + (50 if s > 0 else 0), subdiv=2, jitter=0.22)
            clump(objs, "Bastion roof snow", (bx + rnd.uniform(-2.5, 2.5), yy - 1.0, 10.85),
                  (rnd.uniform(1.6, 2.6), rnd.uniform(1.2, 2.0), 0.32), I, seed=340 + k + (50 if s > 0 else 0), subdiv=2, jitter=0.18)
        # observation cupola on the front roof corner
        cxp, cyp = bx + s * 0.8, 11.6
        cyl(objs, "Bastion cupola base", (cxp, cyp, 11.75), 2.45, 1.15, A, verts=12)
        cyl(objs, "Bastion cupola glass", (cxp, cyp, 12.75), 2.15, 1.15, G, verts=12)
        cyl(objs, "Bastion cupola lamp band", (cxp, cyp, 12.75), 2.24, 0.34, W, verts=12, rot=None)
        cyl(objs, "Bastion cupola cap", (cxp, cyp, 13.62), 2.6, 0.62, A, verts=12, radius2=1.9)
        clump(objs, "Cupola snow cap", (cxp, cyp, 14.05), (1.7, 1.7, 0.38), I, seed=390 + (5 if s > 0 else 0), subdiv=2, jitter=0.18)
        rod(objs, "Cupola sensor whip", (cxp + 1.0, cyp - 1.0, 13.8), (cxp + 1.2, cyp - 1.4, 16.3), 0.045, S, verts=6, radius2=0.015)
        # ladders, pipes, floodlights, access hatch
        ladder(objs, "Bastion ladder", bx - s * 6.9 - s * 0.25, 7.0, -8.9, 10.5, S)
        ladder(objs, "Bastion front ladder", bx + 2.8, 18.6, -8.9, 3.0, S)
        for k in range(2):
            px = bx + s * 6.9
            rod(objs, "Bastion downpipe", (px, -12.0 + k * 5.5, -8.9), (px, -12.0 + k * 5.5, 10.2), 0.16, S, verts=8)
            cyl(objs, "Bastion pipe elbow", (px - s * 0.3, -12.0 + k * 5.5, 10.1), 0.16, 0.7, S, axis='X', verts=8)
        bbox(objs, "Bastion hatch", (bx - s * 1.5, -1.0, 10.75), (2.2, 2.2, 0.3), A, 0.1)
        bbox(objs, "Bastion floodlight housing", (bx + s * 3.8, 17.9, 11.3), (1.1, 0.9, 0.7), S, 0.1)
        bbox(objs, "Bastion floodlight lens", (bx + s * 3.8, 18.37, 11.3), (0.8, 0.12, 0.42), K, 0.03)
        # roof antenna cluster (back corner)
        lattice_mast(objs, "Bastion antenna mast", bx - s * 2.6, -16.2, 10.6, 15.6, 0.62, S, levels=3, leg=0.07, brace=0.04, taper=0.55)
        rod(objs, "Bastion antenna yard", (bx - s * 3.9, -16.2, 14.7), (bx - s * 1.3, -16.2, 14.7), 0.055, S, verts=6)

    # ---------------------------------------------------------------- central keep: lower hall
    bbox(objs, "Keep lower hall", (0, 0.5, -4.0), (38.4, 30.4, 10.0), C, 0.34, segments=2)
    bbox(objs, "Keep foundation skirt", (0, 0.5, -8.75), (40.2, 32.0, 1.2), A, 0.14)
    panel_seams_x(objs, "Keep lower seam", -16.5, 16.5, 15.7, -8.2, 0.9, 6, 2, S, normal_sign=1, thick=0.16)
    for s in (-1, 1):
        panel_seams_y(objs, "Keep lower side seam", -12.5, 13.5, s * 19.2, -8.2, 0.9, 5, 2, S, normal_sign=s, thick=0.16)
        bolts(objs, "Keep lower bolts", (s * 18.0, 16.05, -7.4), (s * 5.8, 16.05, -7.4), 6, S, 0.17)
        # sloped concrete pilasters on the front face flanking the gate
        for px in (s * 12.8, s * 8.1):
            prof = [(15.4, -9.0), (16.9, -9.0), (16.9, -4.0), (15.9, -0.4), (15.4, -0.4)]
            objs.append(extrude_yz("Keep front pilaster", prof, 2.1, px, C, bevel=0.14))
            clump(objs, "Pilaster snow", (px, 16.45, -0.15), (0.95, 0.55, 0.32), I, seed=int(500 + px), subdiv=2, jitter=0.2)
            bbox(objs, "Pilaster steel band", (px, 16.95, -3.4), (2.25, 0.22, 0.55), S, 0.05)
        # side pilasters
        for py in (-8.5, 2.5, 11.0):
            ofsx = s * 19.2
            bbox(objs, "Keep side buttress", (ofsx + s * 0.65, py, -4.1), (1.5, 2.3, 9.0), C, 0.14, rot=(0, s * math.radians(4), 0))
    # armored blast gate (front center)
    gx, gy = 0.0, 15.7
    for s in (-1, 1):
        bbox(objs, "Gate portal pillar", (s * 5.25, gy + 0.55, -4.15), (1.5, 1.8, 9.7), A, 0.16)
        bbox(objs, "Gate pillar steel cap", (s * 5.25, gy + 0.55, 0.9), (1.85, 2.1, 0.75), S, 0.1)
        bolts(objs, "Gate pillar bolts", (s * 5.25, gy + 1.5, -8.2), (s * 5.25, gy + 1.5, -0.6), 9, S, 0.15)
        # gate leaf
        lx = s * 2.15
        bbox(objs, "Armored gate leaf", (lx, gy + 0.62, -4.25), (4.15, 0.62, 8.7), A, 0.16)
        for k in range(5):
            bbox(objs, "Gate horizontal rib", (lx, gy + 0.98, -7.8 + k * 1.75), (3.95, 0.22, 0.42), S, 0.06)
        bbox(objs, "Gate diagonal brace", (lx, gy + 1.02, -4.25), (4.6, 0.20, 0.36), S, 0.05, rot=(0, s * math.radians(38), 0))
        for k in range(3):
            bbox(objs, "Gate hinge block", (s * 4.25, gy + 1.2, -7.4 + k * 2.9), (0.75, 0.55, 1.1), S, 0.1)
        # gate warning lamps + flanking shutter sconces
        bbox(objs, "Gate warning lamp", (s * 4.35, gy + 1.5, 0.05), (0.52, 0.16, 0.52), W, 0.05)
        cyl(objs, "Gate sconce", (s * 7.9, gy + 1.05, -1.4), 0.22, 0.5, W, axis='Y', verts=10)
    bbox(objs, "Gate center seam", (0, gy + 0.98, -4.25), (0.36, 0.26, 8.8), S, 0.05)
    bbox(objs, "Gate lintel", (0, gy + 0.55, 0.25), (12.4, 2.0, 1.7), A, 0.18, segments=2)
    bbox(objs, "Gate lintel crest", (0, gy + 0.75, 1.25), (6.0, 1.3, 0.8), S, 0.12)
    window_band(objs, "Gate lintel lights", 'X', gy + 1.55, 1, (0, 0.25), 9.4, 0.62, 7, S, G, K, lit_fn=lambda i: True)
    # approach ramp / steps down from the gate to the plinth deck
    for k in range(4):
        bbox(objs, "Gate step", (0, 17.3 + k * 0.9, -8.72 - k * 0.18), (11.6, 1.0, 0.42), C, 0.08)
    for s in (-1, 1):
        bbox(objs, "Ramp cheek wall", (s * 6.1, 18.2, -8.15), (1.2, 4.0, 1.8), C, 0.14)
        bbox(objs, "Ramp cheek snow", (s * 6.1, 18.4, -7.1), (1.0, 3.4, 0.36), I, 0.12)
        cyl(objs, "Ramp bollard", (s * 5.6, 20.2, -8.2), 0.36, 1.5, S, verts=10)
        clump(objs, "Ramp bollard snow", (s * 5.6, 20.2, -7.35), (0.52, 0.52, 0.28), I, seed=560 + s, subdiv=1, jitter=0.18)

    # ---------------------------------------------------------------- mid keep tier
    bbox(objs, "Keep mid tier", (0, 0.5, 5.0), (30.4, 24.4, 7.6), A, 0.32, segments=2)
    bbox(objs, "Mid tier belt course", (0, 0.5, 8.95), (31.4, 25.4, 0.7), S, 0.12)
    panel_seams_x(objs, "Mid tier front seam", -13.4, 13.4, 12.7, 1.4, 8.4, 5, 2, S, normal_sign=1, thick=0.14)
    for s in (-1, 1):
        panel_seams_y(objs, "Mid tier side seam", -10.6, 11.6, s * 15.2, 1.4, 8.4, 4, 2, S, normal_sign=s, thick=0.14)
        # armored vertical ribs
        for k in range(5):
            yy = -9.0 + k * 4.8
            bbox(objs, "Mid tier rib", (s * 15.35, yy, 4.9), (0.45, 0.55, 7.0), A, 0.08)
        for k in range(2):
            bbox(objs, "Mid tier front rib", (s * 13.0, 12.85, 4.9), (0.55, 0.42, 7.0), S, 0.08)
        bolts(objs, "Mid tier bolts", (s * 13.2, 13.05, 8.0), (s * 3.5, 13.05, 8.0), 5, S, 0.15)
        # front window bands left/right of the beacon/keep centerline
        window_band(objs, "Mid tier front window", 'X', 12.9, 1, (s * 9.3, 6.9), 5.6, 1.55, 4, S, G, W,
                    lit_fn=lambda i: (i + (1 if s > 0 else 0)) % 2 == 0)
        # side window bands (warm + cool mix)
        window_band(objs, "Mid tier side window", 'Y', s * 15.2, s, (0.6, 6.8), 14.0, 1.6, 7, S, G, W,
                    lit_fn=lambda i: i in (0, 2, 3, 5))
        window_band(objs, "Mid tier side low slit", 'Y', s * 15.2, s, (0.6, 3.8), 9.0, 0.95, 5, S, G, K,
                    lit_fn=lambda i: i in (1, 4))
        # snow on mid-tier setback ledge (top z=8.8 around upper tower)
        for k in range(3):
            xx = s * (12.1 + (k % 2) * 1.3)
            yy = -7.5 + k * 7.2
            clump(objs, "Mid tier ledge snow", (xx, yy, 8.95), (1.3, 2.1, 0.38), I, seed=600 + k + (20 if s > 0 else 0), subdiv=2, jitter=0.2)
        # mid tier corner turret / buttress post
        bbox(objs, "Mid tier corner post", (s * 14.5, 11.9, 5.1), (1.7, 1.7, 7.6), A, 0.16)
        cyl(objs, "Corner post lamp", (s * 14.5, 12.85, 7.4), 0.2, 0.4, K, axis='Y', verts=10)

    # ---------------------------------------------------------------- upper command tower (roof z=13.6)
    bbox(objs, "Command tower", (0, 0.0, 11.2), (21.4, 17.6, 4.8), A, 0.3, segments=2)
    bbox(objs, "Tower roof plate", (0, 0.0, 13.72), (22.4, 18.6, 0.5), S, 0.12)
    bbox(objs, "Tower base trim", (0, 0.0, 9.1), (22.2, 18.4, 0.6), S, 0.1)
    # wrap-around bridge windows
    window_band(objs, "Tower bridge window", 'X', 8.8, 1, (0, 11.65), 16.6, 1.75, 8, S, G, W,
                lit_fn=lambda i: i in (0, 1, 3, 4, 6, 7))
    window_band(objs, "Tower side bridge window", 'Y', 10.7, 1, (0, 11.65), 11.0, 1.65, 5, S, G, W,
                lit_fn=lambda i: i in (1, 2, 4))
    window_band(objs, "Tower side bridge window", 'Y', -10.7, -1, (0, 11.65), 11.0, 1.65, 5, S, G, K,
                lit_fn=lambda i: i in (0, 2, 3))
    for s in (-1, 1):
        panel_seams_y(objs, "Tower side seam", -7.5, 7.5, s * 10.7, 9.4, 10.5, 3, 1, S, normal_sign=s, thick=0.13)
        bbox(objs, "Tower corner rib", (s * 10.55, 8.65, 11.2), (0.65, 0.65, 4.6), S, 0.1)
        bbox(objs, "Tower front corner rib", (s * 10.55, 8.65, 11.2), (0.65, 0.65, 4.6), S, 0.1)
        # roof snow drifts
        for k in range(2):
            clump(objs, "Tower roof snow", (s * (8.6 - k * 1.8), -7.2 + k * 2.0, 14.05), (1.5, 1.9, 0.36), I,
                  seed=650 + k + (20 if s > 0 else 0), subdiv=2, jitter=0.2)
        # roof floodlight / beacon flood pods
        bbox(objs, "Tower roof light base", (s * 9.2, 6.2, 14.15), (0.9, 0.9, 0.45), S, 0.08)
        bbox(objs, "Tower roof light lens", (s * 9.2, 6.2, 14.42), (0.62, 0.62, 0.16), K, 0.03)
        # gutter pipes
        rod(objs, "Tower drain pipe", (s * 10.75, 8.0, 9.2), (s * 10.75, 8.0, 13.7), 0.13, S, verts=8)

    # roof equipment on the upper tower roof (z=13.97 top of plate), keeping clear of beacon at (0, +5)
    bbox(objs, "Roof HVAC unit", (-6.6, -4.8, 14.65), (4.2, 3.2, 1.35), A, 0.16)
    bbox(objs, "Roof HVAC grille", (-6.6, -4.8, 15.36), (3.2, 2.2, 0.14), S, 0.04)
    for k in range(4):
        bbox(objs, "Roof HVAC vent slat", (-6.6, -5.8 + k * 0.62, 15.46), (2.8, 0.28, 0.1), S, 0.02)
    bbox(objs, "Roof generator", (6.7, -5.2, 14.55), (3.6, 2.8, 1.15), A, 0.14)
    cyl(objs, "Roof exhaust stack", (7.9, -6.0, 15.45), 0.42, 1.8, S, verts=10)
    cyl(objs, "Roof exhaust cap", (7.9, -6.0, 16.4), 0.62, 0.22, A, verts=10)
    clump(objs, "Stack snow cap", (7.9, -6.0, 16.62), (0.62, 0.62, 0.22), I, seed=681, subdiv=1, jitter=0.15)
    # satcom radome
    cyl(objs, "Roof satcom pedestal", (6.8, 0.6, 14.4), 1.25, 0.85, S, verts=12)
    clump(objs, "Roof satcom radome", (6.8, 0.6, 15.45), (1.32, 1.32, 1.22), I, seed=685, subdiv=2, jitter=0.03)
    # search radar pedestal + rotating bar (back-left roof)
    bbox(objs, "Radar pedestal", (-3.2, -6.4, 14.45), (1.5, 1.5, 1.0), A, 0.1)
    lattice_mast(objs, "Radar mast", -3.2, -6.4, 14.95, 17.2, 0.48, S, levels=3, leg=0.07, brace=0.04, taper=0.62)
    bbox(objs, "Search radar bar", (-3.2, -6.4, 17.45), (5.2, 0.36, 0.58), A, 0.12)
    bbox(objs, "Search radar hub", (-3.2, -6.4, 17.2), (0.55, 0.55, 0.55), S, 0.08)
    for sx in (-2.0, 2.0):
        bbox(objs, "Radar bar end cap", (-3.2 + sx, -6.4, 17.45), (0.35, 0.44, 0.7), S, 0.06)
    # parabolic comms dish on the back-right roof facing forward
    cyl(objs, "Dish pedestal", (3.4, -5.6, 14.5), 0.75, 1.0, S, verts=10)
    dish(objs, "Comms dish", (3.4, -4.8, 15.9), 1.9, 0.85, A, S, rot=(math.radians(-58), 0, 0))
    # antenna whips & cable trays on the roof
    for sx, sy, h in ((-8.8, -7.0, 2.6), (-7.8, -7.4, 2.0), (8.9, 6.9, 1.5)):
        rod(objs, "Roof whip antenna", (sx, sy, 13.97), (sx * 1.02, sy * 0.98, 13.97 + h), 0.055, S, verts=6, radius2=0.016)
    for k in range(3):
        bbox(objs, "Roof cable tray", (-1.2 + k * 0.7, -2.0, 14.05), (0.4, 8.0, 0.18), S, 0.04)
    # roof access hatch with rail
    bbox(objs, "Roof access hatch", (8.4, 3.6, 14.2), (1.9, 1.9, 0.45), A, 0.1)
    bbox(objs, "Roof hatch snow", (8.4, 3.6, 14.48), (1.5, 1.5, 0.2), I, 0.08)

    # ---------------------------------------------------------------- integrated gold command beacon
    beacon_assembly(objs, "Command beacon", BEACON_X, BEACON_Y, 13.97, 19.55, 20.82,
                    pedestal_mat=A, mast_mat=S, housing_mat=A, lamp_mat=GOLD,
                    lamp_r=0.98, halo_r=1.85, mast_half=0.95, flood_mat=K)
    beacon_beam(objs, "Command beacon", BEACON_X, BEACON_Y, BEAM_START_Z, BEAM_TOP_Z, GOLD)

    # plinth deck details: bollards, snow drifts, crates, front rail
    for s in (-1, 1):
        railing(objs, "Plaza rail", (s * 8.0, 22.3, -9.0), (s * 18.0, 22.3, -9.0), 1.25, 4, S, 0.06)
        for k in range(3):
            bbox(objs, "Deck cargo crate", (s * (10.5 + k * 2.3), 20.0, -8.35), (1.9, 2.0, 1.3), A, 0.12)
            clump(objs, "Crate snow", (s * (10.5 + k * 2.3), 20.0, -7.58), (0.95, 1.0, 0.22), I, seed=700 + k + (10 if s > 0 else 0), subdiv=1, jitter=0.2)
    for k in range(3):
        clump(objs, "Plaza snow pile", (-3.0 + k * 3.0, 13.2, -8.85), (1.7, 1.0, 0.55), I, seed=720 + k, subdiv=2, jitter=0.22)

    finish_target(objs, "IceboundFortress", FORTRESS, MODELS, SRC)


def build_debris():
    reset_scene()
    M = make_materials()
    C, A, S, I, G, W, K, GOLD = (M['Arctic_Concrete'], M['Arctic_Armor'], M['Arctic_Steel'], M['Arctic_Ice'],
                                  M['Arctic_Glass'], M['Arctic_Emit_Warm'], M['Arctic_Emit_Cool'], M['Emit_Gold'])
    pieces = []
    # ice-encrusted concrete sea-wall slabs / plinth chunks
    debris_slab(pieces, "Sea wall slab", (-17.0, -6.0, 2.5), (11.0, 6.0, 2.4), C, rot=(0.22, -0.25, 0.3), edge_mat=I, rebar_mat=S, seed=11)
    debris_slab(pieces, "Plinth slab", (14.0, 4.0, 1.8), (9.5, 7.0, 2.2), C, rot=(-0.2, 0.3, -0.35), edge_mat=I, rebar_mat=S, seed=12)
    debris_slab(pieces, "Concrete block", (3.0, -12.0, 5.0), (6.5, 4.5, 3.6), C, rot=(0.35, 0.1, 0.5), edge_mat=A, rebar_mat=S, seed=13)
    debris_slab(pieces, "Bastion slab", (-24.0, 6.5, 4.0), (5.2, 4.2, 5.8), A, rot=(0.25, -0.3, 0.2), edge_mat=S, rebar_mat=S, seed=14)
    debris_slab(pieces, "Armor plate", (22.5, -9.0, 3.2), (7.6, 5.2, 0.85), A, rot=(0.5, 0.35, -0.25), edge_mat=S, seed=15)
    debris_slab(pieces, "Armor plate 2", (-6.5, 11.5, 4.2), (6.0, 4.0, 0.8), A, rot=(-0.3, 0.4, 0.55), edge_mat=S, seed=16)
    # ice shelf chunks + snow clumps
    for i, (x, y, z, sc) in enumerate([(-27.0, -12.0, 3.0, (4.6, 4.0, 3.2)), (26.0, 11.0, 1.5, (4.2, 3.6, 2.8)),
                                       (8.0, -4.0, 8.5, (3.0, 2.6, 2.2)), (-11.0, 14.0, 0.5, (3.4, 2.8, 2.0)),
                                       (0.5, 18.0, -1.5, (4.0, 2.6, 1.9))]):
        clump(pieces, "Ice chunk", (x, y, z), sc, I, seed=30 + i, subdiv=2, jitter=0.3)
        clump(pieces, "Snow clump", (x + 1.2, y - 0.8, z + sc[2] * 0.6), (sc[0] * 0.45, sc[1] * 0.45, sc[2] * 0.4), I, seed=60 + i, subdiv=1, jitter=0.25)
    # torn steel truss / gate frame / girder pieces
    rod(pieces, "Twisted girder", (-9.0, -1.0, 9.0), (-2.0, 3.0, 12.5), 0.38, S, verts=8)
    rod(pieces, "Twisted girder 2", (-2.0, 3.0, 12.5), (1.5, 2.0, 10.0), 0.28, S, verts=8)
    bbox(pieces, "Girder bracket", (-4.5, 1.6, 9.8), (1.6, 1.4, 1.2), S, 0.12, rot=(0.3, 0.2, 0.5))
    # gate leaf wreck
    debris_slab(pieces, "Gate wreck", (6.5, 12.5, 2.8), (3.8, 0.7, 6.2), A, rot=(0.55, 0.25, -0.2), edge_mat=S, seed=17)
    for k in range(2):
        bbox(pieces, "Gate rib wreck", (6.3 + k * 0.8, 12.9, 2.2 + k * 1.6), (3.4, 0.2, 0.36), S, 0.05, rot=(0.55, 0.25, -0.2))
    # cupola / radar / antenna wreck
    bbox(pieces, "Radar bar wreck", (10.0, -2.0, 10.5), (4.6, 0.34, 0.5), A, 0.1, rot=(0.4, 0.3, 0.65))
    cyl(pieces, "Cupola cap wreck", (-14.0, 2.0, 9.5), 1.8, 0.55, A, verts=10, radius2=1.3, rot=(0.5, 0.2, 0.3))
    rod(pieces, "Antenna mast wreck", (1.0, -4.0, 8.0), (3.6, -6.8, 14.5), 0.16, S, verts=8)
    rod(pieces, "Antenna yard wreck", (2.2, -5.2, 11.5), (6.0, -4.4, 10.8), 0.09, S, verts=6)
    # beacon lamp + halo wreck (gold)
    cyl(pieces, "Beacon lamp wreck", (-2.5, 5.5, 11.0), 0.7, 1.15, GOLD, verts=10, rot=(0.5, 0.35, 0.2))
    cyl(pieces, "Beacon halo wreck", (-1.9, 5.0, 10.4), 1.25, 0.14, GOLD, verts=12, rot=(0.5, 0.35, 0.2))
    bbox(pieces, "Beacon housing wreck", (-3.0, 6.4, 10.2), (1.2, 1.0, 0.7), A, 0.1, rot=(0.5, 0.2, 0.4))
    # lit window / glass shards + warm lamp debris
    debris_slab(pieces, "Window frame wreck", (-19.0, -13.0, 7.0), (4.8, 0.4, 1.6), S, rot=(0.2, 0.5, -0.3), edge_mat=G, seed=18)
    bbox(pieces, "Warm lamp debris", (19.0, 1.0, 7.5), (0.5, 0.5, 0.5), W, 0.06, rot=(0.4, 0.3, 0.2))
    bbox(pieces, "Cool lamp debris", (-21.0, -4.0, 6.2), (0.42, 0.42, 0.42), K, 0.05, rot=(0.3, 0.4, 0.3))
    finish_debris(pieces, "IceboundFortressDebris", DEBRIS, MODELS, SRC)


if __name__ == "__main__":
    build_fortress()
    build_debris()
