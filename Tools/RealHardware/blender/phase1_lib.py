"""Shared helpers for Phase 1 stage vehicle scripts (Arctic, Volcanic, Megapolis).
Built on top of hardware_lib.py (which stays backward compatible for Desert scripts).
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
PHASE1_DOCS = os.path.join(ROOT, "docs", "real-hardware", "phase1")


def stage_paths(stage_folder, src_folder=None):
    src_folder = src_folder or stage_folder
    models = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", stage_folder, "Models")
    src = os.path.join(SRC_BASE, src_folder)
    os.makedirs(src, exist_ok=True)
    os.makedirs(os.path.join(models, "Vehicles"), exist_ok=True)
    os.makedirs(os.path.join(models, "LODs"), exist_ok=True)
    return models, src


def interp_profile(rings):
    """rings: list of (y, cz, rx, rz) sorted by y ascending -> function(y) -> (cz, rx, rz)."""
    ys = [r[0] for r in rings]

    def fn(y):
        if y <= ys[0]:
            return rings[0][1], rings[0][2], rings[0][3]
        if y >= ys[-1]:
            return rings[-1][1], rings[-1][2], rings[-1][3]
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            if a[0] <= y <= b[0]:
                t = (y - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0.0
                return (a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t, a[3] + (b[3] - a[3]) * t)
        return rings[-1][1], rings[-1][2], rings[-1][3]

    return fn


def band(name, y, cz, rx, rz, width, mat, sides=12, grow=0.0, smooth=True):
    """Ring band around a Y-axis fuselage."""
    return loft_y(name, [(y - width * 0.5, 0.0, cz, rx + grow, rz + grow),
                         (y + width * 0.5, 0.0, cz, rx + grow, rz + grow)], mat, sides=sides, do_smooth=smooth, caps=False)


def bolt_ring(objs, name, y, cz, rx, rz, count, mat, size=(0.05, 0.05, 0.055), phase=0.0):
    for i in range(count):
        a = TAU * i / count + phase
        x = math.cos(a) * rx
        z = cz + math.sin(a) * rz
        objs.append(box(name, (x, y, z), size, mat, 0.008, rot=(0, -a, 0)))


def bolt_row(objs, name, p1, p2, count, mat, size=(0.035, 0.035, 0.035)):
    p1 = Vector(p1); p2 = Vector(p2)
    for i in range(count):
        t = i / max(1, count - 1)
        p = p1.lerp(p2, t)
        objs.append(box(name, tuple(p), size, mat, 0.006))


def louver_bank(objs, name, center, size, count, mat, axis='Y', tilt=0.0, slat_ratio=0.42):
    """Row of angled vent slats. center: (x,y,z), size: (along-count-axis extent, slat length, slat thickness)."""
    cx, cy, cz = center
    for i in range(count):
        t = (i / max(1, count - 1)) - 0.5 if count > 1 else 0.0
        if axis == 'Y':
            pos = (cx, cy + t * size[0], cz)
            objs.append(box(name, pos, (size[2], size[0] / count * slat_ratio, size[1]), mat, 0.004, rot=(tilt, 0, 0)))
        elif axis == 'Z':
            pos = (cx, cy, cz + t * size[0])
            objs.append(box(name, pos, (size[2], size[1], size[0] / count * slat_ratio), mat, 0.004, rot=(tilt, 0, 0)))
        else:
            pos = (cx + t * size[0], cy, cz)
            objs.append(box(name, pos, (size[0] / count * slat_ratio, size[1], size[2]), mat, 0.004, rot=(0, 0, tilt)))


def strip_stripe(objs, name, start, end, count, width, depth, mat_a, mat_b, normal=(0, 0, 1), slat_ratio=0.55):
    """Alternating hazard stripe blocks along a line (straight)."""
    s = Vector(start); e = Vector(end)
    d = (e - s) / count
    n = Vector(normal)
    for i in range(count):
        c = s + d * (i + 0.5)
        mat = mat_a if i % 2 == 0 else mat_b
        sz = Vector((abs(d.x) if abs(d.x) > 1e-4 else width, abs(d.y) if abs(d.y) > 1e-4 else width,
                     abs(d.z) if abs(d.z) > 1e-4 else width))
        # place thickness along normal
        if abs(n.z) > 0.5:
            size = (max(abs(d.x), width * 0.2) * slat_ratio, max(abs(d.y), depth), max(abs(d.z), depth))
            if abs(d.x) > abs(d.y) * 2:
                size = (abs(d.x) * slat_ratio, width, depth)
            elif abs(d.y) > abs(d.x) * 2:
                size = (width, abs(d.y) * slat_ratio, depth)
        elif abs(n.x) > 0.5:
            size = (depth, abs(d.y) * slat_ratio if abs(d.y) > 1e-4 else width, abs(d.z) if abs(d.z) > 1e-4 else width)
        else:
            size = (abs(d.x) * slat_ratio if abs(d.x) > 1e-4 else width, depth, abs(d.z) if abs(d.z) > 1e-4 else width)
        objs.append(box(name, tuple(c), size, mat, 0.004))


def beam_between(name, p1, p2, width, height, mat, bevel=0.0, roll=0.0):
    """Rectangular beam whose long (local Z) axis runs from p1 to p2."""
    p1 = Vector(p1); p2 = Vector(p2)
    d = p2 - p1
    length = d.length
    if length < 1e-5:
        return None
    obj = box(name, tuple((p1 + p2) * 0.5), (width, height, length), mat, bevel)
    q = d.to_track_quat('Z', 'Y')
    if roll:
        from mathutils import Quaternion
        q = q @ Quaternion((0, 0, 1), roll)
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = q
    return obj


def clump(objs, name, center, scale, mat, seed=1, subdiv=1, jitter=0.22):
    """Irregular ice/snow clump (low-poly 20-tri by default)."""
    objs.append(ico(name, center, scale, mat, seed=seed, subdiv=subdiv, jitter=jitter, do_smooth=False))


def rod_path(objs, name, pts, radius, mat, verts=8):
    for i in range(len(pts) - 1):
        objs.append(rod_between(name, pts[i], pts[i + 1], radius, mat, verts=verts))


def sag_cable(objs, name, p1, p2, sag, radius, mat, segments=6, verts=6):
    p1 = Vector(p1); p2 = Vector(p2)
    prev = p1
    for i in range(1, segments + 1):
        t = i / segments
        p = p1.lerp(p2, t)
        p.z -= sag * math.sin(math.pi * t)
        objs.append(rod_between(name, prev, p, radius, mat, verts=verts))
        prev = p


def mesh_bounds(obj):
    """World-space bounds of a mesh object (Blender coords)."""
    xs = [v.co.x for v in obj.data.vertices]
    ys = [v.co.y for v in obj.data.vertices]
    zs = [v.co.z for v in obj.data.vertices]
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def report_bounds_and_export(root, anchor, fbx_path, blend_path, label, expect_unity):
    """expect_unity: dict with length,width,height and tol. Unity bounds: X = [-max_x,-min_x], Y=[min_z,max_z], Z=[-max_y,-min_y]."""
    (xmin, xmax), (ymin, ymax), (zmin, zmax) = mesh_bounds(root)
    unity_w = xmax - xmin
    unity_h = zmax - zmin
    unity_l = ymax - ymin
    print(f"BOUNDS {label} blender x=[{xmin:.2f},{xmax:.2f}] y=[{ymin:.2f},{ymax:.2f}] z=[{zmin:.2f},{zmax:.2f}]")
    print(f"BOUNDS {label} unity x=[{-xmax:.2f},{-xmin:.2f}] y=[{zmin:.2f},{zmax:.2f}] z=[{-ymax:.2f},{-ymin:.2f}] size=({unity_w:.2f},{unity_h:.2f},{unity_l:.2f})")
    if expect_unity:
        tol = expect_unity.get("tol", 0.22)
        for key, actual in (("length", unity_l), ("width", unity_w), ("height", unity_h)):
            target = expect_unity.get(key)
            if target is not None and abs(actual - target) > tol:
                raise RuntimeError(f"{label} {key}={actual:.2f} outside {target:.2f}+-{tol:.2f}")
        if "tail" in expect_unity:
            tail = -ymax
            if abs(tail - expect_unity["tail"]) > expect_unity.get("tail_tol", 0.03):
                raise RuntimeError(f"{label} tail unity z={tail:.3f} != {expect_unity['tail']}")
        if "bottom" in expect_unity:
            bottom = zmin
            if abs(bottom - expect_unity["bottom"]) > expect_unity.get("bottom_tol", 0.03):
                raise RuntimeError(f"{label} bottom unity y={bottom:.3f} != {expect_unity['bottom']}")
        top = expect_unity.get("top_max")
        if top is not None and zmax > top + 0.02:
            raise RuntimeError(f"{label} top unity y={zmax:.3f} exceeds {top}")
    os.makedirs(os.path.dirname(fbx_path), exist_ok=True)
    export_fbx([root, anchor] if anchor is not None else [root], fbx_path, blend_path)
    print("EXPORTED", fbx_path)
