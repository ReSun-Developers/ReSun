"""Builds the buildup clip of the Nod Power Plant from its finished body.

blender -b --factory-startup --python nod_power_plant_buildup.py -- <work folder>

The order follows the 19 frames of the original: the tower rises, its fins slide down their slots and
fold out, the plate slides out from under it, then housings, pipes and hose. Run after the body is exported.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402
from buildup_lib import Bone, finish, load, mix, ramp, rig, rise  # noqa: E402
from nod_power_plant_spec import FINS, PARTS, PLATE_EDGE, TOWER  # noqa: E402

SPRITE_FRAMES = 19
SECONDS = 3.6  # BuildupTime=.06 minutes in rules.ini
FIN_START = {"left": 4.8, "far_left": 6.0, "front": 7.2, "back": 9.6, "right": 11.0}
FIN_HINGE = 1.02


def fin(azimuth, start):
    """Comes out of its slot standing on end, slides down the wall and folds out."""
    a = math.radians(azimuth)

    def pose(f):
        inside = -0.55 * (1 - ramp(f, start, start + 0.9))
        up = 0.62 * (1 - ramp(f, start + 0.5, start + 1.9, "smooth")) - 3.0 * (f < start)
        angle = -98 * (1 - ramp(f, start + 1.4, start + 3.2, "smooth"))
        return (inside * math.cos(a), inside * math.sin(a), up), math.radians(angle), (1, 1, 1)

    pivot = (TOWER[0] + FIN_HINGE * math.cos(a), TOWER[1] + FIN_HINGE * math.sin(a), 0.05)
    return Bone(pivot, pose, Vector((-math.sin(a), math.cos(a), 0)))


def plate(f):
    """Waits inside the tower's foot and grows out from under it."""
    s = mix(0.42, 1, ramp(f, 7.0, 10.4, "smooth"))
    return (0, 0, -1.2 * (f < 6.9)), 0, (s, s, 1)


def late(depth, start, end):
    """Like rise, but stays far below until it starts: for parts higher than their way up."""
    up = rise(depth, start, end)
    return lambda f: up(f) if f >= start else ((0, 0, -3.0), 0, (1, 1, 1))


def grow(start, end):
    """Thin pipes on the tower grow upwards from the plate."""

    def pose(f):
        return (0, 0, -3.0 * (f < start)), 0, (1, 1, max(0.02, ramp(f, start, end, "smooth")))

    return pose


def bones():
    axis = (*TOWER, 0)
    out = {
        "tower": Bone(axis, rise(2.95, 1.0, 5.2)),
        "plate": Bone(axis, plate),
        "legs": Bone((0, 0, 0), rise(0.6, 11.6, 13.8)),
        "vent": Bone((0, 0, 0), late(0.12, 13.0, 14.0)),
        "box": Bone((0, 0, 0), rise(0.5, 13.2, 15.0)),
        "feed": Bone((0, 0, 0), late(0.5, 13.8, 15.4)),
        "pipe": Bone((0, 0, 0), rise(1.25, 14.0, 16.6)),
        "hose": Bone((0, 0, 0), rise(1.15, 15.4, 18.0)),
        "lines": Bone((0, 0, 0), rise(1.1, 16.4, 18.6)),
        "conduits": Bone((*TOWER, PLATE_EDGE), grow(13.0, 16.4)),
    }
    for name, (azimuth, _, _) in FINS.items():
        out[f"fin_{name}"] = fin(azimuth, FIN_START[name])
    return out


def bone_of(part, c):
    """Bone for a face of the body with its centre at c."""
    x, y = c.x - TOWER[0], c.y - TOWER[1]
    if part in ("tower", "band", "ring", "inside", "foot"):
        return "tower"
    if part in ("plate", "under"):
        return "plate"
    if part == "fin":
        azimuth = math.degrees(math.atan2(y, x))
        return "fin_" + min(FINS, key=lambda n: abs((azimuth - FINS[n][0] + 180) % 360 - 180))
    if part == "leg":
        return "vent" if c.z > 0.6 else "legs"
    if part == "box":
        return "feed" if c.z > 0.6 else "box"
    if part == "conduit":
        return "conduits" if math.hypot(x, y) < 1.3 else "lines"
    return "hose" if part == "hose" else "pipe"


def cut_body(blend):
    """Gives every moving part its own vertices and the number of its bone."""
    mesh = load(blend).data
    keep = mesh.attributes.new("normal0", "FLOAT_VECTOR", "CORNER")
    keep.data.foreach_set("vector", np.array([n.vector for n in mesh.corner_normals], np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(mesh)
    part = bm.faces.layers.int["part"]
    names = {i + 1: n for i, n in enumerate(PARTS)}
    group = bm.faces.layers.int.new("bone")
    order = list(bones())
    # A fin near the axis cannot tell its side by a single face, so whole pieces are sorted.
    done = set()
    for first in bm.faces:
        if first in done:
            continue
        piece, todo = [], [first]
        done.add(first)
        while todo:
            f = todo.pop()
            piece.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in done:
                        done.add(g)
                        todo.append(g)
        corners = [v.co for f in piece for v in f.verts]
        middle = sum(corners, Vector()) / len(corners)
        for f in piece:
            f[group] = order.index(bone_of(names[f[part]], middle))
    out = bpy.data.meshes.new("nod_power_plant_buildup")
    bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len({f[group] for f in e.link_faces}) > 1])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.to_mesh(out)
    bm.free()
    return finish(out, order)


def main():
    work = sys.argv[sys.argv.index("--") + 1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body = cut_body(os.path.join(work, "body", "unwrapped.blend"))
    body.data.materials.clear()
    for o in list(bpy.data.objects):
        if o is not body:
            bpy.data.objects.remove(o)
    arm_obj = rig([body], bones(), SPRITE_FRAMES, SECONDS)
    body.data.materials.append(lib.final_material(body.name, os.path.join(work, "body"), 2.0))
    print("MODEL", body.name, "triangles", len(body.data.polygons), "bones", len(arm_obj.pose.bones))
    lib.export([arm_obj, body], os.path.join(work, "nod_power_plant_buildup.glb"), animated=True, images=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, "buildup.blend"))


main()
