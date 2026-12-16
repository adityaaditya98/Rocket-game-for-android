"""Runs Phase 5 final-mode (--gate 5) negative regression cases and records them in
docs/real-hardware/phase5/validator-negative-test.txt. Requires a passing gate 5 baseline; every mutation
is applied to backed-up project files and restored in a finally block. Temp reports go to a temp path.

Run: python Tools/RealHardware/run_phase5_negative_tests.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P5 = os.path.join(DOCS, "phase5")
MANIFEST = os.path.join(DOCS, "manifest.draft.json")
RELEASE = os.path.join(P5, "phase5-release.json")
TMP_REPORT = os.path.join(P5, "_negative-report.tmp")
OUT = os.path.join(P5, "validator-negative-test.txt")

CATALOG = os.path.join(ROOT, "Assets", "Game", "GeneratedCore", "StageCatalog.asset")
PROBE = os.path.join(ROOT, "Assets", "Game", "Core", "Phase0FrameProbe.cs")
BRIDGE = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Megapolis", "Prefabs", "World", "BridgeDeck_1.prefab")
FROST = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Arctic", "Prefabs", "Vehicles", "FrostPike_Tier0.prefab")
CONFIG_DESERT = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage01_DesertOutpost", "Stage01_DesertOutpost_Config.asset")
CONFIG_ARCTIC = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage02_ArcticHarbor", "Stage02_ArcticHarbor_Config.asset")
CONFIG_VOLCANIC = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage03_VolcanicCanyon", "Stage03_VolcanicCanyon_Config.asset")
CONFIG_MEGAPOLIS = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage04_MegapolisAtoll", "Stage04_MegapolisAtoll_Config.asset")
OVERLAY_MEGAPOLIS = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Megapolis", "Prefabs", "Environment", "MegapolisHardwareOverlay.prefab")
AA_SETTINGS = os.path.join(ROOT, "Assets", "AddressableAssetsData", "AddressableAssetSettings.asset")
AA_GROUP_MEGAPOLIS = os.path.join(ROOT, "Assets", "AddressableAssetsData", "AssetGroups", "Stage04_MegapolisAtoll.asset")
APK_INFO = os.path.join(P5, "apk-info.txt")


def read(path):
    return open(path, encoding="utf-8", errors="ignore").read()


def backup(path):
    return open(path, "rb").read()


def restore(path, data):
    with open(path, "wb") as f:
        f.write(data)


def run_validator():
    cmd = [sys.executable, os.path.join(ROOT, "Tools", "RealHardware", "validate_hardware.py"),
           "--gate", "5", "--report", TMP_REPORT]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def mutate_json(path, fn):
    data = json.loads(read(path))
    fn(data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def entry(data, entry_id):
    return next(a for a in data["assets"] if a["id"] == entry_id)


def patch_text(path, pattern, repl, count=1):
    txt = read(path)
    txt2, n = re.subn(pattern, repl, txt, count=count)
    if n == 0 or txt2 == txt:
        raise RuntimeError("mutation had no effect on " + path + " pattern=" + pattern)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(txt2)


def main():
    skip_baseline = "--skip-baseline" in sys.argv[1:]
    # Baseline must pass before negative cases are meaningful (unless bootstrapping the negative log itself).
    code, out = run_validator()
    if os.path.exists(TMP_REPORT):
        os.remove(TMP_REPORT)
    if code != 0 and not skip_baseline:
        print("Gate 5 baseline is not passing; cannot run negative regressions.")
        for ln in out.splitlines():
            if ln.startswith("FAIL "):
                print(ln)
        sys.exit(2)
    baseline_note = "baseline=PASS" if code == 0 else "baseline=NOT_PASSING_SKIPPED_BY_FLAG"

    results = []
    all_ok = True

    def case(title, setup, restore_paths, expected_all):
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
        matched_all = all(any(sub in ln for ln in fail_lines) for sub in expected_all)
        ok = code != 0 and matched_all
        all_ok = all_ok and ok
        results.append("=== %s === exit=%d%s" % (title, code, "" if ok else "   [UNEXPECTED RESULT]"))
        if not matched_all:
            results.append("MISSING EXPECTED DIAGNOSTICS: " + repr([s for s in expected_all if not any(s in ln for ln in fail_lines)]))
        for ln in fail_lines:
            results.append(ln)
        results.append("")

    # 1. Pending / legacy placeholder entry (no scope counter updates)
    def setup_pending():
        def fn(d):
            e = entry(d, "pickup.cash_core.volcanic_canyon")
            e["status"] = "legacy_placeholder"
            e.pop("hardwareBindings", None)
        mutate_json(MANIFEST, fn)
    case("Gate 5 pending entry left legacy_placeholder (pickup.cash_core.volcanic_canyon)",
         setup_pending, [MANIFEST],
         ["[phase5] entries not implemented with their canonical phase status",
          "[phase5] legacy_placeholder entries remain"])

    # 2. Legacy exemption added (must be zero at Gate 5)
    def setup_exemption():
        def fn(d):
            d.setdefault("exemptionPolicy", {})["legacyExemptions"] = [
                {"category": "decal", "stage": "megapolis_atoll", "reason": "negative test"}]
        mutate_json(MANIFEST, fn)
    case("Gate 5 legacy exemption injected into manifest exemptionPolicy",
         setup_exemption, [MANIFEST],
         ["[phase5] legacyExemptions must be empty at Gate 5"])

    # 3. Manifest status not final
    def setup_status():
        def fn(d):
            d["status"] = "phase4-complete-awaiting-gate4"
        mutate_json(MANIFEST, fn)
    case("Gate 5 manifest status stale (phase4-complete-awaiting-gate4 instead of phase5 final status)",
         setup_status, [MANIFEST],
         ["[phase5] manifest status"])

    # 4. Unapproved budget amendment appended
    def setup_amendment():
        def fn(d):
            d["budgetAmendments"]["changes"].append({
                "entries": "rocket.arctic_harbor.frost_pike.t0..t3", "field": "lod0_tris", "from": 45000, "to": 60000,
                "reason": "unapproved negative-test amendment"})
        mutate_json(MANIFEST, fn)
    case("Gate 5 unapproved 8th budget amendment added to manifest",
         setup_amendment, [MANIFEST],
         ["[phase5] budget amendments differ from the 7 approved amendments"])

    # 5. Duplicate serialized material slot on a Phase 3 prefab (BridgeDeck_1 budget materials_max=3 -> 4 slots)
    def setup_duplicate_slot():
        txt = read(BRIDGE)
        m = re.search(r"(m_Materials:\s*\n)((?:\s*-\s*\{[^\n]+\}\n)+)", txt)
        if not m:
            raise RuntimeError("No m_Materials block in BridgeDeck_1.prefab")
        lines = m.group(2).splitlines(True)
        new_block = m.group(1) + m.group(2) + lines[0]
        with open(BRIDGE, "w", encoding="utf-8", newline="") as f:
            f.write(txt[:m.start()] + new_block + txt[m.end():])
    case("Gate 5 duplicate serialized material slot on BridgeDeck_1.prefab (4 slots > budget 3)",
         setup_duplicate_slot, [BRIDGE],
         ["BridgeDeck_1: prefab missing/hash/guid mismatch",
          "BridgeDeck_1: live material slots 4 != provenance 3",
          "BridgeDeck_1: 4 material slots exceeds landmark.megapolis.bridge_decks budget 3"])

    # 6. Wrong mesh subasset binding on FrostPike_Tier0 prefab (fileID perturbed)
    def setup_mesh_binding():
        txt = read(FROST)
        m = re.search(r"(m_Mesh: \{fileID: )(\d+)(, guid: [0-9a-f]{32})", txt)
        if not m:
            raise RuntimeError("No m_Mesh reference in FrostPike_Tier0.prefab")
        new_id = str(int(m.group(2)) + 1)
        txt2 = txt[:m.start()] + m.group(1) + new_id + m.group(3) + txt[m.end():]
        with open(FROST, "w", encoding="utf-8", newline="") as f:
            f.write(txt2)
    case("Gate 5 wrong mesh subasset binding in FrostPike_Tier0.prefab (fileID +1)",
         setup_mesh_binding, [FROST],
         ["FrostPike_Tier0: prefab mesh subassets do not match manifest binding (rocket.arctic_harbor.frost_pike.t0)"])

    # 7. LOD count violation on FrostPike_Tier0 prefab (3 -> 2 LOD levels)
    def setup_lod_count():
        txt = read(FROST)
        matches = list(re.finditer(r"(?m)^\s*-\s*screenRelativeHeight: [^\n]*\n", txt))
        if len(matches) < 3:
            raise RuntimeError("Expected 3 LOD threshold lines in FrostPike_Tier0.prefab, found %d" % len(matches))
        m = matches[1]
        txt2 = txt[:m.start()] + txt[m.end():]
        with open(FROST, "w", encoding="utf-8", newline="") as f:
            f.write(txt2)
    case("Gate 5 LOD count violation in FrostPike_Tier0.prefab (one LOD level removed: 2 < budget lods=3)",
         setup_lod_count, [FROST],
         ["FrostPike_Tier0: LOD count 2 exceeds/violates budget lods=3 (rocket.arctic_harbor.frost_pike.t0)"])

    # 8. Nozzle anchor missing on FrostPike_Tier0 prefab
    def setup_nozzle():
        patch_text(FROST, r"m_Name: Nozzle anchor(\r?\n)", r"m_Name: Nozzle anchor X\1")
    case("Gate 5 nozzle anchor contract broken in FrostPike_Tier0.prefab (Nozzle anchor renamed)",
         setup_nozzle, [FROST],
         ["FrostPike_Tier0: expected exactly 1 Nozzle anchor, found 0"])

    # 9. StageCatalog stage name/title corrupted
    def setup_catalog_name():
        patch_text(CATALOG, r"Name: Desert Outpost(\r?\n)", r"Name: Desert Outpost X\1")
    case("Gate 5 StageCatalog title corrupted (Desert Outpost -> Desert Outpost X)",
         setup_catalog_name, [CATALOG],
         ["[phase5] [desert] StageCatalog Name"])

    # 10. Broken AmbientLoop reference in Stage04 config
    def setup_ambient():
        patch_text(CONFIG_MEGAPOLIS, r"(AmbientLoop: \{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + "0" * 32)
    case("Gate 5 broken AmbientLoop reference in Stage04 Megapolis config (GUID zeroed)",
         setup_ambient, [CONFIG_MEGAPOLIS],
         ["[phase5] [megapolis] config AmbientLoop missing/null"])

    # 11. Broken shared PickupClip reference in Stage02 config
    def setup_pickup():
        patch_text(CONFIG_ARCTIC, r"(PickupClip: \{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + "0" * 32)
    case("Gate 5 broken PickupClip reference in Stage02 Arctic config (GUID zeroed)",
         setup_pickup, [CONFIG_ARCTIC],
         ["[phase5] [arctic] config PickupClip GUID"])

    # 12. Broken EnvironmentHardware overlay reference in Stage01 config
    def setup_overlay_ref():
        patch_text(CONFIG_DESERT, r"(EnvironmentHardware: \{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + "0" * 32)
    case("Gate 5 broken EnvironmentHardware reference in Stage01 Desert config (GUID zeroed)",
         setup_overlay_ref, [CONFIG_DESERT],
         ["[phase5] [desert] config EnvironmentHardware does not reference DesertHardwareOverlay.prefab"])

    # 13. Overlay presenter targetPrefab reference broken in Megapolis overlay
    def setup_target_ref():
        patch_text(OVERLAY_MEGAPOLIS, r"(targetPrefab: \{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + "0" * 32)
    case("Gate 5 broken overlay presenter targetPrefab reference in Megapolis overlay (GUID zeroed)",
         setup_target_ref, [OVERLAY_MEGAPOLIS],
         ["[phase5] [megapolis] overlay presenter targetPrefab missing/null"])

    # 14. Addressables group entry address mutated for Stage04
    def setup_aa_group():
        patch_text(AA_GROUP_MEGAPOLIS, r"m_Address: Stage04_MegapolisAtoll/config(\r?\n)", r"m_Address: Stage04_MegapolisAtoll/configX\1")
    case("Gate 5 Addressables stage group entry address mutated (Stage04 Megapolis config)",
         setup_aa_group, [AA_GROUP_MEGAPOLIS],
         ["[phase5] [megapolis] Addressables group entries"])

    # 15. Addressables remote catalog re-enabled
    def setup_aa_remote():
        patch_text(AA_SETTINGS, r"m_BuildRemoteCatalog: 0", "m_BuildRemoteCatalog: 1")
    case("Gate 5 Addressables remote catalog re-enabled in AddressableAssetSettings",
         setup_aa_remote, [AA_SETTINGS],
         ["[phase5] Addressables remote catalog must stay disabled"])

    # 16. Development-build guard removed from Phase0FrameProbe.cs
    def setup_probe_guard():
        txt = read(PROBE)
        if "#if DEVELOPMENT_BUILD" not in txt:
            raise RuntimeError("probe guard not found")
        txt2 = txt.replace("#if DEVELOPMENT_BUILD", "// guard removed by negative test", 1)
        with open(PROBE, "w", encoding="utf-8", newline="") as f:
            f.write(txt2)
    case("Gate 5 development-only diagnostic guard removed from Phase0FrameProbe.cs",
         setup_probe_guard, [PROBE],
         ["[phase5] Phase0FrameProbe.cs must be fully wrapped in a single #if DEVELOPMENT_BUILD ... #endif guard"])

    # 17. APK hash tampered in release record
    def setup_apk_hash():
        def fn(d):
            d["apk"]["sha256"] = "0" * 64
        mutate_json(RELEASE, fn)
    case("Gate 5 release record final APK sha256 tampered",
         setup_apk_hash, [RELEASE],
         ["phase5-release.json apk bytes/sha256 stale or tampered"])

    # 18. Hashed evidence file tampered (apk-info.txt)
    def setup_evidence():
        with open(APK_INFO, "a", encoding="utf-8") as f:
            f.write("\ntampered by negative test\n")
    case("Gate 5 hashed device/release evidence file tampered (apk-info.txt appended)",
         setup_evidence, [APK_INFO],
         ["phase5 evidence hash/bytes stale or tampered"])

    # 19. Test total tampered in release record (differs from live XML)
    def setup_test_total():
        def fn(d):
            d["tests"]["editMode"]["total"] = d["tests"]["editMode"]["total"] + 1
        mutate_json(RELEASE, fn)
    case("Gate 5 release record EditMode test total differs from live XML",
         setup_test_total, [RELEASE],
         ["phase5 test evidence editMode.total"])

    case_count = sum(1 for ln in results if ln.startswith("=== "))
    results.append("# %s" % baseline_note)
    results.append("PHASE5 NEGATIVE CASES: %d %s" % (case_count, "ALL_OK" if all_ok else "SOME_UNEXPECTED"))
    text = "\n".join(results)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text[-5000:])
    print("PHASE5 NEGATIVE CASES:", case_count, "ALL_OK" if all_ok else "SOME_UNEXPECTED")
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
