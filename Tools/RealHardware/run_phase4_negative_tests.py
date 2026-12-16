"""Runs Phase 4 negative regression cases against Tools/RealHardware/validate_hardware.py (--gate 4) and records
the results in docs/real-hardware/phase4/validator-negative-test.txt. Every mutation is applied to backed-up
project files and restored in a finally block; temporary reports go to a temp path.
Run: python Tools/RealHardware/run_phase4_negative_tests.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P4 = os.path.join(DOCS, "phase4")
MANIFEST = os.path.join(DOCS, "manifest.draft.json")
TMP_REPORT = os.path.join(P4, "_negative-report.tmp")
OUT = os.path.join(P4, "validator-negative-test.txt")

ARCTIC_ROOT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Arctic")
ARCTIC_CORE = os.path.join(ARCTIC_ROOT, "Prefabs", "World", "CashCore.prefab")
ARCTIC_OVERLAY = os.path.join(ARCTIC_ROOT, "Prefabs", "Environment", "ArcticHardwareOverlay.prefab")
CONFIG_VOLCANIC = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage03_VolcanicCanyon", "Stage03_VolcanicCanyon_Config.asset")
PROV_ARCTIC = os.path.join(P4, "provenance-arctic.json")


def read(path):
    return open(path, encoding="utf-8", errors="ignore").read()


def backup(path):
    return open(path, "rb").read()


def restore(path, data):
    with open(path, "wb") as f:
        f.write(data)


def run_validator(report=TMP_REPORT):
    cmd = [sys.executable, os.path.join(ROOT, "Tools", "RealHardware", "validate_hardware.py"),
           "--gate", "4", "--report", report]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def mutate_json(path, fn):
    data = json.loads(read(path))
    fn(data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def entry(data, entry_id):
    return next(a for a in data["assets"] if a["id"] == entry_id)


def duplicate_material_slots(path, extra=1):
    txt = read(path)
    m = re.search(r"(m_Materials:\s*\n)((?:\s*-\s*\{[^\n]+\}\n)+)", txt)
    if not m:
        raise RuntimeError("No m_Materials block in " + path)
    lines = m.group(2).splitlines()
    first = lines[0] + "\n"
    new_block = m.group(1) + m.group(2) + first * extra
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt[:m.start()] + new_block + txt[m.end():])


def replace_in_prefab_instance_with_guid(path, guid, fn):
    txt = read(path)
    # Locate the PrefabInstance block whose m_SourcePrefab references the given prefab GUID.
    for m in re.finditer(r"--- !u!1001 &\d+\n(.*?)(?=\n--- !u!|\Z)", txt, re.S):
        block = m.group(1)
        if f"m_SourcePrefab: {{fileID: 100100000, guid: {guid}" in block:
            new_block = fn(block)
            if new_block == block:
                raise RuntimeError("PrefabInstance mutation had no effect for " + guid)
            with open(path, "w", encoding="utf-8") as f:
                f.write(txt[:m.start(1)] + new_block + txt[m.end(1):])
            return
    raise RuntimeError(f"PrefabInstance for GUID {guid} not found in {path}")


def main():
    results = []
    all_ok = True
    arctic_guid = re.search(r"^guid:\s*([0-9a-f]{32})", read(ARCTIC_CORE + ".meta"), re.M).group(1)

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

    # 1. Duplicate serialized material slot on a new CashCore prefab (3 -> 4 slots > pickup budget 3)
    case("Phase 4 duplicate material slot on Arctic CashCore prefab (3 -> 4 serialized slots > budget 3)",
         lambda: duplicate_material_slots(ARCTIC_CORE, 1), [ARCTIC_CORE],
         ["serialized material slot count 4 exceeds budget 3 (pickup.cash_core.arctic_harbor)",
          "4 material slots exceeds budget 3"],
         ["live material slots 4 != provenance 3", "CashCore prefab missing/hash/guid mismatch"])

    # 2. Missing/incorrect PickupClip GUID in a stage config (Stage03 Volcanic)
    def setup_pickup_guid():
        txt = read(CONFIG_VOLCANIC)
        txt2 = re.sub(r"(PickupClip:\s*\{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + "0" * 32, txt)
        if txt2 == txt:
            raise RuntimeError("PickupClip line not found in Stage03 config")
        with open(CONFIG_VOLCANIC, "w", encoding="utf-8") as f:
            f.write(txt2)
    case("Phase 4 missing/incorrect PickupClip GUID in stage config (Stage03 Volcanic PickupClip GUID zeroed)",
         setup_pickup_guid, [CONFIG_VOLCANIC],
         ["does not match shared pickup audio GUID", "config PickupClip missing/null or does not reference the shared ui_pickup GUID"],
         ["config sha differs from shared provenance", "config sha differs from provenance"])

    # 3. Missing hardwareCore presenter reference in overlay (local fileID zeroed)
    def setup_hardware_core_ref():
        txt = read(ARCTIC_OVERLAY)
        txt2 = re.sub(r"hardwareCore: \{fileID: \d+\}", "hardwareCore: {fileID: 0}", txt, count=1)
        if txt2 == txt:
            raise RuntimeError("hardwareCore line not found in Arctic overlay")
        with open(ARCTIC_OVERLAY, "w", encoding="utf-8") as f:
            f.write(txt2)
    case("Phase 4 missing presenter hardwareCore reference in overlay (Arctic hardwareCore fileID zeroed)",
         setup_hardware_core_ref, [ARCTIC_OVERLAY],
         ["overlay presenter hardwareCore missing or not a local object reference"],
         ["overlay prefab missing/hash/guid mismatch"])

    # 4. Stale scope/pending mismatch (Volcanic Cash Core left legacy_placeholder without reconciling scope)
    def setup_pending():
        def fn(d):
            e = entry(d, "pickup.cash_core.volcanic_canyon")
            e["status"] = "legacy_placeholder"
            e.pop("hardwareBindings", None)
        mutate_json(MANIFEST, fn)
    case("Phase 4 pending/stale scope mismatch (pickup.cash_core.volcanic_canyon left legacy_placeholder) fails Gate 4",
         setup_pending, [MANIFEST],
         ["Gate 4 final mode: 1 required Phase 4 entries are still pending",
          "phase4_scope implemented counts do not match actual manifest entries",
          "legacy_placeholder entries remain: ['pickup.cash_core.volcanic_canyon']"],
         ["volcanic_canyon: status is 'legacy_placeholder' (expected implemented_phase4)"])

    # 5. Provenance LOD0 triangle budget tampered on Arctic CashCore (9000 > budget 8000)
    def setup_prov_tris():
        def fn(p):
            p["models"]["CashCore"]["unityLodTris"][0] = 9000
        mutate_json(PROV_ARCTIC, fn)
    case("Phase 4 CashCore provenance LOD0 triangle budget violation (Arctic CashCore LOD0 9000 > budget 8000)",
         setup_prov_tris, [PROV_ARCTIC],
         ["LOD0 has 9000 tris > budget 8000 (pickup.cash_core.arctic_harbor)"],
         ["unity stats row differs from provenance"])

    # 6. Overlay CashCore placement override mutated (position x 5 -> 9 in the CashCore prefab instance)
    def setup_core_position():
        def fn(block):
            return re.sub(r"(propertyPath: m_LocalPosition\.x\n\s+value: )5(\.?\d*)?(\n)",
                          lambda m: m.group(1) + "9" + (m.group(2) or "") + m.group(3), block, count=1)
        replace_in_prefab_instance_with_guid(ARCTIC_OVERLAY, arctic_guid, fn)
    case("Phase 4 overlay CashCore placement mismatch (Arctic CashCore prefab instance localPosition.x 5 -> 9)",
         setup_core_position, [ARCTIC_OVERLAY],
         ["CashCore overlay position"],
         ["overlay prefab missing/hash/guid mismatch"])

    # 7. Shared pickup audio artifact hash tampered in manifest (audio.ui_pickup sha256 zeroed)
    def setup_audio_hash():
        def fn(d):
            entry(d, "audio.ui_pickup")["artifacts"][0]["sha256"] = "0" * 64
        mutate_json(MANIFEST, fn)
    case("Phase 4 shared pickup audio artifact hash mismatch (audio.ui_pickup manifest sha256 tampered)",
         setup_audio_hash, [MANIFEST],
         ["audio.ui_pickup: sha256 mismatch", "audio.ui_pickup manifest artifact differs from shared provenance"])

    case_count = sum(1 for ln in results if ln.startswith("=== "))
    text = "\n".join(results)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print(text[-4200:])
    print("PHASE4 NEGATIVE CASES:", case_count, "ALL_OK" if all_ok else "SOME_UNEXPECTED")
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
