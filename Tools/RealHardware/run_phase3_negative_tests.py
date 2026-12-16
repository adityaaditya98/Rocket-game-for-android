"""Runs Phase 3 negative regression cases against Tools/RealHardware/validate_hardware.py (--gate 3) and records
the results in docs/real-hardware/phase3/validator-negative-test.txt. Every mutation is applied to backed-up
project files and restored in a finally block; temporary reports go to a temp path.
Run: python Tools/RealHardware/run_phase3_negative_tests.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P3 = os.path.join(DOCS, "phase3")
MANIFEST = os.path.join(DOCS, "manifest.draft.json")
TMP_REPORT = os.path.join(P3, "_negative-report.tmp")
OUT = os.path.join(P3, "validator-negative-test.txt")

ARCTIC_PREFABS = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Arctic", "Prefabs")
ICEBERG_PREFAB = os.path.join(ARCTIC_PREFABS, "World", "IcebergSlalom_A.prefab")
TWINBERG_PREFAB = os.path.join(ARCTIC_PREFABS, "World", "TwinBerg_A.prefab")
ICENEEDLE_PREFAB = os.path.join(ARCTIC_PREFABS, "World", "IceNeedle_A.prefab")
ARCTIC_OVERLAY = os.path.join(ARCTIC_PREFABS, "Environment", "ArcticHardwareOverlay.prefab")
CONFIG_ARCTIC = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage02_ArcticHarbor", "Stage02_ArcticHarbor_Config.asset")
CATALOG = os.path.join(ROOT, "Assets", "Game", "GeneratedCore", "StageCatalog.asset")


def read(path):
    return open(path, encoding="utf-8", errors="ignore").read()


def backup(path):
    return open(path, "rb").read()


def restore(path, data):
    with open(path, "wb") as f:
        f.write(data)


def run_validator(report=TMP_REPORT):
    cmd = [sys.executable, os.path.join(ROOT, "Tools", "RealHardware", "validate_hardware.py"),
           "--gate", "3", "--report", report]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def mutate_json(path, fn):
    data = json.loads(read(path))
    fn(data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def entry(data, entry_id):
    return next(a for a in data["assets"] if a["id"] == entry_id)


def duplicate_material_slots(path, extra=2):
    txt = read(path)
    m = re.search(r"(m_Materials:\s*\n)((?:\s*-\s*\{[^\n]+\}\n)+)", txt)
    if not m:
        raise RuntimeError("No m_Materials block in " + path)
    lines = m.group(2).splitlines()
    first = lines[0] + "\n"
    new_block = m.group(1) + m.group(2) + first * extra
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt[:m.start()] + new_block + txt[m.end():])


def main():
    results = []
    all_ok = True

    def case(title, setup, restore_paths, expected_any, expected_all=None):
        nonlocal all_ok
        backups = {p: backup(p) for p in restore_paths}
        try:
            setup()
            code, out = run_validator()
        finally:
            for p, data in backups.items():
                restore(p, data)
            if os.path.exists(TMP_REPORT):
                os.remove(TMP_REPORT)
        fail_lines = [ln for ln in out.splitlines() if ln.startswith("FAIL ")]
        matched_all = all(any(sub in ln for ln in fail_lines) for sub in (expected_all or []))
        any_ok = any(any(sub in ln for ln in fail_lines) for sub in expected_any)
        ok = code != 0 and any_ok and matched_all
        all_ok = all_ok and ok
        results.append(f"=== {title} === exit={code}" + ("" if ok else "   [UNEXPECTED RESULT]"))
        for ln in fail_lines:
            results.append(ln)
        results.append("")

    # 1. Hero landmark LOD0 triangle budget violation (IcebergSlalom_A actual 1266 > lowered budget 800)
    case("Phase 3 hero landmark LOD0 triangle budget violation (landmark.arctic.iceberg_slalom lod0_tris lowered to 800 < actual 1266)",
         lambda: mutate_json(MANIFEST, lambda d: entry(d, "landmark.arctic.iceberg_slalom")["budget"].update(lod0_tris=800)),
         [MANIFEST],
         ["IcebergSlalom_A: LOD0 has 1266 tris > budget 800 (landmark.arctic.iceberg_slalom)"],
         ["manifest budget.lod0_tris=800 differs from canonical hero profile 45000"])

    # 2. LOD count violation: remove one LOD threshold from TwinBerg_A prefab (3 -> 2 LODs < budget 3)
    def setup_lod_count():
        txt = read(TWINBERG_PREFAB)
        txt2, n = re.subn(r"screenRelativeHeight:[^\n]*", "screenRelativeHeightRemoved: 0", txt, count=1)
        if n != 1:
            raise RuntimeError("screenRelativeHeight line not found in TwinBerg_A prefab")
        with open(TWINBERG_PREFAB, "w", encoding="utf-8") as f:
            f.write(txt2)
    case("Phase 3 LOD count violation (TwinBerg_A prefab loses one LOD -> 2 LODs < budget lods=3)",
         setup_lod_count, [TWINBERG_PREFAB],
         ["TwinBerg_A: 2 LODs violates landmark.arctic.twin_bergs budget lods=3"],
         ["TwinBerg_A: live LOD level count 2 != provenance 3"])

    # 3. Duplicate serialized material slots (IceNeedle_A 3 -> 5 slots > budget 4, duplicates counted)
    case("Phase 3 duplicate material slots in landmark prefab (IceNeedle_A gains 2 duplicate slots -> 6 > budget 4)",
         lambda: duplicate_material_slots(ICENEEDLE_PREFAB, 2), [ICENEEDLE_PREFAB],
         ["IceNeedle_A: 6 material slots exceeds landmark.arctic.ice_needles budget 4"],
         ["IceNeedle_A: live material slots 6 != provenance 4"])

    # 4. Missing audio GUID reference: Stage02 AmbientLoop GUID stripped to zeros
    def setup_audio_guid():
        txt = read(CONFIG_ARCTIC)
        txt2 = re.sub(r"(AmbientLoop:\s*\{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + "0" * 32, txt)
        if txt2 == txt:
            raise RuntimeError("AmbientLoop line not found in Stage02 config")
        with open(CONFIG_ARCTIC, "w", encoding="utf-8") as f:
            f.write(txt2)
    case("Phase 3 missing ambience audio GUID reference (Stage02 AmbientLoop GUID zeroed)",
         setup_audio_guid, [CONFIG_ARCTIC],
         ["config AmbientLoop does not reference the authored ambience clip"],
         ["config sha differs from provenance"])

    # 5. Stale thumbnail reference in live StageCatalog (Stage03 thumbnail GUID replaced)
    def setup_thumbnail_ref():
        txt = read(CATALOG)
        m = re.search(r"-\s*Id:\s*Stage03_VolcanicCanyon\b.*?(?=^\s*-\s*Id:|\Z)", txt, re.S | re.M)
        if not m:
            raise RuntimeError("Stage03 catalog block not found")
        block = m.group(0)
        block2 = re.sub(r"(Thumbnail:\s*\{[^}]*guid:\s*)[0-9a-f]{32}", r"\g<1>" + "1" * 32, block)
        if block2 == block:
            raise RuntimeError("Stage03 Thumbnail GUID not found")
        with open(CATALOG, "w", encoding="utf-8") as f:
            f.write(txt[:m.start()] + block2 + txt[m.end():])
    case("Phase 3 stale/wrong map thumbnail reference in live StageCatalog (Stage03 thumbnail GUID replaced)",
         setup_thumbnail_ref, [CATALOG],
         ["live StageCatalog entry Stage03_VolcanicCanyon does not reference thumbnail GUID"],
         ["StageCatalog asset hash differs from provenance"])

    # 6. Overlay presenter mismatch (debrisPrefab GUID replaced with target GUID)
    def setup_overlay_presenter():
        txt = read(ARCTIC_OVERLAY)
        m = re.search(r"targetPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", txt)
        if not m:
            raise RuntimeError("targetPrefab line not found in overlay")
        txt2 = re.sub(r"(debrisPrefab: \{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + m.group(1), txt)
        if txt2 == txt:
            raise RuntimeError("debrisPrefab line not found in overlay")
        with open(ARCTIC_OVERLAY, "w", encoding="utf-8") as f:
            f.write(txt2)
    case("Phase 3 overlay/presenter mismatch (ArcticHardwareOverlay debrisPrefab mutated to target prefab GUID)",
         setup_overlay_presenter, [ARCTIC_OVERLAY],
         ["overlay presenter targetPrefab/debrisPrefab GUIDs do not preserve Phase 2 target/debris prefabs"],
         ["overlay prefab missing/hash/guid mismatch"])

    # 7. Missing FX texture artifact in manifest (IceSpray.png removed from fx.ice_calving)
    def setup_missing_fx():
        def fn(d):
            e = entry(d, "fx.ice_calving")
            e["artifacts"] = [a for a in e["artifacts"] if not a.get("path", "").endswith("IceSpray.png")]
        mutate_json(MANIFEST, fn)
    case("Phase 3 missing hazard FX texture artifact (IceSpray.png removed from fx.ice_calving artifacts)",
         setup_missing_fx, [MANIFEST],
         ["fx.ice_calving: artifacts ['IceCrack.png', 'IceDust.png'] do not match required FX texture set ['IceCrack.png', 'IceDust.png', 'IceSpray.png']"])

    # 8. Pending Phase 3 entry with reconciled counters (fx.lava_geyser legacy_placeholder) still fails Gate 3
    def setup_pending():
        def fn(d):
            e = entry(d, "fx.lava_geyser")
            e["status"] = "legacy_placeholder"
            e["artifacts"] = []
            scope = d["phase3_scope"]
            scope["implemented_artifacts"] = 7
            scope["implemented_total"] = 26
            scope["pending"] = ["fx.lava_geyser"]
            scope["stages"]["volcanic_canyon"]["implemented"] = 7
            scope["stages"]["volcanic_canyon"]["artifact_entries"] = 2
            s = d["scopeSummary"]
            s["phase3_implemented"] = 26
            s["implemented_total"] = 89
            s["legacy_remaining"] = 5
        mutate_json(MANIFEST, fn)
    case("Phase 3 pending entry with reconciled scope counters (fx.lava_geyser left legacy_placeholder) fails Gate 3",
         setup_pending, [MANIFEST],
         ["Gate 3 final mode: 1 required Phase 3 entries are still pending"],
         ["Phase 3 canonical split must be 19 hardware + 8 artifacts, got 19 + 7"])

    # 9. Provenance LOD triangle stat tampered / budget exceeded (CargoDock LOD1 99999 tris, provenance only)
    def setup_prov_tris():
        prov_path = os.path.join(P3, "provenance-megapolis.json")
        def fn(p):
            p["models"]["CargoDock"]["unityLodTris"][1] = 99999
        mutate_json(prov_path, fn)
    case("Phase 3 provenance LOD1 triangle budget violation (CargoDock LOD1 99999 > budget 12000)",
         setup_prov_tris, [os.path.join(P3, "provenance-megapolis.json")],
         ["CargoDock: LOD1 has 99999 tris > budget 12000 (landmark.megapolis.cargo_dock)"],
         ["CargoDock: unity-mesh-stats row differs from provenance"])

    case_count = sum(1 for ln in results if ln.startswith("=== "))
    text = "\n".join(results)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(text[-3500:])
    print("PHASE3 NEGATIVE CASES:", case_count, "ALL_OK" if all_ok else "SOME_UNEXPECTED")
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
