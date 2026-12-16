"""Builds Blender-authored Megapolis Atoll hardware: Skyline Dart rockets T0-T3 and city gantry launchers T0-T3.
Run: blender --background --python Tools/RealHardware/blender/build_megapolis_vehicles.py [-- rockets|launchers|rocket0..3|launcher0..3]
Coordinates: rockets nose -Y (Unity +Z), tail +Y = 2.97 anchor plane, up +Z, twin ion nozzles at x=+-0.23.
Launchers: forward = -Y, up +Z, ground z=-2.05.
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

STAGE = "Megapolis"
MODELS, SRC = stage_paths(STAGE)
THETA = math.radians(18.0)
C, S = math.cos(THETA), math.sin(THETA)


def make_materials():
    m = {}
    m['Hull_Ivory'] = material('Hull_Ivory', (0.040, 0.050, 0.085), 0.36, 0.38)     # graphite painted hull
    m['Hull_Orange'] = material('Hull_Orange', (0.025, 0.50, 0.46), 0.34, 0.36)      # teal accent paint
    m['Metal_Dark'] = material('Metal_Dark', (0.050, 0.056, 0.070), 0.86, 0.30)     # gunmetal intakes / engines
    m['Metal_Steel'] = material('Metal_Steel', (0.36, 0.39, 0.43), 0.92, 0.24)      # brushed steel collars / hardware
    m['Metal_Race'] = material('Metal_Race', (0.030, 0.034, 0.044), 0.72, 0.44)     # dark carbon / race steel
    m['Glass_Blue'] = material('Glass_Blue', (0.035, 0.16, 0.26), 0.45, 0.08)       # low canopy glass
    m['Emit_Ion'] = material('Emit_Ion', (0.55, 0.85, 1.0), 0.0, 0.35, (0.22, 0.62, 1.0), 7.0)
    # Launcher (6 slots total)
    m['Launcher_Sand'] = material('Launcher_Sand', (0.42, 0.49, 0.58), 0.30, 0.48)   # grey-blue painted steel
    m['Launcher_Olive'] = material('Launcher_Olive', (0.78, 0.52, 0.07), 0.28, 0.44)  # safety-yellow hazard paint
    m['Launcher_Dark'] = material('Launcher_Dark', (0.052, 0.060, 0.075), 0.68, 0.36)  # gunmetal lattice / machinery
    m['Concrete_Base'] = material('Concrete_Base', (0.48, 0.49, 0.50), 0.02, 0.72)  # concrete quay base
    m['Launcher_Emit'] = material('Launcher_Emit', (0.55, 0.88, 1.0), 0.0, 0.35, (0.36, 0.86, 1.0), 6.5)
    return m


# --------------------------------------------------------------------------- Skyline Dart rocket

SD_RINGS = [
    (-2.62, 0.02, 0.060, 0.055),
    (-2.30, 0.03, 0.175, 0.150),
    (-1.75, 0.04, 0.285, 0.235),
    (-1.05, 0.05, 0.375, 0.305),
    (-0.20, 0.05, 0.435, 0.350),
    (0.65, 0.05, 0.455, 0.365),
    (1.45, 0.05, 0.450, 0.360),
    (2.10, 0.04, 0.430, 0.345),
    (2.42, 0.04, 0.420, 0.330),
]
SD = interp_profile(SD_RINGS)
SD_SIDES = 12


def sd_band(objs, M, name, y, width, grow, mat, sides=SD_SIDES):
    cz, rx, rz = SD(y)
    objs.append(band(name, y, cz, rx, rz, width, mat, sides=sides, grow=grow))


def skyline_dart(tier, M):
    objs = []
    # needle nose (dark race steel) + graphite fuselage
    objs.append(loft_y("Needle nose", [
        (-3.13, 0, 0.02, 0.008, 0.008), (-2.98, 0, 0.02, 0.040, 0.036),
        (-2.80, 0, 0.022, 0.075, 0.066), (-2.60, 0, 0.02, 0.095, 0.085),
    ], M['Metal_Race'], sides=10, do_smooth=True))
    objs.append(loft_y("Skyline Dart hull", [(y, 0.0, cz, rx, rz) for (y, cz, rx, rz) in SD_RINGS], M['Hull_Ivory'], sides=SD_SIDES, do_smooth=True))
    sd_band(objs, M, "Teal nose ring", -2.52, 0.14, 0.012, M['Hull_Orange'])
    sd_band(objs, M, "Teal mid band", -0.42, 0.10, 0.012, M['Hull_Orange'])
    for yy in (-2.12, -1.55, -0.80, 0.12, 0.92, 1.66, 2.16):
        sd_band(objs, M, "Panel seam ring", yy, 0.032, 0.008, M['Metal_Dark'])
    for yy, cnt in ((-2.52, 10), (0.12, 14), (2.16, 12)):
        cz, rx, rz = SD(yy)
        bolt_ring(objs, "Ring fastener", yy, cz, rx + 0.02, rz + 0.02, cnt, M['Metal_Dark'], size=(0.035, 0.04, 0.035))

    # low glass canopy + dark frame hoops + sill
    canopy_rings = [
        (-1.74, 0, 0.265, 0.015, 0.010), (-1.56, 0, 0.340, 0.100, 0.058),
        (-1.22, 0, 0.395, 0.160, 0.100), (-0.88, 0, 0.395, 0.155, 0.096),
        (-0.66, 0, 0.350, 0.050, 0.028),
    ]
    objs.append(loft_y("Canopy glass", canopy_rings, M['Glass_Blue'], sides=12, do_smooth=True))
    for yy, zc, rx, rz in ((-1.54, 0.34, 0.108, 0.065), (-1.20, 0.395, 0.168, 0.107), (-0.88, 0.395, 0.163, 0.102), (-0.67, 0.35, 0.058, 0.036)):
        objs.append(loft_y("Canopy frame hoop", [(yy - 0.02, 0, zc, rx, rz), (yy + 0.02, 0, zc, rx, rz)], M['Metal_Dark'], sides=12, caps=False))
    objs.append(box("Canopy sill", (0, -1.20, 0.322), (0.44, 1.12, 0.045), M['Metal_Dark'], 0.018))
    objs.append(box("Canopy teal rail", (0, -1.20, 0.352), (0.38, 1.00, 0.022), M['Hull_Orange'], 0.008))

    # dorsal spine fairing + ion pinstripe
    objs.append(loft_y("Dorsal spine", [
        (-0.58, 0, 0.335, 0.028, 0.018), (-0.38, 0, 0.405, 0.105, 0.058), (0.42, 0, 0.44, 0.115, 0.062),
        (1.26, 0, 0.415, 0.085, 0.042), (1.52, 0, 0.365, 0.024, 0.014),
    ], M['Hull_Ivory'], sides=10, do_smooth=True))
    objs.append(box("Spine cap", (0, 0.40, 0.468), (0.075, 1.12, 0.03), M['Metal_Race'], 0.01))
    objs.append(box("Spine ion strip", (0, 0.40, 0.487), (0.028, 0.94, 0.016), M['Emit_Ion'], 0.005))
    objs.append(box("Airbrake panel", (0, 1.02, 0.435), (0.17, 0.42, 0.035), M['Metal_Race'], 0.012, rot=(0.16, 0, 0)))
    for k in range(3):
        objs.append(box("Airbrake slot", (0, 0.86 + k * 0.11, 0.462), (0.13, 0.035, 0.02), M['Metal_Steel'], 0.004))

    # side intake nacelles with teal shoulders
    for sign in (-1, 1):
        objs.append(box("Intake nacelle", (sign * 0.60, 0.24, -0.02), (0.30, 2.08, 0.43), M['Hull_Ivory'], 0.075))
        objs.append(box("Intake shoulder", (sign * 0.56, 0.22, 0.232), (0.21, 1.02, 0.055), M['Hull_Orange'], 0.02))
        objs.append(box("Intake teal band", (sign * 0.60, 0.74, -0.02), (0.312, 0.26, 0.444), M['Hull_Orange'], 0.045))
        objs.append(box("Intake mouth", (sign * 0.60, -0.83, -0.02), (0.225, 0.07, 0.32), M['Metal_Race'], 0.025))
        objs.append(box("Intake steel lip", (sign * 0.60, -0.865, -0.02), (0.30, 0.05, 0.40), M['Metal_Steel'], 0.02))
        objs.append(box("Intake splitter", (sign * 0.60, -0.94, -0.02), (0.035, 0.20, 0.36), M['Metal_Steel'], 0.008))
        objs.append(box("Nacelle steel rail", (sign * 0.752, 0.15, 0.02), (0.028, 1.30, 0.12), M['Metal_Steel'], 0.008))
        objs.append(box("Nacelle aft louver", (sign * 0.752, 1.06, 0.04), (0.03, 0.18, 0.26), M['Metal_Dark'], 0.008))
        for k in range(3):
            objs.append(box("Nacelle louver slat", (sign * 0.768, 1.06, 0.0 + k * 0.085), (0.02, 0.13, 0.045), M['Metal_Steel'], 0.004))

    # forward canards (teal with race-steel leading edge)
    for sign in (-1, 1):
        pts = [(sign * x, y) for (x, y) in [(0.20, -2.30), (0.94, -1.92), (0.94, -1.74), (0.20, -2.00)]]
        objs.append(extrude_xy("Canard", pts, 0.055, 0.03, M['Hull_Orange'], bevel=0.018))
        objs.append(rod_between("Canard dark edge", (sign * 0.22, -2.30, 0.03), (sign * 0.93, -1.92, 0.03), 0.024, M['Metal_Race'], verts=6))
        objs.append(box("Canard pivot", (sign * 0.25, -2.14, 0.03), (0.10, 0.24, 0.09), M['Metal_Dark'], 0.022))

    # swept aft blades + teal leading edge + dark tip + ion tail markers
    for sign in (-1, 1):
        pts = [(sign * x, y) for (x, y) in [(0.38, 1.16), (1.80, 2.48), (1.80, 2.80), (0.38, 2.74)]]
        objs.append(extrude_xy("Swept aft blade", pts, 0.085, -0.08, M['Hull_Ivory'], bevel=0.024))
        objs.append(rod_between("Blade teal edge", (sign * 0.40, 1.15, -0.08), (sign * 1.76, 2.44, -0.08), 0.030, M['Hull_Orange'], verts=6))
        objs.append(box("Blade dark tip", (sign * 1.72, 2.65, -0.08), (0.16, 0.34, 0.098), M['Metal_Race'], 0.018))
        objs.append(box("Blade root fairing", (sign * 0.52, 1.56, -0.05), (0.26, 1.42, 0.18), M['Hull_Orange'], 0.05))
        objs.append(box("Blade actuator", (sign * 0.90, 2.08, 0.035), (0.42, 0.24, 0.08), M['Metal_Steel'], 0.02))
        objs.append(box("Blade tail marker", (sign * 1.70, 2.61, -0.02), (0.10, 0.22, 0.035), M['Emit_Ion'], 0.01))
        # ventral strake
        objs.append(extrude_yz("Ventral strake", [(0.85, -0.26), (1.35, -0.62), (1.76, -0.58), (1.56, -0.24)], 0.05, sign * 0.30, M['Hull_Ivory'], bevel=0.013))

    # twin canted vertical tail fins (teal) up to z=1.22
    for sign in (-1, 1):
        fx = sign * 0.54
        objs.append(extrude_yz("Tail fin", [(1.52, 0.26), (2.14, 1.10), (2.44, 1.22), (2.52, 0.28)], 0.075, fx, M['Hull_Orange'], bevel=0.02))
        objs.append(rod_between("Tail fin leading edge", (fx, 1.52, 0.28), (fx, 2.14, 1.11), 0.026, M['Metal_Race'], verts=6))
        objs.append(box("Tail fin cap", (fx, 2.30, 1.19), (0.085, 0.34, 0.03), M['Metal_Race'], 0.01))
        objs.append(box("Tail fin ion tip", (fx, 2.44, 1.13), (0.085, 0.07, 0.15), M['Emit_Ion'], 0.012))
        objs.append(box("Fin root brace", (fx, 1.72, 0.28), (0.11, 0.44, 0.12), M['Metal_Dark'], 0.025))
    # ventral fin bottom -0.98
    objs.append(extrude_yz("Ventral fin", [(1.34, -0.20), (1.92, -0.90), (2.42, -0.98), (2.48, -0.16)], 0.07, 0.0, M['Metal_Race'], bevel=0.02))
    objs.append(box("Ventral fin ion edge", (0, 2.16, -0.955), (0.075, 0.40, 0.028), M['Emit_Ion'], 0.008))

    # hull side ion pinstripes (segmented along the fuselage) + teal accent pinstripe
    for sign in (-1, 1):
        for (y0, y1) in ((-2.15, -1.45), (-1.45, -0.65), (-0.65, 0.35), (0.35, 1.30), (1.30, 1.95)):
            cz0, rx0, rz0 = SD(y0); cz1, rx1, rz1 = SD(y1)
            p0 = (sign * (rx0 + 0.006), y0, cz0 + 0.105)
            p1 = (sign * (rx1 + 0.006), y1, cz1 + 0.105)
            objs.append(beam_between("Ion side pinstripe", p0, p1, 0.022, 0.045, M['Emit_Ion'], 0.004))
            objs.append(beam_between("Teal side pinstripe", (p0[0], y0, cz0 + 0.175), (p1[0], y1, cz1 + 0.175), 0.022, 0.040, M['Hull_Orange'], 0.004))

    # twin ion exhaust hardware at x=+-0.23 (matches GameBootstrap twin exhaust offsets)
    objs.append(loft_y("Twin engine housing", [
        (2.34, 0, 0.04, 0.425, 0.335), (2.52, 0, 0.04, 0.455, 0.355), (2.70, 0, 0.04, 0.420, 0.330),
    ], M['Metal_Race'], sides=SD_SIDES, do_smooth=True))
    sd_band(objs, M, "Teal engine band", 2.36, 0.16, 0.014, M['Hull_Orange'])
    for sign in (-1, 1):
        bx = sign * 0.23
        objs.append(loft_y("Ion engine bell", [
            (2.68, bx, 0.03, 0.150, 0.150), (2.79, bx, 0.03, 0.172, 0.172),
            (2.89, bx, 0.03, 0.200, 0.200), (2.97, bx, 0.03, 0.222, 0.222),
        ], M['Metal_Dark'], sides=14, do_smooth=True, caps=False))
        objs.append(band("Ion nozzle ring", 2.885, 0.03, 0.200, 0.200, 0.030, M['Emit_Ion'], sides=14, grow=0.010))
        objs.append(loft_y("Ion engine inner glow", [
            (2.72, bx, 0.03, 0.115, 0.115), (2.90, bx, 0.03, 0.172, 0.172), (2.957, bx, 0.03, 0.192, 0.192),
        ], M['Emit_Ion'], sides=14, caps=False))
        objs.append(cylinder("Ion exhaust glow disc", (bx, 2.945, 0.03), 0.135, 0.035, M['Emit_Ion'], axis='Y', verts=12))
        for k in range(6):
            a = TAU * k / 6
            objs.append(box("Ion nozzle petal", (bx + math.cos(a) * 0.208, 2.87, 0.03 + math.sin(a) * 0.208), (0.045, 0.14, 0.035), M['Metal_Steel'] if k % 2 == 0 else M['Metal_Dark'], 0.006, rot=(0, -a, 0)))
        objs.append(cylinder("Ion engine mount", (bx, 2.60, 0.03), 0.165, 0.18, M['Metal_Dark'], axis='Y', verts=12))
        # firewall heat tile
        objs.append(box("Engine firewall plate", (bx * 1.55, 2.62, 0.03), (0.10, 0.05, 0.38), M['Metal_Steel'], 0.015))

    # belly heat shield + ribs, RCS, antennas, service panels
    objs.append(box("Belly heat shield", (0, 0.42, -0.315), (0.50, 2.20, 0.06), M['Metal_Race'], 0.025))
    for yy in (-0.30, 0.30, 0.90, 1.50):
        objs.append(box("Heat shield rib", (0, yy, -0.345), (0.42, 0.06, 0.03), M['Metal_Steel'], 0.008))
    for sign in (-1, 1):
        for yy in (-1.86, -1.05, 0.05, 0.62):
            cz, rx, rz = SD(yy)
            objs.append(box("Side service panel", (sign * (rx + 0.012), yy, cz - 0.085), (0.032, 0.26, 0.19), M['Hull_Ivory'] if yy != 0.05 else M['Metal_Race'], 0.010))
            objs.append(box("Panel latch", (sign * (rx + 0.032), yy, cz - 0.03), (0.015, 0.085, 0.028), M['Metal_Steel'], 0.004))
        cz, rx, rz = SD(-1.38)
        objs.append(box("RCS block", (sign * (rx + 0.03), -1.38, cz + 0.02), (0.07, 0.17, 0.10), M['Metal_Dark'], 0.018))
        objs.append(box("RCS ion port", (sign * (rx + 0.07), -1.38, cz + 0.02), (0.022, 0.06, 0.04), M['Emit_Ion'], 0.006))
        cz, rx, rz = SD(1.82)
        for k in range(3):
            objs.append(box("Aft louver", (sign * (rx + 0.015), 1.68 + k * 0.13, cz + 0.12), (0.04, 0.055, 0.20), M['Metal_Dark'], 0.006, rot=(0, 0, sign * 0.32)))
        # nose sensors
        objs.append(rod_between("Nose sensor probe", (sign * 0.045, -2.86, 0.03), (sign * 0.07, -3.07, 0.045), 0.013, M['Metal_Steel'], verts=6, radius2=0.004))
        objs.append(rod_between("Dorsal blade antenna", (sign * 0.24, 0.72, 0.43), (sign * 0.28, 0.82, 0.66), 0.022, M['Metal_Race'], verts=6, radius2=0.007))
        objs.append(box("Nacelle root fence", (sign * 0.46, -0.62, 0.03), (0.035, 0.62, 0.20), M['Metal_Race'], 0.012, rot=(0, 0, 0)))

    # ---------------- tier hardware ----------------
    if tier >= 1:
        for sign in (-1, 1):
            bx = sign * 0.90
            objs.append(loft_y("Ramjet booster body", [
                (0.10, bx, 0.0, 0.022, 0.022), (0.24, bx, 0.0, 0.115, 0.115), (0.44, bx, 0.0, 0.165, 0.165),
                (2.06, bx, 0.0, 0.165, 0.165), (2.30, bx, 0.0, 0.145, 0.145),
            ], M['Hull_Ivory'], sides=12, do_smooth=True))
            objs.append(loft_y("Booster race nose", [
                (0.08, bx, 0.0, 0.02, 0.02), (0.22, bx, 0.0, 0.105, 0.105), (0.42, bx, 0.0, 0.150, 0.150), (0.56, bx, 0.0, 0.172, 0.172),
            ], M['Hull_Orange'], sides=12, do_smooth=True))
            objs.append(loft_y("Booster nozzle", [
                (2.28, bx, 0.0, 0.148, 0.148), (2.44, bx, 0.0, 0.130, 0.130), (2.60, bx, 0.0, 0.140, 0.140), (2.78, bx, 0.0, 0.185, 0.185),
            ], M['Metal_Dark'], sides=12, caps=False))
            objs.append(loft_y("Booster ion glow", [(2.56, bx, 0.0, 0.07, 0.07), (2.74, bx, 0.0, 0.145, 0.145)], M['Emit_Ion'], sides=12, caps=False))
            objs.append(cylinder("Booster ion disc", (bx, 2.68, 0.0), 0.12, 0.035, M['Emit_Ion'], axis='Y', verts=12))
            objs.append(band("Booster steel band", 1.34, 0.0, 0.165, 0.165, 0.085, M['Metal_Steel'], sides=12, grow=0.010))
            objs.append(band("Booster ion band", 1.50, 0.0, 0.165, 0.165, 0.030, M['Emit_Ion'], sides=12, grow=0.014))
            for yy in (0.72, 1.74):
                objs.append(box("Booster pylon", (sign * 0.785, yy, 0.0), (0.20, 0.34, 0.15), M['Metal_Dark'], 0.03))
            objs.append(rod_between("Booster feed pipe", (sign * 0.77, 0.98, 0.10), (sign * 0.77, 1.64, 0.10), 0.024, M['Metal_Steel'], verts=8))

    if tier >= 2:
        for sign in (-1, 1):
            # canard extension plates
            pts = [(sign * x, y) for (x, y) in [(0.88, -1.97), (1.14, -1.86), (1.10, -1.72), (0.88, -1.76)]]
            objs.append(extrude_xy("Canard extension", pts, 0.045, 0.03, M['Metal_Race'], bevel=0.013))
            # wingtip sensor pods (inside 1.80 width)
            bx = sign * 1.715
            objs.append(loft_y("Wingtip sensor pod", [
                (2.24, bx, -0.08, 0.018, 0.018), (2.36, bx, -0.08, 0.072, 0.072),
                (2.66, bx, -0.08, 0.074, 0.074), (2.82, bx, -0.08, 0.030, 0.030),
            ], M['Metal_Race'], sides=10, do_smooth=True))
            objs.append(cylinder("Wingtip pod ion lens", (bx, 2.26, -0.08), 0.026, 0.05, M['Emit_Ion'], axis='Y', verts=8))
            # nacelle strakes
            objs.append(box("Nacelle strake", (sign * 0.78, -0.38, -0.16), (0.05, 0.72, 0.14), M['Metal_Race'], 0.016))
        # dorsal sensor fairing behind canopy
        objs.append(loft_y("Dorsal sensor fairing", [
            (0.12, 0, 0.40, 0.03, 0.02), (0.32, 0, 0.47, 0.13, 0.065), (0.74, 0, 0.475, 0.13, 0.062), (0.98, 0, 0.43, 0.035, 0.02),
        ], M['Hull_Ivory'], sides=10, do_smooth=True))
        objs.append(box("Dorsal sensor teal strip", (0, 0.54, 0.535), (0.075, 0.46, 0.025), M['Hull_Orange'], 0.008))
        objs.append(box("Dorsal sensor ion eye", (0, 0.30, 0.53), (0.085, 0.10, 0.035), M['Emit_Ion'], 0.01))

    if tier >= 3:
        # reinforced collars, carbon armor panels, louver banks, fin reinforcement, extra strips
        sd_band(objs, M, "Forward reinforced collar", 0.12, 0.24, 0.034, M['Metal_Steel'])
        cz, rx, rz = SD(0.12)
        objs.append(band("Forward collar teal trim", 0.12, cz, rx, rz, 0.065, M['Hull_Orange'], sides=SD_SIDES, grow=0.052))
        sd_band(objs, M, "Aft reinforced collar", 1.64, 0.22, 0.034, M['Metal_Race'])
        objs.append(band("Aft collar ion trim", 1.64, *SD(1.64), 0.032, M['Emit_Ion'], sides=SD_SIDES, grow=0.05))
        for sign in (-1, 1):
            objs.append(box("Carbon side armor", (sign * 0.458, 0.86, 0.03), (0.065, 1.02, 0.34), M['Metal_Race'], 0.035))
            objs.append(box("Armor teal stripe", (sign * 0.498, 0.86, 0.13), (0.02, 0.82, 0.065), M['Hull_Orange'], 0.01))
            cz, rx, rz = SD(1.12)
            for k in range(3):
                objs.append(box("Armor louver", (sign * (rx + 0.032), 1.02 + k * 0.10, cz + 0.02), (0.042, 0.05, 0.25), M['Metal_Steel'], 0.008, rot=(0, 0, sign * 0.32)))
            # tail fin carbon reinforcement + main blade fence
            objs.append(box("Fin carbon plate", (sign * 0.54, 2.22, 0.92), (0.09, 0.30, 0.36), M['Metal_Race'], 0.025, rot=(-0.72, 0, 0)))
            objs.append(box("Blade fence", (sign * 1.22, 2.02, -0.025), (0.05, 0.56, 0.13), M['Hull_Orange'], 0.014, rot=(0, 0, sign * 0.70)))
            objs.append(box("Intake steel reinforcement", (sign * 0.60, -0.90, 0.15), (0.32, 0.09, 0.09), M['Metal_Steel'], 0.018))
            # extra ion pinstripe (lower)
            objs.append(box("Lower ion pinstripe", (sign * 0.43, 0.62, -0.18), (0.022, 1.16, 0.035), M['Emit_Ion'], 0.006))
        objs.append(box("Dorsal reinforced rib", (0, 0.86, 0.49), (0.13, 0.85, 0.055), M['Metal_Race'], 0.02))
        objs.append(box("Dorsal rib ion wire", (0, 0.86, 0.522), (0.045, 0.72, 0.018), M['Emit_Ion'], 0.005))
        sd_band(objs, M, "Tail reinforcement ring", 2.30, 0.09, 0.018, M['Metal_Steel'])

    root = join(objs, f"SkylineDart_Tier{tier}")
    root.data.name = f"SkylineDart_Tier{tier}_Mesh"
    return root


def build_rocket(tier):
    reset_scene(); M = make_materials()
    root = skyline_dart(tier, M)
    anchor = bpy.data.objects.new("Nozzle anchor", None)
    bpy.context.collection.objects.link(anchor)
    anchor.location = (0, 2.97, 0.02)
    anchor.empty_display_size = 0.3
    path = os.path.join(MODELS, "Vehicles", f"SkylineDart_Tier{tier}.fbx")
    report_bounds_and_export(root, anchor, path, os.path.join(SRC, f"SkylineDart_Tier{tier}.blend"),
                             f"SkylineDart_Tier{tier}",
                             {"length": 6.10, "width": 3.60, "height": 2.20, "tail": -2.97, "tol": 0.20, "tail_tol": 0.03})


# --------------------------------------------------------------------------- Megapolis city gantry launcher

def axis(s):
    return Vector((0.0, -C * s, 0.35 + S * s))


def under(s, d):
    return Vector((0.0, -C * s - S * d, 0.35 + S * s - C * d))


def megapolis_launcher(tier, M):
    objs = []
    # ----- concrete quay base slab (bottom z=-2.05, top -1.55)
    objs.append(box("Concrete quay base", (0, 0.0, -1.80), (4.08, 6.36, 0.50), M['Concrete_Base'], 0.06))
    for yy in (-1.62, 0.0, 1.60):
        objs.append(box("Quay expansion joint", (0, yy, -1.548), (3.96, 0.045, 0.02), M['Launcher_Dark'], 0.004))
    for xx in (-1.02, 1.02):
        objs.append(box("Quay longitudinal joint", (xx, 0, -1.548), (0.045, 6.24, 0.02), M['Launcher_Dark'], 0.004))
    # hazard edge blocks (alternating yellow/dark) front and rear
    for k in range(6):
        for yy in (-3.10, 3.10):
            objs.append(box("Quay hazard block", (-1.25 + k * 0.50, yy, -1.535), (0.32, 0.11, 0.035), M['Launcher_Olive'] if k % 2 == 0 else M['Launcher_Dark'], 0.008, rot=(0, 0.6, 0)))
    for k in range(4):
        for xx in (-1.96, 1.96):
            objs.append(box("Quay side hazard block", (xx, -0.9 + k * 0.60, -1.535), (0.11, 0.32, 0.035), M['Launcher_Olive'] if k % 2 == 0 else M['Launcher_Dark'], 0.008, rot=(0.6, 0, 0)))
    # corner steel fenders + concrete plinths + bollards
    for sign in (-1, 1):
        for yy in (-2.92, 2.92):
            objs.append(box("Quay corner fender", (sign * 2.05, yy, -1.78), (0.10, 0.46, 0.40), M['Launcher_Dark'], 0.03))
            objs.append(box("Concrete plinth", (sign * 1.72, yy * 0.86, -1.40), (0.56, 0.56, 0.32), M['Concrete_Base'], 0.045))
            objs.append(box("Plinth anchor plate", (sign * 1.72, yy * 0.86, -1.235), (0.40, 0.40, 0.035), M['Metal_Steel'], 0.012))
            bolt_row(objs, "Anchor bolt", (sign * 1.72 - 0.13, yy * 0.86, -1.21), (sign * 1.72 + 0.13, yy * 0.86, -1.21), 2, M['Launcher_Dark'], size=(0.04, 0.04, 0.04))
        for yy in (-1.95, 1.95):
            bx = sign * 1.88
            objs.append(cylinder("Mooring bollard", (bx, yy, -1.36), 0.10, 0.38, M['Metal_Steel'], verts=10))
            objs.append(cylinder("Bollard cap", (bx, yy, -1.15), 0.15, 0.07, M['Metal_Steel'], verts=10))
            objs.append(cylinder("Bollard base", (bx, yy, -1.52), 0.17, 0.07, M['Launcher_Dark'], verts=10))

    # ----- steel lattice/truss gantry tower (rear): footprint x +-1.05, y 1.52..2.56, top 2.26
    tx, ty0, ty1 = 1.05, 1.52, 2.56
    z_top = 2.12
    for sign in (-1, 1):
        for yy in (ty0, ty1):
            objs.append(box("Tower leg", (sign * tx, yy, 0.285), (0.14, 0.14, 3.67), M['Launcher_Dark'], 0.025))
            objs.append(box("Tower foot plate", (sign * tx, yy, -1.52), (0.34, 0.34, 0.07), M['Launcher_Dark'], 0.02))
            bolt_row(objs, "Tower foot bolt", (sign * tx - 0.10, yy, -1.48), (sign * tx + 0.10, yy, -1.48), 2, M['Metal_Steel'], size=(0.035, 0.035, 0.035))
            # yellow hazard wraps at base + mid
            objs.append(box("Tower hazard wrap", (sign * tx, yy, -1.15), (0.17, 0.17, 0.34), M['Launcher_Olive'], 0.018))
            objs.append(box("Tower hazard wrap b", (sign * tx, yy, 1.22), (0.165, 0.165, 0.16), M['Launcher_Olive'], 0.012))
    levels = (-1.48, -0.78, -0.08, 0.62, 1.32, 1.92, z_top)
    for li, zz in enumerate(levels):
        for yy in (ty0, ty1):
            objs.append(box("Tower horizontal beam", (0, yy, zz), (2*tx + 0.16, 0.11, 0.11), M['Launcher_Dark'], 0.02))
        for sign in (-1, 1):
            objs.append(box("Tower side beam", (sign * tx, 0.5*(ty0+ty1), zz), (0.11, ty1 - ty0 + 0.12, 0.11), M['Launcher_Dark'], 0.02))
        # gusset plates on front/rear faces
        if li in (1, 3, 5):
            for sign in (-1, 1):
                objs.append(box("Tower gusset", (sign * (tx - 0.13), ty0 - 0.06, zz + 0.20), (0.24, 0.045, 0.46), M['Launcher_Sand'], 0.02))
    # diagonal X braces on front, rear and side faces per bay
    for li in range(len(levels) - 1):
        z0, z1 = levels[li], levels[li + 1]
        for sign in (-1, 1):
            objs.append(rod_between("Tower front brace", (-tx, ty0, z0), (tx, ty0, z1), 0.034, M['Launcher_Dark'], verts=6))
            objs.append(rod_between("Tower front brace", (tx, ty0, z0), (-tx, ty0, z1), 0.034, M['Launcher_Dark'], verts=6))
            objs.append(rod_between("Tower rear brace", (-tx, ty1, z0), (tx, ty1, z1), 0.034, M['Launcher_Dark'], verts=6))
            objs.append(rod_between("Tower side brace", (sign * tx, ty0, z0), (sign * tx, ty1, z1), 0.030, M['Launcher_Dark'], verts=6))
    # tower grey-blue field panels (lower bays) + access ladder on rear face
    objs.append(box("Tower panel left", (-0.52, ty0 - 0.075, -1.13), (0.86, 0.045, 0.56), M['Launcher_Sand'], 0.02))
    objs.append(box("Tower panel right", (0.52, ty0 - 0.075, 0.26), (0.86, 0.045, 0.56), M['Launcher_Sand'], 0.02))
    objs.append(box("Tower panel upper", (0.52, ty0 - 0.075, 0.96), (0.86, 0.045, 0.54), M['Launcher_Sand'], 0.02))
    for k in range(9):
        objs.append(box("Tower ladder rung", (0.42, ty1 + 0.09, -1.30 + k * 0.36), (0.34, 0.045, 0.04), M['Metal_Steel'], 0.008))
    for xx in (0.26, 0.58):
        objs.append(box("Tower ladder rail", (xx, ty1 + 0.07, 0.25), (0.04, 0.045, 3.40), M['Launcher_Dark'], 0.008))
    # top platform, railings, equipment, beacon mast to 2.44
    objs.append(box("Tower top platform", (0, 2.04, z_top + 0.055), (2.42, 1.30, 0.10), M['Metal_Steel'], 0.025))
    for sign in (-1, 1):
        objs.append(rod_between("Platform rail top", (sign * 1.12, 1.45, z_top + 0.31), (sign * 1.12, 2.62, z_top + 0.31), 0.026, M['Metal_Steel'], verts=6))
        for yy in (1.46, 2.04, 2.61):
            objs.append(rod_between("Platform rail post", (sign * 1.12, yy, z_top + 0.10), (sign * 1.12, yy, z_top + 0.31), 0.026, M['Metal_Steel'], verts=6))
    for yy in (1.45, 2.62):
        objs.append(rod_between("Platform front rail", (-1.12, yy, z_top + 0.31), (1.12, yy, z_top + 0.31), 0.026, M['Metal_Steel'], verts=6))
    objs.append(box("Platform equipment cabinet", (-0.62, 2.10, 2.335), (0.56, 0.48, 0.22), M['Launcher_Sand'], 0.03))
    objs.append(box("Cabinet vent", (-0.62, 1.845, 2.34), (0.42, 0.03, 0.13), M['Launcher_Dark'], 0.008))
    objs.append(cylinder("Tower beacon mast", (0.72, 2.28, 2.31), 0.035, 0.18, M['Launcher_Dark'], verts=8))
    objs.append(box("Tower beacon lamp", (0.72, 2.28, 2.415), (0.11, 0.11, 0.10), M['Launcher_Emit'], 0.02))
    objs.append(rod_between("Tower antenna", (-0.95, 2.50, z_top + 0.10), (-0.98, 2.56, z_top + 0.17), 0.018, M['Launcher_Dark'], verts=6))
    objs.append(rod_between("Tower whip antenna", (0.92, 1.56, z_top + 0.10), (0.96, 1.52, 2.44), 0.02, M['Launcher_Dark'], verts=6, radius2=0.006))

    # ----- elevated inclined cradle / rail at 18 deg (rear trunnion on tower, front A-frame pedestal)
    d_rail = 0.60
    for sign in (-1, 1):
        x = sign * 0.36
        objs.append(beam_between("Launch rail", under(-2.72, d_rail) + Vector((x, 0, 0)), under(2.24, d_rail) + Vector((x, 0, 0)), 0.13, 0.17, M['Metal_Steel'], 0.028))
        objs.append(beam_between("Rail dark cap", under(-2.74, d_rail + 0.015) + Vector((x, 0, 0)), under(-2.42, d_rail + 0.015) + Vector((x, 0, 0)), 0.145, 0.185, M['Launcher_Olive'], 0.02))
        objs.append(beam_between("Rail front cap", under(2.02, d_rail + 0.015) + Vector((x, 0, 0)), under(2.26, d_rail + 0.015) + Vector((x, 0, 0)), 0.145, 0.185, M['Launcher_Olive'], 0.02))
    for s in (-2.48, -1.92, -1.36, -0.80, -0.24, 0.32, 0.88, 1.44, 1.98):
        c = under(s, d_rail)
        objs.append(beam_between("Rail cross tie", (-0.44, c.y, c.z), (0.44, c.y, c.z), 0.12, 0.13, M['Launcher_Dark'], 0.02))
    # rear trunnion drum at tower front
    tr = under(-1.82, d_rail + 0.24)
    objs.append(cylinder("Cradle trunnion drum", (0, tr.y, tr.z), 0.27, 1.34, M['Launcher_Dark'], axis='X', verts=14))
    for sign in (-1, 1):
        objs.append(cylinder("Trunnion steel cap", (sign * 0.69, tr.y, tr.z), 0.18, 0.10, M['Metal_Steel'], axis='X', verts=12))
        objs.append(box("Trunnion bracket", (sign * 0.88, tr.y + 0.02, tr.z - 0.04), (0.30, 0.34, 0.50), M['Launcher_Dark'], 0.04))
    # front A-frame pedestal (from quay top -1.55 to rail underside ~0.20 at y=-1.55)
    for sign in (-1, 1):
        objs.append(beam_between("Front pedestal leg", (sign * 0.72, -1.86, -1.50), (sign * 0.40, -1.55, 0.15), 0.13, 0.13, M['Launcher_Dark'], 0.025))
        objs.append(beam_between("Front pedestal leg", (sign * 0.72, -1.24, -1.50), (sign * 0.40, -1.55, 0.15), 0.13, 0.13, M['Launcher_Dark'], 0.025))
        objs.append(box("Pedestal foot plate", (sign * 0.72, -1.86, -1.51), (0.34, 0.34, 0.07), M['Metal_Steel'], 0.02))
        objs.append(box("Pedestal foot plate", (sign * 0.72, -1.24, -1.51), (0.34, 0.34, 0.07), M['Metal_Steel'], 0.02))
        objs.append(box("Pedestal cross brace", (sign * 0.55, -1.55, -0.72), (0.12, 0.62, 0.10), M['Launcher_Dark'], 0.02))
        objs.append(box("Pedestal bearing", (sign * 0.40, -1.55, 0.20), (0.22, 0.30, 0.22), M['Launcher_Olive'], 0.03))
    objs.append(box("Pedestal tie beam", (0, -1.55, -0.72), (1.04, 0.10, 0.10), M['Launcher_Dark'], 0.02))
    # hydraulic erector rams from quay footings to cradle front
    for sign in (-1, 1):
        base = Vector((sign * 0.62, 0.28, -1.38))
        tip = under(1.10, d_rail + 0.10) + Vector((sign * 0.40, 0, 0))
        mid = base.lerp(tip, 0.58)
        objs.append(rod_between("Erector cylinder", base, mid, 0.105, M['Launcher_Dark'], verts=10))
        objs.append(rod_between("Erector steel piston", mid, tip, 0.055, M['Metal_Steel'], verts=8))
        objs.append(box("Erector footing", (base.x, base.y, -1.47), (0.44, 0.44, 0.16), M['Concrete_Base'], 0.03))
        objs.append(cylinder("Erector pivot", (base.x, base.y, base.z), 0.13, 0.18, M['Launcher_Dark'], axis='X', verts=10))
        # front support strut
        objs.append(beam_between("Front rail support", (sign * 0.36, -2.02, -1.50), under(1.92, d_rail + 0.02) + Vector((sign * 0.36, 0, 0)), 0.085, 0.085, M['Launcher_Dark'], 0.02))
    # cradle saddles + yellow clamp arms
    stations = [(-1.85, 0.98, None), (-1.15, 0.98, 0.505), (-0.25, 0.98, 0.48), (0.65, 0.98, 0.375), (1.55, 0.98, 0.30), (2.08, 0.86, None)]
    for s, w, jaw_x in stations:
        c = under(s, d_rail)
        objs.append(box("Cradle saddle", (0, c.y, c.z - 0.14), (w, 0.20, 0.18), M['Launcher_Dark'], 0.035))
        a = axis(s)
        if jaw_x is not None:
            for sign in (-1, 1):
                jx = sign * jaw_x
                objs.append(box("Clamp jaw", (jx, a.y + 0.03, a.z - 0.08), (0.10, 0.28, 0.34), M['Launcher_Olive'], 0.03))
                objs.append(box("Clamp jaw pad", (jx - sign * 0.045, a.y + 0.03, a.z - 0.08), (0.035, 0.22, 0.26), M['Launcher_Dark'], 0.015))
                p_rail = under(s, d_rail - 0.02) + Vector((sign * 0.42, 0, 0))
                p_jaw = Vector((jx, a.y + 0.03, a.z - 0.26))
                objs.append(beam_between("Clamp arm", p_rail, p_jaw, 0.095, 0.105, M['Launcher_Olive'], 0.02))
                objs.append(cylinder("Clamp pivot", (p_rail.x, p_rail.y, p_rail.z), 0.05, 0.20, M['Metal_Steel'], axis='X', verts=8))
            objs.append(box("Saddle roller pad", (0, c.y, c.z + 0.03), (w * 0.82, 0.24, 0.08), M['Launcher_Olive'], 0.02))

    # ----- gantry arms / clamps / umbilicals from tower to rocket upper-mid body
    for sign in (-1, 1):
        elbow = Vector((sign * 0.72, 0.40, 0.66))
        tower_hi = Vector((sign * 1.02, 1.60, 1.02))
        tower_lo = Vector((sign * 1.02, 1.60, 0.42))
        objs.append(beam_between("Gantry arm upper", tower_hi, elbow, 0.095, 0.095, M['Metal_Steel'], 0.022))
        objs.append(beam_between("Gantry arm lower", tower_lo, elbow, 0.085, 0.085, M['Launcher_Dark'], 0.02))
        objs.append(rod_between("Gantry arm web", tower_hi.lerp(tower_lo, 0.5), elbow, 0.030, M['Launcher_Dark'], verts=6))
        objs.append(cylinder("Gantry elbow joint", (elbow.x, elbow.y, elbow.z), 0.085, 0.18, M['Launcher_Dark'], axis='X', verts=10))
        # clamp/umbilical head reaching rocket side port
        port = Vector((sign * 0.47, 0.14, 0.42))
        objs.append(beam_between("Umbilical head arm", elbow, port + Vector((sign * 0.10, 0.02, 0.02)), 0.08, 0.08, M['Launcher_Olive'], 0.02))
        objs.append(box("Umbilical clamp block", (port.x, port.y, port.z), (0.11, 0.20, 0.22), M['Launcher_Dark'], 0.028))
        objs.append(box("Clamp block light", (port.x + sign * 0.01, port.y - 0.105, port.z + 0.04), (0.07, 0.025, 0.05), M['Launcher_Emit'], 0.008))
        # hanging hose from arm elbow to cradle
        sag_cable(objs, "Arm hose", (elbow.x, elbow.y, elbow.z - 0.10), (sign * 0.50, 0.62, 0.16), 0.14, 0.028, M['Launcher_Dark'], segments=4)
        # arm tip hazard marker
        objs.append(box("Arm hazard band", (sign * 0.55, 0.30, 0.555), (0.12, 0.12, 0.06), M['Launcher_Olive'], 0.012, rot=(0.35, 0, sign * 0.35)))

    # ----- operator booth, walkway, cable trays, junction boxes, utility lights
    bx, by = 1.32, -2.26
    objs.append(box("Control booth", (bx, by, -1.04), (0.94, 0.96, 1.00), M['Launcher_Sand'], 0.05))
    objs.append(box("Booth roof", (bx, by, -0.515), (1.08, 1.10, 0.07), M['Metal_Steel'], 0.02))
    objs.append(box("Booth window recess", (bx, by - 0.49, -0.88), (0.74, 0.05, 0.34), M['Launcher_Dark'], 0.02))
    objs.append(box("Booth window glow", (bx, by - 0.515, -0.86), (0.58, 0.025, 0.16), M['Launcher_Emit'], 0.01))
    objs.append(box("Booth side window recess", (bx - 0.48, by, -0.88), (0.05, 0.56, 0.30), M['Launcher_Dark'], 0.02))
    objs.append(box("Booth hazard base", (bx, by, -1.50), (0.98, 1.00, 0.10), M['Launcher_Olive'], 0.02))
    objs.append(rod_between("Booth antenna", (bx + 0.36, by + 0.34, -0.48), (bx + 0.40, by + 0.40, 0.20), 0.02, M['Launcher_Dark'], verts=6, radius2=0.006))
    objs.append(box("Booth light", (bx, by - 0.40, -0.465), (0.42, 0.10, 0.045), M['Launcher_Emit'], 0.012))
    # steel walkway + railings along right side (Blender -X => Unity +X) and steps
    wx = -1.62
    objs.append(box("Service walkway", (wx, 0.25, -1.25), (0.56, 2.70, 0.055), M['Metal_Steel'], 0.018))
    for k in range(3):
        objs.append(box("Walkway tread", (wx, -0.55 + k * 0.82, -1.218), (0.46, 0.06, 0.02), M['Launcher_Dark'], 0.004))
    for yy in (-1.08, -0.15, 0.78, 1.58):
        objs.append(rod_between("Walkway post", (wx - 0.25, yy, -1.22), (wx - 0.25, yy, -0.48), 0.026, M['Launcher_Dark'], verts=6))
        objs.append(rod_between("Walkway post", (wx + 0.25, yy, -1.22), (wx + 0.25, yy, -0.94), 0.024, M['Launcher_Dark'], verts=6))
    objs.append(rod_between("Walkway top rail", (wx - 0.25, -1.10, -0.48), (wx - 0.25, 1.60, -0.48), 0.026, M['Launcher_Dark'], verts=6))
    objs.append(rod_between("Walkway mid rail", (wx + 0.25, -1.10, -0.94), (wx + 0.25, 1.60, -0.94), 0.024, M['Launcher_Dark'], verts=6))
    for k in range(4):
        objs.append(box("Walkway step", (wx, 1.86 + k * 0.18, -1.47 + k * 0.14), (0.56, 0.20, 0.05), M['Launcher_Dark'], 0.012))
    # cable tray from tower base to pedestal + cables
    objs.append(box("Cable tray", (0.96, -0.42, -1.50), (0.20, 2.60, 0.06), M['Launcher_Dark'], 0.015))
    for k in range(3):
        rod_path(objs, "Cable run", [(0.90 + k * 0.055, 0.86, -1.44), (0.90 + k * 0.055, -1.05, -1.44), (0.52 + k * 0.04, -1.62, -1.40), (0.42 + k * 0.03, -1.70, 0.18)], 0.022, M['Launcher_Dark'], verts=6)
    objs.append(box("Junction box", (1.02, -1.18, -1.40), (0.30, 0.40, 0.26), M['Launcher_Dark'], 0.035))
    objs.append(box("Junction box light", (0.858, -1.18, -1.36), (0.022, 0.20, 0.05), M['Launcher_Emit'], 0.008))
    sag_cable(objs, "Tower cable droop", (0.86, 1.50, 0.92), (0.44, 0.44, 0.02), 0.22, 0.03, M['Launcher_Dark'], segments=5)
    sag_cable(objs, "Cradle power cable", (-0.56, -1.70, 0.16), (-0.42, 0.95, -1.36), 0.24, 0.028, M['Launcher_Dark'], segments=6)
    # quay bollard lights / edge marker lights
    for sign in (-1, 1):
        for yy in (-2.70, 2.66):
            objs.append(box("Quay marker light", (sign * 1.55, yy, -1.52), (0.14, 0.22, 0.06), M['Launcher_Emit'], 0.012))
        objs.append(box("Tower leg floodlight", (sign * 0.92, 1.42, 1.62), (0.14, 0.10, 0.11), M['Launcher_Emit'], 0.02, rot=(0.35, 0, 0)))
    objs.append(box("Pedestal floodlight", (0.0, -1.62, 0.34), (0.22, 0.10, 0.08), M['Launcher_Emit'], 0.014))
    objs.append(box("Cradle work light", (0.0, -0.92, 0.02), (0.22, 0.09, 0.06), M['Launcher_Emit'], 0.012))

    # ---------------- tier upgrades ----------------
    if tier >= 1:
        # extra service platform, extra clamp, third gantry arm / cable boom, railings, junction boxes, floodlights
        objs.append(box("Mid tower service deck", (0, ty0 - 0.36, 0.62), (1.86, 0.56, 0.07), M['Metal_Steel'], 0.02))
        for sign in (-1, 1):
            objs.append(rod_between("Service deck post", (sign * 0.90, ty0 - 0.62, 0.66), (sign * 0.90, ty0 - 0.62, 1.16), 0.025, M['Launcher_Dark'], verts=6))
            objs.append(box("Service deck bracket", (sign * 0.86, ty0 - 0.12, 0.46), (0.09, 0.42, 0.09), M['Launcher_Dark'], 0.018))
        objs.append(rod_between("Service deck rail", (-0.92, ty0 - 0.62, 1.16), (0.92, ty0 - 0.62, 1.16), 0.026, M['Launcher_Dark'], verts=6))
        # extra clamp station
        s = 0.05
        c = under(s, d_rail)
        a = axis(s)
        objs.append(box("Cradle saddle", (0, c.y, c.z - 0.14), (0.98, 0.20, 0.18), M['Launcher_Dark'], 0.035))
        for sign in (-1, 1):
            jx = sign * 0.455
            objs.append(box("Clamp jaw", (jx, a.y + 0.03, a.z - 0.08), (0.10, 0.28, 0.34), M['Launcher_Olive'], 0.03))
            p_rail = under(s, d_rail - 0.02) + Vector((sign * 0.42, 0, 0))
            objs.append(beam_between("Clamp arm", p_rail, Vector((jx, a.y + 0.03, a.z - 0.26)), 0.095, 0.105, M['Launcher_Olive'], 0.02))
        # third auxiliary umbilical boom on left side (Blender +X) + hose reel on quay
        p0 = Vector((1.03, 1.56, 1.42))
        p1 = Vector((1.22, 0.55, 1.08))
        p2 = Vector((0.62, 0.48, 0.86))
        objs.append(beam_between("Aux boom", p0, p1, 0.085, 0.085, M['Launcher_Dark'], 0.02))
        objs.append(beam_between("Aux boom jib", p1, p2, 0.075, 0.075, M['Launcher_Olive'], 0.018))
        objs.append(cylinder("Aux boom joint", (p1.x, p1.y, p1.z), 0.07, 0.16, M['Metal_Steel'], axis='X', verts=8))
        sag_cable(objs, "Aux boom hose", p2, (0.58, 0.46, 0.50), 0.10, 0.028, M['Launcher_Dark'], segments=4)
        objs.append(box("Aux connector", (0.58, 0.46, 0.47), (0.11, 0.18, 0.20), M['Launcher_Dark'], 0.025))
        objs.append(cylinder("Hose reel", (1.62, -0.62, -1.26), 0.18, 0.26, M['Launcher_Dark'], axis='X', verts=12))
        objs.append(cylinder("Hose reel wrap", (1.62, -0.62, -1.26), 0.13, 0.30, M['Launcher_Olive'], axis='X', verts=12))
        # extra floodlights + junction boxes + quay edge rail
        for sign in (-1, 1):
            objs.append(box("Tower upper floodlight", (sign * 0.78, 1.98, z_top + 0.10), (0.13, 0.16, 0.10), M['Launcher_Emit'], 0.018))
        objs.append(box("Junction box b", (1.20, -0.94, -1.32), (0.26, 0.34, 0.30), M['Launcher_Dark'], 0.035))
        objs.append(rod_path(objs, "Aux cable run", [(1.20, -0.94, -1.18), (1.05, -1.45, -1.30), (bx, by + 0.44, -1.42)], 0.028, M['Launcher_Dark'], verts=6))

    if tier >= 2:
        # tower extension masts/braces, extra rams, transformer/AC, outrigger struts, warning lights, hose bundle
        for sign in (-1, 1):
            # extra hydraulic ram pair
            base = Vector((sign * 0.88, 0.72, -1.36))
            tip = under(0.72, d_rail + 0.10) + Vector((sign * 0.40, 0, 0))
            mid = base.lerp(tip, 0.56)
            objs.append(rod_between("Erector cylinder", base, mid, 0.085, M['Launcher_Dark'], verts=10))
            objs.append(rod_between("Erector steel piston", mid, tip, 0.045, M['Metal_Steel'], verts=8))
            objs.append(box("Erector footing", (base.x, base.y, -1.47), (0.38, 0.38, 0.16), M['Concrete_Base'], 0.03))
            # outrigger struts from tower mid to quay rear corners
            objs.append(beam_between("Tower outrigger strut", (sign * 1.05, 2.32, 0.62), (sign * 1.74, 2.60, -1.42), 0.085, 0.085, M['Launcher_Dark'], 0.02))
            objs.append(box("Outrigger pad", (sign * 1.74, 2.60, -1.50), (0.34, 0.34, 0.09), M['Metal_Steel'], 0.02))
            # extra cross brace bay on tower upper section
            objs.append(rod_between("Tower upper brace", (-tx, ty0, 2.02), (tx, ty0, 2.26), 0.03, M['Launcher_Dark'], verts=6))
        # transformer + AC cabinet beside control booth
        objs.append(box("Transformer cabinet", (bx, by + 0.86, -1.16), (0.72, 0.42, 0.74), M['Launcher_Dark'], 0.04))
        for k in range(4):
            objs.append(box("Transformer cooling fin", (bx - 0.27 + k * 0.18, by + 0.63, -1.16), (0.06, 0.035, 0.54), M['Metal_Steel'], 0.008))
        objs.append(box("Transformer warning stripe", (bx, by + 0.63, -0.86), (0.62, 0.03, 0.08), M['Launcher_Olive'], 0.01))
        objs.append(box("AC unit", (-1.30, -2.34, -1.20), (0.66, 0.58, 0.64), M['Launcher_Sand'], 0.04))
        objs.append(cylinder("AC fan grille", (-1.30, -2.34, -0.87), 0.20, 0.03, M['Launcher_Dark'], verts=12))
        # hose bundle along cradle + hose guide rings
        for k in range(3):
            sag_cable(objs, "Umbilical bundle", (-0.62 - k * 0.035, 1.48, 1.20 - k * 0.05), (-0.40 - k * 0.03, -0.35, 0.50 - k * 0.04), 0.26, 0.022, M['Launcher_Dark'], segments=6)
        for s in (-1.36, -0.80, 0.32):
            c = under(s, d_rail + 0.28)
            objs.append(rod_between("Hose guide ring", (-0.50, c.y, c.z), (0.50, c.y, c.z), 0.05, M['Metal_Steel'], verts=8))
        objs.append(box("Warning beacon bar", (0.0, 2.06, z_top + 0.17), (0.62, 0.12, 0.07), M['Launcher_Emit'], 0.016))

    if tier >= 3:
        # full front gantry portal straddling the cradle + hoist block + extra cradle frame + counterweight + lights
        py = -1.55
        for sign in (-1, 1):
            px = sign * 1.56
            objs.append(box("Portal column", (px, py, 0.25), (0.16, 0.18, 3.60), M['Launcher_Dark'], 0.03))
            objs.append(box("Portal column foot", (px, py, -1.50), (0.42, 0.46, 0.12), M['Metal_Steel'], 0.03))
            for k in range(5):
                objs.append(box("Portal column collar", (px, py, -1.05 + k * 0.72), (0.20, 0.22, 0.10), M['Launcher_Sand'], 0.018))
                if k < 4:
                    objs.append(rod_between("Portal column brace", (px, py, -1.05 + k * 0.72), (px + sign * 0.42, py, -0.33 + k * 0.72), 0.03, M['Launcher_Dark'], verts=6))
            objs.append(box("Portal column hazard", (px, py - 0.095, -1.20), (0.17, 0.03, 0.30), M['Launcher_Olive'], 0.01))
            objs.append(box("Portal column lamp", (px - sign * 0.02, py - 0.11, 1.86), (0.14, 0.10, 0.12), M['Launcher_Emit'], 0.02))
        objs.append(box("Portal crossbeam", (0, py, 2.08), (3.44, 0.22, 0.24), M['Launcher_Sand'], 0.045))
        objs.append(box("Portal crossbeam hazard", (0, py - 0.115, 2.08), (1.50, 0.04, 0.17), M['Launcher_Olive'], 0.012))
        objs.append(box("Portal top chord", (0, py, 2.24), (3.10, 0.12, 0.10), M['Launcher_Dark'], 0.025))
        for k in range(4):
            x0 = -1.40 + k * 0.70
            objs.append(rod_between("Portal web", (x0, py, 2.08), (x0 + 0.35, py, 2.22), 0.030, M['Launcher_Dark'], verts=6))
            objs.append(rod_between("Portal web", (x0 + 0.70, py, 2.08), (x0 + 0.35, py, 2.22), 0.030, M['Launcher_Dark'], verts=6))
        # hoist block + cable to cradle front
        objs.append(box("Hoist trolley", (0.0, py - 0.02, 1.94), (0.38, 0.30, 0.14), M['Launcher_Dark'], 0.03))
        objs.append(cylinder("Hoist pulley", (0.0, py - 0.02, 1.82), 0.11, 0.09, M['Metal_Steel'], axis='X', verts=10))
        sag_cable(objs, "Hoist cable", (0.0, py - 0.02, 1.72), (0.0, -1.56, 0.34), 0.03, 0.026, M['Launcher_Dark'], segments=2)
        objs.append(box("Hoist hook block", (0.0, -1.56, 0.31), (0.14, 0.16, 0.16), M['Launcher_Olive'], 0.025))
        # extra cradle saddle frames + work lamps + portal lights
        for s in (-2.10, 0.30):
            c = under(s, d_rail)
            objs.append(box("Heavy cradle frame", (0, c.y, c.z - 0.12), (1.16, 0.24, 0.22), M['Launcher_Sand'], 0.04))
            objs.append(cylinder("Frame roller", (0, c.y, c.z), 0.08, 0.70, M['Metal_Steel'], axis='X', verts=10))
        for hx in (-0.60, 0.0, 0.60):
            objs.append(box("Portal strip light", (hx, py - 0.115, 1.955), (0.36, 0.05, 0.035), M['Launcher_Emit'], 0.01))
        # heavy counterweight behind tower + extra cable trays + hazard corner plates
        objs.append(box("Rear counterweight", (0, 2.86, -1.10), (1.70, 0.34, 0.66), M['Launcher_Sand'], 0.045))
        objs.append(box("Counterweight hazard", (0, 3.035, -1.10), (1.28, 0.03, 0.16), M['Launcher_Olive'], 0.012))
        for sign in (-1, 1):
            objs.append(box("Counterweight strap", (sign * 0.62, 2.86, -1.10), (0.10, 0.38, 0.70), M['Launcher_Dark'], 0.02))
            objs.append(box("Quay hazard corner plate", (sign * 1.94, -2.96, -1.54), (0.20, 0.20, 0.04), M['Launcher_Olive'], 0.01, rot=(0, 0.6, 0)))
            ring_s = 0.32
            sag_cable(objs, "Portal cable", (sign * 1.55, py + 0.06, 1.96), (sign * 1.05, 1.50, 1.38), 0.20, 0.028, M['Launcher_Dark'], segments=4)
        objs.append(box("Cradle control pedestal", (-1.06, -1.92, 0.14), (0.28, 0.34, 0.24), M['Launcher_Dark'], 0.03))
        objs.append(box("Pedestal screen glow", (-1.06, -2.10, 0.18), (0.20, 0.025, 0.12), M['Launcher_Emit'], 0.01))

    root = join(objs, f"MegapolisLauncher_Tier{tier}")
    root.data.name = f"MegapolisLauncher_Tier{tier}_Mesh"
    return root


def build_launcher(tier):
    reset_scene(); M = make_materials()
    root = megapolis_launcher(tier, M)
    path = os.path.join(MODELS, "Vehicles", f"MegapolisLauncher_Tier{tier}.fbx")
    report_bounds_and_export(root, None, path, os.path.join(SRC, f"MegapolisLauncher_Tier{tier}.blend"),
                             f"MegapolisLauncher_Tier{tier}",
                             {"length": 6.50, "width": 4.20, "height": 4.50, "bottom": -2.05, "top_max": 2.47, "tol": 0.42, "bottom_tol": 0.02})


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(args)
    for t in range(4):
        if not only or "rockets" in only or f"rocket{t}" in only:
            build_rocket(t)
        if not only or "launchers" in only or f"launcher{t}" in only:
            build_launcher(t)
