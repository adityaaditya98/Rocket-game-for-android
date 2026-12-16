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
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P05 = os.path.join(DOCS, "phase0.5")
CONTENT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert")
PREFABS = os.path.join(CONTENT, "Prefabs")
P1 = os.path.join(DOCS, "phase1")
P2 = os.path.join(DOCS, "phase2")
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", default=None, choices=["0.5", "1", "2"])
    ap.add_argument("--stage", default=None, choices=["arctic", "volcanic", "megapolis"])
    ap.add_argument("--report", default=None)
    args = ap.parse_args()
    global REPORT
    if args.report:
        REPORT = args.report
    elif args.gate == "2":
        REPORT = os.path.join(P2, "validation-report.txt")
    elif args.gate == "1":
        REPORT = os.path.join(P1, "validation-report.txt")
    os.makedirs(os.path.dirname(REPORT), exist_ok=True)

    manifest = json.load(open(os.path.join(DOCS, "manifest.draft.json"), encoding="utf-8"))
    membership_before = len(failures)
    validate_manifest_membership(manifest)
    if len(failures) == membership_before:
        ok("Manifest membership verified: 94 entries, 30 canonical Phase 0.5 IDs, 27 canonical Phase 1 IDs and 6 canonical Phase 2 IDs")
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
    if args.gate in ("1", "2") and pending_recomputed:
        fail(f"Gate {args.gate} final mode: %d required Phase 0.5 entries are still pending" % len(pending_recomputed))

    # 6. Phase 1: Arctic / Volcanic / Megapolis vehicles + stage exhaust FX (generalized stage-scoped checks).
    validate_phase1(manifest, args.gate, args.stage)

    # 7. Phase 2: Arctic / Volcanic / Megapolis capital targets + debris + integrated beacons.
    validate_phase2(manifest, args.gate, args.stage)

    if failures:
        out("RESULT: FAIL (%d issues)" % len(failures))
        code = 1
    else:
        if args.gate == "2":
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
    if gate in ("1", "2") and pending_recomputed:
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
        if gate == "2" and pending:
            fail("Gate 2 final mode: %d required Phase 2 entries are still pending" % len(pending))
    else:
        stage_key = P2_STAGES[stage_filter]["stageKey"]
        st_entries = [a for a in p2_entries if a.get("stage") == stage_key]
        st_impl = sum(1 for a in st_entries if a.get("status") == "implemented_phase2")
        st = manifest.get("phase2_scope", {}).get("stages", {}).get(stage_key, {})
        if len(st_entries) != 2 or st.get("required") != 2 or st.get("implemented") != st_impl:
            fail(f"phase2_scope.stages.{stage_key} counts do not match actual manifest entries")
        pending_stage = [a.get("id") for a in st_entries if a.get("status") != "implemented_phase2"]
        if gate == "2" and pending_stage:
            fail(f"Gate 2 final mode [{stage_key}]: {len(pending_stage)} required Phase 2 entries are still pending")
        out("SCOPE stage=%s required_phase2=2 implemented_total=%d pending=%d" % (stage_key, st_impl, len(pending_stage)))
    if checked_prefabs:
        ok("Checked %d Phase 2 target/debris prefabs (LODGroup levels, serialized material slots, triangle budgets, mesh bindings, beacon material) against per-entry manifest budgets" % checked_prefabs)


if __name__ == "__main__":
    main()
