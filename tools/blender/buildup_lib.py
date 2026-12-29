"""Buildup clips: one skinned mesh whose parts hang on one bone each (run inside Blender)."""
import math
import os

import asset_lib as lib
import bmesh
import bpy
import numpy as np
from buildup_poses import Bone, disc, late, mix, ramp, rise  # noqa: F401 (for the older building scripts)
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HOLLOW = 1.0  # per cent; above this it is worth a look: missing sides were visible from about 1.2 on


def load(path):
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = src.objects
    obj = next(o for o in dst.objects if o.type == "MESH")
    bpy.context.collection.objects.link(obj)
    obj.animation_data_clear()
    obj.matrix_world = Matrix()
    return obj


def finish(mesh, order):
    normals = np.empty(len(mesh.loops) * 3, np.float32)
    mesh.attributes["normal0"].data.foreach_get("vector", normals)
    normals = normals.reshape(-1, 3)
    mesh.normals_split_custom_set((normals / np.linalg.norm(normals, axis=1)[:, None]).tolist())
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    members = {}
    ids = mesh.attributes["bone"].data
    for poly in mesh.polygons:
        members.setdefault(order[ids[poly.index].value], set()).update(poly.vertices)
    for name, verts in members.items():
        obj.vertex_groups.new(name=name).add(list(verts), 1.0, "REPLACE")
    for name in ("normal0", "bone", "part"):
        mesh.attributes.remove(mesh.attributes[name])
    return obj


def rig(objs, table, sprite_frames, seconds, fps=30, hold=4):
    """One bone per entry of table (name: Bone), keyed over the sprite's buildup frames. The last `hold`
    frames show the finished building."""
    end = round(fps * seconds)
    data = bpy.data.armatures.new("rig")
    arm_obj = bpy.data.objects.new("rig", data)
    bpy.context.collection.objects.link(arm_obj)
    lib.activate(arm_obj)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, bone in table.items():
        e = data.edit_bones.new(name)
        # Along +Y without roll: the axes of the bone are those of the world.
        e.head, e.tail = Vector(bone.pivot), Vector(bone.pivot) + Vector((0, 0.3, 0))
    bpy.ops.object.mode_set(mode="POSE")
    scene = bpy.context.scene
    scene.render.fps, scene.frame_start, scene.frame_end = fps, 0, end
    for frame in range(end + 1):
        f = 1 + (sprite_frames - 1) * min(1.0, frame / (end - hold))
        for name, bone in table.items():
            loc, angle, scale = bone.pose(f)
            p = arm_obj.pose.bones[name]
            p.rotation_mode = "QUATERNION"
            p.location, p.scale = loc, scale
            p.rotation_quaternion = Matrix.Rotation(angle, 3, bone.axis).to_quaternion()
            for path in ("location", "rotation_quaternion", "scale"):
                p.keyframe_insert(path, frame=frame)
    bpy.ops.object.mode_set(mode="OBJECT")
    arm_obj.animation_data.action.name = "buildup"
    for obj in objs:
        obj.parent = arm_obj
        obj.modifiers.new("rig", "ARMATURE").object = arm_obj
    return arm_obj


def hollow(body, end, steps=140):
    """The game does not draw backs, so a part that is open towards the player shows what is behind it. Looks from the
    game camera at every third frame and gives, per frame, how many backs it sees in front, as a share (per cent) of the picture
    of the finished building, with the bones they belong to. What is under the ground does not count."""
    scene, out = bpy.context.scene, Vector((0.612372, -0.612372, 0.5))
    right = Vector((0.707107, 0.707107, 0))
    up = out.cross(right)
    groups = {g.index: g.name for g in body.vertex_groups}
    owner = [groups[body.data.vertices[p.vertices[0]].groups[0].group] for p in body.data.polygons]
    points = [body.matrix_world @ v.co for v in body.data.vertices]
    middle = sum(points, Vector()) / len(points)
    radius = max((p - middle).length for p in points)
    rows, full = [], 1
    for frame in [*range(0, end, 3), end]:
        scene.frame_set(frame)
        shown = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        bm = bmesh.new()
        bm.from_mesh(shown.to_mesh())
        bm.transform(shown.matrix_world)
        tree = BVHTree.FromBMesh(bm)
        seen, wrong = 0, {}
        for i in range(steps):
            for j in range(steps):
                start = middle + right * ((2 * i / steps - 1) * radius) + up * ((2 * j / steps - 1) * radius) + out * 60
                hit, normal, face, _ = tree.ray_cast(start, -out)
                if hit is None or hit.z < -0.005:
                    continue
                seen += 1
                if normal.dot(out) < -1e-4:
                    wrong[owner[face]] = wrong.get(owner[face], 0) + 1
        bm.free()
        shown.to_mesh_clear()
        rows.append((frame, sum(wrong.values()), sorted(wrong, key=wrong.get)[::-1][:3]))
        full = max(seen, 1)
    return [(frame, 100 * count / full, bones) for frame, count, bones in rows]


def close(bm, order, bone, part, polygons):
    """Adds faces that only the buildup has, painted with a piece of the largest face of that bone and part."""
    ids, parts = bm.faces.layers.int["bone"], bm.faces.layers.int["part"]
    uv, keep = bm.loops.layers.uv.active, bm.loops.layers.float_vector["normal0"]
    bm.faces.ensure_lookup_table()
    host = max((f for f in bm.faces if order[f[ids]] == bone and f[parts] == part), key=lambda f: f.calc_area())
    a, b, c = (loop[uv].uv.copy() for loop in host.loops[:3])
    middle, texels = (a + b + c) / 3, math.sqrt(abs((b - a).cross(c - a)) / 2 / host.calc_area())
    # Radius of the circle that fits into the host around its middle.
    room = min(abs((q - p).cross(middle - p)) / (q - p).length for p, q in ((a, b), (b, c), (c, a)))
    for points in polygons:
        points = [Vector(p) for p in points]
        centre = sum(points, Vector()) / len(points)
        face = bm.faces.new([bm.verts.new(p) for p in points])
        face.normal_update()
        face[ids], face[parts], face.material_index = host[ids], part, host.material_index
        right = (points[1] - points[0]).normalized()
        up = face.normal.cross(right)
        scale = min(texels, room / max((p - centre).length for p in points))
        for loop, p in zip(face.loops, points):
            loop[uv].uv = middle + Vector(((p - centre).dot(right), (p - centre).dot(up))) * scale
            loop[keep] = face.normal


def make(name, folder, sprite_frames, table, seconds=2.0, closing=()):
    """The whole step for assets in assets/: table is {name set as b.bone while shaping the body: Bone}.
    closing: (bone, number of the part, [polygons]) for sides that the finished building hides, so its own mesh lacks them."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source = load(os.path.join(folder, "unwrapped.blend"))
    mesh, order = source.data, source["bones"].split(",")
    missing = set(order) ^ set(table)
    if missing:
        raise SystemExit(f"buildup() and the bones of the body differ: {sorted(missing)}")
    keep = mesh.attributes.new("normal0", "FLOAT_VECTOR", "CORNER")
    keep.data.foreach_set("vector", np.array([n.vector for n in mesh.corner_normals], np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(mesh)
    group = bm.faces.layers.int["bone"]
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len({f[group] for f in e.link_faces}) > 1])
    for bone, part, polygons in closing:
        close(bm, order, bone, part, polygons)
    out = bpy.data.meshes.new(f"{name}_buildup")
    bm.to_mesh(out)
    bm.free()
    body = finish(out, order)
    body.data.materials.clear()
    for o in list(bpy.data.objects):
        if o is not body:
            bpy.data.objects.remove(o)
    arm = rig([body], {n: table[n] for n in order}, sprite_frames, seconds)
    body.data.materials.append(lib.final_material(body.name, folder, 2.0))
    print("MODEL", body.name, "triangles", len(body.data.polygons), "bones", len(order))
    frame, share, bones = max(hollow(body, bpy.context.scene.frame_end), key=lambda row: row[1])
    print(f"MODEL {body.name} backs seen during the buildup: at most {share:.1f} %, frame {frame} {', '.join(bones)}")
    if share > HOLLOW:
        print(f"MODEL WARNING {body.name}: look at that frame, a part may be open towards the player (limit {HOLLOW} %, see 'buildup' in GUIDE.md)")
    bpy.context.scene.frame_set(0)
    lib.export([arm, body], os.path.join(folder, f"{name}_buildup.glb"), animated=True, images=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "buildup.blend"))


def gather(source, matrix, cuts, piece, order, parts):
    """One model of the clip as a mesh whose faces know their new bone. cuts: (which faces, point, normal); piece(bone, part, middle)
    names the bone of a face or gives None for a face the clip does not need."""
    mesh, bones = source.data, source["bones"].split(",")
    keep = mesh.attributes.new("normal0", "FLOAT_VECTOR", "CORNER")
    keep.data.foreach_set("vector", np.array([n.vector for n in mesh.corner_normals], np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(mesh)
    ids, part = bm.faces.layers.int["bone"], bm.faces.layers.int["part"]
    normal = bm.loops.layers.float_vector["normal0"]
    m = Matrix([list(row) for row in matrix])
    bm.transform(m)
    for f in bm.faces:
        for loop in f.loops:
            loop[normal] = m.to_3x3() @ loop[normal]
    for which, at, direction in cuts:
        faces = [f for f in bm.faces if which(bones[f[ids]], parts[f[part] - 1], f.calc_center_median())]
        geom = {x for f in faces for x in (*f.verts, *f.edges)} | set(faces)
        bmesh.ops.bisect_plane(bm, geom=list(geom), plane_co=at, plane_no=direction)
    gone = []
    for f in bm.faces:
        name = piece(bones[f[ids]], parts[f[part] - 1], f.calc_center_median())
        if name is None:
            gone.append(f)
        else:
            f[ids] = order.setdefault(name, len(order))
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len({f[ids] for f in e.link_faces}) > 1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(mesh)
    bm.free()


def make_clips(name, folder, sources, clips):
    """Clips that take a building apart, put together from several models with their own textures.
    sources: (material, folder of the model, matrix, names of its parts, cuts, piece). clips: {name: (seconds, sprite frames, frames of
    rest at the end, pose)}; pose(sprite frame) gives {bone: 4x4}, see buildup_poses. Bones that are left out stay where they are."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    order, objs = {}, []
    for material, where, matrix, parts, cuts, piece in sources:
        obj = load(os.path.join(where, "unwrapped.blend"))
        gather(obj, matrix, cuts, piece, order, parts)
        obj.data.materials.clear()
        obj.data.materials.append(lib.final_material(material, where, 2.0))
        objs.append(obj)
    lib.activate(objs[0])
    for o in objs:
        o.select_set(True)
    bpy.ops.object.join()
    mesh = objs[0].data
    mesh.name = f"{name}_buildup"
    body = finish(mesh, list(order))
    for o in list(bpy.data.objects):
        if o is not body:
            bpy.data.objects.remove(o)
    data = bpy.data.armatures.new("rig")
    arm = bpy.data.objects.new("rig", data)
    bpy.context.collection.objects.link(arm)
    lib.activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone in order:
        e = data.edit_bones.new(bone)
        e.head, e.tail = (0, 0, 0), (0, 0.3, 0)  # along +Y without roll: the axes of the bone are those of the world
    bpy.ops.object.mode_set(mode="POSE")
    scene = bpy.context.scene
    scene.render.fps = 30
    arm.animation_data_create()
    for clip, (seconds, last, hold, pose) in clips.items():
        action = bpy.data.actions.new(clip)
        arm.animation_data.action = action
        end = round(30 * seconds)
        unknown = set()
        for frame in range(end + 1):
            now = pose(1 + (last - 1) * min(1.0, frame / (end - hold)))
            unknown |= set(now) - set(order)
            for bone in order:
                p = arm.pose.bones[bone]
                p.rotation_mode = "QUATERNION"
                loc, rot, scale = Matrix([list(row) for row in now[bone]]).decompose() if bone in now else (Vector(), Matrix().to_quaternion(), Vector((1, 1, 1)))
                if frame and rot.dot(p.rotation_quaternion) < 0:
                    rot.negate()
                p.location, p.rotation_quaternion, p.scale = loc, rot, scale
                for path in ("location", "rotation_quaternion", "scale"):
                    p.keyframe_insert(path, frame=frame)
        if unknown:
            raise SystemExit(f"{clip}: no such bones {sorted(unknown)}; there are {sorted(order)}")
        slot = arm.animation_data.action_slot
        arm.animation_data.action = None
        track = arm.animation_data.nla_tracks.new()
        track.name = clip
        strip = track.strips.new(clip, 0, action)
        strip.action_slot = slot
    bpy.ops.object.mode_set(mode="OBJECT")
    body.parent = arm
    body.modifiers.new("rig", "ARMATURE").object = arm
    print("MODEL", body.name, "triangles", len(body.data.polygons), "bones", len(order), "clips", ", ".join(clips))
    lib.export([arm, body], os.path.join(folder, f"{name}_buildup.glb"), animated=True, images=False, mode="NLA_TRACKS")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "buildup.blend"))
