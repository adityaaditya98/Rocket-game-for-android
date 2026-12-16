"""Collects authored mesh statistics from source .blend files.

Default (no args): Desert -> docs/real-hardware/phase0.5/blender-mesh-stats.json (Phase 0.5 behavior preserved).
Phase 1: blender --background --python Tools/RealHardware/blender/collect_stats.py -- --stage arctic|volcanic|megapolis|all
Writes docs/real-hardware/phase1/blender-mesh-stats-<stage>.json.
"""
import bpy
import json
import os
import glob
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
PHASE1_DOCS = os.path.join(ROOT, "docs", "real-hardware", "phase1")
P05_OUT = os.path.join(ROOT, "docs", "real-hardware", "phase0.5", "blender-mesh-stats.json")

STAGES = {
    "arctic": {"src": r"D:\RocketHardware\source\Arctic", "out": os.path.join(PHASE1_DOCS, "blender-mesh-stats-arctic.json")},
    "volcanic": {"src": r"D:\RocketHardware\source\Volcanic", "out": os.path.join(PHASE1_DOCS, "blender-mesh-stats-volcanic.json")},
    "megapolis": {"src": r"D:\RocketHardware\source\Megapolis", "out": os.path.join(PHASE1_DOCS, "blender-mesh-stats-megapolis.json")},
}


def collect(src, out):
    result = {}
    for path in sorted(glob.glob(os.path.join(src, "*.blend"))):
        bpy.ops.wm.open_mainfile(filepath=path)
        meshes = []
        for obj in bpy.data.objects:
            if obj.type != 'MESH':
                continue
            me = obj.data
            tris = sum(max(0, len(p.vertices) - 2) for p in me.polygons)
            mats = sorted({m.name for m in me.materials if m is not None})
            meshes.append({"object": obj.name, "triangles": tris, "vertices": len(me.vertices), "materials": mats})
        result[os.path.splitext(os.path.basename(path))[0]] = {"sourceBlend": os.path.basename(path), "meshes": meshes}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("WROTE", out, len(result))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--stage" in args:
        stage = args[args.index("--stage") + 1]
        names = list(STAGES.keys()) if stage == "all" else stage.split(",")
        for name in names:
            cfg = STAGES[name]
            collect(cfg["src"], cfg["out"])
    else:
        collect(r"D:\RocketHardware\source\Desert", P05_OUT)


if __name__ == "__main__":
    main()
