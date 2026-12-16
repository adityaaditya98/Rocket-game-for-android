"""Hashes generated hardware/level/UI artifacts for Phase 5 repeat-generation stability checks.

Usage:
  python Tools/RealHardware/phase5_inventory.py snapshot <out.json>
  python Tools/RealHardware/phase5_inventory.py compare <before.json> <after.json> <out.txt>
"""
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GLOBS = [
    "Assets/Game/Content/Hardware/**/*.prefab",
    "Assets/Game/Content/Hardware/**/*.mat",
    "Assets/Game/Content/Hardware/**/*.fbx",
    "Assets/Game/Content/Hardware/**/*.wav",
    "Assets/Game/Levels/**/*.asset",
    "Assets/Game/Levels/**/*.unity",
    "Assets/Game/Levels/**/Prefabs/*.prefab",
    "Assets/Game/GeneratedCore/Thumbnails/*.png",
    "Assets/Game/GeneratedCore/StageCatalog.asset",
    "Assets/Game/GeneratedCore/UI/*.png",
    "Assets/Game/Resources/UI/*.png",
    "Assets/AddressableAssetsData/AssetGroups/*.asset",
    "Assets/AddressableAssetsData/AddressableAssetSettings.asset",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot():
    files = {}
    for pattern in GLOBS:
        for path in glob.glob(os.path.join(ROOT, pattern), recursive=True):
            if not os.path.isfile(path):
                continue
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            files[rel] = {"bytes": os.path.getsize(path), "sha256": sha256(path)}
    return {"files": files, "count": len(files),
            "totalBytes": sum(v["bytes"] for v in files.values())}


def main():
    cmd = sys.argv[1]
    if cmd == "snapshot":
        data = snapshot()
        json.dump(data, open(sys.argv[2], "w", encoding="utf-8"), indent=2, sort_keys=True)
        print("snapshot files=%d totalBytes=%d -> %s" % (data["count"], data["totalBytes"], sys.argv[2]))
    elif cmd == "compare":
        a = json.load(open(sys.argv[2], encoding="utf-8"))["files"]
        b = json.load(open(sys.argv[3], encoding="utf-8"))["files"]
        changed = sorted(k for k in a if k in b and a[k]["sha256"] != b[k]["sha256"])
        added = sorted(k for k in b if k not in a)
        removed = sorted(k for k in a if k not in b)
        lines = ["PHASE 5 GENERATED-ARTIFACT INVENTORY COMPARISON",
                 "before files=%d after files=%d" % (len(a), len(b)),
                 "unchanged=%d changed=%d added=%d removed=%d" % (len(a) - len(changed) - len(removed), len(changed), len(added), len(removed))]
        groups = {}
        for k in changed + added + removed:
            parts = k.split("/")
            key = "/".join(parts[:5]) if parts[0] == "Assets" else "/".join(parts[:2])
            groups.setdefault(key, 0)
            groups[key] += 1
        lines.append("change groups: " + ", ".join("%s=%d" % kv for kv in sorted(groups.items())))
        if changed:
            lines.append("changed files:")
            lines.extend("  " + k for k in changed)
        if added:
            lines.append("added files:")
            lines.extend("  " + k for k in added)
        if removed:
            lines.append("removed files:")
            lines.extend("  " + k for k in removed)
        text = "\n".join(lines) + "\n"
        open(sys.argv[4], "w", encoding="utf-8").write(text)
        print("\n".join(lines[:6]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
