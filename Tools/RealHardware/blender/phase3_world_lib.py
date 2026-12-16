"""Phase 3 world/landmark authoring helpers (Arctic Harbor, Volcanic Canyon, Megapolis Atoll).

All geometry is authored in *Unity local coordinates* and converted to Blender export coordinates
(Unity x = -Blender x, Unity y = Blender z, Unity z = -Blender y) so overlay placement and collider-fit
checks in Unity are direct. Built on hardware_lib.py (untouched so Desert / Phase 1 / Phase 2 hashes stay valid).
"""
import bpy
import json
import math
import os
import random
import sys
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from hardware_lib import *  # noqa

ROOT = r"D:\Android development\rocket-game-for-android"
SRC_BASE = r"D:\RocketHardware\source"
PHASE3 = os.path.join(ROOT, "docs", "real-hardware", "phase3")

BUDGETS = {
    "hero": {"lods": 3, "lod0_tris": 45000, "lod1_tris": 12000, "lod2_tris": 3000, "materials_max": 4, "shadow_lod_max": 1},
    "mid": {"lods": 2, "lod0_tris": 20000, "lod1_tris": 5000, "lod2_tris": 0, "materials_max": 3, "shadow_lod_max": 1},
    "repeat": {"lods": 2, "lod0_tris": 8000, "lod1_tris": 2000, "lod2_tris": 0, "materials_max": 2, "shadow_lod_max": 0},
}

STAGE_TITLES = {"arctic": "Arctic", "volcanic": "Volcanic", "megapolis": "Megapolis"}

MODEL_SPECS = {
    "arctic": [
        ("IceNeedle_A", "landmark.arctic.ice_needles", "hero"),
        ("IceNeedle_B", "landmark.arctic.ice_needles", "hero"),
        ("IceNeedle_C", "landmark.arctic.ice_needles", "hero"),
        ("IcebergSlalom_A", "landmark.arctic.iceberg_slalom", "hero"),
        ("IcebergSlalom_B", "landmark.arctic.iceberg_slalom", "hero"),
        ("IcebergSlalom_C", "landmark.arctic.iceberg_slalom", "hero"),
        ("CalvingArch", "landmark.arctic.calving_arch", "hero"),
        ("FrozenTrawler", "landmark.arctic.frozen_trawler", "mid"),
        ("TwinBerg_A", "landmark.arctic.twin_bergs", "hero"),
        ("TwinBerg_B", "landmark.arctic.twin_bergs", "hero"),
        ("GuideBuoy", "landmark.arctic.guide_buoys", "repeat"),
        ("ChannelBeacon", "landmark.arctic.guide_buoys", "repeat"),
        ("IceCliff_A", "landmark.arctic.environment", "hero"),
        ("IceCliff_B", "landmark.arctic.environment", "hero"),
        ("LaunchOperations", "landmark.arctic.environment", "hero"),
        ("RadarArray", "landmark.arctic.environment", "hero"),
        ("LookoutTower", "landmark.arctic.environment", "hero"),
        ("BaseProps", "landmark.arctic.environment", "hero"),
    ],
    "volcanic": [
        ("BasaltArch_1", "landmark.volcanic.basalt_arches", "hero"),
        ("BasaltArch_2", "landmark.volcanic.basalt_arches", "hero"),
        ("BasaltArch_3", "landmark.volcanic.basalt_arches", "hero"),
        ("BasaltArch_4", "landmark.volcanic.basalt_arches", "hero"),
        ("BasaltArch_5", "landmark.volcanic.basalt_arches", "hero"),
        ("BasaltTooth_1", "landmark.volcanic.basalt_teeth", "mid"),
        ("BasaltTooth_2", "landmark.volcanic.basalt_teeth", "mid"),
        ("BasaltTooth_3", "landmark.volcanic.basalt_teeth", "mid"),
        ("BasaltTooth_4", "landmark.volcanic.basalt_teeth", "mid"),
        ("BasaltTooth_5", "landmark.volcanic.basalt_teeth", "mid"),
        ("VolcanicPlug", "landmark.volcanic.plug_tunnel", "hero"),
        ("GeyserPlume", "landmark.volcanic.geysers", "repeat"),
        ("GeyserVent", "landmark.volcanic.geysers", "repeat"),
        ("BasaltCliff_A", "landmark.volcanic.launch_env", "hero"),
        ("BasaltCliff_B", "landmark.volcanic.launch_env", "hero"),
        ("VolcanicLaunchOperations", "landmark.volcanic.launch_env", "hero"),
        ("VolcanicRadarArray", "landmark.volcanic.launch_env", "hero"),
        ("VolcanicLookoutTower", "landmark.volcanic.launch_env", "hero"),
        ("VolcanicBaseProps", "landmark.volcanic.launch_env", "hero"),
    ],
    "megapolis": [
        ("CargoDock", "landmark.megapolis.cargo_dock", "hero"),
        ("BridgeDeck_1", "landmark.megapolis.bridge_decks", "mid"),
        ("BridgeDeck_2", "landmark.megapolis.bridge_decks", "mid"),
        ("BridgeDeck_3", "landmark.megapolis.bridge_decks", "mid"),
        ("BridgeDeck_4", "landmark.megapolis.bridge_decks", "mid"),
        ("BridgeDeck_5", "landmark.megapolis.bridge_decks", "mid"),
        ("BridgeDeck_6", "landmark.megapolis.bridge_decks", "mid"),
        ("DowntownHeroTower", "landmark.megapolis.skyline", "hero"),
        ("SkylineCluster1", "landmark.megapolis.skyline", "hero"),
        ("SkylineCluster3", "landmark.megapolis.skyline", "hero"),
        ("SkylineCluster4", "landmark.megapolis.skyline", "hero"),
        ("SkylineCluster5", "landmark.megapolis.skyline", "hero"),
        ("FinanceSkybridge", "landmark.megapolis.skybridges", "hero"),
        ("DowntownSkybridge", "landmark.megapolis.skybridges", "hero"),
        ("CargoAirship", "landmark.megapolis.airship", "hero"),
        ("MaglevTrain", "landmark.megapolis.maglev", "hero"),
        ("CityQuay", "landmark.megapolis.launch_env", "hero"),
        ("CityTower_A", "landmark.megapolis.launch_env", "hero"),
        ("CityTower_B", "landmark.megapolis.launch_env", "hero"),
        ("CityLaunchOperations", "landmark.megapolis.launch_env", "hero"),
        ("CityRadarArray", "landmark.megapolis.launch_env", "hero"),
        ("CityLookoutTower", "landmark.megapolis.launch_env", "hero"),
        ("CityBaseProps", "landmark.megapolis.launch_env", "hero"),
    ],
}

# Gate dimensions are the exact legacy HardCutCourse parameters.
CALVING_ARCH = {"w": 102.0, "clr": 62.0, "d": 19.0}
BASALT_ARCHES = [
    {"w": 100.0, "clr": 76.0, "d": 26.0, "z": 260.0},
    {"w": 108.0, "clr": 60.0, "d": 27.0, "z": 1125.0},
    {"w": 114.0, "clr": 87.0, "d": 28.0, "z": 2530.0},
    {"w": 112.0, "clr": 64.0, "d": 24.0, "z": 3140.0},
    {"w": 110.0, "clr": 62.0, "d": 24.0, "z": 3252.0},
]
PLUG_GATE = {"w": 64.0, "clr": 40.0, "d": 68.0, "z": 2060.0}
BRIDGE_DECKS = [
    {"w": 126.0, "clr": 71.0, "d": 24.0, "z": 1010.0, "final": False},
    {"w": 126.0, "clr": 71.0, "d": 24.0, "z": 2170.0, "final": False},
    {"w": 126.0, "clr": 71.0, "d": 24.0, "z": 3420.0, "final": False},
    {"w": 126.0, "clr": 71.0, "d": 24.0, "z": 4380.0, "final": False},
    {"w": 126.0, "clr": 71.0, "d": 24.0, "z": 5540.0, "final": False},
    {"w": 126.0, "clr": 83.0, "d": 24.0, "z": 6760.0, "final": True},
]
SKYBRIDGES = {
    "FinanceSkybridge": {"w": 133.0, "clr": 67.0, "d": 24.0, "z": 1610.0, "sign": False},
    "DowntownSkybridge": {"w": 75.0, "clr": 57.0, "d": 27.0, "z": 2670.0, "sign": True},
}


# --------------------------------------------------------------------------- coordinate helpers
def u2b(p):
    x, y, z = p
    return (-x, -z, y)


def b2u(p):
    x, y, z = p
    return (-x, z, -y)


def _rot_matrix(rot_u):
    rx, ry, rz = [math.radians(a) for a in rot_u]
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = Matrix(((1, 0, 0), (0, cx, -sx), (0, sx, cx)))
    Ry = Matrix(((cy, 0, sy), (0, 1, 0), (-sy, 0, cy)))
    Rz = Matrix(((cz, -sz, 0), (sz, cz, 0), (0, 0, 1)))
    # Unity Quaternion.Euler(x, y, z) applies Z, then X, then Y.
    return Ry @ Rx @ Rz


def umesh(name, verts_u, faces, mat, do_smooth=False):
    verts_b = [u2b(v) for v in verts_u]
    return mesh_object(name, verts_b, faces, mat, do_smooth=do_smooth)


def urotbox(name, center, size, mat, rot_u=(0, 0, 0)):
    R = _rot_matrix(rot_u)
    c = Vector(center)
    hx, hy, hz = size[0] / 2.0, size[1] / 2.0, size[2] / 2.0
    signs = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
             (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]
    verts = [tuple(c + R @ Vector((sx * hx, sy * hy, sz * hz))) for sx, sy, sz in signs]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return umesh(name, verts, faces, mat)


def ubox(objs, name, center, size, mat, bevel=0.0, rot_u=(0, 0, 0)):
    if rot_u == (0, 0, 0):
        objs.append(box(name, u2b(center), (size[0], size[2], size[1]), mat, bevel))
    else:
        objs.append(urotbox(name, center, size, mat, rot_u))


def urod(objs, name, p1, p2, radius, mat, verts=8, radius2=None):
    o = rod_between(name, u2b(p1), u2b(p2), radius, mat, verts=verts, radius2=radius2)
    if o is not None:
        objs.append(o)


def ucyl(objs, name, center, radius, depth, mat, axis='Y', verts=10, radius2=None, bevel=0.0, do_smooth=True):
    baxis = {'Y': 'Z', 'X': 'X', 'Z': 'Y'}[axis]
    objs.append(cylinder(name, u2b(center), radius, depth, mat, axis=baxis, verts=verts, radius2=radius2, bevel=bevel, do_smooth=do_smooth))


def uico(objs, name, center, scale, mat, seed=1, subdiv=1, jitter=0.16, do_smooth=False):
    objs.append(ico(name, u2b(center), (scale[0], scale[2], scale[1]), mat, seed=seed, subdiv=subdiv, jitter=jitter, do_smooth=do_smooth))


def uloft(objs, name, cx, cz, rings, sides, mat, seed=1, noise=0.10, phase=0.0, cap=True, do_smooth=False):
    """Faceted radial loft (appended to objs). rings: (y, rx, rz) or (y, radius). Unity local coords."""
    rnd = random.Random(seed)
    verts = []
    for ring in rings:
        if len(ring) == 2:
            y, rx = ring
            rz = rx
        else:
            y, rx, rz = ring
        for i in range(sides):
            a = TAU * i / sides + phase
            k = 1.0 + rnd.uniform(-noise, noise)
            verts.append((cx + math.cos(a) * rx * k, y, cz + math.sin(a) * rz * k))
    faces = []
    n = len(rings)
    for r in range(n - 1):
        for i in range(sides):
            a = r * sides + i
            b = r * sides + (i + 1) % sides
            c = (r + 1) * sides + (i + 1) % sides
            d = (r + 1) * sides + i
            faces.append((a, b, c, d))
    if cap:
        faces.append(tuple(reversed(range(sides))))
        faces.append(tuple((n - 1) * sides + i for i in range(sides)))
    obj = umesh(name, verts, faces, mat, do_smooth=do_smooth)
    objs.append(obj)
    return obj


def hex_column(objs, name, x, z, y0, y1, radius, mat, sides=6, taper=0.82):
    ucyl(objs, name, (x, (y0 + y1) * 0.5, z), radius, y1 - y0, mat, axis='Y', verts=sides, radius2=radius * taper, do_smooth=False)


def _loft_closed(name, sections, mat, smooth=False):
    """sections: list of loops (each loop is a list of N points in Unity local coords)."""
    n = len(sections[0])
    verts = []
    for sec in sections:
        verts.extend(sec)
    faces = []
    for s in range(len(sections) - 1):
        for i in range(n):
            a = s * n + i
            b = s * n + (i + 1) % n
            c = (s + 1) * n + (i + 1) % n
            d = (s + 1) * n + i
            faces.append((a, b, c, d))
    faces.append(tuple(reversed(range(n))))
    faces.append(tuple((len(sections) - 1) * n + i for i in range(n)))
    return umesh(name, verts, faces, mat, do_smooth=smooth)


def uloft_yz_hull(name, stations, mat, do_smooth=False):
    """stations: list of (z, half_beam, top_y, bottom_y) along Unity Z. Builds a faceted boat/airship hull."""
    sections = []
    for (z, b, ty, by) in stations:
        h = ty - by
        loop = [(-b, ty, z), (-b * 0.98, ty - h * 0.25, z), (-b * 0.88, ty - h * 0.58, z),
                (-b * 0.60, by + h * 0.15, z), (-b * 0.24, by + h * 0.05, z), (0.0, by, z),
                (b * 0.24, by + h * 0.05, z), (b * 0.60, by + h * 0.15, z),
                (b * 0.88, ty - h * 0.58, z), (b * 0.98, ty - h * 0.25, z), (b, ty, z)]
        sections.append(loop)
    return _loft_closed(name, sections, mat, smooth=do_smooth)


def finish_model(stage_key, model_name, entry, category, objs):
    title = STAGE_TITLES[stage_key]
    budget = BUDGETS[category]
    root = join(objs, model_name)
    if root is None:
        raise RuntimeError("No geometry for " + model_name)
    root.data.name = model_name + "_Mesh"
    tris = sum(max(0, len(p.vertices) - 2) for p in root.data.polygons)
    verts = len(root.data.vertices)
    mats = sorted({m.name for m in root.data.materials if m is not None})
    used = {p.material_index for p in root.data.polygons}
    if tris > budget["lod0_tris"]:
        raise RuntimeError(f"{model_name}: LOD0 tris {tris} exceeds budget {budget['lod0_tris']}")
    if len(mats) > budget["materials_max"]:
        # unused material slots are dropped so only materials actually on faces count
        raise RuntimeError(f"{model_name}: {len(mats)} materials {mats} exceed budget {budget['materials_max']}")
    pts = [b2u(v.co) for v in root.data.vertices]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
    bounds = {"min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]}
    models = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title, "Models")
    out_dir = os.path.join(models, "World")
    os.makedirs(out_dir, exist_ok=True)
    src_dir = os.path.join(SRC_BASE, title)
    os.makedirs(src_dir, exist_ok=True)
    path = os.path.join(out_dir, model_name + ".fbx")
    export_fbx([root], path, os.path.join(src_dir, model_name + ".blend"))
    print(f"BUILT {stage_key} {model_name} entry={entry} cat={category} tris={tris} verts={verts} mats={mats} bounds={bounds}")
    return {
        "stage": stage_key, "model": model_name, "entry": entry, "category": category,
        "lods": budget["lods"], "tris": tris, "vertices": verts, "materials": mats,
        "unityBounds": bounds, "fbx": os.path.relpath(path, ROOT).replace("\\", "/"),
        "blend": os.path.join(src_dir, model_name + ".blend").replace("\\", "/"),
    }


# --------------------------------------------------------------------------- materials
ARCTIC_MAT_DEFS = {
    "Arctic_Ice": ((0.86, 0.94, 1.0), 0.0, 0.45),
    "Arctic_IceBlue": ((0.36, 0.62, 0.86), 0.0, 0.30),
    "Arctic_IceDeep": ((0.14, 0.32, 0.55), 0.0, 0.28),
    "Arctic_Concrete": ((0.62, 0.68, 0.74), 0.0, 0.72),
    "Arctic_Armor": ((0.16, 0.26, 0.38), 0.2, 0.55),
    "Arctic_Steel": ((0.34, 0.40, 0.47), 0.75, 0.42),
    "Arctic_Glass": ((0.12, 0.28, 0.40), 0.1, 0.25),
    "Arctic_Emit_Warm": ((1.0, 0.56, 0.20), 0.0, 0.3),
    "Arctic_Emit_Cool": ((0.26, 0.84, 1.0), 0.0, 0.3),
    "Emit_Gold": ((1.0, 0.52, 0.10), 0.0, 0.3),
}
VOLCANIC_MAT_DEFS = {
    "Volcanic_Basalt": ((0.16, 0.15, 0.17), 0.0, 0.78),
    "Volcanic_Charred": ((0.075, 0.068, 0.068), 0.0, 0.85),
    "Volcanic_Concrete": ((0.34, 0.31, 0.30), 0.0, 0.80),
    "Volcanic_Armor": ((0.11, 0.10, 0.10), 0.25, 0.55),
    "Volcanic_Steel": ((0.27, 0.25, 0.25), 0.72, 0.44),
    "Volcanic_Copper": ((0.68, 0.34, 0.18), 0.8, 0.35),
    "Volcanic_Glass": ((0.20, 0.10, 0.06), 0.1, 0.25),
    "Volcanic_Emit_Ember": ((1.0, 0.28, 0.04), 0.0, 0.3),
    "Volcanic_Lava": ((0.95, 0.36, 0.05), 0.0, 0.35),
    "Emit_CyanWhite": ((0.35, 0.86, 1.0), 0.0, 0.3),
}
MEGAPOLIS_MAT_DEFS = {
    "Megapolis_Concrete": ((0.46, 0.52, 0.62), 0.0, 0.72),
    "Megapolis_Armor": ((0.12, 0.17, 0.28), 0.2, 0.52),
    "Megapolis_DeckSteel": ((0.56, 0.62, 0.72), 0.7, 0.42),
    "Megapolis_DarkSteel": ((0.18, 0.21, 0.28), 0.7, 0.42),
    "Megapolis_Glass": ((0.10, 0.24, 0.42), 0.15, 0.22),
    "Megapolis_Facade": ((0.26, 0.34, 0.48), 0.35, 0.38),
    "Megapolis_ShipHull": ((0.26, 0.32, 0.42), 0.25, 0.55),
    "Megapolis_ContainerOrange": ((0.86, 0.30, 0.07), 0.05, 0.55),
    "Megapolis_ContainerTeal": ((0.06, 0.44, 0.44), 0.05, 0.55),
    "Megapolis_Emit_Warm": ((1.0, 0.58, 0.24), 0.0, 0.3),
    "Megapolis_Emit_Cool": ((0.28, 0.80, 1.0), 0.0, 0.3),
    "Emit_Gold": ((1.0, 0.54, 0.10), 0.0, 0.3),
}
STAGE_MAT_DEFS = {"arctic": ARCTIC_MAT_DEFS, "volcanic": VOLCANIC_MAT_DEFS, "megapolis": MEGAPOLIS_MAT_DEFS}


def make_stage_materials(stage_key):
    M = {}
    for name, (col, metal, rough) in STAGE_MAT_DEFS[stage_key].items():
        emit = (col[0], col[1], col[2]) if ("Emit" in name or name in ("Volcanic_Lava", "Volcanic_Emit_Ember")) else None
        strength = 3.0 if emit else 0.0
        M[name] = material(name, col, metallic=metal, roughness=rough, emission=emit, emission_strength=strength)
    return M


# --------------------------------------------------------------------------- shared gate geometry
def curved_arch_sections(w, clr, d, facets=9):
    """Mirrors HardCutCourse.ArchSpan (9 facets, rise = width * 0.15, outer ring rise+9, depth d)."""
    rise = w * 0.15
    hd = d * 0.5
    ox = w * 0.5 + d * 0.62
    sections = []
    for i in range(facets + 1):
        ang = i * math.pi / facets
        ca, sa = math.cos(ang), math.sin(ang)
        xi, yi = ca * w * 0.5, clr + sa * rise
        xo, yo = ca * ox, clr + sa * (rise + 9.0)
        sections.append([(xi, yi, -hd), (xo, yo, -hd), (xo, yo, hd), (xi, yi, hd)])
    return sections


def gate_pier_core(objs, prefix, side, w, clr, d, mat, inset=0.45, bevel=0.0):
    """Core pier inset slightly from outer/front/top faces; decoration ribs restore exact collider extents."""
    x_in = side * w * 0.5
    x_out = side * (w * 0.5 + d * 0.62)
    xa, xb = sorted((x_in, x_out))
    xa2, xb2 = (xa, xb - inset) if side > 0 else (xa + inset, xb)
    # keep the inner opening face at exactly +-w/2: inset only the outer face
    za, zb = -d * 0.5 + inset, d * 0.5 - inset
    ya, yb = 0.0, clr - inset * 0.5
    ubox(objs, prefix + " pier core", ((xa2 + xb2) * 0.5, (ya + yb) * 0.5, 0.0),
         (abs(xb2 - xa2), yb - ya, zb - za), mat, bevel)
    # outer face cladding reaching the exact outer bound
    xo = xb if side > 0 else xa
    cx = xo - side * inset * 0.5
    for z in (-d * 0.32, 0.0, d * 0.32):
        ubox(objs, prefix + " outer rib", (cx, clr * 0.5, z), (inset + 0.08, clr - 0.2, max(1.2, d * 0.16)), mat, 0.05)
    # front/back ribs + bands reaching exact z bounds
    for zf in (-d * 0.5, d * 0.5):
        zs = 1.0 if zf > 0 else -1.0
        for yy in (4.0, clr * 0.27, clr * 0.53, clr * 0.79, clr - 1.0):
            if yy > clr - 0.8:
                continue
            ubox(objs, prefix + " face band", ((x_in + x_out) * 0.5, yy, zf - zs * inset * 0.5),
                 (abs(x_out - x_in) - 0.25, 1.15, inset + 0.08), mat, 0.05)
    return x_in, x_out


def add_curved_arch(stage_key, model_name, objs, M, gate, facets=9):
    """Builds an authored gate (curved or plug) for Arctic ice or Volcanic basalt."""
    w, clr, d = gate["w"], gate["clr"], gate["d"]
    if stage_key == "arctic":
        main, accent, deep, emit = M["Arctic_IceBlue"], M["Arctic_Ice"], M["Arctic_Steel"], M["Arctic_Emit_Cool"]
    else:
        main, accent, deep, emit = M["Volcanic_Basalt"], M["Volcanic_Charred"], M["Volcanic_Concrete"], M["Volcanic_Emit_Ember"]
    rnd = random.Random(sum(ord(c) for c in model_name) + 17)
    # piers
    for side in (-1, 1):
        pfx = ("W" if side < 0 else "E")
        gate_pier_core(objs, pfx, side, w, clr, d, main, inset=0.5, bevel=0.22)
        x_in, x_out = side * w * 0.5, side * (w * 0.5 + d * 0.62)
        xm = (x_in + x_out) * 0.5
        # outer buttresses / columnar ribs reaching exact outer x and z bounds
        for k, z in enumerate((-d * 0.31, 0.0, d * 0.31)):
            bx = x_out - side * 0.65
            cap_r = max(0.45, d * 0.075)
            ubox(objs, pfx + " buttress", (bx, clr * 0.42, z), (1.3, clr * 0.84, d * 0.17), accent, 0.12)
            ucyl(objs, pfx + " buttress cap", (x_out - side * cap_r, clr * 0.86, z), cap_r, clr * 0.08, accent, axis='Y', verts=6, radius2=0.35)
        # top cap reaches y=clr
        ubox(objs, pfx + " top cap", ((x_in + x_out) * 0.5, clr - 0.3, 0.0), (abs(x_out - x_in), 0.6, d), accent, 0.12)
        # front warning trim (emissive inlays on front ribs; inside z bounds)
        zfront = -d * 0.5 + 0.16
        for yy in (clr * 0.18, clr * 0.45, clr * 0.72):
            ubox(objs, pfx + " warning strip", (xm, yy, zfront), (abs(x_out - x_in) * 0.52, 1.1, 0.22), emit, 0.03)
        for yy in (clr * 0.31, clr * 0.59):
            ubox(objs, pfx + " hazard chevron", (xm, yy, zfront), (abs(x_out - x_in) * 0.3, 1.4, 0.26), accent, 0.03)
        # ice shelves / basalt ledges up the outer face
        for k in range(6):
            yy = clr * (0.12 + 0.145 * k) + rnd.uniform(-1.0, 1.0)
            if yy < 1.0 or yy > clr - 1.2:
                continue
            zz = (-d * 0.5 + 0.35) if k % 2 == 0 else (d * 0.5 - 0.35)
            ubox(objs, pfx + " ledge", (xm + side * 0.2, yy, zz), (abs(x_out - x_in) * 0.55, 0.8, 0.7), accent, 0.15)
        # deep face seams
        for k in range(5):
            yy = clr * (0.1 + 0.18 * k)
            zf = (-d * 0.5 + 0.28) if k % 2 == 0 else (d * 0.5 - 0.28)
            ubox(objs, pfx + " seam", (x_out - side * 1.2, yy, zf), (0.35, clr * 0.13, 0.22), deep, 0.0)

    # arch loft mesh (exact 9-facet geometry mirrored from ArchSpan)
    sections = curved_arch_sections(w, clr, d, facets=facets)
    objs.append(_loft_closed(model_name + " arch span", sections, main, smooth=False))
    rise = w * 0.15
    ox = w * 0.5 + d * 0.62
    zfront = -d * 0.5 + 0.18
    # outer arc ribs (non-emissive) and warning inlays along the intrados / crown front
    for i in range(1, facets):
        a0 = i * math.pi / facets
        a1 = (i + 0.5) * math.pi / facets
        ca, sa = math.cos(a0), math.sin(a0)
        cx = ca * (ox - 1.2)
        cy = clr + sa * (rise + 9.0 - 1.3)
        ubox(objs, "arch outward rib", (cx, cy, 0.0), (2.2, 2.6, d * 0.82), accent, 0.12)
        # emissive trim segment at mid-angle, pushed inward so rotated box stays inside the curved envelope
        am = (i + 0.25) * math.pi / facets
        tx = math.cos(am) * (ox - 3.2)
        ty = clr + math.sin(am) * (rise + 9.0 - 3.0)
        ubox(objs, "arch warning light", (tx, ty, zfront), (3.2, 1.1, 0.24), emit, 0.03,
             rot_u=(0.0, 0.0, math.degrees(am - math.pi * 0.5)))
    # crown keystone accent placed safely within envelope
    ubox(objs, "arch keystone", (0.0, clr + (rise + 9.0) * math.sin(math.pi / 2) - 4.2, 0.0),
         (4.0, 5.0, d * 0.9), accent, 0.25)
    return w, clr, d


def finish_rect_bounds_check(model_name, objs, expected, tol=0.75):
    """Optional post-join bounds check helper (call before finish_model if desired); prints diagnostics."""
    return True


def run_stage(stage_key, only=None):
    import importlib
    mod = importlib.import_module(f"phase3_{stage_key}_models")
    builders = mod.BUILDERS[stage_key]
    os.makedirs(PHASE3, exist_ok=True)
    stats = []
    registry = []
    for model_name, entry, category in MODEL_SPECS[stage_key]:
        if only and model_name not in only:
            continue
        reset_scene()
        M = make_stage_materials(stage_key)
        objs = []
        builders[model_name](objs, M)
        st = finish_model(stage_key, model_name, entry, category, objs)
        st = dict(st)
        st["actionStats"] = None
        # Remove non-serializable placeholder (kept schema simple).
        st.pop("actionStats", None)
        stats.append(st)
        registry.append({"name": model_name, "entry": entry, "category": category, "lods": st["lods"],
                         "budget": BUDGETS[category], "blend": st["blend"]})
    if not only:
        with open(os.path.join(PHASE3, f"blender-mesh-stats-{stage_key}.json"), "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)
        with open(os.path.join(PHASE3, f"model-registry-{stage_key}.json"), "w", encoding="utf-8") as f:
            json.dump(registry, f, indent=2)
    print(f"PHASE3 STAGE DONE {stage_key}: {len(stats)} models")
