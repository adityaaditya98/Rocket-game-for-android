"""Builds Phase 4 Bonus Cash Core variants (Arctic / Volcanic / Megapolis) via Blender 4.5 LTS headless.

Run: blender --background --python Tools/RealHardware/blender/build_phase4_cash_cores.py [-- arctic|volcanic|megapolis|all]
Outputs:
  Assets/Game/Content/Hardware/<Stage>/Models/Props/CashCore.fbx
  D:/RocketHardware/source/<Stage>/CashCore.blend
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from phase4_cash_core_lib import STAGES, build_stage  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = list(STAGES.keys()) if (not args or "all" in args) else args
    for name in names:
        build_stage(name)
