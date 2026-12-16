"""Builds Phase 3 Megapolis Atoll authored world models (23 FBX + .blend sources) via Blender 4.5 LTS headless."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from phase3_world_lib import run_stage

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = None
    if "--only" in args:
        only = set(args[args.index("--only") + 1].split(","))
    run_stage("megapolis", only)
