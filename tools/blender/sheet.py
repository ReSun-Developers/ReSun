"""Contact sheet of a unit: blender -b --python sheet.py -- <out.png> <final.blend> <metres per view> [turret.blend@x,y,z]

First row: four sides from the game camera. Further rows: six moments of each clip, facing the player."""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402

out, path, size, *more = sys.argv[sys.argv.index("--") + 1:]
size = float(size)
bpy.ops.wm.open_mainfile(filepath=path)
scene = bpy.context.scene
objs = [o for o in bpy.data.objects if o.type == "MESH"]
arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
for item in more:
    blend, _, at = item.partition("@")
    with bpy.data.libraries.load(blend) as (src, dst):
        dst.objects = src.objects
    for o in dst.objects:
        if o.type == "MESH":
            o.matrix_world = Matrix.Translation([float(v) for v in at.split(",")])
            bpy.context.collection.objects.link(o)
            objs.append(o)


def snapshot(yaw, column, row):
    """A copy of the unit as it stands now, placed in the sheet."""
    graph = bpy.context.evaluated_depsgraph_get()
    right, down = Vector((0.7071, 0.7071, 0)), Vector((0.7071, -0.7071, 0)) / 0.5
    spot = right * (column - 2.5 * (len(tracks) > 0) - 1.5 * (len(tracks) == 0)) * size + down * row * size
    for o in objs:
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
        copy = bpy.data.objects.new("copy", mesh)
        copy.matrix_world = Matrix.Translation(spot) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ o.matrix_world
        made.append(copy)


made = []
tracks = [t for t in arm.animation_data.nla_tracks] if arm and arm.animation_data else []
for t in tracks:
    t.mute = True
bpy.context.view_layer.update()
for i, yaw in enumerate((180, -135, -45, 90)):
    snapshot(yaw, i, 0)
for row, t in enumerate(tracks):
    t.mute = False
    end = t.strips[0].frame_end
    for i in range(6):
        scene.frame_set(round(end * (i / 6 if t.name in ("idle", "move") else i / 5)))
        snapshot(-160, i, row + 1)
    t.mute = True
for o in list(bpy.data.objects):
    if o not in made:
        bpy.data.objects.remove(o)
for o in made:
    bpy.context.collection.objects.link(o)
lib.show_team(os.path.basename(out))
lib.studio(size, 6 if tracks else 4, 1 + len(tracks), 330 if tracks else 480, out)
