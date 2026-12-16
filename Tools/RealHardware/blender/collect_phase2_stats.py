"""Collects Phase 2 target/debris mesh statistics from source .blend files.

Run: blender --background --python Tools/RealHardware/blender/collect_phase2_stats.py -- --stage arctic|volcanic|megapolis|all
Writes docs/real-hardware/phase2/blender-mesh-stats-<stage>.json (target + debris models listed in STAGES).
"""
import bpy
import json
import os
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
SRC_BASE = r"D:\RocketHardware\source"
DOCS = os.path.join(ROOT, "docs", "real-hardware", "phase2")
STAGES = {
    "arctic": {"title": "Arctic", "models": ["IceboundFortress", "IceboundFortressDebris"]},
    "volcanic": {"title": "Volcanic", "models": ["MagmaStronghold", "MagmaStrongholdDebris"]},
    "megapolis": {"title": "Megapolis", "models": ["OffshoreCommandCitadel", "OffshoreCommandCitadelDebris"]},
}


def collect(stage_key):
    cfg = STAGES[stage_key]
    src = os.path.join(SRC_BASE, cfg["title"])
    out = os.path.join(DOCS, f"blender-mesh-stats-{stage_key}.json")
    result = {}
    for model in cfg["models"]:
        path = os.path.join(src, model + ".blend")
        if not os.path.exists(path):
            raise RuntimeError("Missing source blend: " + path)
        bpy.ops.wm.open_mainfile(filepath=path)
        meshes = []
        for obj in bpy.data.objects:
            if obj.type != 'MESH':
                continue
            me = obj.data
            tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
            mats = sorted({m.name for m in me.materials if m is not None})
            xs = [v.co.x for v in me.vertices]
            ys = [v.co.y for v in me.vertices]
            zs = [v.co.z for v in me.vertices]
            meshes.append({
                "object": obj.name, "triangles": tris, "vertices": len(me.vertices), "materials": mats,
                "blenderBounds": {"x": [min(xs), max(xs)], "y": [min(ys), max(ys)], "z": [min(zs), max(zs)]},
            })
        result[model] = {"sourceBlend": os.path.basename(path), "meshes": meshes}
    os.makedirs(DOCS, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("WROTE", out, len(result))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    stage = args[args.index("--stage") + 1] if "--stage" in args else "all"
    names = list(STAGES.keys()) if stage == "all" else stage.split(",")
    for name in names:
        collect(name)
