"""Runs negative regression cases against Tools/RealHardware/validate_hardware.py (Phase 0.5 + Phase 1)
and records the results in docs/real-hardware/phase1/validator-negative-test.txt.

Every mutation is applied to a backed-up project file and restored in a finally block; temporary validator
reports go to a temp path (--report) so the clean validation reports are not overwritten.
Run: python Tools/RealHardware/run_validator_negative_tests.py
"""
import copy
import json
import os
import shutil
import subprocess
import sys

ROOT = r"D:\Android development\rocket-game-for-android"
DOCS = os.path.join(ROOT, "docs", "real-hardware")
P1 = os.path.join(DOCS, "phase1")
MANIFEST = os.path.join(DOCS, "manifest.draft.json")
TMP_REPORT = os.path.join(P1, "_negative-report.tmp")
OUT = os.path.join(P1, "validator-negative-test.txt")

DESERT_CONTENT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Desert")
ARCTIC_CONTENT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Arctic")
VOLCANIC_CONTENT = os.path.join(ROOT, "Assets", "Game", "Content", "Hardware", "Volcanic")
CONFIG_ARCTIC = os.path.join(ROOT, "Assets", "Game", "Levels", "Stage02_ArcticHarbor", "Stage02_ArcticHarbor_Config.asset")
CATALOG = os.path.join(ROOT, "Assets", "Game", "GeneratedCore", "StageCatalog.asset")


def read(path):
    return open(path, encoding="utf-8").read()


def backup(path):
    return open(path, "rb").read()


def restore(path, data):
    with open(path, "wb") as f:
        f.write(data)


def run_validator(gate, report=TMP_REPORT):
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
    import re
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

    def case(title, gate, setup, restore_paths, expected_any, expected_all=None):
        nonlocal all_ok
        backups = {p: backup(p) for p in restore_paths}
        try:
            setup()
            code, out = run_validator(gate)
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

    # ---------------- preserved Phase 0.5 negative cases (5) ----------------
    case("Phase 0.5 budget violation (launcher.t0 materials_max lowered to 8 < actual 9)", "0.5",
         lambda: mutate_json(MANIFEST, lambda d: entry(d, "launcher.desert_outpost.t0")["budget"].update(materials_max=8)),
         [MANIFEST],
         ["DesertLauncher_Tier0: 9 material slots exceeds launcher.desert_outpost.t0 budget 8"])

    def setup_pending_scope():
        def fn(d):
            e = entry(d, "fx.exhaust.desert_outpost")
            old = e["status"]
            e["status"] = "pending_phase0.5"
        mutate_json(MANIFEST, fn)

    case("Phase 0.5 status pending not reflected in summary / missing implementation", "0.5",
         setup_pending_scope, [MANIFEST],
         ["phase0_5_scope implemented counts do not match actual manifest entries",
          "Gate 0.5 final mode: 1 required Phase 0.5 entries are still pending"])

    case("Phase 0.5 LOD2 triangle budget violation (rocket.t0 lod2 1000 < 1384)", "0.5",
         lambda: mutate_json(MANIFEST, lambda d: entry(d, "rocket.desert_outpost.dune_runner.t0")["budget"].update(lod2_tris=1000)),
         [MANIFEST],
         ["DuneRunner_Tier0: LOD2 has 1384 tris > budget 1000 (rocket.desert_outpost.dune_runner.t0)"])

    cash_prefab = os.path.join(DESERT_CONTENT, "Prefabs", "World", "CashCore.prefab")
    case("Phase 0.5 duplicate material slots (CashCore prefab gains 3 duplicate serialized slots -> 6 > budget 3)", "0.5",
         lambda: duplicate_material_slots(cash_prefab, 3), [cash_prefab],
         ["CashCore: 6 material slots exceeds pickup.cash_core.desert_outpost budget 3"])

    def setup_thumbnail_strip():
        txt = read(CATALOG)
        prov = json.load(open(os.path.join(DOCS, "phase0.5", "provenance-desert.json"), encoding="utf-8"))
        guid = prov["uiArt"]["map_thumbnail_desert_outpost"]["guid"]
        with open(CATALOG, "w", encoding="utf-8") as f:
            f.write(txt.replace(guid, "0" * 32))

    case("Phase 0.5 thumbnail sprite reference removed from StageCatalog (live check must not trust cached flag)", "0.5",
         setup_thumbnail_strip, [CATALOG],
         ["StageCatalog asset does not reference the current Desert thumbnail sprite GUID (live check)",
          "StageCatalog asset changed since provenance generation (stale thumbnail validation)"])

    # ---------------- new Phase 1 negative cases (6) ----------------
    def setup_config_ref():
        txt = read(CONFIG_ARCTIC)
        prov = json.load(open(os.path.join(P1, "provenance-arctic.json"), encoding="utf-8"))
        guid = prov["stageWiring"]["rocketPrefabGuids"][0]
        with open(CONFIG_ARCTIC, "w", encoding="utf-8") as f:
            f.write(txt.replace(guid, "0" * 32))

    case("Phase 1 missing Stage02 rocket prefab reference in config asset", "1",
         setup_config_ref, [CONFIG_ARCTIC],
         ["[arctic] Stage config is missing a rocket hardware prefab reference",
          "[arctic] Stage config changed since provenance generation (stale wiring)"])

    case("Phase 1 LOD1 triangle budget violation (FrostPike t0 lod1_tris lowered to 4500 < actual 4510)", "1",
         lambda: mutate_json(MANIFEST, lambda d: entry(d, "rocket.arctic_harbor.frost_pike.t0")["budget"].update(lod1_tris=4500)),
         [MANIFEST],
         ["FrostPike_Tier0: LOD1 has 4510 tris > budget 4500 (rocket.arctic_harbor.frost_pike.t0)"])

    case("Phase 1 wrong LOD count (Volcanic launcher t0 budget lods lowered to 2, prefab has 3 LODs)", "1",
         lambda: mutate_json(MANIFEST, lambda d: entry(d, "launcher.volcanic_canyon.t0")["budget"].update(lods=2)),
         [MANIFEST],
         ["VolcanicLauncher_Tier0: LOD count 3 exceeds/violates budget lods=2 (launcher.volcanic_canyon.t0)"])

    frost_prefab = os.path.join(ARCTIC_CONTENT, "Prefabs", "Vehicles", "FrostPike_Tier0.prefab")
    case("Phase 1 duplicate material slots (FrostPike_Tier0 prefab gains 3 duplicate serialized slots -> 10 > budget 8)", "1",
         lambda: duplicate_material_slots(frost_prefab, 3), [frost_prefab],
         ["FrostPike_Tier0: 10 material slots exceeds rocket.arctic_harbor.frost_pike.t0 budget 8"])

    frost_fbx = os.path.join(ARCTIC_CONTENT, "Models", "Vehicles", "FrostPike_Tier0.fbx")
    case("Phase 1 missing/stale FBX hash (FrostPike_Tier0.fbx modified by one appended byte)", "1",
         lambda: restore(frost_fbx, backup(frost_fbx) + b"\0"), [frost_fbx],
         ["[arctic] FBX hash mismatch/missing: Assets/Game/Content/Hardware/Arctic/Models/Vehicles/FrostPike_Tier0.fbx"])

    def setup_phase1_pending():
        def fn(d):
            entry(d, "fx.exhaust.megapolis_atoll")["status"] = "pending_phase1"
        mutate_json(MANIFEST, fn)

    case("Phase 1 pending status not reflected in phase1_scope summary", "1",
         setup_phase1_pending, [MANIFEST],
         ["phase1_scope implemented counts do not match actual manifest entries",
          "phase1_scope.pending differs from actual unimplemented Phase 1 entries",
          "Gate 1 final mode: 1 required Phase 1 entries are still pending"])

    # ---------------- Gate 1 completeness regressions (3) ----------------
    def setup_desert_pending_gate1():
        def fn(d):
            e = entry(d, "fx.exhaust.desert_outpost")
            e["status"] = "pending_phase0.5"
            scope = d["phase0_5_scope"]
            scope["implemented_artifacts"] = 11
            scope["implemented_total"] = 29
            scope["pending"] = ["fx.exhaust.desert_outpost"]
            ss = d["scopeSummary"]
            ss["phase0_5_implemented"] = 29
            ss["implemented_total"] = 56
            ss["legacy_remaining"] = 38
        mutate_json(MANIFEST, fn)

    case("Gate 1 requires all 30 Desert entries: Desert 29/30 with reconciled counters must still fail", "1",
         setup_desert_pending_gate1, [MANIFEST],
         ["Gate 1 final mode: 1 required Phase 0.5 entries are still pending"])

    def setup_missing_fx_megapolis():
        def fn(d):
            e = entry(d, "fx.exhaust.megapolis_atoll")
            e["status"] = "implemented_phase1"
            e.pop("artifacts", None)
            d["phase1_scope"]["implemented_artifacts"] = 2
        mutate_json(MANIFEST, fn)

    case("Phase 1 missing FX artifacts (Megapolis exhaust artifacts removed, artifact scope reconciled to 2)", "1",
         setup_missing_fx_megapolis, [MANIFEST],
         ["fx.exhaust.megapolis_atoll: artifacts [] do not match required Phase 1 exhaust set ['MegapolisIonExhaust.png']"])

    def setup_missing_arctic_vapor():
        def fn(d):
            e = entry(d, "fx.exhaust.arctic_harbor")
            e["artifacts"] = [a for a in e["artifacts"] if not a["path"].endswith("ArcticLaunchVapor.png")]
            d["phase1_scope"]["implemented_artifacts"] = 2
        mutate_json(MANIFEST, fn)

    case("Phase 1 incomplete FX artifact set (ArcticLaunchVapor removed from arctic exhaust artifacts, scope reconciled to 2)", "1",
         setup_missing_arctic_vapor, [MANIFEST],
         ["fx.exhaust.arctic_harbor: artifacts ['ArcticExhaust.png'] do not match required Phase 1 exhaust set ['ArcticExhaust.png', 'ArcticLaunchVapor.png']"])

    # ---------------- Canonical membership / substitution regressions (5) ----------------
    def setup_desert_removed():
        def fn(d):
            d["assets"] = [a for a in d["assets"] if a["id"] != "fx.exhaust.desert_outpost"]
            d["assetCount"] = 93
            s05 = d["phase0_5_scope"]
            s05["required"] = 29
            s05["implemented_artifacts"] = 11
            s05["implemented_total"] = 29
            s05["pending"] = []
            ss = d["scopeSummary"]
            ss["total"] = 93
            ss["phase0_5_implemented"] = 29
            ss["implemented_total"] = 56
            ss["legacy_remaining"] = 37
        mutate_json(MANIFEST, fn)

    case("Canonical membership: Desert entry removed with all scope counters reconciled (29/93) still fails", "1",
         setup_desert_removed, [MANIFEST],
         ["Missing required Phase 0.5 manifest entry: fx.exhaust.desert_outpost"])

    def setup_desert_reassigned():
        def fn(d):
            e = entry(d, "fx.exhaust.desert_outpost")
            e["phase"] = "4"
            e["status"] = "legacy_placeholder"
            e.pop("artifacts", None)
            s05 = d["phase0_5_scope"]
            s05["required"] = 29
            s05["implemented_artifacts"] = 11
            s05["implemented_total"] = 29
            s05["pending"] = []
            ss = d["scopeSummary"]
            ss["phase0_5_implemented"] = 29
            ss["implemented_total"] = 56
            ss["legacy_remaining"] = 38
        mutate_json(MANIFEST, fn)

    case("Canonical membership: Desert exhaust reassigned to phase 4 legacy_placeholder with reconciled counters still fails", "1",
         setup_desert_reassigned, [MANIFEST],
         ["Phase 0.5 entry fx.exhaust.desert_outpost has phase '4' (must remain string"])

    def setup_desert_duplicate_entry():
        def fn(d):
            dup = copy.deepcopy(entry(d, "fx.exhaust.desert_outpost"))
            d["assets"].append(dup)
            d["assetCount"] = 95
            s05 = d["phase0_5_scope"]
            s05["required"] = 31
            s05["implemented_artifacts"] = 13
            s05["implemented_total"] = 31
            s05["pending"] = []
            ss = d["scopeSummary"]
            ss["total"] = 95
            ss["phase0_5_implemented"] = 31
            ss["implemented_total"] = 58
            ss["legacy_remaining"] = 37
        mutate_json(MANIFEST, fn)

    case("Canonical membership: duplicate Desert entry appended with reconciled counters still fails", "1",
         setup_desert_duplicate_entry, [MANIFEST],
         ["Duplicate manifest asset id: fx.exhaust.desert_outpost (x2)"])

    def setup_p1_fx_substituted():
        def fn(d):
            fx = entry(d, "fx.exhaust.megapolis_atoll")
            t0 = entry(d, "launcher.megapolis_atoll.t0")
            fx["id"] = "launcher.megapolis_atoll.extra"
            fx["category"] = "hero_launcher"
            fx["hardwareBindings"] = copy.deepcopy(t0["hardwareBindings"])
            fx["budget"] = copy.deepcopy(t0["budget"])
            fx.pop("artifacts", None)
            scope = d["phase1_scope"]
            scope["implemented_hardware"] = 25
            scope["implemented_artifacts"] = 2
            scope["implemented_total"] = 27
            scope["pending"] = []
        mutate_json(MANIFEST, fn)

    case("Canonical Phase 1 structure: Megapolis exhaust replaced by an extra launcher binding (counts reconciled 25/2, 9 per stage) still fails", "1",
         setup_p1_fx_substituted, [MANIFEST],
         ["Missing required Phase 1 manifest entry: fx.exhaust.megapolis_atoll",
          "Unexpected/substituted Phase 1 manifest entry: launcher.megapolis_atoll.extra"])

    def setup_p1_tier_swap():
        def fn(d):
            t0 = entry(d, "rocket.volcanic_canyon.cinder_hauler.t0")
            t1 = entry(d, "rocket.volcanic_canyon.cinder_hauler.t1")
            t0["hardwareBindings"], t1["hardwareBindings"] = copy.deepcopy(t1["hardwareBindings"]), copy.deepcopy(t0["hardwareBindings"])
        mutate_json(MANIFEST, fn)

    case("Canonical Phase 1 tiers: swapping Cinder Hauler t0/t1 prefab bindings (all prefabs bound, counts unchanged) still fails", "1",
         setup_p1_tier_swap, [MANIFEST],
         ["rocket.volcanic_canyon.cinder_hauler.t0: bound prefab Assets/Game/Content/Hardware/Volcanic/Prefabs/Vehicles/CinderHauler_Tier1.prefab does not match canonical tier prefab Assets/Game/Content/Hardware/Volcanic/Prefabs/Vehicles/CinderHauler_Tier0.prefab",
          "rocket.volcanic_canyon.cinder_hauler.t1: bound prefab Assets/Game/Content/Hardware/Volcanic/Prefabs/Vehicles/CinderHauler_Tier0.prefab does not match canonical tier prefab Assets/Game/Content/Hardware/Volcanic/Prefabs/Vehicles/CinderHauler_Tier1.prefab"])

    # ---------------- Phase-type consistency bypass regressions (2 gates) ----------------
    def setup_desert_numeric_phase():
        def fn(d):
            e = entry(d, "fx.exhaust.desert_outpost")
            e["phase"] = 0.5  # numeric float instead of canonical string "0.5"
            e["status"] = "legacy_placeholder"
            e.pop("artifacts", None)
            s05 = d["phase0_5_scope"]
            s05["required"] = 29
            s05["implemented_artifacts"] = 11
            s05["implemented_total"] = 29
            s05["pending"] = []
            ss = d["scopeSummary"]
            ss["phase0_5_implemented"] = 29
            ss["implemented_total"] = 56
            ss["legacy_remaining"] = 38
        mutate_json(MANIFEST, fn)

    case("Phase-type bypass: Desert exhaust phase changed to numeric 0.5 (legacy_placeholder, counters reconciled) must fail --gate 0.5", "0.5",
         setup_desert_numeric_phase, [MANIFEST],
         ["Phase 0.5 entry fx.exhaust.desert_outpost has phase 0.5 (must remain string"],
         expected_all=["Phase 0.5 entry fx.exhaust.desert_outpost has phase 0.5 (must remain string",
                       "Gate 0.5 final mode: 1 required Phase 0.5 entries are still pending"])

    case("Phase-type bypass: Desert exhaust phase changed to numeric 0.5 (legacy_placeholder, counters reconciled) must fail --gate 1", "1",
         setup_desert_numeric_phase, [MANIFEST],
         ["Phase 0.5 entry fx.exhaust.desert_outpost has phase 0.5 (must remain string"],
         expected_all=["Phase 0.5 entry fx.exhaust.desert_outpost has phase 0.5 (must remain string",
                       "Gate 1 final mode: 1 required Phase 0.5 entries are still pending"])

    results.append("negative test expected all non-zero with expected diagnostics: " + str(all_ok))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(results) + "\n")
    print("\n".join(results))
    if not all_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
