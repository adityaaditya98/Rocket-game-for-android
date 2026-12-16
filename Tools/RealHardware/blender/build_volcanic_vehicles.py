"""Builds Blender-authored Volcanic Canyon hardware: Cinder Hauler rockets T0-T3 and heavy industrial crawler/erector launchers T0-T3.
Run: blender --background --python Tools/RealHardware/blender/build_volcanic_vehicles.py [-- rockets|launchers|rocket0..3|launcher0..3]
Coordinates: rockets nose -Y (Unity +Z), tail +Y = 2.97 anchor plane, up +Z. Launchers: forward = -Y, up +Z, ground z=-2.05.
"""
import bpy
import math
import os
import sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from phase1_lib import *  # noqa

STAGE = "Volcanic"
MODELS, SRC = stage_paths(STAGE)
THETA = math.radians(18.0)
C, S = math.cos(THETA), math.sin(THETA)


def make_materials():
    m = {}
    m['Hull_Ivory'] = material('Hull_Ivory', (0.055, 0.048, 0.050), 0.32, 0.50)     # charcoal heat-blackened hull paint
    m['Hull_Orange'] = material('Hull_Orange', (0.34, 0.075, 0.030), 0.28, 0.50)    # heat-red accent paint
    m['Metal_Copper'] = material('Metal_Copper', (0.58, 0.26, 0.13), 0.92, 0.26)    # copper nose cap / cooling ribs / piping
    m['Metal_Dark'] = material('Metal_Dark', (0.050, 0.045, 0.044), 0.84, 0.34)     # gunmetal engine / frames
    m['Glass_Dark'] = material('Glass_Dark', (0.045, 0.025, 0.015), 0.40, 0.10)     # armoured cockpit glass
    m['Soot_Charred'] = material('Soot_Charred', (0.026, 0.022, 0.021), 0.50, 0.72)  # soot / heat-blackened steel
    m['Emit_Ember'] = material('Emit_Ember', (0.85, 0.30, 0.05), 0.0, 0.4, (1.0, 0.48, 0.10), 7.0)
    # Launcher (6 slots total)
    m['Launcher_Sand'] = material('Launcher_Sand', (0.055, 0.049, 0.050), 0.30, 0.52)  # charcoal armour paint
    m['Launcher_Olive'] = material('Launcher_Olive', (0.34, 0.08, 0.032), 0.28, 0.50)  # ember-red hazard trim paint
    m['Launcher_Dark'] = material('Launcher_Dark', (0.048, 0.044, 0.043), 0.68, 0.38)  # chassis / tracks / struts
    m['Soot_Ash'] = material('Soot_Ash', (0.028, 0.024, 0.023), 0.40, 0.74)            # soot / ash coated armour
    m['Launcher_Emit'] = material('Launcher_Emit', (0.85, 0.30, 0.05), 0.0, 0.4, (1.0, 0.52, 0.12), 6.5)
    return m


# --------------------------------------------------------------------------- Cinder Hauler rocket

CH_RINGS = [
    (-1.80, 0.04, 0.36, 0.30),
    (-1.45, 0.05, 0.62, 0.50),
    (-0.95, 0.06, 0.86, 0.68),
    (-0.30, 0.06, 1.00, 0.80),
    (0.45, 0.06, 1.06, 0.86),
    (1.20, 0.05, 1.04, 0.84),
    (1.85, 0.04, 0.96, 0.78),
    (2.25, 0.02, 0.88, 0.72),
    (2.48, 0.02, 0.80, 0.66),
]
CH = interp_profile(CH_RINGS)
CH_SIDES = 10


def ch_band(objs, M, name, y, width, grow, mat, sides=CH_SIDES):
    cz, rx, rz = CH(y)
    objs.append(band(name, y, cz, rx, rz, width, mat, sides=sides, grow=grow))


def cooling_rib(objs, M, yc, width=0.22, grow=0.085):
    cz, rx, rz = CH(yc)
    rings = [
        (yc - width * 0.5, 0, cz, rx + 0.018, rz + 0.018),
        (yc - width * 0.32, 0, cz, rx + grow, rz + grow),
        (yc + width * 0.32, 0, cz, rx + grow, rz + grow),
        (yc + width * 0.5, 0, cz, rx + 0.018, rz + 0.018),
    ]
    objs.append(loft_y("Copper cooling rib", rings, M['Metal_Copper'], sides=CH_SIDES, do_smooth=False))
    # glowing heat seam on the aft lip
    seam_y = yc + width * 0.5 + 0.035
    c2, rx2, rz2 = CH(seam_y)
    objs.append(band("Glowing rib seam", seam_y, c2, rx2, rz2, 0.048, M['Emit_Ember'], sides=CH_SIDES, grow=grow * 0.72))
    # dark clamps around the rib
    for i in range(8):
        a = TAU * i / 8 + 0.2
        x = math.cos(a) * (rx + grow + 0.012)
        z = cz + math.sin(a) * (rz + grow + 0.012)
        objs.append(box("Rib clamp", (x, yc, z), (0.085, width * 0.86, 0.085), M['Metal_Dark'], 0.014, rot=(0, -a, 0)))


def cinder_hauler(tier, M):
    objs = []
    # copper nose cap
    objs.append(loft_y("Copper nose cap", [
        (-2.38, 0, 0.02, 0.030, 0.030), (-2.28, 0, 0.025, 0.105, 0.095),
        (-2.08, 0, 0.032, 0.265, 0.225), (-1.82, 0, 0.04, 0.385, 0.325),
    ], M['Metal_Copper'], sides=12, do_smooth=True))
    objs.append(band("Nose collar", -1.79, 0.04, 0.375, 0.315, 0.10, M['Metal_Dark'], sides=CH_SIDES, grow=0.03))
    objs.append(rod_between("Nose pressure probe", (0, -2.36, 0.02), (0, -2.36, 0.34), 0.030, M['Metal_Dark'], verts=8, radius2=0.008))
    # main charcoal hull
    objs.append(loft_y("Cinder Hauler hull", [(y, 0.0, cz, rx, rz) for (y, cz, rx, rz) in CH_RINGS], M['Hull_Ivory'], sides=CH_SIDES, do_smooth=False))
    # armour belt + heat-red nose ring
    ch_band(objs, M, "Heat-red nose band", -1.60, 0.12, 0.022, M['Hull_Orange'])
    ch_band(objs, M, "Mid armour seam", 1.32, 0.06, 0.012, M['Metal_Dark'])
    # three prominent copper cooling ribs / bands
    for yc in (-0.75, 0.05, 0.85):
        cooling_rib(objs, M, yc)
    # armoured cockpit brow + vision slits
    objs.append(loft_y("Armoured cockpit", [
        (-1.66, 0, 0.33, 0.10, 0.07), (-1.48, 0, 0.45, 0.25, 0.155),
        (-1.12, 0, 0.54, 0.31, 0.195), (-0.82, 0, 0.50, 0.24, 0.145), (-0.68, 0, 0.42, 0.07, 0.045),
    ], M['Soot_Charred'], sides=12, do_smooth=True))
    objs.append(box("Cockpit vision band", (0, -1.43, 0.575), (0.44, 0.065, 0.13), M['Glass_Dark'], 0.02, rot=(-0.28, 0, 0)))
    objs.append(box("Cockpit frame brow", (0, -1.38, 0.66), (0.52, 0.10, 0.05), M['Metal_Dark'], 0.018, rot=(-0.28, 0, 0)))
    for sign in (-1, 1):
        objs.append(box("Cockpit side slit", (sign * 0.30, -1.18, 0.60), (0.05, 0.22, 0.085), M['Glass_Dark'], 0.016))
        objs.append(box("Cockpit side guard", (sign * 0.335, -1.18, 0.63), (0.035, 0.28, 0.045), M['Metal_Dark'], 0.012))
    objs.append(box("Amber vision slit", (0, -1.50, 0.49), (0.46, 0.04, 0.045), M['Emit_Ember'], 0.01, rot=(-0.28, 0, 0)))
    objs.append(box("Cockpit hatch", (0, -1.05, 0.745), (0.30, 0.34, 0.035), M['Metal_Copper'], 0.014))
    objs.append(box("Cockpit hatch hinge", (0.17, -1.05, 0.76), (0.05, 0.24, 0.03), M['Metal_Dark'], 0.008))

    # copper exhaust collar + engine bell + glowing core
    ch_band(objs, M, "Copper exhaust collar", 2.42, 0.20, 0.045, M['Metal_Copper'])
    cz, rx, rz = CH(2.42)
    bolt_ring(objs, "Collar bolt", 2.42, cz, rx + 0.052, rz + 0.052, 14, M['Metal_Dark'], size=(0.06, 0.07, 0.06))
    ch_band(objs, M, "Soot aft wrap", 2.14, 0.34, 0.012, M['Soot_Charred'])
    objs.append(loft_y("Engine housing", [
        (2.56, 0, 0.02, 0.70, 0.58), (2.70, 0, 0.02, 0.68, 0.56), (2.80, 0, 0.02, 0.70, 0.58),
    ], M['Metal_Dark'], sides=14, do_smooth=True))
    objs.append(loft_y("Engine bell", [
        (2.66, 0, 0.02, 0.605, 0.515), (2.78, 0, 0.02, 0.655, 0.560), (2.89, 0, 0.02, 0.745, 0.640), (2.97, 0, 0.02, 0.805, 0.690),
    ], M['Metal_Dark'], sides=18, do_smooth=True, caps=False))
    objs.append(loft_y("Engine inner glow", [
        (2.70, 0, 0.02, 0.515, 0.435), (2.90, 0, 0.02, 0.665, 0.565), (2.958, 0, 0.02, 0.735, 0.625),
    ], M['Emit_Ember'], sides=18, caps=False))
    objs.append(cylinder("Exhaust core glow", (0, 2.945, 0.02), 0.52, 0.04, M['Emit_Ember'], axis='Y', verts=18))
    for i in range(12):
        a = TAU * i / 12
        x = math.cos(a) * 0.775
        z = 0.02 + math.sin(a) * 0.665
        objs.append(box("Nozzle petal", (x, 2.83, z), (0.105, 0.25, 0.07), M['Metal_Copper'] if i % 3 == 0 else M['Metal_Dark'], 0.012, rot=(0, -a, 0)))
    for i in range(4):
        a = TAU * i / 4 + math.pi / 4
        x, z = math.cos(a) * 0.78, 0.03 + math.sin(a) * 0.65
        objs.append(rod_between("Nozzle actuator", (x, 2.02, z), (math.cos(a) * 0.74, 2.66, 0.02 + math.sin(a) * 0.60), 0.05, M['Metal_Dark'], verts=8))
        objs.append(box("Actuator block", (math.cos(a) * 0.80, 2.02, 0.03 + math.sin(a) * 0.665), (0.16, 0.26, 0.16), M['Metal_Dark'], 0.03, rot=(0, -a, 0)))

    # heavy claw vanes: main left/right pair
    for sign in (-1, 1):
        pts = [(sign * x, y) for (x, y) in [(0.74, 0.72), (1.42, 1.50), (1.75, 2.28), (1.74, 2.64), (1.42, 2.46), (0.78, 2.52)]]
        objs.append(extrude_xy("Heavy claw vane", pts, 0.19, -0.12, M['Hull_Ivory'], bevel=0.045))
        # copper leading edge + dark claw tip
        objs.append(beam_between("Vane copper edge", (sign * 0.76, 0.70, -0.12), (sign * 1.74, 2.27, -0.12), 0.085, 0.22, M['Metal_Copper'], 0.022))
        objs.append(box("Vane claw tip", (sign * 1.60, 2.42, -0.12), (0.27, 0.44, 0.22), M['Metal_Dark'], 0.045))
        objs.append(box("Vane root armour", (sign * 0.86, 1.15, -0.11), (0.22, 0.86, 0.24), M['Soot_Charred'], 0.04))
        objs.append(box("Vane heat-red stripe", (sign * 1.32, 2.30, -0.012), (0.36, 0.30, 0.035), M['Hull_Orange'], 0.012, rot=(0, 0, sign * -0.35)))
        objs.append(box("Vane soot trail", (sign * 1.08, 1.94, -0.016), (0.42, 0.28, 0.03), M['Soot_Charred'], 0.02, rot=(0, 0, sign * -0.35)))
        # hydraulic vane actuator
        objs.append(rod_between("Vane actuator", (sign * 0.95, 1.10, -0.02), (sign * 1.30, 1.66, -0.06), 0.055, M['Metal_Dark'], verts=8))
        objs.append(box("Vane actuator bracket", (sign * 0.92, 1.05, -0.01), (0.16, 0.22, 0.16), M['Metal_Copper'], 0.03))
        # heavy ventral skid rail
        objs.append(box("Hauler skid rail", (sign * 0.58, 0.55, -0.84), (0.14, 2.30, 0.13), M['Metal_Dark'], 0.035))
        objs.append(box("Skid mounting", (sign * 0.50, 0.0, -0.72), (0.12, 0.36, 0.28), M['Soot_Charred'], 0.03))
        objs.append(box("Skid mounting rear", (sign * 0.50, 1.25, -0.74), (0.12, 0.36, 0.28), M['Soot_Charred'], 0.03))
    # dorsal claw fin
    objs.append(extrude_yz("Dorsal claw fin", [(1.06, 0.66), (1.72, 1.30), (2.28, 1.50), (2.54, 1.46), (2.50, 0.66)], 0.19, 0.0, M['Hull_Ivory'], bevel=0.045))
    objs.append(beam_between("Dorsal copper edge", (0, 1.04, 0.66), (0, 1.70, 1.30), 0.22, 0.085, M['Metal_Copper'], 0.022))
    objs.append(box("Dorsal claw hook", (0, 2.44, 1.475), (0.24, 0.26, 0.12), M['Metal_Dark'], 0.03))
    objs.append(box("Dorsal soot trail", (0, 2.28, 1.16), (0.20, 0.40, 0.42), M['Soot_Charred'], 0.05, rot=(-0.42, 0, 0)))
    objs.append(box("Dorsal heat-red plate", (0, 1.62, 0.78), (0.22, 0.36, 0.12), M['Hull_Orange'], 0.025, rot=(-0.65, 0, 0)))
    # ventral keel claw (bottom -1.30)
    objs.append(extrude_yz("Ventral keel claw", [(1.20, -0.64), (1.80, -1.20), (2.28, -1.30), (2.48, -1.26), (2.44, -0.64)], 0.17, 0.0, M['Metal_Dark'], bevel=0.04))
    objs.append(beam_between("Keel copper edge", (0, 1.18, -0.66), (0, 1.80, -1.20), 0.20, 0.075, M['Metal_Copper'], 0.02))
    objs.append(box("Keel soot plate", (0, 2.16, -1.02), (0.19, 0.50, 0.40), M['Soot_Charred'], 0.045, rot=(0.45, 0, 0)))

    # glowing side vents + frames, dorsal vents, belly seams
    for sign in (-1, 1):
        for k in range(4):
            yy = 1.18 + k * 0.17
            cz, rx, rz = CH(yy)
            objs.append(box("Ember vent frame", (sign * (rx + 0.012), yy, cz + 0.03), (0.06, 0.13, 0.36), M['Soot_Charred'], 0.015))
            objs.append(box("Ember vent slit", (sign * (rx + 0.045), yy, cz + 0.03), (0.025, 0.075, 0.28), M['Emit_Ember'], 0.008))
        for k in range(2):
            yy = -1.18 + k * 0.17
            cz, rx, rz = CH(yy)
            objs.append(box("Forward ember vent", (sign * (rx + 0.03), yy, cz + 0.06), (0.035, 0.075, 0.22), M['Emit_Ember'], 0.008))
            objs.append(box("Forward vent frame", (sign * (rx + 0.008), yy, cz + 0.06), (0.04, 0.12, 0.29), M['Metal_Dark'], 0.01))
        # side copper piping following hull
        pts = []
        for yy in (-1.36, -0.55, 0.42, 1.34, 2.06):
            cz, rx, rz = CH(yy)
            pts.append((sign * (rx + 0.06), yy, cz + 0.18))
        rod_path(objs, "Copper side pipe", pts, 0.042, M['Metal_Copper'], verts=8)
        for yy in (-0.55, 0.42, 1.34):
            cz, rx, rz = CH(yy)
            objs.append(cylinder("Pipe valve", (sign * (rx + 0.06), yy, cz + 0.18), 0.07, 0.10, M['Metal_Dark'], axis='X', verts=8))
        # side service hatches and soot panels
        cz, rx, rz = CH(-1.22)
        objs.append(box("Forward service hatch", (sign * (rx + 0.012), -1.22, cz - 0.14), (0.04, 0.32, 0.24), M['Hull_Orange'], 0.012))
        cz, rx, rz = CH(1.75)
        objs.append(box("Aft soot panel", (sign * (rx + 0.010), 1.78, cz - 0.24), (0.045, 0.56, 0.38), M['Soot_Charred'], 0.018))
        # nose RCS blocks
        cz, rx, rz = CH(-1.60)
        objs.append(box("Nose RCS block", (sign * (rx + 0.03), -1.62, cz + 0.02), (0.085, 0.20, 0.13), M['Metal_Dark'], 0.022))
    for k in range(3):
        yy = 1.30 + k * 0.17
        cz, rx, rz = CH(yy)
        top = cz + rz
        objs.append(box("Dorsal vent frame", (0, yy, top + 0.012), (0.42, 0.13, 0.05), M['Soot_Charred'], 0.012))
        objs.append(box("Dorsal ember vent", (0, yy, top + 0.042), (0.30, 0.075, 0.025), M['Emit_Ember'], 0.006))
    cz, rx, rz = CH(0.6)
    objs.append(box("Belly ember seam", (0, 0.90, cz - rz - 0.006), (0.14, 0.96, 0.045), M['Emit_Ember'], 0.01))
    objs.append(box("Belly soot pan", (0, 1.78, -0.74), (0.88, 1.10, 0.06), M['Soot_Charred'], 0.025))
    # lifting lugs + top spine hatches
    for sign in (-1, 1):
        for yy in (-0.55, 0.45, 1.35):
            cz, rx, rz = CH(yy)
            objs.append(box("Lifting lug", (sign * (rx * 0.60), yy, cz + rz * 0.92), (0.10, 0.16, 0.16), M['Metal_Dark'], 0.025, rot=(0, sign * 0.55, 0)))
    for yy in (1.05, 1.55):
        cz, rx, rz = CH(yy)
        objs.append(box("Dorsal hatch", (0, yy, cz + rz + 0.02), (0.34, 0.32, 0.05), M['Soot_Charred'], 0.018))
        objs.append(box("Dorsal hatch latch", (0.12, yy, cz + rz + 0.05), (0.07, 0.12, 0.025), M['Metal_Copper'], 0.006))
    # hazard chevrons near aft collar
    for sign in (-1, 1):
        for k in range(3):
            objs.append(box("Aft hazard block", (sign * 0.55 + (k - 1) * 0.20, 2.29, 0.80), (0.12, 0.22, 0.04), M['Hull_Orange'] if k % 2 == 0 else M['Metal_Dark'], 0.008, rot=(0.42, 0, 0)))

    # ---------------- tier hardware ----------------
    if tier >= 1:
        for sign in (-1, 1):
            bx = sign * 1.16
            objs.append(loft_y("Heavy booster body", [
                (0.58, bx, 0.02, 0.04, 0.04), (0.76, bx, 0.02, 0.17, 0.17), (0.98, bx, 0.02, 0.245, 0.245),
                (2.20, bx, 0.02, 0.245, 0.245), (2.42, bx, 0.02, 0.215, 0.215),
            ], M['Hull_Ivory'], sides=12, do_smooth=True))
            objs.append(loft_y("Booster copper nose", [
                (0.56, bx, 0.02, 0.035, 0.035), (0.74, bx, 0.02, 0.155, 0.155), (0.92, bx, 0.02, 0.225, 0.225),
                (1.08, bx, 0.02, 0.255, 0.255),
            ], M['Metal_Copper'], sides=12, do_smooth=True))
            objs.append(loft_y("Booster nozzle", [
                (2.42, bx, 0.02, 0.215, 0.215), (2.56, bx, 0.02, 0.190, 0.190), (2.68, bx, 0.02, 0.205, 0.205), (2.80, bx, 0.02, 0.255, 0.255),
            ], M['Metal_Dark'], sides=12, caps=False))
            objs.append(loft_y("Booster glow", [(2.64, bx, 0.02, 0.10, 0.10), (2.77, bx, 0.02, 0.20, 0.20)], M['Emit_Ember'], sides=12, caps=False))
            objs.append(cylinder("Booster glow disc", (bx, 2.72, 0.02), 0.17, 0.04, M['Emit_Ember'], axis='Y', verts=12))
            objs.append(band("Booster copper band", 1.48, 0.02, 0.245, 0.245, 0.11, M['Metal_Copper'], sides=12, grow=0.018))
            objs.append(band("Booster ember band", 1.66, 0.02, 0.245, 0.245, 0.045, M['Emit_Ember'], sides=12, grow=0.022))
            objs.append(box("Booster pylon", (sign * 1.02, 1.05, 0.04), (0.24, 0.40, 0.22), M['Metal_Dark'], 0.04))
            objs.append(box("Booster pylon rear", (sign * 0.96, 1.95, 0.04), (0.20, 0.34, 0.20), M['Metal_Dark'], 0.04))
            objs.append(rod_between("Booster feed pipe", (sign * 0.96, 0.82, 0.20), (sign * 0.98, 1.52, 0.22), 0.032, M['Metal_Copper'], verts=8))

    if tier >= 2:
        for sign in (-1, 1):
            # upper claw strakes filling the silhouette
            pts = [(sign * x, y) for (x, y) in [(0.68, 1.02), (1.46, 1.84), (1.68, 2.42), (0.76, 2.44), (0.66, 1.62)]]
            objs.append(extrude_xy("Upper claw strake", pts, 0.095, 0.40, M['Hull_Orange'], bevel=0.025))
            objs.append(beam_between("Upper strake copper edge", (sign * 0.70, 1.02, 0.40), (sign * 1.62, 2.22, 0.40), 0.06, 0.11, M['Metal_Copper'], 0.016))
            # enlarged claw tip hooks
            objs.append(box("Claw hook", (sign * 1.63, 2.50, -0.12), (0.20, 0.30, 0.20), M['Metal_Dark'], 0.035))
            # reinforced ventral skid plates
            objs.append(box("Reinforced skid plate", (sign * 0.58, 0.55, -0.925), (0.18, 1.90, 0.075), M['Soot_Charred'], 0.022))
        # armoured collar between ribs and aft
        ch_band(objs, M, "Aft armour collar", 1.14, 0.18, 0.035, M['Metal_Dark'])
        ch_band(objs, M, "Ember seam ring", 1.26, 0.05, 0.045, M['Emit_Ember'])
        # dorsal copper heat-sink fin array
        for k in range(4):
            xx = -0.27 + k * 0.18
            objs.append(box("Heat sink fin", (xx, 1.48, 0.99), (0.065, 0.34, 0.18), M['Metal_Copper'], 0.014, rot=(0.10, 0, 0)))
        objs.append(box("Heat sink base", (0, 1.48, 0.90), (0.62, 0.38, 0.05), M['Metal_Dark'], 0.015))
        # nose reinforcement ring
        ch_band(objs, M, "Forward collar", -1.34, 0.16, 0.03, M['Metal_Copper'])
        ch_band(objs, M, "Forward collar seam", -1.23, 0.045, 0.04, M['Emit_Ember'])

    if tier >= 3:
        # heavy armour cladding, reinforced collars, tail reinforcement, split tail fins, extra vents
        ch_band(objs, M, "Heavy armour collar", 1.56, 0.30, 0.055, M['Soot_Charred'])
        ch_band(objs, M, "Heavy collar copper edge", 1.40, 0.08, 0.07, M['Metal_Copper'])
        ch_band(objs, M, "Heavy collar ember seam", 1.73, 0.05, 0.07, M['Emit_Ember'])
        ch_band(objs, M, "Tail reinforcement ring", 2.40, 0.12, 0.05, M['Metal_Dark'])
        for sign in (-1, 1):
            objs.append(box("Side armour slab", (sign * 1.075, 0.10, 0.05), (0.11, 1.12, 0.74), M['Hull_Ivory'], 0.045))
            objs.append(box("Armour slab soot overlay", (sign * 1.135, 0.10, -0.08), (0.03, 1.02, 0.42), M['Soot_Charred'], 0.02))
            objs.append(box("Armour slab stripe", (sign * 1.155, 0.10, 0.22), (0.022, 0.84, 0.10), M['Hull_Orange'], 0.012))
            bolt_row(objs, "Armour slab bolt", (sign * 1.165, -0.34, 0.33), (sign * 1.165, 0.54, 0.33), 5, M['Metal_Dark'], size=(0.03, 0.055, 0.055))
            # split tail fins (kept under dorsal claw height 1.50)
            fin_pts = [(sign * x, y) for (x, y) in [(0.52, 1.86), (0.78, 2.20), (0.78, 2.50), (0.52, 2.34)]]
            objs.append(extrude_xy("Split tail fin", fin_pts, 0.08, 0.72, M['Soot_Charred'], bevel=0.02))
            objs.append(rod_between("Split fin copper edge", (sign * 0.52, 1.86, 0.68), (sign * 0.78, 2.20, 0.72), 0.03, M['Metal_Copper'], verts=6))
            # extra forward ember vents
            cz, rx, rz = CH(-0.95)
            for k in range(2):
                objs.append(box("Lower side ember vent", (sign * (rx + 0.035), -1.02 + k * 0.16, cz - 0.28), (0.04, 0.075, 0.20), M['Emit_Ember'], 0.008))
            # heavy claw reinforcement rib
            objs.append(box("Claw rib", (sign * 1.24, 1.78, -0.12), (0.10, 0.62, 0.26), M['Metal_Dark'], 0.03, rot=(0, 0, sign * -0.62)))
        # copper exhaust shroud louvers
        for i in range(8):
            a = TAU * i / 8 + 0.2
            cz, rx, rz = CH(2.42)
            objs.append(box("Shroud louver", (math.cos(a) * (rx + 0.085), 2.42, cz + math.sin(a) * (rz + 0.085)), (0.075, 0.24, 0.085), M['Soot_Charred'], 0.014, rot=(0, -a, 0)))
        for sign in (-1, 1):
            objs.append(rod_between("Dorsal copper feed line", (sign * 0.56, 1.9, 0.92), (sign * 0.30, 2.42, 0.78), 0.032, M['Metal_Copper'], verts=8))

    root = join(objs, f"CinderHauler_Tier{tier}")
    root.data.name = f"CinderHauler_Tier{tier}_Mesh"
    return root


def build_rocket(tier):
    reset_scene(); M = make_materials()
    root = cinder_hauler(tier, M)
    anchor = bpy.data.objects.new("Nozzle anchor", None)
    bpy.context.collection.objects.link(anchor)
    anchor.location = (0, 2.97, 0.02)
    anchor.empty_display_size = 0.3
    path = os.path.join(MODELS, "Vehicles", f"CinderHauler_Tier{tier}.fbx")
    report_bounds_and_export(root, anchor, path, os.path.join(SRC, f"CinderHauler_Tier{tier}.blend"),
                             f"CinderHauler_Tier{tier}",
                             {"length": 5.35, "width": 3.50, "height": 2.80, "tail": -2.97, "tol": 0.20, "tail_tol": 0.03})


# --------------------------------------------------------------------------- Volcanic crawler / erector launcher

def axis(s):
    return Vector((0.0, -C * s, 0.35 + S * s))


def under(s, d):
    return Vector((0.0, -C * s - S * d, 0.35 + S * s - C * d))


def track_belt(objs, M, xc, cy, half, R, zc, width, n_links, mat_link, mat_grouser, mat_wheel, link_thickness=0.10):
    dense = []
    for i in range(21):
        t = i / 20.0
        dense.append((cy + half - 2 * half * t, zc - R))
    for i in range(1, 13):
        a = -math.pi / 2 + math.pi * i / 12.0
        dense.append(((cy - half) - math.cos(a) * R, zc + math.sin(a) * R))
    for i in range(1, 21):
        t = i / 20.0
        dense.append((cy - half + 2 * half * t, zc + R))
    for i in range(1, 13):
        a = math.pi / 2 + math.pi * i / 12.0
        dense.append(((cy + half) - math.cos(a) * R, zc + math.sin(a) * R))
    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]))
    total = cum[-1]
    for k in range(n_links):
        s = (k + 0.5) / n_links * total
        j = 0
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        seg = cum[j + 1] - cum[j]
        t = (s - cum[j]) / seg if seg > 1e-6 else 0.0
        y = dense[j][0] + (dense[j + 1][0] - dense[j][0]) * t
        z = dense[j][1] + (dense[j + 1][1] - dense[j][1]) * t
        dy = dense[j + 1][0] - dense[j][0]
        dz = dense[j + 1][1] - dense[j][1]
        ang = math.atan2(dz, dy)
        seg_len = total / n_links
        objs.append(box("Track link", (xc, y, z), (width, seg_len * 1.18, link_thickness), mat_link, 0.0, rot=(ang, 0, 0)))
        if k % 2 == 0:
            oy = -math.sin(ang) * (link_thickness * 0.5 + 0.032)
            oz = math.cos(ang) * (link_thickness * 0.5 + 0.032)
            objs.append(box("Track grouser", (xc, y + oy, z + oz), (width * 1.05, seg_len * 0.32, 0.06), mat_grouser, 0.008, rot=(ang, 0, 0)))
    for wy in (cy - half, cy + half):
        objs.append(cylinder("Sprocket", (xc, wy, zc), R - 0.10, width * 0.62, mat_wheel, axis='X', verts=12))
        objs.append(cylinder("Sprocket hub", (xc + (width * 0.34 if xc > 0 else -width * 0.34), wy, zc), 0.14, 0.08, mat_wheel, axis='X', verts=10))
    for k in range(3):
        wy = cy - half * 0.62 + k * half * 0.62
        objs.append(cylinder("Road wheel", (xc, wy, zc - 0.02), R - 0.15, width * 0.70, mat_wheel, axis='X', verts=12))
        objs.append(cylinder("Road wheel hub", (xc + (width * 0.38 if xc > 0 else -width * 0.38), wy, zc - 0.02), 0.10, 0.07, mat_wheel, axis='X', verts=8))


def pod_lamp(objs, M, x, y, z, axis_='Y'):
    objs.append(cylinder("Pod status lamp", (x, y, z), 0.08, 0.09, M['Launcher_Emit'], axis=axis_, verts=10))
    objs.append(cylinder("Pod status lamp rim", (x, y, z), 0.105, 0.05, M['Launcher_Dark'], axis=axis_, verts=10))


def volcanic_launcher(tier, M):
    objs = []
    # ----- running gear: 4 heavy armoured track pods (armoured track units / vents)
    pod_R = 0.48
    pod_zc = -2.05 + pod_R + 0.11
    pod_half = 0.64
    pod_w = 0.80
    for sign in (-1, 1):
        px = sign * 1.52
        for pi, py in enumerate((-1.58, 1.58)):
            track_belt(objs, M, px, py, pod_half, pod_R, pod_zc, pod_w, 26, M['Launcher_Dark'], M['Launcher_Dark'], M['Launcher_Dark'])
            # armoured pod housing above the belt
            objs.append(box("Track pod housing", (px, py, -0.82), (0.94, 2.30, 0.62), M['Soot_Ash'] if pi == 0 else M['Launcher_Sand'], 0.065))
            objs.append(box("Pod top armour", (px, py, -0.50), (1.00, 2.36, 0.10), M['Launcher_Sand'], 0.03))
            # vent louvres on outer face + ember status lamp on each end
            for k in range(4):
                objs.append(box("Pod vent louver", (sign * 2.00, py - 0.42 + k * 0.11, -0.82), (0.045, 0.06, 0.30), M['Launcher_Dark'], 0.008, rot=(0, 0, sign * 0.30)))
            objs.append(box("Pod vent recess", (sign * 1.985, py - 0.26, -0.82), (0.035, 0.56, 0.40), M['Launcher_Dark'], 0.015))
            pod_lamp(objs, M, sign * 1.72, py - 1.12, -0.78)
            pod_lamp(objs, M, sign * 1.72, py + 1.12, -0.78)
            # track guards / skirt panels
            objs.append(box("Pod skirt armour", (sign * 2.015, py, -0.70), (0.11, 2.18, 0.56), M['Soot_Ash'], 0.035))
            objs.append(box("Pod skirt hazard strip", (sign * 2.075, py - 0.55, -0.55), (0.03, 0.62, 0.12), M['Launcher_Olive'], 0.012))
            bolt_row(objs, "Pod skirt bolt", (sign * 2.075, py - 0.85, -0.88), (sign * 2.075, py + 0.85, -0.88), 5, M['Launcher_Dark'], size=(0.024, 0.055, 0.055))
            objs.append(box("Pod mud scraper", (px, py - 1.16, -1.66), (0.84, 0.10, 0.30), M['Launcher_Dark'], 0.02, rot=(0.18, 0, 0)))
            # copper hydraulic feed line to pod
            objs.append(rod_between("Pod copper feed", (sign * 1.12, py - 0.60, -0.62), (sign * 1.28, py - 0.60, -0.92), 0.038, M['Metal_Copper'], verts=8))

    # ----- chassis (front main chassis + low rear trough for the inclined rocket tail)
    objs.append(box("Main chassis", (0, -0.30, -1.01), (2.10, 4.50, 0.58), M['Launcher_Dark'], 0.07))
    objs.append(box("Belly skid plate", (0, -0.25, -1.32), (1.76, 4.20, 0.08), M['Launcher_Dark'], 0.035))
    for yy in (-2.1, -1.2, -0.3, 0.6, 1.5):
        objs.append(box("Chassis crossmember", (0, yy, -0.74), (2.02, 0.14, 0.12), M['Launcher_Dark'], 0.02))
    for sign in (-1, 1):
        objs.append(box("Rear side chassis", (sign * 0.955, 2.42, -1.01), (0.20, 0.96, 0.58), M['Launcher_Dark'], 0.05))
        objs.append(box("Rear trough floor", (sign * 0.42, 2.42, -1.48), (0.84, 0.96, 0.08), M['Soot_Ash'], 0.025))
    objs.append(box("Trough rear sill", (0, 2.92, -1.36), (2.10, 0.14, 0.22), M['Launcher_Dark'], 0.03))
    # front dozer bumper + hazard blocks
    objs.append(box("Front bumper", (0, -2.86, -0.98), (2.14, 0.30, 0.54), M['Soot_Ash'], 0.06))
    for k in range(5):
        objs.append(box("Bumper hazard block", (-0.80 + k * 0.40, -3.015, -0.98), (0.20, 0.035, 0.36), M['Launcher_Olive'] if k % 2 == 0 else M['Launcher_Dark'], 0.008, rot=(0, 0.6, 0)))
    for sign in (-1, 1):
        objs.append(rod_between("Bumper tow hook", (sign * 0.42, -3.00, -0.86), (sign * 0.42, -3.12, -0.90), 0.05, M['Launcher_Dark'], verts=8))
        objs.append(rod_between("Bumper brace", (sign * 0.78, -2.50, -0.72), (sign * 0.86, -2.88, -0.94), 0.06, M['Launcher_Dark'], verts=8))

    # ----- deck (front full deck top z=-0.56, rear side decks with open launch trough)
    objs.append(box("Front deck", (0, -0.66, -0.67), (2.26, 3.62, 0.22), M['Launcher_Sand'], 0.055))
    for sign in (-1, 1):
        objs.append(box("Rear side deck", (sign * 0.99, 1.93, -0.67), (0.28, 1.54, 0.22), M['Launcher_Sand'], 0.045))
        objs.append(box("Front fender deck", (sign * 1.52, -2.20, -0.44), (0.98, 0.78, 0.10), M['Launcher_Sand'], 0.03))
    # hull side armour panels (charcoal + soot) with bolts + hazard stripes
    for sign in (-1, 1):
        for k, yy in enumerate((-1.85, -0.75, 0.35, 1.45)):
            mat = M['Soot_Ash'] if k in (2, 3) else M['Launcher_Sand']
            objs.append(box("Hull side armour", (sign * 1.14, yy, -0.83), (0.09, 1.00, 0.42), mat, 0.03))
            bolt_row(objs, "Hull armour bolt", (sign * 1.19, yy - 0.36, -0.68), (sign * 1.19, yy + 0.36, -0.68), 4, M['Launcher_Dark'], size=(0.026, 0.05, 0.05))
        objs.append(box("Hull hazard stripe", (sign * 1.145, -0.75, -0.70), (0.03, 0.72, 0.10), M['Launcher_Olive'], 0.012))
        # deck side rail / stowage step
        objs.append(box("Deck side locker", (sign * 0.98, 0.35, -0.35), (0.24, 0.86, 0.34), M['Launcher_Dark'], 0.035))
        objs.append(box("Deck locker vent", (sign * 1.10, 0.35, -0.35), (0.03, 0.56, 0.16), M['Launcher_Olive'], 0.01))
        # deck louver vents
        for k in range(4):
            objs.append(box("Deck vent louver", (sign * 0.78, -2.28 + k * 0.085, -0.535), (0.30, 0.045, 0.035), M['Launcher_Dark'], 0.006))

    # copper piping along chassis sides + valves
    for sign in (-1, 1):
        pts = [(sign * 1.06, -2.58, -0.80), (sign * 1.065, -1.20, -0.86), (sign * 1.065, 0.85, -0.86), (sign * 1.065, 2.20, -0.82), (sign * 0.98, 2.86, -0.70)]
        rod_path(objs, "Copper chassis pipe", pts, 0.046, M['Metal_Copper'], verts=8)
        for yy in (-1.9, -0.45, 0.95, 2.05):
            objs.append(cylinder("Copper pipe coupling", (sign * 1.065, yy, -0.84), 0.072, 0.10, M['Launcher_Dark'], axis='Y', verts=8))
        objs.append(cylinder("Copper pipe valve", (sign * 1.085, -0.45, -0.84), 0.085, 0.05, M['Metal_Copper'], axis='X', verts=8))

    # ----- operator cab (front-left Blender +X) armoured
    cab_x, cab_y = 0.52, -2.04
    objs.append(box("Cab body", (cab_x, cab_y, 0.10), (1.02, 1.02, 0.78), M['Launcher_Sand'], 0.065))
    objs.append(box("Cab sloped brow", (cab_x, cab_y - 0.52, 0.34), (0.98, 0.42, 0.16), M['Soot_Ash'], 0.04, rot=(-0.42, 0, 0)))
    for k in range(2):
        objs.append(box("Cab vision slit", (cab_x, cab_y - 0.525, 0.22 + k * 0.13), (0.62, 0.045, 0.055), M['Launcher_Dark'], 0.012))
    objs.append(box("Cab ember strip", (cab_x, cab_y - 0.552, 0.335), (0.56, 0.025, 0.03), M['Launcher_Emit'], 0.006))
    for sign in (-1, 1):
        objs.append(box("Cab side vision slit", (cab_x + sign * 0.515, cab_y - 0.06, 0.26), (0.045, 0.46, 0.07), M['Launcher_Dark'], 0.012))
        objs.append(box("Cab side ember strip", (cab_x + sign * 0.54, cab_y - 0.06, 0.35), (0.022, 0.40, 0.028), M['Launcher_Emit'], 0.006))
    objs.append(box("Cab roof armour", (cab_x, cab_y, 0.52), (1.06, 1.08, 0.08), M['Soot_Ash'], 0.03))
    objs.append(cylinder("Cab beacon", (cab_x - 0.30, cab_y + 0.28, 0.62), 0.075, 0.12, M['Launcher_Emit'], verts=10))
    objs.append(cylinder("Cab beacon base", (cab_x - 0.30, cab_y + 0.28, 0.565), 0.095, 0.04, M['Launcher_Dark'], verts=10))
    objs.append(rod_between("Cab antenna", (cab_x + 0.36, cab_y + 0.32, 0.55), (cab_x + 0.42, cab_y + 0.40, 1.22), 0.022, M['Launcher_Dark'], verts=6, radius2=0.008))
    for hx in (-0.46, -0.12):
        objs.append(cylinder("Headlight", (hx, -2.63, -0.52), 0.095, 0.07, M['Launcher_Emit'], axis='Y', verts=12))
        objs.append(cylinder("Headlight guard", (hx, -2.60, -0.52), 0.125, 0.05, M['Launcher_Dark'], axis='Y', verts=12))
    # front-right equipment box + exhaust/steam vent
    objs.append(box("Front equipment box", (-0.36, -2.04, -0.34), (0.64, 0.96, 0.36), M['Soot_Ash'], 0.045))
    for k in range(3):
        objs.append(box("Equipment box louver", (-0.36, -2.30 + k * 0.09, -0.155), (0.46, 0.05, 0.03), M['Metal_Copper'], 0.006))

    # ----- inclined launch rail / cradle (18 deg) with trunnion, rams, clamps
    d_rail = 0.90
    s_lo, s_hi = -2.55, 2.20
    for sign in (-1, 1):
        x = sign * 0.42
        p0 = under(s_lo, d_rail) + Vector((x, 0, 0))
        p1 = under(s_hi, d_rail) + Vector((x, 0, 0))
        objs.append(beam_between("Launch rail", p0, p1, 0.15, 0.19, M['Launcher_Dark'], 0.03))
        g0 = under(s_lo, d_rail - 0.09) + Vector((x, 0, 0))
        g1 = under(s_hi, d_rail - 0.09) + Vector((x, 0, 0))
        objs.append(beam_between("Rail copper guide", g0, g1, 0.07, 0.05, M['Metal_Copper'], 0.012))
    for s in (-2.30, -1.70, -1.10, -0.50, 0.10, 0.70, 1.30, 1.90):
        c = under(s, d_rail)
        objs.append(beam_between("Rail cross tie", (-0.53, c.y, c.z), (0.53, c.y, c.z), 0.13, 0.14, M['Launcher_Dark'], 0.02))
        if s in (-0.50, 1.30):
            objs.append(box("Rail status lamp", (0.0, c.y, c.z - 0.085), (0.26, 0.07, 0.05), M['Launcher_Emit'], 0.012))
    # trunnion drum + bearing blocks + copper caps
    tr = under(-1.85, 0.62)
    objs.append(cylinder("Trunnion drum", (0, tr.y, tr.z + 0.06), 0.30, 1.46, M['Launcher_Dark'], axis='X', verts=14))
    for sign in (-1, 1):
        objs.append(box("Trunnion bearing", (sign * 0.86, tr.y, tr.z), (0.28, 0.58, 0.46), M['Launcher_Sand'], 0.05))
        objs.append(cylinder("Trunnion copper cap", (sign * 0.765, tr.y, tr.z + 0.06), 0.20, 0.10, M['Metal_Copper'], axis='X', verts=12))
        bolt_row(objs, "Bearing bolt", (sign * 0.86, tr.y - 0.20, tr.z + 0.235), (sign * 0.86, tr.y + 0.20, tr.z + 0.235), 3, M['Launcher_Dark'], size=(0.04, 0.05, 0.04))
    # hydraulic erector rams (front pair)
    def erector_ram(sign, anchor, tip_s, d_tip, barrel_r=0.105, piston_r=0.055):
        tip = under(tip_s, d_tip) + Vector((sign * anchor[0], 0, 0))
        base = Vector(anchor)
        mid = base.lerp(tip, 0.60)
        objs.append(rod_between("Erector cylinder", base, mid, barrel_r, M['Launcher_Dark'], verts=10))
        objs.append(rod_between("Erector copper piston", mid, tip, piston_r, M['Metal_Copper'], verts=8))
        objs.append(cylinder("Erector anchor pivot", (base.x, base.y, base.z), barrel_r + 0.04, 0.18, M['Launcher_Sand'], axis='X', verts=10))
        return tip
    for sign in (-1, 1):
        erector_ram(sign, (sign * 0.56, -1.62, -0.42), 0.52, 0.94)
        # front support strut to rail
        tip = under(1.66, d_rail - 0.05) + Vector((sign * 0.42, 0, 0))
        base = Vector((sign * 0.42, -1.18, -0.54))
        objs.append(beam_between("Front rail support strut", base, tip, 0.11, 0.11, M['Launcher_Dark'], 0.025))
        # copper hose from ram to rail
        sag_cable(objs, "Ram copper hose", (sign * 0.56, -1.50, -0.40), (sign * 0.44, -0.62, -0.44), 0.10, 0.032, M['Metal_Copper'], segments=4)
    # cradle saddles + side clamps hugging the pitched rocket
    clamp_stations = [(-1.90, 0.74, None), (-0.85, 2.92, 1.04), (0.15, 1.66, 1.06), (1.45, 2.20, 0.66), (2.02, 1.80, 0.40)]
    for s, beam_w, jaw_r in clamp_stations:
        c = under(s, d_rail)
        objs.append(box("Cradle saddle", (0, c.y, c.z - 0.14), (beam_w, 0.22, 0.20), M['Launcher_Dark'], 0.04))
        a = axis(s)
        if jaw_r is not None:
            for sign in (-1, 1):
                jaw_x = sign * (jaw_r + 0.045)
                objs.append(box("Clamp jaw", (jaw_x, a.y + 0.05, a.z - 0.05), (0.13, 0.34, 0.44), M['Launcher_Olive'], 0.035))
                objs.append(box("Clamp jaw pad", (jaw_x - sign * 0.05, a.y + 0.05, a.z - 0.05), (0.05, 0.26, 0.34), M['Launcher_Dark'], 0.02))
                p_rail = under(s, d_rail - 0.05) + Vector((sign * 0.50, 0, 0))
                p_jaw = Vector((jaw_x, a.y + 0.05, a.z - 0.32))
                objs.append(beam_between("Clamp arm", p_rail, p_jaw, 0.12, 0.13, M['Launcher_Olive'], 0.025))
                objs.append(cylinder("Clamp pivot pin", (p_rail.x, p_rail.y, p_rail.z), 0.055, 0.22, M['Launcher_Dark'], axis='X', verts=8))
            objs.append(box("Saddle roller bar", (0, a.y - under(s, d_rail).y + c.y, c.z + 0.10), (beam_w * 0.86, 0.26, 0.09), M['Launcher_Olive'], 0.025))
    # rear blast deflector (copper, heat-blackened centre)
    objs.append(box("Blast deflector", (0, 2.92, -0.56), (1.86, 0.18, 1.42), M['Metal_Copper'], 0.04, rot=(-0.27, 0, 0)))
    objs.append(box("Blast deflector soot plate", (0, 2.79, -0.58), (1.30, 0.10, 0.86), M['Soot_Ash'], 0.03, rot=(-0.27, 0, 0)))
    objs.append(box("Blast deflector ember slot", (0, 2.86, -0.99), (0.86, 0.06, 0.07), M['Launcher_Emit'], 0.012, rot=(-0.27, 0, 0)))
    for sign in (-1, 1):
        objs.append(box("Deflector rib", (sign * 0.82, 2.945, -0.56), (0.09, 0.24, 1.46), M['Launcher_Dark'], 0.025, rot=(-0.27, 0, 0)))

    # rear service / erector gantry masts + top crossbeam reaching the envelope height (top ~2.45)
    mast_x = 1.94
    mast_y = 1.78
    for sign in (-1, 1):
        px = sign * mast_x
        objs.append(box("Rear gantry mast", (px, mast_y, 0.92), (0.13, 0.16, 2.94), M['Launcher_Dark'], 0.03))
        objs.append(box("Mast foot plate", (px, mast_y, -0.50), (0.30, 0.42, 0.12), M['Launcher_Sand'], 0.03))
        for k in range(4):
            zz = -0.15 + k * 0.68
            objs.append(box("Mast collar", (px, mast_y, zz), (0.18, 0.21, 0.10), M['Launcher_Sand'], 0.018))
            if k < 3:
                objs.append(rod_between("Mast diagonal", (px, mast_y, zz), (px, mast_y + 0.62, zz + 0.68), 0.032, M['Launcher_Dark'], verts=6))
                objs.append(rod_between("Mast diagonal", (px, mast_y, zz + 0.68), (px, mast_y + 0.62, zz), 0.032, M['Launcher_Dark'], verts=6))
        objs.append(rod_between("Mast outer brace", (px, mast_y, 2.32), (sign * 1.10, 0.65, 0.52), 0.036, M['Launcher_Dark'], verts=6))
        objs.append(box("Mast ember strip", (px - sign * 0.075, mast_y, 1.75), (0.03, 0.05, 0.55), M['Launcher_Emit'], 0.01))
    objs.append(box("Gantry crossbeam", (0, mast_y, 2.26), (3.88, 0.20, 0.20), M['Launcher_Sand'], 0.04))
    objs.append(box("Gantry crossbeam hazard", (0, mast_y - 0.105, 2.26), (1.26, 0.035, 0.14), M['Launcher_Olive'], 0.012))
    for hx in (-0.75, 0.0, 0.75):
        objs.append(box("Gantry work light", (hx, mast_y - 0.12, 2.15), (0.28, 0.09, 0.07), M['Launcher_Emit'], 0.014))
    objs.append(cylinder("Gantry beacon", (0, mast_y, 2.42), 0.075, 0.12, M['Launcher_Emit'], verts=10))
    objs.append(cylinder("Gantry beacon base", (0, mast_y, 2.365), 0.09, 0.035, M['Launcher_Dark'], verts=10))
    # hanging umbilicals from crossbeam toward rocket service ports
    sag_cable(objs, "Gantry umbilical A", (-0.55, mast_y - 0.05, 2.20), (-0.52, 0.86, 0.86), 0.20, 0.035, M['Launcher_Dark'], segments=5)
    sag_cable(objs, "Gantry umbilical B", (0.55, mast_y - 0.05, 2.20), (0.56, 1.02, 1.02), 0.16, 0.035, M['Launcher_Dark'], segments=5)
    objs.append(box("Umbilical connector", (-0.53, 0.84, 0.82), (0.14, 0.16, 0.20), M['Launcher_Dark'], 0.03))
    objs.append(box("Umbilical connector", (0.57, 1.00, 0.98), (0.14, 0.16, 0.20), M['Launcher_Dark'], 0.03))
    # exhaust stacks (rear sides, soot-coated)
    for sign in (-1, 1):
        sx = sign * 0.99
        objs.append(rod_between("Exhaust stack", (sx, 2.82, -0.66), (sx, 2.98, 1.42), 0.075, M['Launcher_Dark'], verts=10))
        objs.append(rod_between("Exhaust stack shield", (sx, 2.85, 0.30), (sx, 2.95, 1.10), 0.105, M['Soot_Ash'], verts=10))
        objs.append(cylinder("Exhaust stack cap", (sx, 2.99, 1.44), 0.10, 0.06, M['Soot_Ash'], verts=10))
    # deck details: cable drum, stowage crates, hatches, snow-free ash drift
    objs.append(box("Deck hatch", (0.10, -1.15, -0.545), (0.44, 0.44, 0.035), M['Soot_Ash'], 0.014))
    objs.append(box("Deck hatch latch", (0.10, -1.30, -0.525), (0.16, 0.05, 0.02), M['Metal_Copper'], 0.005))
    objs.append(box("Stowage crate", (-0.64, -1.55, -0.40), (0.46, 0.54, 0.30), M['Soot_Ash'], 0.035))
    objs.append(box("Stowage crate stripe", (-0.64, -1.83, -0.40), (0.38, 0.035, 0.18), M['Launcher_Olive'], 0.01))
    objs.append(cylinder("Cable drum", (0.68, 0.86, -0.36), 0.17, 0.24, M['Launcher_Dark'], axis='X', verts=12))
    objs.append(cylinder("Cable reel wrap", (0.68, 0.86, -0.36), 0.125, 0.28, M['Metal_Copper'], axis='X', verts=12))

    # ---------------- tier upgrades ----------------
    if tier >= 1:
        # extra pod armour + roof/bull bars + additional hydraulic ram pair + more piping/lamps
        for sign in (-1, 1):
            for pi, py in enumerate((-1.58, 1.58)):
                objs.append(box("Pod applique armour", (sign * 2.075, py + 0.35, -0.78), (0.055, 0.92, 0.44), M['Launcher_Sand'], 0.025))
                bolt_row(objs, "Applique bolt", (sign * 2.11, py + 0.02, -0.60), (sign * 2.11, py + 0.68, -0.60), 4, M['Launcher_Dark'], size=(0.024, 0.05, 0.05))
            objs.append(box("Cab roof applique", (cab_x, cab_y, 0.585), (0.88, 0.88, 0.055), M['Launcher_Sand'], 0.022))
            objs.append(box("Cab side armour", (cab_x - sign * 0.55, cab_y, 0.12), (0.07, 0.82, 0.52), M['Soot_Ash'], 0.028))
            objs.append(rod_between("Bumper guard post", (sign * 0.55, -2.92, -0.74), (sign * 0.55, -3.04, -0.26), 0.045, M['Launcher_Dark'], verts=8))
            # extra erector ram pair
            erector_ram(sign, (sign * 0.62, -0.35, -0.44), 0.95, 0.96, barrel_r=0.085, piston_r=0.045)
            # extra copper loop along rear side deck
            rod_path(objs, "Rear copper pipe", [(sign * 0.90, 1.20, -0.42), (sign * 0.90, 2.05, -0.42), (sign * 0.90, 2.55, -0.34)], 0.036, M['Metal_Copper'], verts=8)
        objs.append(rod_between("Bumper guard bar", (-0.66, -3.04, -0.26), (0.66, -3.04, -0.26), 0.045, M['Launcher_Dark'], verts=8))
        objs.append(box("Deck toolbox", (0.62, -1.92, -0.40), (0.52, 0.62, 0.30), M['Soot_Ash'], 0.035))
        objs.append(box("Toolbox copper latch", (0.62, -2.24, -0.38), (0.16, 0.035, 0.07), M['Metal_Copper'], 0.01))

    if tier >= 2:
        # heat shielding wings, rail heat blankets, second strut pair, APU + coolant tanks, manifold
        for sign in (-1, 1):
            objs.append(box("Deflector side wing", (sign * 1.34, 2.88, -0.58), (0.86, 0.15, 1.30), M['Soot_Ash'], 0.035, rot=(-0.27, 0, sign * -0.10)))
            objs.append(box("Deflector wing copper edge", (sign * 1.70, 2.86, -0.58), (0.14, 0.18, 1.34), M['Metal_Copper'], 0.025, rot=(-0.27, 0, sign * -0.10)))
            # rail heat blanket panels along the rail side
            mid = under(-0.2, d_rail) + Vector((sign * 0.58, 0, 0.10))
            objs.append(beam_between("Rail heat blanket", under(-1.2, d_rail + 0.04) + Vector((sign * 0.58, 0, 0)), under(0.8, d_rail + 0.04) + Vector((sign * 0.58, 0, 0)), 0.06, 0.30, M['Soot_Ash'], 0.02))
            objs.append(beam_between("Rail copper trim", under(-1.2, d_rail - 0.02) + Vector((sign * 0.58, 0, 0.14)), under(0.8, d_rail - 0.02) + Vector((sign * 0.58, 0, 0.14)), 0.05, 0.06, M['Metal_Copper'], 0.015))
            # front secondary strut pair
            tip = under(1.32, d_rail - 0.04) + Vector((sign * 0.42, 0, 0))
            base = Vector((sign * 0.42, -0.72, -0.54))
            objs.append(beam_between("Front secondary strut", base, tip, 0.095, 0.095, M['Launcher_Dark'], 0.022))
            # coolant tank cylinders on rear side deck
            objs.append(cylinder("Coolant tank", (sign * 0.98, 2.22, -0.22), 0.16, 0.72, M['Metal_Copper'], axis='Y', verts=12))
            objs.append(box("Coolant tank strap", (sign * 0.98, 2.05, -0.22), (0.36, 0.07, 0.36), M['Launcher_Dark'], 0.02))
            objs.append(cylinder("Tank valve", (sign * 0.98, 2.60, -0.22), 0.075, 0.10, M['Launcher_Dark'], axis='Y', verts=8))
            # more pod vents + lamps
            for k in range(3):
                objs.append(box("Pod forward vent", (sign * 2.065, -2.26 + k * 0.11, -0.78), (0.045, 0.06, 0.26), M['Metal_Copper'], 0.008, rot=(0, 0, sign * 0.3)))
        # APU box on front-right deck with copper exhaust
        objs.append(box("APU unit", (-0.62, -0.62, -0.36), (0.50, 0.62, 0.36), M['Launcher_Dark'], 0.04))
        for k in range(4):
            objs.append(box("APU louver", (-0.62, -0.86 + k * 0.09, -0.18), (0.38, 0.05, 0.03), M['Metal_Copper'], 0.006))
        objs.append(rod_between("APU exhaust", (-0.80, -0.34, -0.26), (-0.86, -0.20, 0.36), 0.05, M['Metal_Copper'], verts=8))
        # copper manifold across rear deck
        rod_path(objs, "Copper manifold", [(-0.98, 2.40, -0.50), (-0.40, 2.62, -0.44), (0.40, 2.62, -0.44), (0.98, 2.40, -0.50)], 0.042, M['Metal_Copper'], verts=8)
        objs.append(cylinder("Manifold junction", (0.0, 2.62, -0.44), 0.075, 0.20, M['Launcher_Dark'], axis='X', verts=10))

    if tier >= 3:
        # heavy A-frame gantry portal over the rocket + reinforced clamps + extra armour + ember vent arrays
        gy = 0.92
        for sign in (-1, 1):
            px = sign * 1.06
            objs.append(box("Gantry pylon", (px, gy, 0.62), (0.18, 0.24, 2.30), M['Launcher_Sand'], 0.04))
            objs.append(box("Gantry pylon foot", (px, gy, -0.42), (0.38, 0.52, 0.22), M['Launcher_Dark'], 0.04))
            objs.append(beam_between("Gantry rear brace", (px, gy + 0.86, -0.42), (px, gy, 1.62), 0.10, 0.10, M['Soot_Ash'], 0.025))
            objs.append(beam_between("Gantry front brace", (px, gy - 0.66, -0.42), (px, gy, 1.42), 0.09, 0.09, M['Launcher_Olive'], 0.022))
            objs.append(box("Gantry pylon copper strip", (px - sign * 0.095, gy, 1.05), (0.025, 0.11, 1.34), M['Metal_Copper'], 0.012))
            bolt_row(objs, "Pylon bolt", (px, gy - 0.13, -0.20), (px, gy - 0.13, 1.55), 5, M['Launcher_Dark'], size=(0.04, 0.03, 0.045))
            # heavy armoured track end plates
            objs.append(box("Pod outer end armour", (sign * 2.03, -2.74, -0.76), (0.12, 0.20, 0.66), M['Launcher_Olive'], 0.03))
            objs.append(box("Pod outer end armour rear", (sign * 2.03, 2.74, -0.76), (0.12, 0.20, 0.66), M['Launcher_Olive'], 0.03))
            # ember vent array along deck edges
            for k in range(3):
                objs.append(box("Deck ember vent", (sign * 0.92, -1.20 + k * 0.14, -0.53), (0.24, 0.075, 0.04), M['Launcher_Emit'], 0.01))
            # reinforced front clamp arms
            objs.append(box("Reinforced clamp plate", (sign * 1.13, axis(0.15).y + 0.05, axis(0.15).z - 0.05), (0.10, 0.46, 0.58), M['Soot_Ash'], 0.035))
        objs.append(box("Gantry crossbeam", (0, gy, 1.76), (2.46, 0.24, 0.24), M['Launcher_Sand'], 0.045))
        objs.append(box("Gantry crossbeam hazard", (0, gy - 0.13, 1.76), (1.05, 0.04, 0.17), M['Launcher_Olive'], 0.012))
        objs.append(box("Gantry beam top brace", (0, gy + 0.26, 1.94), (2.0, 0.12, 0.12), M['Launcher_Dark'], 0.025))
        for hx in (-0.62, 0.0, 0.62):
            objs.append(box("Gantry portal lamp", (hx, gy - 0.14, 1.62), (0.28, 0.08, 0.075), M['Launcher_Emit'], 0.014))
        objs.append(box("Gantry copper header", (0, gy - 0.13, 1.90), (2.30, 0.07, 0.07), M['Metal_Copper'], 0.02))
        # rear counterweight armour + soot skirt extension + extra copper drop lines
        objs.append(box("Rear armour counterweight", (0, 3.08, -1.05), (1.86, 0.22, 0.44), M['Soot_Ash'], 0.045))
        objs.append(box("Counterweight hazard", (0, 3.20, -1.05), (1.30, 0.035, 0.16), M['Launcher_Olive'], 0.012))
        for sign in (-1, 1):
            objs.append(rod_between("Gantry copper drop", (sign * 0.92, gy, 1.88), (sign * 0.92, gy - 0.30, 0.92), 0.035, M['Metal_Copper'], verts=8))
        clump(objs, "Ash pile", (0.30, 2.55, -0.50), (0.34, 0.26, 0.07), M['Soot_Ash'], seed=131, jitter=0.25)

    root = join(objs, f"VolcanicLauncher_Tier{tier}")
    root.data.name = f"VolcanicLauncher_Tier{tier}_Mesh"
    return root


def build_launcher(tier):
    reset_scene(); M = make_materials()
    root = volcanic_launcher(tier, M)
    path = os.path.join(MODELS, "Vehicles", f"VolcanicLauncher_Tier{tier}.fbx")
    report_bounds_and_export(root, None, path, os.path.join(SRC, f"VolcanicLauncher_Tier{tier}.blend"),
                             f"VolcanicLauncher_Tier{tier}",
                             {"length": 6.50, "width": 4.20, "height": 4.50, "bottom": -2.05, "top_max": 2.47, "tol": 0.42, "bottom_tol": 0.02})


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(args)
    for t in range(4):
        if not only or "rockets" in only or f"rocket{t}" in only:
            build_rocket(t)
        if not only or "launchers" in only or f"launcher{t}" in only:
            build_launcher(t)
