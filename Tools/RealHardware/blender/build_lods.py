"""Generates LOD1/LOD2 FBX derivatives from the authored source .blend files (Blender 4.5 LTS headless).

Default (no args): Desert phase 0.5 list -> Assets/Game/Content/Hardware/Desert/Models/LODs/<model>_LOD<n>.fbx
                   and docs/real-hardware/phase0.5/lod-mesh-stats.json (Phase 0.5 behavior preserved).
Phase 1: blender --background --python Tools/RealHardware/blender/build_lods.py -- --stage arctic|volcanic|megapolis|all
         -> Assets/Game/Content/Hardware/<Stage>/Models/LODs/<model>_LOD<n>.fbx
         -> docs/real-hardware/phase1/lod-mesh-stats-<stage>.json
Budgets: rockets lod1<=15000, lod2<=5000; launchers lod1<=12000, lod2<=4000 (3 LODs each).
"""
import bpy
import glob
import json
import os
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
SRC = r"D:\RocketHardware\source\Desert"
LOD_DIR = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert", "Models", "LODs")
STATS = os.path.join(ROOT, "docs", "real-hardware", "phase0.5", "lod-mesh-stats.json")

# Required maximum triangle budgets per LOD from the Phase 0.5 manifest (lod1_tris / lod2_tris).
BUDGETS = {
    "DuneRunner_Tier0": ("DuneRunner_Tier0", 15000, 5000),
    "DuneRunner_Tier1": ("DuneRunner_Tier1", 15000, 5000),
    "DuneRunner_Tier2": ("DuneRunner_Tier2", 15000, 5000),
    "DuneRunner_Tier3": ("DuneRunner_Tier3", 15000, 5000),
    "DesertLauncher_Tier0": ("DesertLauncher_Tier0", 12000, 4000),
    "DesertLauncher_Tier1": ("DesertLauncher_Tier1", 12000, 4000),
    "DesertLauncher_Tier2": ("DesertLauncher_Tier2", 12000, 4000),
    "DesertLauncher_Tier3": ("DesertLauncher_Tier3", 12000, 4000),
    "CoastalCommandShip": ("CoastalCommandShip", 30000, 8000),
    "CommandShipDebris": ("CommandShipDebris", 30000, 8000),
    "Rock_SeaStack_A": ("Rock_SeaStack_A", 12000, 3000),
    "Rock_SeaStack_B": ("Rock_SeaStack_B", 12000, 3000),
    "Rock_SeaStack_C": ("Rock_SeaStack_C", 12000, 3000),
    "Rock_Arch": ("Rock_Arch", 12000, 3000),
    "Rock_Needle": ("Rock_SurveyArch", 5000, None),  # placeholder overwritten below
    "Rock_Tooth_A": ("Rock_SurveyArch", 5000, None),
    "Rock_Tooth_B": ("Rock_SurveyArch", 5000, None),
    "Rock_Tooth_C": ("Rock_SurveyArch", 5000, None),
    "Rock_SurveyArch": ("Rock_SurveyArch", 5000, None),
    "Wreck_Trawler_A": ("Wreck_Trawler_A", 5000, None),
    "Wreck_Trawler_B": ("Wreck_Trawler_B", 5000, None),
    "Wreck_Trawler_Mast": ("Wreck_Trawler_Mast", 5000, None),
    "CashCore": ("BonusCashCore", 1500, None),
    "LaunchOperations": ("LaunchOperations", 12000, 3000),
    "RadarArray": ("RadarArray", 12000, 3000),
    "LookoutTower": ("LookoutTower", 12000, 3000),
    "BaseProps": ("BaseProps", 12000, 3000),
    "Cliff_A": ("Cliff_A", 12000, 3000),
    "Cliff_B": ("Cliff_B", 12000, 3000),
}
# model name -> (blend mesh object name, operation)
MODELS = [
    ("DuneRunner_Tier0", "DuneRunner_Tier0", 3),
    ("DuneRunner_Tier1", "DuneRunner_Tier1", 3),
    ("DuneRunner_Tier2", "DuneRunner_Tier2", 3),
    ("DuneRunner_Tier3", "DuneRunner_Tier3", 3),
    ("DesertLauncher_Tier0", "DesertLauncher_Tier0", 3),
    ("DesertLauncher_Tier1", "DesertLauncher_Tier1", 3),
    ("DesertLauncher_Tier2", "DesertLauncher_Tier2", 3),
    ("DesertLauncher_Tier3", "DesertLauncher_Tier3", 3),
    ("CoastalCommandShip", "CoastalCommandShip", 3),
    ("CommandShipDebris", "CommandShipDebris", 3),
    ("Rock_SeaStack_A", "Rock_SeaStack_A", 3),
    ("Rock_SeaStack_B", "Rock_SeaStack_B", 3),
    ("Rock_SeaStack_C", "Rock_SeaStack_C", 3),
    ("Rock_Needle", "Rock_Needle", 2),
    ("Rock_Tooth_A", "Rock_Tooth_A", 2),
    ("Rock_Tooth_B", "Rock_Tooth_B", 2),
    ("Rock_Tooth_C", "Rock_Tooth_C", 2),
    ("Rock_Arch", "Rock_Arch", 3),
    ("Rock_SurveyArch", "Rock_SurveyArch", 2),
    ("Wreck_Trawler_A", "Wreck_Trawler_A", 2),
    ("Wreck_Trawler_B", "Wreck_Trawler_B", 2),
    ("Wreck_Trawler_Mast", "Wreck_Trawler_Mast", 2),
    ("CashCore", "BonusCashCore", 2),
    ("LaunchOperations", "LaunchOperations", 3),
    ("RadarArray", "RadarArray", 3),
    ("LookoutTower", "LookoutTower", 3),
    ("BaseProps", "BaseProps", 3),
    ("Cliff_A", "Cliff_A", 3),
    ("Cliff_B", "Cliff_B", 3),
]
REQUIRED_LODS = {
    "Rock_Needle": 2, "Rock_Tooth_A": 2, "Rock_Tooth_B": 2, "Rock_Tooth_C": 2, "Rock_SurveyArch": 2,
    "Wreck_Trawler_A": 2, "Wreck_Trawler_B": 2, "Wreck_Trawler_Mast": 2, "CashCore": 2,
}
BUDGET_BY_MODEL = {
    "Rock_Needle": (5000, None), "Rock_Tooth_A": (5000, None), "Rock_Tooth_B": (5000, None),
    "Rock_Tooth_C": (5000, None), "Rock_SurveyArch": (5000, None),
    "Wreck_Trawler_A": (5000, None), "Wreck_Trawler_B": (5000, None), "Wreck_Trawler_Mast": (5000, None),
    "CashCore": (1500, None),
}
for m in MODELS:
    if m[0] in BUDGETS and m[0] not in BUDGET_BY_MODEL:
        BUDGET_BY_MODEL[m[0]] = (BUDGETS[m[0]][1], BUDGETS[m[0]][2])

PHASE1_DOCS = os.path.join(ROOT, "docs", "real-hardware", "phase1")
STAGE_NAMES = {"arctic": "Arctic", "volcanic": "Volcanic", "megapolis": "Megapolis"}


def tri_count(mesh):
    return sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)


def build_stage(stage_key):
    stage_title = STAGE_NAMES[stage_key]
    src = os.path.join(r"D:\RocketHardware\source", stage_title)
    lod_dir = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", stage_title, "Models", "LODs")
    stats_path = os.path.join(PHASE1_DOCS, f"lod-mesh-stats-{stage_key}.json")
    os.makedirs(lod_dir, exist_ok=True)
    result = {}
    for blend in sorted(glob.glob(os.path.join(src, "*.blend"))):
        model = os.path.splitext(os.path.basename(blend))[0]
        is_launcher = "Launcher" in model
        budget1, budget2 = (12000, 4000) if is_launcher else (15000, 5000)
        level_entries = []
        for level in (1, 2):
            bpy.ops.wm.open_mainfile(filepath=blend)
            mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
            if not mesh_objs:
                raise RuntimeError("No mesh in " + blend)
            root = next((o for o in mesh_objs if o.name == model), mesh_objs[0])
            anchor = next((o for o in bpy.data.objects if o.name == "Nozzle anchor"), None)
            base_tris = sum(tri_count(o.data) for o in mesh_objs)
            target_max = budget1 if level == 1 else budget2
            base_ratio = 0.58 if level == 1 else 0.28
            ratio = min(base_ratio, 0.90 * target_max / max(1, base_tris))
            for o in mesh_objs:
                bpy.context.view_layer.objects.active = o
                o.select_set(True)
                mod = o.modifiers.new("LODDecimate", "DECIMATE")
                mod.decimate_type = 'COLLAPSE'
                mod.ratio = max(0.02, ratio)
                mod.use_collapse_triangulate = True
                bpy.ops.object.modifier_apply(modifier=mod.name)
                o.select_set(False)
            root.name = f"{model}_LOD{level}"
            root.data.name = f"{model}_LOD{level}_Mesh"
            tris = sum(tri_count(o.data) for o in mesh_objs)
            verts = sum(len(o.data.vertices) for o in mesh_objs)
            mats = sorted({m.name for o in mesh_objs for m in o.data.materials if m is not None})
            out_path = os.path.join(lod_dir, f"{model}_LOD{level}.fbx")
            bpy.ops.object.select_all(action='DESELECT')
            export_objs = [root]
            if anchor is not None:
                export_objs.append(anchor)
            for o in export_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = root
            bpy.ops.export_scene.fbx(
                filepath=out_path, use_selection=True, object_types={'MESH', 'EMPTY'},
                apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_anim=False,
                use_mesh_modifiers=True, mesh_smooth_type='FACE', path_mode='AUTO', embed_textures=False)
            level_entries.append({
                "level": level, "path": os.path.relpath(out_path, ROOT).replace("\\", "/"),
                "triangles": tris, "vertices": verts, "materials": mats, "ratio": round(ratio, 4),
            })
            print(f"LOD {stage_key} {model} L{level}: tris={tris} (budget {target_max}) ratio={ratio:.3f}")
            if tris > target_max:
                raise RuntimeError(f"{model} LOD{level} tris {tris} exceeds budget {target_max}")
        result[model] = {"lod0Blend": blend.replace("\\", "/"), "lods": level_entries}
    os.makedirs(os.path.dirname(stats_path), exist_ok=True)
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("WROTE", stats_path, len(result))


def main():
    os.makedirs(LOD_DIR, exist_ok=True)
    result = {}
    for model, obj_name, lods in MODELS:
        blend = os.path.join(SRC, model + ".blend")
        if not os.path.exists(blend):
            print("MISSING BLEND", blend)
            continue
        level_entries = []
        for level in range(1, lods):
            bpy.ops.wm.open_mainfile(filepath=blend)
            mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
            if not mesh_objs:
                raise RuntimeError("No mesh in " + blend)
            root = next((o for o in mesh_objs if o.name == obj_name), mesh_objs[0])
            anchor = next((o for o in bpy.data.objects if o.name == "Nozzle anchor"), None)
            base_tris = sum(tri_count(o.data) for o in mesh_objs)
            target_max = BUDGET_BY_MODEL[model][level - 1]
            base_ratio = 0.58 if level == 1 else 0.28
            ratio = base_ratio
            if target_max is not None:
                ratio = min(ratio, 0.90 * target_max / max(1, base_tris))
            for o in mesh_objs:
                bpy.context.view_layer.objects.active = o
                o.select_set(True)
                mod = o.modifiers.new("LODDecimate", "DECIMATE")
                mod.decimate_type = 'COLLAPSE'
                mod.ratio = max(0.03, ratio)
                mod.use_collapse_triangulate = True
                bpy.ops.object.modifier_apply(modifier=mod.name)
                o.select_set(False)
            root.name = f"{model}_LOD{level}"
            root.data.name = f"{model}_LOD{level}_Mesh"
            tris = sum(tri_count(o.data) for o in mesh_objs)
            verts = sum(len(o.data.vertices) for o in mesh_objs)
            mats = sorted({m.name for o in mesh_objs for m in o.data.materials if m is not None})
            out_path = os.path.join(LOD_DIR, f"{model}_LOD{level}.fbx")
            bpy.ops.object.select_all(action='DESELECT')
            export_objs = [root]
            if anchor is not None:
                export_objs.append(anchor)
            for o in export_objs:
                o.select_set(True)
            bpy.context.view_layer.objects.active = root
            bpy.ops.export_scene.fbx(
                filepath=out_path, use_selection=True, object_types={'MESH', 'EMPTY'},
                apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y', bake_anim=False,
                use_mesh_modifiers=True, mesh_smooth_type='FACE', path_mode='AUTO', embed_textures=False)
            level_entries.append({
                "level": level, "path": os.path.relpath(out_path, ROOT).replace("\\", "/"),
                "triangles": tris, "vertices": verts, "materials": mats, "ratio": round(ratio, 4),
            })
            print(f"LOD {model} L{level}: tris={tris} ratio={ratio:.3f}")
        result[model] = {"lod0Blend": blend.replace("\\", "/"), "lods": level_entries}
    os.makedirs(os.path.dirname(STATS), exist_ok=True)
    with open(STATS, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("WROTE", STATS, len(result))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--stage" in args:
        stage = args[args.index("--stage") + 1]
        names = list(STAGE_NAMES.keys()) if stage == "all" else stage.split(",")
        for name in names:
            build_stage(name)
    else:
        main()
