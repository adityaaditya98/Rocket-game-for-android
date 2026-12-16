"""Builds Blender-authored Arctic Harbor hardware: Frost Pike rockets T0-T3 and tracked arctic crawler launchers T0-T3.
Run: blender --background --python Tools/RealHardware/blender/build_arctic_vehicles.py [-- rockets|launchers|rocket0..3|launcher0..3]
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

STAGE = "Arctic"
MODELS, SRC = stage_paths(STAGE)
TILT = math.radians(8.0)  # 82 deg launch pitch => 8 deg tilt from vertical


def make_materials():
    m = {}
    m['Hull_Ivory'] = material('Hull_Ivory', (0.82, 0.83, 0.80), 0.34, 0.36)     # frost cream / titanium paint
    m['Hull_Orange'] = material('Hull_Orange', (0.045, 0.085, 0.17), 0.30, 0.42)  # navy trim
    m['Hull_Cyan'] = material('Hull_Cyan', (0.10, 0.52, 0.62), 0.30, 0.34)        # cyan leading edges / skids
    m['Metal_Dark'] = material('Metal_Dark', (0.055, 0.065, 0.078), 0.86, 0.30)   # gunmetal engine / machinery
    m['Glass_Ice'] = material('Glass_Ice', (0.03, 0.22, 0.30), 0.35, 0.08)        # canopy glass
    m['Ice_Frost'] = material('Ice_Frost', (0.78, 0.88, 0.95), 0.05, 0.62)        # rime / packed ice & snow
    m['Emit_Cyan'] = material('Emit_Cyan', (0.55, 0.92, 1.0), 0.0, 0.35, (0.35, 0.88, 1.0), 6.0)
    # Launcher (6 slots total; Glass_Dark reuses the glass family)
    m['Glass_Dark'] = material('Glass_Dark', (0.02, 0.04, 0.055), 0.45, 0.10)     # heated cab glass
    m['Launcher_Sand'] = material('Launcher_Sand', (0.72, 0.77, 0.80), 0.30, 0.46)  # arctic grey armour paint
    m['Launcher_Olive'] = material('Launcher_Olive', (0.75, 0.24, 0.045), 0.28, 0.44)  # hazard-orange paint
    m['Launcher_Dark'] = material('Launcher_Dark', (0.055, 0.068, 0.082), 0.68, 0.36)  # gunmetal chassis / tracks
    m['Launcher_Ice'] = material('Launcher_Ice', (0.80, 0.90, 0.97), 0.05, 0.64)  # snow / ice packing
    m['Launcher_Emit'] = material('Launcher_Emit', (0.55, 0.92, 1.0), 0.0, 0.35, (0.38, 0.90, 1.0), 6.0)
    return m


# --------------------------------------------------------------------------- Frost Pike

HULL_RINGS = [
    (-1.80, 0.00, 0.015, 0.015),
    (-1.60, 0.02, 0.090, 0.080),
    (-1.28, 0.05, 0.195, 0.165),
    (-0.85, 0.08, 0.290, 0.235),
    (-0.30, 0.09, 0.375, 0.305),
    (0.35, 0.09, 0.440, 0.350),
    (0.95, 0.09, 0.455, 0.365),
    (1.55, 0.09, 0.445, 0.355),
    (2.10, 0.07, 0.415, 0.335),
    (2.40, 0.05, 0.375, 0.305),
]
HULL = interp_profile(HULL_RINGS)


def hull_band(objs, M, name, y, width, grow, mat, sides=14):
    cz, rx, rz = HULL(y)
    objs.append(band(name, y, cz, rx, rz, width, mat, sides=sides, grow=grow))


def frost_pike(tier, M):
    """Frost Pike: needle cream/titanium hull, navy trim, swept fins, cyan leading edges, skid rails, frost rime."""
    objs = []
    S = 14
    # main cream hull
    objs.append(loft_y("Frost Pike hull", [(y, 0.0, cz, rx, rz) for (y, cz, rx, rz) in HULL_RINGS], M['Hull_Ivory'], sides=S, do_smooth=True))
    # cyan ceramic nose cap + pitot
    objs.append(loft_y("Nose sensor cap", [
        (-1.86, 0, 0.00, 0.008, 0.008), (-1.78, 0, 0.012, 0.050, 0.044),
        (-1.58, 0, 0.02, 0.105, 0.092), (-1.36, 0, 0.04, 0.165, 0.140),
    ], M['Hull_Cyan'], sides=12, do_smooth=True))
    objs.append(rod_between("Pitot probe", (0, -1.84, 0.0), (0, -2.13, 0.0), 0.020, M['Metal_Dark'], verts=8, radius2=0.006))
    objs.append(cylinder("Pitot mount", (0, -1.86, 0.0), 0.045, 0.10, M['Hull_Cyan'], axis='Y', verts=10))
    objs.append(rod_between("Aux nose probe", (0.085, -1.74, 0.03), (0.12, -1.99, 0.05), 0.012, M['Metal_Dark'], verts=6, radius2=0.004))
    # navy identification band + rings
    hull_band(objs, M, "Navy ID band", 1.02, 0.30, 0.014, M['Hull_Orange'])
    hull_band(objs, M, "Navy ID pinstripe", 0.80, 0.055, 0.018, M['Hull_Orange'])
    hull_band(objs, M, "Cyan mid stripe", 1.22, 0.06, 0.018, M['Hull_Cyan'])
    for yy in (-1.06, -0.42, 0.24, 0.60, 1.72, 2.02):
        hull_band(objs, M, "Panel seam ring", yy, 0.035, 0.009, M['Metal_Dark'])
    for yy, cnt in ((1.02, 14), (-0.42, 12), (2.02, 12)):
        cz, rx, rz = HULL(yy)
        bolt_ring(objs, "Band bolt", yy, cz, rx + 0.022, rz + 0.022, cnt, M['Metal_Dark'], size=(0.045, 0.05, 0.045))
    # navy motor shroud + engine housing + bell
    cz, rx, rz = HULL(2.40)
    objs.append(loft_y("Navy motor shroud", [
        (2.14, 0, 0.065, 0.425, 0.345), (2.34, 0, 0.06, 0.452, 0.362),
        (2.54, 0, 0.05, 0.440, 0.352), (2.64, 0, 0.05, 0.400, 0.326),
    ], M['Hull_Orange'], sides=S, do_smooth=True))
    objs.append(loft_y("Cyan shroud ring", [
        (2.46, 0, 0.052, 0.452, 0.362), (2.49, 0, 0.052, 0.462, 0.370),
        (2.55, 0, 0.05, 0.455, 0.364), (2.57, 0, 0.05, 0.442, 0.354),
    ], M['Hull_Cyan'], sides=S, caps=False))
    objs.append(loft_y("Engine housing", [
        (2.58, 0, 0.04, 0.375, 0.305), (2.70, 0, 0.035, 0.360, 0.295), (2.78, 0, 0.03, 0.345, 0.285),
    ], M['Metal_Dark'], sides=S, do_smooth=True))
    objs.append(loft_y("Engine bell", [
        (2.66, 0, 0.03, 0.320, 0.265), (2.78, 0, 0.03, 0.350, 0.292),
        (2.89, 0, 0.03, 0.400, 0.335), (2.97, 0, 0.03, 0.435, 0.365),
    ], M['Metal_Dark'], sides=18, do_smooth=True, caps=False))
    objs.append(loft_y("Engine inner glow", [
        (2.68, 0, 0.03, 0.250, 0.205), (2.90, 0, 0.03, 0.340, 0.282), (2.955, 0, 0.03, 0.380, 0.316),
    ], M['Emit_Cyan'], sides=18, caps=False))
    objs.append(cylinder("Exhaust core glow", (0, 2.94, 0.03), 0.26, 0.04, M['Emit_Cyan'], axis='Y', verts=16))
    for i in range(10):
        a = TAU * i / 10
        x = math.cos(a) * 0.415
        z = 0.03 + math.sin(a) * 0.350
        objs.append(box("Nozzle petal", (x, 2.845, z), (0.065, 0.25, 0.05), M['Hull_Cyan'] if i % 2 == 0 else M['Metal_Dark'], 0.008, rot=(0, -a, 0)))
    for i in range(4):
        a = TAU * i / 4 + math.pi / 4
        x, z = math.cos(a) * 0.43, 0.05 + math.sin(a) * 0.35
        objs.append(rod_between("Nozzle actuator", (x, 2.12, z), (math.cos(a) * 0.40, 2.66, 0.03 + math.sin(a) * 0.325), 0.032, M['Metal_Dark'], verts=8))
        objs.append(box("Actuator block", (math.cos(a) * 0.43, 2.12, 0.05 + math.sin(a) * 0.35), (0.10, 0.20, 0.10), M['Metal_Dark'], 0.02, rot=(0, -a, 0)))

    # dorsal spine fairing
    objs.append(loft_y("Dorsal spine fairing", [
        (0.14, 0, 0.36, 0.025, 0.018), (0.36, 0, 0.43, 0.10, 0.055), (1.10, 0, 0.455, 0.115, 0.060),
        (1.90, 0, 0.425, 0.095, 0.048), (2.18, 0, 0.385, 0.030, 0.018),
    ], M['Hull_Orange'], sides=10, do_smooth=True))
    objs.append(box("Spine service strip", (0, 0.85, 0.475), (0.07, 1.10, 0.035), M['Metal_Dark'], 0.012))
    for yy in (0.35, 0.65, 0.95, 1.25):
        objs.append(box("Spine latch", (0, yy, 0.50), (0.10, 0.07, 0.025), M['Hull_Cyan'], 0.006))

    # canopy (glass) + frame hoops + sill
    canopy_rings = [
        (-1.08, 0, 0.29, 0.020, 0.012), (-0.92, 0, 0.355, 0.115, 0.070),
        (-0.60, 0, 0.41, 0.185, 0.125), (-0.24, 0, 0.405, 0.180, 0.120),
        (0.02, 0, 0.355, 0.100, 0.062), (0.16, 0, 0.325, 0.022, 0.014),
    ]
    objs.append(loft_y("Canopy glass", canopy_rings, M['Glass_Ice'], sides=12, do_smooth=True))
    for yy, zc, rx, rz in ((-0.90, 0.355, 0.122, 0.077), (-0.58, 0.41, 0.192, 0.132), (-0.22, 0.405, 0.188, 0.127), (0.01, 0.355, 0.108, 0.069)):
        objs.append(loft_y("Canopy frame hoop", [(yy - 0.022, 0, zc, rx, rz), (yy + 0.022, 0, zc, rx, rz)], M['Metal_Dark'], sides=12, caps=False))
    objs.append(box("Canopy sill", (0, -0.46, 0.335), (0.50, 1.22, 0.05), M['Metal_Dark'], 0.02))
    objs.append(box("Canopy rail", (0, -0.46, 0.372), (0.44, 1.10, 0.024), M['Hull_Orange'], 0.008))

    # swept main fins (left/right) navy w/ cyan leading edges
    for sign in (-1, 1):
        pts = [(sign * x, y) for (x, y) in [(0.34, 0.62), (1.50, 1.98), (1.50, 2.40), (0.34, 2.44)]]
        objs.append(extrude_xy("Swept fin", pts, 0.075, -0.06, M['Hull_Orange'], bevel=0.022))
        objs.append(rod_between("Cyan fin leading edge", (sign * 0.36, 0.60, -0.06), (sign * 1.455, 1.93, -0.06), 0.028, M['Hull_Cyan'], verts=6))
        objs.append(box("Cyan fin tip", (sign * 1.468, 2.20, -0.06), (0.05, 0.46, 0.095), M['Hull_Cyan'], 0.014))
        objs.append(box("Fin root fairing", (sign * 0.46, 1.30, -0.04), (0.24, 1.45, 0.17), M['Hull_Ivory'], 0.045))
        objs.append(box("Fin actuator fairing", (sign * 0.78, 2.04, 0.03), (0.42, 0.24, 0.08), M['Metal_Dark'], 0.02))
        # cyan wingtip nav light
        objs.append(box("Fin nav light", (sign * 1.484, 2.02, -0.06), (0.026, 0.10, 0.055), M['Emit_Cyan'], 0.008))

    # dorsal vertical fin (navy, cyan edge) + ventral fin (dark)
    objs.append(extrude_yz("Dorsal fin", [(1.20, 0.34), (2.02, 1.23), (2.40, 1.25), (2.50, 0.32)], 0.075, 0.0, M['Hull_Orange'], bevel=0.022))
    objs.append(rod_between("Cyan dorsal leading edge", (0, 1.20, 0.35), (0, 2.02, 1.235), 0.028, M['Hull_Cyan'], verts=6))
    objs.append(box("Dorsal fin cap", (0, 2.24, 1.25), (0.085, 0.40, 0.032), M['Hull_Cyan'], 0.01))
    objs.append(extrude_yz("Ventral fin", [(1.32, -0.20), (1.96, -1.00), (2.42, -1.00), (2.48, -0.16)], 0.070, 0.0, M['Metal_Dark'], bevel=0.02))
    objs.append(box("Ventral fin edge", (0, 2.20, -0.985), (0.078, 0.42, 0.035), M['Hull_Cyan'], 0.01))
    # small ventral strakes
    for sign in (-1, 1):
        objs.append(extrude_yz("Ventral strake", [(0.75, -0.30), (1.30, -0.62), (1.70, -0.58), (1.55, -0.28)], 0.045, sign * 0.30, M['Hull_Ivory'], bevel=0.012))

    # twin skid rails (cyan runners with struts)
    for sign in (-1, 1):
        objs.append(box("Skid rail", (sign * 0.55, 0.32, -0.655), (0.085, 3.25, 0.115), M['Hull_Cyan'], 0.028))
        objs.append(box("Skid upturned tip", (sign * 0.55, -1.485, -0.585), (0.085, 0.46, 0.095), M['Hull_Cyan'], 0.022, rot=(0.24, 0, 0)))
        objs.append(box("Skid tail lip", (sign * 0.55, 1.99, -0.625), (0.085, 0.34, 0.09), M['Hull_Cyan'], 0.02, rot=(-0.16, 0, 0)))
        for yy in (-0.95, 0.05, 1.15):
            objs.append(box("Skid strut", (sign * 0.50, yy, -0.52), (0.075, 0.14, 0.26), M['Metal_Dark'], 0.018, rot=(0, sign * -0.25, 0)))
        objs.append(box("Skid wear shoe", (sign * 0.55, 0.55, -0.705), (0.10, 0.95, 0.04), M['Metal_Dark'], 0.012))

    # cockpit interior hints / side hatches / vents / RCS
    for sign in (-1, 1):
        for yy in (-1.22, -0.62, 0.18, 0.52):
            cz, rx, rz = HULL(yy)
            objs.append(box("Side service panel", (sign * (rx + 0.012), yy, cz - 0.05), (0.035, 0.28, 0.20), M['Hull_Ivory'] if yy != 0.18 else M['Metal_Dark'], 0.010))
            objs.append(box("Panel latch", (sign * (rx + 0.035), yy, cz + 0.03), (0.016, 0.09, 0.03), M['Metal_Dark'], 0.004))
        # rear louver bank
        cz, rx, rz = HULL(1.60)
        for k in range(3):
            objs.append(box("Rear louver", (sign * (rx + 0.02), 1.50 + k * 0.13, cz + 0.14), (0.045, 0.055, 0.20), M['Metal_Dark'], 0.006, rot=(0, 0, sign * 0.35)))
        # intake scoop
        cz, rx, rz = HULL(-0.20)
        objs.append(box("Intake scoop", (sign * (rx + 0.04), -0.16, cz + 0.02), (0.10, 0.52, 0.18), M['Hull_Cyan'], 0.03))
        objs.append(box("Intake mouth", (sign * (rx + 0.055), -0.43, cz + 0.02), (0.075, 0.06, 0.13), M['Metal_Dark'], 0.014))
        # RCS blocks near nose
        cz, rx, rz = HULL(-1.34)
        objs.append(box("RCS block", (sign * (rx + 0.03), -1.34, cz + 0.02), (0.075, 0.18, 0.11), M['Metal_Dark'], 0.018))
        objs.append(box("RCS nozzle", (sign * (rx + 0.075), -1.34, cz + 0.02), (0.03, 0.07, 0.05), M['Emit_Cyan'], 0.008))
        # side antenna blade
        objs.append(rod_between("Side blade antenna", (sign * 0.30, 0.50, 0.415), (sign * 0.36, 0.58, 0.66), 0.024, M['Metal_Dark'], verts=6, radius2=0.008))

    # belly conduit & heat tiles
    objs.append(box("Belly conduit", (0, 0.55, -0.315), (0.09, 1.85, 0.055), M['Metal_Dark'], 0.015))
    objs.append(box("Belly telemetry pod", (0, -0.95, -0.19), (0.22, 0.55, 0.10), M['Hull_Orange'], 0.03))
    objs.append(rod_between("Dorsal whip antenna", (0.0, 0.72, 0.49), (0.0, 0.86, 0.86), 0.016, M['Metal_Dark'], verts=6, radius2=0.006))

    # frost / rime on shaded & trailing surfaces
    for sign in (-1, 1):
        objs.append(box("Fin trailing rime", (sign * 1.10, 2.375, -0.008), (0.58, 0.085, 0.055), M['Ice_Frost'], 0.026))
        objs.append(box("Fin root frost pack", (sign * 0.52, 0.74, 0.03), (0.22, 0.42, 0.13), M['Ice_Frost'], 0.06))
        # icicle shards under fins
        for k, xoff in enumerate((0.82, 1.14, 1.36)):
            objs.append(cylinder("Fin icicle", (sign * xoff, 2.35 - k * 0.04, -0.14 - k * 0.02), 0.028, 0.16 + k * 0.035, M['Ice_Frost'],
                                 axis='Z', verts=6, radius2=0.004, do_smooth=False))
        objs.append(box("Skid rear frost", (sign * 0.55, 1.72, -0.59), (0.12, 0.52, 0.13), M['Ice_Frost'], 0.055))
        clump(objs, "Tail frost clump", (sign * 0.27, 2.34, -0.12), (0.17, 0.30, 0.14), M['Ice_Frost'], seed=11 + (0 if sign > 0 else 7))
        clump(objs, "Belly frost clump", (sign * 0.22, 1.20, -0.20), (0.16, 0.42, 0.11), M['Ice_Frost'], seed=31 + (0 if sign > 0 else 5))
    objs.append(box("Dorsal trailing rime", (0, 2.445, 0.80), (0.085, 0.075, 0.74), M['Ice_Frost'], 0.03))
    for k, (zz, ln) in enumerate(((1.06, 0.22), (0.72, 0.30), (0.44, 0.20))):
        objs.append(cylinder("Dorsal icicle", (0.0, 2.455, zz - 0.12), 0.026, ln, M['Ice_Frost'], axis='Z', verts=6, radius2=0.004, do_smooth=False))
    for k in range(3):
        objs.append(cylinder("Ventral icicle", (0.0, 2.10 - k * 0.16, -0.94), 0.03, 0.22, M['Ice_Frost'], axis='Z', verts=6, radius2=0.006, do_smooth=False))
    objs.append(box("Belly rime plate", (0, 1.72, -0.255), (0.36, 0.56, 0.055), M['Ice_Frost'], 0.02))

    # ---------------- tier hardware ----------------
    if tier >= 1:
        for sign in (-1, 1):
            bx = sign * 0.67
            objs.append(loft_y("Booster body", [
                (-0.06, bx, 0.045, 0.022, 0.022), (0.10, bx, 0.045, 0.140, 0.140), (0.42, bx, 0.045, 0.182, 0.182),
                (1.82, bx, 0.045, 0.182, 0.182), (2.24, bx, 0.045, 0.165, 0.165),
            ], M['Hull_Ivory'], sides=12, do_smooth=True))
            objs.append(loft_y("Booster navy nose", [
                (-0.08, bx, 0.045, 0.018, 0.018), (0.08, bx, 0.045, 0.132, 0.132), (0.34, bx, 0.045, 0.160, 0.160),
                (0.52, bx, 0.045, 0.190, 0.190),
            ], M['Hull_Orange'], sides=12, do_smooth=True))
            objs.append(loft_y("Booster nozzle", [
                (2.24, bx, 0.045, 0.168, 0.168), (2.42, bx, 0.045, 0.150, 0.150), (2.56, bx, 0.045, 0.158, 0.158),
                (2.70, bx, 0.045, 0.196, 0.196),
            ], M['Metal_Dark'], sides=12, caps=False))
            objs.append(loft_y("Booster glow", [(2.52, bx, 0.045, 0.075, 0.075), (2.66, bx, 0.045, 0.150, 0.150)], M['Emit_Cyan'], sides=12, caps=False))
            objs.append(cylinder("Booster glow disc", (bx, 2.60, 0.045), 0.135, 0.035, M['Emit_Cyan'], axis='Y', verts=12))
            objs.append(band("Booster band 1", 0.86, 0.045, 0.182, 0.182, 0.09, M['Hull_Cyan'], sides=12, grow=0.010))
            objs.append(band("Booster band 2", 1.56, 0.045, 0.182, 0.182, 0.09, M['Hull_Orange'], sides=12, grow=0.010))
            for yy in (0.60, 1.30):
                objs.append(box("Booster pylon", (sign * 0.56, yy, 0.045), (0.24, 0.34, 0.16), M['Metal_Dark'], 0.035))
            objs.append(rod_between("Booster feed conduit", (sign * 0.475, 0.72, 0.20), (sign * 0.49, 1.55, 0.18), 0.026, M['Metal_Dark'], verts=8))
            for k in range(4):
                aa = TAU * k / 4 + 0.4
                objs.append(box("Booster nozzle petal", (bx + math.cos(aa) * 0.19, 2.63, 0.045 + math.sin(aa) * 0.19), (0.05, 0.14, 0.04), M['Hull_Cyan'], 0.006, rot=(0, -aa, 0)))

    if tier >= 2:
        for sign in (-1, 1):
            # forward canards
            pts = [(sign * x, y) for (x, y) in [(0.20, -1.24), (0.82, -1.00), (0.82, -0.82), (0.20, -1.02)]]
            objs.append(extrude_xy("Canard", pts, 0.055, 0.03, M['Hull_Orange'], bevel=0.016))
            objs.append(rod_between("Canard cyan edge", (sign * 0.21, -1.245, 0.03), (sign * 0.82, -1.005, 0.03), 0.022, M['Hull_Cyan'], verts=6))
            objs.append(box("Canard root pivot", (sign * 0.235, -1.12, 0.03), (0.10, 0.22, 0.09), M['Metal_Dark'], 0.02))
            # wingtip sensor pods
            bx = sign * 1.395
            objs.append(loft_y("Wingtip pod", [
                (1.86, bx, -0.06, 0.020, 0.020), (1.98, bx, -0.06, 0.078, 0.078),
                (2.28, bx, -0.06, 0.082, 0.082), (2.42, bx, -0.06, 0.030, 0.030),
            ], M['Metal_Dark'], sides=10, do_smooth=True))
            objs.append(cylinder("Wingtip pod lens", (bx, 1.87, -0.06), 0.026, 0.06, M['Emit_Cyan'], axis='Y', verts=8))
            # canard servo fairing on hull side
            objs.append(box("Canard servo", (sign * 0.30, -1.02, 0.03), (0.16, 0.30, 0.12), M['Metal_Dark'], 0.03))
        # dorsal sensor fairing behind canopy
        objs.append(loft_y("Dorsal sensor fairing", [
            (0.10, 0, 0.355, 0.030, 0.020), (0.28, 0, 0.43, 0.125, 0.068), (0.72, 0, 0.46, 0.135, 0.075),
            (1.00, 0, 0.42, 0.035, 0.020),
        ], M['Hull_Ivory'], sides=10, do_smooth=True))
        objs.append(box("Dorsal sensor strip", (0, 0.58, 0.525), (0.08, 0.50, 0.03), M['Hull_Cyan'], 0.01))

    if tier >= 3:
        # reinforced collars + hull armor + louvers + tail reinforcement
        hull_band(objs, M, "Forward reinforcement collar", 0.02, 0.22, 0.034, M['Hull_Orange'])
        hull_band(objs, M, "Forward collar trim", 0.02, 0.055, 0.05, M['Hull_Cyan'])
        hull_band(objs, M, "Aft reinforcement collar", 1.74, 0.22, 0.036, M['Metal_Dark'])
        hull_band(objs, M, "Aft collar cyan band", 1.74, 0.06, 0.055, M['Hull_Cyan'])
        for sign in (-1, 1):
            objs.append(box("Hull side armor plate", (sign * 0.445, 0.92, 0.02), (0.075, 1.08, 0.38), M['Metal_Dark'], 0.035))
            objs.append(box("Hull armor trim", (sign * 0.487, 0.92, 0.12), (0.022, 0.86, 0.075), M['Hull_Orange'], 0.01))
            objs.append(box("Nose cheek armor", (sign * 0.245, -1.42, 0.03), (0.065, 0.42, 0.22), M['Hull_Orange'], 0.025, rot=(0, 0, sign * -0.10)))
            cz, rx, rz = HULL(1.20)
            for k in range(3):
                objs.append(box("Armor louver", (sign * (rx + 0.035), 1.08 + k * 0.10, cz + 0.04), (0.045, 0.055, 0.27), M['Hull_Cyan'], 0.008, rot=(0, 0, sign * 0.30)))
            # enlarged tail fin tip extension plates
            objs.append(box("Fin reinforcement plate", (sign * 1.18, 2.16, -0.012), (0.52, 0.30, 0.06), M['Hull_Cyan'], 0.02))
            objs.append(box("Ventral skid guard", (sign * 0.55, 0.20, -0.735), (0.13, 0.62, 0.05), M['Hull_Cyan'], 0.014))
        objs.append(box("Dorsal reinforced spine", (0, 1.35, 0.485), (0.16, 0.95, 0.06), M['Metal_Dark'], 0.02))
        objs.append(box("Spine cyan rib", (0, 1.35, 0.52), (0.07, 0.78, 0.024), M['Hull_Cyan'], 0.008))
        # tail reinforcement ring
        hull_band(objs, M, "Tail reinforcement ring", 2.36, 0.10, 0.020, M['Metal_Dark'])

    root = join(objs, f"FrostPike_Tier{tier}")
    root.data.name = f"FrostPike_Tier{tier}_Mesh"
    return root


def build_rocket(tier):
    reset_scene(); M = make_materials()
    root = frost_pike(tier, M)
    anchor = bpy.data.objects.new("Nozzle anchor", None)
    bpy.context.collection.objects.link(anchor)
    anchor.location = (0, 2.97, 0.02)
    anchor.empty_display_size = 0.3
    path = os.path.join(MODELS, "Vehicles", f"FrostPike_Tier{tier}.fbx")
    report_bounds_and_export(root, anchor, path, os.path.join(SRC, f"FrostPike_Tier{tier}.blend"),
                             f"FrostPike_Tier{tier}",
                             {"length": 5.10, "width": 3.00, "height": 2.25, "tail": -2.97, "tol": 0.16, "tail_tol": 0.03})


# --------------------------------------------------------------------------- Arctic crawler launcher

def rocket_axis(s):
    """82-degree rocket axis in launcher coords (rocket root at blender (0,0,0.35))."""
    return Vector((0.0, -math.sin(TILT) * s, 0.35 + math.cos(TILT) * s))


REAR = Vector((0.0, math.cos(TILT), math.sin(TILT)))  # behind / below rocket axis


def behind(s, d):
    return rocket_axis(s) + REAR * d


def track_belt(objs, M, xc, cy, half, R, zc, width, n_links, mat_link, mat_grouser, mat_wheel, link_thickness=0.10, n_wheels=5, n_rollers=3):
    dense = []
    for i in range(25):
        t = i / 24.0
        dense.append((cy + half - 2 * half * t, zc - R))
    for i in range(1, 17):
        a = -math.pi / 2 + math.pi * i / 16.0
        dense.append(((cy - half) - math.cos(a) * R, zc + math.sin(a) * R))
    for i in range(1, 25):
        t = i / 24.0
        dense.append((cy - half + 2 * half * t, zc + R))
    for i in range(1, 17):
        a = math.pi / 2 + math.pi * i / 16.0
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
        objs.append(box("Track link", (xc, y, z), (width, seg_len * 1.16, link_thickness), mat_link, 0.0, rot=(ang, 0, 0)))
        if k % 2 == 0:
            ox = 0.0
            oy = -math.sin(ang) * (link_thickness * 0.5 + 0.030)
            oz = math.cos(ang) * (link_thickness * 0.5 + 0.030)
            objs.append(box("Track grouser", (xc, y + oy, z + oz), (width * 1.04, seg_len * 0.30, 0.055), mat_grouser, 0.006, rot=(ang, 0, 0)))
    # sprocket / idler / road wheels
    for wy in (cy - half, cy + half):
        objs.append(cylinder("Sprocket", (xc, wy, zc), R - 0.11, width * 0.62, mat_wheel, axis='X', verts=14))
        objs.append(cylinder("Sprocket hub", (xc + (width * 0.34 if xc > 0 else -width * 0.34), wy, zc), 0.15, 0.08, mat_wheel, axis='X', verts=10))
    for k in range(n_wheels):
        wy = cy - half * 0.85 + (k + 0.5) / max(1, n_wheels) * 1.70 * half
        objs.append(cylinder("Road wheel", (xc, wy, zc - 0.03), R - 0.17, width * 0.68, mat_wheel, axis='X', verts=12))
        objs.append(cylinder("Road wheel hub", (xc + (width * 0.37 if xc > 0 else -width * 0.37), wy, zc - 0.03), 0.11, 0.07, mat_wheel, axis='X', verts=8))
    for k in range(n_rollers):
        wy = cy - half * 0.55 + (k / max(1, n_rollers - 1)) * half * 1.10 if n_rollers > 1 else cy
        objs.append(cylinder("Return roller", (xc, wy, zc + R - 0.13), 0.09, width * 0.5, mat_wheel, axis='X', verts=8))


def arctic_launcher(tier, M):
    objs = []
    # ----- running gear: wide split track pods (front/rear) leaving an open central launch bay at the fin sweep
    track_x = 1.50
    track_w = 0.76
    R = 0.58
    zc = -2.05 + R + 0.108
    pod_half = 0.33
    pod_centers = (-1.61, 1.71)
    for sign in (-1, 1):
        xc = sign * track_x
        for pi, cy in enumerate(pod_centers):
            track_belt(objs, M, xc, cy, pod_half, R, zc, track_w, 26, M['Launcher_Dark'], M['Launcher_Sand'], M['Launcher_Dark'], n_wheels=2, n_rollers=1)
            # fender over each pod (the open bay between pods exposes the Frost Pike fins and hull)
            objs.append(box("Track fender", (sign * 1.50, cy, -0.64), (0.92, 1.92, 0.10), M['Launcher_Sand'], 0.03))
            for k, py in enumerate((cy - 0.48, cy + 0.48)):
                plate_mat = M['Launcher_Olive'] if (pi == 0 and k == 1) or (pi == 1 and k == 0) else M['Launcher_Sand']
                objs.append(box("Skirt armour panel", (sign * 2.01, py, -0.58), (0.11, 0.90, 0.62), plate_mat, 0.035))
                objs.append(box("Skirt hinge", (sign * 1.945, py - 0.34, -0.30), (0.10, 0.14, 0.08), M['Launcher_Dark'], 0.015))
                bolt_row(objs, "Skirt bolt", (sign * 2.075, py - 0.30, -0.82), (sign * 2.075, py + 0.30, -0.82), 4, M['Launcher_Dark'], size=(0.024, 0.05, 0.05))
            for k, yy in enumerate((cy - 0.46, cy + 0.46)):
                clump(objs, "Track snow pack", (sign * 1.50, yy, -0.575), (0.34, 0.38, 0.12), M['Launcher_Ice'], seed=41 + pi * 3 + k + (0 if sign > 0 else 9))
            clump(objs, "Sprocket ice pack", (sign * 1.50, cy - pod_half - R + 0.08, -1.34), (0.28, 0.22, 0.30), M['Launcher_Ice'], seed=61 + pi + (0 if sign > 0 else 4))
            clump(objs, "Idler ice pack", (sign * 1.50, cy + pod_half + R - 0.08, -1.34), (0.26, 0.22, 0.28), M['Launcher_Ice'], seed=71 + pi + (0 if sign > 0 else 4))
            objs.append(box("Skirt snow shelf", (sign * 2.07, cy, -0.84), (0.055, 1.20, 0.17), M['Launcher_Ice'], 0.055))
        objs.append(box("Front mud flap", (sign * 1.50, -2.46, -1.04), (0.86, 0.08, 0.62), M['Launcher_Dark'], 0.02, rot=(0.16, 0, 0)))
        objs.append(box("Rear mud flap", (sign * 1.50, 2.58, -1.04), (0.86, 0.08, 0.62), M['Launcher_Dark'], 0.02, rot=(-0.16, 0, 0)))

    # ----- lower chassis front/rear halves + open central launch bay + icebreaker plow
    bay_y0, bay_y1 = -0.92, 1.05
    objs.append(box("Lower chassis front", (0, (-2.40 + bay_y0) * 0.5, -0.98), (2.02, bay_y0 + 2.40, 0.62), M['Launcher_Dark'], 0.07))
    # rear lower chassis is split around a narrow centre slot so the tilted rocket's dorsal fin sweeps clear
    for sign in (-1, 1):
        objs.append(box("Lower chassis rear side", (sign * 0.585, (bay_y1 + 2.45) * 0.5, -0.98), (0.85, 2.45 - bay_y1, 0.62), M['Launcher_Dark'], 0.055))
    objs.append(box("Lower chassis rear tail", (0, 2.25, -0.98), (0.32, 0.40, 0.62), M['Launcher_Dark'], 0.05))
    objs.append(box("Belly skid plate front", (0, (-2.40 + bay_y0) * 0.5, -1.30), (1.70, bay_y0 + 2.40, 0.10), M['Launcher_Dark'], 0.04))
    for sign in (-1, 1):
        objs.append(box("Belly skid plate rear side", (sign * 0.675, (bay_y1 + 0.05 + 2.395) * 0.5, -1.30), (0.35, 2.395 - (bay_y1 + 0.05), 0.10), M['Launcher_Dark'], 0.04))
    for yy in (-2.18, -1.62, -1.10, 1.25, 1.78, 2.28):
        objs.append(box("Chassis crossmember", (0, yy, -0.66), (1.94, 0.14, 0.12), M['Launcher_Dark'], 0.02))
    # V plow
    for sign in (-1, 1):
        objs.append(box("Plow blade", (sign * 0.80, -2.93, -1.20), (1.78, 0.14, 0.78), M['Launcher_Sand'], 0.05, rot=(0, 0, sign * -0.27)))
        objs.append(box("Plow cutting edge", (sign * 0.80, -2.99, -1.55), (1.76, 0.12, 0.18), M['Launcher_Olive'], 0.03, rot=(0, 0, sign * -0.27)))
        objs.append(rod_between("Plow brace", (sign * 0.55, -2.42, -1.05), (sign * 0.62, -2.82, -1.20), 0.055, M['Launcher_Dark'], verts=8))
        clump(objs, "Plow snow pack", (sign * 0.95, -2.97, -1.42), (0.34, 0.18, 0.20), M['Launcher_Ice'], seed=81 + (0 if sign > 0 else 3))
    objs.append(box("Plow nose cap", (0, -3.17, -1.22), (0.34, 0.16, 0.84), M['Launcher_Olive'], 0.05))

    # ----- upper hull front/rear halves + top bridge rails framing the open launch bay
    objs.append(box("Upper hull front", (0, (-2.55 + bay_y0) * 0.5, -0.34), (2.16, bay_y0 + 2.55, 0.62), M['Launcher_Sand'], 0.07))
    objs.append(box("Upper hull rear", (0, (bay_y1 + 2.60) * 0.5, -0.34), (2.16, 2.60 - bay_y1, 0.62), M['Launcher_Sand'], 0.07))
    for sign in (-1, 1):
        # bridge rails sit above the fin sweep (fin top at x 0.82..1.08 is z <= -0.83) so the bay stays open
        objs.append(box("Launch bay bridge rail", (sign * 1.00, (bay_y0 + bay_y1) * 0.5, -0.135), (0.22, bay_y1 - bay_y0, 0.17), M['Launcher_Sand'], 0.03))
        objs.append(box("Bridge rail hazard top", (sign * 1.00, (bay_y0 + bay_y1) * 0.5, -0.04), (0.15, bay_y1 - bay_y0 - 0.16, 0.03), M['Launcher_Olive'], 0.01))
        objs.append(box("Bridge rail bay light", (sign * 0.895, (bay_y0 + bay_y1) * 0.5, -0.135), (0.025, 1.35, 0.055), M['Launcher_Emit'], 0.012))
        objs.append(box("Bay hazard sill", (sign * 0.72, bay_y0 + 0.05, -0.02), (0.20, 0.10, 0.07), M['Launcher_Olive'], 0.014))
        objs.append(box("Bay hazard sill", (sign * 0.72, bay_y1 - 0.05, -0.02), (0.20, 0.10, 0.07), M['Launcher_Olive'], 0.014))
    objs.append(box("Rear counterweight", (0, 2.98, -0.40), (1.95, 0.42, 0.58), M['Launcher_Dark'], 0.06))
    objs.append(box("Rear hazard stripe", (0, 3.20, -0.46), (1.55, 0.05, 0.20), M['Launcher_Olive'], 0.015))
    for k in range(5):
        objs.append(box("Rear stripe block", (-0.62 + k * 0.31, 3.225, -0.46), (0.15, 0.035, 0.18), M['Launcher_Dark'] if k % 2 == 0 else M['Launcher_Olive'], 0.006, rot=(0, 0.55, 0)))
    for sign in (-1, 1):
        objs.append(box("Deck side armour", (sign * 1.09, 0.05, -0.30), (0.08, 4.60, 0.38), M['Launcher_Olive'] if sign > 0 else M['Launcher_Sand'], 0.025))
        bolt_row(objs, "Deck armour bolt", (sign * 1.135, -2.05, 0.03), (sign * 1.135, 2.05, 0.03), 7, M['Launcher_Dark'], size=(0.03, 0.055, 0.055))
        for k in range(4):
            objs.append(box("Deck vent louver", (sign * 0.72, 2.46 + k * 0.085, 0.025), (0.34, 0.045, 0.035), M['Launcher_Dark'], 0.006))
        objs.append(box("Rear step", (sign * 1.22, 2.72, -0.86), (0.34, 0.52, 0.07), M['Launcher_Dark'], 0.02))
        objs.append(rod_between("Tow shackle", (sign * 0.55, 3.14, -0.74), (sign * 0.55, 3.24, -0.80), 0.045, M['Launcher_Dark'], verts=8))
        objs.append(cylinder("Deck corner lamp", (sign * 1.00, 2.62, 0.065), 0.075, 0.11, M['Launcher_Emit'], verts=10))
        objs.append(cylinder("Deck corner lamp base", (sign * 1.00, 2.62, 0.0), 0.09, 0.04, M['Launcher_Dark'], verts=10))

    # ----- heated cab (front-left in Blender +X => Unity -X)
    cab_x, cab_y = 0.50, -1.98
    objs.append(box("Cab body", (cab_x, cab_y, 0.38), (1.06, 1.16, 0.86), M['Launcher_Sand'], 0.07))
    objs.append(box("Cab roof", (cab_x, cab_y, 0.83), (1.10, 1.20, 0.07), M['Launcher_Sand'], 0.025))
    objs.append(box("Cab roof hazard strip", (cab_x, cab_y - 0.34, 0.872), (0.86, 0.22, 0.025), M['Launcher_Olive'], 0.008))
    objs.append(box("Windshield", (cab_x, cab_y - 0.585, 0.50), (0.86, 0.055, 0.34), M['Glass_Dark'], 0.025, rot=(-0.20, 0, 0)))
    objs.append(box("Windshield frame", (cab_x, cab_y - 0.60, 0.30), (0.95, 0.06, 0.07), M['Launcher_Dark'], 0.02))
    for sign in (-1, 1):
        objs.append(box("Cab side window", (cab_x + sign * 0.535, cab_y + 0.02, 0.52), (0.045, 0.62, 0.32), M['Glass_Dark'], 0.02))
        objs.append(box("Cab door seam", (cab_x + sign * 0.535, cab_y + 0.05, 0.20), (0.03, 0.85, 0.56), M['Launcher_Dark'], 0.010))
        objs.append(box("Cab handle", (cab_x + sign * 0.555, cab_y + 0.28, 0.30), (0.035, 0.16, 0.05), M['Launcher_Dark'], 0.008))
    objs.append(box("Cab heater unit", (cab_x - 0.32, cab_y + 0.42, 0.90), (0.30, 0.34, 0.12), M['Launcher_Dark'], 0.03))
    for k in range(3):
        objs.append(box("Heater vent", (cab_x - 0.32, cab_y + 0.30 + k * 0.07, 0.935), (0.22, 0.035, 0.03), M['Launcher_Sand'], 0.005))
    objs.append(box("Cab light bar", (cab_x, cab_y - 0.44, 0.895), (0.58, 0.10, 0.06), M['Launcher_Emit'], 0.012))
    objs.append(rod_between("Cab antenna", (cab_x + 0.40, cab_y + 0.34, 0.86), (cab_x + 0.46, cab_y + 0.42, 1.52), 0.022, M['Launcher_Dark'], verts=6, radius2=0.008))
    # ladder rungs on cab side
    for k in range(4):
        objs.append(box("Cab ladder rung", (cab_x + 0.58, cab_y - 0.30, -0.02 + k * 0.20), (0.10, 0.05, 0.035), M['Launcher_Dark'], 0.008))
    # headlights + guards on front hull right
    for hx in (-0.48, -0.12):
        objs.append(cylinder("Headlight", (hx, -2.58, 0.0), 0.10, 0.07, M['Launcher_Emit'], axis='Y', verts=12))
        objs.append(cylinder("Headlight ring", (hx, -2.57, 0.0), 0.125, 0.05, M['Launcher_Dark'], axis='Y', verts=12))
    objs.append(box("Front tool locker", (-0.34, -2.02, 0.14), (0.70, 0.94, 0.38), M['Launcher_Sand'], 0.05))
    objs.append(box("Locker hazard strip", (-0.34, -2.50, 0.20), (0.58, 0.04, 0.10), M['Launcher_Olive'], 0.01))
    for k in range(3):
        objs.append(box("Locker louver", (-0.34, -1.86 + k * 0.10, 0.34), (0.50, 0.055, 0.03), M['Launcher_Dark'], 0.006))

    # ----- side-mounted launch mast / cradle (82-degree rocket axis; far-side mast keeps Frost Pike unobstructed in hangar)
    mast_off = 0.46
    mast_a, mast_b = -1.06, -1.30
    s_lo, s_hi = -0.36, 1.93
    m_lo = behind(s_lo, mast_off)
    m_hi = behind(s_hi, mast_off)
    for px in (mast_a, mast_b):
        objs.append(beam_between("Cradle mast rail", (px, m_lo.y, 0.02), (px, m_hi.y, m_hi.z - 0.04), 0.13, 0.18, M['Launcher_Sand'], 0.028))
        objs.append(beam_between("Cradle mast guide", (px + 0.075, m_lo.y, 0.06), (px + 0.075, m_hi.y, m_hi.z - 0.08), 0.05, 0.05, M['Launcher_Olive'], 0.01))
    for k in range(7):
        s = -0.26 + k * 0.36
        c = behind(s, mast_off)
        objs.append(box("Mast cross tie", (mast_a - 0.12, c.y, c.z), (0.34, 0.12, 0.11), M['Launcher_Dark'], 0.02))
        if k < 6:
            c2 = behind(s + 0.36, mast_off)
            objs.append(rod_between("Mast diagonal", (mast_a, c.y, c.z), (mast_b, c2.y, c2.z), 0.028, M['Launcher_Olive'], verts=6))
        if k in (0, 2, 4):
            objs.append(box("Mast lamp", (mast_a + 0.085, c.y - 0.02, c.z), (0.035, 0.07, 0.22), M['Launcher_Emit'], 0.012))
    # mast base + head bracket + beacon
    objs.append(box("Mast base pylon", (mast_a - 0.12, m_lo.y + 0.02, 0.07), (0.50, 0.44, 0.24), M['Launcher_Dark'], 0.045))
    objs.append(box("Mast head bracket", (mast_a - 0.12, m_hi.y, 2.29), (0.44, 0.24, 0.18), M['Launcher_Sand'], 0.03))
    objs.append(box("Mast head lamp", (mast_a + 0.11, m_hi.y - 0.02, 2.30), (0.04, 0.10, 0.08), M['Launcher_Emit'], 0.014))
    objs.append(cylinder("Mast beacon", (mast_a - 0.12, m_hi.y, 2.415), 0.06, 0.11, M['Launcher_Emit'], verts=10))
    # hydraulic erector rams from deck (far side) lifting the mast
    for bx, tx in ((-0.86, -1.00), (-1.04, -1.16)):
        base = Vector((bx, -1.15, 0.03))
        tip = behind(0.55, mast_off - 0.10) + Vector((tx, 0, 0))
        mid = base.lerp(tip, 0.58)
        objs.append(rod_between("Erector cylinder", base, mid, 0.10, M['Launcher_Dark'], verts=10))
        objs.append(rod_between("Erector piston", mid, tip, 0.052, M['Launcher_Olive'], verts=8))
        objs.append(cylinder("Erector pivot", (base.x, base.y, base.z), 0.125, 0.17, M['Launcher_Dark'], axis='X', verts=10))
        objs.append(box("Erector base bracket", (base.x, base.y, 0.06), (0.26, 0.30, 0.14), M['Launcher_Sand'], 0.03))
    # padded cradle saddles reach from the side mast to hold the rocket from behind at three stations
    # (no side jaws: keeps clear of T1 boosters, T2 canards, T3 cheek armor and the fin sweep)
    for s in (0.05, 0.82, 1.58):
        c = behind(s, mast_off)
        sad = behind(s, 0.62)
        objs.append(beam_between("Cradle saddle arm", (mast_a, c.y, c.z), Vector((0.08, sad.y, sad.z)), 0.14, 0.15, M['Launcher_Olive'], 0.025))
        objs.append(box("Cradle saddle pad", (0.10, sad.y, sad.z), (0.96, 0.14, 0.17), M['Launcher_Dark'], 0.035))
        objs.append(box("Cradle saddle rim", (0.10, sad.y + 0.085, sad.z), (0.82, 0.035, 0.11), M['Launcher_Olive'], 0.012))
        objs.append(cylinder("Clamp pivot pin", (mast_a, c.y, c.z), 0.06, 0.24, M['Launcher_Olive'], axis='X', verts=8))
    # mast base support bracket tied to the bridge rail (bay stays open for the rocket)
    objs.append(box("Mast base bracket", (mast_a - 0.04, m_lo.y + 0.02, -0.12), (0.46, 0.36, 0.18), M['Launcher_Sand'], 0.03))

    # ----- crane / umbilical boom on rear-right (Blender -X => Unity +X)
    objs.append(box("Crane pedestal", (-0.86, 2.22, 0.10), (0.46, 0.52, 0.30), M['Launcher_Sand'], 0.04))
    objs.append(cylinder("Crane turntable", (-0.86, 2.22, 0.30), 0.21, 0.14, M['Launcher_Dark'], axis='Z', verts=12))
    p0 = Vector((-0.86, 2.22, 0.36))
    p1 = Vector((-1.48, 1.60, 1.38))
    p2 = Vector((-1.02, 1.02, 1.80))
    objs.append(beam_between("Crane boom lower", p0, p1, 0.18, 0.16, M['Launcher_Olive'], 0.03))
    objs.append(beam_between("Crane boom upper", p1, p2, 0.14, 0.13, M['Launcher_Olive'], 0.025))
    objs.append(cylinder("Crane elbow pin", (p1.x, p1.y, p1.z), 0.11, 0.22, M['Launcher_Dark'], axis='X', verts=10))
    objs.append(rod_between("Crane lift ram", (-0.80, 2.30, 0.20), (-1.16, 1.92, 0.92), 0.055, M['Launcher_Dark'], verts=8))
    objs.append(cylinder("Crane pulley", (p2.x, p2.y, p2.z - 0.04), 0.10, 0.10, M['Launcher_Dark'], axis='X', verts=10))
    cable_end = Vector((-0.66, 0.42, 1.12))
    sag_cable(objs, "Umbilical cable", (p2.x, p2.y, p2.z - 0.10), cable_end, 0.10, 0.028, M['Launcher_Dark'], segments=4)
    objs.append(box("Umbilical connector", (-0.62, 0.36, 1.05), (0.12, 0.16, 0.24), M['Launcher_Dark'], 0.03))
    objs.append(box("Umbilical status light", (-0.57, 0.34, 1.10), (0.03, 0.08, 0.07), M['Launcher_Emit'], 0.008))
    objs.append(cylinder("Crane winch drum", (-0.98, 2.50, 0.08), 0.12, 0.34, M['Launcher_Dark'], axis='X', verts=10))
    objs.append(box("Crane warning panel", (-0.86, 2.22, 0.275), (0.40, 0.44, 0.05), M['Launcher_Olive'], 0.012))

    # rear deck generator / stowage / exhaust
    objs.append(box("Auxiliary power unit", (0.62, 2.58, 0.06), (0.62, 0.62, 0.34), M['Launcher_Dark'], 0.04))
    for k in range(4):
        objs.append(box("APU louver", (0.62, 2.44 + k * 0.09, 0.20), (0.46, 0.05, 0.035), M['Launcher_Sand'], 0.006))
    objs.append(rod_between("Exhaust stack", (0.92, 2.72, 0.18), (0.92, 2.78, 0.82), 0.06, M['Launcher_Dark'], verts=8))
    objs.append(box("Stowage crate", (0.30, 2.72, 0.08), (0.44, 0.36, 0.26), M['Launcher_Olive'], 0.03))
    clump(objs, "Deck snow drift", (0.05, 2.38, 0.03), (0.42, 0.30, 0.09), M['Launcher_Ice'], seed=91)
    clump(objs, "Deck snow drift b", (-0.42, 1.72, 0.02), (0.26, 0.34, 0.07), M['Launcher_Ice'], seed=92)

    # ---------------- tier upgrades ----------------
    if tier >= 1:
        # cab roof armor + windshield guard, hull armour upgrades, extra ram pair, bull bar
        objs.append(box("Cab roof armor", (cab_x, cab_y, 0.885), (0.92, 0.94, 0.06), M['Launcher_Olive'], 0.025))
        for k in range(3):
            objs.append(box("Windshield guard bar", (cab_x, cab_y - 0.63, 0.36 + k * 0.14), (0.90, 0.045, 0.045), M['Launcher_Dark'], 0.012))
        for sign in (-1, 1):
            objs.append(box("Cab side armor", (cab_x + sign * 0.555, cab_y + 0.02, 0.32), (0.075, 0.86, 0.52), M['Launcher_Olive'], 0.03))
        objs.append(box("Lower glacis armor", (0, -2.30, -0.66), (1.92, 0.42, 0.30), M['Launcher_Olive'], 0.045, rot=(0.38, 0, 0)))
        for sign in (-1, 1):
            objs.append(box("Hull side armour plate", (sign * 1.135, 0.70, -0.34), (0.09, 1.45, 0.50), M['Launcher_Sand'], 0.035))
            bolt_row(objs, "Side armour bolt", (sign * 1.185, 0.05, -0.12), (sign * 1.185, 1.35, -0.12), 5, M['Launcher_Dark'], size=(0.03, 0.055, 0.055))
        # extra hydraulic rams to mast mid (far side)
        for bx, tx in ((-0.72, -0.86), (-0.92, -1.04)):
            base = Vector((bx, 1.22, 0.03))
            tip = behind(0.62, mast_off - 0.14) + Vector((tx, 0, 0))
            mid = base.lerp(tip, 0.55)
            objs.append(rod_between("Aux erector cylinder", base, mid, 0.085, M['Launcher_Dark'], verts=10))
            objs.append(rod_between("Aux erector piston", mid, tip, 0.045, M['Launcher_Olive'], verts=8))
        # front bull bar
        for sign in (-1, 1):
            objs.append(rod_between("Bull bar riser", (sign * 0.55, -2.55, -0.10), (sign * 0.55, -2.68, 0.34), 0.045, M['Launcher_Dark'], verts=8))
        objs.append(rod_between("Bull bar rail", (-0.72, -2.68, 0.34), (0.72, -2.68, 0.34), 0.045, M['Launcher_Dark'], verts=8))
        for sign in (-1, 1):
            objs.append(box("Fender armour extension", (sign * 2.045, 2.30, -0.58), (0.10, 0.42, 0.62), M['Launcher_Olive'], 0.03))

    if tier >= 2:
        # extra track ice cleats, jib extension, aux generator, fuel drum, cable reel
        for sign in (-1, 1):
            for yy in (-2.16, -1.84, -1.50, -1.15, -0.82, 1.04, 1.36, 1.70, 2.04, 2.38):
                objs.append(box("Ice cleat bar", (sign * 1.50, yy, -2.025), (0.80, 0.13, 0.05), M['Launcher_Dark'], 0.010))
                objs.append(box("Ice cleat stud", (sign * 1.50, yy, -1.978), (0.80, 0.07, 0.045), M['Launcher_Olive'], 0.008))
            objs.append(box("Track tensioner housing", (sign * 1.50, -2.50, -1.34), (0.50, 0.16, 0.30), M['Launcher_Dark'], 0.04))
        # jib extension on crane
        p3 = Vector((-0.96, 2.34, 2.06))
        objs.append(beam_between("Crane jib extension", p2, p3, 0.11, 0.11, M['Launcher_Olive'], 0.02))
        objs.append(cylinder("Jib pulley", (p3.x, p3.y, p3.z - 0.06), 0.11, 0.09, M['Launcher_Dark'], axis='X', verts=10))
        sag_cable(objs, "Jib cable", (p3.x, p3.y, p3.z - 0.14), (-0.96, 2.50, 0.42), 0.06, 0.026, M['Launcher_Dark'], segments=5)
        objs.append(cylinder("Jib hook drum", (-0.96, 2.50, 0.33), 0.12, 0.20, M['Launcher_Dark'], axis='X', verts=10))
        objs.append(box("Crane jib brace", (-0.98, 1.66, 1.92), (0.09, 0.72, 0.09), M['Launcher_Dark'], 0.02, rot=(0.55, 0, 0)))
        # auxiliary generator + cable reel + fuel drum on rear deck
        objs.append(box("Aux generator", (-0.34, 2.72, 0.10), (0.56, 0.46, 0.36), M['Launcher_Olive'], 0.04))
        for k in range(4):
            objs.append(box("Generator louver", (-0.34, 2.72, 0.16 + k * 0.07), (0.42, 0.05, 0.03), M['Launcher_Dark'], 0.006))
        objs.append(cylinder("Cable reel", (0.22, 2.86, 0.22), 0.15, 0.26, M['Launcher_Dark'], axis='X', verts=12))
        objs.append(cylinder("Cable reel wrap", (0.22, 2.86, 0.22), 0.11, 0.30, M['Launcher_Olive'], axis='X', verts=12))
        objs.append(cylinder("Fuel drum", (0.88, 1.74, 0.16), 0.20, 0.56, M['Launcher_Dark'], axis='Z', verts=12))
        objs.append(cylinder("Fuel drum band", (0.88, 1.74, 0.25), 0.208, 0.05, M['Launcher_Olive'], axis='Z', verts=12))
        objs.append(cylinder("Fuel drum cap", (0.88, 1.74, 0.46), 0.07, 0.05, M['Launcher_Dark'], axis='Z', verts=8))
        clump(objs, "Rear snow drift", (0.30, 2.96, 0.06), (0.38, 0.22, 0.08), M['Launcher_Ice'], seed=95)

    if tier >= 3:
        # heavy far-side gantry frame + umbilical arms + armour (keeps rocket silhouette clear from hangar camera)
        gx1, gx2 = -1.38, -1.66
        gy = 1.10
        for px, top in ((gx1, 2.34), (gx2, 2.18)):
            objs.append(box("Gantry column", (px, gy, (top - 0.62) * 0.5), (0.17, 0.22, top + 0.62), M['Launcher_Sand'], 0.035))
            objs.append(box("Gantry column foot", (px, gy, -0.60), (0.38, 0.50, 0.14), M['Launcher_Dark'], 0.04))
            objs.append(box("Gantry hazard wrap", (px, gy - 0.115, 0.20), (0.18, 0.035, 0.34), M['Launcher_Olive'], 0.012))
            bolt_row(objs, "Gantry bolt", (px, gy - 0.12, -0.30), (px, gy - 0.12, top - 0.25), 5, M['Launcher_Dark'], size=(0.04, 0.03, 0.04))
            objs.append(box("Gantry column lamp", (px + 0.02, gy - 0.125, top - 0.22), (0.11, 0.05, 0.16), M['Launcher_Emit'], 0.014))
        objs.append(box("Gantry head beam", ((gx1 + gx2) * 0.5, gy, 2.22), (0.62, 0.20, 0.18), M['Launcher_Sand'], 0.03))
        objs.append(box("Gantry head hazard", ((gx1 + gx2) * 0.5, gy - 0.105, 2.22), (0.46, 0.035, 0.12), M['Launcher_Olive'], 0.01))
        for zz in (0.05, 0.80, 1.56):
            objs.append(rod_between("Gantry cross brace", (gx1, gy, zz), (gx2, gy, zz + 0.44), 0.03, M['Launcher_Dark'], verts=6))
            objs.append(rod_between("Gantry cross brace", (gx2, gy, zz), (gx1, gy, zz + 0.44), 0.03, M['Launcher_Dark'], verts=6))
        for zz, port in ((1.24, (-0.94, 0.25, 0.95)), (1.72, (-0.92, 0.20, 1.55))):
            p_arm = Vector((gx1, gy, zz))
            p_elbow = Vector((port[0] - 0.02, port[1] + 0.10, port[2] + 0.06))
            objs.append(beam_between("Gantry service arm", p_arm, p_elbow, 0.09, 0.09, M['Launcher_Olive'], 0.02))
            objs.append(box("Gantry umbilical head", port, (0.12, 0.16, 0.20), M['Launcher_Dark'], 0.03))
            objs.append(box("Gantry umbilical light", (port[0] + 0.06, port[1] - 0.07, port[2] + 0.03), (0.03, 0.04, 0.06), M['Launcher_Emit'], 0.008))
            sag_cable(objs, "Gantry hose", (p_arm.x + 0.05, p_arm.y - 0.05, p_arm.z - 0.18), (port[0] - 0.05, port[1] + 0.12, port[2] - 0.18), 0.16, 0.03, M['Launcher_Dark'], segments=4)
        for sign in (-1, 1):
            objs.append(box("Skirt end armour", (sign * 2.04, -2.42, -0.66), (0.11, 0.34, 0.74), M['Launcher_Olive'], 0.035))
            objs.append(box("Skirt end armour rear", (sign * 2.04, 2.44, -0.66), (0.11, 0.34, 0.74), M['Launcher_Olive'], 0.035))
            objs.append(box("Reinforced side plate", (sign * 1.145, -0.55, -0.30), (0.08, 0.82, 0.44), M['Launcher_Olive'], 0.03))
            bolt_row(objs, "Reinforced plate bolt", (sign * 1.19, -0.90, -0.12), (sign * 1.19, -0.20, -0.12), 4, M['Launcher_Dark'], size=(0.03, 0.055, 0.055))
            for k in range(3):
                objs.append(box("Snow chain rib", (sign * 1.90, -1.1 + k * 1.1, -1.80), (0.06, 0.86, 0.10), M['Launcher_Dark'], 0.015))
        objs.append(box("Rear armour block", (0.56, 2.86, -0.14), (0.72, 0.30, 0.42), M['Launcher_Sand'], 0.04))
        objs.append(box("Rear armour stripe", (0.56, 3.02, -0.14), (0.54, 0.05, 0.16), M['Launcher_Olive'], 0.012))
        objs.append(box("Gantry beacon", (gx1, gy, 2.415), (0.12, 0.12, 0.10), M['Launcher_Emit'], 0.02))

    root = join(objs, f"ArcticLauncher_Tier{tier}")
    root.data.name = f"ArcticLauncher_Tier{tier}_Mesh"
    return root


def build_launcher(tier):
    reset_scene(); M = make_materials()
    root = arctic_launcher(tier, M)
    path = os.path.join(MODELS, "Vehicles", f"ArcticLauncher_Tier{tier}.fbx")
    report_bounds_and_export(root, None, path, os.path.join(SRC, f"ArcticLauncher_Tier{tier}.blend"),
                             f"ArcticLauncher_Tier{tier}",
                             {"length": 6.50, "width": 4.20, "height": 4.50, "bottom": -2.05, "top_max": 2.47, "tol": 0.36, "bottom_tol": 0.02})


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(args)
    for t in range(4):
        if not only or "rockets" in only or f"rocket{t}" in only:
            build_rocket(t)
        if not only or "launchers" in only or f"launcher{t}" in only:
            build_launcher(t)
