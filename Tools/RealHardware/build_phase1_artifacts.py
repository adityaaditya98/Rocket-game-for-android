"""Generates Phase 1 (Arctic Harbor / Volcanic Canyon / Megapolis Atoll vehicles + stage exhaust FX)
provenance ledgers and updates the draft manifest.

Run after HardwareBuilder.BuildPhase1Vehicles and build_phase1_fx_textures.py:
  python Tools/RealHardware/build_phase1_artifacts.py
Outputs:
  docs/real-hardware/phase1/provenance-arctic.json
  docs/real-hardware/phase1/provenance-volcanic.json
  docs/real-hardware/phase1/provenance-megapolis.json
  docs/real-hardware/manifest.draft.json (27 phase-1 entries -> implemented_phase1, phase1_scope summary)
"""
import glob
import hashlib
import json
import os
import re
import struct

ROOT = r"D:\Android development\rocket-game-for-android"
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P05 = os.path.join(DOCS, "phase0.5")
P1 = os.path.join(DOCS, "phase1")
GEN_DATE = "2026-12-16"

STAGES = {
    "arctic": {
        "title": "Arctic", "stageKey": "arctic_harbor", "stageId": 1,
        "rocketPrefix": "FrostPike_Tier", "launcherPrefix": "ArcticLauncher_Tier",
        "rocketEntry": "rocket.arctic_harbor.frost_pike.t", "launcherEntry": "launcher.arctic_harbor.t",
        "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
        "fxEntry": "fx.exhaust.arctic_harbor",
        "fxTextures": ["ArcticExhaust", "ArcticLaunchVapor"],
    },
    "volcanic": {
        "title": "Volcanic", "stageKey": "volcanic_canyon", "stageId": 2,
        "rocketPrefix": "CinderHauler_Tier", "launcherPrefix": "VolcanicLauncher_Tier",
        "rocketEntry": "rocket.volcanic_canyon.cinder_hauler.t", "launcherEntry": "launcher.volcanic_canyon.t",
        "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
        "fxEntry": "fx.exhaust.volcanic_canyon",
        "fxTextures": ["VolcanicExhaust"],
    },
    "megapolis": {
        "title": "Megapolis", "stageKey": "megapolis_atoll", "stageId": 3,
        "rocketPrefix": "SkylineDart_Tier", "launcherPrefix": "MegapolisLauncher_Tier",
        "rocketEntry": "rocket.megapolis_atoll.skyline_dart.t", "launcherEntry": "launcher.megapolis_atoll.t",
        "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
        "fxEntry": "fx.exhaust.megapolis_atoll",
        "fxTextures": ["MegapolisIonExhaust"],
    },
}

FX_TEXTURE_FILES = {
    "ArcticExhaust": "Assets/Game/Resources/Vfx/ArcticExhaust.png",
    "ArcticLaunchVapor": "Assets/Game/Resources/Vfx/ArcticLaunchVapor.png",
    "VolcanicExhaust": "Assets/Game/Resources/Vfx/VolcanicExhaust.png",
    "MegapolisIonExhaust": "Assets/Game/Resources/Vfx/MegapolisIonExhaust.png",
}

RUNTIME_FILES = [
    "Assets/Game/Core/FlightEffects.cs",
    "Assets/Game/Core/GameBootstrap.cs",
    "Assets/Game/Core/StageDefinition.cs",
    "Assets/Game/Editor/HardwareBuilder.cs",
    "Assets/Game/Editor/HardwareBuilder.Phase1.cs",
    "Assets/Game/Editor/Phase1PreviewCapture.cs",
]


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


def file_artifact(path, role=None, **extra):
    full = os.path.join(ROOT, path)
    item = {"path": path, "sha256": sha256(full), "bytes": os.path.getsize(full)}
    if role:
        item["role"] = role
    item.update(extra)
    return item


def scan_prefab(prefab_path, mat_guids):
    txt = open(prefab_path, encoding="utf-8", errors="ignore").read()
    mesh_refs = sorted(set(re.findall(r"m_Mesh: \{fileID: (-?\d+), guid: ([0-9a-f]{32})", txt)))
    mat_blocks = re.findall(r"m_Materials:\s*\n((?:\s*-\s*\{[^\n]+\}\s*\n)+)", txt)
    block_slots = []
    all_mats = set()
    for block in mat_blocks:
        slot_lines = re.findall(r"^\s*-\s*\{[^\n]+\}\s*$", block, re.M)
        if not slot_lines:
            continue
        block_slots.append(len(slot_lines))
        for line in slot_lines:
            gm = re.search(r"guid: ([0-9a-f]{32})", line)
            if gm:
                all_mats.add(mat_guids.get(gm.group(1), gm.group(1)))
    lod_levels = len(re.findall(r"^\s*-\s*screenRelativeHeight:", txt, re.M))
    anchors = len(re.findall(r"m_Name: Nozzle anchor\s*$", txt, re.M))
    return {
        "prefab": rel(prefab_path), "prefabGuid": guid_of(prefab_path + ".meta"),
        "prefabSha256": sha256(prefab_path),
        "meshSubassets": [{"fileID": int(f), "fbxGuid": g} for f, g in mesh_refs],
        "materialSlots": max(block_slots) if block_slots else 0,
        "materialSlotCounts": block_slots,
        "materials": sorted(all_mats),
        "hasLodGroup": "LODGroup:" in txt,
        "lodLevels": lod_levels if lod_levels else 1,
        "hasCollider": ("Collider:" in txt),
        "nozzleAnchorCount": anchors,
    }


def parse_config_fields(txt):
    fields = {}
    for key in ("Id", "Distance", "LaunchPitch", "TargetHeight"):
        m = re.search(r"^\s*%s:\s*([^\n]+)$" % key, txt, re.M)
        if m:
            fields[key] = m.group(1).strip()
    m = re.search(r"^\s*LaunchPosition:\s*\{([^}]*)\}", txt, re.M)
    if m:
        fields["LaunchPosition"] = m.group(1).strip()
    m = re.search(r"^\s*EnvironmentHardware:\s*(\{[^}]*\})?", txt, re.M)
    fields["environmentHardwareValue"] = (m.group(1) or "").strip() if m else ""
    fields["environmentHardwareNull"] = (not m) or ("fileID: 0" in (m.group(1) or ""))
    return fields


def main():
    manifest_path = os.path.join(DOCS, "manifest.draft.json")
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    by_id = {a["id"]: a for a in manifest["assets"]}

    unity_stats_path = os.path.join(P1, "unity-mesh-stats.json")
    unity_stats = {m["model"]: m for m in json.load(open(unity_stats_path, encoding="utf-8"))["models"]}
    unity_stats_sha = sha256(unity_stats_path)

    scripts = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "Tools", "RealHardware", "blender", "*.py"))):
        scripts[os.path.basename(p)] = sha256(p)
    content_scripts = {}
    for name in ("build_phase1_artifacts.py", "build_phase1_fx_textures.py", "run_validator_negative_tests.py"):
        p = os.path.join(ROOT, "Tools", "RealHardware", name)
        content_scripts[name] = sha256(p)
    runtime_hashes = {f: sha256(os.path.join(ROOT, f)) for f in RUNTIME_FILES}

    scope_stages = {}
    provenance_paths = []
    funnel = {a["id"]: a for a in manifest["assets"]}
    total_done = 0

    for key, cfg in STAGES.items():
        title = cfg["title"]
        content = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title)
        src = os.path.join(r"D:\RocketHardware\source", title)
        blender_stats = json.load(open(os.path.join(P1, f"blender-mesh-stats-{key}.json"), encoding="utf-8"))
        lod_stats = json.load(open(os.path.join(P1, f"lod-mesh-stats-{key}.json"), encoding="utf-8"))

        mat_guids = {}
        materials_meta = {}
        for mat in sorted(glob.glob(os.path.join(content, "Materials", "*.mat"))):
            n = os.path.splitext(os.path.basename(mat))[0]
            g = guid_of(mat + ".meta")
            mat_guids[g] = n
            materials_meta[n] = {"asset": rel(mat), "guid": g}

        models = []
        for t in range(4):
            models.append((cfg["rocketPrefix"] + str(t), "Vehicles/" + cfg["rocketPrefix"] + str(t)))
            models.append((cfg["launcherPrefix"] + str(t), "Vehicles/" + cfg["launcherPrefix"] + str(t)))

        assets = {}
        for model, fbx_rel in models:
            fbx = os.path.join(content, "Models", fbx_rel + ".fbx")
            fbx_guid = guid_of(fbx + ".meta")
            prefab_path = os.path.join(content, "Prefabs", "Vehicles", model + ".prefab")
            prefab_info = scan_prefab(prefab_path, mat_guids)
            stats = blender_stats.get(model, {}).get("meshes", [{}])[0]
            src_blend = os.path.join(src, model + ".blend")
            lod_entries = lod_stats.get(model, {}).get("lods", [])
            lod_files = []
            for entry in lod_entries:
                lod_path = os.path.join(ROOT, entry["path"])
                lod_files.append({
                    "level": entry["level"], "fbx": entry["path"], "fbxSha256": sha256(lod_path),
                    "fbxGuid": guid_of(lod_path + ".meta"),
                    "triangles": entry["triangles"], "vertices": entry["vertices"],
                    "materials": entry["materials"], "ratio": entry["ratio"],
                })
            u = unity_stats.get(model, {})
            lod0_tris = stats.get("triangles")
            assets[model] = {
                "modelFbx": rel(fbx), "fbxSha256": sha256(fbx), "fbxGuid": fbx_guid,
                "sourceBlend": src_blend.replace("\\", "/"),
                "sourceBlendSha256": sha256(src_blend) if os.path.exists(src_blend) else None,
                "triangles": lod0_tris, "vertices": stats.get("vertices"),
                "sourceMaterialSlots": len(stats.get("materials", [])),
                "lodTris": [lod0_tris] + [entry["triangles"] for entry in lod_entries],
                "lodMaterialCounts": [len(stats.get("materials", []))] + [len(entry["materials"]) for entry in lod_entries],
                "lodFiles": lod_files,
                "unityLodTris": [l["triangles"] for l in u.get("lods", [])],
                "unityLodMaterialSlots": [l["materialSlots"] for l in u.get("lods", [])],
                "unityBoundsSize": u.get("boundsSize"),
                "unityBoundsCenter": u.get("boundsCenter"),
                "nozzleAnchorLocalPosition": u.get("nozzleLocalPosition"),
                "nozzleAnchorLocalEuler": u.get("nozzleLocalEuler"),
                "prefabs": [prefab_info["prefab"]],
                "prefabGuids": [prefab_info["prefabGuid"]],
                "prefabLodLevels": [prefab_info["lodLevels"]],
                "unityMaterialSlots": prefab_info["materialSlots"],
                "unityMaterialSlotCounts": prefab_info["materialSlotCounts"],
                "unityMaterials": prefab_info["materials"],
                "containsCollider": prefab_info["hasCollider"],
                "prefabSha256": prefab_info["prefabSha256"],
                "sourceKind": "original",
                "author": "Rocket Arcade (generated via Tools/RealHardware/blender scripts under owner approval)",
                "license": "Project-owned original work; reuses existing license-cleared Resources/Surfaces PBR textures; no new third-party meshes or textures added in Phase 1",
            }

        # FX exhaust textures for this stage
        fx_artifacts = {}
        for tex in cfg["fxTextures"]:
            path = FX_TEXTURE_FILES[tex]
            full = os.path.join(ROOT, path)
            fx_artifacts[tex] = file_artifact(path, role="vfx_texture", guid=guid_of(full + ".meta"), **png_info(full))

        # stage config wiring (live read)
        config_path = os.path.join(ROOT, cfg["config"])
        config_txt = open(config_path, encoding="utf-8", errors="ignore").read()
        rocket_guids = [guid_of(os.path.join(content, "Prefabs", "Vehicles", cfg["rocketPrefix"] + str(t) + ".prefab.meta")) for t in range(4)]
        launcher_guids = [guid_of(os.path.join(content, "Prefabs", "Vehicles", cfg["launcherPrefix"] + str(t) + ".prefab.meta")) for t in range(4)]
        fields = parse_config_fields(config_txt)
        wired = {
            "config": cfg["config"], "configSha256": sha256(config_path),
            "rocketPrefabGuids": rocket_guids, "launcherPrefabGuids": launcher_guids,
            "configReferencesAll": all(g and g in config_txt for g in rocket_guids + launcher_guids),
            "configFields": fields,
            "environmentHardwarePhase1Legacy": fields["environmentHardwareNull"],
        }

        provenance = {
            "phase": "1", "stage": key, "stageKey": cfg["stageKey"], "stageTitle": title, "generated": GEN_DATE,
            "scope": f"{title} Phase 1 vehicles (4 rocket tiers + 4 launcher tiers, 3 LODs each) and stage exhaust FX artifacts",
            "pipeline": {
                "tool": "Blender 4.5.9 LTS (portable, headless)",
                "binary": r"D:\Tools\blender-4.5.9-windows-x64\blender.exe",
                "zipSha256": "41DA973B9BF95BB312CBEFF4D1982FEB13259B43C821686B9BAFEA4DFE5477CF",
                "sourceBlendDir": src.replace("\\", "/"),
                "exportDir": rel(os.path.join(content, "Models")),
                "import": "Unity built-in FBX ModelImporter (.fbx), stage material remap + LODGroup wrapper prefabs in Assets/Game/Editor/HardwareBuilder.Phase1.cs; wrapper prefabs under " + rel(os.path.join(content, "Prefabs", "Vehicles")),
                "scriptsSha256": scripts,
                "contentScriptsSha256": content_scripts,
                "runtimeSha256": runtime_hashes,
                "blenderMeshStats": f"docs/real-hardware/phase1/blender-mesh-stats-{key}.json",
                "blenderMeshStatsSha256": sha256(os.path.join(P1, f"blender-mesh-stats-{key}.json")),
                "lodMeshStats": f"docs/real-hardware/phase1/lod-mesh-stats-{key}.json",
                "lodMeshStatsSha256": sha256(os.path.join(P1, f"lod-mesh-stats-{key}.json")),
                "unityMeshStats": "docs/real-hardware/phase1/unity-mesh-stats.json",
                "unityMeshStatsSha256": unity_stats_sha,
                "lodGenerator": "Tools/RealHardware/blender/build_lods.py --stage " + key,
            },
            "license": {
                "newThirdPartyAssets": [],
                "newTextures": [],
                "notes": "All Phase 1 meshes, LOD derivatives and stage exhaust/vapor VFX textures are original project work authored with project-owned scripts/tools (Blender 4.5.9 LTS, Python numpy/Pillow synthesis). Materials reuse existing license-cleared Resources/Surfaces PBR sets and original procedural VFX textures. No third-party meshes, textures or audio were added.",
            },
            "materials": materials_meta,
            "assets": assets,
            "fx": fx_artifacts,
            "stageWiring": wired,
        }
        prov_rel = f"docs/real-hardware/phase1/provenance-{key}.json"
        with open(os.path.join(ROOT, prov_rel), "w", encoding="utf-8") as f:
            json.dump(provenance, f, indent=2)
        provenance_paths.append(prov_rel)

        # manifest bindings
        stage_done = 0
        for t in range(4):
            for entry_id, model in ((cfg["rocketEntry"] + str(t), cfg["rocketPrefix"] + str(t)),
                                    (cfg["launcherEntry"] + str(t), cfg["launcherPrefix"] + str(t))):
                entry = by_id.get(entry_id)
                if entry is None:
                    raise RuntimeError("Manifest entry missing: " + entry_id)
                a = assets[model]
                entry["status"] = "implemented_phase1"
                entry["hardwareBindings"] = [{
                    "prefab": a["prefabs"][0], "prefabGuid": a["prefabGuids"][0],
                    "meshSubassets": scan_prefab(os.path.join(content, "Prefabs", "Vehicles", model + ".prefab"), mat_guids)["meshSubassets"],
                    "materials": a["unityMaterials"], "lodLevels": a["prefabLodLevels"][0],
                }]
                entry.pop("artifacts", None)
                stage_done += 1
        fx_entry = by_id.get(cfg["fxEntry"])
        if fx_entry is None:
            raise RuntimeError("Manifest entry missing: " + cfg["fxEntry"])
        fx_entry["status"] = "implemented_phase1"
        fx_entry["artifacts"] = [file_artifact(FX_TEXTURE_FILES[tex], role="vfx_texture",
                                               guid=guid_of(os.path.join(ROOT, FX_TEXTURE_FILES[tex]) + ".meta"),
                                               **png_info(os.path.join(ROOT, FX_TEXTURE_FILES[tex])))
                                 for tex in cfg["fxTextures"]]
        fx_entry.pop("hardwareBindings", None)
        stage_done += 1
        total_done += stage_done
        scope_stages[cfg["stageKey"]] = {
            "required": 9, "implemented": stage_done, "rockets": 4, "launchers": 4, "fx_exhaust": 1,
            "provenance": prov_rel,
        }

    # Recompute phase 1 scope from the manifest itself.
    p1_entries = [a for a in manifest["assets"] if str(a.get("phase")) == "1"]
    impl_hw = sum(1 for a in p1_entries if a["status"] == "implemented_phase1" and a.get("hardwareBindings"))
    impl_art = sum(1 for a in p1_entries if a["status"] == "implemented_phase1" and a.get("artifacts"))
    impl_total = sum(1 for a in p1_entries if a["status"] == "implemented_phase1")
    pending = [a["id"] for a in p1_entries if a["status"] != "implemented_phase1"]
    implemented_all = [a for a in manifest["assets"] if a["status"].startswith("implemented_")]
    manifest["phase1_scope"] = {
        "required": len(p1_entries), "implemented_hardware": impl_hw, "implemented_artifacts": impl_art,
        "implemented_total": impl_total, "pending": pending, "stages": scope_stages,
        "provenance": provenance_paths,
        "unityMeshStats": "docs/real-hardware/phase1/unity-mesh-stats.json",
    }
    manifest["scopeSummary"] = {
        "total": len(manifest["assets"]),
        "implemented_total": len(implemented_all),
        "phase0_5_implemented": sum(1 for a in manifest["assets"] if a["status"] == "implemented_phase0.5"),
        "phase1_implemented": impl_total,
        "legacy_remaining": len(manifest["assets"]) - len(implemented_all),
        "note": "Phase 0.5 (Desert Outpost, 30 entries) + Phase 1 (Arctic/Volcanic/Megapolis vehicles + stage exhaust, 27 entries) implemented; remaining 37 entries are legacy_placeholder for Phases 2-4.",
    }
    manifest["status"] = "phase1-vehicles-exhaust-gate1-technical-approved-pending-human-signoff"
    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), indent=2)
    print(f"Phase 1 provenance written for {len(STAGES)} stages; implemented {impl_hw} hardware + {impl_art} artifact entries = {impl_total} of {len(p1_entries)}")
    print("pending:", ", ".join(pending) or "(none)")
    print("total implemented:", len(implemented_all), "legacy remaining:", len(manifest["assets"]) - len(implemented_all))


if __name__ == "__main__":
    main()
