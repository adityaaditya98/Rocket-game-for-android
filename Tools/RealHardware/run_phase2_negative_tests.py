"""Runs Phase 2 negative regression cases against Tools/RealHardware/validate_hardware.py (--gate 2)
and records the results in docs/real-hardware/phase2/validator-negative-test.txt.

Every mutation is applied to a backed-up project file and restored in a finally block; temporary validator
reports go to a temp path (--report) so clean validation reports are not overwritten.
Run: python Tools/RealHardware/run_phase2_negative_tests.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P2 = os.path.join(DOCS, "phase2")
MANIFEST = os.path.join(DOCS, "manifest.draft.json")
TMP_REPORT = os.path.join(P2, "_negative-report.tmp")
OUT = os.path.join(P2, "validator-negative-test.txt")

ARCTIC_TARGET = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Arctic", "Prefabs", "Targets", "IceboundFortress.prefab")
ARCTIC_OVERLAY = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Arctic", "Prefabs", "Environment", "ArcticHardwareOverlay.prefab")
CONFIG_VOLCANIC = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage03_VolcanicCanyon", "Stage03_VolcanicCanyon_Config.asset")
VOLCANIC_MAT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Volcanic", "Materials", "Emit_CyanWhite.mat")
PROV_VOLCANIC = os.path.join(P2, "provenance-volcanic.json")


def read(path):
    return open(path, encoding="utf-8").read()


def backup(path):
    return open(path, "rb").read()


def restore(path, data):
    with open(path, "wb") as f:
        f.write(data)


def run_validator(gate="2", report=TMP_REPORT):
    cmd = [sys.executable, os.path.join(ROOT, "Tools", "RealHardware", "validate_hardware.py"),
           "--gate", gate, "--report", report]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def mutate_json(path, fn):
    data = json.loads(read(path))
    fn(data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def entry(data, entry_id):
    return next(a for a in data["assets"] if a["id"] == entry_id)


def duplicate_material_slots(path, extra=3):
    txt = read(path)
    m = re.search(r"(m_Materials:\s*\n)((?:\s*-\s*\{[^\n]+\}\n)+)", txt)
    if not m:
        raise RuntimeError("No m_Materials block in " + path)
    lines = m.group(2).splitlines()
    first = lines[0] + "\n"
    new_block = m.group(1) + m.group(2) + first * extra
    txt = txt[:m.start()] + new_block + txt[m.end():]
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)


def main():
    results = []
    all_ok = True

    def case(title, setup, restore_paths, expected_any, expected_all=None):
        nonlocal all_ok
        backups = {p: backup(p) for p in restore_paths}
        try:
            setup()
            code, out = run_validator("2")
        finally:
            for p, data in backups.items():
                restore(p, data)
            if os.path.exists(TMP_REPORT):
                os.remove(TMP_REPORT)
        fail_lines = [ln for ln in out.splitlines() if ln.startswith("FAIL ")]
        matched = all(any(sub in ln for ln in fail_lines) for sub in (expected_all or []))
        any_ok = any(any(sub in ln for ln in fail_lines) for sub in expected_any)
        ok = code != 0 and any_ok and matched
        all_ok = all_ok and ok
        results.append(f"=== {title} === exit={code}" + ("" if ok else "   [UNEXPECTED RESULT]"))
        for ln in fail_lines:
            results.append(ln)
        results.append("")

    # 1. Target LOD2 triangle budget violation (Arctic Icebound Fortress actual LOD2 6840 > lowered budget 6000)
    case("Phase 2 target LOD2 triangle budget violation (target.arctic_harbor.icebound_fortress lod2 6000 < actual 6840)",
         lambda: mutate_json(MANIFEST, lambda d: entry(d, "target.arctic_harbor.icebound_fortress")["budget"].update(lod2_tris=6000)),
         [MANIFEST],
         ["IceboundFortress: LOD2 has 6840 tris > budget 6000 (target.arctic_harbor.icebound_fortress)"])

    # 2. Duplicate serialized material slots injected into target prefab (8 -> 11 > budget 8)
    case("Phase 2 duplicate material slot in target prefab (IceboundFortress gains 3 duplicate slots -> 11 > budget 8)",
         lambda: duplicate_material_slots(ARCTIC_TARGET, 3), [ARCTIC_TARGET],
         ["IceboundFortress: 11 material slots exceeds target.arctic_harbor.icebound_fortress budget 8"])

    # 3. Wrong prefab binding: target entry with debris prefab binding removed
    def setup_drop_debris():
        def fn(d):
            e = entry(d, "target.arctic_harbor.icebound_fortress")
            e["hardwareBindings"] = e["hardwareBindings"][:1]
        mutate_json(MANIFEST, fn)
    case("Phase 2 wrong prefab binding (target entry drops debris binding)", setup_drop_debris, [MANIFEST],
         ["hardwareBindings must be exactly [targetPrefab, debrisPrefab]"],
         ["hardwareBindings must be exactly [targetPrefab, debrisPrefab]"])

    # 4. Wrong prefab binding: beacon entry bound to the debris prefab instead of the integrated target prefab
    def setup_beacon_debris():
        def fn(d):
            t = entry(d, "target.arctic_harbor.icebound_fortress")
            b = entry(d, "pickup.target_beacon.arctic_harbor")
            debris = t["hardwareBindings"][1]
            b["hardwareBindings"] = [dict(debris)]
        mutate_json(MANIFEST, fn)
    case("Phase 2 wrong beacon prefab binding (pickup.target_beacon.arctic_harbor bound to debris prefab)", setup_beacon_debris, [MANIFEST],
         ["pickup.target_beacon.arctic_harbor: beacon entry must bind exactly the integrated target prefab"])

    # 5. Missing target config reference: Stage03 EnvironmentHardware GUID removed
    def setup_strip_config():
        txt = read(CONFIG_VOLCANIC)
        txt2 = re.sub(r"(EnvironmentHardware:\s*\{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + "0" * 32, txt)
        if txt2 == txt:
            raise RuntimeError("EnvironmentHardware line not found in " + CONFIG_VOLCANIC)
        with open(CONFIG_VOLCANIC, "w", encoding="utf-8") as f:
            f.write(txt2)
    case("Phase 2 missing target config reference (Stage03 EnvironmentHardware overlay GUID removed)", setup_strip_config, [CONFIG_VOLCANIC],
         ["Stage config EnvironmentHardware GUID 00000000000000000000000000000000 differs from overlay prefab GUID",
          "Stage config EnvironmentHardware is missing/not wired to the overlay prefab"],
         ["Stage config changed since provenance generation (stale wiring)"])

    # 6. Stale scope / pending mismatch: beacon entry marked legacy_placeholder without updating phase2_scope/scopeSummary
    case("Phase 2 stale scope/pending mismatch (pickup.target_beacon.megapolis_atoll legacy_placeholder, counters untouched)",
         lambda: mutate_json(MANIFEST, lambda d: entry(d, "pickup.target_beacon.megapolis_atoll").update(status="legacy_placeholder")),
         [MANIFEST],
         ["phase2_scope implemented counts do not match actual manifest entries",
          "phase2_scope.pending differs from actual unimplemented Phase 2 entries",
          "Gate 2 final mode: 1 required Phase 2 entries are still pending"],
         ["scopeSummary counts do not match recomputed manifest implementation/legacy totals (phase 2)"])

    # 7. Wrong beacon color/material metadata (Volcanic declared as gold Emit_Gold instead of cyan-white Emit_CyanWhite)
    def setup_wrong_beacon():
        def fn(d):
            b = entry(d, "pickup.target_beacon.volcanic_canyon")
            b["beaconMaterial"] = "Emit_Gold"
            b["beaconColor"] = "gold"
        mutate_json(MANIFEST, fn)
    case("Phase 2 wrong beacon color/material metadata (pickup.target_beacon.volcanic_canyon declared gold)", setup_wrong_beacon, [MANIFEST],
         ["pickup.target_beacon.volcanic_canyon: beaconMaterial/beaconColor must be Emit_CyanWhite/cyan-white"])

    # 8. Budget amendment removed and beacon budget reverted to pickup profile (2 LODs / 3 mats)
    def setup_revert_beacon_budget():
        def fn(d):
            b = entry(d, "pickup.target_beacon.arctic_harbor")
            b["budget"] = {"lods": 2, "lod0_tris": 8000, "lod1_tris": 1500, "lod2_tris": 0, "materials_max": 3,
                           "primary_texture_px": 1024, "shadow_lod_max": 0}
            d["budgetAmendments"]["changes"] = [c for c in d["budgetAmendments"]["changes"]
                                                if c.get("entries") != "pickup.target_beacon.arctic_harbor"]
        mutate_json(MANIFEST, fn)
    case("Phase 2 beacon budget amendment removed (pickup.target_beacon.arctic_harbor reverted to pickup profile 2 LODs / 3 mats)",
         setup_revert_beacon_budget, [MANIFEST],
         ["amended beacon budget.lods=2 differs from target_capital profile 3",
          "missing documented budget amendment to target_capital profile in manifest budgetAmendments"],
         ["amended beacon budget.materials_max=3 differs from target_capital profile 8"])

    # 9. Overlay presenter binding mutated (debrisPrefab GUID replaced with target GUID)
    def setup_overlay_mutation():
        txt = read(ARCTIC_OVERLAY)
        m = re.search(r"targetPrefab: \{fileID: \d+, guid: ([0-9a-f]{32})", txt)
        txt2 = re.sub(r"(debrisPrefab: \{fileID: \d+, guid: )[0-9a-f]{32}", r"\g<1>" + m.group(1), txt)
        if txt2 == txt:
            raise RuntimeError("debrisPrefab line not found in overlay")
        with open(ARCTIC_OVERLAY, "w", encoding="utf-8") as f:
            f.write(txt2)
    case("Phase 2 overlay presenter debrisPrefab mutated to target prefab GUID", setup_overlay_mutation, [ARCTIC_OVERLAY],
         ["live overlay debrisPrefab reference differs from canonical debris prefab", "overlay prefab missing/hash/guid mismatch"])

    # 10. Stale provenance beacon emission/intensity (old clipped-white values recorded while live material differs)
    def setup_stale_emission_prov():
        def fn(p):
            p["beacon"]["emissionColorLinear"] = [0.96, 2.624, 3.2]
            p["beacon"]["emissionIntensity"] = 3.2
        mutate_json(PROV_VOLCANIC, fn)
    case("Phase 2 stale provenance beacon emission/intensity (Gate 2 finding 3: old 3.2/white values recorded, live material differs)",
         setup_stale_emission_prov, [PROV_VOLCANIC],
         ["provenance beacon emissionColorLinear differs from live material Emit_CyanWhite"])

    # 11. Volcanic beacon material restored to the ACTUAL Gate 2 round-1 white-clipping emission (0.96/2.624/3.2)
    # with matching serialized alpha + matching provenance, so only the tightened cyan-white rule can reject it.
    def setup_round1_white_cyan_material():
        txt = read(VOLCANIC_MAT)
        txt2 = re.sub(r"(-\s*_EmissionColor:\s*\{)r:\s*[-0-9.eE]+,\s*g:\s*[-0-9.eE]+,\s*b:\s*[-0-9.eE]+,\s*a:\s*[-0-9.eE]+\}",
                      r"\g<1>r: 0.96, g: 2.624, b: 3.2, a: 3.2}", txt)
        if txt2 == txt:
            raise RuntimeError("_EmissionColor line not found in " + VOLCANIC_MAT)
        with open(VOLCANIC_MAT, "w", encoding="utf-8") as f:
            f.write(txt2)
        def fn(p):
            b = p["beacon"]
            b["emissionColorLinear"] = [0.96, 2.624, 3.2]
            b["emissionTint"] = [0.3, 0.82, 1.0]
            b["emissionIntensity"] = 3.2
            b["emissionMaxChannel"] = 3.2
        mutate_json(PROV_VOLCANIC, fn)
    case("Phase 2 Volcanic beacon material restored to actual round-1 white-clipping emission (0.96/2.624/3.2) with matching provenance is rejected by tightened cyan-white rule",
         setup_round1_white_cyan_material, [VOLCANIC_MAT, PROV_VOLCANIC],
         ["beacon material Emit_CyanWhite emission (0.960,2.624,3.200) is not cyan-dominant/low-enough to stay cyan-white after tonemapping"])

    # 12. Beacon beam provenance metadata removed / beam too low (Gate 2 round-1 finding 2 regression guard)
    def setup_beam_missing():
        def fn(p):
            p["beacon"]["beam"]["topLocalY"] = 20.0
            p["beacon"]["beam"]["material"] = "None"
        mutate_json(PROV_VOLCANIC, fn)
    case("Phase 2 beacon beam provenance metadata invalid (beam top 20 / wrong material)",
         setup_beam_missing, [PROV_VOLCANIC],
         ["provenance beacon beam metadata missing/mismatched", "beacon beam topLocalY 20.0 is too low to read as a beam"])

    # 13. Intensity-only stale provenance (Gate 2 round-2 finding 2 regression guard): RGB/tint/peak match the
    # live material but emissionIntensity 3.6 differs from the serialized alpha-derived 1.75.
    def setup_stale_intensity_only():
        mutate_json(PROV_VOLCANIC, lambda p: p["beacon"].update(emissionIntensity=3.6))
    case("Phase 2 stale provenance beacon emissionIntensity only (3.6 vs live serialized alpha-derived 1.75)",
         setup_stale_intensity_only, [PROV_VOLCANIC],
         ["provenance beacon emissionIntensity 3.6 differs from live material Emit_CyanWhite serialized alpha-derived intensity 1.750"])

    total = len(results)
    case_count = sum(1 for r in results if r.startswith("=== "))
    passed = sum(1 for r in results if r.startswith("=== ") and "[UNEXPECTED RESULT]" not in r)
    header = [
        "Phase 2 validator negative regression tests (--gate 2)",
        f"Cases: {passed}/{case_count} failed as expected",
        f"All cases behaved as expected: {all_ok}",
        "",
    ]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(header + results))
    print("\n".join(header))
    print("negative test expected all non-zero with expected diagnostics:", all_ok)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
