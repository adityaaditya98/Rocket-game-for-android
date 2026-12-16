"""Phase 2 LOD generator for capital targets + debris (Blender 4.5 LTS headless).

Mirrors the Phase 0.5/1 build_lods.py decimation approach (kept separate so existing hashed scripts stay
unchanged and Desert/Phase 1 provenance remains valid).
Run: blender --background --python Tools/RealHardware/blender/build_phase2_lods.py -- --stage arctic|volcanic|megapolis|all
Outputs:
  Assets/Game/Content/Hardware/<Stage>/Models/LODs/<model>_LOD1.fbx, _LOD2.fbx
  docs/real-hardware/phase2/lod-mesh-stats-<stage>.json
Budgets (manifest target_capital): LOD1 <= 30000 tris, LOD2 <= 8000 tris (targets + debris bound to target entry).
"""
import bpy
import glob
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
BUDGETS = {"LOD1": 30000, "LOD2": 8000}
MAX_SHADOW_LOD = 1  # LOD2 must not cast shadows (wrapper disables shadow casting on LOD2)


def tri_count(mesh):
    return sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)


def build_stage(stage_key):
    cfg = STAGES[stage_key]
    title = cfg["title"]
    src = os.path.join(SRC_BASE, title)
    lod_dir = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title, "Models", "LODs")
    os.makedirs(lod_dir, exist_ok=True)
    os.makedirs(DOCS, exist_ok=True)
    result = {}
    for model in cfg["models"]:
        blend = os.path.join(src, model + ".blend")
        if not os.path.exists(blend):
            raise RuntimeError("Missing Phase 2 source blend: " + blend)
        level_entries = []
        for level in (1, 2):
            bpy.ops.wm.open_mainfile(filepath=blend)
            mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
            if not mesh_objs:
                raise RuntimeError("No mesh in " + blend)
            root = next((o for o in mesh_objs if o.name == model), mesh_objs[0])
            base_tris = sum(tri_count(o.data) for o in mesh_objs)
            target_max = BUDGETS["LOD1"] if level == 1 else BUDGETS["LOD2"]
            base_ratio = 0.58 if level == 1 else 0.28
            # Protect the beacon lamp/beam vertices (vertex group "BeaconKeep") from decimation so the authored
            # beam column and lamp stay crisp/readable in LOD1/LOD2.
            vg = root.vertex_groups.get("BeaconKeep")
            protected_tris = 0
            if vg is not None:
                gi = vg.index
                keep_verts = {v.index for v in root.data.vertices if any(g.group == gi for g in v.groups)}
                protected_tris = sum(1 for p in root.data.polygons if all(vi in keep_verts for vi in p.vertices))
                # Compensate for protected faces in the budget calculation (92% of LOD budget target).
                ratio = (0.92 * target_max - protected_tris) / max(1, base_tris - protected_tris)
                ratio = max(0.01, min(base_ratio, ratio))
                print(f"  {model} LOD{level}: protected_tris={protected_tris} ratio={ratio:.4f}")
            else:
                ratio = min(base_ratio, 0.90 * target_max / max(1, base_tris))
            for o in mesh_objs:
                bpy.context.view_layer.objects.active = o
                o.select_set(True)
                mod = o.modifiers.new("LODDecimate", "DECIMATE")
                mod.decimate_type = 'COLLAPSE'
                mod.ratio = max(0.02, ratio)
                mod.use_collapse_triangulate = True
                if vg is not None and o is root:
                    mod.vertex_group = "BeaconKeep"
                    mod.invert_vertex_group = True
                bpy.ops.object.modifier_apply(modifier=mod.name)
                o.select_set(False)
            # remove any leftover empty anchors (targets have none)
            for o in list(bpy.data.objects):
                if o.type == 'EMPTY':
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
            level_entries.append({
                "level": level, "path": os.path.relpath(out_path, ROOT).replace("\\", "/"),
                "triangles": tris, "vertices": verts, "materials": mats, "ratio": round(ratio, 4),
                "shadows": level <= MAX_SHADOW_LOD,
            })
            print(f"LOD {stage_key} {model} L{level}: tris={tris} (budget {target_max}) ratio={ratio:.3f}")
            if tris > target_max:
                raise RuntimeError(f"{model} LOD{level} tris {tris} exceeds budget {target_max}")
        result[model] = {"lod0Blend": blend.replace("\\", "/"), "lods": level_entries}
    stats_path = os.path.join(DOCS, f"lod-mesh-stats-{stage_key}.json")
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("WROTE", stats_path, len(result))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--stage" in args:
        stage = args[args.index("--stage") + 1]
        names = list(STAGES.keys()) if stage == "all" else stage.split(",")
    else:
        names = list(STAGES.keys())
    for name in names:
        build_stage(name)
