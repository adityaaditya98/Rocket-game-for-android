"""Phase 4 authored Bonus Cash Core variants (Arctic Harbor / Volcanic Canyon / Megapolis Atoll).

Original Blender-authored collectible cores following the approved Desert Cash Core family language
(machined core body, glowing chamber, gold/dark caps, 6 ribs/clamps/emitters, 12-segment orbit ring,
3 pairs of antenna fins/tips) with stage-specific palettes, details and silhouettes. Blender Z is up and
the orbit ring lies in the XY plane; the Unity wrapper applies the standard -90 X non-rocket conversion.
Run through build_phase4_cash_cores.py (headless Blender 4.5 LTS).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from hardware_lib import reset_scene, material, cylinder, box, rod_between, join, export_fbx, TAU  # noqa: E402

ROOT = r"D:\Android development\rocket-game-for-android"
SRC_BASE = r"D:\RocketHardware\source"
STAGES = {
    "arctic": {"title": "Arctic", "entry": "pickup.cash_core.arctic_harbor"},
    "volcanic": {"title": "Volcanic", "entry": "pickup.cash_core.volcanic_canyon"},
    "megapolis": {"title": "Megapolis", "entry": "pickup.cash_core.megapolis_atoll"},
}


def make_materials():
    """Three material slots per prefab: Core_Dark, Core_Gold, Core_Emit (stage-local URP materials in Unity)."""
    return {
        "Core_Dark": material("Core_Dark", (0.20, 0.24, 0.28), metallic=0.85, roughness=0.34),
        "Core_Gold": material("Core_Gold", (0.78, 0.62, 0.34), metallic=0.90, roughness=0.28),
        "Core_Emit": material("Core_Emit", (0.15, 0.45, 0.60), metallic=0.0, roughness=0.35,
                              emission=(0.30, 0.82, 1.0), emission_strength=4.0),
    }


def _polar(radius, angle, z=0.0):
    return (math.cos(angle) * radius, math.sin(angle) * radius, z)


def _ring_segments(objs, mat, radius, count, seg_len, radial, height, bevel, z=0.0, phase=0.0):
    for k in range(count):
        a0 = TAU * k / count + phase
        mid = a0 + TAU / count / 2
        objs.append(box("Core orbit ring segment", _polar(radius, mid, z), (seg_len, radial, height), mat, bevel, rot=(0, 0, mid)))


def build_arctic():
    """Frosted gunmetal core, ice-blue/cyan glow, pale ivory-gold clamps and ice-crystal fins."""
    reset_scene()
    M = make_materials()
    objs = []
    # Glowing chamber column (axis Z) exposed between the armor ribs and end drums.
    objs.append(cylinder("Core chamber", (0, 0, 0), 0.62, 2.30, M["Core_Emit"], verts=12))
    # Dark end drums + frost trim bands + stepped caps.
    for sign in (-1, 1):
        objs.append(cylinder("Core end drum", (0, 0, sign * 0.90), 0.84, 0.34, M["Core_Dark"], verts=12))
        for z in (0.78, 1.09):
            objs.append(cylinder("Core frost band", (0, 0, sign * z), 0.88, 0.085, M["Core_Gold"], verts=12))
        objs.append(cylinder("Core cap", (0, 0, sign * 1.22), 0.76, 0.20, M["Core_Gold"], verts=12))
        objs.append(cylinder("Core cap hub", (0, 0, sign * 1.32), 0.36, 0.22, M["Core_Dark"], verts=10))
        objs.append(cylinder("Core cap emitter", (0, 0, sign * 1.42), 0.21, 0.10, M["Core_Emit"], verts=10))
    # 6 armor ribs, 6 pairs of pale ivory-gold clamps and 6 emitters.
    for k in range(6):
        a = TAU * k / 6
        objs.append(box("Core rib", _polar(0.94, a), (0.20, 0.30, 1.44), M["Core_Dark"], 0.045, rot=(0, 0, a)))
        objs.append(box("Core gold clamp", _polar(1.16, a, 0.50), (0.34, 0.20, 0.60), M["Core_Gold"], 0.04, rot=(0, 0, a)))
        objs.append(box("Core clamp upper", _polar(1.16, a, -0.50), (0.34, 0.20, 0.60), M["Core_Gold"], 0.04, rot=(0, 0, a)))
        objs.append(box("Core emitter", _polar(1.27, a, 0.0), (0.18, 0.12, 0.30), M["Core_Emit"], 0.025, rot=(0, 0, a)))
    # 3 pairs of ice-crystal fins (faceted four-sided spurs) + glowing base gems.
    for k in range(3):
        a = TAU * k / 3 + math.radians(30)
        for sign in (-1, 1):
            p0 = _polar(1.18, a, sign * 0.94)
            p1 = _polar(1.76, a + 0.10, sign * 1.16)
            objs.append(rod_between("Core ice fin", p0, p1, 0.105, M["Core_Gold"], verts=4, radius2=0.022))
            p2 = _polar(1.22, a - 0.16, sign * 0.92)
            p3 = _polar(1.58, a - 0.22, sign * 1.12)
            objs.append(rod_between("Core ice fin small", p2, p3, 0.07, M["Core_Gold"], verts=4, radius2=0.018))
            objs.append(cylinder("Core fin gem", _polar(1.26, a, sign * 0.98), 0.055, 0.18, M["Core_Emit"], verts=6))
    # 12-segment orbit ring with pale ivory-gold joint nodes and cyan inlays.
    ring_r = 1.60
    seglen = 2 * math.pi * ring_r / 12 * 0.80
    _ring_segments(objs, M["Core_Dark"], ring_r, 12, seglen, 0.16, 0.24, 0.03)
    for k in range(12):
        a = TAU * k / 12
        objs.append(box("Core orbit node", _polar(ring_r, a, 0.0), (0.24, 0.22, 0.30), M["Core_Gold"], 0.03, rot=(0, 0, a)))
        mid = a + TAU / 24
        objs.append(box("Core orbit inlay", _polar(1.69, mid, 0.0), (seglen * 0.62, 0.05, 0.10), M["Core_Emit"], 0.012, rot=(0, 0, mid)))
    # 3 pairs of antenna fins/tips with glowing cyan tips.
    for k in range(3):
        a = TAU * k / 3 + 0.52
        for sign in (-1, 1):
            start = _polar(1.14, a, sign * 1.00)
            end = _polar(1.60, a, sign * 1.66)
            objs.append(rod_between("Core antenna", start, end, 0.055, M["Core_Gold"], verts=6, radius2=0.024))
            objs.append(cylinder("Core antenna tip", _polar(1.60, a, sign * 1.68), 0.072, 0.22, M["Core_Emit"], verts=8))
    return objs


def build_volcanic():
    """Charcoal/basalt core with copper/gold clamps, ember-orange glow, vent slats and heat fins."""
    reset_scene()
    M = make_materials()
    objs = []
    objs.append(cylinder("Core chamber", (0, 0, 0), 0.60, 2.30, M["Core_Emit"], verts=12))
    # 6 vertical dark vent slats over the glowing chamber (ember reads between them).
    for k in range(6):
        a = TAU * k / 6 + TAU / 12
        objs.append(box("Core vent slat", _polar(0.74, a, 0.0), (0.12, 0.26, 1.72), M["Core_Dark"], 0.03, rot=(0, 0, a)))
    # Octagonal basalt end drums, copper trim rings, stepped copper caps + ember cap cores.
    for sign in (-1, 1):
        objs.append(cylinder("Core end drum", (0, 0, sign * 0.88), 0.86, 0.38, M["Core_Dark"], verts=8))
        for z in (0.69, 1.08):
            objs.append(cylinder("Core copper band", (0, 0, sign * z), 0.90, 0.085, M["Core_Gold"], verts=8))
        objs.append(cylinder("Core cap", (0, 0, sign * 1.20), 0.80, 0.20, M["Core_Gold"], verts=8))
        objs.append(cylinder("Core cap hub", (0, 0, sign * 1.30), 0.44, 0.18, M["Core_Dark"], verts=8))
        objs.append(cylinder("Core cap emitter", (0, 0, sign * 1.39), 0.23, 0.10, M["Core_Emit"], verts=8))
    # 6 heavy basalt armor collar plates + copper ribs/clamps/ember emitters.
    for k in range(6):
        a = TAU * k / 6
        objs.append(box("Core armor collar", _polar(1.02, a, 0.0), (0.30, 0.44, 0.50), M["Core_Dark"], 0.06, rot=(0, 0, a)))
        objs.append(box("Core rib", _polar(0.98, a + TAU / 12, 0.0), (0.18, 0.24, 1.50), M["Core_Dark"], 0.04, rot=(0, 0, a + TAU / 12)))
        objs.append(box("Core gold clamp", _polar(1.18, a + TAU / 12, 0.52), (0.34, 0.18, 0.48), M["Core_Gold"], 0.04, rot=(0, 0, a + TAU / 12)))
        objs.append(box("Core clamp upper", _polar(1.18, a + TAU / 12, -0.52), (0.34, 0.18, 0.48), M["Core_Gold"], 0.04, rot=(0, 0, a + TAU / 12)))
        objs.append(box("Core emitter", _polar(1.25, a, 0.0), (0.20, 0.14, 0.32), M["Core_Emit"], 0.025, rot=(0, 0, a)))
        objs.append(box("Core vent glow", _polar(0.82, a + TAU / 12, 0.34), (0.10, 0.12, 0.22), M["Core_Emit"], 0.015, rot=(0, 0, a + TAU / 12)))
        objs.append(box("Core vent glow lower", _polar(0.82, a + TAU / 12, -0.34), (0.10, 0.12, 0.22), M["Core_Emit"], 0.015, rot=(0, 0, a + TAU / 12)))
    # 3 pairs of heat-discolored copper blade fins with ember tip gems.
    for k in range(3):
        a = TAU * k / 3 + math.radians(20)
        for sign in (-1, 1):
            objs.append(box("Core blade fin", _polar(1.36, a, sign * 1.02), (0.62, 0.10, 0.34), M["Core_Gold"], 0.025, rot=(0, 0, a)))
            objs.append(box("Core blade fin tip", _polar(1.68, a, sign * 1.14), (0.18, 0.08, 0.22), M["Core_Gold"], 0.02, rot=(0, 0, a)))
            objs.append(cylinder("Core fin ember", _polar(1.40, a, sign * 1.02 + 0.0), 0.06, 0.14, M["Core_Emit"], verts=6, rot=(0, math.pi / 2, a)))
    # 12-segment orbit ring with copper joint blocks and ember inlay strips.
    ring_r = 1.58
    seglen = 2 * math.pi * ring_r / 12 * 0.80
    _ring_segments(objs, M["Core_Dark"], ring_r, 12, seglen, 0.18, 0.26, 0.03)
    for k in range(12):
        a = TAU * k / 12
        objs.append(box("Core orbit node", _polar(ring_r, a, 0.0), (0.26, 0.24, 0.32), M["Core_Gold"], 0.03, rot=(0, 0, a)))
        mid = a + TAU / 24
        objs.append(box("Core orbit ember", _polar(1.69, mid, 0.0), (seglen * 0.60, 0.05, 0.10), M["Core_Emit"], 0.012, rot=(0, 0, mid)))
    # 3 pairs of antenna fins/tips with amber ember tips.
    for k in range(3):
        a = TAU * k / 3 + 0.52
        for sign in (-1, 1):
            start = _polar(1.12, a, sign * 1.00)
            end = _polar(1.56, a, sign * 1.64)
            objs.append(rod_between("Core antenna", start, end, 0.06, M["Core_Gold"], verts=6, radius2=0.03))
            objs.append(cylinder("Core antenna tip", _polar(1.56, a, sign * 1.66), 0.082, 0.24, M["Core_Emit"], verts=8))
    return objs


def build_megapolis():
    """Graphite/teal chromed core, warm gold ring/antenna details and ion-cyan utility glow."""
    reset_scene()
    M = make_materials()
    objs = []
    objs.append(cylinder("Core chamber", (0, 0, 0), 0.60, 2.32, M["Core_Emit"], verts=16))
    # Sleek tapered end drums, gold separator rings and stacked caps.
    for sign in (-1, 1):
        objs.append(cylinder("Core end drum", (0, 0, sign * 0.94), 0.86, 0.30, M["Core_Dark"], verts=16))
        for z in (0.78, 1.09):
            objs.append(cylinder("Core gold ring", (0, 0, sign * z), 0.88, 0.085, M["Core_Gold"], verts=16))
        objs.append(cylinder("Core cap", (0, 0, sign * 1.22), 0.78, 0.20, M["Core_Gold"], verts=16))
        objs.append(cylinder("Core cap step", (0, 0, sign * 1.33), 0.52, 0.12, M["Core_Dark"], verts=12))
        objs.append(cylinder("Core cap emitter", (0, 0, sign * 1.41), 0.25, 0.10, M["Core_Emit"], verts=10))
    # 6 slim graphite ribs, 6 pairs of warm gold clamps and 6 utility emitter nodes.
    for k in range(6):
        a = TAU * k / 6
        objs.append(box("Core rib", _polar(0.95, a, 0.0), (0.14, 0.22, 1.56), M["Core_Dark"], 0.035, rot=(0, 0, a)))
        objs.append(box("Core gold clamp", _polar(1.17, a + TAU / 12, 0.44), (0.30, 0.18, 0.54), M["Core_Gold"], 0.035, rot=(0, 0, a + TAU / 12)))
        objs.append(box("Core clamp upper", _polar(1.17, a + TAU / 12, -0.44), (0.30, 0.18, 0.54), M["Core_Gold"], 0.035, rot=(0, 0, a + TAU / 12)))
        objs.append(box("Core emitter", _polar(1.25, a, 0.0), (0.16, 0.12, 0.28), M["Core_Emit"], 0.02, rot=(0, 0, a)))
        objs.append(box("Core utility strip", _polar(0.80, a, 0.66), (0.08, 0.10, 0.18), M["Core_Emit"], 0.012, rot=(0, 0, a)))
        objs.append(box("Core utility strip lower", _polar(0.80, a, -0.66), (0.08, 0.10, 0.18), M["Core_Emit"], 0.012, rot=(0, 0, a)))
    # 3 pairs of sleek graphite strake fins with gold tips.
    for k in range(3):
        a = TAU * k / 3 + math.radians(15)
        for sign in (-1, 1):
            objs.append(box("Core strake fin", _polar(1.42, a, sign * 1.00), (0.56, 0.08, 0.30), M["Core_Dark"], 0.02, rot=(0, 0, a)))
            objs.append(box("Core fin gold tip", _polar(1.69, a, sign * 1.10), (0.16, 0.07, 0.20), M["Core_Gold"], 0.02, rot=(0, 0, a)))
    # Sleek segmented double orbit ring: gold outer segments, graphite inner rail, cyan utility nodes.
    ring_r = 1.62
    seglen = 2 * math.pi * ring_r / 12 * 0.80
    _ring_segments(objs, M["Core_Gold"], ring_r, 12, seglen, 0.15, 0.22, 0.03)
    _ring_segments(objs, M["Core_Dark"], 1.42, 12, 2 * math.pi * 1.42 / 12 * 0.72, 0.10, 0.14, 0.02)
    for k in range(12):
        a = TAU * k / 12
        objs.append(box("Core orbit utility node", _polar(ring_r, a, 0.0), (0.16, 0.21, 0.28), M["Core_Emit"], 0.02, rot=(0, 0, a)))
    # 3 pairs of gold antenna fins/tips with cyan tips.
    for k in range(3):
        a = TAU * k / 3 + 0.52
        for sign in (-1, 1):
            start = _polar(1.12, a, sign * 1.02)
            end = _polar(1.56, a, sign * 1.66)
            objs.append(rod_between("Core antenna", start, end, 0.05, M["Core_Gold"], verts=6, radius2=0.022))
            objs.append(cylinder("Core antenna tip", _polar(1.56, a, sign * 1.70), 0.068, 0.22, M["Core_Emit"], verts=8))
    return objs


BUILDERS = {"arctic": build_arctic, "volcanic": build_volcanic, "megapolis": build_megapolis}


def build_stage(stage_key):
    cfg = STAGES[stage_key]
    title = cfg["title"]
    models = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title, "Models")
    src_dir = os.path.join(SRC_BASE, title)
    os.makedirs(os.path.join(models, "Props"), exist_ok=True)
    os.makedirs(src_dir, exist_ok=True)
    objs = BUILDERS[stage_key]()
    root = join(objs, "BonusCashCore")
    root.data.name = "BonusCashCore_Mesh"
    path = os.path.join(models, "Props", "CashCore.fbx")
    export_fbx([root], path, os.path.join(src_dir, "CashCore.blend"))
    tris = sum(max(0, len(p.vertices) - 2) for p in root.data.polygons)
    mats = sorted({m.name for m in root.data.materials if m is not None})
    print(f"EXPORTED {stage_key} {path} tris={tris} verts={len(root.data.vertices)} mats={mats} blend={os.path.join(src_dir, 'CashCore.blend')}")
    if len(mats) > 3:
        raise RuntimeError(f"{stage_key}: material slots {len(mats)} exceed pickup budget 3")
    if tris > 8000:
        raise RuntimeError(f"{stage_key}: LOD0 tris {tris} exceed pickup budget 8000")
    return path
