"""Generates Phase 4 provenance ledgers (3 authored Bonus Cash Core variants + shared audio.ui_pickup +
four-stage PickupClip wiring) and updates docs/real-hardware/manifest.draft.json to 94/94 implemented.

Run after Blender Cash Core authoring/LODs/stats, build_phase4_audio.py, HardwareBuilder.BuildPhase4CashCores
and Phase4ContentBuilder.BatchPhase4AssetsOnly, and after rebuilding prior-phase provenance in order:
  python Tools/RealHardware/build_phase05_artifacts.py
  python Tools/RealHardware/build_phase1_artifacts.py
  python Tools/RealHardware/build_phase2_artifacts.py
  python Tools/RealHardware/build_phase3_artifacts.py
  python Tools/RealHardware/build_phase4_artifacts.py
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
P4 = os.path.join(DOCS, "phase4")
GEN_DATE = "2026-12-16"

PICKUP_WAV = "Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav"

STAGES = {
    "arctic": {
        "title": "Arctic", "stageKey": "arctic_harbor", "stageId": 1,
        "entry": "pickup.cash_core.arctic_harbor",
        "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
        "overlay": "Assets/Game/Content/Hardware/Arctic/Prefabs/Environment/ArcticHardwareOverlay.prefab",
        "legacyEnv": "Assets/Game/Levels/Stage02_ArcticHarbor/Prefabs/Generated_Environment.prefab",
    },
    "volcanic": {
        "title": "Volcanic", "stageKey": "volcanic_canyon", "stageId": 2,
        "entry": "pickup.cash_core.volcanic_canyon",
        "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
        "overlay": "Assets/Game/Content/Hardware/Volcanic/Prefabs/Environment/VolcanicHardwareOverlay.prefab",
        "legacyEnv": "Assets/Game/Levels/Stage03_VolcanicCanyon/Prefabs/Generated_Environment.prefab",
    },
    "megapolis": {
        "title": "Megapolis", "stageKey": "megapolis_atoll", "stageId": 3,
        "entry": "pickup.cash_core.megapolis_atoll",
        "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
        "overlay": "Assets/Game/Content/Hardware/Megapolis/Prefabs/Environment/MegapolisHardwareOverlay.prefab",
        "legacyEnv": "Assets/Game/Levels/Stage04_MegapolisAtoll/Prefabs/Generated_Environment.prefab",
    },
}

CONFIG_PATHS = [
    "Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset",
    "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
    "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
    "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
]

BLENDER_SCRIPTS = [
    "phase4_cash_core_lib.py", "build_phase4_cash_cores.py", "build_phase4_lods.py", "collect_phase4_stats.py",
]
CONTENT_SCRIPTS = ["build_phase4_audio.py", "build_phase4_artifacts.py", "validate_hardware.py"]
RUNTIME_FILES = [
    "Assets/Game/Core/StageHardwarePresenter.cs", "Assets/Game/Core/StageWorld.cs",
    "Assets/Game/Core/ArcadeAudio.cs", "Assets/Game/Core/GameBootstrap.cs", "Assets/Game/Core/StageDefinition.cs",
]
EDITOR_FILES = [
    "Assets/Game/Editor/HardwareBuilder.Phase4.cs", "Assets/Game/Editor/Phase4ContentBuilder.cs",
    "Assets/Game/Editor/StageAudioAssets.cs",
]

CORE_MATERIALS = ["Core_Dark", "Core_Emit", "Core_Gold"]
# Phase 3 overlay composition (unchanged by Phase 4 except for the appended single CashCore child).
PHASE3_OVERLAY_BASE = {
    "arctic": {"children": 42, "moving": 0, "details": 2},
    "volcanic": {"children": 66, "moving": 3, "details": 0},
    "megapolis": {"children": 331, "moving": 2, "details": 0},
}
PICKUP_BUDGET = {
    "lods": 2, "lod0_tris": 8000, "lod1_tris": 1500, "lod2_tris": 0,
    "materials_max": 3, "primary_texture_px": 1024, "shadow_lod_max": 0,
}


def sha256(path):
    return p2.sha256(path)


def guid_of(meta_path):
    return p2.guid_of(meta_path)


def read(path):
    return p2.read(path)


def rel(p):
    return os.path.relpath(p, ROOT).replace("\\", "/")


def wav_info(path):
    with wave.open(path, "rb") as w:
        frames = w.readframes(w.getnframes())
        rate, channels, width, count = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
    samples = struct.unpack("<%dh" % (len(frames) // 2), frames) if width == 2 else ()
    peak_sample = max((abs(s) for s in samples), default=0)
    return {
        "rate": rate, "channels": channels, "bits": width * 8, "frames": count,
        "durationSeconds": round(count / float(rate), 3),
        "peakAmplitude": round(peak_sample / 32767.0, 4),
        "clipped": peak_sample >= 32767,
    }


def parse_pickup_clip_field(txt):
    m = re.search(r"^\s*PickupClip:\s*(\{[^}]*\})?\s*$", txt, re.M)
    if not m or not m.group(1):
        return None, True
    val = m.group(1)
    gu = re.search(r"guid: ([0-9a-f]{32})", val)
    return (gu.group(1) if gu else None), ("fileID: 0" in val or gu is None)


def parse_config(txt):
    fields = p2.parse_config_fields(txt)
    for key in ("AmbientLoop", "VictoryCue", "EngineLoop", "LaunchServo", "ImpactClip", "PickupClip"):
        m = re.search(r"^\s*%s:\s*(\{[^}]*\})?" % key, txt, re.M)
        val = (m.group(1) or "").strip() if m else ""
        gu = re.search(r"guid: ([0-9a-f]{32})", val)
        fields[key + "Guid"] = gu.group(1) if gu else None
        fields[key + "Null"] = (not m) or ("fileID: 0" in val) or (gu is None)
    fields["rocketGuids"] = re.findall(r"guid: ([0-9a-f]{32})", re.search(r"RocketModels:\s*\n((?:\s*-\s*\{[^\n]+\}\n)+)", txt, re.M).group(1))
    fields["launcherGuids"] = re.findall(r"guid: ([0-9a-f]{32})", re.search(r"LauncherModels:\s*\n((?:\s*-\s*\{[^\n]+\}\n)+)", txt, re.M).group(1))
    return fields


def parse_material_features(text):
    def color(key):
        m = re.search(key + r":\s*\{r: ([^,]+), g: ([^,]+), b: ([^,]+), a: ([^}]+)\}", text)
        return [float(m.group(i)) for i in (1, 2, 3)] if m else None
    base = color("_BaseColor")
    emission = color("_EmissionColor")
    shader = re.search(r"m_Shader: \{fileID: \d+, guid: ([0-9a-f]{32})", text)
    return {
        "shaderGuid": shader.group(1) if shader else None,
        "baseColor": base, "emissionColor": emission,
        "emissionMaxChannel": max(emission) if emission else 0.0,
        "emissionChromaticSpread": (max(emission) - min(emission)) if emission else 0.0,
        "emissionEnabled": "_EMISSION" in text,
    }


def scan_prefab(prefab_path, mat_guids):
    txt = read(prefab_path)
    mesh_refs = sorted((int(f), g) for f, g in set(re.findall(r"m_Mesh: \{fileID: (-?\d+), guid: ([0-9a-f]{32})", txt)))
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
        "hasCollider": "Collider:" in txt,
        "hasLodGroup": "LODGroup:" in txt,
        "hasLegacyMesh": ("UV Box" in txt or "Generated_" in txt or "guid: 0000000000000000e000000000000000" in txt),
        "shadowCastFlags": p2.shadow_lod_policy(txt),
    }


def main():
    manifest_path = os.path.join(DOCS, "manifest.draft.json")
    manifest = json.load(open(manifest_path, encoding="utf-8"))
    by_id = {a["id"]: a for a in manifest["assets"]}

    unity_stats_path = os.path.join(P4, "unity-mesh-stats.json")
    unity_stats = json.load(open(unity_stats_path, encoding="utf-8"))
    unity_stats_sha = sha256(unity_stats_path)
    unity_models = {m["stage"]: m for m in unity_stats["models"] if m.get("model") == "CashCore"}
    unity_overlays = {o["stage"]: o for o in unity_stats["overlays"]}
    phase3_stats = json.load(open(os.path.join(DOCS, "phase3", "unity-mesh-stats.json"), encoding="utf-8"))
    phase3_overlays = {o["stage"]: o for o in phase3_stats["overlays"]}

    blender_hashes = {n: sha256(os.path.join(TOOLS, "blender", n)) for n in BLENDER_SCRIPTS}
    content_hashes = {n: sha256(os.path.join(TOOLS, n)) for n in CONTENT_SCRIPTS}
    runtime_hashes = {f: sha256(os.path.join(ROOT, f)) for f in RUNTIME_FILES}
    editor_hashes = {f: sha256(os.path.join(ROOT, f)) for f in EDITOR_FILES}

    # ---------------- shared pickup audio + four-stage PickupClip wiring
    audio_path = os.path.join(ROOT, PICKUP_WAV)
    if not os.path.exists(audio_path):
        raise RuntimeError("Missing shared pickup WAV: " + PICKUP_WAV)
    audio_meta = wav_info(audio_path)
    audio_guid = guid_of(audio_path + ".meta")
    meta_txt = read(audio_path + ".meta")
    importer = {
        "loadType": int(re.search(r"loadType:\s*(\d+)", meta_txt).group(1)),
        "compressionFormat": int(re.search(r"compressionFormat:\s*(\d+)", meta_txt).group(1)),
        "preloadAudioData": int(re.search(r"preloadAudioData:\s*(\d+)", meta_txt).group(1)),
    }
    if not (0.45 <= audio_meta["durationSeconds"] <= 0.8):
        raise RuntimeError("Pickup WAV duration out of expected 0.45-0.8 s chime range: %s" % audio_meta["durationSeconds"])
    if audio_meta["rate"] != 22050 or audio_meta["channels"] != 1 or audio_meta["bits"] != 16 or audio_meta["clipped"]:
        raise RuntimeError("Pickup WAV format/clipping invalid: %s" % audio_meta)
    source_script = "Tools/RealHardware/build_phase4_audio.py"
    audio_rec = {
        "path": PICKUP_WAV, "sha256": sha256(audio_path), "bytes": os.path.getsize(audio_path),
        "guid": audio_guid, "kind": "audio_pickup", **audio_meta,
        "sourceScript": source_script, "sourceScriptSha256": sha256(os.path.join(ROOT, source_script)),
        "original": True, "thirdPartySamples": [],
        "generator": "Deterministic pure-Python procedural two-note chime + harmonic shimmer (no third-party samples)",
        "importer": importer,
        "assignedField": "StageDefinition.PickupClip",
        "playbackHook": "StageWorld.CollectCore fires CoreCollectedEvent once on false->true; GameBootstrap.HandleCoreCollected calls ArcadeAudio.Pickup(); ResetCourse re-arms.",
        "audibleVerification": "Automated tests cover asset import/format, four-stage GUID wiring, once-per-pickup event and no-exception playback; audible quality requires human playtest.",
    }
    config_wiring = {}
    for idx, cfg_rel in enumerate(CONFIG_PATHS):
        cfg_path = os.path.join(ROOT, cfg_rel)
        cfg_txt = read(cfg_path)
        fields = parse_config(cfg_txt)
        if fields["PickupClipNull"] or fields["PickupClipGuid"] != audio_guid:
            raise RuntimeError(f"{cfg_rel}: PickupClip guid {fields['PickupClipGuid']} != shared pickup audio {audio_guid}")
        config_wiring[cfg_rel] = {
            "config": cfg_rel, "stageIndex": idx, "configSha256": sha256(cfg_path),
            "pickupClipGuid": fields["PickupClipGuid"], "pickupClipMatchesShared": fields["PickupClipGuid"] == audio_guid,
            "environmentHardwareGuid": fields.get("environmentHardwareGuid"),
            "ambientLoopGuid": fields["AmbientLoopGuid"], "victoryCueGuid": fields["VictoryCueGuid"],
            "rocketModelGuids": fields["rocketGuids"], "launcherModelGuids": fields["launcherGuids"],
        }
    # Unity graphics-enabled preview captures (real authored prefabs / real overlay scenes; not device captures)
    preview_path = os.path.join(P4, "preview-capture-log.txt")
    previews = {}
    for key, cfg in STAGES.items():
        entry_previews = {}
        for kind, dims in (("scene", (1080, 2340)), ("asset", (1080, 1350))):
            rel_path = f"docs/real-hardware/phase4/preview-{key}-cashcore-{kind}.png"
            full = os.path.join(ROOT, rel_path)
            if not os.path.exists(full):
                raise RuntimeError("Missing Phase 4 preview capture: " + rel_path)
            with open(full, "rb") as f:
                head = f.read(24)
            import struct as _struct
            w, h = _struct.unpack(">II", head[16:24])
            if (w, h) != dims:
                raise RuntimeError(f"{rel_path}: preview dims {(w, h)} != {dims}")
            entry_previews[kind] = {
                "path": rel_path, "sha256": sha256(full), "bytes": os.path.getsize(full),
                "width": w, "height": h,
                "label": "Unity graphics-enabled in-scene render of the real Generated_Environment + hardware overlay presenter at the authored core position (not a device capture)" if kind == "scene"
                else "Unity graphics-enabled studio render of the authored CashCore prefab + real stage materials (not a device capture)",
            }
        previews[key] = entry_previews
    shared_path = os.path.join(P4, "provenance-shared.json")
    shared_prov_rel = rel(shared_path)
    shared_provenance = {
        "phase": "4", "scope": "shared audio.ui_pickup pickup chime + Stage01-04 PickupClip wiring", "generated": GEN_DATE,
        "pipeline": {
            "tool": "Pure-Python deterministic WAV synth + Unity 6000.3.22f1 importer/builder",
            "scriptsSha256": blender_hashes, "contentScriptsSha256": content_hashes,
            "runtimeSha256": runtime_hashes, "editorSha256": editor_hashes,
            "contentBuildLog": "docs/real-hardware/phase4/content-build-log.txt",
            "contentBuildLogSha256": sha256(os.path.join(P4, "content-build-log.txt")),
            "previewCaptureLog": "docs/real-hardware/phase4/preview-capture-log.txt",
            "previewCaptureLogSha256": sha256(preview_path) if os.path.exists(preview_path) else None,
            "builder": "RocketGame.Editor.Phase4ContentBuilder.BatchPhase4AssetsOnly",
            "audioGenerator": "python Tools/RealHardware/build_phase4_audio.py",
            "previewCapture": "RocketGame.Editor.Phase4PreviewCapture.CapturePhase4Previews (Unity graphics-enabled batch, no -nographics)",
        },
        "artifact": audio_rec,
        "configWiring": config_wiring,
        "previews": previews,
        "manifestAudioEntry": "audio.ui_pickup",
        "license": {
            "newThirdPartyAssets": [],
            "notes": "audio.ui_pickup is an original procedural chime synthesized by project-owned script build_phase4_audio.py (22.05 kHz/16-bit/mono, no third-party samples). Stage configs only add the optional PickupClip reference; prior Desert/Phase 1-3 assets and audio wiring are preserved.",
        },
    }

    provenance_paths = []
    stage_scope = {}
    for key, cfg in STAGES.items():
        title = cfg["title"]
        content = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", title)
        src_blend = os.path.join(r"D:\RocketHardware\source", title, "CashCore.blend")
        if not os.path.exists(src_blend):
            raise RuntimeError("Missing CashCore source blend: " + src_blend)
        blender_stats = json.load(open(os.path.join(P4, f"blender-mesh-stats-{key}.json"), encoding="utf-8"))
        b = blender_stats["CashCore"]
        b_mesh = b["meshes"][0]
        if b_mesh["object"] != "BonusCashCore":
            raise RuntimeError(f"{key}: unexpected CashCore blend mesh object {b_mesh['object']}")
        lod_stats = json.load(open(os.path.join(P4, f"lod-mesh-stats-{key}.json"), encoding="utf-8"))
        ls = lod_stats["CashCore"]
        if ls.get("lods") and len(ls["lods"]) != 1:
            raise RuntimeError(f"{key}: expected exactly LOD1 in lod stats, found {len(ls['lods'])}")

        mat_guids = {}
        materials_meta = {}
        for mat_file in sorted(os.listdir(os.path.join(content, "Materials"))):
            if not mat_file.endswith(".mat"):
                continue
            mat_path = os.path.join(content, "Materials", mat_file)
            mat_guids[guid_of(mat_path + ".meta")] = os.path.splitext(mat_file)[0]
        um = unity_models[key]
        prefab_path = os.path.join(ROOT, um["prefabPath"])
        prefab_scan = scan_prefab(prefab_path, mat_guids)
        if prefab_scan["hasCollider"]:
            raise RuntimeError("CashCore prefab has collider: " + um["prefabPath"])
        if prefab_scan["lodLevels"] != 2:
            raise RuntimeError(f"{key}: CashCore prefab LOD count {prefab_scan['lodLevels']} != 2")
        if sorted(prefab_scan["materials"]) != CORE_MATERIALS:
            raise RuntimeError(f"{key}: CashCore materials {prefab_scan['materials']} != {CORE_MATERIALS}")
        for mname in CORE_MATERIALS:
            mpath = os.path.join(content, "Materials", mname + ".mat")
            if not os.path.exists(mpath):
                raise RuntimeError(f"{key}: missing CashCore material {mpath}")
            features = parse_material_features(read(mpath))
            if mname == "Core_Emit":
                if not features["emissionEnabled"] or features["emissionMaxChannel"] < 0.5:
                    raise RuntimeError(f"{key}: Core_Emit emission missing/too weak")
                if features["emissionMaxChannel"] > 8.0:
                    raise RuntimeError(f"{key}: Core_Emit emission clips white (max {features['emissionMaxChannel']})")
                if features["emissionChromaticSpread"] < 0.1:
                    raise RuntimeError(f"{key}: Core_Emit emission is not chromatic")
            materials_meta[mname] = {
                "asset": rel(mpath), "guid": guid_of(mpath + ".meta"), "sha256": sha256(mpath), **features,
            }

        fbx = os.path.join(content, "Models", "Props", "CashCore.fbx")
        fbx_guid = guid_of(fbx + ".meta")
        lod_files = []
        for entry in ls.get("lods", []):
            lod_path = os.path.join(ROOT, entry["path"])
            lod_files.append({
                "level": entry["level"], "fbx": entry["path"], "fbxSha256": sha256(lod_path),
                "fbxGuid": guid_of(lod_path + ".meta"), "triangles": entry["triangles"],
                "vertices": entry["vertices"], "materials": entry["materials"],
                "budget": entry.get("budget"), "shadows": entry.get("shadows"),
            })
        if len(lod_files) != 1 or lod_files[0]["level"] != 1:
            raise RuntimeError(f"{key}: expected exactly one LOD1 FBX stat")
        lod_tris = [um["lods"][0]["triangles"]] + [l["triangles"] for l in lod_files]
        unity_lod_tris = [l["triangles"] for l in um["lods"]]
        if unity_lod_tris != lod_tris:
            raise RuntimeError(f"{key}: Unity LOD tris {unity_lod_tris} != source LOD tris {lod_tris}")
        if unity_lod_tris[0] > PICKUP_BUDGET["lod0_tris"] or unity_lod_tris[1] > PICKUP_BUDGET["lod1_tris"]:
            raise RuntimeError(f"{key}: CashCore LOD tris {unity_lod_tris} exceed pickup budget")
        model = {
            "entry": cfg["entry"], "category": "pickup",
            "modelFbx": rel(fbx), "fbxSha256": sha256(fbx), "fbxGuid": fbx_guid,
            "sourceBlend": src_blend.replace("\\", "/"), "sourceBlendSha256": sha256(src_blend),
            "triangles": b_mesh["triangles"], "vertices": b_mesh["vertices"], "sourceMaterials": b_mesh["materials"],
            "blenderBounds": b_mesh.get("blenderBounds"),
            "lodTris": lod_tris, "lodFiles": lod_files,
            "unityLodTris": unity_lod_tris,
            "unityLodMaterialSlots": [l["materialSlots"] for l in um["lods"]],
            "unityLodMaterials": [l["materials"] for l in um["lods"]],
            "unityBoundsCenter": um["boundsCenter"], "unityBoundsSize": um["boundsSize"],
            "unityBoundsMin": um["boundsMin"], "unityBoundsMax": um["boundsMax"],
            "prefab": um["prefabPath"], "prefabGuid": guid_of(prefab_path + ".meta"), "prefabSha256": sha256(prefab_path),
            "lodLevels": prefab_scan["lodLevels"], "hasLodGroup": prefab_scan["hasLodGroup"],
            "meshSubassets": prefab_scan["meshSubassets"], "materialSlots": prefab_scan["materialSlots"],
            "materialSlotCounts": prefab_scan["materialSlotCounts"], "materials": prefab_scan["materials"],
            "shadowCastFlags": prefab_scan["shadowCastFlags"],
            "containsCollider": prefab_scan["hasCollider"],
            "license": "Project-owned original Blender-authored mesh generated by project scripts (phase4_cash_core_lib.py); reuses license-cleared Resources/Surfaces PBR textures / URP Lit via stage palette; no third-party assets",
        }

        overlay_stats = unity_overlays[key]
        overlay_path = os.path.join(ROOT, overlay_stats["overlayPath"])
        if overlay_stats["overlayPath"] != cfg["overlay"]:
            raise RuntimeError(f"{key}: overlay stats path {overlay_stats['overlayPath']} != {cfg['overlay']}")
        overlay_txt = read(overlay_path)
        presenter_guids = {}
        for field in ("targetPrefab", "debrisPrefab"):
            m = re.search(field + r": \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt)
            presenter_guids[field] = m.group(1) if m else None
        m_core = re.search(r"hardwareCore: \{fileID: (\d+)\}", overlay_txt)
        hardware_core_id = m_core.group(1) if m_core else None
        anchor_re = re.search(r"--- !u!1 &" + re.escape(hardware_core_id or "___") + r"(?: stripped)?\nGameObject:\n((?:  .*\n)+)", overlay_txt)
        anchor_guid = None
        if anchor_re:
            gm = re.search(r"m_CorrespondingSourceObject: \{fileID: \d+, guid: ([0-9a-f]{32})", anchor_re.group(1))
            anchor_guid = gm.group(1) if gm else None
        stripped_anchor = anchor_re is not None
        presenter_script_guid = guid_of(os.path.join(ROOT, "Assets", "Game", "Core", "StageHardwarePresenter.cs.meta"))
        p3_overlay = phase3_overlays[key]
        base = PHASE3_OVERLAY_BASE[key]
        names = list(overlay_stats.get("childNames", []))
        phase3_preserved = (
            overlay_stats["childCount"] == base["children"] + 1
            and names.count("CashCore") == 1 and names[-1] == "CashCore"
            and overlay_stats["movingHazardChildren"] == base["moving"]
            and overlay_stats["detailsChildren"] == base["details"]
            and names == list(p3_overlay.get("childNames", []))
        )
        overlay = {
            "prefab": overlay_stats["overlayPath"], "prefabGuid": guid_of(overlay_path + ".meta"),
            "prefabSha256": sha256(overlay_path), "colliderFree": "Collider:" not in overlay_txt,
            "childCount": overlay_stats["childCount"],
            "movingHazardChildren": overlay_stats["movingHazardChildren"],
            "detailsChildren": overlay_stats["detailsChildren"],
            "childNames": overlay_stats.get("childNames", []),
            "phase3ChildCount": p3_overlay["childCount"],
            "phase3ChildrenPreservedPlusCashCore": phase3_preserved,
            "presenter": {
                **presenter_guids, "scriptGuid": presenter_script_guid,
                "scriptGuidMatches": bool(re.search(r"m_Script: \{fileID: \d+, guid: " + presenter_script_guid, overlay_txt)),
                "hardwareCoreFileId": hardware_core_id, "hardwareCoreIsLocalObject": bool(hardware_core_id and stripped_anchor),
                "hardwareCoreIsCashCoreInstance": anchor_guid == model["prefabGuid"],
            },
            "cashCoreChild": {
                "name": "CashCore",
                "prefabPath": overlay_stats["cashCorePrefabPath"], "prefabGuid": overlay_stats["cashCorePrefabGuid"],
                "localPosition": overlay_stats["cashCoreLocalPosition"], "scale": overlay_stats["cashCoreScale"],
                "legacyCoreCenter": overlay_stats["legacyCoreCenter"], "legacyCoreSize": overlay_stats["legacyCoreSize"],
                "fittedCenter": overlay_stats["cashCoreFittedCenter"], "fittedSize": overlay_stats["cashCoreFittedSize"],
                "fittedCenterErr": overlay_stats["fittedCenterErr"],
                "coversLegacyXZ": overlay_stats["cashCoreFittedSize"][0] >= overlay_stats["legacyCoreSize"][0] - 0.05
                and overlay_stats["cashCoreFittedSize"][2] >= overlay_stats["legacyCoreSize"][2] - 0.05,
                "hardwareCoreLocalRef": overlay_stats["hardwareCoreLocalRef"],
            },
        }
        if anchor_guid != model["prefabGuid"] or not stripped_anchor:
            raise RuntimeError(f"{key}: presenter hardwareCore does not resolve to the CashCore prefab instance root (anchor guid {anchor_guid})")
        if overlay_stats["cashCorePrefabGuid"] != model["prefabGuid"]:
            raise RuntimeError(f"{key}: CashCore child prefab guid mismatch")
        if not overlay["cashCoreChild"]["coversLegacyXZ"]:
            raise RuntimeError(f"{key}: hardware CashCore does not cover legacy reward glow bounds")

        config_path = os.path.join(ROOT, cfg["config"])
        config_txt = read(config_path)
        fields = parse_config(config_txt)
        wired = {
            "config": cfg["config"], "configSha256": sha256(config_path),
            "environmentHardwareGuid": fields.get("environmentHardwareGuid"),
            "overlayGuid": overlay["prefabGuid"], "overlaySha256": sha256(overlay_path),
            "pickupClipGuid": fields.get("PickupClipGuid"), "pickupClipAsset": PICKUP_WAV,
            "pickupClipMatchesShared": fields.get("PickupClipGuid") == audio_guid and not fields.get("PickupClipNull"),
            "rocketPrefabGuids": fields["rocketGuids"], "launcherPrefabGuids": fields["launcherGuids"],
            "ambientLoopGuid": fields["AmbientLoopGuid"], "victoryCueGuid": fields["VictoryCueGuid"],
            "victoryCuePreserved": (not fields["VictoryCueNull"]) and fields["VictoryCueGuid"] != fields["AmbientLoopGuid"],
        }
        if fields.get("environmentHardwareGuid") != overlay["prefabGuid"]:
            raise RuntimeError(f"{key}: config EnvironmentHardware guid mismatch")
        if len(fields["rocketGuids"]) != 4 or len(fields["launcherGuids"]) != 4:
            raise RuntimeError(f"{key}: config rocket/launcher model arrays changed")
        if not wired["victoryCuePreserved"]:
            raise RuntimeError(f"{key}: config VictoryCue missing or equal to AmbientLoop")
        if not wired["pickupClipMatchesShared"]:
            raise RuntimeError(f"{key}: config PickupClip does not match shared pickup audio")

        provenance = {
            "phase": "4", "stage": key, "stageKey": cfg["stageKey"], "stageTitle": title, "generated": GEN_DATE,
            "scope": f"{title} Phase 4 authored Bonus Cash Core pickup variant + Stage{cfg['stageId'] + 1:02d} overlay/presenter integration (legacy Cash Core visuals retired; pickup radius/transform preserved)",
            "pipeline": {
                "tool": "Blender 4.5.9 LTS (portable, headless)",
                "binary": r"D:\Tools\blender-4.5.9-windows-x64\blender.exe", "zipSha256": p2.BLENDER_ZIP_SHA,
                "sourceBlendDir": os.path.dirname(src_blend).replace("\\", "/"),
                "exportDir": rel(os.path.join(content, "Models", "Props")),
                "scriptsSha256": blender_hashes, "contentScriptsSha256": content_hashes,
                "runtimeSha256": runtime_hashes, "editorSha256": editor_hashes,
                "blenderMeshStats": f"docs/real-hardware/phase4/blender-mesh-stats-{key}.json",
                "blenderMeshStatsSha256": sha256(os.path.join(P4, f"blender-mesh-stats-{key}.json")),
                "lodMeshStats": f"docs/real-hardware/phase4/lod-mesh-stats-{key}.json",
                "lodMeshStatsSha256": sha256(os.path.join(P4, f"lod-mesh-stats-{key}.json")),
                "unityMeshStats": "docs/real-hardware/phase4/unity-mesh-stats.json",
                "unityMeshStatsSha256": unity_stats_sha,
                "blenderBuildLog": "docs/real-hardware/phase4/blender-build-cores.log",
                "blenderBuildLogSha256": sha256(os.path.join(P4, "blender-build-cores.log")),
                "blenderStatsLog": "docs/real-hardware/phase4/blender-stats.log",
                "blenderStatsLogSha256": sha256(os.path.join(P4, "blender-stats.log")),
                "blenderLodsLog": "docs/real-hardware/phase4/blender-lods.log",
                "blenderLodsLogSha256": sha256(os.path.join(P4, "blender-lods.log")),
                "unityBuildLog": "docs/real-hardware/phase4/unity-build-log.txt",
                "unityBuildLogSha256": sha256(os.path.join(P4, "unity-build-log.txt")),
                "lodGenerator": "Tools/RealHardware/blender/build_phase4_lods.py",
                "authoringScript": "Tools/RealHardware/blender/build_phase4_cash_cores.py",
                "builder": "RocketGame.Editor.HardwareBuilder.BuildPhase4CashCores",
            },
            "license": {
                "newThirdPartyAssets": [],
                "notes": "Original Blender-authored Cash Core variant generated by project-owned phase4_cash_core_lib.py; materials reuse license-cleared Resources/Surfaces PBR sets and URP Lit emissive parameters; no third-party meshes, textures, audio or paid packs.",
            },
            "materials": dict(sorted(materials_meta.items())),
            "models": {"CashCore": model},
            "overlay": overlay,
            "stageWiring": wired,
            "sharedArtifacts": {"provenance": shared_prov_rel, "audioEntry": "audio.ui_pickup", "pickupClipGuid": audio_guid},
        }
        prov_rel = f"docs/real-hardware/phase4/provenance-{key}.json"
        with open(os.path.join(ROOT, prov_rel), "w", encoding="utf-8") as f:
            json.dump(provenance, f, indent=2)
        provenance_paths.append(prov_rel)

        # Manifest entry for this stage's Cash Core
        entry = by_id.get(cfg["entry"])
        if entry is None:
            raise RuntimeError("Manifest Phase 4 entry missing: " + cfg["entry"])
        if entry.get("budget") != PICKUP_BUDGET:
            raise RuntimeError(f"{cfg['entry']}: manifest budget {entry.get('budget')} differs from canonical pickup budget {PICKUP_BUDGET}")
        entry["status"] = "implemented_phase4"
        entry["hardwareBindings"] = [{
            "prefab": model["prefab"], "prefabGuid": model["prefabGuid"],
            "meshSubassets": model["meshSubassets"], "materials": model["materials"],
            "lodLevels": model["lodLevels"], "model": "CashCore", "category": "pickup",
            "triangles": model["unityLodTris"], "materialSlots": model["unityLodMaterialSlots"],
        }]
        entry["provenance"] = prov_rel
        entry.pop("artifacts", None)
        entry["pickupPlacement"] = {
            "childName": "CashCore", "overlay": overlay["prefab"],
            "legacyCoreCenter": overlay["cashCoreChild"]["legacyCoreCenter"],
            "legacyCoreSize": overlay["cashCoreChild"]["legacyCoreSize"],
            "localPosition": overlay["cashCoreChild"]["localPosition"], "scale": overlay["cashCoreChild"]["scale"],
            "fittedSize": overlay["cashCoreChild"]["fittedSize"],
            "note": "Legacy world.CashCore transform/scale and pickup radius (2 * localScale.x + 0.72) are untouched; only legacy Cash Core renderers are hidden by StageHardwarePresenter once hardwareCore is wired.",
        }
        entry["audioEntry"] = "audio.ui_pickup"
        entry["legacy_exemption"] = None

        stage_scope[cfg["stageKey"]] = {
            "required": 1, "implemented": 1, "entry": cfg["entry"], "provenance": prov_rel,
            "prefab": model["prefab"], "prefabGuid": model["prefabGuid"],
            "overlay": overlay["prefab"], "overlayGuid": overlay["prefabGuid"],
            "config": cfg["config"],
        }

    with open(shared_path, "w", encoding="utf-8") as f:
        json.dump(shared_provenance, f, indent=2)

    # Shared audio manifest entry
    audio_entry = by_id.get("audio.ui_pickup")
    if audio_entry is None:
        raise RuntimeError("Manifest audio.ui_pickup entry missing")
    audio_entry["status"] = "implemented_phase4"
    audio_entry["artifacts"] = [dict(audio_rec)]
    audio_entry["hardwareBindings"] = []
    audio_entry["provenance"] = shared_prov_rel
    audio_entry["wiredConfigs"] = CONFIG_PATHS
    audio_entry["playbackHook"] = audio_rec["playbackHook"]
    audio_entry["audibleVerification"] = audio_rec["audibleVerification"]
    audio_entry["legacy_exemption"] = None

    # ---------------- Phase 4 scope + unified summary
    p4_entries = [a for a in manifest["assets"] if isinstance(a.get("phase"), str) and a.get("phase") == "4"]
    impl_p4 = [a for a in p4_entries if a.get("status") == "implemented_phase4"]
    pending_p4 = [a["id"] for a in p4_entries if a.get("status") != "implemented_phase4"]
    impl_hw = sum(1 for a in p4_entries if a.get("status") == "implemented_phase4" and a.get("hardwareBindings"))
    impl_art = sum(1 for a in p4_entries if a.get("status") == "implemented_phase4" and a.get("artifacts"))
    manifest["phase4_scope"] = {
        "required": len(p4_entries), "implemented_hardware": impl_hw, "implemented_artifacts": impl_art,
        "implemented_total": len(impl_p4), "pending": pending_p4, "stages": stage_scope,
        "provenance": provenance_paths + [shared_prov_rel],
        "sharedProvenance": shared_prov_rel,
        "unityMeshStats": "docs/real-hardware/phase4/unity-mesh-stats.json",
        "budgetAmendments": [],
        "note": "Phase 4 covers 3 authored Bonus Cash Core pickup variants (Arctic / Volcanic / Megapolis; 2 LODs <=8000/1500 tris, 3 material slots, shadow_lod_max 0) + 1 shared original pickup chime (audio.ui_pickup) wired via StageDefinition.PickupClip on all four stage configs and fired once per CashCore pickup. All 94 manifest entries are now implemented with zero legacy_placeholder entries; Phase 5 hardening/final Gate 5 remains.",
    }
    all_impl = [a for a in manifest["assets"] if str(a.get("status", "")).startswith("implemented_")]
    legacy_remaining = sum(1 for a in manifest["assets"] if a.get("status") == "legacy_placeholder")
    manifest["scopeSummary"] = {
        "total": len(manifest["assets"]), "implemented_total": len(all_impl),
        "phase0_5_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase0.5"),
        "phase1_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase1"),
        "phase2_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase2"),
        "phase3_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase3"),
        "phase4_implemented": len(impl_p4),
        "legacy_remaining": legacy_remaining,
        "note": "Phase 0.5 (Desert, 30) + Phase 1 (vehicles/exhaust, 27) + Phase 2 (targets/beacons/debris, 6) + Phase 3 (world landmarks, hazards, environments, FX/audio/thumbnails, 27) + Phase 4 (Cash Core variants + shared pickup chime, 4) implemented = 94/94; zero legacy_placeholder entries remain. Phase 5 hardening / final Gate 5 / human sign-off pending.",
    }
    manifest["status"] = "phase4-complete-awaiting-gate4"
    manifest["generated"] = GEN_DATE
    json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), indent=2)
    print(f"Phase 4 provenance written for {len(STAGES)} stages + shared audio; implemented {len(impl_p4)} of {len(p4_entries)} phase-4 entries (hardware={impl_hw}, artifacts={impl_art})")
    print("pending:", ", ".join(pending_p4) or "(none)")
    print("total implemented:", len(all_impl), "legacy remaining:", legacy_remaining)


if __name__ == "__main__":
    main()
