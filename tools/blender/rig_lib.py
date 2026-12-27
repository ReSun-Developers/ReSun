"""Skeletons and clips for units (run inside Blender)."""
import math

import asset_lib as lib
import bpy
from mathutils import Euler, Vector

FPS = 30


def rig(obj, order, joints, clips):
    """Hangs each part of the unit on one bone and makes one NLA track per clip.

    order: bone names by the number in the mesh's "bone" layer. joints: {name: (parent or None, pivot)}.
    clips: {clip: (seconds, pose)}; pose(t) with t from 0 to 1 gives {bone: (offset, degrees around the
    fixed X, Y and Z axes[, scale])}. Bones that are left out stay at rest."""
    data = bpy.data.armatures.new("rig")
    arm = bpy.data.objects.new("rig", data)
    bpy.context.collection.objects.link(arm)
    lib.activate(arm)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (parent, pivot) in joints.items():
        e = data.edit_bones.new(name)
        # Along +Y without roll: the axes of the bone are those of the model.
        e.head, e.tail = Vector(pivot), Vector(pivot) + Vector((0, 0.1, 0))
        if parent:
            e.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="POSE")
    ids = obj.data.attributes["bone"].data
    members = {}
    for poly in obj.data.polygons:
        members.setdefault(order[ids[poly.index].value], set()).update(poly.vertices)
    for name, verts in members.items():
        obj.vertex_groups.new(name=name).add(list(verts), 1.0, "REPLACE")
    obj.data.attributes.remove(obj.data.attributes["bone"])
    scene = bpy.context.scene
    scene.render.fps = FPS
    arm.animation_data_create()
    for clip, (seconds, pose) in clips.items():
        action = bpy.data.actions.new(clip)
        arm.animation_data.action = action
        end = max(1, round(seconds * FPS))
        for frame in range(end + 1):
            now = pose(frame / end)
            for name in joints:
                loc, rot, *scale = now.get(name, ((0, 0, 0), (0, 0, 0)))
                p = arm.pose.bones[name]
                p.rotation_mode = "QUATERNION"
                p.location, p.scale = loc, scale[0] if scale else (1, 1, 1)
                turned = Euler([math.radians(a) for a in rot], "XYZ").to_quaternion()
                if frame and turned.dot(p.rotation_quaternion) < 0:
                    turned.negate()
                p.rotation_quaternion = turned
                for path in ("location", "rotation_quaternion", "scale"):
                    p.keyframe_insert(path, frame=frame)
        slot = arm.animation_data.action_slot
        arm.animation_data.action = None
        track = arm.animation_data.nla_tracks.new()
        track.name = clip
        strip = track.strips.new(clip, 0, action)
        strip.action_slot = slot
    for p in arm.pose.bones:
        p.location, p.rotation_quaternion, p.scale = (0, 0, 0), (1, 0, 0, 0), (1, 1, 1)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.parent = arm
    obj.modifiers.new("rig", "ARMATURE").object = arm
    return arm


def leg(forward, lift, upper, lower, drop=0.0):
    """Angles for a two-part leg that is straight at rest. The ankle goes `forward` and `lift` from its place
    while the hip sits `drop` lower. Returns the turn of thigh, shin and foot around X; the foot stays level."""
    y, z = forward, upper + lower - lift - drop
    d = min(math.hypot(y, z), upper + lower - 1e-5)
    hip = math.acos((upper**2 + d**2 - lower**2) / (2 * upper * d))
    knee = math.pi - math.acos((upper**2 + lower**2 - d**2) / (2 * upper * lower))
    a = math.degrees(math.atan2(y, z) + hip)
    return a, -math.degrees(knee), math.degrees(knee) - a


def stride(t, length, height):
    """Foot of a walking leg: on the ground it goes back evenly for half the time, then swings forward."""
    t %= 1.0
    if t < 0.5:
        return length * (0.5 - 2 * t), 0.0
    s = 2 * t - 1
    return length * (s * s * (3 - 2 * s) - 0.5), height * math.sin(math.pi * s)
