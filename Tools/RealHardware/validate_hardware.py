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
REPORT = os.path.join(P05, "validation-report.txt")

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", default=None, choices=["0.5"])
    args = ap.parse_args()

    manifest = json.load(open(os.path.join(DOCS, "manifest.draft.json"), encoding="utf-8"))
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

    # 5. Scope reconciliation: recompute from required (phase 0.5) entries, never trust the stored pending summary.
    phase_entries = [a for a in manifest["assets"] if a.get("phase") == "0.5"]
    required = len(phase_entries)
    impl_hw = sum(1 for a in phase_entries if a["status"] == "implemented_phase0.5" and a.get("hardwareBindings"))
    impl_art = sum(1 for a in phase_entries if a["status"] == "implemented_phase0.5" and a.get("artifacts"))
    impl_total = sum(1 for a in phase_entries if a["status"] == "implemented_phase0.5")
    pending_recomputed = [a["id"] for a in phase_entries if a["status"] != "implemented_phase0.5"]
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

    if failures:
        out("RESULT: FAIL (%d issues)" % len(failures))
        code = 1
    else:
        out("RESULT: PASS" + (" (hardware slice; pending Phase 0.5 items remain)" if pending_recomputed else " (all Phase 0.5 entries implemented and budget-verified)"))
        code = 0
    open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    sys.exit(code)


def prov_prefab_rel(prov, prefab_name):
    for info in prov["assets"].values():
        for p in info.get("prefabs", []):
            if os.path.splitext(os.path.basename(p))[0] == prefab_name:
                return p
    return None


if __name__ == "__main__":
    main()
