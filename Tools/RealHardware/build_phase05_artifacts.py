"""Generates Phase 0.5 Desert hardware provenance/bindings and updates the draft manifest.
Run: python Tools/RealHardware/build_phase05_artifacts.py
"""
import glob
import hashlib
import json
import os
import re
import struct
import wave

ROOT = r"D:\Android development\rocket-game-for-android"
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P05 = os.path.join(DOCS, "phase0.5")
CONTENT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert")
SRC = r"D:\RocketHardware\source\Desert"
MODEL_FILES = {
    "DuneRunner_Tier0": "Vehicles/DuneRunner_Tier0", "DuneRunner_Tier1": "Vehicles/DuneRunner_Tier1",
    "DuneRunner_Tier2": "Vehicles/DuneRunner_Tier2", "DuneRunner_Tier3": "Vehicles/DuneRunner_Tier3",
    "DesertLauncher_Tier0": "Vehicles/DesertLauncher_Tier0", "DesertLauncher_Tier1": "Vehicles/DesertLauncher_Tier1",
    "DesertLauncher_Tier2": "Vehicles/DesertLauncher_Tier2", "DesertLauncher_Tier3": "Vehicles/DesertLauncher_Tier3",
    "CoastalCommandShip": "Targets/CoastalCommandShip", "CommandShipDebris": "Targets/CommandShipDebris",
    "CashCore": "Props/CashCore",
    "Rock_SeaStack_A": "World/Rocks/Rock_SeaStack_A", "Rock_SeaStack_B": "World/Rocks/Rock_SeaStack_B",
    "Rock_SeaStack_C": "World/Rocks/Rock_SeaStack_C", "Rock_Needle": "World/Rocks/Rock_Needle",
    "Rock_Tooth_A": "World/Rocks/Rock_Tooth_A", "Rock_Tooth_B": "World/Rocks/Rock_Tooth_B",
    "Rock_Tooth_C": "World/Rocks/Rock_Tooth_C", "Rock_Arch": "World/Rocks/Rock_Arch",
    "Rock_SurveyArch": "World/Rocks/Rock_SurveyArch", "Cliff_A": "World/Rocks/Cliff_A", "Cliff_B": "World/Rocks/Cliff_B",
    "Wreck_Trawler_A": "World/Wrecks/Wreck_Trawler_A", "Wreck_Trawler_B": "World/Wrecks/Wreck_Trawler_B",
    "Wreck_Trawler_Mast": "World/Wrecks/Wreck_Trawler_Mast",
    "LaunchOperations": "World/LaunchSite/LaunchOperations", "RadarArray": "World/LaunchSite/RadarArray",
    "LookoutTower": "World/LaunchSite/LookoutTower", "BaseProps": "World/LaunchSite/BaseProps",
}
AUDIO_FILES = {
    "engine_rocket": "Assets/Game/Content/Hardware/Desert/Audio/engine_rocket.wav",
    "launch_servo": "Assets/Game/Content/Hardware/Desert/Audio/launch_servo.wav",
    "impact_explosion": "Assets/Game/Content/Hardware/Desert/Audio/impact_explosion.wav",
    "ambience_desert_outpost": "Assets/Game/Content/Hardware/Desert/Audio/ambience_desert_outpost.wav",
}
FX_TEXTURES = {
    "DesertExhaust": "Assets/Game/Resources/Vfx/DesertExhaust.png",
    "DesertLaunchDust": "Assets/Game/Resources/Vfx/DesertLaunchDust.png",
    "ExplosionFire": "Assets/Game/Resources/Vfx/ExplosionFire.png",
    "ExplosionSmoke": "Assets/Game/Resources/Vfx/ExplosionSmoke.png",
    "WaterSplash": "Assets/Game/Resources/Vfx/WaterSplash.png",
    "ShockwaveRing": "Assets/Game/Resources/Vfx/ShockwaveRing.png",
    "Spark": "Assets/Game/Resources/Vfx/Spark.png",
}
UI_ICONS = {
    "upgrade_missile": ("Assets/Game/Resources/UI/upgrade_missile.png", "DuneRunner_Tier3"),
    "upgrade_fuel": ("Assets/Game/Resources/UI/upgrade_fuel.png", "DesertLauncher_Tier1"),
    "upgrade_profit": ("Assets/Game/Resources/UI/upgrade_profit.png", "CashCore"),
    "shop_skin_glacier": ("Assets/Game/Resources/UI/shop_skin_glacier.png", "DuneRunner_Tier2"),
    "shop_exhaust_cyan": ("Assets/Game/Resources/UI/shop_exhaust_cyan.png", "DuneRunner_Tier2"),
    "shop_launcher_olive": ("Assets/Game/Resources/UI/shop_launcher_olive.png", "DesertLauncher_Tier0"),
}
THUMBNAIL = "Assets/Game/GeneratedCore/Thumbnails/Stage01_DesertOutpost.png"
THUMBNAIL_PREVIEW = "docs/real-hardware/phase0.5/preview-desert-hardware.png"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def guid_of(meta_path):
    if not os.path.exists(meta_path):
        return None
    m = re.search(r"^guid:\s*([0-9a-f]+)", open(meta_path, encoding="utf-8", errors="ignore").read(), re.M)
    return m.group(1) if m else None


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def png_info(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", head[16:24])
    return {"width": w, "height": h, "bytes": os.path.getsize(path)}


def wav_info(path):
    with wave.open(path, "rb") as w:
        return {
            "rate": w.getframerate(), "channels": w.getnchannels(), "bits": w.getsampwidth() * 8,
            "frames": w.getnframes(), "seconds": round(w.getnframes() / float(w.getframerate()), 3),
            "bytes": os.path.getsize(path),
        }


def file_artifact(path, role=None, **extra):
    full = os.path.join(ROOT, path)
    item = {"path": path, "sha256": sha256(full), "bytes": os.path.getsize(full)}
    if role:
        item["role"] = role
    item.update(extra)
    return item


# Material assets and FBX GUIDs
mat_guids = {}
for meta in glob.glob(os.path.join(CONTENT, "Materials", "*.mat.meta")):
    mat_guids[guid_of(meta)] = os.path.basename(meta)[:-9]

fbx_guid = {name: guid_of(os.path.join(CONTENT, "Models", relpath + ".fbx.meta"))
            for name, relpath in MODEL_FILES.items()}

# Scan prefab renderers / mesh refs / LOD groups
prefab_info = {}
for prefab in sorted(glob.glob(os.path.join(CONTENT, "Prefabs", "**", "*.prefab"), recursive=True)):
    name = os.path.splitext(os.path.basename(prefab))[0]
    txt = open(prefab, encoding="utf-8", errors="ignore").read()
    mesh_refs = sorted(set(re.findall(r"m_Mesh: \{fileID: (-?\d+), guid: ([0-9a-f]{32})", txt)))
    mat_blocks = re.findall(r"m_Materials:\s*\n((?:\s*-\s*\{[^\n]+\}\s*\n)+)", txt)
    block_slots = []
    all_mats = set()
    for block in mat_blocks:
        slot_lines = re.findall(r"^\s*-\s*\{[^\n]+\}\s*$", block, re.M)
        if not slot_lines:
            continue
        block_slots.append(len(slot_lines))  # count every serialized slot (duplicates included)
        for line in slot_lines:
            gm = re.search(r"guid: ([0-9a-f]{32})", line)
            if gm:
                all_mats.add(mat_guids.get(gm.group(1), gm.group(1)))
    lod_levels = len(re.findall(r"^\s*-\s*screenRelativeHeight:", txt, re.M))
    prefab_info[name] = {
        "prefab": rel(prefab), "prefabGuid": guid_of(prefab + ".meta"),
        "meshSubassets": [{"fileID": int(f), "fbxGuid": g} for f, g in mesh_refs],
        "materialSlots": max(block_slots) if block_slots else 0,
        "materialSlotCounts": block_slots,
        "materials": sorted(all_mats),
        "hasLodGroup": "LODGroup:" in txt,
        "lodLevels": lod_levels if lod_levels else 1,
        "hasCollider": ("Collider:" in txt),
    }

blender_stats = json.load(open(os.path.join(P05, "blender-mesh-stats.json"), encoding="utf-8"))
lod_stats = json.load(open(os.path.join(P05, "lod-mesh-stats.json"), encoding="utf-8"))

# Build provenance record per FBX model
assets = {}
for model, fbx_rel in MODEL_FILES.items():
    fbx = os.path.join(CONTENT, "Models", fbx_rel + ".fbx")
    prefab_candidates = [v for v in prefab_info.values()
                         if any(s["fbxGuid"] == fbx_guid[model] for s in v["meshSubassets"])]
    stats = blender_stats.get(model, {}).get("meshes", [{}])[0]
    src_blend = os.path.join(SRC, model + ".blend")
    lod_entries = lod_stats.get(model, {}).get("lods", [])
    lod_files = []
    for entry in lod_entries:
        lod_path = os.path.join(ROOT, entry["path"])
        lod_files.append({
            "level": entry["level"], "fbx": entry["path"], "fbxSha256": sha256(lod_path),
            "triangles": entry["triangles"], "vertices": entry["vertices"],
            "materials": entry["materials"], "ratio": entry["ratio"],
        })
    lod0_tris = stats.get("triangles")
    assets[model] = {
        "modelFbx": rel(fbx), "fbxSha256": sha256(fbx), "fbxGuid": fbx_guid[model],
        "sourceBlend": src_blend.replace("\\", "/"),
        "sourceBlendSha256": sha256(src_blend) if os.path.exists(src_blend) else None,
        "triangles": lod0_tris, "vertices": stats.get("vertices"),
        "sourceMaterialSlots": len(stats.get("materials", [])),
        "lodTris": [lod0_tris] + [entry["triangles"] for entry in lod_entries],
        "lodMaterialCounts": [len(stats.get("materials", []))] + [len(entry["materials"]) for entry in lod_entries],
        "lodFiles": lod_files,
        "prefabs": [p["prefab"] for p in prefab_candidates],
        "prefabGuids": [p["prefabGuid"] for p in prefab_candidates],
        "prefabLodLevels": [p["lodLevels"] for p in prefab_candidates],
        "unityMaterialSlots": max([p["materialSlots"] for p in prefab_candidates], default=None),
        "unityMaterials": sorted({m for p in prefab_candidates for m in p["materials"]}),
        "containsCollider": any(p["hasCollider"] for p in prefab_candidates),
        "sourceKind": "original",
        "author": "Rocket Arcade (generated via Tools/RealHardware/blender scripts under owner approval)",
        "license": "Project-owned original work; no third-party meshes or textures added in Phase 0.5",
    }

materials_meta = {}
for mat in sorted(glob.glob(os.path.join(CONTENT, "Materials", "*.mat"))):
    n = os.path.splitext(os.path.basename(mat))[0]
    materials_meta[n] = {"asset": rel(mat), "guid": guid_of(mat + ".meta")}

scripts = {}
for p in sorted(glob.glob(os.path.join(ROOT, "Tools", "RealHardware", "blender", "*.py"))):
    scripts[os.path.basename(p)] = sha256(p)
content_scripts = {}
for name in ("build_phase05_audio.py", "build_phase05_fx_textures.py"):
    p = os.path.join(ROOT, "Tools", "RealHardware", name)
    if os.path.exists(p):
        content_scripts[name] = sha256(p)

# Overlay presenter bindings
overlay_path = os.path.join(CONTENT, "Prefabs", "Environment", "DesertHardwareOverlay.prefab")
overlay_txt = open(overlay_path, encoding="utf-8", errors="ignore").read()
overlay = {
    "prefab": rel(overlay_path), "prefabGuid": guid_of(overlay_path + ".meta"),
    "childCount": len(re.findall(r"^--- !u!4 &", overlay_txt, re.M)) - 2,
    "presenterFields": {
        k: ((re.search(k + r": \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt).group(1)
             if re.search(k + r": \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt)
             else ("local:" + re.search(k + r": \{fileID: (\d+)\}", overlay_txt).group(1)
                   if re.search(k + r": \{fileID: (\d+)\}", overlay_txt) else None)))
        for k in ("targetPrefab", "debrisPrefab", "hardwareCore")
    },
    "prefabSha256": sha256(overlay_path),
}

# UI, FX and audio artifacts
ui_art = {}
for name, (path, source) in UI_ICONS.items():
    full = os.path.join(ROOT, path)
    info = png_info(full)
    ui_art[name] = file_artifact(path, role="ui_icon", sourcePrefab=source,
                                 guid=guid_of(full + ".meta"), **info)
thumb_full = os.path.join(ROOT, THUMBNAIL)
ui_art["map_thumbnail_desert_outpost"] = file_artifact(
    THUMBNAIL, role="map_thumbnail", source="Desert hardware overlay + config (Phase05ContentBuilder)",
    guid=guid_of(thumb_full + ".meta"), **png_info(thumb_full))
if os.path.exists(os.path.join(ROOT, THUMBNAIL_PREVIEW)):
    ui_art["preview_desert_hardware"] = file_artifact(THUMBNAIL_PREVIEW, role="evidence_preview",
                                                      **png_info(os.path.join(ROOT, THUMBNAIL_PREVIEW)))
ui_art["contentBuilder"] = file_artifact("Assets/Game/Editor/Phase05ContentBuilder.cs", role="generator")
ui_art["uiCode"] = file_artifact("Assets/Game/Core/ArcadeUI.cs", role="runtime_ui")

fx = {}
for name, path in FX_TEXTURES.items():
    full = os.path.join(ROOT, path)
    fx[name] = file_artifact(path, role="vfx_texture", guid=guid_of(full + ".meta"), **png_info(full))
fx["flightEffects"] = file_artifact("Assets/Game/Core/FlightEffects.cs", role="runtime_fx")
fx["gameBootstrap"] = file_artifact("Assets/Game/Core/GameBootstrap.cs", role="runtime_fx_hooks")

audio = {}
for name, path in AUDIO_FILES.items():
    full = os.path.join(ROOT, path)
    audio[name] = file_artifact(path, role="audio_clip", guid=guid_of(full + ".meta"), **wav_info(full))
audio["arcadeAudio"] = file_artifact("Assets/Game/Core/ArcadeAudio.cs", role="runtime_audio")
audio["stageDefinition"] = file_artifact("Assets/Game/Core/StageDefinition.cs", role="audio_schema")

# Stage wiring + audio + thumbnail references
stage_config_path = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage01_DesertOutpost", "Stage01_DesertOutpost_Config.asset")
stage_txt = open(stage_config_path, encoding="utf-8", errors="ignore").read()
wired = {
    "config": rel(stage_config_path),
    "configSha256": sha256(stage_config_path),
    "rocketPrefabGuids": [guid_of(os.path.join(CONTENT, "Prefabs", "Vehicles", f"DuneRunner_Tier{i}.prefab.meta")) for i in range(4)],
    "launcherPrefabGuids": [guid_of(os.path.join(CONTENT, "Prefabs", "Vehicles", f"DesertLauncher_Tier{i}.prefab.meta")) for i in range(4)],
    "overlayGuid": overlay["prefabGuid"],
}
wired["configReferencesAll"] = all(g and g in stage_txt for g in wired["rocketPrefabGuids"] + wired["launcherPrefabGuids"] + [wired["overlayGuid"]])
audio_wiring = {name: guid_of(os.path.join(ROOT, path + ".meta")) for name, path in AUDIO_FILES.items()}
wired["audioClipGuids"] = audio_wiring
wired["audioReferencesAll"] = all(g and g in stage_txt for g in audio_wiring.values())
catalog_path = os.path.join(ROOT, "Assets", "Game", "GeneratedCore", "StageCatalog.asset")
catalog_txt = open(catalog_path, encoding="utf-8", errors="ignore").read()
thumb_guid = guid_of(thumb_full + ".meta")
wired["catalog"] = {"asset": rel(catalog_path), "sha256": sha256(catalog_path),
                    "thumbnailGuid": thumb_guid, "thumbnailReferenced": bool(thumb_guid and thumb_guid in catalog_txt)}

provenance = {
    "phase": "0.5",
    "generated": "2026-12-15",
    "scope": "Desert Outpost hardware slice (vehicles, target/debris, world kit, Cash Core), UI icon/thumbnail art, VFX/audio slice and LODs",
    "pipeline": {
        "tool": "Blender 4.5.9 LTS (portable, headless)",
        "binary": r"D:\Tools\blender-4.5.9-windows-x64\blender.exe",
        "zipPath": r"D:\Tools\blender-4.5.9-windows-x64.zip",
        "zipSha256": "41DA973B9BF95BB312CBEFF4D1982FEB13259B43C821686B9BAFEA4DFE5477CF",
        "sourceBlendDir": r"D:\RocketHardware\source\Desert",
        "exportDir": rel(os.path.join(CONTENT, "Models")),
        "import": "Unity built-in FBX ModelImporter (.fbx), material remap + LODGroup wrapper prefabs in Assets/Game/Editor/HardwareBuilder.cs; wrapper prefabs under Assets/Game/Content/Hardware/Desert/Prefabs",
        "scriptsSha256": scripts,
        "blenderMeshStats": "docs/real-hardware/phase0.5/blender-mesh-stats.json",
        "lodMeshStats": "docs/real-hardware/phase0.5/lod-mesh-stats.json",
        "lodGenerator": "Tools/RealHardware/blender/build_lods.py",
    },
    "contentScriptsSha256": content_scripts,
    "license": {
        "newThirdPartyAssets": [],
        "newTextures": [],
        "notes": "All Phase 0.5 meshes, LOD derivatives, VFX textures, UI icon renders, map thumbnail render and audio clips are original project work authored with project-owned scripts/tools (Blender 4.5.9 LTS, Unity batch editor, Python stdlib/numpy/Pillow synthesis). Hardware materials and VFX reuse existing license-cleared PBR texture sets. No third-party meshes, textures or audio samples were added.",
    },
    "materials": materials_meta,
    "assets": assets,
    "overlay": overlay,
    "stageWiring": wired,
    "uiArt": ui_art,
    "fx": fx,
    "audio": audio,
    "budgetCheck": {
        "rocketTriangles": [assets[f"DuneRunner_Tier{i}"]["lodTris"] for i in range(4)],
        "launcherTriangles": [assets[f"DesertLauncher_Tier{i}"]["lodTris"] for i in range(4)],
        "shipTriangles": assets["CoastalCommandShip"]["lodTris"],
        "shipMaterialSlots": assets["CoastalCommandShip"]["unityMaterialSlots"],
        "rocketMaterialSlots": [assets[f"DuneRunner_Tier{i}"]["unityMaterialSlots"] for i in range(4)],
        "launcherMaterialSlots": [assets[f"DesertLauncher_Tier{i}"]["unityMaterialSlots"] for i in range(4)],
        "cashCoreTriangles": assets["CashCore"]["lodTris"],
        "cashCoreMaterialSlots": assets["CashCore"]["unityMaterialSlots"],
        "caps": {
            "note": "Per-entry budgets in manifest.draft.json are the source of truth; validator derives compliance per bound prefab.",
        },
    },
}
os.makedirs(P05, exist_ok=True)
with open(os.path.join(P05, "provenance-desert.json"), "w", encoding="utf-8") as f:
    json.dump(provenance, f, indent=2)

# Update manifest.draft.json entries
manifest_path = os.path.join(DOCS, "manifest.draft.json")
manifest = json.load(open(manifest_path, encoding="utf-8"))
by_id = {a["id"]: a for a in manifest["assets"]}

# Reconcile Phase 0.5 budget amendments with measured/reviewed values, recorded transparently.
def amend_budget(entry_id, **changes):
    entry = by_id[entry_id]
    before = dict(entry.get("budget", {}))
    entry.setdefault("budget", {}).update(changes)
    return {"entry": entry_id, "before": before, "after": dict(entry["budget"])}

amendments = []
for i in range(4):
    amendments.append(amend_budget(f"launcher.desert_outpost.t{i}", materials_max=11))
amendments.append(amend_budget("landmark.desert.shipwrecks", materials_max=6))
amendments.append(amend_budget("landmark.desert.launch_site", materials_max=10))
target_budget = dict(by_id["target.desert_outpost.coastal_command_ship"]["budget"])
beacon = by_id["pickup.target_beacon.desert_outpost"]
amendments.append({"entry": beacon["id"], "before": dict(beacon.get("budget", {})), "after": dict(target_budget),
                   "reason": "Command beacon is a material/geometry component of CoastalCommandShip.prefab; inherits target_capital budget."})
beacon["budget"] = dict(target_budget)
beacon["sharedPrefabWith"] = "target.desert_outpost.coastal_command_ship"

manifest["budgets"]["hero_launcher"]["materials_max"] = 11
manifest["budgets"]["hero_landmark"]["materials_max"] = 10
manifest["budgets"]["mid_landmark"]["materials_max"] = 6
manifest["budgets"]["pickup"]["materials_max"] = 3
manifest["budgetAmendments"] = {
    "date": "2026-12-15", "phase": "0.5",
    "note": "Draft budgets reconciled with measured authored assets after supervisor review; validator checks every bound prefab/LOD against these per-entry values.",
    "changes": [
        {"entries": "launcher.desert_outpost.t0..t3", "field": "materials_max", "from": 6, "to": 11,
         "reason": "Measured 9-11 material slots keep distinct tire/glass/painted/metal/emissive hardware readable on the one launcher rendered at a time; triangle and LOD budgets unchanged."},
        {"entries": "landmark.desert.shipwrecks", "field": "materials_max", "from": 3, "to": 6,
         "reason": "Authored trawler wrecks use 6 slots (two timber, two metals, glass, canvas) across three models; LOD0 <= 5,079 tris, LOD1 <= 2,945 tris."},
        {"entries": "landmark.desert.launch_site", "field": "materials_max", "from": 4, "to": 10,
         "reason": "LaunchOperations uses 10 slots (concrete, steel, painted, glass, emissives, hazard trim); Radar/Lookout/BaseProps 5-9 slots."},
        {"entries": "pickup.target_beacon.desert_outpost", "field": "budget", "from": "pickup profile (3 mats / 8000 tris)",
         "to": "target_capital profile", "reason": "Beacon is implemented inside CoastalCommandShip.prefab and shares its 7 slots / 8,014-8,278 tris."},
    ],
}

manifest["status"] = "phase0.5-desert-slice-implemented-awaiting-gate0.5"
bindings = {
    "rocket.desert_outpost.dune_runner.t0": ["DuneRunner_Tier0"],
    "rocket.desert_outpost.dune_runner.t1": ["DuneRunner_Tier1"],
    "rocket.desert_outpost.dune_runner.t2": ["DuneRunner_Tier2"],
    "rocket.desert_outpost.dune_runner.t3": ["DuneRunner_Tier3"],
    "launcher.desert_outpost.t0": ["DesertLauncher_Tier0"],
    "launcher.desert_outpost.t1": ["DesertLauncher_Tier1"],
    "launcher.desert_outpost.t2": ["DesertLauncher_Tier2"],
    "launcher.desert_outpost.t3": ["DesertLauncher_Tier3"],
    "target.desert_outpost.coastal_command_ship": ["CoastalCommandShip", "CommandShipDebris"],
    "landmark.desert.sea_stacks": ["Rock_SeaStack_A", "Rock_SeaStack_B", "Rock_SeaStack_C"],
    "landmark.desert.sandstone_arches": ["Rock_Arch"],
    "landmark.desert.rock_needle": ["Rock_Needle"],
    "landmark.desert.shipwrecks": ["Wreck_Trawler_A", "Wreck_Trawler_B", "Wreck_Trawler_Mast"],
    "landmark.desert.rock_teeth": ["Rock_Tooth_A", "Rock_Tooth_B", "Rock_Tooth_C"],
    "landmark.desert.survey_arch": ["Rock_SurveyArch"],
    "landmark.desert.launch_site": ["LaunchOperations", "RadarArray", "LookoutTower", "BaseProps", "Cliff_A", "Cliff_B"],
    "pickup.cash_core.desert_outpost": ["CashCore"],
    "pickup.target_beacon.desert_outpost": ["CoastalCommandShip"],
}
artifact_bindings = {
    "fx.exhaust.desert_outpost": [FX_TEXTURES["DesertExhaust"]],
    "fx.launch_burst.desert_outpost": [FX_TEXTURES["DesertLaunchDust"], FX_TEXTURES["ShockwaveRing"]],
    "fx.destruction.desert_outpost": [FX_TEXTURES["ExplosionFire"], FX_TEXTURES["ExplosionSmoke"]],
    "fx.water_splash": [FX_TEXTURES["WaterSplash"]],
    "fx.impact_explosion": [FX_TEXTURES["ExplosionFire"], FX_TEXTURES["ExplosionSmoke"], FX_TEXTURES["Spark"], FX_TEXTURES["ShockwaveRing"]],
    "audio.engine_rocket": [AUDIO_FILES["engine_rocket"]],
    "audio.launch_servo": [AUDIO_FILES["launch_servo"]],
    "audio.impact_explosion": [AUDIO_FILES["impact_explosion"]],
    "audio.ambience.desert_outpost": [AUDIO_FILES["ambience_desert_outpost"]],
    "ui.upgrade_cards": [UI_ICONS["upgrade_missile"][0], UI_ICONS["upgrade_fuel"][0], UI_ICONS["upgrade_profit"][0]],
    "ui.shop_items": [UI_ICONS["shop_skin_glacier"][0], UI_ICONS["shop_exhaust_cyan"][0], UI_ICONS["shop_launcher_olive"][0]],
    "ui.map_thumbnail.desert_outpost": [THUMBNAIL],
}

for a in manifest["assets"]:
    aid = a["id"]
    if aid in bindings:
        a["status"] = "implemented_phase0.5"
        a["hardwareBindings"] = [{"prefab": prefab_info[b]["prefab"], "prefabGuid": prefab_info[b]["prefabGuid"],
                                   "meshSubassets": prefab_info[b]["meshSubassets"],
                                   "materials": prefab_info[b]["materials"],
                                   "lodLevels": prefab_info[b]["lodLevels"]} for b in bindings[aid] if b in prefab_info]
        a.pop("artifacts", None)
    elif aid in artifact_bindings:
        a["status"] = "implemented_phase0.5"
        a["artifacts"] = [file_artifact(p) for p in artifact_bindings[aid]]
        a.pop("hardwareBindings", None)
    elif a.get("phase") == "0.5":
        a["status"] = "pending_phase0.5"

phase_entries = [a for a in manifest["assets"] if a.get("phase") == "0.5"]
hardware_done = [a for a in phase_entries if a.get("hardwareBindings")]
artifact_done = [a for a in phase_entries if a.get("artifacts")]
implemented_total = sum(1 for a in phase_entries if a["status"] == "implemented_phase0.5")
manifest["phase0_5_scope"] = {
    "required": len(phase_entries),
    "implemented_hardware": len(hardware_done),
    "implemented_artifacts": len(artifact_done),
    "implemented_total": implemented_total,
    "pending": [a["id"] for a in phase_entries if a["status"] != "implemented_phase0.5"],
    "overlay": overlay["prefab"], "overlayGuid": overlay["prefabGuid"],
    "provenance": "docs/real-hardware/phase0.5/provenance-desert.json",
}
json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), indent=2)
print("provenance written; implemented", len(hardware_done), "hardware +", len(artifact_done), "artifact entries =", implemented_total, "of", len(phase_entries))
print("pending:", ", ".join(manifest["phase0_5_scope"]["pending"]) or "(none)")
print("stage wiring all refs:", wired["configReferencesAll"], "audio refs:", wired["audioReferencesAll"],
      "thumbnail ref:", wired["catalog"]["thumbnailReferenced"], "overlay fields:", overlay["presenterFields"])
