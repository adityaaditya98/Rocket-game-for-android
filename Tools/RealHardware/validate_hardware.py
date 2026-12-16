"""Phase-aware hardware/art/audio validator for the Rocket Arcade Real Hardware Upgrade.

Compliance is derived from the per-entry budgets and implementation bindings in manifest.draft.json
and verified against actual prefab meshes/materials, LOD groups, provenance hashes and artifact files.
Default: validates all implemented Phase 0.5 items and reports any pending Phase 0.5 scope.
--gate 0.5: additionally fails unless every Phase 0.5 entry is implemented and verified (final Gate 0.5 mode).
"""
import argparse
import glob
import hashlib
import json
import os
import re
import struct
import sys
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_phase2_artifacts as p2  # noqa: E402  (reuses sha256/guid_of/shadow_lod_policy helpers)
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P05 = os.path.join(DOCS, "phase0.5")
CONTENT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert")
PREFABS = os.path.join(CONTENT, "Prefabs")
P1 = os.path.join(DOCS, "phase1")
P2 = os.path.join(DOCS, "phase2")
P3 = os.path.join(DOCS, "phase3")
P4 = os.path.join(DOCS, "phase4")
P5 = os.path.join(DOCS, "phase5")
FINAL_MANIFEST_STATUS = "phase5-release-candidate-awaiting-gate5"
CONTENT3 = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware")
REPORT = os.path.join(P05, "validation-report.txt")
P1_STAGES = {
    "arctic": {"title": "Arctic", "stageKey": "arctic_harbor", "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
               "rocketEntry": "rocket.arctic_harbor.frost_pike.t", "launcherEntry": "launcher.arctic_harbor.t",
               "rocketPrefix": "FrostPike", "launcherPrefix": "ArcticLauncher",
               "fxEntry": "fx.exhaust.arctic_harbor", "fxArtifacts": ["ArcticExhaust.png", "ArcticLaunchVapor.png"]},
    "volcanic": {"title": "Volcanic", "stageKey": "volcanic_canyon", "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
                 "rocketEntry": "rocket.volcanic_canyon.cinder_hauler.t", "launcherEntry": "launcher.volcanic_canyon.t",
                 "rocketPrefix": "CinderHauler", "launcherPrefix": "VolcanicLauncher",
                 "fxEntry": "fx.exhaust.volcanic_canyon", "fxArtifacts": ["VolcanicExhaust.png"]},
    "megapolis": {"title": "Megapolis", "stageKey": "megapolis_atoll", "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
                  "rocketEntry": "rocket.megapolis_atoll.skyline_dart.t", "launcherEntry": "launcher.megapolis_atoll.t",
                  "rocketPrefix": "SkylineDart", "launcherPrefix": "MegapolisLauncher",
                  "fxEntry": "fx.exhaust.megapolis_atoll", "fxArtifacts": ["MegapolisIonExhaust.png"]},
}
# Approved manifest membership is fixed independently of mutable phase counters/scope summaries.
PHASE05_IDS = [
    "rocket.desert_outpost.dune_runner.t0", "rocket.desert_outpost.dune_runner.t1",
    "rocket.desert_outpost.dune_runner.t2", "rocket.desert_outpost.dune_runner.t3",
    "launcher.desert_outpost.t0", "launcher.desert_outpost.t1", "launcher.desert_outpost.t2", "launcher.desert_outpost.t3",
    "target.desert_outpost.coastal_command_ship",
    "landmark.desert.sea_stacks", "landmark.desert.sandstone_arches", "landmark.desert.rock_needle",
    "landmark.desert.shipwrecks", "landmark.desert.rock_teeth", "landmark.desert.survey_arch", "landmark.desert.launch_site",
    "pickup.cash_core.desert_outpost", "pickup.target_beacon.desert_outpost",
    "fx.exhaust.desert_outpost", "fx.launch_burst.desert_outpost", "fx.destruction.desert_outpost",
    "fx.water_splash", "fx.impact_explosion",
    "audio.engine_rocket", "audio.launch_servo", "audio.impact_explosion", "audio.ambience.desert_outpost",
    "ui.upgrade_cards", "ui.shop_items", "ui.map_thumbnail.desert_outpost",
]


def _phase1_ids():
    ids = []
    for cfg in P1_STAGES.values():
        ids += [cfg["rocketEntry"] + str(t) for t in range(4)]
        ids += [cfg["launcherEntry"] + str(t) for t in range(4)]
        ids.append(cfg["fxEntry"])
    return ids


PHASE1_IDS = _phase1_ids()

P2_STAGES = {
    "arctic": {"title": "Arctic", "stageKey": "arctic_harbor", "stageId": 1,
               "targetModel": "IceboundFortress", "debrisModel": "IceboundFortressDebris",
               "targetEntry": "target.arctic_harbor.icebound_fortress", "beaconEntry": "pickup.target_beacon.arctic_harbor",
               "beaconMaterial": "Emit_Gold", "beaconColor": "gold", "forbiddenMaterials": [],
               "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset"},
    "volcanic": {"title": "Volcanic", "stageKey": "volcanic_canyon", "stageId": 2,
                 "targetModel": "MagmaStronghold", "debrisModel": "MagmaStrongholdDebris",
                 "targetEntry": "target.volcanic_canyon.magma_stronghold", "beaconEntry": "pickup.target_beacon.volcanic_canyon",
                 "beaconMaterial": "Emit_CyanWhite", "beaconColor": "cyan-white", "forbiddenMaterials": ["Emit_Gold"],
                 "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset"},
    "megapolis": {"title": "Megapolis", "stageKey": "megapolis_atoll", "stageId": 3,
                  "targetModel": "OffshoreCommandCitadel", "debrisModel": "OffshoreCommandCitadelDebris",
                  "targetEntry": "target.megapolis_atoll.offshore_command_citadel", "beaconEntry": "pickup.target_beacon.megapolis_atoll",
                  "beaconMaterial": "Emit_Gold", "beaconColor": "gold", "forbiddenMaterials": [],
                  "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset"},
}
PHASE2_IDS = [cfg["targetEntry"] for cfg in P2_STAGES.values()] + [cfg["beaconEntry"] for cfg in P2_STAGES.values()]

P3_STAGES = {
    "arctic": {
        "title": "Arctic", "stageKey": "arctic_harbor", "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
        "catalogEntry": "Stage02_ArcticHarbor", "required": 10, "hardwareEntries": 7, "artifactEntries": 3,
        "ambience": "ambience_arctic_harbor.wav", "audioEntry": "audio.ambience.arctic_harbor",
        "fxEntry": "fx.ice_calving", "fxTextures": ["IceCrack.png", "IceDust.png", "IceSpray.png"],
        "thumbEntry": "ui.map_thumbnail.arctic_harbor",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage02_ArcticHarbor.png",
        "preview": "docs/real-hardware/phase3/preview-arctic-thumbnail.png",
        "entries": [
            "landmark.arctic.ice_needles", "landmark.arctic.iceberg_slalom", "landmark.arctic.calving_arch",
            "landmark.arctic.frozen_trawler", "landmark.arctic.twin_bergs", "landmark.arctic.guide_buoys",
            "landmark.arctic.environment", "fx.ice_calving", "audio.ambience.arctic_harbor", "ui.map_thumbnail.arctic_harbor",
        ],
    },
    "volcanic": {
        "title": "Volcanic", "stageKey": "volcanic_canyon", "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
        "catalogEntry": "Stage03_VolcanicCanyon", "required": 8, "hardwareEntries": 5, "artifactEntries": 3,
        "ambience": "ambience_volcanic_canyon.wav", "audioEntry": "audio.ambience.volcanic_canyon",
        "fxEntry": "fx.lava_geyser", "fxTextures": ["GeyserSteam.png", "GeyserLava.png", "GeyserEmber.png"],
        "thumbEntry": "ui.map_thumbnail.volcanic_canyon",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage03_VolcanicCanyon.png",
        "preview": "docs/real-hardware/phase3/preview-volcanic-thumbnail.png",
        "entries": [
            "landmark.volcanic.basalt_arches", "landmark.volcanic.basalt_teeth", "landmark.volcanic.plug_tunnel",
            "landmark.volcanic.geysers", "landmark.volcanic.launch_env", "fx.lava_geyser",
            "audio.ambience.volcanic_canyon", "ui.map_thumbnail.volcanic_canyon",
        ],
    },
    "megapolis": {
        "title": "Megapolis", "stageKey": "megapolis_atoll", "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
        "catalogEntry": "Stage04_MegapolisAtoll", "required": 9, "hardwareEntries": 7, "artifactEntries": 2,
        "ambience": "ambience_megapolis_atoll.wav", "audioEntry": "audio.ambience.megapolis_atoll",
        "fxEntry": None, "fxTextures": [],
        "thumbEntry": "ui.map_thumbnail.megapolis_atoll",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage04_MegapolisAtoll.png",
        "preview": "docs/real-hardware/phase3/preview-megapolis-thumbnail.png",
        "entries": [
            "landmark.megapolis.cargo_dock", "landmark.megapolis.bridge_decks", "landmark.megapolis.skyline",
            "landmark.megapolis.skybridges", "landmark.megapolis.airship", "landmark.megapolis.maglev",
            "landmark.megapolis.launch_env", "audio.ambience.megapolis_atoll", "ui.map_thumbnail.megapolis_atoll",
        ],
    },
}
PHASE3_IDS = [eid for cfg in P3_STAGES.values() for eid in cfg["entries"]]
PHASE4_IDS = [
    "pickup.cash_core.arctic_harbor", "pickup.cash_core.volcanic_canyon", "pickup.cash_core.megapolis_atoll",
    "audio.ui_pickup",
]
# Phase 4 canonical pickup budget (per manifest entry budgets for pickup class entries).
P4_PICKUP_BUDGET = {
    "lods": 2, "lod0_tris": 8000, "lod1_tris": 1500, "lod2_tris": 0,
    "materials_max": 3, "primary_texture_px": 1024, "shadow_lod_max": 0,
}
P4_CORE_MATERIALS = ["Core_Dark", "Core_Emit", "Core_Gold"]
P4_AUDIO_PATH = "Assets/Game/Content/Hardware/Shared/Audio/ui_pickup.wav"
P4_CONFIGS = [
    "Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset",
    "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
    "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
    "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
]
P4_STAGES = {
    "arctic": {
        "title": "Arctic", "stageKey": "arctic_harbor", "stageId": 1,
        "entry": "pickup.cash_core.arctic_harbor",
        "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
        "overlay": "Assets/Game/Content/Hardware/Arctic/Prefabs/Environment/ArcticHardwareOverlay.prefab",
        "prefab": "Assets/Game/Content/Hardware/Arctic/Prefabs/World/CashCore.prefab",
        "phase3Children": 42, "moving": 0, "details": 2, "legacyCenter": [5.0, 43.0, 1458.0],
    },
    "volcanic": {
        "title": "Volcanic", "stageKey": "volcanic_canyon", "stageId": 2,
        "entry": "pickup.cash_core.volcanic_canyon",
        "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
        "overlay": "Assets/Game/Content/Hardware/Volcanic/Prefabs/Environment/VolcanicHardwareOverlay.prefab",
        "prefab": "Assets/Game/Content/Hardware/Volcanic/Prefabs/World/CashCore.prefab",
        "phase3Children": 66, "moving": 3, "details": 0, "legacyCenter": [0.0, 24.0, 2060.0],
    },
    "megapolis": {
        "title": "Megapolis", "stageKey": "megapolis_atoll", "stageId": 3,
        "entry": "pickup.cash_core.megapolis_atoll",
        "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
        "overlay": "Assets/Game/Content/Hardware/Megapolis/Prefabs/Environment/MegapolisHardwareOverlay.prefab",
        "prefab": "Assets/Game/Content/Hardware/Megapolis/Prefabs/World/CashCore.prefab",
        "phase3Children": 331, "moving": 2, "details": 0, "legacyCenter": [0.0, 90.0, 4420.0],
    },
}
# Phase 3 entry budgets (per-entry manifest values; hero=3 LODs/45k/12k/3k/4 mats, mid=2 LODs/20k/5k/3 mats, repeat=2 LODs/8k/2k/2 mats).
P3_BUDGET_PROFILES = {
    "hero": {"lods": 3, "lod0_tris": 45000, "lod1_tris": 12000, "lod2_tris": 3000, "materials_max": 4, "primary_texture_px": 2048, "shadow_lod_max": 1},
    "mid": {"lods": 2, "lod0_tris": 20000, "lod1_tris": 5000, "lod2_tris": 0, "materials_max": 3, "primary_texture_px": 1024, "shadow_lod_max": 1},
    "repeat": {"lods": 2, "lod0_tris": 8000, "lod1_tris": 2000, "lod2_tris": 0, "materials_max": 2, "primary_texture_px": 1024, "shadow_lod_max": 0},
}
P3_ENTRY_PROFILE = {
    "landmark.arctic.ice_needles": "hero", "landmark.arctic.iceberg_slalom": "hero", "landmark.arctic.calving_arch": "hero",
    "landmark.arctic.frozen_trawler": "mid", "landmark.arctic.twin_bergs": "hero", "landmark.arctic.guide_buoys": "repeat",
    "landmark.arctic.environment": "hero",
    "landmark.volcanic.basalt_arches": "hero", "landmark.volcanic.basalt_teeth": "mid", "landmark.volcanic.plug_tunnel": "hero",
    "landmark.volcanic.geysers": "repeat", "landmark.volcanic.launch_env": "hero",
    "landmark.megapolis.cargo_dock": "hero", "landmark.megapolis.bridge_decks": "mid", "landmark.megapolis.skyline": "hero",
    "landmark.megapolis.skybridges": "hero", "landmark.megapolis.airship": "hero", "landmark.megapolis.maglev": "hero",
    "landmark.megapolis.launch_env": "hero",
}

lines = []
failures = []


def out(msg):
    lines.append(msg)
    print(msg)


def fail(msg):
    failures.append(msg)
    out("FAIL " + msg)


def ok(msg):
    out("PASS " + msg)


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


def png_dims(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", head[16:24])


def verify_artifact_record(label, item):
    path = item.get("path")
    if not path:
        fail(f"{label}: artifact record missing path")
        return None
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        fail(f"{label}: missing file {path}")
        return None
    if item.get("sha256") and sha256(full) != item["sha256"]:
        fail(f"{label}: sha256 mismatch {path}")
    if item.get("bytes") is not None and os.path.getsize(full) != item["bytes"]:
        fail(f"{label}: byte size mismatch {path}")
    if path.lower().endswith(".png"):
        dims = png_dims(full)
        if dims is None:
            fail(f"{label}: invalid PNG {path}")
        elif item.get("width") is not None and tuple(dims) != (item["width"], item["height"]):
            fail(f"{label}: PNG dimensions mismatch {path}: {dims} != {(item['width'], item['height'])}")
    if path.lower().endswith(".wav"):
        try:
            with wave.open(full, "rb") as w:
                if item.get("rate") is not None and w.getframerate() != item["rate"]:
                    fail(f"{label}: WAV rate mismatch {path}")
                if item.get("channels") is not None and w.getnchannels() != item["channels"]:
                    fail(f"{label}: WAV channels mismatch {path}")
                if item.get("bits") is not None and w.getsampwidth() * 8 != item["bits"]:
                    fail(f"{label}: WAV bit depth mismatch {path}")
        except Exception as exc:
            fail(f"{label}: unreadable WAV {path}: {exc}")
    return full


def validate_manifest_membership(manifest):
    """Approved manifest membership is fixed independently of mutable phase counters: 94 entries total,
    30 canonical Phase 0.5 Desert IDs and 27 canonical Phase 1 IDs (4 rocket tiers + 4 launcher tiers +
    1 canonical exhaust per stage). Removed, reassigned, substituted or duplicate entries fail."""
    assets = manifest.get("assets", [])
    if manifest.get("assetCount") != 94 or len(assets) != 94:
        fail(f"Manifest asset count total={len(assets)} assetCount={manifest.get('assetCount')} differs from approved 94 entries")
    id_counts = {}
    for a in assets:
        aid = a.get("id")
        id_counts[aid] = id_counts.get(aid, 0) + 1
    for aid, cnt in id_counts.items():
        if cnt > 1:
            fail(f"Duplicate manifest asset id: {aid} (x{cnt})")
    for a in assets:
        phase = a.get("phase")
        if not isinstance(phase, str) or phase not in ("0.5", "1", "2", "3", "4"):
            fail(f"Manifest entry {a.get('id')} has non-canonical phase value {phase!r} (must be a string in 0.5/1/2/3/4)")
    by_id = {}
    for a in assets:
        by_id.setdefault(a.get("id"), a)
    exp05 = set(PHASE05_IDS)
    for aid in PHASE05_IDS:
        e = by_id.get(aid)
        if e is None:
            fail(f"Missing required Phase 0.5 manifest entry: {aid}")
        elif not isinstance(e.get("phase"), str) or e.get("phase") != "0.5":
            fail(f"Phase 0.5 entry {aid} has phase {e.get('phase')!r} (must remain string \"0.5\")")
    for a in assets:
        if a.get("phase") == "0.5" and a.get("id") not in exp05:
            fail(f"Unexpected Phase 0.5 manifest entry: {a.get('id')}")
    exp1 = set(PHASE1_IDS)
    for aid in PHASE1_IDS:
        e = by_id.get(aid)
        if e is None:
            fail(f"Missing required Phase 1 manifest entry: {aid}")
        elif not isinstance(e.get("phase"), str) or e.get("phase") != "1":
            fail(f"Phase 1 entry {aid} has phase {e.get('phase')!r} (must remain string \"1\")")
    for a in assets:
        if a.get("phase") == "1" and a.get("id") not in exp1:
            fail(f"Unexpected/substituted Phase 1 manifest entry: {a.get('id')}")
    exp2 = set(PHASE2_IDS)
    for aid in PHASE2_IDS:
        e = by_id.get(aid)
        if e is None:
            fail(f"Missing required Phase 2 manifest entry: {aid}")
        elif not isinstance(e.get("phase"), str) or e.get("phase") != "2":
            fail(f"Phase 2 entry {aid} has phase {e.get('phase')!r} (must remain string \"2\")")
    for a in assets:
        if a.get("phase") == "2" and a.get("id") not in exp2:
            fail(f"Unexpected/substituted Phase 2 manifest entry: {a.get('id')}")
    exp3 = set(PHASE3_IDS)
    for aid in PHASE3_IDS:
        e = by_id.get(aid)
        if e is None:
            fail(f"Missing required Phase 3 manifest entry: {aid}")
        elif not isinstance(e.get("phase"), str) or e.get("phase") != "3":
            fail(f"Phase 3 entry {aid} has phase {e.get('phase')!r} (must remain string \"3\")")
    for a in assets:
        if a.get("phase") == "3" and a.get("id") not in exp3:
            fail(f"Unexpected/substituted Phase 3 manifest entry: {a.get('id')}")
    exp4 = set(PHASE4_IDS)
    for aid in PHASE4_IDS:
        e = by_id.get(aid)
        if e is None:
            fail(f"Missing required Phase 4 manifest entry: {aid}")
        elif not isinstance(e.get("phase"), str) or e.get("phase") != "4":
            fail(f"Phase 4 entry {aid} has phase {e.get('phase')!r} (must remain string \"4\")")
    for a in assets:
        if a.get("phase") == "4" and a.get("id") not in exp4:
            fail(f"Unexpected/substituted Phase 4 manifest entry: {a.get('id')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", default=None, choices=["0.5", "1", "2", "3", "4", "5"])
    ap.add_argument("--stage", default=None, choices=["arctic", "volcanic", "megapolis"])
    ap.add_argument("--report", default=None)
    args = ap.parse_args()
    global REPORT
    if args.report:
        REPORT = args.report
    elif args.gate == "5":
        os.makedirs(P5, exist_ok=True)
        REPORT = os.path.join(P5, "validation-report-final.txt")
    elif args.gate == "4":
        REPORT = os.path.join(P4, "validation-report.txt")
    elif args.gate == "3":
        REPORT = os.path.join(P3, "validation-report.txt")
    elif args.gate == "2":
        REPORT = os.path.join(P2, "validation-report.txt")
    elif args.gate == "1":
        REPORT = os.path.join(P1, "validation-report.txt")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)

    manifest = json.load(open(os.path.join(DOCS, "manifest.draft.json"), encoding="utf-8"))
    membership_before = len(failures)
    validate_manifest_membership(manifest)
    if len(failures) == membership_before:
        ok("Manifest membership verified: 94 entries, 30 canonical Phase 0.5 IDs, 27 canonical Phase 1 IDs, 6 canonical Phase 2 IDs, 27 canonical Phase 3 IDs and 4 canonical Phase 4 IDs")
    prov = json.load(open(os.path.join(P05, "provenance-desert.json"), encoding="utf-8"))
    assets_by_id = {}

    # 1. Provenance integrity (FBX, source blends, LOD FBX, scripts, overlay)
    prov_ok = True
    for model, info in prov["assets"].items():
        fbx = os.path.join(ROOT, info["modelFbx"])
        if not os.path.exists(fbx) or sha256(fbx) != info["fbxSha256"]:
            fail("FBX hash mismatch/missing: " + info["modelFbx"]); prov_ok = False
        src = info.get("sourceBlend")
        if not src or not os.path.exists(src) or sha256(src) != info.get("sourceBlendSha256"):
            fail("source .blend missing/hash mismatch for " + model); prov_ok = False
        for lod in info.get("lodFiles", []):
            lod_path = os.path.join(ROOT, lod["fbx"])
            if not os.path.exists(lod_path) or sha256(lod_path) != lod["fbxSha256"]:
                fail("LOD FBX hash mismatch/missing: " + lod["fbx"]); prov_ok = False
    for script, digest in prov["pipeline"]["scriptsSha256"].items():
        p = os.path.join(ROOT, "Tools", "RealHardware", "blender", script)
        if not os.path.exists(p) or sha256(p) != digest:
            fail("Blender script hash mismatch: " + script); prov_ok = False
    for script, digest in prov.get("contentScriptsSha256", {}).items():
        p = os.path.join(ROOT, "Tools", "RealHardware", script)
        if not os.path.exists(p) or sha256(p) != digest:
            fail("Content script hash mismatch: " + script); prov_ok = False
    ov = prov["overlay"]
    ov_path = os.path.join(ROOT, ov["prefab"])
    if not os.path.exists(ov_path) or sha256(ov_path) != ov["prefabSha256"] or guid_of(ov_path + ".meta") != ov["prefabGuid"]:
        fail("Overlay prefab hash/guid mismatch"); prov_ok = False
    if prov_ok:
        ok("Provenance hashes match for %d FBX, %d LOD FBX, %d scripts and overlay prefab" % (
            len(prov["assets"]), sum(len(i.get("lodFiles", [])) for i in prov["assets"].values()),
            len(prov["pipeline"]["scriptsSha256"]) + len(prov.get("contentScriptsSha256", {}))))

    # 1b. UI art / FX / audio artifacts in provenance
    artifact_prov = {}
    for section in ("uiArt", "fx", "audio"):
        for name, item in prov.get(section, {}).items():
            if isinstance(item, dict) and "path" in item:
                artifact_prov[item["path"]] = item
                verify_artifact_record(section + "." + name, item)
    if not failures:
        ok("UI icon, thumbnail, VFX texture and audio artifact files verified")

    # 2. Manifest implementation entries + per-entry budgets vs actual prefab/assets
    allowed = set(prov.get("materials", {}).keys())
    prefab_name_to_guid = {}
    prefab_texts = {}
    for prefab in sorted(glob.glob(os.path.join(PREFABS, "**", "*.prefab"), recursive=True)):
        name = os.path.splitext(os.path.basename(prefab))[0]
        prefab_name_to_guid[name] = guid_of(prefab + ".meta")
        prefab_texts[name] = (prefab, read(prefab))
    model_by_prefab = {}
    for model, info in prov["assets"].items():
        for ppath in info["prefabs"]:
            model_by_prefab[ppath] = model

    bound_guids = {}
    prefab_failures_before = len(failures)
    for a in manifest["assets"]:
        if a.get("status") != "implemented_phase0.5":
            continue
        budget = a.get("budget", {})
        for b in a.get("hardwareBindings", []):
            bound_guids.setdefault(b["prefabGuid"], []).append((a["id"], b, budget))
        for art in a.get("artifacts", []):
            path = art.get("path")
            if not path:
                fail(a["id"] + ": artifact without path")
                continue
            full = verify_artifact_record("manifest " + a["id"], art)
            if full and path in artifact_prov:
                if art.get("sha256") and sha256(full) != artifact_prov[path].get("sha256"):
                    fail(a["id"] + ": artifact differs from provenance record: " + path)

    existing_prefab_guids = set(prefab_name_to_guid.values())
    for g, refs in bound_guids.items():
        if g not in existing_prefab_guids:
            fail("Manifest hardware binding references a prefab GUID that does not exist: %s (%s)" % (g, refs[0][0]))
    # Every non-overlay hardware prefab must be bound to a manifest entry.
    checked_prefabs = 0
    for name, (prefab_path, txt) in sorted(prefab_texts.items()):
        g = prefab_name_to_guid[name]
        if name == "DesertHardwareOverlay":
            if g != manifest["phase0_5_scope"]["overlayGuid"]:
                fail("Overlay prefab GUID differs from manifest")
            if "Collider:" in txt:
                fail("Overlay prefab contains a collider")
            continue
        if g not in bound_guids:
            fail("Unbound hardware prefab not listed in manifest: " + name)
            continue
        checked_prefabs += 1
        # Parse actual serialized material slots per renderer block. Duplicate GUIDs still occupy a slot and
        # must count toward the material-slot budget (do not deduplicate slot entries).
        mat_blocks = re.findall(r"m_Materials:\s*\n((?:\s*-\s*\{[^\n]+\}\s*\n)+)", txt)
        slot_counts = []
        mat_names = set()
        for block in mat_blocks:
            slot_lines = re.findall(r"^\s*-\s*\{[^\n]+\}\s*$", block, re.M)
            if not slot_lines:
                continue
            slot_counts.append(len(slot_lines))
            for line in slot_lines:
                gm = re.search(r"guid: ([0-9a-f]{32})", line)
                if not gm:
                    fail(f"{name}: serialized material slot without a Desert material guid")
                    continue
                mg = gm.group(1)
                hit = next((m_name for m_name, m_item in prov["materials"].items() if m_item["guid"] == mg), None)
                if hit is None:
                    fail(f"{name}: material guid {mg} is not a Desert hardware material")
                else:
                    mat_names.add(hit)
        max_slots = max(slot_counts, default=0)
        bad = sorted(m for m in mat_names if m not in allowed)
        if bad:
            fail(f"{name}: unmapped material(s) {bad}")
        if "Collider:" in txt:
            fail(f"{name}: hardware prefab must be collider-free")
        if "UV Box" in txt or "Generated_" in txt:
            fail(f"{name}: legacy generated mesh/name found in hardware prefab")
        if "guid: 0000000000000000e000000000000000" in txt:
            fail(f"{name}: built-in primitive mesh reference found")
        lod_levels = len(re.findall(r"^\s*-\s*screenRelativeHeight:", txt, re.M))
        actual_lods = lod_levels if lod_levels else 1
        if "LODGroup:" not in txt or actual_lods < 2:
            fail(f"{name}: missing authored LODGroup/LODs (found {actual_lods})")
        mesh_refs = sorted(set(re.findall(r"m_Mesh: \{fileID: (-?\d+), guid: ([0-9a-f]{32})", txt)))
        model = model_by_prefab.get(prov_prefab_rel(prov, name)) or model_by_prefab.get(prefab_path)
        # Each manifest binding that references this prefab must match this prefab's meshes and its own budget.
        for entry_id, b, budget in bound_guids[g]:
            if b.get("prefabGuid") != g:
                continue
            expected = sorted((str(s["fileID"]), s["fbxGuid"]) for s in b["meshSubassets"])
            if mesh_refs != expected:
                fail(f"{name}: prefab mesh subassets do not match manifest binding ({entry_id})")
            if b.get("lodLevels") != actual_lods:
                fail(f"{name}: manifest binding lodLevels={b.get('lodLevels')} differs from prefab LODs={actual_lods}")
            if not model:
                fail(f"{name}: cannot map prefab to a provenance FBX model")
                continue
            info = prov["assets"][model]
            lods = info.get("lodTris", [])
            if len(lods) != actual_lods:
                fail(f"{name}: prefab LOD count {actual_lods} != authored LOD stats count {len(lods)}")
            if budget.get("lods") is not None and actual_lods != budget["lods"]:
                fail(f"{name}: LOD count {actual_lods} exceeds/violates budget lods={budget['lods']} ({entry_id})")
            if info.get("prefabLodLevels") and any(lv != actual_lods for lv in info["prefabLodLevels"]):
                fail(f"{name}: provenance prefabLodLevels inconsistent with actual prefab LODs")
            if budget.get("materials_max") is not None:
                if max_slots > budget["materials_max"]:
                    fail(f"{name}: {max_slots} material slots exceeds {entry_id} budget {budget['materials_max']}")
                for idx, cnt in enumerate(info.get("lodMaterialCounts", [])):
                    if cnt > budget["materials_max"]:
                        fail(f"{name}: LOD{idx} uses {cnt} materials > budget {budget['materials_max']} ({entry_id})")
            tri_keys = ["lod0_tris", "lod1_tris", "lod2_tris"]
            for idx, limit in enumerate([budget.get(k) for k in tri_keys]):
                if limit is None:
                    continue
                if idx >= len(lods):
                    if limit > 0:
                        fail(f"{name}: missing LOD{idx} required by {entry_id} budget")
                    continue
                if lods[idx] is not None and lods[idx] > limit:
                    fail(f"{name}: LOD{idx} has {lods[idx]} tris > budget {limit} ({entry_id})")
    if checked_prefabs:
        ok("Checked %d hardware prefabs, LOD groups, material slots and triangle budgets against per-entry manifest budgets" % checked_prefabs)
        if len(failures) == prefab_failures_before:
            ok("Prefab mesh bindings, collider-free/placeholder rules and reconciled budget compliance verified")

    # 3. Provenance assets -> prefab bindings + entry artifact coverage
    for model, info in prov["assets"].items():
        if not info["prefabs"]:
            fail("Model has no prefab: " + model)
        for pguid in info["prefabGuids"]:
            if pguid not in bound_guids:
                fail("Provenance prefab not bound in manifest: " + model)
    for a in manifest["assets"]:
        if a.get("phase") == "0.5" and a.get("status") == "implemented_phase0.5":
            if not a.get("hardwareBindings") and not a.get("artifacts"):
                fail(a["id"] + ": implemented Phase 0.5 entry has neither hardwareBindings nor artifacts")

    # 4. Stage wiring, audio assignments, thumbnail reference, overlay presenter bindings and exemptions
    wiring_ok = True
    cfg = os.path.join(ROOT, prov["stageWiring"]["config"])
    cfg_txt = read(cfg) if os.path.exists(cfg) else ""
    for label, guids in (("rocket", prov["stageWiring"]["rocketPrefabGuids"]), ("launcher", prov["stageWiring"]["launcherPrefabGuids"])):
        if len(guids) != 4 or not all(g and g in cfg_txt for g in guids):
            fail("Stage01 config is missing a " + label + " hardware prefab reference"); wiring_ok = False
    if prov["stageWiring"]["overlayGuid"] not in cfg_txt:
        fail("Stage01 config is missing EnvironmentHardware overlay reference"); wiring_ok = False
    audio_guids = prov["stageWiring"].get("audioClipGuids", {})
    for clip, g in audio_guids.items():
        if not g or g not in cfg_txt:
            fail("Stage01 config is missing authored audio clip reference: " + clip); wiring_ok = False
    if len(audio_guids) != 4:
        fail("Expected 4 authored Desert audio clips in stage wiring"); wiring_ok = False
    catalog = prov["stageWiring"].get("catalog", {})
    catalog_path = os.path.join(ROOT, catalog.get("asset", ""))
    thumb_art = prov.get("uiArt", {}).get("map_thumbnail_desert_outpost", {})
    thumb_path = os.path.join(ROOT, thumb_art.get("path", ""))
    thumb_guid = guid_of(thumb_path + ".meta") if thumb_art.get("path") else None
    if not os.path.exists(catalog_path):
        fail("StageCatalog asset missing for live thumbnail validation"); wiring_ok = False
    else:
        live_catalog = read(catalog_path)
        if not thumb_guid or thumb_guid not in live_catalog:
            fail("StageCatalog asset does not reference the current Desert thumbnail sprite GUID (live check)"); wiring_ok = False
        if catalog.get("sha256") and sha256(catalog_path) != catalog["sha256"]:
            fail("StageCatalog asset changed since provenance generation (stale thumbnail validation)"); wiring_ok = False
        referenced = bool(thumb_guid and thumb_guid in live_catalog)
        if catalog.get("thumbnailReferenced") != referenced:
            fail("Provenance thumbnailReferenced flag does not match live StageCatalog contents"); wiring_ok = False
    if not os.path.exists(thumb_path + ".meta"):
        fail("Desert thumbnail sprite meta file missing for live GUID validation"); wiring_ok = False
    ov_txt = read(ov_path)
    for field in ("targetPrefab", "debrisPrefab"):
        m = re.search(field + r": \{fileID: \d+, guid: ([0-9a-f]{32})", ov_txt)
        if not m or m.group(1) not in bound_guids:
            fail("Overlay presenter " + field + " is not bound to an approved hardware prefab"); wiring_ok = False
    m = re.search(r"hardwareCore: \{fileID: (\d+)\}", ov_txt)
    if not m or ("&" + m.group(1)) not in ov_txt:
        fail("Overlay presenter hardwareCore does not resolve to a local object inside the overlay prefab"); wiring_ok = False
    if manifest.get("exemptionPolicy", {}).get("legacyExemptions"):
        fail("legacyExemptions must be empty for Phase 0.5"); wiring_ok = False
    if wiring_ok:
        ok("Stage01 wiring, audio clip references, thumbnail sprite, overlay presenter bindings and empty legacy exemption list verified")

    # 5. Scope reconciliation: derive Desert completeness directly from the 30 canonical Phase 0.5 IDs with strict
    # string phase membership; never trust phase-filtered lists or stored pending summaries.
    asset_by_id = {}
    for a in manifest["assets"]:
        asset_by_id.setdefault(a.get("id"), a)
    canonical05 = [(aid, asset_by_id.get(aid)) for aid in PHASE05_IDS]
    required = len(PHASE05_IDS)

    def desert_ready(a):
        return (a is not None and isinstance(a.get("phase"), str) and a.get("phase") == "0.5"
                and a.get("status") == "implemented_phase0.5")

    impl_hw = sum(1 for aid, a in canonical05 if desert_ready(a) and a.get("hardwareBindings"))
    impl_art = sum(1 for aid, a in canonical05 if desert_ready(a) and a.get("artifacts"))
    impl_total = sum(1 for aid, a in canonical05 if desert_ready(a))
    pending_recomputed = [aid for aid, a in canonical05 if not desert_ready(a)]
    scope = manifest.get("phase0_5_scope", {})
    if scope.get("required") != required:
        fail(f"phase0_5_scope.required={scope.get('required')} differs from required phase entries={required}")
    if scope.get("implemented_hardware") != impl_hw or scope.get("implemented_artifacts") != impl_art or scope.get("implemented_total") != impl_total:
        fail("phase0_5_scope implemented counts do not match actual manifest entries")
    if scope.get("pending") != pending_recomputed:
        fail("phase0_5_scope.pending differs from actual unimplemented Phase 0.5 entries")
    out("SCOPE required_phase0.5=%d implemented_total=%d (hardware=%d artifacts=%d) pending=%d" % (
        required, impl_total, impl_hw, impl_art, len(pending_recomputed)))
    if pending_recomputed:
        out("PENDING " + ", ".join(pending_recomputed))
    if args.gate == "0.5" and pending_recomputed:
        fail("Gate 0.5 final mode: %d required Phase 0.5 entries are still pending" % len(pending_recomputed))
    if args.gate in ("1", "2", "3", "4", "5") and pending_recomputed:
        fail(f"Gate {args.gate} final mode: %d required Phase 0.5 entries are still pending" % len(pending_recomputed))

    # 6. Phase 1: Arctic / Volcanic / Megapolis vehicles + stage exhaust FX (generalized stage-scoped checks).
    validate_phase1(manifest, args.gate, args.stage)

    # 7. Phase 2: Arctic / Volcanic / Megapolis capital targets + debris + integrated beacons.
    validate_phase2(manifest, args.gate, args.stage)

    # 8. Phase 3: world landmarks/repeat props, moving-hazard hardware, launch environments/backdrops,
    # hazard FX, ambience loops and map thumbnails (cumulative Gate 3).
    validate_phase3(manifest, args.gate, args.stage)

    # 9. Phase 4: Bonus Cash Core pickup variants + overlay/presenter integration + shared pickup chime
    # and four-stage PickupClip wiring (cumulative Gate 4; 94/94 manifest closure).
    validate_phase4(manifest, args.gate, args.stage)

    # 10. Phase 5: final release-candidate gate. Strict manifest closure, four-stage live wiring,
    # Addressables local isolation, development-only diagnostic guards, release evidence record + hashes,
    # test results and negative-test log. Only active for --gate 5; earlier gates stay unchanged.
    if args.gate == "5":
        validate_phase5(manifest, args.gate, args.stage)

    if failures:
        out("RESULT: FAIL (%d issues)" % len(failures))
        code = 1
    else:
        if args.gate == "5":
            suffix = (" (FINAL GATE 5 release candidate: 94/94 manifest entries implemented, 0 legacy placeholders, "
                      "zero legacy exemptions, approved budget amendments unchanged, four-stage live wiring and Addressables "
                      "local groups verified, development-only diagnostics guarded, release evidence + hashes + test results verified)")
        elif args.gate == "4":
            suffix = " (Phase 0.5 Desert + Phase 1 vehicles/exhaust + Phase 2 targets/beacons + Phase 3 world landmarks/hazards/environments/FX/audio/thumbnails + Phase 4 Cash Core variants/shared pickup audio implemented and budget-verified; 94/94 manifest entries implemented, 0 legacy placeholders)"
        elif args.gate == "3":
            suffix = " (Phase 0.5 Desert + Phase 1 vehicles/exhaust + Phase 2 targets/beacons + Phase 3 world landmarks/hazards/environments/FX/audio/thumbnails implemented and budget-verified)"
        elif args.gate == "2":
            suffix = " (Phase 0.5 Desert + Phase 1 vehicles/exhaust + Phase 2 targets/beacons implemented and budget-verified)"
        elif args.gate == "1":
            suffix = " (Phase 0.5 Desert + Phase 1 vehicles/exhaust implemented and budget-verified)"
        else:
            suffix = " (hardware slice; pending Phase 0.5 items remain)" if pending_recomputed else " (all Phase 0.5 entries implemented and budget-verified)"
        out("RESULT: PASS" + suffix)
        code = 0
    open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    sys.exit(code)


def prov_prefab_rel(prov, prefab_name):
    for info in prov["assets"].values():
        for p in info.get("prefabs", []):
            if os.path.splitext(os.path.basename(p))[0] == prefab_name:
                return p
    return None



def parse_phase1_prefab(txt, mat_guid_to_name):
    mat_blocks = re.findall(r"m_Materials:\s*\n((?:\s*-\s*\{[^\n]+\}\s*\n)+)", txt)
    slot_counts = []
    mat_names = set()
    bad_slot = None
    for block in mat_blocks:
        slot_lines = re.findall(r"^\s*-\s*\{[^\n]+\}\s*$", block, re.M)
        if not slot_lines:
            continue
        slot_counts.append(len(slot_lines))
        for line in slot_lines:
            gm = re.search(r"guid: ([0-9a-f]{32})", line)
            if not gm:
                bad_slot = "serialized material slot without a material guid"
                continue
            mg = gm.group(1)
            if mg not in mat_guid_to_name:
                bad_slot = f"material guid {mg} is not a stage hardware material"
            else:
                mat_names.add(mat_guid_to_name[mg])
    return {
        "slot_counts": slot_counts, "max_slots": max(slot_counts, default=0),
        "materials": mat_names, "bad_slot": bad_slot,
        "lod_levels": len(re.findall(r"^\s*-\s*screenRelativeHeight:", txt, re.M)),
        "mesh_refs": sorted(set(re.findall(r"m_Mesh: \{fileID: (-?\d+), guid: ([0-9a-f]{32})", txt))),
        "anchors": len(re.findall(r"m_Name: Nozzle anchor\s*$", txt, re.M)),
        "has_collider": "Collider:" in txt,
    }


def validate_phase1(manifest, gate, stage_filter):
    p1_entries = [a for a in manifest["assets"] if isinstance(a.get("phase"), str) and a.get("phase") == "1"]
    selected = [stage_filter] if stage_filter else list(P1_STAGES.keys())
    flight_fx_src = read(os.path.join(ROOT, "Assets", "Game", "Core", "FlightEffects.cs"))
    checked_prefabs = 0
    for key in selected:
        cfg = P1_STAGES[key]
        prov_path = os.path.join(P1, f"provenance-{key}.json")
        if not os.path.exists(prov_path):
            fail(f"Phase 1 provenance missing: docs/real-hardware/phase1/provenance-{key}.json")
            continue
        prov = json.load(open(prov_path, encoding="utf-8"))
        stage_ok = True

        def bad(msg):
            nonlocal stage_ok
            stage_ok = False
            fail(msg)

        # Provenance hashes: scripts, runtime code, unity mesh stats, FBX/LOD/blend, fx artifacts, prefabs, config.
        for script, digest in prov["pipeline"]["scriptsSha256"].items():
            p = os.path.join(ROOT, "Tools", "RealHardware", "blender", script)
            if not os.path.exists(p) or sha256(p) != digest:
                bad(f"[{key}] Blender script hash mismatch: {script}")
        for script, digest in prov["pipeline"].get("contentScriptsSha256", {}).items():
            p = os.path.join(ROOT, "Tools", "RealHardware", script)
            if not os.path.exists(p) or sha256(p) != digest:
                bad(f"[{key}] Content script hash mismatch: {script}")
        for f, digest in prov["pipeline"].get("runtimeSha256", {}).items():
            p = os.path.join(ROOT, f)
            if not os.path.exists(p) or sha256(p) != digest:
                bad(f"[{key}] Runtime script hash mismatch: {f}")
        stats_rel = prov["pipeline"].get("unityMeshStats", "")
        stats_path = os.path.join(ROOT, stats_rel)
        if not os.path.exists(stats_path) or sha256(stats_path) != prov["pipeline"].get("unityMeshStatsSha256"):
            bad(f"[{key}] Unity mesh stats missing/hash mismatch: {stats_rel}")

        mat_guid_to_name = {v["guid"]: n for n, v in prov.get("materials", {}).items()}
        allowed = set(prov.get("materials", {}).keys())
        model_by_fbxguid = {}
        for model, info in prov.get("assets", {}).items():
            fbx = os.path.join(ROOT, info["modelFbx"])
            if not os.path.exists(fbx) or sha256(fbx) != info["fbxSha256"]:
                bad(f"[{key}] FBX hash mismatch/missing: {info['modelFbx']}")
            elif guid_of(fbx + ".meta") != info["fbxGuid"]:
                bad(f"[{key}] FBX meta GUID mismatch: {info['modelFbx']}")
            src = info.get("sourceBlend")
            if not src or not os.path.exists(src) or sha256(src) != info.get("sourceBlendSha256"):
                bad(f"[{key}] source .blend missing/hash mismatch for {model}")
            lod_files = info.get("lodFiles", [])
            if len(lod_files) != 2:
                bad(f"[{key}] {model}: expected 2 LOD FBX files (LOD1/LOD2), found {len(lod_files)}")
            for lod in lod_files:
                lp = os.path.join(ROOT, lod["fbx"])
                if not os.path.exists(lp) or sha256(lp) != lod["fbxSha256"]:
                    bad(f"[{key}] LOD FBX hash mismatch/missing: {lod['fbx']}")
                if lod.get("fbxGuid"):
                    if guid_of(lp + ".meta") != lod["fbxGuid"]:
                        bad(f"[{key}] LOD FBX meta GUID mismatch: {lod['fbx']}")
                    model_by_fbxguid[lod["fbxGuid"]] = model
            for prefab_path in info.get("prefabs", []):
                full = os.path.join(ROOT, prefab_path)
                if not os.path.exists(full) or sha256(full) != info.get("prefabSha256"):
                    bad(f"[{key}] Prefab missing/hash mismatch: {prefab_path}")
            model_by_fbxguid[info["fbxGuid"]] = model

        # FX artifacts in provenance
        fx_by_path = {}
        budget_px = 512
        for a in p1_entries:
            if a.get("stage") == cfg["stageKey"] and a.get("category") == "fx_audio":
                budget_px = a.get("budget", {}).get("primary_texture_px", 512)
        prov_fx_names = set()
        for name, item in prov.get("fx", {}).items():
            prov_fx_names.add(os.path.basename(item.get("path", "")))
            full = verify_artifact_record(f"[{key}] fx.{name}", item)
            if full is None:
                continue
            dims = png_dims(full)
            if dims is None:
                bad(f"[{key}] fx.{name}: invalid PNG {item['path']}")
            elif dims[0] > budget_px or dims[1] > budget_px:
                bad(f"[{key}] fx.{name}: {dims[0]}x{dims[1]} exceeds texture budget {budget_px}px")
            if item.get("guid") and guid_of(full + ".meta") != item.get("guid"):
                bad(f"[{key}] fx.{name}: meta GUID mismatch {item['path']}")
            fx_by_path[item["path"]] = item
        expected_fx_names = sorted(cfg["fxArtifacts"])
        if sorted(prov_fx_names) != expected_fx_names:
            bad(f"[{key}] provenance fx artifacts {sorted(prov_fx_names)} do not match required Phase 1 exhaust set {expected_fx_names}")

        # Stage config wiring (live read; stale provenance fails)
        sw = prov.get("stageWiring", {})
        cfg_path = os.path.join(ROOT, sw.get("config", ""))
        if not os.path.exists(cfg_path):
            bad(f"[{key}] Stage config missing: {sw.get('config')}")
        else:
            if sw.get("configSha256") and sha256(cfg_path) != sw["configSha256"]:
                bad(f"[{key}] Stage config changed since provenance generation (stale wiring)")
            cfg_txt = read(cfg_path)
            for label, guids in (("rocket", sw.get("rocketPrefabGuids", [])), ("launcher", sw.get("launcherPrefabGuids", []))):
                if len(guids) != 4 or not all(g and g in cfg_txt for g in guids):
                    bad(f"[{key}] Stage config is missing a {label} hardware prefab reference")
            m = re.search(r"^\s*EnvironmentHardware:\s*(\{[^}]*\})?", cfg_txt, re.M)
            live_env_null = (not m) or ("fileID: 0" in (m.group(1) or ""))
            prov_env_null = sw.get("configFields", {}).get("environmentHardwareNull", True)
            if prov_env_null != live_env_null:
                bad(f"[{key}] Stage config EnvironmentHardware state changed since provenance generation")

        prefab_guid_to_model = {}
        for model, info in prov.get("assets", {}).items():
            for pg in info.get("prefabGuids", []):
                prefab_guid_to_model[pg] = model
        bound_prefab_guids = set()
        stage_entries = [a for a in p1_entries if a.get("stage") == cfg["stageKey"]]
        rocket_entry_ids = [cfg["rocketEntry"] + str(t) for t in range(4)]
        launcher_entry_ids = [cfg["launcherEntry"] + str(t) for t in range(4)]
        canonical_vehicles = {}
        for t in range(4):
            rmodel = f"{cfg['rocketPrefix']}_Tier{t}"
            lmodel = f"{cfg['launcherPrefix']}_Tier{t}"
            canonical_vehicles[rocket_entry_ids[t]] = (
                "hero_rocket", rmodel,
                f"Assets/Game/Content/Hardware/{cfg['title']}/Prefabs/Vehicles/{rmodel}.prefab", "rocket", t)
            canonical_vehicles[launcher_entry_ids[t]] = (
                "hero_launcher", lmodel,
                f"Assets/Game/Content/Hardware/{cfg['title']}/Prefabs/Vehicles/{lmodel}.prefab", "launcher", t)
        canonical_ids = set(rocket_entry_ids + launcher_entry_ids + [cfg["fxEntry"]])
        seen_stage_ids = set()
        tier_bindings = {"rocket": {}, "launcher": {}}
        for a in stage_entries:
            eid_check = a.get("id")
            seen_stage_ids.add(eid_check)
            if eid_check not in canonical_ids:
                fail(f"[{key}] Unexpected/substituted Phase 1 entry for {cfg['stageKey']}: {eid_check}")
            if not isinstance(a.get("phase"), str) or a.get("phase") != "1":
                fail(f"{eid_check}: phase is {a.get('phase')!r} (must be string \"1\")")
        for cid in sorted(canonical_ids):
            if cid not in seen_stage_ids:
                fail(f"[{key}] Missing canonical Phase 1 entry {cid} for stage {cfg['stageKey']}")
        if len(stage_entries) != 9:
            fail(f"[{key}] expected exactly 9 canonical Phase 1 entries (4 rockets + 4 launchers + 1 exhaust), found {len(stage_entries)}")
        for a in stage_entries:
            entry_id = a["id"]
            budget = a.get("budget", {})
            if a.get("status") != "implemented_phase1":
                continue
            if entry_id in canonical_vehicles:
                exp_cat, exp_model, exp_prefab, kind, tier = canonical_vehicles[entry_id]
                if a.get("category") != exp_cat:
                    fail(f"{entry_id}: category={a.get('category')} does not match canonical {exp_cat}")
                if len(a.get("hardwareBindings") or []) != 1:
                    fail(f"{entry_id}: implemented Phase 1 vehicle entry must have exactly 1 hardware binding (found {len(a.get('hardwareBindings') or [])})")
                for b in (a.get("hardwareBindings") or []):
                    p_bind = (b.get("prefab") or "").replace("\\", "/")
                    if p_bind != exp_prefab:
                        fail(f"{entry_id}: bound prefab {p_bind} does not match canonical tier prefab {exp_prefab}")
                    g_bind = b.get("prefabGuid")
                    prev_tier = tier_bindings[kind].get(g_bind)
                    if prev_tier is not None and prev_tier != tier:
                        fail(f"{entry_id}: prefab GUID {g_bind} is duplicated across {kind} tiers {prev_tier} and {tier}")
                    tier_bindings[kind][g_bind] = tier
            if entry_id == cfg["fxEntry"]:
                if a.get("category") != "fx_audio":
                    fail(f"{entry_id}: category={a.get('category')} must be fx_audio")
                if a.get("hardwareBindings"):
                    fail(f"{entry_id}: canonical exhaust entry must not carry hardwareBindings")
            if not a.get("hardwareBindings") and not a.get("artifacts"):
                fail(f"{entry_id}: implemented Phase 1 entry has neither hardwareBindings nor artifacts")
            if a.get("category") in ("hero_rocket", "hero_launcher"):
                if len(a.get("hardwareBindings") or []) != 1:
                    fail(f"{entry_id}: implemented Phase 1 vehicle entry must have exactly 1 hardware binding (found {len(a.get('hardwareBindings') or [])})")
                if a.get("artifacts"):
                    fail(f"{entry_id}: vehicle entry must not carry artifacts")
            if entry_id == cfg["fxEntry"] or a.get("category") == "fx_audio":
                art_names = sorted(os.path.basename(x.get("path", "")) for x in (a.get("artifacts") or []))
                if art_names != expected_fx_names:
                    fail(f"{entry_id}: artifacts {art_names} do not match required Phase 1 exhaust set {expected_fx_names}")
            if a.get("hardwareBindings"):
                for b in a["hardwareBindings"]:
                    g = b.get("prefabGuid")
                    bound_prefab_guids.add(g)
                    model = prefab_guid_to_model.get(g)
                    if model is None or model not in prov.get("assets", {}):
                        fail(f"{entry_id}: hardware binding prefab GUID {g} is not a Phase 1 [{key}] provenance prefab")
                        continue
                    if entry_id in canonical_vehicles and model != canonical_vehicles[entry_id][1]:
                        fail(f"{entry_id}: binding model {model} does not match canonical tier model {canonical_vehicles[entry_id][1]}")
                    info = prov["assets"][model]
                    prefab_full = os.path.join(ROOT, info["prefabs"][0])
                    if not os.path.exists(prefab_full):
                        fail(f"{model}: prefab missing {info['prefabs'][0]}")
                        continue
                    checked_prefabs += 1
                    txt = read(prefab_full)
                    live = parse_phase1_prefab(txt, mat_guid_to_name)
                    if guid_of(prefab_full + ".meta") != g:
                        fail(f"{model}: prefab GUID differs from manifest binding")
                    if live["bad_slot"]:
                        fail(f"{model}: {live['bad_slot']}")
                    max_slots = live["max_slots"]
                    mmax = budget.get("materials_max")
                    if mmax is not None and max_slots > mmax:
                        fail(f"{model}: {max_slots} material slots exceeds {entry_id} budget {mmax}")
                    bad_mats = sorted(m for m in live["materials"] if m not in allowed)
                    if bad_mats:
                        fail(f"{model}: unmapped material(s) {bad_mats}")
                    if live["has_collider"]:
                        fail(f"{model}: hardware prefab must be collider-free")
                    if "UV Box" in txt or "Generated_" in txt:
                        fail(f"{model}: legacy generated mesh/name found in hardware prefab")
                    if "guid: 0000000000000000e000000000000000" in txt:
                        fail(f"{model}: built-in primitive mesh reference found")
                    actual_lods = live["lod_levels"]
                    if "LODGroup:" not in txt or actual_lods < 2:
                        fail(f"{model}: missing authored LODGroup/LODs (found {actual_lods})")
                    if budget.get("lods") is not None and actual_lods != budget["lods"]:
                        fail(f"{model}: LOD count {actual_lods} exceeds/violates budget lods={budget['lods']} ({entry_id})")
                    if b.get("lodLevels") != actual_lods:
                        fail(f"{model}: manifest binding lodLevels={b.get('lodLevels')} differs from prefab LODs={actual_lods}")
                    expected = sorted((str(s["fileID"]), s["fbxGuid"]) for s in b.get("meshSubassets", []))
                    if live["mesh_refs"] != expected:
                        fail(f"{model}: prefab mesh subassets do not match manifest binding ({entry_id})")
                    if info["fbxGuid"] not in [g2 for _, g2 in live["mesh_refs"]]:
                        fail(f"{model}: prefab does not reference its authored FBX guid")
                    if any(g2 not in model_by_fbxguid for _, g2 in live["mesh_refs"]):
                        fail(f"{model}: prefab mesh references unknown FBX guid")
                    elif any(model_by_fbxguid[g2] != model for _, g2 in live["mesh_refs"]):
                        fail(f"{model}: prefab references a different model's FBX")
                    if a.get("category") == "hero_rocket":
                        if live["anchors"] != 1:
                            fail(f"{model}: expected exactly 1 Nozzle anchor, found {live['anchors']}")
                        ap = info.get("nozzleAnchorLocalPosition") or []
                        ae = info.get("nozzleAnchorLocalEuler") or []
                        if len(ap) == 3:
                            if abs(ap[0]) > 0.001 or abs(ap[1] - 0.02) > 0.001 or abs(ap[2] + 2.97) > 0.001:
                                fail(f"{model}: Nozzle anchor localPosition {ap} violates contract (0, 0.02, -2.97)")
                        else:
                            fail(f"{model}: missing Nozzle anchor localPosition in provenance")
                        if len(ae) == 3:
                            def angdiff(v, target):
                                return abs((v - target + 180.0) % 360.0 - 180.0)
                            if angdiff(ae[0], 0.0) > 0.5 or angdiff(ae[1], 180.0) > 0.5 or angdiff(ae[2], 0.0) > 0.5:
                                fail(f"{model}: Nozzle anchor localEuler {ae} violates contract (0, 180, 0)")
                        else:
                            fail(f"{model}: missing Nozzle anchor localEuler in provenance")
                    ulods = info.get("unityLodTris", [])
                    blods = info.get("lodTris", [])
                    uslots = info.get("unityLodMaterialSlots", [])
                    bmats = info.get("lodMaterialCounts", [])
                    if len(ulods) != actual_lods:
                        fail(f"{model}: Unity mesh stats LOD count {len(ulods)} != prefab LOD count {actual_lods}")
                    if len(blods) != actual_lods:
                        fail(f"{model}: Blender LOD stats count {len(blods)} != prefab LOD count {actual_lods}")
                    if mmax is not None:
                        for idx, cnt in enumerate(uslots):
                            if cnt > mmax:
                                fail(f"{model}: LOD{idx} uses {cnt} material slots > budget {mmax} ({entry_id})")
                        for idx, cnt in enumerate(bmats):
                            if cnt > mmax:
                                fail(f"{model}: LOD{idx} uses {cnt} materials > budget {mmax} ({entry_id})")
                    for idx, limit_key in enumerate(("lod0_tris", "lod1_tris", "lod2_tris")):
                        limit = budget.get(limit_key)
                        if limit is None:
                            continue
                        if idx >= len(ulods):
                            if limit > 0:
                                fail(f"{model}: missing LOD{idx} required by {entry_id} budget")
                            continue
                        if ulods[idx] > limit:
                            fail(f"{model}: LOD{idx} has {ulods[idx]} tris > budget {limit} ({entry_id})")
            if a.get("artifacts"):
                for art in a["artifacts"]:
                    path = art.get("path")
                    if not path:
                        fail(a["id"] + ": artifact without path")
                        continue
                    full = verify_artifact_record("manifest " + a["id"], art)
                    if full is None:
                        continue
                    if path not in fx_by_path:
                        bad(f"{entry_id}: artifact {path} not present in Phase 1 [{key}] provenance fx records")
                    elif art.get("sha256") and sha256(full) != fx_by_path[path].get("sha256"):
                        fail(f"{entry_id}: artifact differs from provenance record: {path}")
                    if art.get("guid") and guid_of(full + ".meta") != art["guid"]:
                        fail(f"{entry_id}: artifact meta GUID differs from manifest record: {path}")
                    dims = png_dims(full)
                    if dims is None:
                        fail(f"{entry_id}: invalid PNG {path}")
                    elif budget_px and (dims[0] > budget_px or dims[1] > budget_px):
                        fail(f"{entry_id}: texture {path} {dims[0]}x{dims[1]} exceeds budget {budget_px}px")
                    if not path.startswith("Assets/Game/Resources/Vfx/"):
                        fail(f"{entry_id}: exhaust texture {path} is not under Assets/Game/Resources/Vfx/")
                    expected_paths = {f"Assets/Game/Resources/Vfx/{n}" for n in expected_fx_names}
                    if entry_id == cfg["fxEntry"] and path not in expected_paths:
                        fail(f"{entry_id}: artifact {path} is not a canonical Phase 1 exhaust path for {key}")
                    tex_name = os.path.splitext(os.path.basename(path))[0]
                    if ("Vfx/" + tex_name) not in flight_fx_src:
                        fail(f"{entry_id}: FlightEffects.cs does not load Vfx/{tex_name}")
        for kind in ("rocket", "launcher"):
            tiers = tier_bindings[kind]
            if len(tiers) != 4 or set(tiers.values()) != {0, 1, 2, 3}:
                fail(f"[{key}] requires four distinct canonical {kind} tier bindings (found {len(tiers)} distinct GUIDs for tiers {sorted(tiers.values())})")
        for model, info in prov.get("assets", {}).items():
            for pg in info.get("prefabGuids", []):
                if pg not in bound_prefab_guids:
                    bad(f"[{key}] Provenance prefab not bound in manifest Phase 1 entries: {model}")
        if stage_ok:
            ok(f"Phase 1 [{key}] provenance hashes, {len(prov.get('assets', {}))} FBX + {sum(len(i.get('lodFiles', [])) for i in prov.get('assets', {}).values())} LOD FBX, fx artifacts and config wiring verified")

    # Phase 1 scope reconciliation (recomputed from manifest, never trusting cached scope fields)
    selected_keys = {P1_STAGES[k]["stageKey"] for k in selected}
    sel_entries = [a for a in p1_entries if a.get("stage") in selected_keys]
    required = len(sel_entries)
    impl_hw = sum(1 for a in sel_entries if a["status"] == "implemented_phase1" and a.get("hardwareBindings"))
    impl_art = sum(1 for a in sel_entries if a["status"] == "implemented_phase1" and a.get("artifacts"))
    impl_total = sum(1 for a in sel_entries if a["status"] == "implemented_phase1")
    pending_recomputed = [a["id"] for a in sel_entries if a["status"] != "implemented_phase1"]
    scope = manifest.get("phase1_scope", {})
    if stage_filter is None:
        if scope.get("required") != required:
            fail(f"phase1_scope.required={scope.get('required')} differs from required phase entries={required}")
        if scope.get("implemented_hardware") != impl_hw or scope.get("implemented_artifacts") != impl_art or scope.get("implemented_total") != impl_total:
            fail("phase1_scope implemented counts do not match actual manifest entries")
        if scope.get("pending") != pending_recomputed:
            fail("phase1_scope.pending differs from actual unimplemented Phase 1 entries")
        for k, c in P1_STAGES.items():
            st_entries = [a for a in p1_entries if a.get("stage") == c["stageKey"]]
            st_impl = sum(1 for a in st_entries if a["status"] == "implemented_phase1")
            st = scope.get("stages", {}).get(c["stageKey"])
            if not st or st.get("required") != len(st_entries) or st.get("implemented") != st_impl:
                fail(f"phase1_scope.stages.{c['stageKey']} counts do not match actual manifest entries")
        all_impl = [a for a in manifest["assets"] if str(a.get("status", "")).startswith("implemented_")]
        legacy = len(manifest["assets"]) - len(all_impl)
        summary = manifest.get("scopeSummary", {})
        if (summary.get("phase1_implemented") != impl_total or summary.get("legacy_remaining") != legacy
                or summary.get("implemented_total") != len(all_impl) or summary.get("total") != len(manifest["assets"])):
            fail("scopeSummary counts do not match recomputed manifest implementation/legacy totals")
        if manifest.get("phase1_scope", {}).get("required") != 27:
            fail("phase1_scope must cover all 27 required Phase 1 entries")
        out("SCOPE required_phase1=%d implemented_total=%d (hardware=%d artifacts=%d) pending=%d legacy_remaining=%d" % (
            required, impl_total, impl_hw, impl_art, len(pending_recomputed), legacy))
    else:
        stage_key = P1_STAGES[stage_filter]["stageKey"]
        st = scope.get("stages", {}).get(stage_key, {})
        if st.get("required") != required or st.get("implemented") != impl_total:
            fail(f"phase1_scope.stages.{stage_key} counts do not match actual manifest entries")
        out("SCOPE stage=%s required_phase1=%d implemented_total=%d (hardware=%d artifacts=%d) pending=%d" % (
            stage_key, required, impl_total, impl_hw, impl_art, len(pending_recomputed)))
    if pending_recomputed:
        out("PENDING_PHASE1 " + ", ".join(pending_recomputed))
    if gate in ("1", "2", "3", "4", "5") and pending_recomputed:
        fail(f"Gate {gate} final mode: %d required Phase 1 entries are still pending" % len(pending_recomputed))
    if checked_prefabs:
        ok("Checked %d Phase 1 vehicle prefabs (LODGroup levels, serialized material slots, triangle budgets, mesh bindings, nozzle anchors) against per-entry manifest budgets" % checked_prefabs)


def validate_phase2(manifest, gate, stage_filter):
    """Phase 2 cumulative check: 3 capital targets + authored debris + 3 integrated target beacons.
    Derives compliance from each manifest entry's own budget and live prefab/config/provenance content."""
    p2_entries = [a for a in manifest["assets"] if isinstance(a.get("phase"), str) and a.get("phase") == "2"]
    selected = [stage_filter] if stage_filter else list(P2_STAGES.keys())
    checked_prefabs = 0
    target_capital = manifest.get("budgets", {}).get("target_capital", {})
    amendments = manifest.get("budgetAmendments", {}).get("changes", [])

    def prefab_path_for(title, model):
        return f"Assets/Game/Content/Hardware/{title}/Prefabs/Targets/{model}.prefab"

    for key in selected:
        cfg = P2_STAGES[key]
        prov_path = os.path.join(P2, f"provenance-{key}.json")
        if not os.path.exists(prov_path):
            fail(f"Phase 2 provenance missing: docs/real-hardware/phase2/provenance-{key}.json")
            continue
        prov = json.load(open(prov_path, encoding="utf-8"))
        stage_ok = True

        def bad(msg):
            nonlocal stage_ok
            stage_ok = False
            fail(msg)

        # ---- provenance hashes: scripts, content scripts, runtime, stats, FBX/LOD/blend, prefabs
        for script, digest in prov["pipeline"]["scriptsSha256"].items():
            p = os.path.join(ROOT, "Tools", "RealHardware", "blender", script)
            if not os.path.exists(p) or sha256(p) != digest:
                bad(f"[phase2:{key}] Blender script hash mismatch: {script}")
        for script, digest in prov["pipeline"].get("contentScriptsSha256", {}).items():
            p = os.path.join(ROOT, "Tools", "RealHardware", script)
            if not os.path.exists(p) or sha256(p) != digest:
                bad(f"[phase2:{key}] Content script hash mismatch: {script}")
        for f, digest in prov["pipeline"].get("runtimeSha256", {}).items():
            p = os.path.join(ROOT, f)
            if not os.path.exists(p) or sha256(p) != digest:
                bad(f"[phase2:{key}] Runtime script hash mismatch: {f}")
        for stat_key, hash_key in (("blenderMeshStats", "blenderMeshStatsSha256"), ("lodMeshStats", "lodMeshStatsSha256"),
                                   ("unityMeshStats", "unityMeshStatsSha256")):
            rel_path = prov["pipeline"].get(stat_key, "")
            full = os.path.join(ROOT, rel_path)
            if not os.path.exists(full) or sha256(full) != prov["pipeline"].get(hash_key):
                bad(f"[phase2:{key}] stats file missing/hash mismatch: {rel_path}")

        mat_guid_to_name = {v["guid"]: n for n, v in prov.get("materials", {}).items()}
        allowed = set(prov.get("materials", {}).keys())
        if len(allowed) != 8:
            bad(f"[phase2:{key}] expected 8 stage target materials in provenance, found {len(allowed)}")
        beacon_mat = cfg["beaconMaterial"]
        if beacon_mat not in allowed:
            bad(f"[phase2:{key}] beacon material {beacon_mat} is not an allowed stage material")
        for forbidden in cfg["forbiddenMaterials"]:
            if forbidden in allowed:
                bad(f"[phase2:{key}] forbidden beacon material {forbidden} must not exist for this stage")
        # Live-render colour rule: the serialized beacon material emission must preserve its stage hue instead of
        # clipping every channel to near-white under Neutral tonemapping/bloom. The cyan-white rule (R <= 0.5,
        # G > 3R, B > 4R, B >= 0.85G, peak <= 2.0) rejects the Gate 2 round-1 (0.96, 2.624, 3.2) emission that
        # rendered pure white on device while accepting the retuned (0.28, 1.295, 1.75) material.
        if beacon_mat in prov.get("materials", {}):
            bm_path = os.path.join(ROOT, prov["materials"][beacon_mat].get("asset", ""))
            bm_txt = read(bm_path) if os.path.exists(bm_path) else ""
            em = re.search(r"-\s*_EmissionColor:\s*\{r:\s*([-0-9.eE]+),\s*g:\s*([-0-9.eE]+),\s*b:\s*([-0-9.eE]+)(?:,\s*a:\s*([-0-9.eE]+))?", bm_txt)
            er = eg = eb = ea = None
            if not em:
                bad(f"[phase2:{key}] beacon material {beacon_mat} missing serialized _EmissionColor")
            else:
                er, eg, eb = (float(em.group(i)) for i in range(1, 4))
                ea = float(em.group(4)) if em.group(4) is not None else None
                if cfg["beaconColor"] == "cyan-white":
                    if not (er <= 0.5 and eg > er * 3.0 and eb > er * 4.0 and eb >= eg * 0.85 and max(er, eg, eb) <= 2.0):
                        bad(f"[phase2:{key}] beacon material {beacon_mat} emission ({er:.3f},{eg:.3f},{eb:.3f}) is not cyan-dominant/low-enough to stay cyan-white after tonemapping")
                else:
                    if not (er > eg > eb and er > eb * 2.5 and max(er, eg, eb) <= 4.0):
                        bad(f"[phase2:{key}] beacon material {beacon_mat} emission ({er:.3f},{eg:.3f},{eb:.3f}) is not a warm gold colour")
            bprov = prov.get("beacon", {})
            required_emission_fields = ("emissionColorLinear", "emissionTint", "emissionIntensity", "emissionMaxChannel")
            missing_fields = [f for f in required_emission_fields if bprov.get(f) is None]
            if missing_fields:
                bad(f"[phase2:{key}] provenance beacon metadata must record serialized emission fields; missing: {', '.join(missing_fields)}")
            elif er is not None:
                # Provenance must match the live material on every derived emission field (no stale RGB, tint,
                # intensity or peak channel). Intensity is the serialized alpha (1.0 when alpha is unset), matching
                # build_phase2_artifacts.parse_material_emission.
                live_intensity = ea if (ea is not None and ea > 0.001) else 1.0
                live_tint = (er / live_intensity, eg / live_intensity, eb / live_intensity)
                live_max = max(er, eg, eb)
                prov_rgb = bprov.get("emissionColorLinear") or []
                if len(prov_rgb) != 3 or any(abs(float(prov_rgb[i]) - (er, eg, eb)[i]) > 0.02 for i in range(3)):
                    bad(f"[phase2:{key}] provenance beacon emissionColorLinear differs from live material {beacon_mat}")
                if abs(float(bprov.get("emissionIntensity")) - live_intensity) > 0.02:
                    bad(f"[phase2:{key}] provenance beacon emissionIntensity {bprov.get('emissionIntensity')} differs from live material {beacon_mat} serialized alpha-derived intensity {live_intensity:.3f}")
                prov_tint = bprov.get("emissionTint") or []
                if len(prov_tint) != 3 or any(abs(float(prov_tint[i]) - live_tint[i]) > 0.02 for i in range(3)):
                    bad(f"[phase2:{key}] provenance beacon emissionTint {bprov.get('emissionTint')} differs from live material {beacon_mat} ({live_tint[0]:.3f},{live_tint[1]:.3f},{live_tint[2]:.3f})")
                if abs(float(bprov.get("emissionMaxChannel")) - live_max) > 0.02:
                    bad(f"[phase2:{key}] provenance beacon emissionMaxChannel {bprov.get('emissionMaxChannel')} differs from live material {beacon_mat} ({live_max:.3f})")
            bm_meta = bprov.get("beam", {})
            if not bm_meta.get("integratedIntoTargetMesh") or bm_meta.get("material") != beacon_mat:
                bad(f"[phase2:{key}] provenance beacon beam metadata missing/mismatched (authored beam must be integrated in target mesh using {beacon_mat})")
            elif bm_meta.get("topLocalY") is None or bm_meta["topLocalY"] < 30.0:
                bad(f"[phase2:{key}] beacon beam topLocalY {bm_meta.get('topLocalY')} is too low to read as a beam")

        model_by_fbxguid = {}
        expected_prefab_by_model = {}
        for model in (cfg["targetModel"], cfg["debrisModel"]):
            info = prov.get("assets", {}).get(model)
            if info is None:
                bad(f"[phase2:{key}] provenance missing model {model}")
                continue
            fbx = os.path.join(ROOT, info["modelFbx"])
            if not os.path.exists(fbx) or sha256(fbx) != info["fbxSha256"]:
                bad(f"[phase2:{key}] FBX hash mismatch/missing: {info['modelFbx']}")
            elif guid_of(fbx + ".meta") != info["fbxGuid"]:
                bad(f"[phase2:{key}] FBX meta GUID mismatch: {info['modelFbx']}")
            src = info.get("sourceBlend")
            if not src or not os.path.exists(src) or sha256(src) != info.get("sourceBlendSha256"):
                bad(f"[phase2:{key}] source .blend missing/hash mismatch for {model}")
            lod_files = info.get("lodFiles", [])
            if len(lod_files) != 2:
                bad(f"[phase2:{key}] {model}: expected 2 LOD FBX files (LOD1/LOD2), found {len(lod_files)}")
            for lod in lod_files:
                lp = os.path.join(ROOT, lod["fbx"])
                if not os.path.exists(lp) or sha256(lp) != lod["fbxSha256"]:
                    bad(f"[phase2:{key}] LOD FBX hash mismatch/missing: {lod['fbx']}")
                if lod.get("fbxGuid"):
                    if guid_of(lp + ".meta") != lod["fbxGuid"]:
                        bad(f"[phase2:{key}] LOD FBX meta GUID mismatch: {lod['fbx']}")
                    model_by_fbxguid[lod["fbxGuid"]] = model
            expected_prefab = prefab_path_for(cfg["title"], model)
            expected_prefab_by_model[model] = expected_prefab
            if info.get("prefabs") != [expected_prefab]:
                bad(f"[phase2:{key}] {model}: provenance prefab path {info.get('prefabs')} differs from canonical {expected_prefab}")
            for prefab_path in info.get("prefabs", []):
                full = os.path.join(ROOT, prefab_path)
                if not os.path.exists(full) or sha256(full) != info.get("prefabSha256"):
                    bad(f"[phase2:{key}] Prefab missing/hash mismatch: {prefab_path}")
                elif guid_of(full + ".meta") not in info.get("prefabGuids", []):
                    bad(f"[phase2:{key}] Prefab GUID mismatch: {prefab_path}")
            model_by_fbxguid[info["fbxGuid"]] = model

        # ---- overlay + presenter
        overlay = prov.get("overlay", {})
        overlay_path = os.path.join(ROOT, overlay.get("prefab", ""))
        overlay_txt = read(overlay_path) if os.path.exists(overlay_path) else ""
        target_guid = prov.get("assets", {}).get(cfg["targetModel"], {}).get("prefabGuids", [None])[0]
        debris_guid = prov.get("assets", {}).get(cfg["debrisModel"], {}).get("prefabGuids", [None])[0]
        if not os.path.exists(overlay_path) or sha256(overlay_path) != overlay.get("prefabSha256") or guid_of(overlay_path + ".meta") != overlay.get("prefabGuid"):
            bad(f"[phase2:{key}] overlay prefab missing/hash/guid mismatch: {overlay.get('prefab')}")
        if "Collider:" in overlay_txt or not overlay.get("colliderFree", False):
            bad(f"[phase2:{key}] overlay prefab must be collider-free")
        if "StageHardwarePresenter" not in overlay_txt or not overlay.get("usesStageHardwarePresenter", False):
            bad(f"[phase2:{key}] overlay does not use StageHardwarePresenter")
        pf = overlay.get("presenterFields", {})
        if pf.get("targetPrefab") != target_guid or not target_guid:
            bad(f"[phase2:{key}] overlay presenter targetPrefab is not bound to the canonical target prefab")
        if pf.get("debrisPrefab") != debris_guid or not debris_guid:
            bad(f"[phase2:{key}] overlay presenter debrisPrefab is not bound to the canonical debris prefab")
        if not overlay.get("presenterScriptGuidMatches", False):
            bad(f"[phase2:{key}] overlay presenter script GUID does not match StageHardwarePresenter.cs")
        live_target = re.search(r"targetPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt)
        live_debris = re.search(r"debrisPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", overlay_txt)
        if not live_target or live_target.group(1) != target_guid:
            bad(f"[phase2:{key}] live overlay targetPrefab reference differs from canonical target prefab")
        if not live_debris or live_debris.group(1) != debris_guid:
            bad(f"[phase2:{key}] live overlay debrisPrefab reference differs from canonical debris prefab")

        # ---- stage config wiring (live read; stale provenance fails)
        sw = prov.get("stageWiring", {})
        cfg_path = os.path.join(ROOT, sw.get("config", ""))
        if not os.path.exists(cfg_path):
            bad(f"[phase2:{key}] Stage config missing: {sw.get('config')}")
            cfg_txt = ""
        else:
            cfg_txt = read(cfg_path)
            if sw.get("configSha256") and sha256(cfg_path) != sw["configSha256"]:
                bad(f"[phase2:{key}] Stage config changed since provenance generation (stale wiring)")
            for label, guids in (("rocket", sw.get("rocketPrefabGuids", [])), ("launcher", sw.get("launcherPrefabGuids", []))):
                if len(guids) != 4 or not all(g and g in cfg_txt for g in guids):
                    bad(f"[phase2:{key}] Stage config is missing a {label} hardware prefab reference")
            m_env = re.search(r"^\s*EnvironmentHardware:\s*\{fileID:\s*\d+,\s*guid:\s*([0-9a-f]{32})", cfg_txt, re.M)
            live_env_guid = m_env.group(1) if m_env else None
            if not live_env_guid:
                bad(f"[phase2:{key}] Stage config EnvironmentHardware is missing/not wired to the overlay prefab")
            elif live_env_guid != overlay.get("prefabGuid"):
                bad(f"[phase2:{key}] Stage config EnvironmentHardware GUID {live_env_guid} differs from overlay prefab GUID {overlay.get('prefabGuid')}")
            if sw.get("environmentHardwareGuid") != overlay.get("prefabGuid") or sw.get("overlayGuid") != overlay.get("prefabGuid"):
                bad(f"[phase2:{key}] provenance overlay/environmentHardware GUID mismatch")
            if not sw.get("configReferencesAll", False):
                bad(f"[phase2:{key}] provenance configReferencesAll is false")

        # ---- canonical per-stage manifest entries
        stage_entries = [a for a in p2_entries if a.get("stage") == cfg["stageKey"]]
        canonical_ids = {cfg["targetEntry"], cfg["beaconEntry"]}
        seen = {a.get("id") for a in stage_entries}
        for aid in sorted(canonical_ids):
            if aid not in seen:
                fail(f"[phase2:{key}] Missing canonical Phase 2 entry {aid} for stage {cfg['stageKey']}")
        for a in stage_entries:
            if a.get("id") not in canonical_ids:
                fail(f"[phase2:{key}] Unexpected/substituted Phase 2 entry for {cfg['stageKey']}: {a.get('id')}")
        if len(stage_entries) != 2:
            fail(f"[phase2:{key}] expected exactly 2 canonical Phase 2 entries (1 target + 1 beacon), found {len(stage_entries)}")

        by_id_stage = {a.get("id"): a for a in stage_entries}
        target_entry = by_id_stage.get(cfg["targetEntry"])
        beacon_entry = by_id_stage.get(cfg["beaconEntry"])
        bound_prefab_guids = set()

        def check_binding(model, binding, entry_id, budget, require_beacon=False):
            nonlocal checked_prefabs
            if model not in prov.get("assets", {}):
                return
            info = prov["assets"][model]
            expected_path = expected_prefab_by_model.get(model)
            bound_path = (binding.get("prefab") or "").replace("\\", "/")
            if bound_path != expected_path:
                fail(f"{entry_id}: bound prefab {bound_path} does not match canonical target prefab {expected_path}")
                return
            prefab_full = os.path.join(ROOT, bound_path)
            if not os.path.exists(prefab_full):
                fail(f"{entry_id}: bound prefab missing {bound_path}")
                return
            g = binding.get("prefabGuid")
            bound_prefab_guids.add(g)
            if guid_of(prefab_full + ".meta") != g:
                fail(f"{entry_id}: manifest binding prefab GUID differs from live prefab {bound_path}")
            if g not in info.get("prefabGuids", []):
                fail(f"{entry_id}: binding prefab GUID {g} is not a Phase 2 [{key}] provenance prefab for {model}")
            checked_prefabs += 1
            txt = read(prefab_full)
            live = parse_phase1_prefab(txt, mat_guid_to_name)
            if live["bad_slot"]:
                fail(f"{model}: {live['bad_slot']}")
            max_slots = live["max_slots"]
            mmax = budget.get("materials_max")
            if mmax is not None and max_slots > mmax:
                fail(f"{model}: {max_slots} material slots exceeds {entry_id} budget {mmax}")
            bad_mats = sorted(m for m in live["materials"] if m not in allowed)
            if bad_mats:
                fail(f"{model}: unmapped material(s) {bad_mats}")
            if sorted(live["materials"]) != sorted(binding.get("materials", [])):
                fail(f"{model}: prefab materials {sorted(live['materials'])} differ from manifest binding ({entry_id})")
            if live["has_collider"]:
                fail(f"{model}: hardware prefab must be collider-free")
            if "UV Box" in txt or "Generated_" in txt:
                fail(f"{model}: legacy generated mesh/name found in hardware prefab")
            if "guid: 0000000000000000e000000000000000" in txt:
                fail(f"{model}: built-in primitive mesh reference found")
            actual_lods = live["lod_levels"]
            if "LODGroup:" not in txt or actual_lods < 2:
                fail(f"{model}: missing authored LODGroup/LODs (found {actual_lods})")
            if budget.get("lods") is not None and actual_lods != budget["lods"]:
                fail(f"{model}: LOD count {actual_lods} exceeds/violates budget lods={budget['lods']} ({entry_id})")
            if binding.get("lodLevels") != actual_lods:
                fail(f"{model}: manifest binding lodLevels={binding.get('lodLevels')} differs from prefab LODs={actual_lods}")
            expected = sorted((str(s["fileID"]), s["fbxGuid"]) for s in binding.get("meshSubassets", []))
            if live["mesh_refs"] != expected:
                fail(f"{model}: prefab mesh subassets do not match manifest binding ({entry_id})")
            if info["fbxGuid"] not in [g2 for _, g2 in live["mesh_refs"]]:
                fail(f"{model}: prefab does not reference its authored FBX guid")
            if any(g2 not in model_by_fbxguid for _, g2 in live["mesh_refs"]):
                fail(f"{model}: prefab mesh references unknown FBX guid")
            elif any(model_by_fbxguid[g2] != model for _, g2 in live["mesh_refs"]):
                fail(f"{model}: prefab references a different model's FBX")
            if not info.get("shadowLod2Off", False):
                fail(f"{model}: LOD2 must have shadows disabled (shadow_lod_max={budget.get('shadow_lod_max')})")
            ulods = info.get("unityLodTris", [])
            blods = info.get("lodTris", [])
            uslots = info.get("unityLodMaterialSlots", [])
            bmats = info.get("lodMaterialCounts", [])
            if len(ulods) != actual_lods:
                fail(f"{model}: Unity mesh stats LOD count {len(ulods)} != prefab LOD count {actual_lods}")
            if len(blods) != actual_lods:
                fail(f"{model}: Blender LOD stats count {len(blods)} != prefab LOD count {actual_lods}")
            if mmax is not None:
                for idx, cnt in enumerate(uslots):
                    if cnt > mmax:
                        fail(f"{model}: LOD{idx} uses {cnt} material slots > budget {mmax} ({entry_id})")
                for idx, cnt in enumerate(bmats):
                    if cnt > mmax:
                        fail(f"{model}: LOD{idx} uses {cnt} materials > budget {mmax} ({entry_id})")
            for idx, limit_key in enumerate(("lod0_tris", "lod1_tris", "lod2_tris")):
                limit = budget.get(limit_key)
                if limit is None:
                    continue
                if idx >= len(ulods):
                    if limit > 0:
                        fail(f"{model}: missing LOD{idx} required by {entry_id} budget")
                    continue
                if ulods[idx] > limit:
                    fail(f"{model}: LOD{idx} has {ulods[idx]} tris > budget {limit} ({entry_id})")
                if idx < len(blods) and blods[idx] is not None and blods[idx] > limit:
                    fail(f"{model}: Blender LOD{idx} has {blods[idx]} tris > budget {limit} ({entry_id})")
            if require_beacon:
                if beacon_mat not in live["materials"]:
                    fail(f"{model}: required {cfg['beaconColor']} beacon material {beacon_mat} missing from target prefab")
                for forbidden in cfg["forbiddenMaterials"]:
                    if forbidden in live["materials"]:
                        fail(f"{model}: forbidden beacon material {forbidden} found on {cfg['beaconColor']}-beacon stage {key}")

        # ---- target entry
        if target_entry is not None:
            entry_id = cfg["targetEntry"]
            if target_entry.get("status") != "implemented_phase2":
                fail(f"{entry_id}: status is {target_entry.get('status')!r} (expected implemented_phase2)")
            if target_entry.get("category") != "target_capital":
                fail(f"{entry_id}: category={target_entry.get('category')} must be target_capital")
            budget = target_entry.get("budget", {})
            for field in ("lods", "lod0_tris", "lod1_tris", "lod2_tris", "materials_max"):
                if target_capital.get(field) is not None and budget.get(field) != target_capital.get(field):
                    fail(f"{entry_id}: budget.{field}={budget.get(field)} differs from target_capital profile {target_capital.get(field)}")
            bindings = target_entry.get("hardwareBindings") or []
            expected_models = [cfg["targetModel"], cfg["debrisModel"]]
            expected_paths = [expected_prefab_by_model.get(m) for m in expected_models]
            bound_paths = [(b.get("prefab") or "").replace("\\", "/") for b in bindings]
            if len(bindings) != 2 or bound_paths != expected_paths:
                fail(f"{entry_id}: hardwareBindings must be exactly [targetPrefab, debrisPrefab]={expected_paths}, found {bound_paths}")
            else:
                check_binding(cfg["targetModel"], bindings[0], entry_id, budget, require_beacon=True)
                check_binding(cfg["debrisModel"], bindings[1], entry_id, budget)
                tb = target_entry.get("beacon", {})
                if tb.get("material") != beacon_mat or tb.get("color") != cfg["beaconColor"]:
                    fail(f"{entry_id}: manifest beacon metadata {tb} does not match required {beacon_mat}/{cfg['beaconColor']}")
                if bindings[0].get("prefabGuid") == bindings[1].get("prefabGuid"):
                    fail(f"{entry_id}: target and debris bindings share the same prefab GUID")
            if target_entry.get("artifacts"):
                fail(f"{entry_id}: hardware target entry must not carry UI/FX artifacts")

        # ---- beacon entry (integrated into target prefab; budget amended to target_capital profile)
        if beacon_entry is not None:
            entry_id = cfg["beaconEntry"]
            if beacon_entry.get("status") != "implemented_phase2":
                fail(f"{entry_id}: status is {beacon_entry.get('status')!r} (expected implemented_phase2)")
            if beacon_entry.get("category") != "pickup":
                fail(f"{entry_id}: category={beacon_entry.get('category')} must be pickup")
            bbudget = beacon_entry.get("budget", {})
            for field in ("lods", "lod0_tris", "lod1_tris", "lod2_tris", "materials_max", "primary_texture_px"):
                if target_capital.get(field) is not None and bbudget.get(field) != target_capital.get(field):
                    fail(f"{entry_id}: amended beacon budget.{field}={bbudget.get(field)} differs from target_capital profile {target_capital.get(field)}")
            if beacon_entry.get("sharedPrefabWith") != cfg["targetEntry"]:
                fail(f"{entry_id}: sharedPrefabWith={beacon_entry.get('sharedPrefabWith')} must reference {cfg['targetEntry']}")
            if beacon_entry.get("beaconMaterial") != beacon_mat or beacon_entry.get("beaconColor") != cfg["beaconColor"]:
                fail(f"{entry_id}: beaconMaterial/beaconColor must be {beacon_mat}/{cfg['beaconColor']}")
            bbindings = beacon_entry.get("hardwareBindings") or []
            if len(bbindings) != 1 or (bbindings[0].get("prefab") or "").replace("\\", "/") != expected_prefab_by_model.get(cfg["targetModel"]):
                fail(f"{entry_id}: beacon entry must bind exactly the integrated target prefab {expected_prefab_by_model.get(cfg['targetModel'])}")
            else:
                if bbindings[0].get("prefabGuid") != target_guid:
                    fail(f"{entry_id}: beacon binding prefab GUID differs from target prefab GUID")
                expected = sorted((str(s["fileID"]), s["fbxGuid"]) for s in bbindings[0].get("meshSubassets", []))
                tinfo = prov.get("assets", {}).get(cfg["targetModel"], {})
                tp = os.path.join(ROOT, expected_prefab_by_model.get(cfg["targetModel"], "___"))
                if os.path.exists(tp):
                    tlive = parse_phase1_prefab(read(tp), mat_guid_to_name)
                    if tlive["mesh_refs"] != expected:
                        fail(f"{entry_id}: beacon binding meshSubassets do not match target prefab mesh refs")
                    if tlive["max_slots"] > bbudget.get("materials_max", 0):
                        fail(f"{entry_id}: target prefab {tlive['max_slots']} material slots exceeds beacon budget {bbudget.get('materials_max')}")
                    if beacon_mat not in tlive["materials"]:
                        fail(f"{entry_id}: beacon material {beacon_mat} missing from bound target prefab")
                    for forbidden in cfg["forbiddenMaterials"]:
                        if forbidden in tlive["materials"]:
                            fail(f"{entry_id}: forbidden material {forbidden} found in bound target prefab")
                ulods = tinfo.get("unityLodTris", [])
                for idx, limit_key in enumerate(("lod0_tris", "lod1_tris", "lod2_tris")):
                    limit = bbudget.get(limit_key)
                    if limit is not None and idx < len(ulods) and ulods[idx] > limit:
                        fail(f"{entry_id}: LOD{idx} has {ulods[idx]} tris > budget {limit}")
            amend = next((c for c in amendments if c.get("id") == beacon_entry.get("budgetAmendment") or c.get("entries") == entry_id), None)
            if not amend or "target_capital" not in str(amend.get("to", "")):
                fail(f"{entry_id}: missing documented budget amendment to target_capital profile in manifest budgetAmendments")
            if "pickup.target_beacon." in str(amend.get("entries", "")) and amend.get("entries") != entry_id:
                fail(f"{entry_id}: budget amendment entry mismatch {amend.get('entries')}")
            if beacon_entry.get("artifacts"):
                fail(f"{entry_id}: integrated beacon entry must not carry UI/FX artifacts")

        # ---- every provenance prefab must be bound; phase 2 scope recomputed
        for model, info in prov.get("assets", {}).items():
            for pg in info.get("prefabGuids", []):
                if pg not in bound_prefab_guids:
                    bad(f"[phase2:{key}] Provenance prefab not bound in manifest Phase 2 entries: {model}")
        if stage_ok:
            n_fbx = len(prov.get("assets", {}))
            n_lod = sum(len(i.get("lodFiles", [])) for i in prov.get("assets", {}).values())
            ok(f"Phase 2 [{key}] provenance hashes, {n_fbx} FBX + {n_lod} LOD FBX, {cfg['beaconColor']} beacon material {beacon_mat}, overlay/presenter and config EnvironmentHardware wiring verified")

    # ---- Phase 2 scope reconciliation (recomputed from manifest, never trusting stored summaries)
    if stage_filter is None:
        required = len(p2_entries)
        impl_hw = sum(1 for a in p2_entries if a.get("status") == "implemented_phase2" and a.get("hardwareBindings"))
        impl_total = sum(1 for a in p2_entries if a.get("status") == "implemented_phase2")
        pending = [a.get("id") for a in p2_entries if a.get("status") != "implemented_phase2"]
        scope = manifest.get("phase2_scope", {})
        if required != 6:
            fail(f"phase2_scope must cover all 6 required Phase 2 entries (found {required})")
        if scope.get("required") != required:
            fail(f"phase2_scope.required={scope.get('required')} differs from required phase entries={required}")
        if scope.get("implemented_hardware") != impl_hw or scope.get("implemented_total") != impl_total:
            fail("phase2_scope implemented counts do not match actual manifest entries")
        if scope.get("pending") != pending:
            fail("phase2_scope.pending differs from actual unimplemented Phase 2 entries")
        for k, c in P2_STAGES.items():
            st_entries = [a for a in p2_entries if a.get("stage") == c["stageKey"]]
            st_impl = sum(1 for a in st_entries if a.get("status") == "implemented_phase2")
            st = scope.get("stages", {}).get(c["stageKey"])
            if not st or st.get("required") != 2 or st.get("implemented") != st_impl or len(st_entries) != 2:
                fail(f"phase2_scope.stages.{c['stageKey']} counts do not match actual manifest entries")
            elif st.get("beaconMaterial") != c["beaconMaterial"] or st.get("beaconColor") != c["beaconColor"]:
                fail(f"phase2_scope.stages.{c['stageKey']} beacon metadata does not match required {c['beaconMaterial']}/{c['beaconColor']}")
        all_impl = [a for a in manifest["assets"] if str(a.get("status", "")).startswith("implemented_")]
        legacy = len(manifest["assets"]) - len(all_impl)
        summary = manifest.get("scopeSummary", {})
        if (summary.get("phase2_implemented") != impl_total or summary.get("legacy_remaining") != legacy
                or summary.get("implemented_total") != len(all_impl) or summary.get("total") != len(manifest["assets"])):
            fail("scopeSummary counts do not match recomputed manifest implementation/legacy totals (phase 2)")
        out("SCOPE required_phase2=%d implemented_total=%d (hardware=%d) pending=%d legacy_remaining=%d" % (
            required, impl_total, impl_hw, len(pending), legacy))
        if pending:
            out("PENDING_PHASE2 " + ", ".join(pending))
        if gate in ("2", "3", "4", "5") and pending:
            fail("Gate %s final mode: %d required Phase 2 entries are still pending" % (gate, len(pending)))
    else:
        stage_key = P2_STAGES[stage_filter]["stageKey"]
        st_entries = [a for a in p2_entries if a.get("stage") == stage_key]
        st_impl = sum(1 for a in st_entries if a.get("status") == "implemented_phase2")
        st = manifest.get("phase2_scope", {}).get("stages", {}).get(stage_key, {})
        if len(st_entries) != 2 or st.get("required") != 2 or st.get("implemented") != st_impl:
            fail(f"phase2_scope.stages.{stage_key} counts do not match actual manifest entries")
        pending_stage = [a.get("id") for a in st_entries if a.get("status") != "implemented_phase2"]
        if gate in ("2", "3", "4", "5") and pending_stage:
            fail(f"Gate {gate} final mode [{stage_key}]: {len(pending_stage)} required Phase 2 entries are still pending")
        out("SCOPE stage=%s required_phase2=2 implemented_total=%d pending=%d" % (stage_key, st_impl, len(pending_stage)))
    if checked_prefabs:
        ok("Checked %d Phase 2 target/debris prefabs (LODGroup levels, serialized material slots, triangle budgets, mesh bindings, beacon material) against per-entry manifest budgets" % checked_prefabs)


def parse_phase3_prefab(txt, mat_guid_to_name):
    blocks = re.findall(r"m_Materials:\s*\n((?:\s*-\s*\{[^\n]+\}\s*\n)+)", txt)
    slot_counts = []
    mats = set()
    unknown = []
    for block in blocks:
        lines = re.findall(r"^\s*-\s*\{[^\n]+\}\s*$", block, re.M)
        if not lines:
            continue
        slot_counts.append(len(lines))
        for line in lines:
            gm = re.search(r"guid: ([0-9a-f]{32})", line)
            if not gm:
                continue
            g = gm.group(1)
            if g in mat_guid_to_name:
                mats.add(mat_guid_to_name[g])
            else:
                unknown.append(g)
                mats.add(g)
    mesh_refs = sorted((str(int(f)), g) for f, g in set(re.findall(r"m_Mesh: \{fileID: (-?\d+), guid: ([0-9a-f]{32})", txt)))
    lod_levels = len(re.findall(r"^\s*-\s*screenRelativeHeight:", txt, re.M))
    return {
        "slotCounts": slot_counts, "maxSlots": max(slot_counts) if slot_counts else 0,
        "materials": sorted(mats), "unknownMaterialGuids": sorted(set(unknown)),
        "meshSubassets": mesh_refs, "lodLevels": lod_levels if lod_levels else 1,
        "hasCollider": "Collider:" in txt,
        "hasLegacyMesh": ("UV Box" in txt or "Generated_" in txt or "guid: 0000000000000000e000000000000000" in txt),
        "shadows": p2.shadow_lod_policy(txt),
    }


def p3_catalog_thumbnail_guid(txt, entry_id):
    m = re.search(r"-\s*Id:\s*" + re.escape(entry_id) + r"\b(.*?)(?=^\s*-\s*Id:|\Z)", txt, re.S | re.M)
    if not m:
        return None
    tm = re.search(r"Thumbnail:\s*\{[^}]*guid:\s*([0-9a-f]{32})", m.group(1))
    return tm.group(1) if tm else None


def validate_phase3(manifest, gate, stage_filter):
    all_by_id = {a.get("id"): a for a in manifest.get("assets", [])}
    p3_entries = [a for a in manifest.get("assets", []) if a.get("phase") == "3"]
    entry_by_id = {a.get("id"): a for a in p3_entries}
    checked_models = 0
    checked_stages = 0
    expected_overlay_counts = {"arctic": ("MoveToBody::", 0, "ToDetails::", 2), "volcanic": ("MoveToBody::", 3, "ToDetails::", 0), "megapolis": ("MoveToBody::", 2, "ToDetails::", 0)}
    try:
        unity_stats_path = os.path.join(P3, "unity-mesh-stats.json")
        unity_stats = json.load(open(unity_stats_path, encoding="utf-8"))
        unity_stats_sha = p2.sha256(unity_stats_path)
        unity_overlay_by_stage = {o["stage"]: o for o in unity_stats["overlays"]}
    except Exception as exc:
        fail(f"Phase 3 unity-mesh-stats.json unreadable: {exc}")
        return

    flight_fx_txt = read(os.path.join(ROOT, "Assets", "Game", "Core", "FlightEffects.cs"))
    presenter_txt = read(os.path.join(ROOT, "Assets", "Game", "Core", "StageHardwarePresenter.cs"))
    presenter_script_guid = guid_of(os.path.join(ROOT, "Assets", "Game", "Core", "StageHardwarePresenter.cs.meta"))
    catalog_path = os.path.join(ROOT, "Assets", "Game", "GeneratedCore", "StageCatalog.asset")
    catalog_txt = read(catalog_path) if os.path.exists(catalog_path) else ""

    for key, cfg in P3_STAGES.items():
        if stage_filter and stage_filter != key:
            continue
        checked_stages += 1
        title = cfg["title"]
        before = len(failures)

        def bad(msg, _key=key):
            fail(f"[phase3:{_key}] {msg}")

        prov_path = os.path.join(P3, f"provenance-{key}.json")
        if not os.path.exists(prov_path):
            bad("missing provenance file " + os.path.relpath(prov_path, ROOT))
            continue
        try:
            prov = json.load(open(prov_path, encoding="utf-8"))
        except Exception as exc:
            bad(f"provenance unreadable: {exc}")
            continue
        content = os.path.join(CONTENT3, title)

        # ---- pipeline hashes (blender/content/runtime/editor scripts, logs, stats)
        for group, base in (("scriptsSha256", os.path.join(ROOT, "Tools", "RealHardware", "blender")),
                            ("contentScriptsSha256", os.path.join(ROOT, "Tools", "RealHardware")),
                            ("runtimeSha256", ROOT), ("editorSha256", ROOT)):
            for name, digest in prov.get("pipeline", {}).get(group, {}).items():
                p = os.path.join(base, name)
                if not os.path.exists(p) or p2.sha256(p) != digest:
                    bad(f"{group} hash mismatch/missing: {name}")
        for path_key, sha_key in (("blenderMeshStats", "blenderMeshStatsSha256"), ("lodMeshStats", "lodMeshStatsSha256"),
                                  ("unityMeshStats", "unityMeshStatsSha256"), ("blenderBuildLog", "blenderBuildLogSha256"),
                                  ("unityBuildLog", "unityBuildLogSha256"), ("contentBuildLog", "contentBuildLogSha256")):
            relp = prov.get("pipeline", {}).get(path_key)
            if not relp:
                bad(f"pipeline missing {path_key}")
                continue
            full = os.path.join(ROOT, relp)
            if not os.path.exists(full) or p2.sha256(full) != prov["pipeline"].get(sha_key):
                bad(f"pipeline {path_key} hash mismatch/missing: {relp}")
        if prov.get("pipeline", {}).get("unityMeshStatsSha256") != unity_stats_sha:
            bad("unity stats sha differs from provenance")

        # ---- materials map
        mat_guid_to_name = {}
        for mname, mmeta in prov.get("materials", {}).items():
            mp = os.path.join(ROOT, mmeta.get("asset", ""))
            if not os.path.exists(mp) or guid_of(mp + ".meta") != mmeta.get("guid"):
                bad(f"material asset/guid mismatch: {mname}")
            mat_guid_to_name[mmeta.get("guid")] = mname

        # ---- models + prefabs + per-entry budgets/bindings
        models = prov.get("models", {})
        expected_profiles = {eid: P3_BUDGET_PROFILES[prof] for eid, prof in P3_ENTRY_PROFILE.items() if eid in cfg["entries"]}
        # Phase 4 adds the authored pickup wrapper Prefabs/World/CashCore.prefab to the same stage content root;
        # it is validated by validate_phase4 (not a Phase 3 world landmark model), so exclude it here.
        disk_prefabs = sorted(os.path.splitext(os.path.basename(p))[0]
                              for p in glob.glob(os.path.join(content, "Prefabs", "World", "*.prefab"))
                              if os.path.splitext(os.path.basename(p))[0] != "CashCore")
        if sorted(models.keys()) != disk_prefabs:
            bad(f"provenance models do not match Prefabs/World on disk (missing={sorted(set(disk_prefabs)-set(models))}, extra={sorted(set(models)-set(disk_prefabs))})")
        bindings_by_entry = {}
        for entry_id in expected_profiles:
            e = entry_by_id.get(entry_id)
            if not e:
                bad(f"missing manifest entry {entry_id}")
                continue
            if e.get("status") != "implemented_phase3":
                bad(f"{entry_id}: status is {e.get('status')!r} (expected implemented_phase3)")
            if not e.get("hardwareBindings"):
                bad(f"{entry_id}: implemented hardware entry has no hardwareBindings")
            for b in e.get("hardwareBindings", []) or []:
                bindings_by_entry.setdefault(entry_id, []).append(b)
        models_per_entry = {eid: 0 for eid in expected_profiles}
        prev_overlay = prov.get("overlay", {})
        overlay_guid = prev_overlay.get("prefabGuid")
        overlay_txt = read(os.path.join(ROOT, prev_overlay.get("prefab", "___"))) if prev_overlay.get("prefab") else ""
        for model, info in models.items():
            entry_id = info.get("entry")
            if entry_id not in expected_profiles:
                bad(f"{model}: provenance entry {entry_id!r} is not a Phase 3 hardware entry for {key}")
                continue
            models_per_entry[entry_id] += 1
            entry = entry_by_id.get(entry_id, {})
            budget = entry.get("budget", {})
            expected_profile = expected_profiles[entry_id]
            profile_name = P3_ENTRY_PROFILE[entry_id]
            for field, val in expected_profile.items():
                if budget.get(field) != val:
                    bad(f"{entry_id}: manifest budget.{field}={budget.get(field)!r} differs from canonical {profile_name} profile {val!r}")
            # source FBX / blend / LOD hashes and guids
            fbx = os.path.join(ROOT, info.get("modelFbx", ""))
            if not os.path.exists(fbx) or p2.sha256(fbx) != info.get("fbxSha256") or guid_of(fbx + ".meta") != info.get("fbxGuid"):
                bad(f"{model}: FBX missing/hash/guid mismatch ({info.get('modelFbx')})")
            blend = info.get("sourceBlend", "")
            if not blend or not os.path.exists(blend) or p2.sha256(blend) != info.get("sourceBlendSha256"):
                bad(f"{model}: source .blend missing/hash mismatch")
            lod_paths = info.get("lodFiles", [])
            if len(lod_paths) != info.get("lodLevels", 0) - 1:
                bad(f"{model}: LOD file count {len(lod_paths)} != lodLevels-1 ({info.get('lodLevels')})")
            for lf in lod_paths:
                lp = os.path.join(ROOT, lf.get("fbx", ""))
                if not os.path.exists(lp) or p2.sha256(lp) != lf.get("fbxSha256") or guid_of(lp + ".meta") != lf.get("fbxGuid"):
                    bad(f"{model}: LOD{lf.get('level')} FBX missing/hash/guid mismatch")
            # prefab live parse
            prefab_rel = info.get("prefab", "")
            prefab_path = os.path.join(ROOT, prefab_rel)
            if not os.path.exists(prefab_path):
                bad(f"{model}: prefab missing ({prefab_rel})")
                continue
            if p2.sha256(prefab_path) != info.get("prefabSha256") or guid_of(prefab_path + ".meta") != info.get("prefabGuid"):
                bad(f"{model}: prefab missing/hash/guid mismatch ({prefab_rel})")
            live = parse_phase3_prefab(read(prefab_path), mat_guid_to_name)
            if live["hasCollider"]:
                bad(f"{model}: prefab contains a collider (hardware must be visual-only)")
            if live["hasLegacyMesh"]:
                bad(f"{model}: prefab references legacy/primitive mesh")
            if live["unknownMaterialGuids"]:
                bad(f"{model}: unmapped material GUIDs {live['unknownMaterialGuids']}")
            if live["lodLevels"] != info.get("lodLevels"):
                bad(f"{model}: live LOD level count {live['lodLevels']} != provenance {info.get('lodLevels')}")
            if live["lodLevels"] < 2 or "LODGroup:" not in read(prefab_path):
                bad(f"{model}: missing authored LODGroup")
            if live["materials"] != sorted(info.get("materials", [])):
                bad(f"{model}: live prefab materials {live['materials']} != provenance {sorted(info.get('materials', []))}")
            if live["maxSlots"] != info.get("materialSlots"):
                bad(f"{model}: live material slots {live['maxSlots']} != provenance {info.get('materialSlots')}")
            live_mesh = live["meshSubassets"]
            prov_mesh = sorted((str(int(s["fileID"])), s["fbxGuid"]) for s in info.get("meshSubassets", []))
            if live_mesh != prov_mesh:
                bad(f"{model}: live prefab mesh subassets differ from provenance")
            # Per-entry budget checks
            lods = info.get("unityLodTris", [])
            src_lods = info.get("lodTris", [])
            if len(lods) != info.get("lodLevels") or len(src_lods) != info.get("lodLevels"):
                bad(f"{model}: LOD triangle list length mismatch")
            if budget.get("lods") is not None and live["lodLevels"] != budget["lods"]:
                bad(f"{model}: {live['lodLevels']} LODs violates {entry_id} budget lods={budget['lods']}")
            if live["maxSlots"] > budget.get("materials_max", -1):
                bad(f"{model}: {live['maxSlots']} material slots exceeds {entry_id} budget {budget.get('materials_max')}")
            for idx, tri in enumerate(lods):
                lim = budget.get(f"lod{idx}_tris", 0)
                if lim is not None and tri > lim:
                    bad(f"{model}: LOD{idx} has {tri} tris > budget {lim} ({entry_id})")
                if idx < len(src_lods) and src_lods[idx] > lim:
                    bad(f"{model}: source LOD{idx} has {src_lods[idx]} tris > budget {lim} ({entry_id})")
            shadow_max = budget.get("shadow_lod_max", 1)
            # live Unity shadow flags are stored on MeshRenderer docs; parse by LOD node name
            for lvl in range(live["lodLevels"]):
                cast = live["shadows"].get(lvl, 1)
                should_cast = lvl <= shadow_max
                if (cast != 0) != should_cast:
                    bad(f"{model}: LOD{lvl} shadow cast flag {cast} violates shadow_lod_max={shadow_max}")
            # mesh stats consistency: live unity stats row matches provenance, source lod stats equal
            urow = next((m for m in unity_stats.get("models", []) if m.get("stage") == key and m.get("model") == model), None)
            if urow is None:
                bad(f"{model}: missing row in unity-mesh-stats.json")
            else:
                if [l["triangles"] for l in urow.get("lods", [])] != lods or [l["materialSlots"] for l in urow.get("lods", [])] != info.get("unityLodMaterialSlots"):
                    bad(f"{model}: unity-mesh-stats row differs from provenance")
            if [src_lods[0]] + [lf.get("triangles") for lf in lod_paths] != src_lods:
                bad(f"{model}: source LOD tris inconsistent")
            # manifest binding must exist and match
            bindings = bindings_by_entry.get(entry_id, [])
            hit = next((b for b in bindings if b.get("prefab") == prefab_rel or b.get("model") == model), None)
            if hit is None:
                bad(f"{model}: prefab not listed in {entry_id}.hardwareBindings")
            else:
                if hit.get("prefab") != prefab_rel or hit.get("prefabGuid") != info.get("prefabGuid"):
                    bad(f"{model}: binding prefab path/GUID mismatch")
                if hit.get("lodLevels") != live["lodLevels"]:
                    bad(f"{model}: binding lodLevels {hit.get('lodLevels')} != live {live['lodLevels']}")
                bm = sorted((str(int(s["fileID"])), s["fbxGuid"]) for s in hit.get("meshSubassets", []))
                if bm != live_mesh:
                    bad(f"{model}: binding meshSubassets do not match live prefab meshes")
                if sorted(hit.get("materials", [])) != live["materials"]:
                    bad(f"{model}: binding materials do not match live prefab materials")
            # overlay must actually place this prefab
            if info.get("prefabGuid") not in overlay_txt:
                bad(f"{model}: prefab GUID {info.get('prefabGuid')} not placed inside overlay prefab")
            checked_models += 1
        # binding counts per entry must match models in provenance (no stale/extra bindings)
        for entry_id, cnt in models_per_entry.items():
            if len(bindings_by_entry.get(entry_id, [])) != cnt:
                bad(f"{entry_id}: {len(bindings_by_entry.get(entry_id, []))} bindings for {cnt} authored prefabs")
        if sorted(models.values(), key=lambda x: x.get("prefab", "")) != sorted(
                [m for m in models.values()], key=lambda x: x.get("prefab", "")):
            pass

        # ---- overlay live prefab + presenter refs (Phase 2 target/debris preserved)
        if prev_overlay.get("colliderFree") is not True:
            bad("overlay provenance not colliderFree")
        o_info = unity_overlay_by_stage.get(key)
        if not o_info:
            bad("overlay missing from unity-mesh-stats.json")
        else:
            if prev_overlay.get("childCount") != o_info.get("childCount") or prev_overlay.get("movingHazardChildren") != o_info.get("movingHazardChildren") or prev_overlay.get("detailsChildren") != o_info.get("detailsChildren"):
                bad("overlay provenance counts differ from unity stats")
        ov_path = os.path.join(ROOT, prev_overlay.get("prefab", ""))
        if not os.path.exists(ov_path):
            bad("overlay prefab missing")
        else:
            if p2.sha256(ov_path) != prev_overlay.get("prefabSha256") or guid_of(ov_path + ".meta") != overlay_guid:
                bad("overlay prefab missing/hash/guid mismatch")
            live_ov = read(ov_path)
            if "Collider:" in live_ov:
                bad("overlay prefab contains a collider")
            live_instances = len(re.findall(r"^--- !u!1001 &", live_ov, re.M))
            if live_instances != prev_overlay.get("childCount"):
                bad(f"overlay live child prefab instance count {live_instances} != provenance childCount {prev_overlay.get('childCount')}")
            if prev_overlay.get("presenter", {}).get("scriptGuid") != presenter_script_guid or presenter_script_guid not in live_ov:
                bad("overlay presenter script GUID mismatch")
            target_entry = all_by_id.get(P2_STAGES[key]["targetEntry"], {})
            target_bindings = target_entry.get("hardwareBindings", [])
            expected_target_guid = target_bindings[0].get("prefabGuid") if len(target_bindings) > 0 else None
            expected_debris_guid = target_bindings[1].get("prefabGuid") if len(target_bindings) > 1 else None
            pres = prev_overlay.get("presenter", {})
            # Read the presenter fields from the live overlay too (catches mutated presenter refs even if provenance is stale).
            live_tm = re.search(r"targetPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", live_ov)
            live_dm = re.search(r"debrisPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", live_ov)
            live_target = live_tm.group(1) if live_tm else None
            live_debris = live_dm.group(1) if live_dm else None
            if (pres.get("targetPrefab") != expected_target_guid or pres.get("debrisPrefab") != expected_debris_guid
                    or live_target != expected_target_guid or live_debris != expected_debris_guid):
                bad("overlay presenter targetPrefab/debrisPrefab GUIDs do not preserve Phase 2 target/debris prefabs")
            pfx, n_move, dfx, n_details = expected_overlay_counts[key]
            if live_ov.count("value: " + pfx) != n_move:
                bad(f"overlay {pfx} child count {live_ov.count('value: ' + pfx)} != {n_move}")
            if live_ov.count("value: " + dfx) != n_details:
                bad(f"overlay {dfx} child count {live_ov.count('value: ' + dfx)} != {n_details}")
            if prev_overlay.get("movingHazardChildren") != n_move or prev_overlay.get("detailsChildren") != n_details:
                bad("overlay provenance moving/details child counts differ from specification")

        # ---- config wiring, ambience + victory cue
        config_path = os.path.join(ROOT, cfg["config"])
        if not os.path.exists(config_path):
            bad("stage config missing")
        else:
            config_txt = read(config_path)
            wired = prov.get("stageWiring", {})
            if p2.sha256(config_path) != wired.get("configSha256"):
                bad("config sha differs from provenance")
            if wired.get("overlayGuid") != overlay_guid or overlay_guid not in config_txt:
                bad("config EnvironmentHardware GUID is missing or does not match overlay")
            fields = p2.parse_config_fields(config_txt)
            if fields.get("environmentHardwareGuid") != overlay_guid:
                bad("live config EnvironmentHardware GUID differs from overlay")
            audio_entry = entry_by_id.get(cfg["audioEntry"], {})
            audio_arts = audio_entry.get("artifacts", []) if audio_entry else []
            audio_rel_expected = f"Assets/Game/Content/Hardware/{title}/Audio/{cfg['ambience']}"
            audio_path = os.path.join(ROOT, audio_rel_expected)
            if len(audio_arts) != 1:
                bad(f"{cfg['audioEntry']}: expected exactly one audio artifact")
                audio_art = {}
            else:
                audio_art = audio_arts[0]
                if audio_art.get("path") != audio_rel_expected:
                    bad(f"{cfg['audioEntry']}: artifact path {audio_art.get('path')} != {audio_rel_expected}")
                full_audio = verify_artifact_record("manifest " + cfg["audioEntry"], audio_art)
                if full_audio:
                    try:
                        with wave.open(full_audio, "rb") as w:
                            fmt = (w.getframerate(), w.getnchannels(), w.getsampwidth() * 8, w.getnframes())
                    except Exception as exc:
                        bad(f"ambience WAV unreadable: {exc}")
                        fmt = None
                    if fmt:
                        if fmt[0] != 22050 or fmt[1] != 1 or fmt[2] != 16:
                            bad(f"ambience WAV format {fmt[0]} Hz/{fmt[1]} ch/{fmt[2]} bit must be 22050/1/16")
                        if fmt[3] <= 0 or audio_art.get("durationSeconds", 0) <= 0:
                            bad("ambience WAV has no samples/duration")
                        if audio_art.get("rate") != fmt[0] or audio_art.get("channels") != fmt[1] or audio_art.get("bits") != fmt[2]:
                            bad("ambience artifact format metadata differs from live WAV")
            audio_guid = guid_of(audio_path + ".meta") if os.path.exists(audio_path) else None
            if audio_guid is None or audio_art.get("guid") != audio_guid:
                bad("ambience GUID missing or differs from artifact metadata")
            prov_audio = prov.get("artifacts", {}).get("audio", {}).get(cfg["audioEntry"], {})
            if prov_audio.get("sha256") != audio_art.get("sha256") or prov_audio.get("guid") != audio_art.get("guid") or prov_audio.get("path") != audio_art.get("path"):
                bad("audio manifest artifact differs from provenance record")
            if audio_guid and audio_guid not in config_txt:
                bad("stage config does not reference authored ambience GUID")
            m_amb = re.search(r"^\s*AmbientLoop:\s*(\{[^}]*\})?", config_txt, re.M)
            if not m_amb or audio_guid is None or audio_guid not in (m_amb.group(1) or ""):
                bad("config AmbientLoop does not reference the authored ambience clip")
            m_vic = re.search(r"^\s*VictoryCue:\s*(\{[^}]*\})?", config_txt, re.M)
            vic = m_vic.group(1) if m_vic else ""
            vg = re.search(r"guid: ([0-9a-f]{32})", vic)
            if not m_vic or "fileID: 0" in vic or not vg:
                bad("config VictoryCue missing/null")
            elif audio_guid and vg.group(1) == audio_guid:
                bad("VictoryCue must stay separate from AmbientLoop")
            elif vg.group(1) != wired.get("victoryCueGuid") or not wired.get("victoryCuePreserved"):
                bad("VictoryCue changed from provenance-preserved value")
            for label in ("RocketModels", "LauncherModels"):
                gm = re.search(r"^(\s*)%s:\s*\n((?:\s*-\s*\{[^\n]+\}\n)+)" % label, config_txt, re.M)
                guids = re.findall(r"guid: ([0-9a-f]{32})", gm.group(2)) if gm else []
                if len(guids) != 4 or any(not g for g in guids):
                    bad(f"config {label} must preserve 4 non-null prefab references")
                if wired.get("rocketPrefabGuids" if label == "RocketModels" else "launcherPrefabGuids") != guids:
                    bad(f"config {label} GUIDs differ from provenance")
            if wired.get("ambientLoopGuid") != audio_guid:
                bad("provenance AmbientLoop guid differs from live config/asset")

        # ---- hazard FX textures + hooks (arctic ice calving / volcanic lava geyser)
        if cfg["fxEntry"]:
            fx_entry = entry_by_id.get(cfg["fxEntry"], {})
            if fx_entry.get("status") != "implemented_phase3":
                bad(f"{cfg['fxEntry']}: status is {fx_entry.get('status')!r} (expected implemented_phase3)")
            arts = fx_entry.get("artifacts", []) or []
            art_by_name = {os.path.basename(a.get("path", "")): a for a in arts}
            if set(art_by_name.keys()) != set(cfg["fxTextures"]) or len(arts) != len(cfg["fxTextures"]):
                bad(f"{cfg['fxEntry']}: artifacts {sorted(art_by_name.keys())} do not match required FX texture set {sorted(cfg['fxTextures'])}")
            prov_fx = prov.get("artifacts", {}).get("fx", {}).get(cfg["fxEntry"], [])
            if isinstance(prov_fx, list) and {os.path.basename(a.get("path", "")) for a in prov_fx} != set(cfg["fxTextures"]):
                bad(f"{cfg['fxEntry']}: provenance FX texture set differs from required {sorted(cfg['fxTextures'])}")
            for tex in cfg["fxTextures"]:
                art = art_by_name.get(tex)
                if not art:
                    continue
                expected_path = "Assets/Game/Resources/Vfx/" + tex
                if art.get("path") != expected_path:
                    bad(f"{cfg['fxEntry']}: {tex} path {art.get('path')} != {expected_path}")
                full = verify_artifact_record("manifest " + cfg["fxEntry"] + "/" + tex, art)
                if full:
                    dims = png_dims(full)
                    if dims is None or dims[0] > 512 or dims[1] > 512 or dims[0] <= 0 or dims[1] <= 0:
                        bad(f"{cfg['fxEntry']}: {tex} dimensions {dims} exceed FX texture budget 512 px")
                    if (art.get("width"), art.get("height")) != dims:
                        bad(f"{cfg['fxEntry']}: {tex} artifact dimensions differ from live PNG")
                gm = guid_of(os.path.join(ROOT, expected_path) + ".meta")
                if not gm or art.get("guid") != gm:
                    bad(f"{cfg['fxEntry']}: {tex} GUID missing or differs from asset meta")
                # Resource must be loaded by FlightEffects.cs via Resources/Vfx/<name>
                stem = os.path.splitext(tex)[0]
                if f"Vfx/{stem}" not in flight_fx_txt:
                    bad(f"{cfg['fxEntry']}: FlightEffects.cs does not load Resources/Vfx/{stem} for {tex}")
            # provenance list entries must match manifest hashes
            for pa in prov_fx if isinstance(prov_fx, list) else []:
                ma = art_by_name.get(os.path.basename(pa.get("path", "")))
                if not ma or ma.get("sha256") != pa.get("sha256") or ma.get("guid") != pa.get("guid"):
                    bad(f"{cfg['fxEntry']}: manifest artifact differs from provenance FX record for {pa.get('path')}")
            if key == "arctic":
                if "CalvingBurst" not in flight_fx_txt or "Calving chunks" not in presenter_txt:
                    bad("fx.ice_calving hook missing (FlightEffects.CalvingBurst / StageHardwarePresenter Calving chunks trigger)")
            else:
                if "GeyserBurst" not in flight_fx_txt or "Lava geyser" not in presenter_txt:
                    bad("fx.lava_geyser hook missing (FlightEffects.GeyserBurst / StageHardwarePresenter Lava geyser trigger)")

        # ---- thumbnail artifact + live StageCatalog reference
        thumb_entry = entry_by_id.get(cfg["thumbEntry"], {})
        if thumb_entry.get("status") != "implemented_phase3":
            bad(f"{cfg['thumbEntry']}: status is {thumb_entry.get('status')!r} (expected implemented_phase3)")
        t_arts = thumb_entry.get("artifacts", []) or []
        if len(t_arts) != 1:
            bad(f"{cfg['thumbEntry']}: expected exactly one thumbnail artifact")
        else:
            t_art = t_arts[0]
            if t_art.get("path") != cfg["thumbnail"]:
                bad(f"{cfg['thumbEntry']}: artifact path {t_art.get('path')} != {cfg['thumbnail']}")
            full_t = verify_artifact_record("manifest " + cfg["thumbEntry"], t_art)
            t_dims = png_dims(full_t) if full_t else None
            if t_dims != (1280, 720):
                bad(f"{cfg['thumbEntry']}: thumbnail PNG dims {t_dims} must be 1280x720")
            t_guid = guid_of(os.path.join(ROOT, cfg["thumbnail"]) + ".meta") if os.path.exists(os.path.join(ROOT, cfg["thumbnail"])) else None
            if not t_guid or t_art.get("guid") != t_guid:
                bad(f"{cfg['thumbEntry']}: thumbnail GUID missing or differs from live asset meta")
            prev_art = prov.get("artifacts", {}).get("thumbnail", {}).get(cfg["thumbEntry"], {})
            if prev_art.get("sha256") != t_art.get("sha256") or prev_art.get("guid") != t_art.get("guid") or prev_art.get("previewSha256") != t_art.get("previewSha256"):
                bad(f"{cfg['thumbEntry']}: thumbnail manifest artifact differs from provenance")
            preview_path = os.path.join(ROOT, cfg["preview"])
            if not os.path.exists(preview_path) or p2.sha256(preview_path) != t_art.get("previewSha256"):
                bad(f"{cfg['thumbEntry']}: phase3 preview thumbnail copy missing/hash mismatch ({cfg['preview']})")
            if t_art.get("previewPath") != cfg["preview"]:
                bad(f"{cfg['thumbEntry']}: previewPath metadata mismatch")
            prov_cat = prov.get("catalog", {})
            if prov_cat.get("sha256") != p2.sha256(catalog_path):
                bad(f"{cfg['thumbEntry']}: StageCatalog asset hash differs from provenance (stale catalog snapshot)")
            live_cat_guid = p3_catalog_thumbnail_guid(catalog_txt, cfg["catalogEntry"])
            if live_cat_guid is None or t_guid is None or live_cat_guid != t_guid:
                bad(f"{cfg['thumbEntry']}: live StageCatalog entry {cfg['catalogEntry']} does not reference thumbnail GUID {t_guid} (found {live_cat_guid})")
            if prov_cat.get("thumbnailGuid") != t_guid or prov_cat.get("thumbnailPath") != cfg["thumbnail"] or not prov_cat.get("thumbnailLiveInCatalog"):
                bad(f"{cfg['thumbEntry']}: provenance catalog record is stale/inconsistent")

        if len(failures) == before:
            n_fbx = len(models)
            n_lod = sum(len(i.get("lodFiles", [])) for i in models.values())
            ok(f"Phase 3 [{key}] provenance hashes, {n_fbx} FBX + {n_lod} LOD FBX, hierarchical budget/LOD/material slots, overlay/presenter/config wiring, audio, FX and live thumbnail catalog reference verified")

    if stage_filter is None:
        # ---- Phase 3 scope reconciliation (recomputed from manifest, never trusting stored summaries)
        exp_ids = set(PHASE3_IDS)
        present = [a.get("id") for a in p3_entries]
        if len(p3_entries) != 27:
            fail(f"Phase 3 scope requires 27 entries, found {len(p3_entries)}")
        if any(a.get("phase") != "3" for a in p3_entries):
            fail("Non-canonical phase value among Phase 3 entries")
        if set(present) != exp_ids:
            fail(f"Phase 3 entry IDs differ from canonical set (missing={sorted(exp_ids-set(present))}, extra={sorted(set(present)-exp_ids)})")
        impl_entries = [a for a in p3_entries if a.get("status") == "implemented_phase3"]
        pending = [a.get("id") for a in p3_entries if a.get("status") != "implemented_phase3"]
        impl_hw = sum(1 for a in impl_entries if a.get("hardwareBindings"))
        impl_art = sum(1 for a in impl_entries if a.get("artifacts"))
        # hardware entries must not carry artifacts; artifact entries must not carry hardware bindings
        for a in p3_entries:
            aid = a.get("id")
            if a.get("status") == "implemented_phase3":
                if aid in P3_ENTRY_PROFILE:
                    if not a.get("hardwareBindings"):
                        fail(f"{aid}: Phase 3 hardware entry missing hardwareBindings")
                    if a.get("artifacts"):
                        fail(f"{aid}: Phase 3 hardware entry must not carry artifacts")
                else:
                    if not a.get("artifacts"):
                        fail(f"{aid}: Phase 3 artifact entry missing artifacts")
                    if a.get("hardwareBindings"):
                        fail(f"{aid}: Phase 3 artifact entry must not carry hardwareBindings")
        scope = manifest.get("phase3_scope", {})
        if scope.get("required") != 27:
            fail(f"phase3_scope.required={scope.get('required')} differs from 27")
        if scope.get("implemented_hardware") != impl_hw or scope.get("implemented_artifacts") != impl_art or scope.get("implemented_total") != len(impl_entries):
            fail("phase3_scope implemented counts do not match actual manifest entries")
        if impl_hw != 19 or impl_art != 8:
            fail(f"Phase 3 canonical split must be 19 hardware + 8 artifacts, got {impl_hw} + {impl_art}")
        if scope.get("pending") != pending:
            fail("phase3_scope.pending differs from actual unimplemented Phase 3 entries")
        st_scope = scope.get("stages", {})
        for key, cfg in P3_STAGES.items():
            st_entries = [a for a in p3_entries if a.get("stage") == cfg["stageKey"]]
            st_impl = sum(1 for a in st_entries if a.get("status") == "implemented_phase3")
            st = st_scope.get(cfg["stageKey"], {})
            if len(st_entries) != cfg["required"] or st.get("required") != cfg["required"] or st.get("implemented") != st_impl:
                fail(f"phase3_scope.stages.{cfg['stageKey']} counts do not match actual manifest entries (entries={len(st_entries)}, required={st.get('required')}, implemented={st.get('implemented')})")
            if st.get("hardware_entries") != cfg["hardwareEntries"] or st.get("artifact_entries") != cfg["artifactEntries"]:
                fail(f"phase3_scope.stages.{cfg['stageKey']} hardware/artifact split differs from canonical {cfg['hardwareEntries']}+{cfg['artifactEntries']}")
            if sorted(st.get("entries", [])) != sorted(cfg["entries"]):
                fail(f"phase3_scope.stages.{cfg['stageKey']}.entries differ from canonical IDs")
        if len(scope.get("provenance", [])) != 3 or any(not os.path.exists(os.path.join(ROOT, p)) for p in scope.get("provenance", [])):
            fail("phase3_scope.provenance list must reference 3 existing stage ledgers")
        # Phase 4 discipline: the 4 canonical Phase 4 entries are either still legacy_placeholder (pre-Phase 4) or
        # implemented_phase4 (bindings/artifacts/wiring are verified in detail by validate_phase4).
        p4 = [a for a in manifest["assets"] if a.get("phase") == "4"]
        if len(p4) != 4 or set(a.get("id") for a in p4) != set(PHASE4_IDS):
            fail(f"Phase 4 must contain exactly the 4 canonical entries, found {sorted(a.get('id') for a in p4)}")
        for a in p4:
            if a.get("status") == "legacy_placeholder":
                if a.get("hardwareBindings") or a.get("artifacts"):
                    fail(f"{a.get('id')}: legacy_placeholder Phase 4 entry must not carry bindings/artifacts")
            elif a.get("status") != "implemented_phase4":
                fail(f"{a.get('id')}: unexpected Phase 4 status {a.get('status')!r}")
        all_impl = [a for a in manifest["assets"] if str(a.get("status", "")).startswith("implemented_")]
        legacy = len(manifest["assets"]) - len(all_impl)
        summary = manifest.get("scopeSummary", {})
        checks = {
            "total": len(manifest["assets"]),
            "implemented_total": len(all_impl),
            "phase0_5_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase0.5"),
            "phase1_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase1"),
            "phase2_implemented": sum(1 for a in manifest["assets"] if a.get("status") == "implemented_phase2"),
            "phase3_implemented": len(impl_entries),
            "legacy_remaining": legacy,
        }
        for k, v in checks.items():
            if summary.get(k) != v:
                fail(f"scopeSummary.{k}={summary.get(k)!r} differs from recomputed {v}")
        p4_impl = sum(1 for a in p4 if a.get("status") == "implemented_phase4")
        if (checks["total"] != 94 or checks["phase0_5_implemented"] != 30 or checks["phase1_implemented"] != 27
                or checks["phase2_implemented"] != 6 or checks["phase3_implemented"] != 27
                or checks["implemented_total"] != 90 + p4_impl or checks["legacy_remaining"] != 4 - p4_impl
                or summary.get("phase4_implemented", 0) != p4_impl):
            fail(f"Unified scope summary mismatch: {checks} phase4_implemented={p4_impl} summary.phase4_implemented={summary.get('phase4_implemented')}")
        out("SCOPE required_phase3=27 implemented_total=%d (hardware=%d artifacts=%d) pending=%d legacy_remaining=%d" % (len(impl_entries), impl_hw, impl_art, len(pending), legacy))
        if pending:
            out("PENDING_PHASE3 " + ", ".join(pending))
        if gate in ("3", "4", "5") and pending:
            fail(f"Gate {gate} final mode: {len(pending)} required Phase 3 entries are still pending")
        if checked_models:
            ok(f"Checked {checked_models} Phase 3 world prefabs (LODGroup levels, serialized material slots incl. duplicates, triangle budgets, mesh bindings, shadow policy, collider-free) against per-entry manifest budgets")
    else:
        stage_key = P3_STAGES[stage_filter]["stageKey"]
        st_entries = [a for a in p3_entries if a.get("stage") == stage_key]
        pending_stage = [a.get("id") for a in st_entries if a.get("status") != "implemented_phase3"]
        if gate in ("3", "4", "5") and pending_stage:
            fail(f"Gate {gate} final mode [{stage_key}]: {len(pending_stage)} required Phase 3 entries are still pending")
        out("SCOPE stage=%s required_phase3=%d implemented_total=%d pending=%d" % (stage_key, P3_STAGES[stage_filter]["required"], len(st_entries) - len(pending_stage), len(pending_stage)))


def validate_phase4(manifest, gate, stage_filter):
    """Phase 4: 3 authored Bonus Cash Core pickup variants + overlay/presenter integration + shared pickup
    chime (audio.ui_pickup) wired into all four stage configs; cumulative Gate 4 closes the 94-entry manifest."""
    all_by_id = {a.get("id"): a for a in manifest.get("assets", [])}
    p4_entries = [a for a in manifest.get("assets", []) if isinstance(a.get("phase"), str) and a.get("phase") == "4"]
    entry_by_id = {a.get("id"): a for a in p4_entries}
    try:
        unity_stats_path = os.path.join(P4, "unity-mesh-stats.json")
        unity_stats = json.load(open(unity_stats_path, encoding="utf-8"))
        unity_stats_sha = p2.sha256(unity_stats_path)
        unity_overlay_by_stage = {o["stage"]: o for o in unity_stats["overlays"]}
        unity_model_by_stage = {m["stage"]: m for m in unity_stats["models"] if m.get("model") == "CashCore"}
        p3_stats = json.load(open(os.path.join(P3, "unity-mesh-stats.json"), encoding="utf-8"))
        p3_overlay_by_stage = {o["stage"]: o for o in p3_stats["overlays"]}
    except Exception as exc:
        fail(f"Phase 4 unity-mesh-stats.json unreadable: {exc}")
        return

    presenter_txt = read(os.path.join(ROOT, "Assets", "Game", "Core", "StageHardwarePresenter.cs"))
    stage_def_txt = read(os.path.join(ROOT, "Assets", "Game", "Core", "StageDefinition.cs"))
    audio_txt = read(os.path.join(ROOT, "Assets", "Game", "Core", "ArcadeAudio.cs"))
    bootstrap_txt = read(os.path.join(ROOT, "Assets", "Game", "Core", "GameBootstrap.cs"))
    stage_world_txt = read(os.path.join(ROOT, "Assets", "Game", "Core", "StageWorld.cs"))
    presenter_script_guid = guid_of(os.path.join(ROOT, "Assets", "Game", "Core", "StageHardwarePresenter.cs.meta"))

    # ---------------- shared pickup audio + four-stage PickupClip wiring
    shared_rel = "docs/real-hardware/phase4/provenance-shared.json"
    shared_path = os.path.join(ROOT, shared_rel)
    shared = None
    audio_guid = None
    if not os.path.exists(shared_path):
        fail("[phase4:shared] missing provenance file " + shared_rel)
    else:
        try:
            shared = json.load(open(shared_path, encoding="utf-8"))
        except Exception as exc:
            fail(f"[phase4:shared] provenance unreadable: {exc}")
    if shared:
        before = len(failures)

        def sbad(msg):
            fail(f"[phase4:shared] {msg}")

        for group, base in (("scriptsSha256", os.path.join(ROOT, "Tools", "RealHardware", "blender")),
                            ("contentScriptsSha256", os.path.join(ROOT, "Tools", "RealHardware")),
                            ("runtimeSha256", ROOT), ("editorSha256", ROOT)):
            for name, digest in shared.get("pipeline", {}).get(group, {}).items():
                p = os.path.join(base, name)
                if not os.path.exists(p) or p2.sha256(p) != digest:
                    sbad(f"{group} hash mismatch/missing: {name}")
        relp = shared.get("pipeline", {}).get("contentBuildLog")
        if not relp or not os.path.exists(os.path.join(ROOT, relp)) or p2.sha256(os.path.join(ROOT, relp)) != shared["pipeline"].get("contentBuildLogSha256"):
            sbad("pipeline contentBuildLog hash mismatch/missing")
        plog = shared.get("pipeline", {}).get("previewCaptureLog")
        if not plog or not os.path.exists(os.path.join(ROOT, plog)) or p2.sha256(os.path.join(ROOT, plog)) != shared["pipeline"].get("previewCaptureLogSha256"):
            sbad("pipeline previewCaptureLog hash mismatch/missing")
        previews = shared.get("previews", {})
        if sorted(previews.keys()) != sorted(P4_STAGES.keys()):
            sbad("shared provenance previews must cover the 3 stages")
        for pkey, entry_prev in previews.items():
            for kind, dims in (("scene", (1080, 2340)), ("asset", (1080, 1350))):
                rec = entry_prev.get(kind, {})
                ppath = os.path.join(ROOT, rec.get("path", ""))
                if not os.path.exists(ppath) or p2.sha256(ppath) != rec.get("sha256") or os.path.getsize(ppath) != rec.get("bytes"):
                    sbad(f"preview capture missing/hash mismatch: {pkey}/{kind}")
                elif png_dims(ppath) != dims or (rec.get("width"), rec.get("height")) != dims:
                    sbad(f"preview capture dimensions mismatch: {pkey}/{kind} {png_dims(ppath)} != {dims}")
                if "not a device capture" not in rec.get("label", ""):
                    sbad(f"preview capture label must state it is a Unity render, not a device capture: {pkey}/{kind}")
        audio = shared.get("artifact", {})
        if audio.get("path") != P4_AUDIO_PATH:
            sbad(f"audio artifact path {audio.get('path')} != {P4_AUDIO_PATH}")
        a_full = os.path.join(ROOT, P4_AUDIO_PATH)
        if not os.path.exists(a_full):
            sbad("missing pickup WAV " + P4_AUDIO_PATH)
        else:
            audio_guid = guid_of(a_full + ".meta")
            if p2.sha256(a_full) != audio.get("sha256") or os.path.getsize(a_full) != audio.get("bytes"):
                sbad("pickup WAV hash/bytes differ from provenance")
            if audio_guid is None or audio.get("guid") != audio_guid:
                sbad("pickup WAV GUID missing or differs from provenance/meta")
            try:
                with wave.open(a_full, "rb") as w:
                    rate, ch, width, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
                    raw = w.readframes(n)
                samples = struct.unpack("<%dh" % (len(raw) // 2), raw) if width == 2 else ()
                dur = round(n / float(rate), 3)
                peak = max((abs(v) for v in samples), default=0)
                if rate != 22050 or ch != 1 or width != 2:
                    sbad(f"pickup WAV format {rate}Hz/{ch}ch/{width * 8}bit must be 22050/1/16")
                if not (0.45 <= dur <= 0.8):
                    sbad(f"pickup WAV duration {dur}s outside expected 0.45-0.8s chime range")
                if (audio.get("rate") != rate or audio.get("channels") != ch or audio.get("bits") != width * 8
                        or abs(audio.get("durationSeconds", -1) - dur) > 0.002):
                    sbad("pickup WAV metadata differs from live file")
                if peak >= 32767 or audio.get("clipped"):
                    sbad("pickup WAV clips (peak sample reaches full scale)")
                if peak < 0.5 * 32767:
                    sbad(f"pickup WAV not normalized (peak {peak / 32767.0:.2f})")
                if abs(audio.get("peakAmplitude", 0) - peak / 32767.0) > 0.005:
                    sbad("pickup WAV peak metadata mismatch")
            except Exception as exc:
                sbad(f"pickup WAV unreadable: {exc}")
            meta_txt = read(a_full + ".meta")
            lm = re.search(r"loadType:\s*(\d+)", meta_txt)
            cm = re.search(r"compressionFormat:\s*(\d+)", meta_txt)
            pm = re.search(r"preloadAudioData:\s*(\d+)", meta_txt)
            if not (lm and cm and pm) or (lm.group(1), cm.group(1), pm.group(1)) != ("0", "0", "1"):
                sbad("pickup WAV importer must be DecompressOnLoad/PCM/preload (loadType 0, compressionFormat 0, preloadAudioData 1)")
            src_script = audio.get("sourceScript", "")
            if src_script != "Tools/RealHardware/build_phase4_audio.py" or not os.path.exists(os.path.join(ROOT, src_script)) \
                    or p2.sha256(os.path.join(ROOT, src_script)) != audio.get("sourceScriptSha256"):
                sbad("pickup WAV source script missing/hash mismatch")
            if audio.get("original") is not True or audio.get("thirdPartySamples") != []:
                sbad("pickup WAV must be original with no third-party samples")
        ae = entry_by_id.get("audio.ui_pickup")
        if not ae or ae.get("status") != "implemented_phase4":
            sbad("audio.ui_pickup manifest status must be implemented_phase4")
        elif len(ae.get("artifacts", [])) != 1:
            sbad("audio.ui_pickup must have exactly one artifact record")
        else:
            art = ae["artifacts"][0]
            if art.get("path") != P4_AUDIO_PATH:
                sbad("audio.ui_pickup artifact path mismatch")
            full = verify_artifact_record("manifest audio.ui_pickup", art)
            if full and (art.get("sha256") != audio.get("sha256") or art.get("guid") != audio.get("guid") or art.get("bytes") != audio.get("bytes")):
                sbad("audio.ui_pickup manifest artifact differs from shared provenance")
            if ae.get("provenance") != shared_rel:
                sbad("audio.ui_pickup provenance path mismatch")
            if ae.get("hardwareBindings"):
                sbad("audio.ui_pickup must not declare hardwareBindings")
            if sorted(ae.get("wiredConfigs", [])) != sorted(P4_CONFIGS):
                sbad("audio.ui_pickup wiredConfigs must list all four stage configs")
        cw = shared.get("configWiring", {})
        if sorted(cw.keys()) != sorted(P4_CONFIGS):
            sbad("shared provenance configWiring must cover Stage01-04")
        for cfg_rel in P4_CONFIGS:
            cfg_path = os.path.join(ROOT, cfg_rel)
            if not os.path.exists(cfg_path):
                sbad("missing stage config " + cfg_rel)
                continue
            ctext = read(cfg_path)
            rec = cw.get(cfg_rel, {})
            if p2.sha256(cfg_path) != rec.get("configSha256"):
                sbad(f"{cfg_rel}: config sha differs from shared provenance")
            m = re.search(r"^\s*PickupClip:\s*(\{[^}]*\})?\s*$", ctext, re.M)
            val = m.group(1) if m and m.group(1) else ""
            gu = re.search(r"guid: ([0-9a-f]{32})", val)
            if not m or "fileID: 0" in val or not gu:
                sbad(f"{cfg_rel}: PickupClip missing/null")
            elif audio_guid is None or gu.group(1) != audio_guid:
                sbad(f"{cfg_rel}: PickupClip GUID {gu.group(1) if gu else None} does not match shared pickup audio GUID {audio_guid}")
            if rec.get("pickupClipGuid") != audio_guid or not rec.get("pickupClipMatchesShared"):
                sbad(f"{cfg_rel}: provenance PickupClip record stale/mismatched")
        if "PickupClip" not in stage_def_txt:
            sbad("StageDefinition.cs missing PickupClip field")
        if "public void Pickup(" not in audio_txt or "PlayOneShot(pickupClip" not in audio_txt:
            sbad("ArcadeAudio.cs missing null-safe Pickup()")
        if "CoreCollectedEvent" not in stage_world_txt or "CoreCollectedEvent?.Invoke()" not in stage_world_txt:
            sbad("StageWorld.cs missing CoreCollectedEvent invocation")
        if "CoreCollectedEvent += HandleCoreCollected" not in bootstrap_txt or "audio.Pickup()" not in bootstrap_txt:
            sbad("GameBootstrap.cs missing CoreCollectedEvent -> audio.Pickup() hook")
        if len(failures) == before:
            ok("Phase 4 shared pickup chime verified: original 22.05 kHz/16-bit/mono non-clipping WAV, hash/importer metadata, Stage01-04 PickupClip GUID wiring and runtime event hook")

    # ---------------- three stage Cash Core variants + overlay/presenter integration
    for key, cfg in P4_STAGES.items():
        if stage_filter and stage_filter != key:
            continue
        before = len(failures)

        def bad(msg, _key=key):
            fail(f"[phase4:{_key}] {msg}")

        prov_path = os.path.join(P4, f"provenance-{key}.json")
        if not os.path.exists(prov_path):
            bad("missing provenance file " + os.path.relpath(prov_path, ROOT))
            continue
        try:
            prov = json.load(open(prov_path, encoding="utf-8"))
        except Exception as exc:
            bad(f"provenance unreadable: {exc}")
            continue
        for group, base in (("scriptsSha256", os.path.join(ROOT, "Tools", "RealHardware", "blender")),
                            ("contentScriptsSha256", os.path.join(ROOT, "Tools", "RealHardware")),
                            ("runtimeSha256", ROOT), ("editorSha256", ROOT)):
            for name, digest in prov.get("pipeline", {}).get(group, {}).items():
                p = os.path.join(base, name)
                if not os.path.exists(p) or p2.sha256(p) != digest:
                    bad(f"{group} hash mismatch/missing: {name}")
        for path_key, sha_key in (("blenderMeshStats", "blenderMeshStatsSha256"), ("lodMeshStats", "lodMeshStatsSha256"),
                                  ("unityMeshStats", "unityMeshStatsSha256"), ("blenderBuildLog", "blenderBuildLogSha256"),
                                  ("blenderStatsLog", "blenderStatsLogSha256"), ("blenderLodsLog", "blenderLodsLogSha256"),
                                  ("unityBuildLog", "unityBuildLogSha256")):
            relp = prov.get("pipeline", {}).get(path_key)
            if not relp:
                bad(f"pipeline missing {path_key}")
                continue
            full = os.path.join(ROOT, relp)
            if not os.path.exists(full) or p2.sha256(full) != prov["pipeline"].get(sha_key):
                bad(f"pipeline {path_key} hash mismatch/missing: {relp}")
        if prov.get("pipeline", {}).get("unityMeshStatsSha256") != unity_stats_sha:
            bad("unity stats sha differs from provenance")
        if prov.get("sharedArtifacts", {}).get("pickupClipGuid") != audio_guid:
            bad("stage provenance shared pickup audio GUID differs from live shared clip")

        # materials (3 stage-local core materials; emissive colored, not clipped white)
        mats = prov.get("materials", {})
        if sorted(mats.keys()) != P4_CORE_MATERIALS:
            bad(f"provenance materials {sorted(mats.keys())} != {P4_CORE_MATERIALS}")
        mat_guid_to_name = {}
        for mname, mmeta in mats.items():
            mp = os.path.join(ROOT, mmeta.get("asset", ""))
            if not os.path.exists(mp) or guid_of(mp + ".meta") != mmeta.get("guid") or p2.sha256(mp) != mmeta.get("sha256"):
                bad(f"material asset/guid/hash mismatch: {mname}")
            if not mmeta.get("asset", "").startswith(f"Assets/Game/Content/Hardware/{cfg['title']}/Materials/"):
                bad(f"material {mname} must be stage-local under {cfg['title']}/Materials")
            mat_guid_to_name[mmeta.get("guid")] = mname
            if mname == "Core_Emit":
                if (not mmeta.get("emissionEnabled") or mmeta.get("emissionMaxChannel", 99) > 8.0
                        or mmeta.get("emissionChromaticSpread", 0) < 0.1 or mmeta.get("emissionMaxChannel", 0) < 0.5):
                    bad("Core_Emit emission must be enabled, chromatic and colored (not clipped white)")

        # model CashCore
        models = prov.get("models", {})
        if sorted(models.keys()) != ["CashCore"]:
            bad(f"expected single CashCore model in provenance, found {sorted(models.keys())}")
            continue
        info = models["CashCore"]
        entry = entry_by_id.get(cfg["entry"])
        if not entry:
            bad(f"missing manifest entry {cfg['entry']}")
            continue
        if entry.get("status") != "implemented_phase4":
            bad(f"{cfg['entry']}: status is {entry.get('status')!r} (expected implemented_phase4)")
        budget = entry.get("budget", {})
        for field, val in P4_PICKUP_BUDGET.items():
            if budget.get(field) != val:
                bad(f"{cfg['entry']}: manifest budget.{field}={budget.get(field)!r} differs from canonical pickup budget {val!r}")
        if entry.get("legacy_exemption") is not None:
            bad(f"{cfg['entry']}: legacy_exemption must be null for an implemented Phase 4 entry")
        if entry.get("provenance") != f"docs/real-hardware/phase4/provenance-{key}.json":
            bad(f"{cfg['entry']}: manifest provenance path mismatch")
        if entry.get("audioEntry") != "audio.ui_pickup":
            bad(f"{cfg['entry']}: manifest pickup audioEntry must reference audio.ui_pickup")
        fbx_expected = f"Assets/Game/Content/Hardware/{cfg['title']}/Models/Props/CashCore.fbx"
        fbx = os.path.join(ROOT, info.get("modelFbx", ""))
        if info.get("modelFbx") != fbx_expected:
            bad(f"modelFbx {info.get('modelFbx')} != {fbx_expected}")
        if not os.path.exists(fbx) or p2.sha256(fbx) != info.get("fbxSha256") or guid_of(fbx + ".meta") != info.get("fbxGuid"):
            bad("CashCore FBX missing/hash/guid mismatch")
        blend_expected = f"D:/RocketHardware/source/{cfg['title']}/CashCore.blend"
        blend = info.get("sourceBlend", "")
        if blend != blend_expected or not os.path.exists(blend) or p2.sha256(blend) != info.get("sourceBlendSha256"):
            bad(f"source .blend missing/hash mismatch or unexpected path: {blend}")
        lod_files = info.get("lodFiles", [])
        if len(lod_files) != 1 or lod_files[0].get("level") != 1:
            bad(f"expected exactly one LOD1 FBX (2 LODs total), found {len(lod_files)}")
        else:
            lf = lod_files[0]
            lod_expected = f"Assets/Game/Content/Hardware/{cfg['title']}/Models/LODs/CashCore_LOD1.fbx"
            if lf.get("fbx") != lod_expected:
                bad(f"LOD1 FBX path {lf.get('fbx')} != {lod_expected}")
            lp = os.path.join(ROOT, lf.get("fbx", ""))
            if not os.path.exists(lp) or p2.sha256(lp) != lf.get("fbxSha256") or guid_of(lp + ".meta") != lf.get("fbxGuid"):
                bad("CashCore LOD1 FBX missing/hash/guid mismatch")

        prefab_rel = info.get("prefab", "")
        if prefab_rel != cfg["prefab"]:
            bad(f"prefab path {prefab_rel} != {cfg['prefab']}")
        prefab_path = os.path.join(ROOT, prefab_rel)
        prefab_txt = ""
        if not os.path.exists(prefab_path):
            bad(f"CashCore prefab missing ({prefab_rel})")
        else:
            if p2.sha256(prefab_path) != info.get("prefabSha256") or guid_of(prefab_path + ".meta") != info.get("prefabGuid"):
                bad("CashCore prefab missing/hash/guid mismatch")
            prefab_txt = read(prefab_path)
            live = parse_phase3_prefab(prefab_txt, mat_guid_to_name)
            if live["hasCollider"]:
                bad("CashCore prefab contains a collider (pickup hardware must be visual-only)")
            if live["hasLegacyMesh"]:
                bad("CashCore prefab references legacy/primitive mesh")
            if live["unknownMaterialGuids"]:
                bad(f"CashCore prefab has unmapped material GUIDs {live['unknownMaterialGuids']}")
            if live["lodLevels"] != 2 or "LODGroup:" not in prefab_txt:
                bad(f"CashCore prefab must have exactly 2 authored LODs + LODGroup (found {live['lodLevels']})")
            if live["lodLevels"] != info.get("lodLevels"):
                bad(f"live LOD count {live['lodLevels']} != provenance {info.get('lodLevels')}")
            if live["materials"] != sorted(P4_CORE_MATERIALS) or live["materials"] != sorted(info.get("materials", [])):
                bad(f"live prefab materials {live['materials']} != {sorted(P4_CORE_MATERIALS)}")
            if live["maxSlots"] != info.get("materialSlots"):
                bad(f"live material slots {live['maxSlots']} != provenance {info.get('materialSlots')}")
            for idx, cnt in enumerate(live["slotCounts"]):
                if cnt > budget.get("materials_max", -1):
                    bad(f"renderer#{idx} serialized material slot count {cnt} exceeds budget {budget.get('materials_max')} ({cfg['entry']})")
            if live["maxSlots"] > budget.get("materials_max", 3):
                bad(f"{live['maxSlots']} material slots exceeds budget {budget.get('materials_max')}")
            live_mesh = live["meshSubassets"]
            prov_mesh = sorted((str(int(s["fileID"])), s["fbxGuid"]) for s in info.get("meshSubassets", []))
            if live_mesh != prov_mesh:
                bad("live prefab mesh subassets differ from provenance")
            if len(live_mesh) != 2:
                bad(f"expected 2 mesh bindings (LOD0+LOD1), found {len(live_mesh)}")
            for lod_name in ("Model_LOD0", "Model_LOD1"):
                if f"m_Name: {lod_name}\n" not in prefab_txt:
                    bad(f"prefab missing {lod_name} node")
            if len(lod_files) == 1 and {g for _, g in live_mesh} != {info.get("fbxGuid"), lod_files[0].get("fbxGuid")}:
                bad("prefab mesh subasset FBX GUIDs do not match CashCore.fbx + CashCore_LOD1.fbx")
            shadow_max = budget.get("shadow_lod_max", 1)
            for lvl in range(2):
                cast = live["shadows"].get(lvl, 1)
                should_cast = lvl <= shadow_max
                if (cast != 0) != should_cast:
                    bad(f"LOD{lvl} shadow cast flag {cast} violates shadow_lod_max={shadow_max}")

        # triangle budgets + unity stats consistency
        urow = unity_model_by_stage.get(key)
        lods = info.get("unityLodTris", [])
        src_lods = info.get("lodTris", [])
        if not urow:
            bad("missing CashCore row in phase4 unity-mesh-stats.json")
        else:
            if urow.get("prefabPath") != prefab_rel or urow.get("entry") != cfg["entry"]:
                bad("unity stats row prefab/entry mismatch")
            if [l["triangles"] for l in urow.get("lods", [])] != lods or [l["materialSlots"] for l in urow.get("lods", [])] != info.get("unityLodMaterialSlots"):
                bad("unity stats row differs from provenance")
            if [sorted(l["materials"]) for l in urow.get("lods", [])] != [sorted(P4_CORE_MATERIALS), sorted(P4_CORE_MATERIALS)]:
                bad("unity stats row materials differ from 3-slot core palette")
            bs, bc = urow.get("boundsSize", [0, 0, 0]), urow.get("boundsCenter", [9, 9, 9])
            if any(not (3.2 <= s <= 4.4) for s in bs) or max(abs(c) for c in bc) > 0.08:
                bad(f"CashCore raw bounds {bs} center {bc} outside ~4x4x4 collectible envelope")
            if abs(bs[0] - bs[2]) > 0.35:
                bad(f"CashCore XZ envelope asymmetrical: {bs}")
            if info.get("unityBoundsSize") != bs or info.get("unityBoundsCenter") != bc:
                bad("provenance bounds differ from unity stats")
        if len(lods) != 2 or len(src_lods) != 2:
            bad(f"LOD triangle lists must have 2 entries (unity={lods}, source={src_lods})")
        else:
            if [l.get("triangles") for l in lod_files] != [lods[1]] or src_lods[0] != info.get("triangles"):
                bad("source/unity LOD triangle stats inconsistent")
            if lods[1] >= lods[0]:
                bad(f"LOD1 ({lods[1]}) must be genuinely lighter than LOD0 ({lods[0]})")
            for idx, tri in enumerate(lods):
                lim = budget.get(f"lod{idx}_tris", 0)
                if tri > lim:
                    bad(f"LOD{idx} has {tri} tris > budget {lim} ({cfg['entry']})")
                if src_lods[idx] > lim:
                    bad(f"source LOD{idx} has {src_lods[idx]} tris > budget {lim} ({cfg['entry']})")
            if lods[0] > P4_PICKUP_BUDGET["lod0_tris"] or lods[1] > P4_PICKUP_BUDGET["lod1_tris"]:
                bad(f"LOD tris {lods} exceed canonical pickup budget 8000/1500")

        bindings = entry.get("hardwareBindings", [])
        if len(bindings) != 1:
            bad(f"{cfg['entry']}: expected exactly 1 hardwareBinding, found {len(bindings)}")
        else:
            b = bindings[0]
            if b.get("prefab") != prefab_rel or b.get("prefabGuid") != info.get("prefabGuid"):
                bad("binding prefab path/GUID mismatch")
            if b.get("lodLevels") != 2 or b.get("lodLevels") != info.get("lodLevels"):
                bad(f"binding lodLevels {b.get('lodLevels')} must be 2 (manifest pickup budget)")
            bm = sorted((str(int(s["fileID"])), s["fbxGuid"]) for s in b.get("meshSubassets", []))
            if bm != sorted((str(int(s["fileID"])), s["fbxGuid"]) for s in info.get("meshSubassets", [])):
                bad("binding meshSubassets do not match live prefab meshes")
            if sorted(b.get("materials", [])) != sorted(P4_CORE_MATERIALS):
                bad("binding materials do not match live prefab materials")
            if b.get("triangles") != lods or b.get("materialSlots") != info.get("unityLodMaterialSlots") or b.get("model") != "CashCore":
                bad("binding triangles/materialSlots/model differ from provenance")

        # ---------------- overlay live prefab + presenter hardwareCore wiring
        prev_overlay = prov.get("overlay", {})
        if prev_overlay.get("prefab") != cfg["overlay"]:
            bad(f"overlay path {prev_overlay.get('prefab')} != {cfg['overlay']}")
        o_info = unity_overlay_by_stage.get(key)
        if not o_info:
            bad("overlay missing from phase4 unity-mesh-stats.json")
        ov_path = os.path.join(ROOT, prev_overlay.get("prefab", ""))
        if not os.path.exists(ov_path):
            bad("overlay prefab missing")
        else:
            ov_txt = read(ov_path)
            if p2.sha256(ov_path) != prev_overlay.get("prefabSha256") or guid_of(ov_path + ".meta") != prev_overlay.get("prefabGuid"):
                bad("overlay prefab missing/hash/guid mismatch")
            if prev_overlay.get("colliderFree") is not True or "Collider:" in ov_txt:
                bad("overlay prefab must stay collider-free")
            live_instances = len(re.findall(r"^--- !u!1001 &", ov_txt, re.M))
            if live_instances != prev_overlay.get("childCount"):
                bad(f"overlay live child prefab instance count {live_instances} != provenance childCount {prev_overlay.get('childCount')}")
            names = list(prev_overlay.get("childNames", []))
            if prev_overlay.get("childCount") != cfg["phase3Children"] + 1:
                bad(f"overlay childCount {prev_overlay.get('childCount')} != Phase 3 children {cfg['phase3Children']} + CashCore")
            if names.count("CashCore") != 1 or not names or names[-1] != "CashCore":
                bad("overlay must contain exactly one appended CashCore child")
            if prev_overlay.get("movingHazardChildren") != cfg["moving"] or prev_overlay.get("detailsChildren") != cfg["details"]:
                bad("overlay moving-hazard/details child counts changed from Phase 3")
            if prev_overlay.get("phase3ChildrenPreservedPlusCashCore") is not True:
                bad("overlay provenance phase3ChildrenPreservedPlusCashCore flag is not true")
            if ov_txt.count("value: MoveToBody::") != cfg["moving"] or ov_txt.count("value: ToDetails::") != cfg["details"]:
                bad("overlay MoveToBody/ToDetails child counts changed from Phase 3")
            p3o = p3_overlay_by_stage.get(key)
            if not p3o or list(p3o.get("childNames", [])) != names or p3o.get("childCount") != prev_overlay.get("childCount"):
                bad("phase3 overlay stats differ from live phase4 overlay (stale phase3 unity-mesh-stats.json?)")
            if o_info:
                if (o_info.get("childCount") != prev_overlay.get("childCount")
                        or o_info.get("movingHazardChildren") != prev_overlay.get("movingHazardChildren")
                        or o_info.get("detailsChildren") != prev_overlay.get("detailsChildren")):
                    bad("overlay provenance counts differ from phase4 unity stats")
            pres = prev_overlay.get("presenter", {})
            if pres.get("scriptGuid") != presenter_script_guid or presenter_script_guid not in ov_txt:
                bad("overlay presenter script GUID mismatch")
            p2_entry = all_by_id.get(P2_STAGES[key]["targetEntry"], {})
            tb = p2_entry.get("hardwareBindings", [])
            exp_target = tb[0].get("prefabGuid") if len(tb) > 0 else None
            exp_debris = tb[1].get("prefabGuid") if len(tb) > 1 else None
            lt = re.search(r"targetPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", ov_txt)
            ld = re.search(r"debrisPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", ov_txt)
            if (not lt or lt.group(1) != exp_target or not ld or ld.group(1) != exp_debris
                    or pres.get("targetPrefab") != exp_target or pres.get("debrisPrefab") != exp_debris):
                bad("overlay presenter targetPrefab/debrisPrefab do not preserve Phase 2 target/debris prefabs")
            hm = re.search(r"hardwareCore: \{fileID: (\d+)\}", ov_txt)
            if not hm or hm.group(1) == "0":
                bad("overlay presenter hardwareCore missing or not a local object reference")
            else:
                hw_id = hm.group(1)
                anchor = re.search(r"--- !u!1 &" + hw_id + r" stripped\nGameObject:\n((?:  .*\n)+)", ov_txt)
                if not anchor:
                    bad("presenter hardwareCore does not resolve to a stripped prefab-instance GameObject inside the overlay")
                else:
                    gm = re.search(r"m_CorrespondingSourceObject: \{fileID: \d+, guid: ([0-9a-f]{32})", anchor.group(1))
                    pm = re.search(r"m_PrefabInstance: \{fileID: (\d+)\}", anchor.group(1))
                    if not gm or gm.group(1) != info.get("prefabGuid"):
                        bad("presenter hardwareCore does not point to the CashCore prefab instance root")
                    elif not pm:
                        bad("CashCore prefab instance link missing on hardwareCore anchor")
                    else:
                        block_m = re.search(r"--- !u!1001 &" + pm.group(1) + r"\n(.*?)(?=^--- !u!|\Z)", ov_txt, re.S | re.M)
                        if not block_m:
                            bad("CashCore PrefabInstance block missing")
                        else:
                            block = block_m.group(1)
                            if f"m_SourcePrefab: {{fileID: 100100000, guid: {info.get('prefabGuid')}" not in block:
                                bad("CashCore PrefabInstance source prefab GUID mismatch")
                            if not re.search(r"propertyPath: m_Name\n\s+value: CashCore\b", block):
                                bad("CashCore prefab instance name override 'CashCore' missing")
                            child = prev_overlay.get("cashCoreChild", {})

                            def override_vals(prop, _block=block):
                                return re.findall(r"propertyPath: " + re.escape(prop) + r"\n\s+value: ([^\n]+)", _block)

                            pos_raw = override_vals("m_LocalPosition.x") + override_vals("m_LocalPosition.y") + override_vals("m_LocalPosition.z")
                            scl_raw = override_vals("m_LocalScale.x") + override_vals("m_LocalScale.y") + override_vals("m_LocalScale.z")
                            try:
                                pos_v = [float(x) for x in pos_raw]
                                scl_v = [float(x) for x in scl_raw]
                            except Exception:
                                pos_v, scl_v = [], []
                            if len(pos_v) != 3 or len(scl_v) != 3:
                                bad("CashCore prefab instance position/scale overrides missing in overlay")
                            else:
                                exp_pos = child.get("localPosition", [9, 9, 9])
                                if any(abs(a - b) > 0.02 for a, b in zip(pos_v, exp_pos)):
                                    bad(f"CashCore overlay position {pos_v} != provenance {exp_pos}")
                                if any(abs(s - child.get("scale", -1)) > 0.002 for s in scl_v):
                                    bad(f"CashCore overlay scale {scl_v} != provenance scale {child.get('scale')}")
            child = prev_overlay.get("cashCoreChild", {})
            if child.get("name") != "CashCore" or child.get("prefabPath") != prefab_rel or child.get("prefabGuid") != info.get("prefabGuid"):
                bad("overlay provenance cashCoreChild prefab mismatch")
            if not child.get("coversLegacyXZ"):
                bad("hardware CashCore fitted bounds must cover legacy reward glow bounds in XZ")
            if abs(child.get("fittedCenterErr", 99)) > 0.05:
                bad(f"hardware CashCore center error {child.get('fittedCenterErr')} exceeds tolerance")
            lc, ls, fp = child.get("legacyCoreCenter", [0, 0, 0]), child.get("legacyCoreSize", [0, 0, 0]), child.get("localPosition", [9, 9, 9])
            if any(abs(a - b) > 0.02 for a, b in zip(fp, lc)):
                bad("CashCore overlay position must equal legacy Bonus Cash Core center")
            if any(abs(a - b) > 0.1 for a, b in zip(lc, cfg["legacyCenter"])):
                bad(f"legacy core center {lc} != expected risk-route core position {cfg['legacyCenter']}")
            fs = child.get("fittedSize", [0, 0, 0])
            if fs[0] < ls[0] - 0.05 or fs[2] < ls[2] - 0.05:
                bad(f"CashCore fitted size {fs} smaller than legacy reward glow size {ls} in XZ")
            if any(v <= 0 for v in ls) or child.get("scale", 0) <= 0:
                bad("legacy/fitted CashCore bounds/scale invalid")
            if child.get("hardwareCoreLocalRef") is not True or not pres.get("hardwareCoreIsLocalObject") or not pres.get("hardwareCoreIsCashCoreInstance"):
                bad("presenter hardwareCore local/instance provenance flags must all be true")
            if o_info and (o_info.get("cashCorePrefabGuid") != info.get("prefabGuid") or o_info.get("cashCorePrefabPath") != prefab_rel or o_info.get("hardwareCoreLocalRef") is not True):
                bad("phase4 unity stats cashCore overlay row differs from manifest prefab")

        # ---------------- config wiring (EnvironmentHardware, PickupClip, preserved phase 1-3 fields)
        config_path = os.path.join(ROOT, cfg["config"])
        if not os.path.exists(config_path):
            bad("stage config missing")
        else:
            config_txt = read(config_path)
            wired = prov.get("stageWiring", {})
            if p2.sha256(config_path) != wired.get("configSha256"):
                bad("config sha differs from provenance")
            fields = p2.parse_config_fields(config_txt)
            if (wired.get("overlayGuid") != prev_overlay.get("prefabGuid")
                    or wired.get("environmentHardwareGuid") != prev_overlay.get("prefabGuid")
                    or fields.get("environmentHardwareGuid") != prev_overlay.get("prefabGuid")):
                bad("config EnvironmentHardware GUID missing/mismatch overlay")
            if os.path.exists(ov_path) and wired.get("overlaySha256") != p2.sha256(ov_path):
                bad("stageWiring overlay hash stale")
            m_pc = re.search(r"^\s*PickupClip:\s*(\{[^}]*\})?\s*$", config_txt, re.M)
            pcv = m_pc.group(1) if m_pc and m_pc.group(1) else ""
            pcg = re.search(r"guid: ([0-9a-f]{32})", pcv)
            if not m_pc or "fileID: 0" in pcv or not pcg or audio_guid is None or pcg.group(1) != audio_guid:
                bad("config PickupClip missing/null or does not reference the shared ui_pickup GUID")
            if wired.get("pickupClipGuid") != audio_guid or not wired.get("pickupClipMatchesShared"):
                bad("provenance PickupClip wiring record stale/mismatched")
            for label, key_name in (("RocketModels", "rocketPrefabGuids"), ("LauncherModels", "launcherPrefabGuids")):
                gm = re.search(r"^(\s*)%s:\s*\n((?:\s*-\s*\{[^\n]+\}\n)+)" % label, config_txt, re.M)
                guids = re.findall(r"guid: ([0-9a-f]{32})", gm.group(2)) if gm else []
                if len(guids) != 4 or any(not g for g in guids) or wired.get(key_name) != guids:
                    bad(f"config {label} GUIDs missing/changed from provenance")
            amb = re.search(r"^\s*AmbientLoop:\s*(\{[^}]*\})?\s*$", config_txt, re.M)
            vic = re.search(r"^\s*VictoryCue:\s*(\{[^}]*\})?\s*$", config_txt, re.M)
            amb_v = amb.group(1) if amb and amb.group(1) else ""
            vic_v = vic.group(1) if vic and vic.group(1) else ""
            ag = re.search(r"guid: ([0-9a-f]{32})", amb_v)
            vg = re.search(r"guid: ([0-9a-f]{32})", vic_v)
            if not amb or not ag or ag.group(1) != wired.get("ambientLoopGuid") or "fileID: 0" in amb_v:
                bad("config AmbientLoop missing/changed from provenance")
            if not vic or not vg or vg.group(1) != wired.get("victoryCueGuid") or "fileID: 0" in vic_v:
                bad("config VictoryCue missing/changed from provenance")
            if not wired.get("victoryCuePreserved") or (ag and vg and ag.group(1) == vg.group(1)):
                bad("config VictoryCue must stay separate from AmbientLoop")
        if ("public GameObject hardwareCore" not in presenter_txt or "public void TickHardwareCore(" not in presenter_txt
                or "28f * deltaTime" not in presenter_txt or "hardwareCore.activeSelf" not in presenter_txt):
            bad("StageHardwarePresenter.cs missing hardwareCore sync/rotation implementation")
        if "hardwareCore == null && cashCore != null" not in presenter_txt:
            bad("StageHardwarePresenter.cs must keep hiding legacy Cash Core renderers only once hardwareCore is wired")
        if "IsKeptHazardVisual" not in presenter_txt or "MoveToBodyPrefix" not in presenter_txt:
            bad("StageHardwarePresenter.cs lost Phase 3 hazard/child handling")

        if len(failures) == before:
            ok(f"Phase 4 [{key}] provenance hashes, CashCore FBX+LOD1+blend, 2-LOD/3-slot/tri/shadow budgets, collider-free prefab, overlay CashCore placement + local presenter ref, Phase 2/3 children/config wiring and shared PickupClip verified")

    # ---------------- Scope reconciliation + manifest closure (recomputed from canonical IDs)
    if not stage_filter:
        before_scope = len(failures)

        def scbad(msg):
            fail("[phase4:scope] " + msg)

        canonical4 = [(aid, all_by_id.get(aid)) for aid in PHASE4_IDS]
        required = len(PHASE4_IDS)

        def ready(a):
            return (a is not None and isinstance(a.get("phase"), str) and a.get("phase") == "4"
                    and a.get("status") == "implemented_phase4")

        impl_hw = sum(1 for aid, a in canonical4 if ready(a) and a.get("hardwareBindings"))
        impl_art = sum(1 for aid, a in canonical4 if ready(a) and a.get("artifacts"))
        impl_total = sum(1 for aid, a in canonical4 if ready(a))
        pending = [aid for aid, a in canonical4 if not ready(a)]
        scope = manifest.get("phase4_scope", {})
        if scope.get("required") != required:
            scbad(f"phase4_scope.required={scope.get('required')} differs from required phase entries={required}")
        if (scope.get("implemented_hardware") != impl_hw or scope.get("implemented_artifacts") != impl_art
                or scope.get("implemented_total") != impl_total):
            scbad("phase4_scope implemented counts do not match actual manifest entries")
        if scope.get("pending") != pending:
            scbad("phase4_scope.pending differs from actual unimplemented Phase 4 entries")
        if scope.get("budgetAmendments"):
            scbad("Phase 4 must have no budget amendments")
        assets = manifest.get("assets", [])
        all_impl = [a for a in assets if str(a.get("status", "")).startswith("implemented_")]
        legacy = [a.get("id") for a in assets if a.get("status") == "legacy_placeholder"]
        unknown = [a.get("id") for a in assets if not str(a.get("status", "")).startswith("implemented_") and a.get("status") != "legacy_placeholder"]
        summary = manifest.get("scopeSummary", {})
        expected_phase_counts = {
            "phase0_5_implemented": ("implemented_phase0.5", 30), "phase1_implemented": ("implemented_phase1", 27),
            "phase2_implemented": ("implemented_phase2", 6), "phase3_implemented": ("implemented_phase3", 27),
            "phase4_implemented": ("implemented_phase4", 4),
        }
        if summary.get("total") != 94 or len(assets) != 94:
            scbad(f"manifest total entries {len(assets)} / scopeSummary.total {summary.get('total')} != 94")
        if summary.get("implemented_total") != len(all_impl):
            scbad(f"scopeSummary.implemented_total {summary.get('implemented_total')} != actual {len(all_impl)}")
        for sk, (status_value, cnt) in expected_phase_counts.items():
            actual = sum(1 for a in assets if a.get("status") == status_value)
            if actual != cnt:
                scbad(f"actual {status_value} count {actual} != expected {cnt}")
            if summary.get(sk) != actual:
                scbad(f"scopeSummary.{sk}={summary.get(sk)} differs from actual {actual}")
        if summary.get("legacy_remaining") != len(legacy):
            scbad(f"scopeSummary.legacy_remaining {summary.get('legacy_remaining')} != actual {len(legacy)}")
        if unknown:
            scbad(f"manifest entries with unknown status: {unknown}")
        if legacy:
            scbad(f"legacy_placeholder entries remain: {legacy}")
        if manifest.get("exemptionPolicy", {}).get("legacyExemptions"):
            scbad("legacyExemptions must be empty")
        manifest_status = str(manifest.get("status", ""))
        if ("phase4" not in manifest_status and "phase5" not in manifest_status
                and manifest_status != FINAL_MANIFEST_STATUS):
            scbad(f"manifest status {manifest.get('status')!r} not marked phase4/phase5")
        out("SCOPE required_phase4=%d implemented_total=%d (hardware=%d artifacts=%d) pending=%d legacy_remaining=%d total_implemented=%d/94" % (
            required, impl_total, impl_hw, impl_art, len(pending), len(legacy), len(all_impl)))
        if pending:
            out("PENDING " + ", ".join(pending))
        if gate in ("4", "5"):
            if pending:
                scbad(f"Gate {gate} final mode: {len(pending)} required Phase 4 entries are still pending")
            if legacy or len(all_impl) != 94:
                scbad(f"Gate {gate} final mode: all 94 manifest entries must be implemented with zero legacy_placeholder entries")
        if len(failures) == before_scope:
            ok("Phase 4 scope reconciled: 4/4 Phase 4 entries (3 CashCore hardware + 1 shared pickup audio), 94/94 manifest entries implemented, 0 legacy_placeholder entries, zero budget amendments")


P5_STAGE_WIRING = [
    {
        "key": "desert", "title": "Desert", "stageId": 0, "distance": 1200, "launchY": 12,
        "catalogId": "Stage01_DesertOutpost", "catalogName": "Desert Outpost", "catalogTarget": "Coastal Command Ship",
        "config": "Assets/Game/Levels/Stage01_DesertOutpost/Stage01_DesertOutpost_Config.asset",
        "scene": "Assets/Game/Levels/Stage01_DesertOutpost/Scene_Stage01_DesertOutpost.unity",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage01_DesertOutpost.png",
        "overlay": "Assets/Game/Content/Hardware/Desert/Prefabs/Environment/DesertHardwareOverlay.prefab",
        "rocketPrefix": "DuneRunner", "launcherPrefix": "DesertLauncher",
        "content": "Assets/Game/Content/Hardware/Desert",
    },
    {
        "key": "arctic", "title": "Arctic", "stageId": 1, "distance": 2500, "launchY": 9,
        "catalogId": "Stage02_ArcticHarbor", "catalogName": "Arctic Harbor", "catalogTarget": "Icebound Fortress",
        "config": "Assets/Game/Levels/Stage02_ArcticHarbor/Stage02_ArcticHarbor_Config.asset",
        "scene": "Assets/Game/Levels/Stage02_ArcticHarbor/Scene_Stage02_ArcticHarbor.unity",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage02_ArcticHarbor.png",
        "overlay": "Assets/Game/Content/Hardware/Arctic/Prefabs/Environment/ArcticHardwareOverlay.prefab",
        "rocketPrefix": "FrostPike", "launcherPrefix": "ArcticLauncher",
        "content": "Assets/Game/Content/Hardware/Arctic",
    },
    {
        "key": "volcanic", "title": "Volcanic", "stageId": 2, "distance": 4500, "launchY": 12,
        "catalogId": "Stage03_VolcanicCanyon", "catalogName": "Volcanic Canyon", "catalogTarget": "Magma Stronghold",
        "config": "Assets/Game/Levels/Stage03_VolcanicCanyon/Stage03_VolcanicCanyon_Config.asset",
        "scene": "Assets/Game/Levels/Stage03_VolcanicCanyon/Scene_Stage03_VolcanicCanyon.unity",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage03_VolcanicCanyon.png",
        "overlay": "Assets/Game/Content/Hardware/Volcanic/Prefabs/Environment/VolcanicHardwareOverlay.prefab",
        "rocketPrefix": "CinderHauler", "launcherPrefix": "VolcanicLauncher",
        "content": "Assets/Game/Content/Hardware/Volcanic",
    },
    {
        "key": "megapolis", "title": "Megapolis", "stageId": 3, "distance": 7000, "launchY": 12,
        "catalogId": "Stage04_MegapolisAtoll", "catalogName": "Megapolis Atoll", "catalogTarget": "Offshore Command Citadel",
        "config": "Assets/Game/Levels/Stage04_MegapolisAtoll/Stage04_MegapolisAtoll_Config.asset",
        "scene": "Assets/Game/Levels/Stage04_MegapolisAtoll/Scene_Stage04_MegapolisAtoll.unity",
        "thumbnail": "Assets/Game/GeneratedCore/Thumbnails/Stage04_MegapolisAtoll.png",
        "overlay": "Assets/Game/Content/Hardware/Megapolis/Prefabs/Environment/MegapolisHardwareOverlay.prefab",
        "rocketPrefix": "SkylineDart", "launcherPrefix": "MegapolisLauncher",
        "content": "Assets/Game/Content/Hardware/Megapolis",
    },
]
# Exactly the 7 budget amendments approved at Gates 0.5 and 2 (4 Phase 0.5 + 3 Phase 2). Phase 5 must not add/alter budgets.
P5_APPROVED_AMENDMENTS = [
    ("launcher.desert_outpost.t0..t3", "materials_max", 11),
    ("landmark.desert.shipwrecks", "materials_max", 6),
    ("landmark.desert.launch_site", "materials_max", 10),
    ("pickup.target_beacon.desert_outpost", "budget", "target_capital profile"),
    ("pickup.target_beacon.arctic_harbor", "budget", "target_capital profile (lods 3 / lod0 90000 / lod1 30000 / lod2 8000 tris / materials_max 8 / primary_texture_px 2048)"),
    ("pickup.target_beacon.volcanic_canyon", "budget", "target_capital profile (lods 3 / lod0 90000 / lod1 30000 / lod2 8000 tris / materials_max 8 / primary_texture_px 2048)"),
    ("pickup.target_beacon.megapolis_atoll", "budget", "target_capital profile (lods 3 / lod0 90000 / lod1 30000 / lod2 8000 tris / materials_max 8 / primary_texture_px 2048)"),
]
P5_REQUIRED_EVIDENCE = [
    "perf-matrix.txt", "soak_20flights.txt", "thermal_soak_samples.txt", "transition_memory.txt",
    "save_compatibility.txt", "apk-info.txt", "release-build-info.txt", "addressables-validation.txt",
]


def _guid_map(folder):
    result = {}
    base = os.path.join(ROOT, folder)
    if not os.path.isdir(base):
        return result
    for root_dir, _dirs, files in os.walk(base):
        for name in files:
            if not name.endswith(".meta"):
                continue
            meta = os.path.join(root_dir, name)
            g = guid_of(meta)
            if g:
                result[g] = os.path.join(root_dir, name[:-5]).replace("\\", "/")
    return result


def _xml_test_summary(path):
    if not os.path.exists(path):
        return None
    txt = read(path)
    m = re.search(r"<test-run\b[^>]*>", txt)
    if not m:
        return None
    tag = m.group(0)
    out = {}
    for key in ("result", "total", "passed", "failed", "skipped"):
        km = re.search(r'\b%s="([^"]*)"' % key, tag)
        if not km:
            return None
        out[key] = km.group(1)
    return {
        "result": out["result"], "total": int(out["total"]), "passed": int(out["passed"]),
        "failed": int(out["failed"]), "skipped": int(out["skipped"]),
    }


def validate_phase5(manifest, gate, stage_filter):
    """Final Gate 5 release-candidate mode (only runs for --gate 5). Cumulatively re-verifies the closed
    94-entry manifest, four-stage live wiring, Addressables local per-stage groups, development-only
    diagnostic guards, save schema, approved budget amendments and the hashed release evidence record."""
    if gate != "5":
        return
    before = len(failures)

    def bad(msg):
        fail("[phase5] " + msg)

    # ---------------- A. Strict manifest closure recomputed from actual entries (never cached counters)
    assets = manifest.get("assets", [])
    expected_status = {"0.5": "implemented_phase0.5", "1": "implemented_phase1", "2": "implemented_phase2",
                       "3": "implemented_phase3", "4": "implemented_phase4"}
    recomputed = {k: 0 for k in expected_status}
    wrong_status = []
    unbound = []
    for a in assets:
        ph = a.get("phase")
        if ph not in expected_status or a.get("status") != expected_status.get(ph):
            wrong_status.append((a.get("id"), ph, a.get("status")))
        else:
            recomputed[ph] += 1
        if not a.get("hardwareBindings") and not a.get("artifacts"):
            unbound.append(a.get("id"))
    if len(assets) != 94 or manifest.get("assetCount") != 94:
        bad(f"manifest closure failed: {len(assets)} entries / assetCount {manifest.get('assetCount')} (expected 94)")
    if wrong_status:
        bad(f"entries not implemented with their canonical phase status: {wrong_status[:6]}")
    if recomputed != {"0.5": 30, "1": 27, "2": 6, "3": 27, "4": 4}:
        bad(f"recomputed phase implementation counts {recomputed} differ from approved 30/27/6/27/4")
    legacy = [a.get("id") for a in assets if a.get("status") == "legacy_placeholder"]
    pending = [a.get("id") for a in assets if str(a.get("status", "")) not in expected_status.values()]
    if legacy:
        bad(f"legacy_placeholder entries remain: {legacy}")
    if pending:
        bad(f"pending/unimplemented entries remain: {pending}")
    if unbound:
        bad(f"implemented entries without hardwareBindings/artifacts: {unbound}")
    exemptions = manifest.get("exemptionPolicy", {}).get("legacyExemptions") or []
    if exemptions:
        bad(f"legacyExemptions must be empty at Gate 5: {exemptions}")
    if manifest.get("status") != FINAL_MANIFEST_STATUS:
        bad(f"manifest status {manifest.get('status')!r} != {FINAL_MANIFEST_STATUS!r}")

    summary = manifest.get("scopeSummary", {})
    expected_summary = {
        "total": 94, "implemented_total": sum(recomputed.values()),
        "phase0_5_implemented": recomputed["0.5"], "phase1_implemented": recomputed["1"],
        "phase2_implemented": recomputed["2"], "phase3_implemented": recomputed["3"],
        "phase4_implemented": recomputed["4"], "legacy_remaining": len(legacy),
    }
    for k, v in expected_summary.items():
        if summary.get(k) != v:
            bad(f"scopeSummary.{k}={summary.get(k)!r} != recomputed {v!r}")
    for label, key, status_key in (("phase0_5_scope", "0.5", "implemented_phase0.5"),
                                   ("phase1_scope", "1", "implemented_phase1"),
                                   ("phase2_scope", "2", "implemented_phase2"),
                                   ("phase3_scope", "3", "implemented_phase3"),
                                   ("phase4_scope", "4", "implemented_phase4")):
        scope = manifest.get(label, {})
        actual_ids = [a.get("id") for a in assets if a.get("phase") == key]
        actual_n = sum(1 for a in assets if a.get("phase") == key and a.get("status") == status_key)
        if scope.get("required") != len(actual_ids) or scope.get("implemented_total") != actual_n:
            bad(f"{label} counts stale: required={scope.get('required')} implemented_total={scope.get('implemented_total')} actual={actual_n}/{len(actual_ids)}")
        if scope.get("pending") not in ([], None):
            bad(f"{label}.pending must be empty: {scope.get('pending')}")
    changes = manifest.get("budgetAmendments", {}).get("changes", [])
    actual_amend = [(c.get("entries", ""), c.get("field"), c.get("to")) for c in changes]
    if len(changes) != 7 or sorted(map(str, actual_amend)) != sorted(map(str, P5_APPROVED_AMENDMENTS)):
        bad(f"budget amendments differ from the 7 approved amendments (found {len(changes)}): {actual_amend}")

    # ---------------- B. Live four-stage config / overlay / presenter / prefab / audio / thumbnail wiring
    catalog_path = os.path.join(ROOT, "Assets", "Game", "GeneratedCore", "StageCatalog.asset")
    catalog_txt = read(catalog_path) if os.path.exists(catalog_path) else ""
    catalog_blocks = re.split(r"(?m)^\s*-\s*Id:\s*", catalog_txt)[1:]
    catalog_by_id = {}
    for block in catalog_blocks:
        lines = block.splitlines()
        catalog_by_id[lines[0].strip()] = block
    pickup_guid = guid_of(os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Shared", "Audio", "ui_pickup.wav.meta"))
    if not pickup_guid:
        bad("shared ui_pickup.wav meta missing (cannot verify PickupClip wiring)")
    seen_thumbs = set()
    for cfg in P5_STAGE_WIRING:
        label = cfg["key"]
        config_path = os.path.join(ROOT, cfg["config"])
        scene_path = os.path.join(ROOT, cfg["scene"])
        thumb_path = os.path.join(ROOT, cfg["thumbnail"])
        overlay_path = os.path.join(ROOT, cfg["overlay"])
        missing = False
        for needed, what in ((config_path, "config"), (scene_path, "scene"), (thumb_path, "thumbnail"), (overlay_path, "overlay")):
            if not os.path.exists(needed):
                bad(f"[{label}] missing stage {what}: {os.path.basename(needed)}")
                missing = True
        if missing or not (os.path.exists(config_path) and os.path.exists(overlay_path)):
            continue
        ctxt = read(config_path)
        fields = p2.parse_config_fields(ctxt)
        try:
            if int(fields.get("Id", "-1")) != cfg["stageId"]:
                bad(f"[{label}] config Id {fields.get('Id')} != {cfg['stageId']}")
            if int(fields.get("Distance", "-1")) != cfg["distance"]:
                bad(f"[{label}] config Distance {fields.get('Distance')} != {cfg['distance']}")
        except ValueError:
            bad(f"[{label}] config Id/Distance not numeric")
        expected_launch = "{x: 0, y: %d, z: 0}" % cfg["launchY"]
        if (fields.get("LaunchPosition") or "").strip() != expected_launch:
            bad(f"[{label}] config LaunchPosition {fields.get('LaunchPosition')!r} != {expected_launch!r}")
        overlay_guid = guid_of(overlay_path + ".meta")
        if not overlay_guid or fields.get("environmentHardwareGuid") != overlay_guid:
            bad(f"[{label}] config EnvironmentHardware does not reference {os.path.basename(overlay_path)}")
        for field in ("AmbientLoop", "VictoryCue", "PickupClip"):
            m = re.search(r"^\s*%s:\s*(\{[^}]*\})?\s*$" % field, ctxt, re.M)
            val = m.group(1) if m and m.group(1) else ""
            gu = re.search(r"guid: ([0-9a-f]{32})", val)
            if not m or "fileID: 0" in val or not gu or gu.group(1) == "0" * 32:
                bad(f"[{label}] config {field} missing/null")
            if field == "PickupClip" and gu and pickup_guid and gu.group(1) != pickup_guid:
                bad(f"[{label}] config PickupClip GUID {gu.group(1)} != shared ui_pickup {pickup_guid}")
        vehicle_guids = _guid_map(os.path.join(cfg["content"], "Prefabs", "Vehicles"))
        for array_name, prefix in (("RocketModels", cfg["rocketPrefix"]), ("LauncherModels", cfg["launcherPrefix"])):
            gm = re.search(r"^(\s*)%s:\s*\n((?:\s*-\s*\{[^\n]+\}\n)+)" % array_name, ctxt, re.M)
            guids = re.findall(r"guid: ([0-9a-f]{32})", gm.group(2)) if gm else []
            if len(guids) != 4:
                bad(f"[{label}] config {array_name} must list 4 prefabs (found {len(guids)})")
            for idx, g in enumerate(guids):
                vp = vehicle_guids.get(g)
                if not vp:
                    bad(f"[{label}] {array_name}[{idx}] GUID {g} does not resolve to a stage vehicle prefab")
                elif not os.path.basename(vp).startswith(prefix):
                    bad(f"[{label}] {array_name}[{idx}] resolves to {os.path.basename(vp)}, expected prefix {prefix}")
        # Overlay presenter live fields
        ov_txt = read(overlay_path)
        if "Collider:" in ov_txt:
            bad(f"[{label}] overlay prefab contains a collider")
        for pfield in ("targetPrefab", "debrisPrefab"):
            m = re.search(pfield + r": \{fileID: (\d+), guid: ([0-9a-f]{32})", ov_txt)
            if not m or m.group(1) == "0" or m.group(2) == "0" * 32:
                bad(f"[{label}] overlay presenter {pfield} missing/null")
        mcore = re.search(r"hardwareCore: \{fileID: (\d+)\}", ov_txt)
        if not mcore or mcore.group(1) == "0" or ("&" + mcore.group(1)) not in ov_txt:
            bad(f"[{label}] overlay presenter hardwareCore missing or not a local object reference")
        # StageCatalog live entry: id/name/target/thumbnail
        block = catalog_by_id.get(cfg["catalogId"])
        if not block:
            bad(f"[{label}] StageCatalog missing entry {cfg['catalogId']}")
        else:
            for field, expected in (("Name", cfg["catalogName"]), ("Target", cfg["catalogTarget"])):
                fm = re.search(r"^\s*%s:\s*(.+?)\s*$" % field, block, re.M)
                if not fm or fm.group(1) != expected:
                    bad(f"[{label}] StageCatalog {field} {fm.group(1) if fm else None!r} != {expected!r}")
            tm = re.search(r"^\s*Thumbnail:\s*\{fileID: (\d+), guid: ([0-9a-f]{32})", block, re.M)
            if not tm or tm.group(2) == "0" * 32:
                bad(f"[{label}] StageCatalog entry has no thumbnail reference")
            else:
                if tm.group(2) in seen_thumbs:
                    bad(f"[{label}] thumbnail GUID {tm.group(2)} duplicated across stages")
                seen_thumbs.add(tm.group(2))
                if not os.path.exists(thumb_path + ".meta") or guid_of(thumb_path + ".meta") != tm.group(2):
                    bad(f"[{label}] StageCatalog thumbnail GUID does not match live {os.path.basename(thumb_path)} meta")
                if not os.path.exists(thumb_path):
                    bad(f"[{label}] thumbnail file missing")
    if len(seen_thumbs) != 4:
        bad(f"expected 4 distinct live stage thumbnails, found {len(seen_thumbs)}")

    # ---------------- C. Addressables local-only per-stage groups + built bundles
    aa_settings_path = os.path.join(ROOT, "Assets", "AddressableAssetsData", "AddressableAssetSettings.asset")
    if not os.path.exists(aa_settings_path):
        bad("AddressableAssetSettings.asset missing")
    else:
        aa_txt = read(aa_settings_path)
        if not re.search(r"^\s*m_BuildRemoteCatalog:\s*0\s*$", aa_txt, re.M):
            bad("Addressables remote catalog must stay disabled (m_BuildRemoteCatalog: 0)")
        if not re.search(r"^\s*m_CCDEnabled:\s*0\s*$", aa_txt, re.M):
            bad("Addressables CCD must stay disabled (m_CCDEnabled: 0)")
        if re.search(r"https?://", aa_txt):
            bad("Addressables settings contain a remote URL")
        for pid, pname in (("3d2031a1f32a24f4c89031c7e8ac880f", "Local.LoadPath"), ("888ffe297e3faff49b11560e7c86077f", "Local.BuildPath")):
            m = re.search(r"- m_Id: %s\s*\n\s*m_Value: ([^\n]+)" % pid, aa_txt)
            if not m or ("RuntimePath" not in m.group(1) and "BuildPath" not in m.group(1)):
                bad(f"Addressables profile value {pname} is not a local project path")
            if m and re.search(r"https?://", m.group(1)):
                bad(f"Addressables profile value {pname} points to a remote URL")
    catalog_dir = os.path.join(ROOT, "Library", "com.unity.addressables", "aa", "Android")
    for catalog_name in ("catalog.bin", "catalog.hash", "settings.json"):
        cp = os.path.join(catalog_dir, catalog_name)
        if not os.path.isfile(cp) or os.path.getsize(cp) <= 0:
            bad(f"built Addressables local catalog file missing/empty: Library/com.unity.addressables/aa/Android/{catalog_name}")
    bundle_dir = os.path.join(ROOT, "Library", "com.unity.addressables", "aa", "Android", "Android")
    if not os.path.isdir(bundle_dir):
        bad("built Addressables Android output directory missing (expected Library/com.unity.addressables/aa/Android/Android)")
    else:
        bundle_names = os.listdir(bundle_dir)
        for cfg in P5_STAGE_WIRING:
            cid = cfg["catalogId"].lower()
            assets_bundles = [n for n in bundle_names if n.startswith(cid + "_assets_all_") and n.endswith(".bundle")]
            scene_bundles = [n for n in bundle_names if n.startswith(cid + "_scenes_all_") and n.endswith(".bundle")]
            if len(assets_bundles) != 1 or len(scene_bundles) != 1:
                bad(f"expected exactly 1 assets + 1 scenes Addressables bundle for {cfg['catalogId']} (found {len(assets_bundles)}/{len(scene_bundles)})")
            for bname in assets_bundles + scene_bundles:
                if os.path.getsize(os.path.join(bundle_dir, bname)) <= 0:
                    bad(f"empty Addressables bundle {bname}")
        for cfg in P5_STAGE_WIRING:
            group_path = os.path.join(ROOT, "Assets", "AddressableAssetsData", "AssetGroups", cfg["catalogId"] + ".asset")
            schema_path = os.path.join(ROOT, "Assets", "AddressableAssetsData", "AssetGroups", "Schemas", cfg["catalogId"] + "_BundledAssetGroupSchema.asset")
            if not os.path.exists(group_path) or not os.path.exists(schema_path):
                bad(f"[{cfg['key']}] Addressables group/schema missing")
                continue
            group_txt = read(group_path)
            schema_txt = read(schema_path)
            if not re.search(r"^\s*m_GroupName:\s*%s\s*$" % cfg["catalogId"], group_txt, re.M):
                bad(f"[{cfg['key']}] Addressables group name mismatch")
            entries = re.findall(r"- m_GUID: ([0-9a-f]{32})\s*\n\s*m_Address: (\S+)", group_txt)
            expected_entries = {
                cfg["catalogId"] + "/scene": guid_of(os.path.join(ROOT, cfg["scene"] + ".meta")),
                cfg["catalogId"] + "/config": guid_of(os.path.join(ROOT, cfg["config"] + ".meta")),
            }
            if dict((addr, guid) for guid, addr in entries) != expected_entries:
                bad(f"[{cfg['key']}] Addressables group entries {entries} != live scene/config GUIDs {expected_entries}")
            if not re.search(r"m_BuildPath:\s*\n\s*m_Id: 888ffe297e3faff49b11560e7c86077f", schema_txt):
                bad(f"[{cfg['key']}] Addressables build path is not the local build path")
            if not re.search(r"m_LoadPath:\s*\n\s*m_Id: 3d2031a1f32a24f4c89031c7e8ac880f", schema_txt):
                bad(f"[{cfg['key']}] Addressables load path is not the local load path")
            if not re.search(r"^\s*m_IncludeInBuild:\s*1\s*$", schema_txt, re.M):
                bad(f"[{cfg['key']}] Addressables stage group must be included in build")
            if re.search(r"https?://", schema_txt):
                bad(f"[{cfg['key']}] Addressables schema contains a remote URL")

    # ---------------- D. Development-only diagnostic guard, save schema, build/quality config
    probe_path = os.path.join(ROOT, "Assets", "Game", "Core", "Phase0FrameProbe.cs")
    probe_txt = read(probe_path) if os.path.exists(probe_path) else ""
    probe_lines = [ln.strip() for ln in probe_txt.splitlines() if ln.strip()]
    if not probe_lines or probe_lines[0] != "#if DEVELOPMENT_BUILD" or probe_lines[-1] != "#endif" or "#else" in probe_txt:
        bad("Phase0FrameProbe.cs must be fully wrapped in a single #if DEVELOPMENT_BUILD ... #endif guard")
    project_setup = read(os.path.join(ROOT, "Assets", "Game", "Editor", "ProjectSetup.cs"))
    for token, label in (
        ("(bundle ? BuildOptions.None : BuildOptions.Development)", "dev APK Development / AAB release BuildOptions split"),
        ('(bundle ? "/RocketGame-Release.aab" : "/RocketGame-Development.apk")', "APK/AAB output paths"),
        ("ScriptingImplementation.IL2CPP", "IL2CPP backend"),
        ("ManagedStrippingLevel.Medium", "Medium managed stripping"),
        ("AndroidArchitecture.ARM64", "ARM64 architecture"),
        ("(AndroidSdkVersions)36", "target API 36"),
        ("AndroidApiLevel26", "minimum API 26"),
    ):
        if token not in project_setup:
            bad(f"ProjectSetup.cs missing {label}")
    campaign_src = read(os.path.join(ROOT, "Assets", "Game", "Core", "Rules", "Campaign.cs"))
    if not re.search(r"\bLatestVersion\s*=\s*1\s*;", campaign_src) or not re.search(r"\bStageCount\s*=\s*4\s*;", campaign_src):
        bad("Campaign save schema version or stage count changed (LatestVersion must remain 1, StageCount 4)")
    save_src = read(os.path.join(ROOT, "Assets", "Game", "Core", "SaveManager.cs"))
    for token in ("header.Version > CampaignData.LatestVersion", "IsReadOnly", "JsonUtility.FromJsonOverwrite"):
        if token not in save_src:
            bad(f"SaveManager.cs missing expected compatibility guard: {token}")
    ps_txt = read(os.path.join(ROOT, "ProjectSettings", "ProjectSettings.asset"))
    if not re.search(r"^\s*AndroidTargetSdkVersion:\s*36\s*$", ps_txt, re.M):
        bad("ProjectSettings target SDK is not 36")
    if not re.search(r"^\s*AndroidTargetArchitectures:\s*2\s*$", ps_txt, re.M):
        bad("ProjectSettings Android target architectures is not ARM64")

    # ---------------- E. Phase 5 release evidence record, immutable hashes and test outputs
    for doc in ("report.md", "gate5-packet.md", "release-checklist.md"):
        p = os.path.join(P5, doc)
        if not os.path.exists(p) or os.path.getsize(p) < 500:
            bad(f"phase5 {doc} missing or too small")
    record_path = os.path.join(P5, "phase5-release.json")
    record = None
    if not os.path.exists(record_path):
        bad("phase5-release.json missing (run Tools/RealHardware/build_phase5_release.py)")
    else:
        try:
            record = json.load(open(record_path, encoding="utf-8"))
        except Exception as exc:
            bad(f"phase5-release.json unreadable: {exc}")
    if record:
        if record.get("phase") != "5":
            bad("phase5-release.json phase != 5")
        if record.get("manifestStatus") != FINAL_MANIFEST_STATUS:
            bad(f"phase5-release.json manifestStatus {record.get('manifestStatus')!r} != {FINAL_MANIFEST_STATUS!r}")
        ms = record.get("manifest", {})
        for k, v in expected_summary.items():
            if ms.get(k) != v:
                bad(f"phase5-release.json manifest.{k}={ms.get(k)!r} != recomputed {v!r}")
        if ms.get("legacyExemptions") != 0 or ms.get("budgetAmendments") != 7:
            bad("phase5-release.json must record legacyExemptions=0 and budgetAmendments=7")
        max_bytes = 220 * 1024 * 1024
        for key, label in (("apk", "final development APK"), ("releaseAab", "release AAB")):
            art = record.get(key, {})
            rel = art.get("path", "")
            full = os.path.join(ROOT, rel)
            if not rel.startswith("Builds/Android/") or not os.path.exists(full):
                bad(f"phase5-release.json {key} missing: {rel!r}")
                continue
            size = os.path.getsize(full)
            if art.get("bytes") != size or art.get("sha256") != sha256(full):
                bad(f"phase5-release.json {key} bytes/sha256 stale or tampered: {rel}")
            if size > max_bytes:
                bad(f"{label} {size} bytes exceeds 220 MiB budget")
        tests = record.get("tests", {})
        for key, minexpected in (("editMode", 134), ("playMode", 42)):
            t = tests.get(key, {})
            xml_rel = t.get("file", "")
            xml_path = os.path.join(ROOT, xml_rel)
            live = _xml_test_summary(xml_path)
            if not xml_rel.startswith("docs/real-hardware/phase5/") or live is None:
                bad(f"phase5 test evidence {key} XML missing/unreadable: {xml_rel!r}")
                continue
            if t.get("sha256") != sha256(xml_path):
                bad(f"phase5 test evidence {key} XML sha256 stale or tampered")
            for f in ("result", "total", "passed", "failed", "skipped"):
                if t.get(f) != live[f]:
                    bad(f"phase5 test evidence {key}.{f}={t.get(f)!r} differs from live XML {live[f]!r}")
            if live["failed"] != 0 or live["skipped"] != 0 or live["result"] != "Passed" or live["passed"] != live["total"]:
                bad(f"{key} tests not green: {live}")
            if live["total"] < minexpected:
                bad(f"{key} test count {live['total']} < required minimum {minexpected}")
        camp = tests.get("campaign", {})
        camp_rel = camp.get("file", "")
        camp_path = os.path.join(ROOT, camp_rel)
        if not camp_rel.startswith("docs/real-hardware/phase5/") or not os.path.exists(camp_path):
            bad("phase5 campaign test log missing")
        else:
            if camp.get("sha256") != sha256(camp_path):
                bad("phase5 campaign test log sha256 stale or tampered")
            camp_txt = read(camp_path)
            passed_lines = re.findall(r"(?m)^PASS\s+.+$", camp_txt)
            bad_lines = re.findall(r"(?m)^(?:FAIL|ERROR|Exception|.*Unhandled).*$", camp_txt)
            if bad_lines:
                bad(f"campaign test log contains failures: {bad_lines[:3]}")
            if camp.get("passed") != len(passed_lines) or camp.get("total") != len(passed_lines) or len(passed_lines) < 36:
                bad(f"campaign test log PASS count {len(passed_lines)} != record {camp.get('passed')}/{camp.get('total')} or < 36")
        syn = tests.get("syntax", {})
        syn_rel = syn.get("file", "")
        syn_path = os.path.join(ROOT, syn_rel)
        if not syn_rel.startswith("docs/real-hardware/phase5/") or not os.path.exists(syn_path):
            bad("phase5 syntax log missing")
        else:
            if syn.get("sha256") != sha256(syn_path):
                bad("phase5 syntax log sha256 stale or tampered")
            if "C# syntax check passed." not in read(syn_path) or syn.get("result") != "passed":
                bad("phase5 syntax check did not pass")
        evidence = record.get("evidence", [])
        ev_names = set()
        if not isinstance(evidence, list) or not evidence:
            bad("phase5-release.json evidence list missing/empty")
        else:
            for item in evidence:
                rel = item.get("path", "")
                full = os.path.join(ROOT, rel)
                if not rel.startswith("docs/real-hardware/phase5/") or not os.path.exists(full):
                    bad(f"phase5 evidence missing/outside phase5 folder: {rel!r}")
                    continue
                if item.get("bytes") != os.path.getsize(full) or item.get("sha256") != sha256(full):
                    bad(f"phase5 evidence hash/bytes stale or tampered: {rel}")
                ev_names.add(os.path.basename(rel))
            for req in P5_REQUIRED_EVIDENCE:
                if req not in ev_names:
                    bad(f"phase5 required evidence file not hashed in release record: {req}")
            device_pngs = [n for n in ev_names if n.startswith("device_") and n.endswith(".png")]
            if len(device_pngs) < 20:
                bad(f"phase5 real-device screenshot evidence too small: {len(device_pngs)} device_*.png (need >= 20)")
        neg_path = os.path.join(P5, "validator-negative-test.txt")
        if not os.path.exists(neg_path):
            bad("validator-negative-test.txt missing (run run_phase5_negative_tests.py)")
        else:
            neg_txt = read(neg_path)
            codes = re.findall(r"(?m)^=== .+ === exit=(\d+)\s*$", neg_txt)
            if len(codes) < 10:
                bad(f"validator-negative-test.txt records only {len(codes)} negative cases (need >= 10)")
            if any(code == "0" for code in codes):
                bad("validator-negative-test.txt contains a negative case that unexpectedly passed (exit=0)")
            if "[UNEXPECTED RESULT]" in neg_txt or "ALL_OK" not in neg_txt:
                bad("validator-negative-test.txt marks an unexpected result or lacks ALL_OK summary")
            if record.get("validation", {}).get("negativeCases") != len(codes):
                bad("phase5-release.json validation.negativeCases does not match validator-negative-test.txt")

    if len(failures) == before:
        ok("Phase 5 final release gate: 94/94 manifest entries implemented (30/27/6/27/4), zero legacy_placeholder, zero legacy exemptions, 7 approved budget amendments unchanged, manifest status %s" % FINAL_MANIFEST_STATUS)
        ok("Phase 5 live four-stage wiring verified: configs (id/distance/launch/rocket+launcher models/EnvironmentHardware/AmbientLoop/VictoryCue/PickupClip), overlays (collider-free, target/debris/local hardwareCore), presenters, StageCatalog names/targets/thumbnails (4 distinct live sprites)")
        ok("Phase 5 Addressables verified: local-only build/load paths, remote catalog/CCD disabled, per-stage local group entries match live scene/config GUIDs, exactly one assets + one scenes bundle per stage under Library/com.unity.addressables/aa/Android/Android")
        ok("Phase 5 release guards verified: Phase0FrameProbe fully development-build-guarded, dev APK/AAB build options split, IL2CPP/ARM64/API 36/stripping config, save schema LatestVersion=1/StageCount=4 with legacy/newer-save guards")
        if record:
            ok("Phase 5 release evidence verified: APK/AAB hashes+sizes under 220 MiB budget, %d hashed evidence files, EditMode/PlayMode XML + campaign + syntax test logs green, negative regression log (%d cases) all failing as expected" % (len(record.get("evidence", [])), record.get("validation", {}).get("negativeCases", 0)))
        else:
            ok("Phase 5 release evidence verified")


if __name__ == "__main__":
    main()
