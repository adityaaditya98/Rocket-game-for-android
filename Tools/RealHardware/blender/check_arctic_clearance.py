"""Assembled clearance check for Arctic Harbor vehicles (Frost Pike T0-T3 on Arctic crawler launcher T0-T3 at the parked
82-degree launch pose, launcher root at LaunchPosition - 0.35 Y). Uses Blender BVH overlap on the authored .blend sources.
Expected: 0 intersecting face pairs for all 16 launcher x rocket combinations.
Run: blender --background --python Tools/RealHardware/blender/check_arctic_clearance.py
"""
import bpy, math, sys
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SRC = r"D:\RocketHardware\source\Arctic"
TILT = math.radians(8.0)
# rocket Blender local (x,y,z) -> launcher Blender coords when rocket root is at (0,0,0.35) tilted 8 deg toward -Y
def r2l(x, y, z):
    return Vector((x, 0.99027 * z + 0.13917 * y, 0.35 + 0.13917 * z - 0.99027 * y))

def load_mesh_objs(blend):
    bpy.ops.wm.open_mainfile(filepath=blend)
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    return objs

def bvh_from(obj, xform=None):
    verts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    if xform:
        verts = [r2l(v.x, v.y, v.z) for v in verts]
    polys = [tuple(p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0), verts, polys

rockets = {}
for t in range(4):
    name = f"FrostPike_Tier{t}"
    objs = load_mesh_objs(f"{SRC}\\{name}.blend")
    r_bvh, r_verts, r_polys = bvh_from(objs[0], xform=True)
    rockets[t] = (name, r_bvh, r_verts, r_polys)

for lt in range(4):
    lname = f"ArcticLauncher_Tier{lt}"
    lobjs = load_mesh_objs(f"{SRC}\\{lname}.blend")
    l_bvh, l_verts, l_polys = bvh_from(lobjs[0])
    for rt in range(4):
        rname, r_bvh, r_verts, r_polys = rockets[rt]
        pairs = l_bvh.overlap(r_bvh)
        # cluster locations
        locs = []
        for (li, ri) in pairs[:2000]:
            lp = [l_verts[i] for i in l_polys[li]]
            c = sum(lp, Vector((0,0,0))) / len(lp)
            locs.append(c)
        if not locs:
            print(f"CLEAR {lname} vs {rname}: 0 intersecting face pairs")
            continue
        xs = [c.x for c in locs]; ys = [c.y for c in locs]; zs = [c.z for c in locs]
        print(f"OVERLAP {lname} vs {rname}: {len(pairs)} face pairs; region x[{min(xs):.2f},{max(xs):.2f}] y[{min(ys):.2f},{max(ys):.2f}] z[{min(zs):.2f},{max(zs):.2f}]")
