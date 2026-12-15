"""Shared Blender helpers for the Rocket Arcade Real Hardware pipeline (Blender 4.5 LTS)."""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler

TAU = math.pi * 2


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, color, metallic=0.0, roughness=0.5, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = (color[0], color[1], color[2], 1.0)
    return mat


def activate(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def recalc_normals(obj):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def smooth(obj, on=True):
    for p in obj.data.polygons:
        p.use_smooth = on


def apply_bevel(obj, width, segments=1, angle=0.60):
    if width <= 0:
        return obj
    activate(obj)
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = angle
    mod.harden_normals = True
    mod.use_clamp_overlap = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj


def apply_weighted_normals(obj):
    activate(obj)
    mod = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    mod.keep_sharp = True
    mod.weight = 50
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except RuntimeError:
        pass
    return obj


def mesh_object(name, verts, faces, mat, do_smooth=False, fix_normals=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        mesh.materials.append(mat)
    if fix_normals:
        recalc_normals(obj)
    if do_smooth:
        smooth(obj, True)
    return obj


def box(name, center, size, mat, bevel=0.0, rot=(0, 0, 0), segments=1):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    activate(obj)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0:
        apply_bevel(obj, bevel, segments)
    if rot != (0, 0, 0):
        obj.rotation_euler = Euler(rot, 'XYZ')
    return obj


def loft_y(name, rings, mat, sides=14, do_smooth=True, phase=0.0, caps=True):
    """rings: (y, cx, cz, rx, rz)."""
    verts = []
    for (y, cx, cz, rx, rz) in rings:
        for i in range(sides):
            a = TAU * i / sides + phase
            verts.append((cx + math.cos(a) * rx, y, cz + math.sin(a) * rz))
    faces = []
    n = len(rings)
    for r in range(n - 1):
        for i in range(sides):
            a = r * sides + i
            b = r * sides + (i + 1) % sides
            c = (r + 1) * sides + (i + 1) % sides
            d = (r + 1) * sides + i
            faces.append((a, b, c, d))
    if caps:
        faces.append(tuple(reversed(range(sides))))
        faces.append(tuple((n - 1) * sides + i for i in range(sides)))
    return mesh_object(name, verts, faces, mat, do_smooth)


def loft_rock(name, rings, mat, sides=14, seed=1, noise=0.16, do_smooth=True):
    """rings: (z, cx, cy, rx, ry). Radial organic perturbation for stratified rocks."""
    rnd = random.Random(seed)
    verts = []
    strata = []
    for r, (z, cx, cy, rx, ry) in enumerate(rings):
        mult = 1.0 + rnd.uniform(-noise, noise)
        strata.append(mult)
        for i in range(sides):
            a = TAU * i / sides
            k = mult * (1.0 + rnd.uniform(-noise, noise) * 0.65)
            # strata ledges: flatten alternate rings slightly
            rad = k
            verts.append((cx + math.cos(a) * rx * rad, cy + math.sin(a) * ry * rad, z + rnd.uniform(-noise, noise) * 0.35))
    faces = []
    n = len(rings)
    for r in range(n - 1):
        for i in range(sides):
            a = r * sides + i
            b = r * sides + (i + 1) % sides
            c = (r + 1) * sides + (i + 1) % sides
            d = (r + 1) * sides + i
            faces.append((a, b, c, d))
    faces.append(tuple(reversed(range(sides))))
    faces.append(tuple((n - 1) * sides + i for i in range(sides)))
    return mesh_object(name, verts, faces, mat, do_smooth)


def cylinder(name, center, radius, depth, mat, axis='Z', verts=16, bevel=0.0, rot=None, do_smooth=True, radius2=None):
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=radius2, depth=depth, location=center)
    obj = bpy.context.object
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0:
        apply_bevel(obj, bevel, 1)
    if rot is not None:
        obj.rotation_euler = Euler(rot, 'XYZ')
    elif axis == 'Y':
        obj.rotation_euler = Euler((math.pi / 2, 0, 0), 'XYZ')
    elif axis == 'X':
        obj.rotation_euler = Euler((0, math.pi / 2, 0), 'XYZ')
    if do_smooth:
        smooth(obj, True)
    return obj


def rod_between(name, p1, p2, radius, mat, verts=10, radius2=None):
    p1 = Vector(p1); p2 = Vector(p2)
    d = p2 - p1
    length = d.length
    if length < 1e-5:
        return None
    mid = (p1 + p2) / 2
    if radius2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=length, location=mid)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=radius, radius2=radius2, depth=length, location=mid)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = 'QUATERNION'
    obj.rotation_quaternion = d.to_track_quat('Z', 'Y')
    if mat is not None:
        obj.data.materials.append(mat)
    smooth(obj, True)
    return obj


def extrude_xy(name, pts, thickness, z_center, mat, bevel=0.0):
    """pts: list of (x, y) in CCW order; extrudes along Z."""
    n = len(pts)
    verts = [(x, y, z_center + thickness / 2) for (x, y) in pts] + [(x, y, z_center - thickness / 2) for (x, y) in pts]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        a = i; b = (i + 1) % n; c = n + (i + 1) % n; d = n + i
        faces.append((a, d, c, b))
    obj = mesh_object(name, verts, faces, mat, do_smooth=False)
    if bevel > 0:
        apply_bevel(obj, bevel, 1)
    return obj


def extrude_yz(name, pts_yz, thickness_x, x_center, mat, bevel=0.0):
    n = len(pts_yz)
    verts = [(x_center + thickness_x / 2, y, z) for (y, z) in pts_yz] + [(x_center - thickness_x / 2, y, z) for (y, z) in pts_yz]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        a = i; b = (i + 1) % n; c = n + (i + 1) % n; d = n + i
        faces.append((a, d, c, b))
    obj = mesh_object(name, verts, faces, mat, do_smooth=False)
    if bevel > 0:
        apply_bevel(obj, bevel, 1)
    return obj


def extrude_xz(name, pts_xz, thickness_y, y_center, mat, bevel=0.0):
    n = len(pts_xz)
    verts = [(x, y_center + thickness_y / 2, z) for (x, z) in pts_xz] + [(x, y_center - thickness_y / 2, z) for (x, z) in pts_xz]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        a = i; b = (i + 1) % n; c = n + (i + 1) % n; d = n + i
        faces.append((a, d, c, b))
    obj = mesh_object(name, verts, faces, mat, do_smooth=False)
    if bevel > 0:
        apply_bevel(obj, bevel, 1)
    return obj


def ico(name, center, scale, mat, seed=1, subdiv=2, jitter=0.18, do_smooth=True):
    rnd = random.Random(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1.0, location=center)
    obj = bpy.context.object
    obj.name = name
    for v in obj.data.vertices:
        k = 1.0 + rnd.uniform(-jitter, jitter)
        v.co = Vector((v.co.x * scale[0] * k, v.co.y * scale[1] * k, v.co.z * scale[2] * k))
    obj.data.materials.append(mat)
    if do_smooth:
        smooth(obj, True)
    recalc_normals(obj)
    return obj


def join(objs, name):
    objs = [o for o in objs if o is not None]
    if not objs:
        return None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    obj.name = name
    activate(obj)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # World-metre box projection so tiling PBR sets (rock, painted alloy, timber, steel) map at real scale.
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.uv.cube_project(cube_size=1.0, correct_aspect=True, clip_to_bounds=False, scale_to_bounds=False)
    except Exception as exc:
        print("UV projection warning:", exc)
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj


def export_fbx(objs, path, blend_path=None):
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if blend_path:
        os.makedirs(os.path.dirname(blend_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=path,
        use_selection=True,
        object_types={'MESH', 'EMPTY'},
        apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z',
        axis_up='Y',
        bake_anim=False,
        use_mesh_modifiers=True,
        mesh_smooth_type='FACE',
        path_mode='AUTO',
        embed_textures=False,
    )
