"""Collects authored mesh statistics from source .blend files into docs/real-hardware/phase0.5/blender-mesh-stats.json."""
import bpy
import json
import os
import glob

SRC = r"D:\RocketHardware\source\Desert"
OUT = r"D:\Android development\rocket-game-for-android\docs\real-hardware\phase0.5\blender-mesh-stats.json"

result = {}
for path in sorted(glob.glob(os.path.join(SRC, "*.blend"))):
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
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2)
print("WROTE", OUT, len(result))
