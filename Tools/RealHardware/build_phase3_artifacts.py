"""Generates Phase 3 provenance ledgers (Arctic / Volcanic / Megapolis world landmarks, hazards, environments,
FX/audio/thumbnails) and updates docs/real-hardware/manifest.draft.json.

Run after Blender world authoring, LOD generation, audio/FX generators, HardwareBuilder.BuildPhase3Worlds and
Phase3ContentBuilder.BuildPhase3Content (graphics-enabled for thumbnails), then rebuild Phase 0.5/1/2 provenance:
  python Tools/RealHardware/build_phase05_artifacts.py
  python Tools/RealHardware/build_phase1_artifacts.py
  python Tools/RealHardware/build_phase2_artifacts.py
  python Tools/RealHardware/build_phase3_artifacts.py
"""
import hashlib
import json
import os
import re
import struct
import sys
import wave

ROOT = r"D:\Android development\rocket-game-for-android"
TOOLS = os.path.join(ROOT, "Tools", "RealHardware")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import build_phase2_artifacts as p2  # noqa: E402

DOCS = os.path.join(ROOT, "docs", "real-hardware")
P3 = os.path.join(DOCS, "phase3")
GEN_DATE = "2026-12-16"

STAGES = {
    "arctic": {
        "title": "Arctic", "stageKey": "arctic_harbor", "stageId": 1,
        "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
        "catalogEntry": "Stage02_ArcticHarbor", "catalogIndex": 1,
        "ambience": "ambience_arctic_harbor.wav",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage02_ArcticHarbor.png",
        "preview": "docs/real-hardware/phase3/preview-arctic-thumbnail.png",
        "vfxEntry": "fx.ice_calving", "vfxTextures": ["IceCrack.png", "IceDust.png", "IceSpray.png"],
        "audioEntry": "audio.ambience.arctic_harbor", "thumbEntry": "ui.map_thumbnail.arctic_harbor",
        "fxHook": "FlightEffects.CalvingBurst / StageHardwarePresenter Calving chunks rising edge",
    },
    "volcanic": {
        "title": "Volcanic", "stageKey": "volcanic_canyon", "stageId": 2,
        "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
        "catalogEntry": "Stage03_VolcanicCanyon", "catalogIndex": 2,
        "ambience": "ambience_volcanic_canyon.wav",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage03_VolcanicCanyon.png",
        "preview": "docs/real-hardware/phase3/preview-volcanic-thumbnail.png",
        "vfxEntry": "fx.lava_geyser", "vfxTextures": ["GeyserSteam.png", "GeyserLava.png", "GeyserEmber.png"],
        "audioEntry": "audio.ambience.volcanic_canyon", "thumbEntry": "ui.map_thumbnail.volcanic_canyon",
        "fxHook": "FlightEffects.GeyserBurst / StageHardwarePresenter Lava geyser rising edge",
    },
    "megapolis": {
        "title": "Megapolis", "stageKey": "megapolis_atoll", "stageId": 3,
        "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
        "catalogEntry": "Stage04_MegapolisAtoll", "catalogIndex": 3,
        "ambience": "ambience_megapolis_atoll.wav",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage04_MegapolisAtoll.png",
        "preview": "docs/real-hardware/phase3/preview-megapolis-thumbnail.png",
        "vfxEntry": None, "vfxTextures": [],
        "audioEntry": "audio.ambience.megapolis_atoll", "thumbEntry": "ui.map_thumbnail.megapolis_atoll",
        "fxHook": None,
    },
}

EXPECTED_ENTRIES = {
    "arctic": [
        "landmark.arctic.ice_needles", "landmark.arctic.iceberg_slalom", "landmark.arctic.calving_arch",
        "landmark.arctic.frozen_trawler", "landmark.arctic.twin_bergs", "landmark.arctic.guide_buoys",
        "landmark.arctic.environment", "fx.ice_calving", "audio.ambience.arctic_harbor", "ui.map_thumbnail.arctic_harbor",
    ],
    "volcanic": [
        "landmark.volcanic.basalt_arches", "landmark.volcanic.basalt_teeth", "landmark.volcanic.plug_tunnel",
        "landmark.volcanic.geysers", "landmark.volcanic.launch_env", "fx.lava_geyser",
        "audio.ambience.volcanic_canyon", "ui.map_thumbnail.volcanic_canyon",
    ],
    "megapolis": [
        "landmark.megapolis.cargo_dock", "landmark.megapolis.bridge_decks", "landmark.megapolis.skyline",
        "landmark.megapolis.skybridges", "landmark.megapolis.airship", "landmark.megapolis.maglev",
        "landmark.megapolis.launch_env", "audio.ambience.megapolis_atoll", "ui.map_thumbnail.megapolis_atoll",
    ],
}

BLENDER_SCRIPTS = [
    "phase3_world_lib.py", "phase3_arctic_models.py", "phase3_volcanic_models.py", "phase3_megapolis_models.py",
    "build_arctic_world.py", "build_volcanic_world.py", "build_megapolis_world.py", "build_phase3_lods.py",
]
CONTENT_SCRIPTS = ["build_phase3_audio.py", "build_phase3_fx_textures.py", "build_phase3_artifacts.py", "validate_hardware.py"]
RUNTIME_FILES = [
    "Assets/Game/Core/StageHardwarePresenter.cs", "Assets/Game/Core/FlightEffects.cs", "Assets/Game/Core/GameBootstrap.cs",
    "Assets/Game/Core/StageWorld.cs", "Assets/Game/Core/StageDefinition.cs",
]
EDITOR_FILES = [
    "Assets/Game/Editor/HardwareBuilder.Phase3.cs", "Assets/Game/Editor/Phase3ContentBuilder.cs",
]


def sha256(path):
    return p2.sha256(path)


def guid_of(meta_path):
    return p2.guid_of(meta_path)


def read(path):
    return p2.read(path)


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def png_dims(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError("Invalid PNG: " + path)
    return struct.unpack(">II", head[16:24])


def wav_info(path):
    with wave.open(path, "rb") as w:
        return {
            "rate": w.getframerate(), "channels": w.getnchannels(), "bits": w.getsampwidth() * 8,
            "frames": w.getnframes(), "durationSeconds": round(w.getnframes() / float(w.getframerate()), 3),
        }


def parse_config(txt):
    fields = p2.parse_config_fields(txt)
    for key in ("AmbientLoop", "VictoryCue", "EngineLoop", "LaunchServo", "ImpactClip"):
        m = re.search(r"^\s*%s:\s*(\{[^}]*\})?" % key, txt, re.M)
        val = (m.group(1) or "").strip() if m else ""
        gu = re.search(r"guid: ([0-9a-f]{32})", val)
        fields[key + "Guid"] = gu.group(1) if gu else None
        fields[key + "Null"] = (not m) or ("fileID: 0" in val)
    fields["rocketGuids"] = re.findall(r"guid: ([0-9a-f]{32})", re.search(r"RocketModels:\s*\n((?:\s*-\s*\{[^\n]+\}\n)+)", txt, re.M).group(1))
    fields["launcherGuids"] = re.findall(r"guid: ([0-9a-f]{32})", re.search(r"LauncherModels:\s*\n((?:\s*-\s*\{[^\n]+\}\n)+)", txt, re.M).group(1))
    return fields


def scan_prefab(prefab_path, mat_guids):
    txt = read(prefab_path)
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
        "meshSubassets": [{"fileID": int(f), "fbxGuid": g} for f, g in mesh_refs],
        "materialSlots": max(block_slots) if block_slots else 0,
        "materialSlotCounts": block_slots,
        "materials": sorted(all_mats),
        "lodLevels": lod_levels if lod_levels else 1,
        "hasCollider": ("Collider:" in txt),
    }


def main():
    manifest_path = os.path.join(DOCS, "manifest.draft.json")
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    by_id = {a["id"]: a for a in manifest["assets"]}

    unity_stats_path = os.path.join(P3, "unity-mesh-stats.json")
    unity_stats = json.load(open(unity_stats_path, encoding="utf-8"))
    unity_models = unity_stats["models"]
    unity_overlays = {o["stage"]: o for o in unity_stats["overlays"]}
    unity_stats_sha = sha256(unity_stats_path)

    catalog_path = os.path.join(ROOT, "Assets", "Game", "GeneratedCore", "StageCatalog.asset")
    catalog_txt = read(catalog_path)
    catalog_sha = sha256(catalog_path)

    content_scripts = {n: sha256(os.path.join(TOOLS, n)) for n in CONTENT_SCRIPTS}
    runtime_hashes = {f: sha256(os.path.join(ROOT, f)) for f in RUNTIME_FILES}
    editor_hashes = {f: sha256(os.path.join(ROOT, f)) for f in EDITOR_FILES}
    blender_hashes = {n: sha256(os.path.join(TOOLS, "blender", n)) for n in BLENDER_SCRIPTS}

    provenance_paths = []
    stage_scope = {}
    stage_details = {}

    for key, cfg in STAGES.items():
        title = cfg["title"]
        content = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title)
        src_dir = os.path.join(r"D:\RocketHardware\source", title)
        blender_stats = json.load(open(os.path.join(P3, f"blender-mesh-stats-{key}.json"), encoding="utf-8"))
        blender_by_model = {m["model"]: m for m in blender_stats}
        lod_stats = json.load(open(os.path.join(P3, f"lod-mesh-stats-{key}.json"), encoding="utf-8"))

        # Material metadata for materials used by Phase 3 world prefabs.
        mat_guids = {}
        for mat_file in sorted(os.listdir(os.path.join(content, "Materials"))):
            if not mat_file.endswith(".mat"):
                continue
            mat_path = os.path.join(content, "Materials", mat_file)
            g = guid_of(mat_path + ".meta")
            mat_guids[g] = os.path.splitext(mat_file)[0]
        materials_meta = {}

        stage_models = [m for m in unity_models if m["stage"] == key]
        models = {}
        entry_bindings = {}
        for um in stage_models:
            model = um["model"]
            b = blender_by_model.get(model)
            if b is None:
                raise RuntimeError(f"Missing blender stats for {key}/{model}")
            fbx = os.path.join(content, "Models", "World", model + ".fbx")
            fbx_guid = guid_of(fbx + ".meta")
            src_blend = b["blend"]
            if not os.path.exists(src_blend):
                raise RuntimeError("Missing source blend: " + src_blend)
            ls = lod_stats.get(model, {})
            lod_files = []
            for entry in ls.get("lods", []):
                lod_path = os.path.join(ROOT, entry["path"])
                lod_files.append({
                    "level": entry["level"], "fbx": entry["path"], "fbxSha256": sha256(lod_path),
                    "fbxGuid": guid_of(lod_path + ".meta"), "triangles": entry["triangles"],
                    "vertices": entry["vertices"], "materials": entry["materials"],
                    "budget": entry.get("budget"), "shadows": entry.get("shadows"),
                })
            prefab_path = os.path.join(ROOT, um["prefabPath"])
            prefab_scan = scan_prefab(prefab_path, mat_guids)
            if prefab_scan["hasCollider"]:
                raise RuntimeError("Prefab has collider: " + um["prefabPath"])
            for mname in prefab_scan["materials"]:
                if mname not in materials_meta:
                    mpath = os.path.join(content, "Materials", mname + ".mat")
                    if not os.path.exists(mpath):
                        raise RuntimeError(f"Unmapped prefab material {mname} in {model}")
                    materials_meta[mname] = {"asset": rel(mpath), "guid": guid_of(mpath + ".meta"), "sha256": sha256(mpath)}
            lod_tris = [um["lods"][0]["triangles"]] + [l["triangles"] for l in lod_files]
            info = {
                "entry": um["entry"], "category": um["category"],
                "modelFbx": rel(fbx), "fbxSha256": sha256(fbx), "fbxGuid": fbx_guid,
                "sourceBlend": src_blend.replace("\\", "/"), "sourceBlendSha256": sha256(src_blend),
                "triangles": b["tris"], "vertices": b["vertices"], "sourceMaterials": b["materials"],
                "lodTris": lod_tris,
                "lodFiles": lod_files,
                "unityLodTris": [l["triangles"] for l in um["lods"]],
                "unityLodMaterialSlots": [l["materialSlots"] for l in um["lods"]],
                "unityLodMaterials": [l["materials"] for l in um["lods"]],
                "unityBoundsCenter": um["boundsCenter"], "unityBoundsSize": um["boundsSize"],
                "unityBoundsMin": um["boundsMin"], "unityBoundsMax": um["boundsMax"],
                "prefab": um["prefabPath"], "prefabGuid": guid_of(prefab_path + ".meta"),
                "prefabSha256": sha256(prefab_path), "lodLevels": prefab_scan["lodLevels"],
                "meshSubassets": prefab_scan["meshSubassets"], "materialSlots": prefab_scan["materialSlots"],
                "materialSlotCounts": prefab_scan["materialSlotCounts"], "materials": prefab_scan["materials"],
                "containsCollider": prefab_scan["hasCollider"],
                "license": "Project-owned original Blender-authored mesh generated by project scripts; reuses license-cleared Resources/Surfaces PBR textures; no third-party assets",
            }
            models[model] = info
            binding = {
                "prefab": info["prefab"], "prefabGuid": info["prefabGuid"],
                "meshSubassets": info["meshSubassets"], "materials": info["materials"],
                "lodLevels": info["lodLevels"], "model": model, "category": um["category"],
                "triangles": info["unityLodTris"], "materialSlots": info["unityLodMaterialSlots"],
            }
            entry_bindings.setdefault(um["entry"], []).append(binding)

        # Overlay
        overlay_stats = unity_overlays[key]
        overlay_path = os.path.join(ROOT, overlay_stats["overlayPath"])
        overlay_txt = read(overlay_path)
        if "Collider:" in overlay_txt:
            raise RuntimeError("Overlay prefab contains a collider: " + overlay_stats["overlayPath"])
        presenter_guids = {}
        for field in ("targetPrefab", "debrisPrefab"):
            m = re.search(field + r": \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt)
            presenter_guids[field] = m.group(1) if m else None
        presenter_script_guid = guid_of(os.path.join(ROOT, "Assets", "Game", "Core", "StageHardwarePresenter.cs.meta"))
        overlay = {
            "prefab": overlay_stats["overlayPath"], "prefabGuid": guid_of(overlay_path + ".meta"),
            "prefabSha256": sha256(overlay_path), "childCount": overlay_stats["childCount"],
            "movingHazardChildren": overlay_stats["movingHazardChildren"],
            "detailsChildren": overlay_stats["detailsChildren"], "colliderFree": "Collider:" not in overlay_txt,
            "presenter": {**presenter_guids, "scriptGuid": presenter_script_guid,
                          "scriptGuidMatches": bool(re.search(r"m_Script: \{fileID: \d+, guid: " + presenter_script_guid, overlay_txt))},
            "childNames": overlay_stats.get("childNames", []),
        }

        # Stage wiring + audio
        config_path = os.path.join(ROOT, cfg["config"])
        config_txt = read(config_path)
        fields = parse_config(config_txt)
        audio_rel = f"Assets/Game/Content/Hardware/{title}/Audio/{cfg['ambience']}"
        audio_path = os.path.join(ROOT, audio_rel)
        audio_guid = guid_of(audio_path + ".meta")
        audio_meta = wav_info(audio_path)
        wired = {
            "config": cfg["config"], "configSha256": sha256(config_path),
            "rocketPrefabGuids": fields["rocketGuids"], "launcherPrefabGuids": fields["launcherGuids"],
            "environmentHardwareGuid": fields.get("environmentHardwareGuid"),
            "overlayGuid": overlay["prefabGuid"],
            "ambientLoopGuid": fields.get("AmbientLoopGuid"),
            "ambientLoopAsset": audio_rel, "ambientLoopSha256": sha256(audio_path),
            "victoryCueGuid": fields.get("VictoryCueGuid"),
            "victoryCuePreserved": (not fields.get("VictoryCueNull")) and fields.get("VictoryCueGuid") != fields.get("AmbientLoopGuid"),
            "configReferencesAll": (fields.get("environmentHardwareGuid") == overlay["prefabGuid"]
                                    and fields.get("AmbientLoopGuid") == audio_guid
                                    and len(fields["rocketGuids"]) == 4 and len(fields["launcherGuids"]) == 4),
            "fields": fields,
        }
        if fields.get("AmbientLoopGuid") != audio_guid:
            raise RuntimeError(f"{key}: config AmbientLoop guid {fields.get('AmbientLoopGuid')} != authored ambience {audio_guid}")
        if fields.get("environmentHardwareGuid") != overlay["prefabGuid"]:
            raise RuntimeError(f"{key}: config EnvironmentHardware guid mismatch")
        if not wired["victoryCuePreserved"]:
            raise RuntimeError(f"{key}: VictoryCue missing or equal to ambience")

        # Artifacts
        artifacts = {"fx": {}, "audio": {}, "thumbnail": {}}
        fx_artifacts = []
        for tex in cfg["vfxTextures"]:
            tpath = os.path.join(ROOT, "Assets", "Game", "Resources", "Vfx", tex)
            w, h = png_dims(tpath)
            rec = {
                "path": rel(tpath), "sha256": sha256(tpath), "bytes": os.path.getsize(tpath),
                "width": w, "height": h, "guid": guid_of(tpath + ".meta"), "kind": "vfx_texture",
                "sourceScript": "Tools/RealHardware/build_phase3_fx_textures.py", "hook": cfg["fxHook"],
            }
            artifacts["fx"][tex] = rec
            fx_artifacts.append(dict(rec))
        audio_rec = {
            "path": audio_rel, "sha256": sha256(audio_path), "bytes": os.path.getsize(audio_path),
            "guid": audio_guid, "kind": "audio_ambience", **audio_meta,
            "sourceScript": "Tools/RealHardware/build_phase3_audio.py",
            "assignedConfig": cfg["config"], "field": "AmbientLoop", "victoryCuePreserved": True,
        }
        artifacts["audio"][cfg["audioEntry"]] = audio_rec
        thumb_path = os.path.join(ROOT, cfg["thumbnail"])
        tw, th = png_dims(thumb_path)
        preview_path = os.path.join(ROOT, cfg["preview"])
        thumb_rec = {
            "path": cfg["thumbnail"], "sha256": sha256(thumb_path), "bytes": os.path.getsize(thumb_path),
            "width": tw, "height": th, "guid": guid_of(thumb_path + ".meta"), "kind": "ui_map_thumbnail",
            "previewPath": cfg["preview"], "previewSha256": sha256(preview_path),
            "catalogEntry": cfg["catalogEntry"],
            "renderSource": "Unity graphics-enabled batch render of the actual Generated_Environment prefab + Phase 3 HardwareOverlay presenter + authored rocket/launcher; not a device capture",
        }
        artifacts["thumbnail"][cfg["thumbEntry"]] = thumb_rec
        if cfg["vfxEntry"]:
            artifacts["fx"][cfg["vfxEntry"]] = fx_artifacts

        # Catalog live-reference check
        thumb_guid = thumb_rec["guid"]
        catalog_ok = (cfg["catalogEntry"] in catalog_txt) and (thumb_guid in catalog_txt)
        if not catalog_ok:
            raise RuntimeError(f"{key}: StageCatalog does not reference {cfg['catalogEntry']} / thumbnail {thumb_guid}")
        catalog = {
            "asset": rel(catalog_path), "sha256": catalog_sha, "entryId": cfg["catalogEntry"],
            "thumbnailPath": cfg["thumbnail"], "thumbnailGuid": thumb_guid, "thumbnailLiveInCatalog": catalog_ok,
        }

        provenance = {
            "phase": "3", "stage": key, "stageKey": cfg["stageKey"], "stageTitle": title, "generated": GEN_DATE,
            "scope": f"{title} Phase 3 authored world landmarks/repeat props, moving-hazard hardware, launch environment/backdrop, hazard FX, ambience loop and map thumbnail",
            "pipeline": {
                "tool": "Blender 4.5.9 LTS (portable, headless)", "binary": r"D:\Tools\blender-4.5.9-windows-x64\blender.exe",
                "zipSha256": p2.BLENDER_ZIP_SHA, "sourceBlendDir": src_dir.replace("\\", "/"),
                "exportDir": rel(os.path.join(content, "Models", "World")),
                "scriptsSha256": blender_hashes, "contentScriptsSha256": content_scripts,
                "runtimeSha256": runtime_hashes, "editorSha256": editor_hashes,
                "blenderMeshStats": f"docs/real-hardware/phase3/blender-mesh-stats-{key}.json",
                "blenderMeshStatsSha256": sha256(os.path.join(P3, f"blender-mesh-stats-{key}.json")),
                "lodMeshStats": f"docs/real-hardware/phase3/lod-mesh-stats-{key}.json",
                "lodMeshStatsSha256": sha256(os.path.join(P3, f"lod-mesh-stats-{key}.json")),
                "unityMeshStats": "docs/real-hardware/phase3/unity-mesh-stats.json", "unityMeshStatsSha256": unity_stats_sha,
                "blenderBuildLog": f"docs/real-hardware/phase3/blender-build-{key}.log",
                "blenderBuildLogSha256": sha256(os.path.join(P3, f"blender-build-{key}.log")),
                "unityBuildLog": "docs/real-hardware/phase3/unity-build-log.txt",
                "unityBuildLogSha256": sha256(os.path.join(P3, "unity-build-log.txt")),
                "contentBuildLog": "docs/real-hardware/phase3/content-build-log.txt",
                "contentBuildLogSha256": sha256(os.path.join(P3, "content-build-log.txt")),
                "lodGenerator": "Tools/RealHardware/blender/build_phase3_lods.py --stage all",
                "worldAuthoringScript": f"Tools/RealHardware/blender/build_{key}_world.py",
                "builder": "RocketGame.Editor.HardwareBuilder.BuildPhase3Worlds + RocketGame.Editor.Phase3ContentBuilder.BuildPhase3Content",
            },
            "license": {
                "newThirdPartyAssets": [], "newTextures": cfg["vfxTextures"] + ([cfg["ambience"]] if False else []),
                "notes": "All Phase 3 world meshes/LODs, hazard FX textures, ambience WAV loops and map thumbnail renders are original project work generated/captured with project-owned scripts and Unity (no third-party meshes, textures, audio samples or paid packs). Materials reuse existing license-cleared Resources/Surfaces PBR sets via stage palettes; VictoryCue audio untouched.",
            },
            "materials": dict(sorted(materials_meta.items())),
            "models": models,
            "overlay": overlay,
            "stageWiring": wired,
            "artifacts": artifacts,
            "catalog": catalog,
        }
        prov_rel = f"docs/real-hardware/phase3/provenance-{key}.json"
        with open(os.path.join(ROOT, prov_rel), "w", encoding="utf-8") as f:
            json.dump(provenance, f, indent=2)
        provenance_paths.append(prov_rel)

        # Manifest entries for this stage
        hw_entries = 0
        art_entries = 0
        for entry_id in EXPECTED_ENTRIES[key]:
            entry = by_id.get(entry_id)
            if entry is None:
                raise RuntimeError("Manifest Phase 3 entry missing: " + entry_id)
            entry["status"] = "implemented_phase3"
            if entry_id in entry_bindings:
                entry["hardwareBindings"] = entry_bindings[entry_id]
                entry["provenance"] = prov_rel
                entry.pop("artifacts", None)
                hw_entries += 1
            elif entry_id == cfg["vfxEntry"]:
                entry["artifacts"] = [dict(a) for a in fx_artifacts]
                entry["provenance"] = prov_rel
                entry["hardwareBindings"] = []
                entry["fxHook"] = cfg["fxHook"]
                art_entries += 1
            elif entry_id == cfg["audioEntry"]:
                entry["artifacts"] = [dict(audio_rec)]
                entry["provenance"] = prov_rel
                entry["hardwareBindings"] = []
                art_entries += 1
            elif entry_id == cfg["thumbEntry"]:
                entry["artifacts"] = [dict(thumb_rec)]
                entry["provenance"] = prov_rel
                entry["hardwareBindings"] = []
                art_entries += 1
            else:
                raise RuntimeError(f"Manifest Phase 3 entry {entry_id} has no bindings/artifacts assigned")

        # Additional scope facts
        scope_facts = {
            "guideBuoys": {"placements": 4, "courseBuoys": 2, "detailsOnlyChannelBeacons": 2} if key == "arctic" else None,
            "skyline": {"modules": 5, "placements": 10} if key == "megapolis" else None,
        }
        if key == "arctic":
            by_id["landmark.arctic.guide_buoys"]["placementSummary"] = {"courseBuoys": 2, "detailsOnlyChannelBeacons": 2, "detailsHardwarePrefix": "ToDetails::ChannelBeacon_"}
        if key == "megapolis":
            by_id["landmark.megapolis.skyline"]["placementSummary"] = {"modules": 5, "placements": 10}
            by_id["landmark.megapolis.bridge_decks"]["placementSummary"] = {"gates": 6, "finalCrownGate": "Bridge deck 6"}
            by_id["landmark.megapolis.airship"]["movingHazard"] = {"hazardName": "Cargo airship", "from": [-115, 79, 0], "to": [115, 79, 0], "offset": 1.1, "activeSeconds": 4.0}
            by_id["landmark.megapolis.maglev"]["movingHazard"] = {"hazardName": "Maglev train", "from": [-141, 87, 0], "to": [142, 87, 0], "offset": 2.1, "activeSeconds": 2.1}
        if key == "volcanic":
            by_id["landmark.volcanic.geysers"]["movingHazard"] = {"hazardName": "Lava geyser", "count": 3, "activeSeconds": 2.1, "warningSeconds": 1.0}

        entry_ids = EXPECTED_ENTRIES[key]
        stage_scope[cfg["stageKey"]] = {
            "required": len(entry_ids), "implemented": len(entry_ids), "hardware_entries": hw_entries,
            "artifact_entries": art_entries, "entries": entry_ids, "provenance": prov_rel,
        }
        stage_details[key] = {
            "entries": entry_ids, "hardware_entries": hw_entries, "artifact_entries": art_entries,
            "model_count": len(stage_models), "overlay": overlay,
        }

    # ---- Phase 3 scope + unified summary
    p3_entries = [a for a in manifest["assets"] if a.get("phase") == "3"]
    impl_p3 = [a for a in p3_entries if a.get("status") == "implemented_phase3"]
    pending_p3 = [a["id"] for a in p3_entries if a.get("status") != "implemented_phase3"]
    impl_hw = sum(1 for a in p3_entries if a.get("status") == "implemented_phase3" and a.get("hardwareBindings"))
    impl_art = sum(1 for a in p3_entries if a.get("status") == "implemented_phase3" and a.get("artifacts"))
    manifest["phase3_scope"] = {
        "required": len(p3_entries), "implemented_hardware": impl_hw, "implemented_artifacts": impl_art,
        "implemented_total": len(impl_p3), "pending": pending_p3, "stages": stage_scope,
        "provenance": provenance_paths, "unityMeshStats": "docs/real-hardware/phase3/unity-mesh-stats.json",
        "budgetAmendments": [],
        "note": "Phase 3 covers the 19 authored world landmark / repeat-prop / moving-hazard / environment groups (Arctic 7, Volcanic 5, Megapolis 7) + 2 hazard FX + 3 ambience loops + 3 map thumbnails = 27 entries. Phase 4 Cash Core variants and pickup audio remain legacy_placeholder.",
    }
    all_impl = [a for a in manifest["assets"] if str(a.get("status", "")).startswith("implemented_")]
    manifest["scopeSummary"] = {
        "total": len(manifest["assets"]), "implemented_total": len(all_impl),
        "phase0_5_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase0.5"),
        "phase1_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase1"),
        "phase2_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase2"),
        "phase3_implemented": len(impl_p3),
        "legacy_remaining": len(manifest["assets"]) - len(all_impl),
        "note": "Phase 0.5 (Desert, 30) + Phase 1 (vehicles/exhaust, 27) + Phase 2 (targets/beacons/debris, 6) + Phase 3 (world landmarks, hazards, environments, FX/audio/thumbnails, 27) implemented = 90/94; 4 legacy_placeholder remain for Phase 4 (3 Cash Core variants + audio.ui_pickup).",
    }
    manifest["status"] = "phase3-world-landmarks-hazards-environments-awaiting-gate3"
    manifest["generated"] = GEN_DATE
    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), indent=2)
    print(f"Phase 3 provenance written for {len(STAGES)} stages; implemented {len(impl_p3)} of {len(p3_entries)} phase-3 entries (hardware={impl_hw}, artifacts={impl_art})")
    print("pending:", ", ".join(pending_p3) or "(none)")
    print("total implemented:", len(all_impl), "legacy remaining:", len(manifest["assets"]) - len(all_impl))


if __name__ == "__main__":
    main()
