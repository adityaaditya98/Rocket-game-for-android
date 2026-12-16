"""Generates Phase 2 (Arctic Icebound Fortress / Volcanic Magma Stronghold / Megapolis Offshore Command
Citadel + integrated target beacons + authored destruction debris) provenance ledgers and updates the draft manifest.

Run after Blender target/debris authoring, build_phase2_lods.py, collect_phase2_stats.py and
HardwareBuilder.BuildPhase2Targets:
  python Tools/RealHardware/build_phase2_artifacts.py
Outputs:
  docs/real-hardware/phase2/provenance-arctic.json
  docs/real-hardware/phase2/provenance-volcanic.json
  docs/real-hardware/phase2/provenance-megapolis.json
  docs/real-hardware/manifest.draft.json (6 phase-2 entries -> implemented_phase2, phase2_scope, scopeSummary, budgetAmendments)
"""
import glob
import hashlib
import json
import os
import re

ROOT = r"D:\Android development\rocket-game-for-android"
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P2 = os.path.join(DOCS, "phase2")
GEN_DATE = "2026-12-16"

STAGES = {
    "arctic": {
        "title": "Arctic", "stageKey": "arctic_harbor", "stageId": 1,
        "targetModel": "IceboundFortress", "debrisModel": "IceboundFortressDebris",
        "targetEntry": "target.arctic_harbor.icebound_fortress", "beaconEntry": "pickup.target_beacon.arctic_harbor",
        "beaconMaterial": "Emit_Gold", "beaconColor": "gold", "beaconHex": "#FFC94D",
        "script": "build_arctic_targets.py",
        "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
    },
    "volcanic": {
        "title": "Volcanic", "stageKey": "volcanic_canyon", "stageId": 2,
        "targetModel": "MagmaStronghold", "debrisModel": "MagmaStrongholdDebris",
        "targetEntry": "target.volcanic_canyon.magma_stronghold", "beaconEntry": "pickup.target_beacon.volcanic_canyon",
        "beaconMaterial": "Emit_CyanWhite", "beaconColor": "cyan-white", "beaconHex": "#8FEAFF",
        "script": "build_volcanic_targets.py",
        "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
    },
    "megapolis": {
        "title": "Megapolis", "stageKey": "megapolis_atoll", "stageId": 3,
        "targetModel": "OffshoreCommandCitadel", "debrisModel": "OffshoreCommandCitadelDebris",
        "targetEntry": "target.megapolis_atoll.offshore_command_citadel", "beaconEntry": "pickup.target_beacon.megapolis_atoll",
        "beaconMaterial": "Emit_Gold", "beaconColor": "gold", "beaconHex": "#FFC94D",
        "script": "build_megapolis_targets.py",
        "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
    },
}

TARGET_MATERIALS = {
    "arctic": ["Arctic_Concrete", "Arctic_Armor", "Arctic_Steel", "Arctic_Ice", "Arctic_Glass",
               "Arctic_Emit_Warm", "Arctic_Emit_Cool", "Emit_Gold"],
    "volcanic": ["Volcanic_Basalt", "Volcanic_Concrete", "Volcanic_Armor", "Volcanic_Steel", "Volcanic_Copper",
                 "Volcanic_Glass", "Volcanic_Emit_Ember", "Emit_CyanWhite"],
    "megapolis": ["Megapolis_Concrete", "Megapolis_Armor", "Megapolis_DeckSteel", "Megapolis_DarkSteel",
                  "Megapolis_Glass", "Megapolis_Emit_Warm", "Megapolis_Emit_Cool", "Emit_Gold"],
}

PHASE2_BLENDER_SCRIPTS = ["phase2_target_lib.py", "build_phase2_lods.py", "collect_phase2_stats.py"]
CONTENT_SCRIPTS = ["build_phase2_artifacts.py", "validate_hardware.py"]
RUNTIME_FILES = [
    "Assets/Game/Core/StageHardwarePresenter.cs",
    "Assets/Game/Core/StageWorld.cs",
    "Assets/Game/Core/GameBootstrap.cs",
    "Assets/Game/Core/StageDefinition.cs",
    "Assets/Game/Editor/HardwareBuilder.Phase2.cs",
]
BLENDER_ZIP_SHA = "41DA973B9BF95BB312CBEFF4D1982FEB13259B43C821686B9BAFEA4DFE5477CF"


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


def read(path):
    return open(path, encoding="utf-8", errors="ignore").read()


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def shadow_lod_policy(txt):
    """Returns {lodLevel: castShadowsFlag} parsed from serialized MeshRenderer docs (Unity class 23)."""
    docs = re.split(r"^--- !u!", txt, flags=re.M)
    names = {}
    for d in docs:
        m = re.match(r"1 &(\d+)\s*\nGameObject:", d)
        if m:
            nm = re.search(r"m_Name: (.*)", d)
            names[m.group(1)] = nm.group(1).strip() if nm else ""
    result = {}
    for d in docs:
        m = re.match(r"23 &(\d+)\s*\nMeshRenderer:", d)
        if not m:
            continue
        go = re.search(r"m_GameObject: \{fileID: (\d+)\}", d)
        cast = re.search(r"m_CastShadows: (\d)", d)
        if not go or not cast:
            continue
        name = names.get(go.group(1), "")
        lm = re.match(r"Model_LOD(\d+)$", name)
        if lm:
            result[int(lm.group(1))] = int(cast.group(1))
    return result


def scan_prefab(prefab_path, mat_guids):
    txt = read(prefab_path)
    shadows = shadow_lod_policy(txt)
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
        "shadowLod2Off": (shadows.get(2) == 0 and shadows.get(0, 1) != 0 and shadows.get(1, 1) != 0),
        "shadowLodCastFlags": {str(k): v for k, v in sorted(shadows.items())},
        "meshCount": len(mesh_refs),
    }


def parse_material_emission(mat_path):
    """Reads the serialized _EmissionColor from the actual stage .mat asset (the value the renderer uses).
    Unity stores emission = emissionTint * intensity in RGB and the configured intensity in alpha."""
    txt = read(mat_path)
    m = re.search(r"-\s*_EmissionColor:\s*\{r:\s*([-0-9.eE]+),\s*g:\s*([-0-9.eE]+),\s*b:\s*([-0-9.eE]+),\s*a:\s*([-0-9.eE]+)", txt)
    if not m:
        raise RuntimeError(f"m_EmissionColor not found in {mat_path}")
    r, g, b, a = (float(m.group(i)) for i in range(1, 5))
    intensity = a if a > 0.001 else 1.0
    return {
        "emissionColorLinear": [round(r, 4), round(g, 4), round(b, 4)],
        "emissionTint": [round(r / intensity, 4), round(g / intensity, 4), round(b / intensity, 4)],
        "emissionIntensity": round(intensity, 4),
        "emissionMaxChannel": round(max(r, g, b), 4),
    }


def parse_config_fields(txt):
    fields = {}
    for key in ("Id", "Distance", "LaunchPitch", "TargetHeight", "LaunchPosition"):
        m = re.search(r"^\s*%s:\s*([^\n]+)$" % key, txt, re.M)
        if m:
            fields[key] = m.group(1).strip()
    m = re.search(r"^\s*EnvironmentHardware:\s*(\{[^}]*\})?", txt, re.M)
    val = (m.group(1) or "").strip() if m else ""
    fields["environmentHardwareValue"] = val
    gu = re.search(r"guid: ([0-9a-f]{32})", val)
    fields["environmentHardwareGuid"] = gu.group(1) if gu else None
    fields["environmentHardwareNull"] = (not m) or ("fileID: 0" in val)
    return fields


def main():
    manifest_path = os.path.join(DOCS, "manifest.draft.json")
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    by_id = {a["id"]: a for a in manifest["assets"]}
    target_capital_budget = dict(manifest["budgets"]["target_capital"])

    unity_stats_path = os.path.join(P2, "unity-mesh-stats.json")
    unity_stats_raw = json.load(open(unity_stats_path, encoding="utf-8"))
    unity_stats = {m["model"]: m for m in unity_stats_raw["models"]}
    unity_stats_sha = sha256(unity_stats_path)

    content_scripts = {}
    for name in CONTENT_SCRIPTS:
        p = os.path.join(ROOT, "Tools", "RealHardware", name)
        content_scripts[name] = sha256(p)
    runtime_hashes = {f: sha256(os.path.join(ROOT, f)) for f in RUNTIME_FILES}

    provenance_paths = []
    scope_stages = {}
    amendments = []
    total_done = 0

    for key, cfg in STAGES.items():
        title = cfg["title"]
        content = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title)
        src = os.path.join(r"D:\RocketHardware\source", title)
        blender_stats_path = os.path.join(P2, f"blender-mesh-stats-{key}.json")
        lod_stats_path = os.path.join(P2, f"lod-mesh-stats-{key}.json")
        blender_stats = json.load(open(blender_stats_path, encoding="utf-8"))
        lod_stats = json.load(open(lod_stats_path, encoding="utf-8"))

        mat_guids = {}
        materials_meta = {}
        for name in TARGET_MATERIALS[key]:
            mat = os.path.join(content, "Materials", name + ".mat")
            if not os.path.exists(mat):
                raise RuntimeError(f"Missing target material: {mat}")
            g = guid_of(mat + ".meta")
            mat_guids[g] = name
            materials_meta[name] = {"asset": rel(mat), "guid": g}

        scripts = {}
        for s in PHASE2_BLENDER_SCRIPTS + [cfg["script"]]:
            p = os.path.join(ROOT, "Tools", "RealHardware", "blender", s)
            scripts[s] = sha256(p)

        assets = {}
        for model in (cfg["targetModel"], cfg["debrisModel"]):
            fbx = os.path.join(content, "Models", "Targets", model + ".fbx")
            fbx_guid = guid_of(fbx + ".meta")
            prefab_path = os.path.join(content, "Prefabs", "Targets", model + ".prefab")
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
                    "shadows": entry.get("shadows", entry["level"] <= 1),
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
                "unityLodMaterials": [l["materials"] for l in u.get("lods", [])],
                "unityBoundsSize": u.get("boundsSize"),
                "unityBoundsCenter": u.get("boundsCenter"),
                "unityBoundsMin": u.get("boundsMin"),
                "unityBoundsMax": u.get("boundsMax"),
                "prefabs": [prefab_info["prefab"]],
                "prefabGuids": [prefab_info["prefabGuid"]],
                "prefabLodLevels": [prefab_info["lodLevels"]],
                "unityMaterialSlots": prefab_info["materialSlots"],
                "unityMaterialSlotCounts": prefab_info["materialSlotCounts"],
                "unityMaterials": prefab_info["materials"],
                "containsCollider": prefab_info["hasCollider"],
                "shadowLod2Off": prefab_info["shadowLod2Off"],
                "prefabSha256": prefab_info["prefabSha256"],
                "sourceKind": "original",
                "author": "Rocket Arcade (generated via Tools/RealHardware/blender/phase2_target_lib.py + " + cfg["script"] + " under owner approval)",
                "license": "Project-owned original work; reuses existing license-cleared Resources/Surfaces PBR textures; no new third-party meshes or textures added in Phase 2",
            }

        # overlay + presenter
        overlay_path = os.path.join(content, "Prefabs", "Environment", title + "HardwareOverlay.prefab")
        overlay_txt = read(overlay_path)
        target_prefab_rel = assets[cfg["targetModel"]]["prefabs"][0]
        debris_prefab_rel = assets[cfg["debrisModel"]]["prefabs"][0]
        target_guid = assets[cfg["targetModel"]]["prefabGuids"][0]
        debris_guid = assets[cfg["debrisModel"]]["prefabGuids"][0]
        overlay_guid = guid_of(overlay_path + ".meta")
        presenter = {}
        for field in ("targetPrefab", "debrisPrefab"):
            m = re.search(field + r": \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt)
            presenter[field] = m.group(1) if m else None
        presenter["scriptGuid"] = guid_of(os.path.join(ROOT, "Assets", "Game", "Core", "StageHardwarePresenter.cs.meta"))
        presenter_script_in_overlay = re.search(r"m_Script: \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt)
        overlay = {
            "prefab": rel(overlay_path), "prefabGuid": overlay_guid, "prefabSha256": sha256(overlay_path),
            "presenterFields": presenter,
            "presenterScriptGuidMatches": bool(presenter_script_in_overlay and presenter_script_in_overlay.group(1) == presenter["scriptGuid"]),
            "colliderFree": "Collider:" not in overlay_txt,
            "usesStageHardwarePresenter": "StageHardwarePresenter" in overlay_txt,
        }

        # stage config wiring (live read)
        config_path = os.path.join(ROOT, cfg["config"])
        config_txt = read(config_path)
        fields = parse_config_fields(config_txt)
        rocket_guids = [guid_of(os.path.join(content, "Prefabs", "Vehicles", p + ".prefab.meta"))
                        for p in ([f"FrostPike_Tier{t}" for t in range(4)] if key == "arctic" else
                                  [f"CinderHauler_Tier{t}" for t in range(4)] if key == "volcanic" else
                                  [f"SkylineDart_Tier{t}" for t in range(4)])]
        launcher_guids = [guid_of(os.path.join(content, "Prefabs", "Vehicles", p + ".prefab.meta"))
                          for p in (["ArcticLauncher_Tier" + str(t) for t in range(4)] if key == "arctic" else
                                    ["VolcanicLauncher_Tier" + str(t) for t in range(4)] if key == "volcanic" else
                                    ["MegapolisLauncher_Tier" + str(t) for t in range(4)])]
        wired = {
            "config": cfg["config"], "configSha256": sha256(config_path),
            "rocketPrefabGuids": rocket_guids, "launcherPrefabGuids": launcher_guids,
            "targetPrefabGuid": target_guid, "debrisPrefabGuid": debris_guid,
            "overlayGuid": overlay_guid,
            "environmentHardwareGuid": fields.get("environmentHardwareGuid"),
            "configReferencesAll": all(g and g in config_txt for g in rocket_guids + launcher_guids + [overlay_guid]),
            "configFields": fields,
        }

        beacon_emission = parse_material_emission(os.path.join(ROOT, materials_meta[cfg["beaconMaterial"]]["asset"]))
        beacon_info = {
            "material": cfg["beaconMaterial"], "color": cfg["beaconColor"], "hex": cfg["beaconHex"],
            "integratedInto": target_prefab_rel, "sharedPrefabWith": cfg["targetEntry"],
            "budgetAmendedTo": "target_capital",
            **beacon_emission,
            "beam": {
                "material": cfg["beaconMaterial"],
                "geometry": "authored tapered emissive column (collar + lower flare + upper taper) joined into the target mesh",
                "integratedIntoTargetMesh": True,
                "preservedThroughLodsByVertexGroup": "BeaconKeep",
                "extendsAboveHitboxTop": True,
                "topLocalY": assets[cfg["targetModel"]]["unityBoundsMax"][1] if assets[cfg["targetModel"]].get("unityBoundsMax") else None,
                "note": "Beam column starts at the command lamp (local y ~20.45, Blender z) and rises to the recorded top; structural body (excluding beam) still fits inside the 70x42x51 hitbox. Replaces the legacy HardCutCourse beacon beam concept (legacy beam extended to local y ~80-94) for final 80-120 m approach readability; no collision geometry is added.",
            },
        }
        provenance = {
            "phase": "2", "stage": key, "stageKey": cfg["stageKey"], "stageTitle": title, "generated": GEN_DATE,
            "scope": f"{title} Phase 2 capital target ({cfg['targetModel']}, LOD0/1/2, 3 LODs, <=8 material slots), authored destruction debris ({cfg['debrisModel']}, 3 LODs) and integrated {cfg['beaconColor']} command beacon ({cfg['beaconMaterial']})",
            "pipeline": {
                "tool": "Blender 4.5.9 LTS (portable, headless)",
                "binary": r"D:\Tools\blender-4.5.9-windows-x64\blender.exe",
                "zipSha256": BLENDER_ZIP_SHA,
                "sourceBlendDir": src.replace("\\", "/"),
                "exportDir": rel(os.path.join(content, "Models", "Targets")),
                "import": "Unity built-in FBX ModelImporter (.fbx), stage material remap + LODGroup wrapper prefabs in Assets/Game/Editor/HardwareBuilder.Phase2.cs; wrapper prefabs under " + rel(os.path.join(content, "Prefabs", "Targets")) + "; overlay under " + rel(os.path.join(content, "Prefabs", "Environment")),
                "scriptsSha256": scripts,
                "contentScriptsSha256": content_scripts,
                "runtimeSha256": runtime_hashes,
                "blenderMeshStats": f"docs/real-hardware/phase2/blender-mesh-stats-{key}.json",
                "blenderMeshStatsSha256": sha256(blender_stats_path),
                "lodMeshStats": f"docs/real-hardware/phase2/lod-mesh-stats-{key}.json",
                "lodMeshStatsSha256": sha256(lod_stats_path),
                "unityMeshStats": "docs/real-hardware/phase2/unity-mesh-stats.json",
                "unityMeshStatsSha256": unity_stats_sha,
                "lodGenerator": "Tools/RealHardware/blender/build_phase2_lods.py --stage " + key,
                "targetAuthoringScript": "Tools/RealHardware/blender/" + cfg["script"],
            },
            "license": {
                "newThirdPartyAssets": [],
                "newTextures": [],
                "notes": "All Phase 2 target, debris and integrated beacon meshes + LOD derivatives are original project work authored with project-owned scripts/tools (Blender 4.5.9 LTS). Materials reuse existing license-cleared Resources/Surfaces PBR sets with stage palettes. No third-party meshes, textures or audio were added.",
            },
            "materials": materials_meta,
            "beacon": beacon_info,
            "assets": assets,
            "overlay": overlay,
            "stageWiring": wired,
        }
        prov_rel = f"docs/real-hardware/phase2/provenance-{key}.json"
        with open(os.path.join(ROOT, prov_rel), "w", encoding="utf-8") as f:
            json.dump(provenance, f, indent=2)
        provenance_paths.append(prov_rel)

        # ---- manifest bindings
        target_asset = assets[cfg["targetModel"]]
        debris_asset = assets[cfg["debrisModel"]]
        target_prefab_scan = scan_prefab(os.path.join(content, "Prefabs", "Targets", cfg["targetModel"] + ".prefab"), mat_guids)
        debris_prefab_scan = scan_prefab(os.path.join(content, "Prefabs", "Targets", cfg["debrisModel"] + ".prefab"), mat_guids)
        target_binding = {
            "prefab": target_asset["prefabs"][0], "prefabGuid": target_asset["prefabGuids"][0],
            "meshSubassets": target_prefab_scan["meshSubassets"],
            "materials": target_asset["unityMaterials"], "lodLevels": target_asset["prefabLodLevels"][0],
        }
        debris_binding = {
            "prefab": debris_asset["prefabs"][0], "prefabGuid": debris_asset["prefabGuids"][0],
            "meshSubassets": debris_prefab_scan["meshSubassets"],
            "materials": debris_asset["unityMaterials"], "lodLevels": debris_asset["prefabLodLevels"][0],
        }
        target_entry = by_id.get(cfg["targetEntry"])
        beacon_entry = by_id.get(cfg["beaconEntry"])
        if target_entry is None or beacon_entry is None:
            raise RuntimeError("Manifest phase 2 entry missing for " + key)
        target_entry["status"] = "implemented_phase2"
        target_entry["hardwareBindings"] = [target_binding, debris_binding]
        target_entry["beacon"] = {"material": cfg["beaconMaterial"], "color": cfg["beaconColor"], "integratedInto": target_asset["prefabs"][0]}
        target_entry.pop("artifacts", None)

        beacon_entry["status"] = "implemented_phase2"
        beacon_entry["budget"] = dict(target_capital_budget)
        beacon_entry["hardwareBindings"] = [dict(target_binding)]
        beacon_entry["sharedPrefabWith"] = cfg["targetEntry"]
        beacon_entry["beaconMaterial"] = cfg["beaconMaterial"]
        beacon_entry["beaconColor"] = cfg["beaconColor"]
        beacon_entry["budgetAmendment"] = "phase2:pickup.target_beacon." + cfg["stageKey"]
        beacon_entry["target"] = beacon_info["integratedInto"]
        beacon_entry.pop("artifacts", None)

        amendments.append({
            "id": "phase2:pickup.target_beacon." + cfg["stageKey"],
            "phase": "2", "date": GEN_DATE,
            "entries": cfg["beaconEntry"], "field": "budget",
            "from": "pickup profile (lods 2 / lod0 8000 tris / lod1 1500 tris / materials_max 3)",
            "to": "target_capital profile (lods 3 / lod0 90000 / lod1 30000 / lod2 8000 tris / materials_max 8 / primary_texture_px 2048)",
            "reason": f"{title} command beacon ({cfg['beaconMaterial']}, {cfg['beaconColor']}) is an integrated mast/lamp/housing assembly inside {cfg['targetModel']}.prefab sharing its 3 LODs and 8 material slots, exactly like Desert's pickup.target_beacon.desert_outpost inside CoastalCommandShip.prefab. Triangle/material budgets were not increased for the beacon; only the profile binding is reconciled.",
        })
        scope_stages[cfg["stageKey"]] = {
            "required": 2, "implemented": 2, "target": cfg["targetEntry"], "beacon": cfg["beaconEntry"],
            "beaconColor": cfg["beaconColor"], "beaconMaterial": cfg["beaconMaterial"], "provenance": prov_rel,
        }
        total_done += 2

    # ---- manifest budget amendments (preserve Phase 0.5 amendments; replace any prior phase-2 entries)
    ba = manifest.setdefault("budgetAmendments", {})
    changes = [c for c in ba.get("changes", []) if not str(c.get("id", "")).startswith("phase2:")]
    changes.extend(amendments)
    ba["changes"] = changes
    ba["phase2Note"] = "Phase 2 target beacons are integrated into their target prefabs and inherit the target_capital profile (same reconciliation as Desert's pickup.target_beacon.desert_outpost); recorded per entry below."

    p2_entries = [a for a in manifest["assets"] if a.get("phase") == "2"]
    implemented_p2 = [a for a in p2_entries if a.get("status") == "implemented_phase2"]
    pending = [a["id"] for a in p2_entries if a.get("status") != "implemented_phase2"]
    manifest["phase2_scope"] = {
        "required": len(p2_entries),
        "implemented_hardware": sum(1 for a in p2_entries if a.get("status") == "implemented_phase2" and a.get("hardwareBindings")),
        "implemented_total": len(implemented_p2),
        "pending": pending,
        "stages": scope_stages,
        "provenance": provenance_paths,
        "unityMeshStats": "docs/real-hardware/phase2/unity-mesh-stats.json",
        "budgetAmendments": [a["id"] for a in amendments],
        "note": "Phase 2 covers the 3 remaining capital targets (Arctic Icebound Fortress, Volcanic Magma Stronghold, Megapolis Offshore Command Citadel) with authored debris and the 3 integrated target beacon assemblies (Arctic gold, Volcanic cyan-white, Megapolis gold).",
    }
    implemented_all = [a for a in manifest["assets"] if str(a.get("status", "")).startswith("implemented_")]
    manifest["scopeSummary"] = {
        "total": len(manifest["assets"]),
        "implemented_total": len(implemented_all),
        "phase0_5_implemented": sum(1 for a in manifest["assets"] if a["status"] == "implemented_phase0.5"),
        "phase1_implemented": sum(1 for a in manifest["assets"] if a["status"] == "implemented_phase1"),
        "phase2_implemented": len(implemented_p2),
        "legacy_remaining": len(manifest["assets"]) - len(implemented_all),
        "note": "Phase 0.5 (Desert Outpost, 30 entries) + Phase 1 (Arctic/Volcanic/Megapolis vehicles + stage exhaust, 27 entries) + Phase 2 (Arctic/Volcanic/Megapolis targets, integrated beacons and authored debris, 6 entries) implemented; remaining 31 entries are legacy_placeholder for Phase 3 (27) and Phase 4 (4).",
    }
    manifest["status"] = "phase2-targets-beacons-awaiting-gate2"
    manifest["generated"] = GEN_DATE
    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), indent=2)
    print(f"Phase 2 provenance written for {len(STAGES)} stages; implemented {len(implemented_p2)} of {len(p2_entries)} phase-2 entries")
    print("pending:", ", ".join(pending) or "(none)")
    print("total implemented:", len(implemented_all), "legacy remaining:", len(manifest["assets"]) - len(implemented_all))


if __name__ == "__main__":
    main()
