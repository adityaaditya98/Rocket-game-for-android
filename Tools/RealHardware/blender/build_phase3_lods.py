"""Phase 3 LOD generator for Arctic / Volcanic / Megapolis world models (Blender 4.5 LTS headless).

Reads docs/real-hardware/phase3/model-registry-<stage>.json and each model's source .blend, decimates to the
per-entry manifest budgets (hero 12k/3k, mid 5k, repeat 2k) and exports *_LOD1.fbx / *_LOD2.fbx plus stats.
Run: blender --background --python Tools/RealHardware/blender/build_phase3_lods.py -- --stage arctic|volcanic|megapolis|all
"""
import bpy
import json
import os
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
PHASE3 = os.path.join(ROOT, "docs", "real-hardware", "phase3")
TITLES = {"arctic": "Arctic", "volcanic": "Volcanic", "megapolis": "Megapolis"}


def tri_count(mesh):
    return sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)


def decimate_to(root, target_max, base_ratio):
    tris = tri_count(root.data)
    if tris <= 40:
        return 1.0
    # Always author genuinely lighter lower LODs (even when LOD0 is already under budget) while staying under
    # the manifest per-LOD triangle ceiling.
    ratio = min(base_ratio, 0.86 * target_max / max(1, tris))
    ratio = max(0.15, ratio)
    bpy.context.view_layer.objects.active = root
    root.select_set(True)
    mod = root.modifiers.new("LODDecimate", "DECIMATE")
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    tris2 = tri_count(root.data)
    if tris2 > target_max:
        ratio2 = max(0.02, 0.90 * target_max / max(1, tris2))
        mod = root.modifiers.new("LODDecimate2", "DECIMATE")
        mod.decimate_type = 'COLLAPSE'
        mod.ratio = ratio2
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return ratio


def build_stage(stage_key):
    reg_path = os.path.join(PHASE3, f"model-registry-{stage_key}.json")
    if not os.path.exists(reg_path):
        raise RuntimeError("Missing registry: " + reg_path)
    with open(reg_path, encoding="utf-8") as f:
        registry = json.load(f)
    title = TITLES[stage_key]
    lod_dir = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title, "Models", "LODs")
    os.makedirs(lod_dir, exist_ok=True)
    result = {}
    for spec in registry:
        model = spec["name"]
        budget = spec["budget"]
        blend = spec["blend"]
        if not os.path.exists(blend):
            raise RuntimeError("Missing source blend: " + blend)
        levels = []
        for level in range(1, spec["lods"]):
            bpy.ops.wm.open_mainfile(filepath=blend)
            mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
            if not mesh_objs:
                raise RuntimeError("No mesh in " + blend)
            root = next((o for o in mesh_objs if o.name == model), max(mesh_objs, key=lambda o: len(o.data.polygons)))
            target_max = budget[f"lod{level}_tris"]
            base_ratio = 0.58 if level == 1 else 0.30
            tris0 = sum(tri_count(o.data) for o in mesh_objs)
            ratio = decimate_to(root, target_max, base_ratio)
            for o in mesh_objs:
                o.select_set(False)
            for o in list(bpy.data.objects):
                if o.type == 'EMPTY' and o is not root:
                    bpy.data.objects.remove(o, do_unlink=True)
            root.name = f"{model}_LOD{level}"
            root.data.name = f"{model}_LOD{level}_Mesh"
            tris = sum(tri_count(o.data) for o in mesh_objs)
            verts = sum(len(o.data.vertices) for o in mesh_objs)
            mats = sorted({m.name for o in mesh_objs for m in o.data.materials if m is not None})
            out_path = os.path.join(lod_dir, f"{model}_LOD{level}.fbx")
            bpy.ops.object.select_all(action='DESELECT')
            for o in mesh_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = root
            bpy.ops.export_scene.fbx(
                filepath=out_path, use_selection=True, object_types={'MESH', 'EMPTY'},
                apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_anim=False,
                use_mesh_modifiers=True, mesh_smooth_type='FACE', path_mode='AUTO', embed_textures=False)
            print(f"LOD {stage_key} {model} L{level}: tris={tris} (base {tris0}, budget {target_max}) ratio={ratio:.3f} mats={len(mats)}")
            if tris > target_max:
                raise RuntimeError(f"{model} LOD{level} tris {tris} exceeds budget {target_max}")
            levels.append({"level": level, "path": os.path.relpath(out_path, ROOT).replace("\\", "/"),
                           "triangles": tris, "vertices": verts, "materials": mats,
                           "budget": target_max, "ratio": round(ratio, 4), "shadows": level <= budget["shadow_lod_max"]})
        result[model] = {"lod0Blend": blend, "category": spec["category"], "budget": budget, "lods": levels}
    stats_path = os.path.join(PHASE3, f"lod-mesh-stats-{stage_key}.json")
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("WROTE", stats_path, len(result))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--stage" in args:
        stage = args[args.index("--stage") + 1]
        names = list(TITLES.keys()) if stage == "all" else stage.split(",")
    else:
        names = list(TITLES.keys())
    for name in names:
        build_stage(name)
