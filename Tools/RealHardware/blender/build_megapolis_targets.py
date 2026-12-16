"""Builds the Megapolis Atoll Offshore Command Citadel target + authored destruction debris (Phase 2).

Run: blender --background --python Tools/RealHardware/blender/build_megapolis_targets.py
Outputs:
  Assets/Game/Content/Hardware/Megapolis/Models/Targets/OffshoreCommandCitadel.fbx
  Assets/Game/Content/Hardware/Megapolis/Models/Targets/OffshoreCommandCitadelDebris.fbx
  D:\\RocketHardware\\source\\Megapolis\\OffshoreCommandCitadel.blend + OffshoreCommandCitadelDebris.blend

Design: fortified offshore platform/citadel on a caisson podium: layered concrete/steel podium decks with
railings and cargo, armored side bastions with defensive emplacements, a stepped command tower with curtain-
wall mullions and lit window bands, circular helipad (Blender -X -> Unity +X), aft bridge-link truss stub and
a right-side skybridge link, roof mechanical/radar/satcom arrays, and an integrated gold command beacon at
the front-center roof (Blender y=+5 -> Unity local z=-5) readable against the dusk skyline.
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

STAGE = "Megapolis"
MODELS, SRC = stage_paths(STAGE)
FORTRESS = "OffshoreCommandCitadel"
DEBRIS = "OffshoreCommandCitadelDebris"


def make_materials():
    m = {}
    m['Megapolis_Concrete'] = material('Megapolis_Concrete', (0.30, 0.33, 0.38), 0.05, 0.72)
    m['Megapolis_Armor'] = material('Megapolis_Armor', (0.12, 0.16, 0.24), 0.38, 0.48)
    m['Megapolis_DeckSteel'] = material('Megapolis_DeckSteel', (0.34, 0.38, 0.44), 0.72, 0.36)
    m['Megapolis_DarkSteel'] = material('Megapolis_DarkSteel', (0.075, 0.085, 0.105), 0.82, 0.34)
    m['Megapolis_Glass'] = material('Megapolis_Glass', (0.035, 0.06, 0.10), 0.42, 0.08)
    m['Megapolis_Emit_Warm'] = material('Megapolis_Emit_Warm', (0.55, 0.30, 0.09), 0.0, 0.4, (1.0, 0.62, 0.26), 4.0)
    m['Megapolis_Emit_Cool'] = material('Megapolis_Emit_Cool', (0.18, 0.42, 0.54), 0.0, 0.4, (0.36, 0.82, 1.0), 4.2)
    m['Emit_Gold'] = material('Emit_Gold', (0.62, 0.34, 0.06), 0.0, 0.4, (1.0, 0.52, 0.10), 4.0)
    return m


def build_citadel():
    reset_scene()
    M = make_materials()
    C, A, D, S, G, W, K, GOLD = (M['Megapolis_Concrete'], M['Megapolis_Armor'], M['Megapolis_DeckSteel'],
                                  M['Megapolis_DarkSteel'], M['Megapolis_Glass'], M['Megapolis_Emit_Warm'],
                                  M['Megapolis_Emit_Cool'], M['Emit_Gold'])
    objs = []
    rnd = random.Random(33)

    # ---------------------------------------------------------------- caisson hull, pontoons, podium decks
    hull_pts = [(-31.0, 21.8), (-27.8, 23.6), (27.8, 23.6), (31.0, 21.8), (33.8, 17.6), (33.8, -17.6),
                (31.0, -21.8), (27.8, -23.6), (-27.8, -23.6), (-31.0, -21.8), (-33.8, -17.6), (-33.8, 17.6)]
    objs.append(extrude_xy("Caisson hull", hull_pts, 6.4, -17.3, C, bevel=0.3))
    bbox(objs, "Hull steel belt", (0, 0, -14.45), (66.6, 46.2, 0.62), S, 0.12)
    bbox(objs, "Hull boot stripe", (0, 0, -20.2), (66.2, 45.6, 0.8), A, 0.14)
    panel_seams_x(objs, "Hull seam", -27.0, 27.0, 23.6, -20.2, -14.5, 9, 2, S, normal_sign=1, thick=0.16)
    bolts(objs, "Hull bolts", (-26.0, 24.3, -16.8), (26.0, 24.3, -16.8), 18, S, 0.2)
    for s in (-1, 1):
        panel_seams_y(objs, "Hull side seam", -18.5, 19.0, s * 33.8, -20.2, -14.5, 9, 2, S, normal_sign=s, thick=0.16)
        bolts(objs, "Hull side bolts", (s * 34.5, -17.5, -16.8), (s * 34.5, 17.5, -16.8), 14, S, 0.2)
        # caisson pontoon legs + steel fender frames
        for i, py in enumerate((-15.5, 15.5)):
            bbox(objs, "Caisson pontoon", (s * 29.0, py, -17.6), (7.2, 7.2, 5.8), C, 0.26)
            bbox(objs, "Pontoon fender band", (s * 29.0, py, -16.4), (7.7, 7.7, 0.55), A, 0.1)
            for k in (-1, 1):
                cyl(objs, "Pontoon fender post", (s * 32.9, py + k * 2.3, -17.2), 0.42, 5.2, S, verts=10)
                cyl(objs, "Rubber fender", (s * 33.5, py + k * 2.3, -17.4), 0.55, 1.6, A, verts=10)
        # mooring bollards along the deck edge
        for k in range(4):
            cyl(objs, "Deck bollard", (s * 32.4, -13.5 + k * 8.6, -9.1), 0.36, 1.1, S, verts=10)
            cyl(objs, "Deck bollard cap", (s * 32.4, -13.5 + k * 8.6, -8.5), 0.52, 0.2, S, verts=10)

    # mid podium deck (concrete + steel deck plating)
    mid_pts = [(-31.2, 21.2), (-28.4, 22.8), (28.4, 22.8), (31.2, 21.2), (33.4, 17.4), (33.4, -17.4),
               (31.2, -21.2), (28.4, -22.8), (-28.4, -22.8), (-31.2, -21.2), (-33.4, -17.4), (-33.4, 17.4)]
    objs.append(extrude_xy("Mid podium deck", mid_pts, 4.0, -12.2, C, bevel=0.26))
    deck_pts = [(-31.6, 21.2), (-28.8, 22.7), (28.8, 22.7), (31.6, 21.2), (33.0, 17.4), (33.0, -17.4),
                (30.8, -20.9), (28.2, -22.5), (-28.2, -22.5), (-30.8, -20.9), (-33.0, -17.4), (-33.0, 17.4)]
    objs.append(extrude_xy("Main steel deck", deck_pts, 0.42, -10.06, D, bevel=0.08))
    panel_seams_x(objs, "Podium fascia seam", -28.0, 28.0, 22.8, -14.0, -10.3, 10, 1, S, normal_sign=1, thick=0.16)
    # deck edge hazard/dark steel stripes
    for s in (-1, 1):
        bbox(objs, "Deck edge stripe", (s * 31.6, 0.0, -9.82), (1.0, 38.0, 0.10), A, 0.02)
        bbox(objs, "Deck edge stripe front", (0.0, s * 21.4, -9.82), (54.0, 0.9, 0.10), A, 0.02)

    # perimeter deck railings (front, sides, back) with gaps at the aft bridge link
    railing(objs, "Deck rail front", (-31.0, 22.05, -9.85), (31.0, 22.05, -9.85), 1.25, 22, D, 0.065)
    railing(objs, "Deck rail left", (-32.6, -21.2, -9.85), (-32.6, 21.2, -9.85), 1.25, 20, D, 0.065)
    railing(objs, "Deck rail right", (32.6, -21.2, -9.85), (32.6, 21.2, -9.85), 1.25, 20, D, 0.065)
    railing(objs, "Deck rail back L", (-30.4, -21.9, -9.85), (-6.2, -21.9, -9.85), 1.25, 12, D, 0.065)
    railing(objs, "Deck rail back R", (6.2, -21.9, -9.85), (30.4, -21.9, -9.85), 1.25, 12, D, 0.065)
    # deck lights along the rail
    for s in (-1, 1):
        for k in range(5):
            xx = s * (8.0 + k * 5.4)
            bbox(objs, "Deck rail lamp base", (xx, 22.0, -9.2), (0.36, 0.36, 0.7), S, 0.05)
            bbox(objs, "Deck rail lamp lens", (xx, 22.0, -8.78), (0.26, 0.26, 0.26), W if k % 2 == 0 else K, 0.04)

    # deck cargo / mechanical clutter along the front apron (kept out of the gate centre)
    crate_specs = [
        (-23.6, 17.8, -8.85, 3.2, 2.2, 2.4, W), (-19.8, 19.0, -8.85, 2.6, 2.2, 2.4, D), (-16.2, 17.4, -8.55, 2.6, 2.4, 1.8, A),
        (17.6, 18.2, -8.85, 2.8, 2.4, 2.4, D), (21.0, 17.4, -8.85, 3.0, 2.2, 2.4, A), (25.0, 18.8, -8.85, 2.4, 2.2, 2.4, W),
        (-24.0, -18.6, -8.5, 3.4, 2.6, 3.0, D), (24.0, -18.8, -8.5, 3.4, 2.6, 3.0, A),
    ]
    for i, (x, y, z, sx, sy, sz, mat) in enumerate(crate_specs):
        bbox(objs, "Deck cargo container", (x, y, z), (sx, sy, sz), mat, 0.12)
        for k in range(3):
            bbox(objs, "Container rib", (x - sx * 0.32 + k * sx * 0.32, y, z), (0.18, sy + 0.12, sz + 0.1), S, 0.04)
        bbox(objs, "Container latch", (x, y + sy * 0.5 + 0.05, z), (0.4, 0.12, 0.5), S, 0.04)
    # fuel / water tanks and deck crane on the back deck corners
    for s in (-1, 1):
        cyl(objs, "Deck tank", (s * 14.6, -18.6, -8.15), 1.65, 3.9, A, axis='X', verts=12)
        for k in (-1, 1):
            cyl(objs, "Tank band", (s * 14.6 + k * 1.3, -18.6, -8.15), 1.72, 0.28, S, axis='X', verts=12)
        bbox(objs, "Tank saddle", (s * 14.6, -18.6, -9.4), (4.4, 2.8, 0.8), S, 0.1)
    # davit crane on the front-right deck
    cyl(objs, "Deck crane pedestal", (27.6, 14.2, -8.6), 0.8, 2.8, A, verts=10)
    rod(objs, "Deck crane boom", (27.6, 14.2, -7.2), (23.2, 18.6, -3.0), 0.32, S, verts=8, radius2=0.2)
    rod(objs, "Deck crane cable", (23.2, 18.6, -3.0), (23.2, 18.6, -7.6), 0.06, D, verts=6)
    bbox(objs, "Deck crane hook block", (23.2, 18.6, -7.8), (0.7, 0.7, 0.6), S, 0.08)
    cyl(objs, "Deck crane winch", (27.6, 14.2, -8.1), 0.55, 1.2, S, axis='X', verts=10)

    # ---------------------------------------------------------------- side bastions (x = +-27.2)
    for s in (-1, 1):
        bx = s * 27.2
        bbox(objs, "Bastion lower", (bx, -1.4, -3.75), (13.4, 37.4, 12.5), C, 0.32)
        bbox(objs, "Bastion upper", (bx, -1.4, 3.7), (12.6, 36.6, 6.2), A, 0.32, segments=2)
        bbox(objs, "Bastion belt", (bx, -1.4, 6.95), (13.2, 37.2, 0.55), S, 0.1)
        bbox(objs, "Bastion roof deck", (bx, -1.4, 7.05), (12.0, 35.4, 0.35), D, 0.08)
        # steel armor ribs + seams
        for k in range(7):
            yy = -16.8 + k * 5.1
            bbox(objs, "Bastion rib", (bx + s * 6.42, yy, 2.0), (0.5, 0.44, 10.2), S, 0.08)
        panel_seams_x(objs, "Bastion front seam", bx - 6.0, bx + 6.0, 17.3, -9.6, -1.4, 3, 2, S, normal_sign=1, thick=0.13)
        bolts(objs, "Bastion front bolts", (bx - 5.2, 17.72, -8.4), (bx + 5.2, 17.72, -8.4), 7, S, 0.17)
        # windows: front + side warm/cool bands
        window_band(objs, "Bastion front window", 'X', 17.3, 1, (bx, 3.0), 8.4, 1.55, 5, S, G, W, lit_fn=lambda i: i in (0, 2, 3))
        window_band(objs, "Bastion side window", 'Y', s * 33.3, s, (-1.4, 2.4), 15.4, 1.65, 8, S, G, W, lit_fn=lambda i: i in (1, 2, 4, 6, 7))
        window_band(objs, "Bastion side low window", 'Y', s * 33.3, s, (-1.4, -5.2), 12.6, 1.25, 7, S, G, K, lit_fn=lambda i: i in (0, 3, 5))
        # roof parapet + railing
        for e in (-1, 1):
            bbox(objs, "Bastion parapet front", (bx, -1.4 + e * 18.0, 7.75), (13.0, 1.0, 1.25), A, 0.14)
            bbox(objs, "Bastion parapet side", (bx + e * 6.1, -1.4, 7.75), (1.0, 35.4, 1.25), A, 0.14)
        railing_rect(objs, "Bastion roof rail", bx - 5.5, bx + 5.5, -17.0, 14.2, 7.24, 1.05, D, spacing=4.0)
        # roof mechanical units
        bbox(objs, "Bastion HVAC", (bx + s * 1.8, 12.2, 7.85), (4.0, 3.4, 1.25), A, 0.14)
        bbox(objs, "Bastion HVAC grille", (bx + s * 1.8, 12.2, 8.5), (3.1, 2.5, 0.12), S, 0.04)
        cyl(objs, "Bastion vent stack", (bx - s * 2.6, 11.0, 8.3), 0.55, 2.2, S, verts=10)
        cyl(objs, "Bastion vent cap", (bx - s * 2.6, 11.0, 9.45), 0.8, 0.25, A, verts=10)
        rod(objs, "Bastion drain pipe", (bx + s * 6.4, 7.0, -9.7), (bx + s * 6.4, 7.0, 6.8), 0.15, S, verts=8)
        # defensive CIWS emplacement on the front roof corner (barrels angled up/forward)
        cx, cy = bx + s * 1.2, 5.6
        cyl(objs, "CIWS pedestal", (cx, cy, 7.9), 1.3, 1.3, A, verts=12)
        cyl(objs, "CIWS mount", (cx, cy, 8.75), 0.95, 0.95, S, verts=12)
        bbox(objs, "CIWS housing", (cx, cy + 0.1, 9.55), (1.7, 2.0, 1.25), A, 0.16, rot=(math.radians(-18), 0, 0))
        for k in (-1, 1):
            rod(objs, "CIWS barrel", (cx + k * 0.32, cy + 0.85, 9.7), (cx + k * 0.32, cy + 3.35, 11.1), 0.12, S, verts=8)
        bbox(objs, "CIWS sensor", (cx, cy - 0.5, 10.35), (0.55, 0.55, 0.55), K, 0.06)
        # back corner comms antenna
        lattice_mast(objs, "Bastion antenna mast", bx - s * 2.8, -15.8, 7.25, 12.4, 0.6, S, levels=3, leg=0.07, brace=0.04, taper=0.55)
        rod(objs, "Bastion antenna yard", (bx - s * 4.0, -15.8, 11.4), (bx - s * 1.6, -15.8, 11.4), 0.055, S, verts=6)
        rod(objs, "Bastion antenna whip", (bx - s * 2.8, -15.8, 12.4), (bx - s * 2.8, -15.8, 14.2), 0.05, S, verts=6, radius2=0.016)

    # helipad on the left bastion roof (Blender -X -> Unity +X)
    hx, hy, hz = -27.2, -3.4, 7.3
    cyl(objs, "Helipad deck", (hx, hy, hz), 4.75, 0.42, D, verts=24)
    cyl(objs, "Helipad rim", (hx, hy, hz + 0.06), 5.0, 0.24, A, verts=24)
    cyl(objs, "Helipad support skirt", (hx, hy, hz - 0.5), 3.6, 0.8, S, verts=16)
    # H marking (two bars + crossbar) in deck steel
    bbox(objs, "Helipad H bar", (hx - 0.95, hy, hz + 0.24), (0.55, 3.4, 0.08), S, 0.02)
    bbox(objs, "Helipad H bar", (hx + 0.95, hy, hz + 0.24), (0.55, 3.4, 0.08), S, 0.02)
    bbox(objs, "Helipad H crossbar", (hx, hy, hz + 0.24), (1.9, 0.55, 0.08), W, 0.02)
    # perimeter marker lights alternating warm/cool
    for k in range(10):
        a = k * math.tau / 10
        px, py = hx + math.cos(a) * 4.55, hy + math.sin(a) * 4.55
        bbox(objs, "Helipad light housing", (px, py, hz + 0.16), (0.42, 0.42, 0.26), S, 0.05)
        bbox(objs, "Helipad light lens", (px, py, hz + 0.32), (0.28, 0.28, 0.14), W if k % 2 == 0 else K, 0.04)
    # safety net struts around the rim
    for k in range(8):
        a = k * math.tau / 8 + 0.2
        rod(objs, "Helipad net strut", (hx + math.cos(a) * 4.9, hy + math.sin(a) * 4.9, hz - 0.2),
            (hx + math.cos(a) * 5.35, hy + math.sin(a) * 5.35, hz + 0.35), 0.07, S, verts=6)

    # right bastion roof defensive emplacement + radar dish (asymmetric counterpart)
    cyl(objs, "Right bastion emplacement", (27.4, -4.2, 7.7), 1.9, 1.2, A, verts=12)
    bbox(objs, "Right bastion turret", (27.4, -4.0, 8.7), (2.5, 2.7, 1.4), A, 0.18, rot=(math.radians(-10), 0, 0))
    for k in (-1, 1):
        rod(objs, "Right bastion gun barrel", (27.4 + k * 0.4, -2.7, 8.8), (27.4 + k * 0.4, -0.1, 9.75), 0.13, S, verts=8)
    cyl(objs, "Right bastion radar pedestal", (27.0, -10.2, 7.85), 0.75, 1.25, S, verts=10)
    bbox(objs, "Right bastion radar bar", (27.0, -10.2, 9.05), (4.4, 0.34, 0.52), A, 0.12, rot=(0, 0, 0.2))
    bbox(objs, "Right bastion radar hub", (27.0, -10.2, 8.72), (0.5, 0.5, 0.5), S, 0.08)

    # ---------------------------------------------------------------- central command tower (stepped)
    # lower tier: z -10.2 .. -2.2 (concrete, x +-14.2, y -10.8..11.6)
    bbox(objs, "Tower lower tier", (0, 0.4, -6.2), (28.4, 22.4, 8.0), C, 0.34, segments=2)
    bbox(objs, "Tower lower belt", (0, 0.4, -2.45), (29.4, 23.4, 0.62), S, 0.12)
    panel_seams_x(objs, "Tower lower seam", -12.6, 12.6, 11.6, -9.8, -2.8, 6, 2, S, normal_sign=1, thick=0.14)
    for s in (-1, 1):
        panel_seams_y(objs, "Tower lower side seam", -9.4, 10.4, s * 14.2, -9.8, -2.8, 4, 2, S, normal_sign=s, thick=0.14)
        # lower tier window bands (front + sides)
        window_band(objs, "Tower lower front window", 'X', 11.6, 1, (s * 8.6, -5.7), 7.2, 1.75, 5, S, G, W, lit_fn=lambda i: (i + (1 if s > 0 else 0)) % 2 == 0)
        window_band(objs, "Tower lower side window", 'Y', s * 14.2, s, (0.6, -5.7), 13.0, 1.75, 6, S, G, K, lit_fn=lambda i: i in (0, 2, 3, 5))
        bbox(objs, "Tower lower corner rib", (s * 14.0, 11.4, -6.2), (0.8, 0.8, 7.8), S, 0.1)
        bolts(objs, "Tower lower bolts", (s * 12.2, 11.82, -3.4), (s * 1.9, 11.82, -3.4), 5, S, 0.16)
        # front entrance portal at tower base (armored door)
        bbox(objs, "Tower entrance frame", (s * 2.6, 11.95, -7.3), (0.9, 0.9, 5.6), S, 0.1)
    bbox(objs, "Tower entrance lintel", (0, 11.95, -4.5), (6.2, 1.0, 0.9), S, 0.1)
    for s in (-1, 1):
        bbox(objs, "Tower entrance door", (s * 1.1, 12.05, -7.4), (2.0, 0.36, 4.6), A, 0.12)
        bbox(objs, "Tower entrance lamp", (s * 2.6, 12.5, -5.4), (0.42, 0.14, 0.42), W, 0.05)
        bbox(objs, "Tower entrance step", (s * 2.6, 12.9, -9.7), (3.0, 1.5, 0.42), C, 0.08)

    # mid tier: z -2.2 .. +5.2 (armor, x +-11.8, y -8.4..9.6)
    bbox(objs, "Tower mid tier", (0, 0.6, 1.5), (23.6, 18.0, 7.4), A, 0.32, segments=2)
    bbox(objs, "Tower mid belt", (0, 0.6, 5.0), (24.6, 19.0, 0.62), S, 0.12)
    bbox(objs, "Tower mid balcony", (0, 0.6, -2.1), (25.6, 20.0, 0.4), D, 0.1)
    railing_rect(objs, "Tower mid balcony rail", -12.4, 12.4, -9.1, 10.3, -1.9, 0.95, D, spacing=3.4)
    panel_seams_x(objs, "Tower mid seam", -10.4, 10.4, 9.6, -1.8, 4.7, 5, 2, S, normal_sign=1, thick=0.14)
    for s in (-1, 1):
        panel_seams_y(objs, "Tower mid side seam", -7.6, 8.8, s * 11.8, -1.8, 4.7, 4, 2, S, normal_sign=s, thick=0.14)
        # facade mullions (tall thin dark steel fins)
        for k in range(7):
            xx = s * (2.6 + k * 1.45)
            bbox(objs, "Tower mid mullion", (xx, 9.88, 1.4), (0.24, 0.42, 7.0), S, 0.05)
        for k in range(6):
            yy = -7.2 + k * 3.1
            bbox(objs, "Tower mid side mullion", (s * 12.05, yy, 1.4), (0.42, 0.24, 7.0), S, 0.05)
        # curtain-wall lit window ribbons (warm + cool alternating)
        window_band(objs, "Tower mid front ribbon", 'X', 9.6, 1, (s * 6.2, 1.4), 8.6, 5.2, 7, S, G, W, lit_fn=lambda i: i in (0, 2, 3, 5, 6))
        window_band(objs, "Tower mid side ribbon", 'Y', s * 11.8, s, (0.6, 1.4), 14.8, 5.2, 10, S, G, K, lit_fn=lambda i: i in (0, 2, 3, 6, 7, 9))
        bbox(objs, "Tower mid corner fin", (s * 11.55, 9.35, 1.5), (0.75, 0.75, 7.4), A, 0.1)

    # upper tier: z 5.2 .. 9.4 (x +-9.2, y -7.2..7.6)
    bbox(objs, "Tower upper tier", (0, 0.2, 7.3), (18.4, 14.8, 4.2), C, 0.28)
    bbox(objs, "Tower upper trim", (0, 0.2, 5.35), (19.2, 15.6, 0.42), S, 0.08)
    for s in (-1, 1):
        window_band(objs, "Tower upper front window", 'X', 7.6, 1, (s * 4.5, 7.5), 6.0, 1.85, 4, S, G, W, lit_fn=lambda i: (i + (1 if s > 0 else 0)) % 2 == 0)
        window_band(objs, "Tower upper side window", 'Y', s * 9.2, s, (0.2, 7.5), 9.6, 1.85, 5, S, G, K, lit_fn=lambda i: i in (1, 2, 4))

    # bridge deck: z 9.4 .. 12.2 (x +-11.4, y -8.2..9.0) with wrap-around lit bridge windows
    bbox(objs, "Bridge deck", (0, 0.4, 10.8), (22.8, 17.2, 2.8), A, 0.3, segments=2)
    bbox(objs, "Bridge roof plate", (0, 0.4, 12.36), (24.4, 18.8, 0.55), D, 0.12)
    bbox(objs, "Bridge base trim", (0, 0.4, 9.55), (23.6, 18.0, 0.4), S, 0.08)
    window_band(objs, "Bridge front window", 'X', 9.0, 1, (0, 10.85), 19.4, 1.65, 10, S, G, W, lit_fn=lambda i: i not in (0, 9) and i % 3 != 2)
    window_band(objs, "Bridge side window", 'Y', 11.4, 1, (0.4, 10.85), 14.4, 1.65, 7, S, G, W, lit_fn=lambda i: i in (0, 1, 3, 4, 6))
    window_band(objs, "Bridge side window", 'Y', -11.4, -1, (0.4, 10.85), 14.4, 1.65, 7, S, G, K, lit_fn=lambda i: i in (0, 2, 3, 5))
    window_band(objs, "Bridge rear window", 'X', -8.2, -1, (0, 10.85), 17.0, 1.55, 9, S, G, K, lit_fn=lambda i: i in (1, 2, 4, 6, 7))
    for s in (-1, 1):
        bbox(objs, "Bridge corner pillar", (s * 11.35, 8.95, 10.8), (0.85, 0.85, 2.8), A, 0.1)
        bbox(objs, "Bridge corner pillar", (s * 11.35, -8.15, 10.8), (0.85, 0.85, 2.8), A, 0.1)
        # roof-edge safety rail
        railing(objs, "Bridge roof rail", (s * 11.6, -8.8, 12.64), (s * 11.6, 9.6, 12.64), 0.95, 6, D, 0.055)

    # roof equipment on the bridge roof (top z = 12.64), clear of the beacon at (0, +5)
    # radar / sensor mast at back-center
    bbox(objs, "Roof radar pedestal", (-5.2, -5.0, 13.3), (1.8, 1.8, 1.35), A, 0.12)
    lattice_mast(objs, "Roof radar mast", -5.2, -5.0, 13.95, 16.4, 0.52, S, levels=3, leg=0.075, brace=0.042, taper=0.6)
    bbox(objs, "Roof search radar bar", (-5.2, -5.0, 16.72), (5.2, 0.36, 0.55), A, 0.12)
    bbox(objs, "Roof radar hub", (-5.2, -5.0, 16.42), (0.55, 0.55, 0.55), S, 0.08)
    # HVAC + generator + ducts
    bbox(objs, "Roof HVAC", (6.2, -4.6, 13.25), (4.4, 3.2, 1.25), A, 0.14)
    for k in range(4):
        bbox(objs, "Roof HVAC slat", (6.2, -5.7 + k * 0.74, 13.94), (3.3, 0.36, 0.14), S, 0.03)
    bbox(objs, "Roof generator", (-7.6, 2.2, 13.15), (3.0, 2.9, 1.05), A, 0.12)
    cyl(objs, "Roof exhaust stack", (-8.4, 2.8, 14.45), 0.5, 1.9, S, verts=10)
    cyl(objs, "Roof exhaust cap", (-8.4, 2.8, 15.45), 0.74, 0.22, A, verts=10)
    for k in range(3):
        bbox(objs, "Roof cable tray", (-2.6 + k * 0.7, -2.2, 12.82), (0.4, 8.4, 0.16), S, 0.04)
    # satcom radome
    cyl(objs, "Roof satcom pedestal", (7.4, 1.6, 13.05), 1.05, 0.8, S, verts=12)
    clump(objs, "Roof satcom radome", (7.4, 1.6, 14.05), (1.25, 1.25, 1.15), D, seed=401, subdiv=2, jitter=0.03)
    # comms dish facing approach
    cyl(objs, "Roof dish pedestal", (4.4, -0.6, 13.05), 0.72, 1.0, S, verts=10)
    dish(objs, "Roof comms dish", (4.4, 0.3, 14.5), 1.75, 0.8, A, S, rot=(math.radians(52), 0, 0))
    # roof whips + railings along back edge
    for sx, sy, h in ((-9.8, -7.2, 2.4), (-8.8, -7.6, 1.8), (9.6, -7.0, 2.2)):
        rod(objs, "Roof whip antenna", (sx, sy, 12.64), (sx * 1.02, sy * 0.98, 12.64 + h), 0.055, S, verts=6, radius2=0.016)
    railing(objs, "Bridge roof back rail", (-9.2, -8.7, 12.64), (9.2, -8.7, 12.64), 0.95, 6, D, 0.055)

    # ---------------------------------------------------------------- bridge links
    # (a) aft bridge-link truss stub off the back of the podium (Blender -Y, within envelope)
    by0, by1 = -21.2, -24.7
    bbox(objs, "Aft link deck", (0.0, (by0 + by1) * 0.5, -8.45), (11.2, abs(by1 - by0) + 0.4, 0.65), D, 0.14)
    bbox(objs, "Aft link curb", (-5.2, (by0 + by1) * 0.5, -7.95), (0.6, abs(by1 - by0), 0.7), C, 0.1)
    bbox(objs, "Aft link curb", (5.2, (by0 + by1) * 0.5, -7.95), (0.6, abs(by1 - by0), 0.7), C, 0.1)
    for s in (-1, 1):
        # steel truss arches along both sides of the link
        px = s * 5.35
        pts = [(px, by0, -8.1), (px, by0 - 0.9, -5.4), (px, (by0 + by1) * 0.5, -4.8), (px, by1 + 0.9, -5.4), (px, by1, -8.1)]
        for i in range(len(pts) - 1):
            rod(objs, "Aft link truss", pts[i], pts[i + 1], 0.22, A, verts=8)
        for i in range(4):
            y = by0 + (by1 - by0) * (i + 0.5) / 4
            top = -5.0 - abs(i - 1.5) * 0.0
            rod(objs, "Aft link truss post", (px, y, -8.1), (px, y, -5.0), 0.12, S, verts=6)
        for i in range(3):
            ya = by0 + (by1 - by0) * i / 3
            yb = by0 + (by1 - by0) * (i + 1) / 3
            rod(objs, "Aft link truss diagonal", (px, ya, -8.1), (px, yb, -5.0), 0.09, S, verts=6)
            rod(objs, "Aft link truss diagonal", (px, yb, -8.1), (px, ya, -5.0), 0.09, S, verts=6)
        # link lamps (warm/cool) on the truss ends
        bbox(objs, "Aft link lamp", (px, by1 + 0.4, -5.2), (0.34, 0.34, 0.34), W if s < 0 else K, 0.05)
        # support pier below the link end
        bbox(objs, "Aft link pier", (s * 4.2, by1 + 0.7, -11.8), (1.4, 1.4, 6.2), C, 0.16)
    bbox(objs, "Aft link pylon", (0.0, by1 + 0.5, -4.9), (1.6, 1.0, 6.4), A, 0.14)
    bbox(objs, "Aft link pylon lamp", (0.0, by1 + 1.05, -2.0), (0.7, 0.16, 0.5), W, 0.05)

    # (b) enclosed skybridge link from the tower mid tier to the right bastion roof (+X in Blender)
    sx0, sx1 = 13.2, 21.2
    bbox(objs, "Skybridge", ((sx0 + sx1) * 0.5, 3.4, 5.8), (abs(sx1 - sx0), 2.6, 2.4), A, 0.14)
    bbox(objs, "Skybridge roof", ((sx0 + sx1) * 0.5, 3.4, 7.05), (abs(sx1 - sx0) + 0.4, 3.0, 0.28), D, 0.08)
    bbox(objs, "Skybridge floor", ((sx0 + sx1) * 0.5, 3.4, 4.55), (abs(sx1 - sx0) + 0.2, 2.8, 0.24), D, 0.08)
    window_band(objs, "Skybridge window", 'X', 4.72, 1, ((sx0 + sx1) * 0.5, 5.85), abs(sx1 - sx0) - 0.8, 1.15, 5, S, G, W, lit_fn=lambda i: i % 2 == 0)
    window_band(objs, "Skybridge window", 'X', 2.08, -1, ((sx0 + sx1) * 0.5, 5.85), abs(sx1 - sx0) - 0.8, 1.15, 5, S, G, K, lit_fn=lambda i: i in (0, 2, 4))
    for sx in (14.2, 17.2, 20.2):
        bbox(objs, "Skybridge rib", (sx, 3.4, 5.8), (0.4, 2.9, 2.5), S, 0.07)
    for s in (-1, 1):
        rod(objs, "Skybridge hanger", (17.2, 3.4 + s * 0.0, 7.2), (17.2, 3.4 + s * 0.6, 9.4), 0.1, S, verts=6)

    # ---------------------------------------------------------------- integrated gold command beacon (front-center roof)
    beacon_assembly(objs, "Command beacon", BEACON_X, BEACON_Y, 12.66, 19.55, 20.82,
                    pedestal_mat=A, mast_mat=S, housing_mat=A, lamp_mat=GOLD,
                    lamp_r=0.98, halo_r=1.9, mast_half=0.98, flood_mat=K)
    beacon_beam(objs, "Command beacon", BEACON_X, BEACON_Y, BEAM_START_Z, BEAM_TOP_Z, GOLD)

    # additional roof/edge details: front balustrade with panel insets on the tower lower ledge
    for s in (-1, 1):
        clump(objs, "Roof AC unit", (s * 9.8, 5.0, 13.0), (1.0, 1.2, 0.55), A, seed=420 + (1 if s > 0 else 0), subdiv=1, jitter=0.2)
        rod(objs, "Tower lightning rod", (s * 10.8, 8.6, 12.64), (s * 10.8, 8.6, 14.6), 0.05, S, verts=6, radius2=0.014)
        # balcony planter / equipment boxes on mid tier
        bbox(objs, "Balcony equipment box", (s * 11.0, -8.0, 0.0), (1.6, 1.8, 1.3), A, 0.12)
        bbox(objs, "Balcony equipment lamp", (s * 11.0, -7.05, 0.35), (0.45, 0.12, 0.25), K, 0.04)

    finish_target(objs, "OffshoreCommandCitadel", FORTRESS, MODELS, SRC)


def build_debris():
    reset_scene()
    M = make_materials()
    C, A, D, S, G, W, K, GOLD = (M['Megapolis_Concrete'], M['Megapolis_Armor'], M['Megapolis_DeckSteel'],
                                  M['Megapolis_DarkSteel'], M['Megapolis_Glass'], M['Megapolis_Emit_Warm'],
                                  M['Megapolis_Emit_Cool'], M['Emit_Gold'])
    pieces = []
    # concrete podium / caisson slabs with steel rebar
    debris_slab(pieces, "Podium slab", (-15.0, 5.0, 1.8), (11.0, 6.4, 2.5), C, rot=(0.25, -0.3, 0.35), edge_mat=D, rebar_mat=S, seed=51)
    debris_slab(pieces, "Caisson block", (14.5, -5.0, 2.2), (9.2, 7.2, 3.2), C, rot=(-0.3, 0.2, -0.4), edge_mat=A, rebar_mat=S, seed=52)
    debris_slab(pieces, "Tower facade slab", (2.5, 12.0, 5.0), (6.8, 1.0, 7.6), A, rot=(0.5, 0.25, -0.2), edge_mat=G, rebar_mat=S, seed=53)
    debris_slab(pieces, "Deck plate chunk", (-21.0, -8.0, 2.6), (7.6, 4.8, 0.9), D, rot=(0.4, -0.35, 0.3), edge_mat=S, seed=54)
    debris_slab(pieces, "Armor plate", (22.5, 7.0, 3.6), (6.2, 4.4, 0.85), A, rot=(-0.3, 0.4, 0.45), edge_mat=S, seed=55)
    # steel truss sections (aft bridge-link wreck)
    for k in range(2):
        rod(pieces, "Truss girder wreck", (-9.0 + k * 1.2, -10.0 + k * 0.8, 5.0), (-2.0 + k * 1.2, -6.0 + k * 0.8, 9.5), 0.2, A, verts=8)
        rod(pieces, "Truss diagonal wreck", (-2.0 + k * 1.2, -6.0 + k * 0.8, 9.5), (2.0 + k * 1.2, -8.0 + k * 0.8, 6.6), 0.16, S, verts=8)
    bbox(pieces, "Truss node plate", (-2.0, -6.0, 9.5), (1.4, 1.2, 1.2), S, 0.1, rot=(0.3, 0.2, 0.4))
    # helipad rim segment + light
    pieces.append(cylinder("Helipad rim wreck", (20.0, -10.0, 4.0), 2.6, 0.34, D, verts=10, rot=(0.5, 0.3, 0.2)))
    bbox(pieces, "Helipad light debris", (21.4, -9.2, 4.9), (0.45, 0.45, 0.4), W, 0.06, rot=(0.3, 0.4, 0.2))
    # container chunk + crates
    debris_slab(pieces, "Container wreck", (-5.0, -14.0, 4.0), (4.6, 4.0, 3.2), A, rot=(0.35, 0.3, 0.5), edge_mat=S, seed=56)
    # radar dish / antenna wreck
    pieces.append(cylinder("Dish wreck", (9.0, 3.0, 10.0), 1.7, 0.8, A, axis='Y', verts=12, radius2=0.8, rot=(0.6, 0.4, 0.3)))
    rod(pieces, "Dish feed wreck", (9.6, 3.6, 10.6), (11.4, 4.6, 12.2), 0.09, S, verts=6)
    rod(pieces, "Antenna mast wreck", (-1.0, -3.0, 8.0), (2.4, -5.6, 13.6), 0.15, S, verts=8)
    rod(pieces, "Antenna yard wreck", (0.6, -4.4, 11.2), (4.4, -3.6, 10.8), 0.09, S, verts=6)
    # gold beacon lamp + halo wreck
    cyl(pieces, "Beacon lamp wreck", (-3.0, 5.4, 11.6), 0.7, 1.15, GOLD, verts=10, rot=(0.5, 0.35, 0.2))
    cyl(pieces, "Beacon halo wreck", (-2.4, 5.0, 10.9), 1.25, 0.14, GOLD, verts=12, rot=(0.5, 0.35, 0.2))
    bbox(pieces, "Beacon housing wreck", (-3.6, 6.4, 10.6), (1.2, 1.0, 0.7), A, 0.1, rot=(0.5, 0.2, 0.4))
    # window frame + lamp shards
    debris_slab(pieces, "Window frame wreck", (-13.0, -13.0, 7.2), (4.8, 0.4, 1.6), S, rot=(0.2, 0.5, -0.3), edge_mat=G, seed=57)
    bbox(pieces, "Warm lamp debris", (15.0, 12.0, 6.0), (0.5, 0.5, 0.5), W, 0.06, rot=(0.4, 0.3, 0.2))
    bbox(pieces, "Cool lamp debris", (-12.0, 12.0, 5.0), (0.42, 0.42, 0.42), K, 0.05, rot=(0.3, 0.4, 0.3))
    finish_debris(pieces, "OffshoreCommandCitadelDebris", DEBRIS, MODELS, SRC)


if __name__ == "__main__":
    build_citadel()
    build_debris()
