"""Builds Blender-authored Dune Runner, Desert erector-launcher, Coastal Command Ship, debris and Cash Core hardware.
Run: blender --background --python Tools/RealHardware/blender/build_desert_vehicles.py
"""
import bpy
import math
import os
import sys
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from hardware_lib import *  # noqa

ROOT = r"D:\Android development\rocket-game-for-android"
MODELS = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert", "Models")
SRC = r"D:\RocketHardware\source\Desert"


def make_materials():
    m = {}
    m['Hull_Ivory'] = material('Hull_Ivory', (0.80, 0.78, 0.71), 0.35, 0.36)
    m['Hull_Orange'] = material('Hull_Orange', (0.55, 0.16, 0.045), 0.30, 0.40)
    m['Metal_Dark'] = material('Metal_Dark', (0.055, 0.062, 0.070), 0.86, 0.30)
    m['Metal_Steel'] = material('Metal_Steel', (0.33, 0.35, 0.37), 0.92, 0.24)
    m['Metal_Rust'] = material('Metal_Rust', (0.26, 0.13, 0.075), 0.45, 0.65)
    m['Glass_Teal'] = material('Glass_Teal', (0.015, 0.17, 0.20), 0.35, 0.08)
    m['Glass_Dark'] = material('Glass_Dark', (0.02, 0.035, 0.045), 0.45, 0.10)
    m['Emit_Amber'] = material('Emit_Amber', (0.9, 0.45, 0.08), 0.0, 0.4, (1.0, 0.55, 0.12), 5.0)
    m['Emit_Engine'] = material('Emit_Engine', (0.9, 0.35, 0.08), 0.0, 0.4, (1.0, 0.42, 0.10), 7.0)
    m['Emit_White'] = material('Emit_White', (0.9, 0.9, 0.85), 0.0, 0.4, (1.0, 0.95, 0.85), 4.0)
    m['Emit_Gold'] = material('Emit_Gold', (1.0, 0.62, 0.12), 0.0, 0.4, (1.0, 0.66, 0.16), 6.0)
    m['Rubber_Tire'] = material('Rubber_Tire', (0.022, 0.022, 0.024), 0.0, 0.88)
    m['Launcher_Sand'] = material('Launcher_Sand', (0.50, 0.40, 0.24), 0.28, 0.58)
    m['Launcher_Olive'] = material('Launcher_Olive', (0.16, 0.19, 0.10), 0.30, 0.55)
    m['Launcher_Dark'] = material('Launcher_Dark', (0.09, 0.10, 0.09), 0.55, 0.48)
    m['Ship_Hull'] = material('Ship_Hull', (0.24, 0.27, 0.30), 0.45, 0.42)
    m['Ship_Deck'] = material('Ship_Deck', (0.11, 0.125, 0.14), 0.30, 0.62)
    m['Ship_Dark'] = material('Ship_Dark', (0.04, 0.05, 0.06), 0.65, 0.38)
    m['Ship_Red'] = material('Ship_Red', (0.26, 0.06, 0.045), 0.20, 0.62)
    m['Core_Dark'] = material('Core_Dark', (0.05, 0.06, 0.075), 0.90, 0.22)
    m['Core_Gold'] = material('Core_Gold', (0.65, 0.38, 0.08), 0.95, 0.18)
    return m


def rocket_base(tier, M):
    """Dune Runner in Blender coords: nose -Y, tail +Y, up +Z. Matches Unity +Z forward / +Y up."""
    objs = []
    S = 12
    # nose cone (orange)
    nose = loft_y("Nose", [
        (-2.58, 0, 0.02, 0.035, 0.035), (-2.42, 0, 0.02, 0.13, 0.11),
        (-2.15, 0, 0.02, 0.28, 0.22), (-1.82, 0, 0.02, 0.41, 0.33),
        (-1.45, 0, 0.02, 0.50, 0.41),
    ], M['Hull_Orange'], sides=S, do_smooth=True)
    objs.append(nose)
    # main fuselage (ivory)
    fus = loft_y("Fuselage", [
        (-1.45, 0, 0.02, 0.50, 0.41), (-0.95, 0, 0.02, 0.57, 0.48),
        (-0.25, 0, 0.02, 0.63, 0.53), (0.50, 0, 0.02, 0.65, 0.55),
        (1.25, 0, 0.02, 0.61, 0.53), (1.82, 0, 0.02, 0.53, 0.48),
    ], M['Hull_Ivory'], sides=S, do_smooth=True)
    objs.append(fus)
    # tail collar + engine housing
    objs.append(loft_y("Tail collar", [(1.82, 0, 0.02, 0.535, 0.485), (1.93, 0, 0.02, 0.50, 0.455), (2.12, 0, 0.02, 0.49, 0.445)], M['Hull_Orange'], sides=S))
    objs.append(loft_y("Engine housing", [(2.12, 0, 0.02, 0.48, 0.44), (2.30, 0, 0.02, 0.45, 0.42), (2.48, 0, 0.02, 0.40, 0.38)], M['Metal_Dark'], sides=S))
    # engine bell (stepped rings)
    objs.append(loft_y("Engine bell", [
        (2.44, 0, 0.02, 0.32, 0.30), (2.58, 0, 0.02, 0.35, 0.33),
        (2.78, 0, 0.02, 0.43, 0.41), (2.92, 0, 0.02, 0.47, 0.45), (2.96, 0, 0.02, 0.45, 0.43),
    ], M['Metal_Dark'], sides=18, caps=False))
    objs.append(loft_y("Engine inner", [(2.50, 0, 0.02, 0.30, 0.28), (2.94, 0, 0.02, 0.41, 0.39)], M['Metal_Steel'], sides=18, caps=False))
    objs.append(cylinder("Exhaust glow", (0, 2.95, 0.02), 0.34, 0.045, M['Emit_Engine'], axis='Y', verts=18))
    # engine petals / actuators
    for i in range(10):
        a = TAU * i / 10
        x, z = math.cos(a) * 0.485, 0.02 + math.sin(a) * 0.465
        objs.append(box("Nozzle petal", (x, 2.84, z), (0.07, 0.30, 0.05), M['Metal_Steel'], 0.008, rot=(0, -a, 0)))
    for i in range(4):
        a = TAU * i / 4 + math.pi / 4
        x, z = math.cos(a) * 0.47, 0.02 + math.sin(a) * 0.43
        objs.append(rod_between("Nozzle actuator", (x, 2.10, z), (math.cos(a) * 0.52, 2.55, 0.02 + math.sin(a) * 0.48), 0.045, M['Metal_Steel']))
        objs.append(box("Actuator block", (math.cos(a) * 0.47, 2.12, 0.02 + math.sin(a) * 0.43), (0.12, 0.22, 0.12), M['Metal_Dark'], 0.02, rot=(0, -a, 0)))

    # fuselage separator rings / access panels
    for yy in (-0.88, 0.12, 0.98):
        objs.append(loft_y("Panel ring", [(yy - 0.035, 0, 0.02, 0.585, 0.495), (yy + 0.035, 0, 0.02, 0.585, 0.495)], M['Metal_Steel'], sides=S, caps=False))
    # dorsal spine + raised access panels
    objs.append(box("Dorsal spine", (0, 0.55, 0.565), (0.26, 1.75, 0.10), M['Metal_Dark'], 0.03))
    objs.append(box("Spine ridge", (0, 0.55, 0.625), (0.10, 1.45, 0.035), M['Metal_Steel'], 0.01))
    for yy, ww in ((-0.55, 0.32), (0.0, 0.40), (0.95, 0.34), (1.35, 0.26)):
        objs.append(box("Dorsal hatch", (0, yy, 0.555), (ww, 0.24, 0.045), M['Hull_Ivory'], 0.015))
        objs.append(box("Hatch latch", (ww * 0.36, yy, 0.582), (0.055, 0.14, 0.02), M['Metal_Dark'], 0.005))
    for sign in (-1, 1):
        for yy in (-0.95, -0.45, 0.25, 0.85, 1.35):
            objs.append(box("Side service panel", (sign * 0.62, yy, 0.0), (0.035, 0.30, 0.28), M['Metal_Steel'] if yy in (-0.95, 1.35) else M['Hull_Ivory'], 0.012, rot=(0, 0, 0)))
            objs.append(box("Side latch", (sign * 0.645, yy, 0.06), (0.018, 0.10, 0.035), M['Metal_Dark'], 0.004))
        # vent louvers near rear
        for k in range(3):
            objs.append(box("Vent louver", (sign * 0.55, 1.40 + k * 0.11, 0.26), (0.055, 0.055, 0.18), M['Metal_Dark'], 0.006, rot=(0, 0, sign * 0.35)))

    # canopy (teal glass) + frame hoops
    canopy_rings = [(-1.28, 0, 0.39, 0.05, 0.025), (-1.08, 0, 0.45, 0.20, 0.12),
                    (-0.65, 0, 0.50, 0.30, 0.22), (-0.12, 0, 0.48, 0.285, 0.21),
                    (0.22, 0, 0.41, 0.16, 0.09), (0.36, 0, 0.37, 0.04, 0.025)]
    objs.append(loft_y("Canopy glass", canopy_rings, M['Glass_Teal'], sides=12, do_smooth=True))
    for yy, rx, rz, zc in ((-1.06, 0.205, 0.125, 0.45), (-0.68, 0.305, 0.225, 0.50), (-0.12, 0.29, 0.215, 0.48), (0.22, 0.165, 0.095, 0.41)):
        objs.append(loft_y("Canopy frame", [(yy - 0.022, 0, zc, rx + 0.012, rz + 0.012), (yy + 0.022, 0, zc, rx + 0.012, rz + 0.012)], M['Metal_Dark'], sides=12, caps=False))
    objs.append(box("Canopy sill", (0, -0.45, 0.402), (0.58, 1.35, 0.055), M['Metal_Dark'], 0.02))

    # intakes
    for sign in (-1, 1):
        objs.append(box("Intake nacelle", (sign * 0.66, -0.22, -0.02), (0.30, 1.55, 0.47), M['Hull_Ivory'], 0.07))
        objs.append(box("Intake mouth", (sign * 0.66, -1.005, -0.02), (0.215, 0.07, 0.33), M['Metal_Dark'], 0.025))
        objs.append(box("Intake lip", (sign * 0.66, -1.028, -0.02), (0.30, 0.045, 0.44), M['Metal_Steel'], 0.02))
        objs.append(box("Intake splitter", (sign * 0.66, -1.10, -0.02), (0.035, 0.24, 0.40), M['Metal_Steel'], 0.008))
        objs.append(box("Intake RAM panel", (sign * 0.81, -0.15, 0.0), (0.035, 0.8, 0.26), M['Metal_Steel'], 0.008))

    # wings (tier 2/3 wider span) + clipped dark tips + elevon panels
    span_factor = 1.12 if tier >= 2 else 1.0
    tip_x = 2.12 * span_factor
    for sign in (-1, 1):
        pts = [(0.47, -0.42), (tip_x - 0.26, 1.10), (tip_x - 0.26, 1.58), (0.50, 1.86)]
        pts = [(sign * x, y) for (x, y) in (pts if sign > 0 else list(reversed(pts)))]
        objs.append(extrude_xy("Delta wing", pts, 0.095, -0.045, M['Hull_Orange'], bevel=0.028))
        tip_pts = [(tip_x - 0.26, 1.10), (tip_x, 1.22), (tip_x, 1.55), (tip_x - 0.26, 1.60)]
        tip_pts = [(sign * x, y) for (x, y) in (tip_pts if sign > 0 else list(reversed(tip_pts)))]
        objs.append(extrude_xy("Clipped wingtip", tip_pts, 0.085, -0.045, M['Metal_Dark'], bevel=0.022))
        # leading edge strip
        objs.append(rod_between("Wing leading edge", (sign * 0.50, -0.40, -0.045), (sign * (tip_x - 0.02), 1.19, -0.045), 0.022, M['Metal_Steel'], verts=8))
        # elevon panel
        objs.append(box("Elevon", (sign * 1.18, 1.38, -0.002), (0.85, 0.14, 0.028), M['Metal_Dark'], 0.012, rot=(0, 0, sign * -0.30)))
        # wing root fairing
        objs.append(box("Wing root fairing", (sign * 0.62, 0.45, -0.02), (0.28, 1.7, 0.20), M['Hull_Ivory'], 0.055))
        # wingtip nav light
        objs.append(box("Nav light", (sign * (tip_x - 0.03), 1.24, 0.005), (0.055, 0.12, 0.045), M['Emit_Amber'], 0.012))
        # wing fence / pylon hardpoints
        objs.append(box("Wing fence", (sign * 1.28, 0.86, 0.035), (0.045, 0.62, 0.15), M['Metal_Dark'], 0.012, rot=(0, 0, sign * -0.31)))

    # ventral heat shield + belly ribs
    heat_pts = [(-0.34, -0.55), (0.34, -0.55), (0.42, 0.75), (0.30, 1.95), (-0.30, 1.95), (-0.42, 0.75)]
    objs.append(extrude_xy("Belly heat shield", heat_pts, 0.055, -0.47, M['Metal_Dark'], bevel=0.025))
    for yy in (-0.25, 0.35, 0.95, 1.55):
        objs.append(box("Heat shield rib", (0, yy, -0.503), (0.54 - abs(yy - 0.35) * 0.05, 0.06, 0.035), M['Metal_Steel'], 0.008))

    # tail fins (tier 3 bigger, twin canted)
    fin_scale = 1.12 if tier >= 3 else 1.0
    for sign in (-1, 1):
        pts_yz = [(1.22, 0.40), (2.12, 0.40 + 0.86 * fin_scale), (2.30, 0.40 + 0.80 * fin_scale), (2.26, 0.38)]
        fin = extrude_yz("Tail fin", pts_yz, 0.075, sign * (0.56 + (0.10 if tier >= 3 else 0.0)), M['Hull_Orange'], bevel=0.022)
        fin.rotation_euler = Euler((0, sign * 0.18, 0), 'XYZ')
        objs.append(fin)
        # fin tip cap dark
        cap = extrude_yz("Fin cap", [(2.12, 0.40 + 0.86 * fin_scale), (2.30, 0.40 + 0.80 * fin_scale), (2.34, 0.40 + 0.74 * fin_scale), (2.16, 0.40 + 0.79 * fin_scale)],
                         0.09, sign * (0.56 + (0.10 if tier >= 3 else 0.0)), M['Metal_Dark'], bevel=0.015)
        cap.rotation_euler = Euler((0, sign * 0.18, 0), 'XYZ')
        objs.append(cap)

    # pitot probe + nose sensor
    objs.append(rod_between("Pitot probe", (0, -2.56, 0.02), (0, -3.12, 0.02), 0.022, M['Metal_Steel'], verts=8, radius2=0.008))
    objs.append(rod_between("Pitot mount", (0, -2.46, 0.02), (0, -2.62, 0.02), 0.05, M['Metal_Dark'], verts=10))
    # nose sensor dots / RCS
    for sign in (-1, 1):
        objs.append(box("RCS block", (sign * 0.41, -1.78, 0.02), (0.075, 0.16, 0.11), M['Metal_Dark'], 0.018))
    # dorsal antenna
    objs.append(rod_between("Dorsal blade antenna", (0, 1.28, 0.56), (0, 1.42, 0.86), 0.03, M['Metal_Dark'], verts=6, radius2=0.012))

    # Tier hardware
    if tier >= 1:
        for sign in (-1, 1):
            bx = sign * 0.83
            objs.append(loft_y("Booster body", [
                (-0.25, bx, -0.05, 0.03, 0.03), (-0.02, bx, -0.05, 0.135, 0.135), (0.35, bx, -0.05, 0.17, 0.17),
                (1.25, bx, -0.05, 0.18, 0.18), (1.95, bx, -0.05, 0.17, 0.17),
            ], M['Hull_Ivory'], sides=12))
            objs.append(loft_y("Booster nose band", [(-0.25, bx, -0.05, 0.03, 0.03), (-0.02, bx, -0.05, 0.135, 0.135), (0.12, bx, -0.05, 0.158, 0.158)], M['Hull_Orange'], sides=12))
            objs.append(loft_y("Booster nozzle", [(1.95, bx, -0.05, 0.165, 0.165), (2.20, bx, -0.05, 0.145, 0.145), (2.34, bx, -0.05, 0.15, 0.15), (2.44, bx, -0.05, 0.185, 0.185)], M['Metal_Dark'], sides=12, caps=False))
            objs.append(cylinder("Booster glow", (bx, 2.43, -0.05), 0.125, 0.03, M['Emit_Engine'], axis='Y', verts=12))
            objs.append(box("Booster pylon", (bx, 0.35, 0.08), (0.16, 0.62, 0.18), M['Metal_Dark'], 0.03))
            objs.append(loft_y("Booster band", [(0.62, bx, -0.05, 0.19, 0.19), (0.74, bx, -0.05, 0.19, 0.19)], M['Hull_Orange'], sides=12, caps=False))
            objs.append(loft_y("Booster band 2", [(1.38, bx, -0.05, 0.19, 0.19), (1.48, bx, -0.05, 0.19, 0.19)], M['Metal_Dark'], sides=12, caps=False))
            objs.append(box("Booster conduit", (bx - sign * 0.16, 0.75, 0.08), (0.045, 0.86, 0.045), M['Metal_Steel'], 0.012))

    if tier >= 2:
        for sign in (-1, 1):
            # canards / strakes
            pts = [(0.34, -1.72), (0.76, -1.42), (0.74, -1.20), (0.36, -1.26)]
            pts = [(sign * x, y) for (x, y) in (pts if sign > 0 else list(reversed(pts)))]
            objs.append(extrude_xy("Canard", pts, 0.055, 0.03, M['Hull_Orange'], bevel=0.018))
            # wingtip sensor pod
            objs.append(loft_y("Wingtip pod", [(0.85, sign * (tip_x - 0.02), -0.045, 0.025, 0.025), (1.0, sign * (tip_x - 0.02), -0.045, 0.075, 0.075), (1.55, sign * (tip_x - 0.02), -0.045, 0.08, 0.08), (1.73, sign * (tip_x - 0.02), -0.045, 0.025, 0.025)], M['Metal_Dark'], sides=10))
        # add dorsal sensor fairing
        objs.append(loft_y("Dorsal fairing", [(-0.25, 0, 0.56, 0.03, 0.015), (-0.05, 0, 0.59, 0.12, 0.06), (0.65, 0, 0.61, 0.14, 0.07), (0.95, 0, 0.58, 0.04, 0.02)], M['Hull_Ivory'], sides=10))

    if tier >= 3:
        # reinforced collars + armor plates + extra vents
        for yy, mat in ((-0.55, M['Hull_Orange']), (0.42, M['Metal_Dark'])):
            objs.append(loft_y("Reinforced collar", [(yy - 0.12, 0, 0.02, 0.655, 0.565), (yy - 0.07, 0, 0.02, 0.695, 0.60), (yy + 0.07, 0, 0.02, 0.695, 0.60), (yy + 0.12, 0, 0.02, 0.655, 0.565)], mat, sides=S))
        for sign in (-1, 1):
            objs.append(box("Side armor plate", (sign * 0.68, 0.92, 0.02), (0.075, 1.05, 0.42), M['Metal_Dark'], 0.035))
            objs.append(box("Armor plate trim", (sign * 0.725, 0.92, 0.10), (0.025, 0.84, 0.10), M['Hull_Orange'], 0.012))
            for k in range(3):
                objs.append(box("Armor louver", (sign * 0.73, 1.50 + k * 0.095, 0.0), (0.045, 0.05, 0.26), M['Metal_Steel'], 0.008, rot=(0, 0, sign * 0.32)))
            objs.append(box("Nose cheek armor", (sign * 0.47, -1.55, 0.0), (0.07, 0.5, 0.25), M['Metal_Dark'], 0.028, rot=(0, 0, sign * -0.12)))
        objs.append(box("Dorsal reinforced rib", (0, 0.58, 0.665), (0.17, 1.05, 0.075), M['Metal_Steel'], 0.025))

    root = join(objs, f"DuneRunner_Tier{tier}")
    root.data.name = f"DuneRunner_Tier{tier}_Mesh"
    return root


def build_rocket(tier):
    reset_scene(); M = make_materials()
    root = rocket_base(tier, M)
    anchor = bpy.data.objects.new("Nozzle anchor", None)
    bpy.context.collection.objects.link(anchor)
    anchor.location = (0, 2.97, 0.02)
    anchor.empty_display_size = 0.3
    path = os.path.join(MODELS, "Vehicles", f"DuneRunner_Tier{tier}.fbx")
    export_fbx([root, anchor], path, os.path.join(SRC, "DuneRunner_Tier" + str(tier) + ".blend"))
    print("EXPORTED", path)


def build_launcher(tier):
    reset_scene(); M = make_materials()
    objs = []
    theta = math.radians(18.0)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    rocket_z = 0.35  # rocket center above launcher root

    def axis(s):
        return Vector((0.0, -s * cos_t, rocket_z + s * sin_t))

    def under(s, d):
        # offset perpendicular below rocket axis
        return axis(s) + Vector((0.0, -sin_t * d, -cos_t * d))

    axles = {0: [-2.35, 1.25], 1: [-2.45, 0.15, 2.15], 2: [-2.55, -0.75, 1.05, 2.85], 3: [-2.55, -0.75, 1.05, 2.85]}[tier]
    # chassis rails + crossmembers
    for sx in (-0.58, 0.58):
        objs.append(box("Chassis rail", (sx, 0.0, -1.26), (0.17, 7.35, 0.28), M['Launcher_Dark'], 0.035))
    for yy in [-3.3, -2.3, -1.2, -0.1, 1.0, 2.1, 3.2]:
        objs.append(box("Chassis crossmember", (0, yy, -1.24), (1.42, 0.16, 0.20), M['Metal_Dark'], 0.025))
    # rear equipment deck / bed
    objs.append(box("Launcher bed", (0, 1.05, -1.02), (2.35, 4.85, 0.13), M['Launcher_Sand'], 0.035))
    for sx in (-1.15, 1.15):
        objs.append(box("Bed side rail", (sx, 1.05, -0.89), (0.10, 4.7, 0.18), M['Metal_Dark'], 0.025))
    # front bumper, winch, bull bar
    objs.append(box("Front bumper", (0, -3.84, -0.95), (2.55, 0.24, 0.34), M['Metal_Dark'], 0.07))
    objs.append(cylinder("Winch drum", (0, -3.88, -0.88), 0.14, 0.9, M['Metal_Steel'], axis='X', verts=14))
    for sx in (-0.75, 0.75):
        objs.append(rod_between("Bull bar", (sx, -3.96, -0.75), (sx, -3.96, -0.1), 0.035, M['Metal_Dark'], verts=8))

    # cab
    cab_mat = M['Launcher_Sand'] if tier <= 1 else M['Launcher_Olive']
    cab_y = -2.75
    objs.append(box("Cab lower", (0, cab_y, -0.36), (2.30, 1.65, 1.03), cab_mat, 0.11))
    objs.append(box("Cab upper", (0, cab_y + 0.10, 0.34), (2.05, 1.30, 0.55), cab_mat, 0.11))
    # windshield/side glass
    objs.append(box("Windshield", (0, -3.50, 0.38), (1.72, 0.055, 0.36), M['Glass_Dark'], 0.025, rot=(-0.28, 0, 0)))
    for sx in (-1.035, 1.035):
        objs.append(box("Cab side window", (sx, -2.82, 0.34), (0.045, 0.68, 0.34), M['Glass_Dark'], 0.02))
        objs.append(box("Door seam", (sx * 1.012, -2.72, -0.33), (0.035, 0.95, 1.02), M['Launcher_Dark'], 0.015))
        objs.append(box("Door handle", (sx * 1.04, -2.42, -0.18), (0.045, 0.16, 0.05), M['Metal_Steel'], 0.008))
        objs.append(box("Mirror arm", (sx * 1.23, -3.12, 0.38), (0.18, 0.05, 0.05), M['Metal_Dark'], 0.01))
        objs.append(box("Mirror", (sx * 1.34, -3.14, 0.40), (0.06, 0.16, 0.24), M['Glass_Dark'], 0.02))
    # grille + headlights
    objs.append(box("Grille", (0, -3.60, -0.60), (1.34, 0.075, 0.34), M['Metal_Dark'], 0.02))
    for i in range(6):
        objs.append(box("Grille slat", (0, -3.65, -0.72 + i * 0.052), (1.16, 0.035, 0.026), M['Metal_Steel'], 0.004))
    for sx in (-0.92, 0.92):
        objs.append(cylinder("Headlight", (sx, -3.65, -0.45), 0.105, 0.065, M['Emit_White'], axis='Y', verts=14))
        objs.append(cylinder("Headlight ring", (sx, -3.64, -0.45), 0.13, 0.05, M['Metal_Dark'], axis='Y', verts=14))
    # hood / front deck
    objs.append(box("Hood", (0, -2.15, -0.55), (2.0, 1.2, 0.55), cab_mat, 0.08))
    for k in range(3):
        objs.append(box("Hood vent", (0, -1.95 - k * 0.18, -0.255), (0.85, 0.07, 0.035), M['Metal_Dark'], 0.006))
    # roof equipment: beacon, hatch, antenna, lights
    objs.append(cylinder("Roof beacon", (0.55, -2.35, 0.69), 0.085, 0.13, M['Emit_Amber'], verts=12))
    objs.append(cylinder("Roof beacon base", (0.55, -2.35, 0.60), 0.10, 0.04, M['Metal_Dark'], verts=12))
    objs.append(box("Roof rack", (0, -2.45, 0.64), (1.35, 1.05, 0.06), M['Metal_Dark'], 0.02))
    objs.append(rod_between("Cab antenna", (-0.85, -2.05, 0.60), (-0.95, -1.90, 1.55), 0.022, M['Metal_Steel'], verts=8, radius2=0.012))
    if tier >= 1:
        # armored cab additions
        objs.append(box("Cab roof armor", (0, -2.40, 0.71), (1.85, 1.05, 0.095), M['Launcher_Olive'], 0.04))
        objs.append(box("Windshield shield left", (-0.60, -3.57, 0.18), (0.70, 0.055, 0.52), M['Launcher_Olive'], 0.03, rot=(-0.18, 0, 0)))
        objs.append(box("Windshield shield right", (0.60, -3.57, 0.18), (0.70, 0.055, 0.52), M['Launcher_Olive'], 0.03, rot=(-0.18, 0, 0)))
        for sx in (-1.08, 1.08):
            objs.append(box("Cab side armor", (sx, -2.72, -0.10), (0.11, 1.5, 0.85), M['Launcher_Olive'], 0.04))
            for k in range(3):
                objs.append(box("Armor bolt", (sx * 1.165, -3.2 + k * 0.5, 0.2), (0.035, 0.07, 0.07), M['Metal_Steel'], 0.01))

    # wheels
    for ai, ay in enumerate(axles):
        objs.append(cylinder("Axle housing", (0, ay, -1.50), 0.13, 2.30, M['Metal_Dark'], axis='X', verts=12))
        objs.append(cylinder("Differential", (0, ay, -1.48), 0.24, 0.42, M['Metal_Dark'], axis='Y', verts=12))
        for sx in (-1.36, 1.36):
            tire = cylinder("Tire", (sx, ay, -1.49), 0.555, 0.44, M['Rubber_Tire'], axis='X', verts=20)
            objs.append(tire)
            objs.append(cylinder("Wheel rim", (sx * 1.015, ay, -1.49), 0.31, 0.455, M['Launcher_Sand'] if tier % 2 == 0 else M['Launcher_Olive'], axis='X', verts=14))
            objs.append(cylinder("Wheel hub", (sx * 1.05, ay, -1.49), 0.14, 0.13, M['Metal_Steel'], axis='X', verts=12))
            for k in range(6):
                a = TAU * k / 6
                objs.append(cylinder("Lug nut", (sx * 1.09, ay + math.cos(a) * 0.21, -1.49 + math.sin(a) * 0.21), 0.035, 0.05, M['Metal_Dark'], axis='X', verts=8))
            # tread blocks around tire
            for k in range(14):
                a = TAU * k / 14
                yy = ay + math.cos(a) * 0.562
                zz = -1.49 + math.sin(a) * 0.562
                objs.append(box("Tire tread", (sx, yy, zz), (0.46, 0.13, 0.055), M['Rubber_Tire'], 0.012, rot=(-a + math.pi / 2, 0, 0)))
            # fender above wheel
            objs.append(box("Mudguard", (sx, ay, -0.88), (0.58, 1.06, 0.10), M['Launcher_Dark'], 0.035))

    # side fuel tanks, toolboxes, steps
    for sx in (-1.0, 1.0):
        if sx < 0 or tier <= 1:
            objs.append(cylinder("Fuel tank", (sx, -0.55, -1.10), 0.30, 1.45, M['Metal_Steel'], axis='Y', verts=16))
            for k in (-0.42, 0.42):
                objs.append(logo := cylinder("Tank strap", (sx, -0.55 + k, -1.10), 0.315, 0.07, M['Metal_Dark'], axis='Y', verts=16))
        objs.append(box("Toolbox", (sx, 1.35, -0.92), (0.34, 1.15, 0.42), M['Launcher_Sand'], 0.04))
        objs.append(box("Toolbox latch", (sx * 1.16, 1.35, -0.90), (0.03, 0.22, 0.07), M['Metal_Steel'], 0.008))
        objs.append(box("Step rail", (sx * 1.10, -1.35, -1.22), (0.12, 0.85, 0.06), M['Metal_Dark'], 0.015))
    # exhaust stack behind cab
    objs.append(rod_between("Exhaust stack", (1.02, -1.55, -1.15), (1.02, -1.55, 0.75), 0.07, M['Metal_Dark'], verts=10))
    objs.append(rod_between("Exhaust tip", (1.02, -1.55, 0.75), (1.02, -1.42, 0.95), 0.085, M['Metal_Rust'], verts=10))

    # launch rail + cradle
    rail_len = 5.45
    rail_mid = under(0.0, 0.55)
    for sx in (-0.34, 0.34):
        r = box("Launch rail", (sx, rail_mid.y, rail_mid.z), (0.14, rail_len, 0.22), M['Metal_Dark'], 0.03, rot=(-theta, 0, 0))
        objs.append(r)
        # rail top guide strip
        objs.append(box("Rail guide", (sx, rail_mid.y - 0.03, rail_mid.z + 0.105), (0.055, rail_len * 0.96, 0.035), M['Metal_Steel'], 0.008, rot=(-theta, 0, 0)))
    # rail cross ties
    for s in (-2.45, -1.85, -1.1, -0.3, 0.5, 1.3, 1.95):
        p = under(s, 0.55)
        objs.append(box("Rail cross tie", (0, p.y, p.z), (0.94, 0.16, 0.16), M['Metal_Steel'], 0.025, rot=(-theta, 0, 0)))
    # cradle saddles + clamps
    for s in (-1.35, 0.0, 1.25):
        p = under(s, 0.50)
        objs.append(box("Cradle saddle", (0, p.y, p.z), (1.05, 0.30, 0.22), M['Metal_Dark'], 0.05, rot=(-theta, 0, 0)))
        for sx in (-0.58, 0.58):
            a = axis(s)
            objs.append(box("Cradle clamp", (sx, a.y, a.z - 0.03), (0.14, 0.24, 0.38), M['Hull_Orange'] if tier >= 2 else M['Metal_Steel'], 0.04, rot=(-theta, 0, 0)))
            objs.append(cylinder("Clamp bolt", (sx * 1.05, a.y, a.z + 0.10), 0.045, 0.08, M['Metal_Dark'], axis='X', verts=8))
    # hydraulic erector rams (rear)
    for sx in (-0.55, 0.55):
        base = (sx, 1.75, -1.02)
        rail_p = under(-1.85, 0.66)
        tip = (sx, rail_p.y, rail_p.z)
        mid = tuple((Vector(base) + Vector(tip)) / 2)
        objs.append(rod_between("Erector cylinder", base, mid, 0.115, M['Metal_Dark'], verts=12))
        objs.append(rod_between("Erector piston", mid, tip, 0.055, M['Metal_Steel'], verts=10))
        objs.append(cylinder("Erector pivot", (sx, base[1], base[2]), 0.14, 0.18, M['Metal_Steel'], axis='X', verts=12))
    # front support pedestal
    front_p = under(2.05, 0.62)
    objs.append(box("Front rail support", (0, front_p.y + 0.10, (front_p.z - 1.02) / 2 - 0.5), (0.9, 0.22, max(0.2, (-0.90) - front_p.z)), M['Metal_Dark'], 0.035, rot=(-0.18, 0, 0)))
    for sx in (-0.48, 0.48):
        objs.append(rod_between("Front support strut", (sx, front_p.y + 0.10, -1.0), (sx, front_p.y, front_p.z - 0.1), 0.055, M['Metal_Steel'], verts=10))
    # stabilizer legs
    leg_positions = [(-1, -1.55), (1, -1.55)] + ([(-1, 2.25), (1, 2.25)] if tier >= 1 else [])
    for sx, ly in leg_positions:
        objs.append(box("Stabilizer housing", (sx * 1.16, ly, -1.22), (0.48, 0.42, 0.26), M['Metal_Dark'], 0.045))
        objs.append(rod_between("Stabilizer outrigger", (sx * 1.16, ly, -1.22), (sx * 1.95, ly, -1.22), 0.085, M['Metal_Steel'], verts=10))
        objs.append(rod_between("Stabilizer leg", (sx * 1.95, ly, -1.22), (sx * 1.95, ly, -1.98), 0.075, M['Metal_Steel'], verts=10))
        objs.append(cylinder("Stabilizer foot", (sx * 1.95, ly, -2.01), 0.20, 0.075, M['Metal_Dark'], verts=14))
        objs.append(box("Stabilizer foot pad", (sx * 1.95, ly, -2.035), (0.46, 0.46, 0.055), M['Metal_Dark'], 0.03))
    # cables/hoses between generator cab and rail
    objs.append(rod_between("Power cable 1", (0.98, -1.72, -0.90), (0.48, 1.40, -0.62), 0.035, M['Rubber_Tire'], verts=8))
    objs.append(rod_between("Power cable 2", (0.86, -1.72, -0.96), (0.30, 1.20, -0.75), 0.028, M['Rubber_Tire'], verts=8))
    # generator / power unit rear side
    objs.append(box("Power unit", (-0.92, 2.68, -0.86), (0.36, 0.72, 0.42), M['Launcher_Dark'], 0.04))
    objs.append(box("Power unit grille", (-1.105, 2.68, -0.86), (0.025, 0.52, 0.28), M['Metal_Steel'], 0.01))
    for k in range(4):
        objs.append(box("Power unit louver", (-1.125, 2.68, -0.98 + k * 0.075), (0.02, 0.44, 0.025), M['Metal_Dark'], 0.004))
    # cable drum
    objs.append(cylinder("Cable drum", (0.93, 2.78, -0.80), 0.27, 0.42, M['Metal_Dark'], axis='X', verts=14))
    objs.append(cylinder("Cable wrap", (0.93, 2.78, -0.80), 0.20, 0.52, M['Rubber_Tire'], axis='X', verts=14))
    # rear warning beacons + tail lights
    for sx in (-1.0, 1.0):
        objs.append(cylinder("Rear beacon", (sx, 3.42, -0.72), 0.075, 0.12, M['Emit_Amber'], verts=10))
        objs.append(box("Tail light", (sx * 0.95, 3.43, -1.02), (0.24, 0.05, 0.11), M['Emit_Amber'], 0.02))
    # rear tow hooks
    for sx in (-0.72, 0.72):
        objs.append(rod_between("Tow shackle", (sx, 3.45, -1.22), (sx, 3.62, -1.30), 0.045, M['Metal_Steel'], verts=8))

    if tier >= 2:
        # extra heavy-deck equipment: auxiliary missile canisters on side racks
        for sx in (-1.06, 1.06):
            objs.append(box("Canister rack", (sx, 2.55, -0.56), (0.30, 0.95, 0.44), M['Launcher_Dark'], 0.04))
            for k in range(2):
                objs.append(cylinder("Aux canister", (sx, 2.36 + k * 0.36, -0.52), 0.115, 1.04, M['Launcher_Olive'], axis='Y', verts=12))
                objs.append(cylinder("Aux canister cap", (sx, 1.83 + k * 0.36, -0.52), 0.10, 0.09, M['Metal_Steel'], axis='Y', verts=12))
    if tier >= 3:
        # armored gantry arch over the rocket mid-body
        for sx in (-1.22, 1.22):
            objs.append(box("Gantry pylon", (sx, 0.55, 0.76), (0.20, 0.28, 3.62), M['Launcher_Olive'], 0.045))
            objs.append(box("Gantry pylon brace", (sx, 0.55, 2.50), (0.15, 0.95, 0.16), M['Launcher_Olive'], 0.035, rot=(-0.62, 0, 0)))
            objs.append(box("Gantry foot", (sx, 0.55, -0.93), (0.44, 0.55, 0.16), M['Metal_Dark'], 0.035))
            objs.append(cylinder("Gantry work lamp", (sx * 0.84, 0.72, 2.20), 0.075, 0.14, M['Emit_Amber'], axis='Y', verts=10))
            objs.append(box("Gantry actuator box", (sx, 0.55, 1.55), (0.14, 0.34, 0.55), M['Metal_Dark'], 0.03))
        objs.append(box("Gantry crossbeam", (0, 0.55, 2.58), (2.66, 0.24, 0.24), M['Launcher_Olive'], 0.05))
        objs.append(box("Gantry crossbeam stripe", (0, 0.55, 2.71), (1.25, 0.25, 0.035), M['Hull_Orange'], 0.01))
        for sx in (-0.48, 0.48):
            objs.append(rod_between("Gantry umbilical", (sx, 0.62, 2.46), (sx * 0.72, 0.25, 1.55), 0.03, M['Rubber_Tire'], verts=8))

    root = join(objs, f"DesertLauncher_Tier{tier}")
    root.data.name = f"DesertLauncher_Tier{tier}_Mesh"
    path = os.path.join(MODELS, "Vehicles", f"DesertLauncher_Tier{tier}.fbx")
    export_fbx([root], path, os.path.join(SRC, "DesertLauncher_Tier" + str(tier) + ".blend"))
    print("EXPORTED", path)


def ship_footprint(points, z0, thickness, mat, bevel=0.0):
    return extrude_xy("Deckhouse", points, thickness, z0 + thickness / 2, mat, bevel=bevel)


def build_command_ship():
    reset_scene(); M = make_materials()
    # Keep the target at <= 8 material slots by reusing the ship's own paint/metal family.
    M['Hull_Ivory'] = M['Ship_Hull']
    M['Hull_Orange'] = M['Ship_Red']
    M['Metal_Steel'] = M['Metal_Dark']
    objs = []
    # --- Hull loft (stern y=-27 to bow y=+27) ---
    # station: y, deck_z, beam, keel_z
    stations = [
        (-27.0, -10.4, 5.6, -20.0), (-24.5, -10.4, 7.3, -21.0), (-20.0, -10.4, 8.0, -21.0),
        (-10.0, -10.4, 8.25, -21.0), (2.0, -10.4, 8.25, -21.0), (10.0, -10.2, 8.0, -21.0),
        (17.0, -9.8, 6.8, -20.4), (21.5, -9.0, 4.9, -19.2), (24.5, -8.0, 2.7, -17.0), (27.0, -6.6, 0.35, -13.2),
    ]
    verts = []
    for (y, dz, beam, kz) in stations:
        pts = [(-beam, y, dz), (-beam * 0.96, y, dz - 2.9), (-beam * 0.62, y, kz + 2.2),
               (0, y, kz), (beam * 0.62, y, kz + 2.2), (beam * 0.96, y, dz - 2.9), (beam, y, dz)]
        verts.extend(pts)
    faces = []
    ns = len(stations); ring = 7
    for s in range(ns - 1):
        for i in range(ring - 1):
            a = s * ring + i; b = (s + 1) * ring + i; c = (s + 1) * ring + i + 1; d = s * ring + i + 1
            faces.append((a, b, c, d))
    # transom cap and bow cap
    faces.append(tuple(range(ring)))
    faces.append(tuple((ns - 1) * ring + i for i in range(ring)))
    hull = mesh_object("Hull", verts, faces, M['Ship_Hull'], do_smooth=False)
    hull.data.materials.append(M['Ship_Red'])
    for poly in hull.data.polygons:
        # Only the submerged lower hull gets the red anti-fouling coat; keep the entire freeboard/bow in hull paint
        # so rising bow stations do not turn into dark wedges.
        cz = sum(hull.data.vertices[vi].co.z for vi in poly.vertices) / len(poly.vertices)
        if cz < -18.2: poly.material_index = 1
    objs.append(hull)
    # bow stem cap / keel strake
    objs.append(rod_between("Bow stem", (0, 26.9, -6.6), (0, 25.5, -13.5), 0.28, M['Ship_Dark'], verts=8))
    objs.append(rod_between("Keel", (0, -26.0, -19.5), (0, 22.0, -19.2), 0.32, M['Ship_Red'], verts=8))
    # deck planking plates
    for yy, ww, ll in [(-19, 4.8, 6.5), (-11, 5.4, 6.5), (-3, 5.4, 5.0), (10, 5.4, 5.0), (16.5, 4.9, 4.8)]:
        objs.append(box("Deck plate", (0, yy, -10.30), (ww, ll, 0.12), M['Ship_Deck'], 0.03))
    # forecastle raised section near bow
    objs.append(ship_footprint([(-4.8, 18.8), (4.8, 18.8), (3.2, 25.2), (0.2, 26.8), (-0.2, 26.8), (-3.2, 25.2)], -10.3, 1.1, M['Ship_Deck'], 0.10))
    # bow bulwark / rails
    for sgn in (-1, 1):
        objs.append(rod_between("Fore rail", (sgn * 4.65, 19.0, -8.75), (sgn * 3.15, 24.8, -8.15), 0.055, M['Ship_Hull'], verts=8))
        for k in range(6):
            t = k / 5.0
            x = sgn * (4.65 - 1.5 * t); y = 19.0 + 5.8 * t; zdeck = -9.2 + 0.9 * t
            objs.append(rod_between("Fore stanchion", (x, y, zdeck), (x, y, zdeck + 0.85), 0.035, M['Ship_Hull'], verts=6))
            if k < 5:
                t2 = (k + 1) / 5.0
                x2 = sgn * (4.65 - 1.5 * t2); y2 = 19.0 + 5.8 * t2; z2 = -9.2 + 0.9 * t2 + 0.85
                objs.append(rod_between("Fore top rail", (x, y, zdeck + 0.85), (x2, y2, z2), 0.035, M['Ship_Hull'], verts=6))

    # --- Main superstructure ---
    # forward deckhouse block (chamfered stealth-ish)
    objs.append(ship_footprint([(-4.4, 8.8), (4.4, 8.8), (3.8, 11.2), (-3.8, 11.2)], -10.3, 4.8, M['Ship_Hull'], 0.22))
    # bridge tower
    objs.append(ship_footprint([(-3.5, 0.6), (3.5, 0.6), (3.0, 8.6), (-3.0, 8.6)], -5.55, 3.4, M['Ship_Hull'], 0.20))
    # bridge window band (front + sides)
    objs.append(box("Bridge windows", (0, 8.57, -3.05), (4.9, 0.12, 0.72), M['Glass_Dark'], 0.03, rot=(-0.10, 0, 0)))
    for sgn in (-1, 1):
        objs.append(box("Bridge side window", (sgn * 3.06, 4.5, -3.05), (0.11, 5.4, 0.68), M['Glass_Dark'], 0.03))
        objs.append(box("Bridge wing", (sgn * 4.35, 3.4, -2.75), (1.75, 1.55, 0.28), M['Ship_Hull'], 0.08))
        objs.append(box("Bridge wing rail", (sgn * 4.35, 4.14, -2.42), (1.60, 0.06, 0.07), M['Ship_Dark'], 0.015))
        objs.append(box("Bridge wing window", (sgn * 4.38, 4.16, -2.55), (1.35, 0.05, 0.30), M['Glass_Dark'], 0.02))
    objs.append(box("Bridge roof", (0, 4.5, -2.02), (6.0, 8.0, 0.30), M['Ship_Deck'], 0.08))
    # bridge roof details
    objs.append(cylinder("Radar dome", (0, 1.7, -1.55), 0.62, 0.62, M['Ship_Hull'], verts=14))
    objs.append(cylinder("Radar dome base", (0, 1.7, -1.78), 0.75, 0.24, M['Ship_Dark'], verts=14))
    for x in (-2.2, 2.2):
        objs.append(box("Bridge roof locker", (x, 6.6, -1.76), (0.9, 1.2, 0.36), M['Ship_Dark'], 0.04))

    # --- Mast and radar arrays ---
    mast_y = 3.4
    objs.append(box("Mast base", (0, mast_y, -0.8), (1.5, 1.5, 1.8), M['Ship_Hull'], 0.12))
    for sx in (-0.48, 0.48):
        for sy in (-0.42, 0.42):
            objs.append(rod_between("Mast leg", (sx, mast_y + sy, 0.0), (sx * 0.45, mast_y + sy * 0.45, 8.2), 0.085, M['Ship_Hull'], verts=8))
    for zz in (1.6, 3.6, 5.6, 7.3):
        objs.append(box("Mast platform", (0, mast_y, zz), (1.55, 1.25, 0.11), M['Ship_Deck'], 0.025))
        objs.append(box("Mast brace", (0, mast_y, zz + 0.75), (1.2, 1.0, 0.08), M['Ship_Hull'], 0.02))
    # yardarm + radar panels
    objs.append(box("Yardarm", (0, mast_y, 4.6), (5.8, 0.18, 0.16), M['Ship_Hull'], 0.035))
    for sx in (-2.1, 2.1):
        objs.append(box("Radar panel", (sx, mast_y + 0.35, 5.2), (1.7, 0.16, 1.15), M['Ship_Deck'], 0.05, rot=(0.22, 0, 0)))
        objs.append(box("Radar panel rib", (sx, mast_y + 0.45, 5.2), (1.8, 0.05, 0.10), M['Metal_Steel'], 0.015))
    # rotating search radar bar
    objs.append(box("Search radar bar", (0, mast_y, 8.35), (4.2, 0.24, 0.42), M['Ship_Hull'], 0.08))
    objs.append(box("Search radar mount", (0, mast_y, 8.05), (0.42, 0.42, 0.34), M['Ship_Dark'], 0.05))
    # mast top comms + gold command beacon
    objs.append(rod_between("Mast top", (0, mast_y, 8.6), (0, mast_y, 12.8), 0.075, M['Ship_Hull'], verts=8))
    objs.append(cylinder("Command beacon housing", (0, mast_y, 12.75), 0.34, 0.42, M['Ship_Dark'], verts=12))
    objs.append(cylinder("Command beacon lamp", (0, mast_y, 13.15), 0.25, 0.46, M['Emit_Gold'], verts=12))
    objs.append(cylinder("Command beacon top", (0, mast_y, 13.48), 0.31, 0.14, M['Metal_Dark'], verts=12))
    objs.append(rod_between("Command beacon whip", (0, mast_y, 13.5), (0, mast_y, 14.15), 0.035, M['Metal_Steel'], verts=6, radius2=0.012))
    objs.append(cylinder("Command beacon halo", (0, mast_y, 13.15), 0.58, 0.08, M['Emit_Gold'], verts=16))
    # comms antennas / satcom domes on forward deckhouse
    objs.append(cylinder("Satcom dome forward", (0, 8.2, -4.95), 0.85, 0.62, M['Hull_Ivory'], verts=14))
    objs.append(cylinder("Satcom dome base", (0, 8.2, -5.15), 0.95, 0.22, M['Ship_Deck'], verts=14))
    for sx in (-2.0, 2.0):
        objs.append(rod_between("Whip antenna", (sx, 8.4, -5.5), (sx * 1.15, 8.4, -2.0), 0.028, M['Metal_Steel'], verts=6, radius2=0.010))
    # exhaust funnels (two angled stacks aft of mast)
    for sx in (-1.5, 1.5):
        objs.append(loft_rock("Funnel", [(-5.6, sx, -5.6, 1.25, 2.0), (-3.6, sx, -5.4, 1.15, 1.85), (0.2, sx, -5.0, 0.95, 1.45), (1.25, sx, -4.7, 1.12, 1.55)], M['Ship_Hull'], sides=10, seed=41 + int(sx * 3), noise=0.035))
        objs.append(cylinder("Funnel cap", (sx, -4.55, 1.25), 1.05, 0.32, M['Ship_Dark'], verts=12))
        objs.append(cylinder("Funnel inner", (sx, -4.55, 1.44), 0.72, 0.10, M['Metal_Dark'], verts=12))

    # --- Aft hangar / deckhouse ---
    objs.append(ship_footprint([(-4.8, -19.5), (4.8, -19.5), (4.8, -9.5), (-4.8, -9.5)], -10.3, 4.6, M['Ship_Hull'], 0.20))
    objs.append(box("Hangar roof", (0, -14.5, -5.55), (9.7, 10.0, 0.22), M['Ship_Deck'], 0.06))
    # hangar door slats (at stern-facing side? aft wall y=-19.5)
    objs.append(box("Hangar door", (0, -19.58, -8.1), (5.4, 0.12, 3.5), M['Ship_Dark'], 0.04))
    for k in range(7):
        objs.append(box("Hangar slat", (0, -19.67, -9.5 + k * 0.46), (5.0, 0.05, 0.10), M['Metal_Steel'], 0.015))
    # hangar side vents
    for sx in (-4.87, 4.87):
        for k in range(4):
            objs.append(box("Hangar vent", (sx, -12.0 - k * 0.55, -8.4), (0.06, 0.30, 1.4), M['Ship_Dark'], 0.02))
    # lifeboats on boat deck sides
    for sx in (-1, 1):
        objs.append(loft_y("Lifeboat", [(-10.6, sx * 4.35, -5.35, 0.12, 0.12), (-10.1, sx * 4.6, -5.15, 0.42, 0.42), (-7.9, sx * 4.6, -5.15, 0.46, 0.46), (-7.4, sx * 4.35, -5.15, 0.10, 0.10)], M['Hull_Orange'], sides=10))
        objs.append(rod_between("Davit", (sx * 4.2, -10.2, -5.5), (sx * 4.75, -10.2, -4.35), 0.055, M['Metal_Steel'], verts=8))
        objs.append(rod_between("Davit arm", (sx * 4.75, -10.2, -4.35), (sx * 4.6, -9.8, -4.7), 0.04, M['Metal_Steel'], verts=8))
        # liferaft canisters
        for k in range(3):
            objs.append(cylinder("Liferaft", (sx * 4.95, -16.4 + k * 0.55, -8.15), 0.27, 0.52, M['Hull_Ivory'], verts=10))

    # --- Weapon & deck systems ---
    # VLS farm on foredeck (y 13..18)
    objs.append(box("VLS deck module", (0, 15.4, -9.9), (6.0, 4.6, 0.65), M['Ship_Deck'], 0.06))
    for ix in range(5):
        for iy in range(4):
            objs.append(box("VLS cell lid", (-2.2 + ix * 1.1, 13.95 + iy * 0.95, -9.51), (0.72, 0.62, 0.12), M['Ship_Hull'], 0.03))
            objs.append(box("VLS cell seam", (-2.2 + ix * 1.1, 13.95 + iy * 0.95, -9.44), (0.42, 0.03, 0.025), M['Ship_Dark'], 0.005))
    # main gun turret on forecastle
    objs.append(ship_footprint([(-1.6, 20.2), (1.6, 20.2), (1.25, 23.2), (-1.25, 23.2)], -9.2, 1.35, M['Ship_Hull'], 0.14))
    objs.append(box("Gun turret mantlet", (0, 22.5, -8.25), (1.7, 0.65, 0.85), M['Ship_Deck'], 0.12))
    objs.append(rod_between("Main gun barrel", (0, 22.9, -8.35), (0, 26.0, -7.62), 0.105, M['Metal_Dark'], verts=10))
    objs.append(cylinder("Gun muzzle", (0, 26.05, -7.61), 0.16, 0.42, M['Metal_Steel'], axis='Y', verts=10))
    objs.append(box("Gun sight", (0.52, 22.8, -7.75), (0.28, 0.42, 0.30), M['Ship_Dark'], 0.04))
    # CIWS / sensor dome on aft deckhouse top
    objs.append(cylinder("CIWS base", (0, -6.0, -5.22), 0.58, 0.55, M['Ship_Hull'], verts=12))
    objs.append(cylinder("CIWS dome", (0, -6.0, -4.78), 0.46, 0.42, M['Hull_Ivory'], verts=12))
    objs.append(rod_between("CIWS barrels", (0.16, -5.5, -4.82), (0.22, -4.25, -4.62), 0.045, M['Metal_Dark'], verts=8))
    objs.append(rod_between("CIWS barrels 2", (-0.16, -5.5, -4.82), (-0.22, -4.25, -4.62), 0.045, M['Metal_Dark'], verts=8))
    # forward CIWS on bridge roof front
    objs.append(cylinder("Forward sensor mast", (0, 8.2, -1.6), 0.30, 0.45, M['Ship_Hull'], verts=12))
    # anchor windlass + bollards + hatches
    objs.append(cylinder("Anchor windlass", (0, 25.2, -7.25), 0.34, 0.92, M['Metal_Dark'], axis='X', verts=12))
    for sx in (-1.5, 1.5):
        for yy in (24.2, 21.8):
            objs.append(cylinder("Bollard", (sx, yy, -8.0), 0.14, 0.46, M['Metal_Steel'], verts=10))
            objs.append(cylinder("Bollard cap", (sx, yy, -7.78), 0.21, 0.10, M['Metal_Steel'], verts=10))
    for yy in (12.2, 11.0):
        objs.append(cylinder("Deck hatch", (2.4, yy, -10.23), 0.52, 0.10, M['Ship_Hull'], verts=14))
    # anchors on bow
    for sgn in (-1, 1):
        objs.append(box("Anchor pocket", (sgn * 3.9, 22.6, -11.2), (0.55, 1.5, 1.6), M['Ship_Dark'], 0.06))
        objs.append(box("Anchor shank", (sgn * 4.22, 22.6, -11.2), (0.12, 0.32, 1.4), M['Metal_Dark'], 0.03))
    # radar/ECM side sponsons
    for sgn in (-1, 1):
        objs.append(box("ECM sponson", (sgn * 4.6, 1.8, -4.6), (1.1, 1.8, 0.8), M['Ship_Hull'], 0.08))
        objs.append(box("ECM face", (sgn * 5.18, 1.8, -4.6), (0.06, 1.25, 0.48), M['Glass_Dark'], 0.02))

    # --- Deck safety rails around main deck edges ---
    rail_sections = [(-22.0, -17.0, 7.2), (-15.0, -9.0, 8.05), (10.5, 16.5, 7.6)]
    for (y0, y1, beam) in rail_sections:
        for sgn in (-1, 1):
            objs.append(rod_between("Deck rail", (sgn * beam, y0, -9.85), (sgn * beam, y1, -9.85), 0.035, M['Ship_Hull'], verts=6))
            steps = max(2, int(abs(y1 - y0) / 2.0))
            for k in range(steps + 1):
                yy = y0 + (y1 - y0) * k / steps
                objs.append(rod_between("Rail post", (sgn * beam, yy, -10.25), (sgn * beam, yy, -9.85), 0.035, M['Ship_Hull'], verts=6))
    root = join(objs, "CoastalCommandShip")
    root.data.name = "CoastalCommandShip_Mesh"
    path = os.path.join(MODELS, "Targets", "CoastalCommandShip.fbx")
    export_fbx([root], path, os.path.join(SRC, "CoastalCommandShip.blend"))
    print("EXPORTED", path)


def build_debris():
    reset_scene(); M = make_materials()
    pieces = []
    # torn hull plates
    for i, (x, y, z, sx, sy, sz, rx, rz) in enumerate([
        (-6.5, -4.0, 2.0, 5.8, 6.5, 0.9, 0.25, 0.40), (3.0, 2.0, 1.4, 4.8, 8.0, 0.8, -0.2, 0.15),
        (8.0, -5.5, 3.0, 3.8, 4.6, 0.8, 0.4, -0.45), (-2.0, 7.0, 4.0, 4.4, 3.6, 0.8, -0.35, 0.2),
        (0.5, -9.5, 2.4, 3.4, 5.5, 0.75, 0.15, -0.25),
    ]):
        p = box("Hull plate", (x, y, z), (sx, sy, sz), M['Ship_Hull'] if i % 2 == 0 else M['Ship_Red'], 0.12, rot=(rx, 0, rz))
        p.data.materials.append(M['Ship_Dark'])
        for poly in p.data.polygons:
            if poly.normal.z < -0.5 or poly.normal.x > 0.75: poly.material_index = 1
        pieces.append(p)
    # superstructure chunks
    pieces.append(box("Bridge chunk", (-4.0, 3.0, 6.5), (4.6, 3.4, 2.2), M['Ship_Hull'], 0.14, rot=(0.35, 0.2, 0.42)))
    pieces.append(box("Bridge glass chunk", (-4.8, 1.4, 6.5), (2.6, 0.15, 0.75), M['Glass_Dark'], 0.04, rot=(0.35, 0.2, 0.42)))
    pieces.append(box("Funnel wreck", (5.4, 5.2, 7.2), (1.8, 2.2, 4.8), M['Ship_Dark'], 0.2, rot=(0.5, -0.45, 0.25)))
    pieces.append(box("VLS block", (1.0, 8.6, 2.0), (3.8, 3.0, 0.9), M['Ship_Deck'], 0.10, rot=(-0.25, 0.3, 0.1)))
    # mast section + beacon lamp
    pieces.append(rod_between("Mast wreck", (-1.0, -2.0, 4.5), (1.5, -4.5, 11.5), 0.22, M['Ship_Hull'], verts=8))
    pieces.append(rod_between("Yardarm wreck", (0.7, -2.8, 8.8), (4.2, -3.6, 7.6), 0.11, M['Ship_Hull'], verts=8))
    pieces.append(box("Radar panel wreck", (4.4, -3.8, 7.7), (1.8, 0.25, 1.0), M['Ship_Deck'], 0.05, rot=(0.3, 0.2, 0.6)))
    pieces.append(cylinder("Beacon lamp wreck", (1.5, -4.4, 11.55), 0.28, 0.45, M['Emit_Gold'], verts=12))
    # gun turret piece
    pieces.append(box("Gun turret wreck", (6.0, 2.0, 4.6), (2.2, 2.4, 1.3), M['Ship_Hull'], 0.16, rot=(0.45, -0.3, 0.35)))
    pieces.append(rod_between("Barrel wreck", (6.8, 3.0, 5.0), (9.8, 5.4, 6.3), 0.11, M['Metal_Dark'], verts=8))
    root = join(pieces, "CommandShipDebris")
    root.data.name = "CommandShipDebris_Mesh"
    path = os.path.join(MODELS, "Targets", "CommandShipDebris.fbx")
    export_fbx([root], path, os.path.join(SRC, "CommandShipDebris.blend"))
    print("EXPORTED", path)


def build_cash_core():
    reset_scene(); M = make_materials()
    objs = []
    # central core body (axis Z), radius ~1.6, height ~2.2
    objs.append(cylinder("Core body", (0, 0, 0), 0.80, 2.2, M['Core_Dark'], verts=12))
    objs.append(cylinder("Core chamber", (0, 0, 0), 0.56, 2.36, M['Emit_Gold'], verts=12))
    objs.append(cylinder("Core cap top", (0, 0, 1.20), 0.74, 0.18, M['Core_Gold'], verts=12))
    objs.append(cylinder("Core cap bottom", (0, 0, -1.20), 0.74, 0.18, M['Core_Gold'], verts=12))
    for k in range(6):
        a = TAU * k / 6
        x, y = math.cos(a) * 1.06, math.sin(a) * 1.06
        objs.append(box("Core rib", (x, y, 0), (0.20, 0.24, 2.0), M['Core_Dark'], 0.045, rot=(0, 0, a)))
        objs.append(box("Core gold clamp", (math.cos(a) * 1.30, math.sin(a) * 1.30, 0.35), (0.34, 0.16, 0.55), M['Core_Gold'], 0.04, rot=(0, 0, a)))
        objs.append(box("Core clamp upper", (math.cos(a) * 1.30, math.sin(a) * 1.30, -0.35), (0.34, 0.16, 0.55), M['Core_Gold'], 0.04, rot=(0, 0, a)))
        objs.append(box("Core emitter", (math.cos(a) * 1.44, math.sin(a) * 1.44, 0.0), (0.20, 0.11, 0.28), M['Emit_Gold'], 0.025, rot=(0, 0, a)))
    # equator outer ring segments
    for k in range(12):
        a0 = TAU * k / 12; a1 = TAU * (k + 1) / 12
        mid = (a0 + a1) / 2
        seglen = 2 * math.pi * 1.62 / 12 * 0.86
        objs.append(box("Core orbit ring segment", (math.cos(mid) * 1.62, math.sin(mid) * 1.62, 0), (seglen, 0.15, 0.22), M['Core_Gold'], 0.045, rot=(0, 0, mid + math.pi / 2)))
    # upper/lower emitter fins
    for k in range(3):
        a = TAU * k / 3 + 0.52
        x, y = math.cos(a) * 1.18, math.sin(a) * 1.18
        objs.append(rod_between("Core antenna", (x, y, 1.0), (math.cos(a) * 1.66, math.sin(a) * 1.66, 1.72), 0.055, M['Core_Gold'], verts=8, radius2=0.025))
        objs.append(rod_between("Core antenna lower", (x, y, -1.0), (math.cos(a) * 1.66, math.sin(a) * 1.66, -1.72), 0.055, M['Core_Gold'], verts=8, radius2=0.025))
        objs.append(cylinder("Core antenna tip", (math.cos(a) * 1.66, math.sin(a) * 1.66, 1.72), 0.075, 0.24, M['Emit_Gold'], verts=8))
        objs.append(cylinder("Core antenna tip lower", (math.cos(a) * 1.66, math.sin(a) * 1.66, -1.72), 0.075, 0.24, M['Emit_Gold'], verts=8))
    root = join(objs, "BonusCashCore")
    root.data.name = "BonusCashCore_Mesh"
    path = os.path.join(MODELS, "Props", "CashCore.fbx")
    export_fbx([root], path, os.path.join(SRC, "CashCore.blend"))
    print("EXPORTED", path)


if __name__ == "__main__":
    os.makedirs(MODELS, exist_ok=True)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = set(args)
    for t in range(4):
        if not only or "rockets" in only or f"rocket{t}" in only:
            build_rocket(t)
        if not only or "launchers" in only or f"launcher{t}" in only:
            build_launcher(t)
    if not only or "ship" in only:
        build_command_ship()
    if not only or "debris" in only:
        build_debris()
    if not only or "core" in only:
        build_cash_core()
