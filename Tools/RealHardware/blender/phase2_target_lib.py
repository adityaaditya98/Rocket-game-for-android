"""Shared helpers for Phase 2 capital targets (Arctic Icebound Fortress, Volcanic Magma Stronghold,
Megapolis Offshore Command Citadel) + authored destruction debris.

Blender authoring coordinates:
  +Z = up (Unity +Y), +Y = approach-facing front (Unity -Z), +X = Blender right (maps to Unity -X).
  Envelope guard: |x| <= 34.95, |y| <= 25.2, z in [-20.75, 20.9] -> Unity hitbox 70 x 42 x 51 around local zero.
Built on top of hardware_lib.py (untouched so Desert/Phase 1 provenance hashes stay valid).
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
SRC_BASE = r"D:\RocketHardware\source"
PHASE2_DOCS = os.path.join(ROOT, "docs", "real-hardware", "phase2")
ENVELOPE = {"x": 34.95, "y": 25.2, "zmin": -20.75, "zmax": 20.9}
BEACON_X = 0.0
BEACON_Y = 5.0  # Blender +Y front -> Unity local z = -5


def stage_paths(stage_folder):
    models = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", stage_folder, "Models")
    src = os.path.join(SRC_BASE, stage_folder)
    for d in (src, os.path.join(models, "Targets"), os.path.join(models, "LODs")):
        os.makedirs(d, exist_ok=True)
    return models, src


def bbox(objs, name, center, size, mat, bevel=0.06, rot=(0, 0, 0), segments=1):
    objs.append(box(name, center, size, mat, bevel, rot=rot, segments=segments))


def plank(objs, name, center, size, mat, rot=(0, 0, 0)):
    objs.append(box(name, center, size, mat, 0.0, rot=rot))


def cyl(objs, name, center, radius, depth, mat, axis='Z', verts=12, radius2=None, bevel=0.0, rot=None, do_smooth=True):
    objs.append(cylinder(name, center, radius, depth, mat, axis=axis, verts=verts, bevel=bevel, rot=rot, radius2=radius2, do_smooth=do_smooth))


def rod(objs, name, p1, p2, radius, mat, verts=8, radius2=None):
    o = rod_between(name, p1, p2, radius, mat, verts=verts, radius2=radius2)
    if o is not None:
        objs.append(o)


def clump(objs, name, center, scale, mat, seed=1, subdiv=1, jitter=0.22):
    objs.append(ico(name, center, scale, mat, seed=seed, subdiv=subdiv, jitter=jitter, do_smooth=(subdiv >= 2)))


def bolts(objs, name, p1, p2, count, mat, size=0.11):
    p1 = Vector(p1)
    p2 = Vector(p2)
    for i in range(count):
        t = i / max(1, count - 1)
        p = p1.lerp(p2, t)
        objs.append(box(name, tuple(p), (size, size, size), mat, 0.02))


def panel_seams_x(objs, name, x0, x1, y, z0, z1, cols, rows, mat, normal_sign=1, thick=0.10):
    """Horizontal + vertical seam strips across an X-spanning wall at plane y (front if normal_sign=+1)."""
    yy = y + normal_sign * thick * 0.35
    for r in range(1, rows):
        z = z0 + (z1 - z0) * r / rows
        objs.append(box(name, ((x0 + x1) / 2, yy, z), (abs(x1 - x0), thick, thick), mat, 0.015))
    for c in range(0, cols + 1):
        x = x0 + (x1 - x0) * c / cols
        objs.append(box(name, (x, yy, (z0 + z1) / 2), (thick, thick, abs(z1 - z0)), mat, 0.015))


def panel_seams_y(objs, name, y0, y1, x, z0, z1, cols, rows, mat, normal_sign=1, thick=0.10):
    """Horizontal + vertical seam strips across a Y-spanning wall at plane x (faces +x if normal_sign=+1)."""
    xx = x + normal_sign * thick * 0.35
    for r in range(1, rows):
        z = z0 + (z1 - z0) * r / rows
        objs.append(box(name, (xx, (y0 + y1) / 2, z), (thick, abs(y1 - y0), thick), mat, 0.015))
    for c in range(0, cols + 1):
        y = y0 + (y1 - y0) * c / cols
        objs.append(box(name, (xx, y, (z0 + z1) / 2), (thick, thick, abs(z1 - z0)), mat, 0.015))


def window_band(objs, name, wall_axis, wall_pos, side, center, span, height, panes, frame_mat, glass_mat,
                lit_mat, lit_fn=None, thickness=0.20, frame=0.16, deep=0.34):
    """Framed window band on a wall.
    wall_axis='X': band runs along X at Y=wall_pos (side=+1 faces +Y); center=(mid_x, z).
    wall_axis='Y': band runs along Y at X=wall_pos (side=+1 faces +X); center=(mid_y, z).
    """
    mid, zc = center
    sign = 1 if side >= 0 else -1
    face = wall_pos + sign * deep * 0.5
    if wall_axis == 'X':
        # top/bottom frames + mullions
        for dz in (-height / 2, height / 2):
            objs.append(box(name + " frame", (mid, face, zc + dz), (span + frame, deep, frame), frame_mat, 0.04))
        for i in range(panes + 1):
            x = mid - span / 2 + span * i / panes
            objs.append(box(name + " mullion", (x, face, zc), (frame, deep, height), frame_mat, 0.04))
        pw = span / panes
        for i in range(panes):
            x = mid - span / 2 + (i + 0.5) * pw
            lit = lit_fn(i) if lit_fn else (i % 3 == 0)
            m = lit_mat if lit else glass_mat
            objs.append(box(name + " pane", (x, face + sign * 0.02, zc), (pw - frame * 1.25, 0.10, height - frame * 1.15), m, 0.02))
    else:
        for dz in (-height / 2, height / 2):
            objs.append(box(name + " frame", (face, mid, zc + dz), (deep, span + frame, frame), frame_mat, 0.04))
        for i in range(panes + 1):
            y = mid - span / 2 + span * i / panes
            objs.append(box(name + " mullion", (face, y, zc), (deep, frame, height), frame_mat, 0.04))
        pw = span / panes
        for i in range(panes):
            y = mid - span / 2 + (i + 0.5) * pw
            lit = lit_fn(i) if lit_fn else (i % 3 == 0)
            m = lit_mat if lit else glass_mat
            objs.append(box(name + " pane", (face + sign * 0.02, y, zc), (0.10, pw - frame * 1.25, height - frame * 1.15), m, 0.02))


def railing(objs, name, p1, p2, height, posts, mat, radius=0.065, mid=True):
    p1 = Vector(p1)
    p2 = Vector(p2)
    top1 = p1 + Vector((0, 0, height))
    top2 = p2 + Vector((0, 0, height))
    rod(objs, name + " top rail", top1, top2, radius, mat, verts=6)
    if mid:
        rod(objs, name + " mid rail", p1 + Vector((0, 0, height * 0.52)), p2 + Vector((0, 0, height * 0.52)), radius * 0.75, mat, verts=6)
    for i in range(posts + 1):
        t = i / max(1, posts)
        base = p1.lerp(p2, t)
        rod(objs, name + " post", base, base + Vector((0, 0, height)), radius, mat, verts=6)


def railing_rect(objs, name, x0, x1, y0, y1, z, height, mat, spacing=3.2):
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    edges = [((x0, y0, z), (x1, y0, z)), ((x1, y0, z), (x1, y1, z)), ((x1, y1, z), (x0, y1, z)), ((x0, y1, z), (x0, y0, z))]
    for i, (a, b) in enumerate(edges):
        length = (Vector(b) - Vector(a)).length
        railing(objs, name, a, b, height, max(2, int(length / spacing)), mat)


def ladder(objs, name, x, y, z0, z1, mat, width=0.62, rung=0.72):
    for sx in (-width / 2, width / 2):
        rod(objs, name + " rail", (x + sx, y, z0), (x + sx, y, z1), 0.055, mat, verts=6)
    n = max(2, int(abs(z1 - z0) / rung))
    for i in range(1, n):
        z = z0 + (z1 - z0) * i / n
        rod(objs, name + " rung", (x - width / 2, y, z), (x + width / 2, y, z), 0.04, mat, verts=6)


def lattice_mast(objs, name, cx, cy, z0, z1, half, mat, levels=4, leg=0.14, brace=0.065, taper=0.55, brace_verts=6):
    def corner(i, z):
        h = half * (1.0 - (1.0 - taper) * (z - z0) / max(0.01, z1 - z0))
        sx = -1 if i in (0, 3) else 1
        sy = -1 if i in (0, 1) else 1
        return Vector((cx + sx * h, cy + sy * h, z))
    for i in range(4):
        rod(objs, name + " leg", corner(i, z0), corner(i, z1), leg, mat, verts=8)
    for lv in range(levels + 1):
        z = z0 + (z1 - z0) * lv / levels
        for i in range(4):
            rod(objs, name + " frame", corner(i, z), corner((i + 1) % 4, z), brace, mat, verts=brace_verts)
    for lv in range(levels):
        za = z0 + (z1 - z0) * lv / levels
        zb = z0 + (z1 - z0) * (lv + 1) / levels
        for i in range(4):
            a0, a1 = corner(i, za), corner((i + 1) % 4, za)
            b0, b1 = corner(i, zb), corner((i + 1) % 4, zb)
            rod(objs, name + " brace", a0, b1, brace * 0.85, mat, verts=brace_verts)
            rod(objs, name + " brace", a1, b0, brace * 0.85, mat, verts=brace_verts)


def dish(objs, name, center, radius, depth, mat, feed_mat, rot=(0, 0, 0)):
    """Truncated-cone radar/satcom dish facing +Y before rotation."""
    objs.append(cylinder(name + " dish", center, radius, depth, mat, axis='Y', verts=16, radius2=radius * 0.32, bevel=0.0, rot=rot))
    # feed arm is authored in the same local frame via small offset objects (approx, unrotated when rot=0)
    if rot == (0, 0, 0):
        cx, cy, cz = center
        rod(objs, name + " feed", (cx, cy + depth * 0.5, cz), (cx, cy + depth * 0.5 + radius * 0.62, cz), 0.09, feed_mat, verts=6)
        objs.append(box(name + " receiver", (cx, cy + depth * 0.5 + radius * 0.62, cz), (0.5, 0.32, 0.5), feed_mat, 0.06))


def beacon_assembly(objs, prefix, x, y, z_deck, z_lamp, z_top, pedestal_mat, mast_mat, housing_mat, lamp_mat,
                    lamp_r=0.95, halo_r=1.75, mast_half=0.95, flood_mat=None, legs_from=None):
    """Armored command beacon mast: pedestal, 4-leg lattice mast, service platform, lamp housing, crystal lamp,
    halo rings, whip antenna reaching z_top. Only the lamp/crystal/halo use lamp_mat (so tests can localize them)."""
    cz = z_deck
    objs.append(box(prefix + " pedestal lower", (x, y, cz + 0.65), (4.2, 4.2, 1.3), pedestal_mat, 0.14))
    objs.append(box(prefix + " pedestal upper", (x, y, cz + 1.55), (3.1, 3.1, 0.75), pedestal_mat, 0.12))
    for sx in (-1.6, 1.6):
        for sy in (-1.6, 1.6):
            objs.append(box(prefix + " anchor bolt", (x + sx, y + sy, cz + 1.34), (0.34, 0.34, 0.16), housing_mat, 0.03))
    z_mast0 = cz + 1.95
    z_mast1 = z_lamp - 1.05
    if legs_from is not None:
        z_mast0 = legs_from
    levels = max(2, min(4, int(round((z_mast1 - z_mast0) / 0.72))))
    lattice_mast(objs, prefix + " mast", x, y, z_mast0, z_mast1, mast_half, mast_mat, levels=levels, leg=0.13, brace=0.06, taper=0.62)
    # service platform around the mast head
    objs.append(box(prefix + " platform", (x, y, z_mast1 + 0.08), (2.9, 2.9, 0.22), pedestal_mat, 0.07))
    railing_rect(objs, prefix + " platform rail", x - 1.3, x + 1.3, y - 1.3, y + 1.3, z_mast1 + 0.18, 0.85, housing_mat, spacing=1.6)
    # cross arms / antenna yards on the mast
    for k, zz in enumerate((z_mast0 + (z_mast1 - z_mast0) * 0.45, z_mast0 + (z_mast1 - z_mast0) * 0.72)):
        w = 2.6 - k * 0.5
        objs.append(box(prefix + " yard", (x, y, zz), (w, 0.18, 0.18), mast_mat, 0.04))
        for sx in (-w * 0.36, w * 0.36):
            rod(objs, prefix + " yard whip", (x + sx, y, zz), (x + sx, y, zz + 1.25), 0.035, mast_mat, verts=6, radius2=0.015)
    # lamp base drum, crystal lamp, collars and halo rings (all lamp_mat except structural collar rings)
    objs.append(cylinder(prefix + " lamp drum", (x, y, z_lamp - 0.72), lamp_r * 0.82, 0.42, housing_mat, verts=12))
    objs.append(cylinder(prefix + " lamp collar low", (x, y, z_lamp - 0.46), lamp_r * 1.12, 0.16, housing_mat, verts=12))
    objs.append(cylinder(prefix + " lamp crystal", (x, y, z_lamp), lamp_r, 1.24, lamp_mat, verts=12))
    objs.append(cylinder(prefix + " lamp crystal top", (x, y, z_lamp + 0.84), lamp_r, 0.44, lamp_mat, verts=12, radius2=lamp_r * 0.34))
    objs.append(cylinder(prefix + " lamp crystal low", (x, y, z_lamp - 0.84), lamp_r, 0.44, lamp_mat, verts=12, radius2=lamp_r * 0.34, rot=(math.pi, 0, 0)))
    objs.append(cylinder(prefix + " lamp halo A", (x, y, z_lamp), halo_r, 0.16, lamp_mat, verts=16))
    objs.append(cylinder(prefix + " lamp halo B", (x, y, z_lamp + 0.56), halo_r * 0.74, 0.12, lamp_mat, verts=16))
    objs.append(cylinder(prefix + " lamp halo C", (x, y, z_lamp - 0.56), halo_r * 0.74, 0.12, lamp_mat, verts=16))
    # four angled halo support struts
    for k in range(4):
        a = math.pi * 0.25 + k * math.pi * 0.5
        px, py = x + math.cos(a) * halo_r * 0.86, y + math.sin(a) * halo_r * 0.86
        rod(objs, prefix + " halo strut", (x + math.cos(a) * lamp_r * 0.7, y + math.sin(a) * lamp_r * 0.7, z_lamp - 0.5),
            (px, py, z_lamp), 0.045, housing_mat, verts=6)
    # crown cap + whip antenna reaching z_top
    objs.append(cylinder(prefix + " lamp cap", (x, y, z_lamp + 1.02), lamp_r * 0.44, 0.20, housing_mat, verts=10))
    rod(objs, prefix + " whip", (x, y, z_lamp + 1.08), (x, y, z_top), 0.075, mast_mat, verts=6, radius2=0.02)
    objs.append(box(prefix + " strobe", (x, y, z_top - 0.10), (0.16, 0.16, 0.20), lamp_mat, 0.03))
    # flood lamps on the platform corners (housing + optional emissive)
    for sx, sy in ((-1.15, 1.15), (1.15, 1.15), (-1.15, -1.15), (1.15, -1.15)):
        objs.append(box(prefix + " flood housing", (x + sx, y + sy, z_mast1 + 0.62), (0.48, 0.34, 0.34), housing_mat, 0.06))
        if flood_mat is not None:
            objs.append(box(prefix + " flood lens", (x + sx, y + sy + 0.17, z_mast1 + 0.62), (0.34, 0.07, 0.22), flood_mat, 0.02))
    return (x, y, z_lamp)


BEAM_START_Z = 20.45
BEAM_TOP_Z = 36.0
BEAM_KEEP_GROUP = "BeaconKeep"


def beacon_beam(objs, name, x, y, z0, z1, mat, r_base=0.34, r_mid=0.62, r_top=0.22, sides=10):
    """Authored emissive beacon beam column rising from the command lamp above the roof silhouette.
    Uses the existing beacon material slot (no extra material) and extends above the 42 m hitbox top
    (structural envelope remains inside the hitbox; the beam is intentionally visible at final approach,
    replacing the legacy HardCutCourse beacon beam that reached even higher, ~y 80-94 local)."""
    zmid = z0 + (z1 - z0) * 0.24
    objs.append(cylinder(name + " beam collar", (x, y, z0 + 0.22), r_base * 1.25, 0.44, mat, verts=sides, do_smooth=True))
    objs.append(cylinder(name + " beam lower", (x, y, (z0 + zmid) * 0.5), r_base, zmid - z0, mat, verts=sides, radius2=r_mid, do_smooth=True))
    objs.append(cylinder(name + " beam upper", (x, y, (zmid + z1) * 0.5), r_mid, z1 - zmid, mat, verts=sides, radius2=r_top, do_smooth=True))


def check_bounds(root, label, envelope=None):
    env = envelope or ENVELOPE
    all_v = [v.co.copy() for v in root.data.vertices]
    struct_v = [c for c in all_v if c.z <= env["zmax"] + 0.05]
    beam_v = [c for c in all_v if c.z > env["zmax"] + 0.05]
    tris = sum(max(0, len(p.vertices) - 2) for p in root.data.polygons)
    mats = sorted({m.name for m in root.data.materials if m is not None})
    xs = [c.x for c in struct_v]; ys = [c.y for c in struct_v]; zs = [c.z for c in struct_v]
    xmin, xmax, ymin, ymax, zmin, zmax = min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)
    print(f"BOUNDS {label} structure blender x=[{xmin:.2f},{xmax:.2f}] y=[{ymin:.2f},{ymax:.2f}] z=[{zmin:.2f},{zmax:.2f}]")
    print(f"BOUNDS {label} structure unity x=[{-xmax:.2f},{-xmin:.2f}] y=[{zmin:.2f},{zmax:.2f}] z=[{-ymax:.2f},{-ymin:.2f}] size=({xmax-xmin:.2f},{zmax-zmin:.2f},{ymax-ymin:.2f})")
    if beam_v:
        bxs = [c.x for c in beam_v]; bys = [c.y for c in beam_v]; bzs = [c.z for c in beam_v]
        bxmin, bxmax, bymin, bymax, bzmin, bzmax = min(bxs), max(bxs), min(bys), max(bys), min(bzs), max(bzs)
        print(f"BOUNDS {label} beam blender x=[{bxmin:.2f},{bxmax:.2f}] y=[{bymin:.2f},{bymax:.2f}] z=[{bzmin:.2f},{bzmax:.2f}]")
        print(f"BOUNDS {label} beam unity x=[{-bxmax:.2f},{-bxmin:.2f}] y=[{bzmin:.2f},{bzmax:.2f}] z=[{-bymax:.2f},{-bymin:.2f}] size=({bxmax-bxmin:.2f},{bzmax-bzmin:.2f},{bymax-bymin:.2f})")
        if bxmax - bxmin > 3.0 or bymax - bymin > 3.0 or abs((bxmin + bxmax) * 0.5 - BEACON_X) > 0.6 or abs((bymin + bymax) * 0.5 - BEACON_Y) > 0.6:
            raise RuntimeError(f"{label} beam off-axis or too wide: x[{bxmin:.2f},{bxmax:.2f}] y[{bymin:.2f},{bymax:.2f}]")
        if bzmax > 40.05:
            raise RuntimeError(f"{label} beam top {bzmax:.2f} exceeds 40")
        if bzmin < 19.8:
            raise RuntimeError(f"{label} beam should start near lamp top, found z {bzmin:.2f}")
    print(f"STATS {label} tris={tris} verts={len(root.data.vertices)} mats={len(mats)}")
    if xmin < -env["x"] - 0.05 or xmax > env["x"] + 0.05:
        raise RuntimeError(f"{label} X bounds [{xmin:.2f},{xmax:.2f}] outside +-{env['x']}")
    if ymin < -env["y"] - 0.05 or ymax > env["y"] + 0.05:
        raise RuntimeError(f"{label} Y bounds [{ymin:.2f},{ymax:.2f}] outside +-{env['y']}")
    if zmin < env["zmin"] - 0.05 or zmax > env["zmax"] + 0.05:
        raise RuntimeError(f"{label} Z bounds [{zmin:.2f},{zmax:.2f}] outside [{env['zmin']},{env['zmax']}]")
    return tris, tris > 90000


def finish_target(objs, label, model_name, models_dir, src_dir):
    root = join(objs, model_name)
    if root is None:
        raise RuntimeError("No geometry for " + label)
    root.data.name = model_name + "_Mesh"
    # Protect the beacon assembly + beam column from LOD decimation so the beam/lamp stay crisp in LOD1/LOD2.
    vg = root.vertex_groups.new(name=BEAM_KEEP_GROUP)
    keep = [v.index for v in root.data.vertices
            if v.co.z > 18.6 and (v.co.x - BEACON_X) ** 2 + (v.co.y - BEACON_Y) ** 2 < 7.5]
    if keep:
        vg.add(keep, 1.0, 'REPLACE')
    tris, over = check_bounds(root, label)
    if over:
        raise RuntimeError(f"{label}: LOD0 tris {tris} exceeds target LOD0 budget 90000")
    path = os.path.join(models_dir, "Targets", model_name + ".fbx")
    export_fbx([root], path, os.path.join(src_dir, model_name + ".blend"))
    print("EXPORTED", path)
    return root


def finish_debris(objs, label, model_name, models_dir, src_dir):
    root = join(objs, model_name)
    if root is None:
        raise RuntimeError("No geometry for " + label)
    root.data.name = model_name + "_Mesh"
    tris, _ = check_bounds(root, label)
    path = os.path.join(models_dir, "Targets", model_name + ".fbx")
    export_fbx([root], path, os.path.join(src_dir, model_name + ".blend"))
    print("EXPORTED", path)
    return root


def debris_slab(objs, name, center, size, mat, rot=(0, 0, 0), edge_mat=None, bevel=0.10, rebar_mat=None, seed=1):
    """Broken slab/chunk with optional exposed edge material and protruding rebar rods."""
    c = Vector(center)
    slab = box(name, tuple(c), size, mat, bevel, rot=rot)
    if edge_mat is not None:
        slab.data.materials.append(edge_mat)
        # assign side faces to secondary material for a torn layered look
        for poly in slab.data.polygons:
            if abs(poly.normal.z) < 0.55:
                poly.material_index = 1
    objs.append(slab)
    if rebar_mat is not None:
        import random
        rnd = random.Random(seed)
        for k in range(2):
            ox = rnd.uniform(-size[0] * 0.3, size[0] * 0.3)
            oz = rnd.uniform(-size[2] * 0.15, size[2] * 0.15)
            p1 = c + Vector((ox, size[1] * 0.42, oz))
            p2 = c + Vector((ox + rnd.uniform(-0.4, 0.4), size[1] * 0.42 + rnd.uniform(0.7, 1.6), oz + rnd.uniform(-0.3, 0.3)))
            rod(objs, name + " rebar", p1, p2, 0.05, rebar_mat, verts=6)
