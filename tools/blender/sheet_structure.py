"""Contact sheet of a structure: blender -b --python sheet_structure.py -- <out.png> <work folder>/<NAME> <metres per view> [socket variant@x,y,z ...]

Row 1: intact, damaged (both as the player sees them), then intact from the other three sides and damaged from behind.
Row 2: six moments of the buildup, without the backs of faces, as the game shows it. Then one row for every moving part (LOOPS), with the body."""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402

out, folder, size, *sockets = sys.argv[sys.argv.index("--") + 1:]
size = float(size)
sockets = {k: [float(x) for x in v.split(",")] for k, v in (s.split("@") for s in sockets)}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def load(name, file="final.blend", at=(0, 0, 0)):
    path = os.path.join(folder, name, file)
    if not os.path.exists(path):
        return []
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = src.objects
    for o in dst.objects:
        bpy.context.collection.objects.link(o)
        if o.parent is None:
            o.matrix_world = Matrix.Translation(at) @ o.matrix_world
    return [o for o in dst.objects if o.type in ("MESH", "ARMATURE")]


names = [n for n in sorted(os.listdir(folder)) if n not in ("body", "damaged")]
body, damaged = load("body"), load("damaged")
loops = {n: load(n, at=sockets.get(n, (0, 0, 0))) for n in names if n in sockets or not n.startswith("turret")}
build = load("body", "buildup.blend")
whole = [o for n, objs in loops.items() if not n.endswith("_damaged") for o in objs]
broken = [o for n, objs in loops.items() if n.endswith("_damaged") or n + "_damaged" not in loops for o in objs]
made = []


def one_sided(mat):
    """A copy of the material that hides backs from the camera, like the game; Cycles draws them."""
    name = f"{mat.name} one-sided"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    copy = mat.copy()
    copy.name = name
    nt = copy.node_tree
    surface = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"]
    back, path, both = (nt.nodes.new(f"ShaderNode{kind}") for kind in ("NewGeometry", "LightPath", "Math"))
    both.operation = "MULTIPLY"
    nt.links.new(back.outputs["Backfacing"], both.inputs[0])
    nt.links.new(path.outputs["Is Camera Ray"], both.inputs[1])
    mix, clear = nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeBsdfTransparent")
    shown = surface.links[0].from_socket
    nt.links.new(both.outputs[0], mix.inputs[0])
    nt.links.new(shown, mix.inputs[1])
    nt.links.new(clear.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], surface)
    return copy


def snapshot(objs, yaw, column, row, backs=True):
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    right, down = Vector((0.7071, 0.7071, 0)), Vector((0.7071, -0.7071, 0)) / 0.5
    spot = right * (column - 2.5) * size + down * row * size
    for o in objs:
        if o.type == "MESH":
            mesh = bpy.data.meshes.new_from_object(o.evaluated_get(graph), preserve_all_data_layers=True, depsgraph=graph)
            if not backs:
                for i, mat in enumerate(mesh.materials):
                    mesh.materials[i] = one_sided(mat)
            copy = bpy.data.objects.new("copy", mesh)
            copy.matrix_world = Matrix.Translation(spot) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ o.matrix_world
            made.append(copy)


def play(objs, share):
    for o in objs:
        data = o.animation_data
        if o.type == "ARMATURE" and data:
            end = data.nla_tracks[0].strips[0].frame_end if data.nla_tracks else data.action.frame_range[1]
            scene.frame_set(round(end * share))


scene.frame_set(0)
for column, (objs, yaw) in enumerate(((body + whole, 0), (damaged + broken, 0), (body + whole, 90), (body + whole, 180), (body + whole, 270), (damaged + broken, 180))):
    snapshot(objs, yaw, column, 0)
row = 1
if build:
    for i, share in enumerate((0.08, 0.25, 0.42, 0.6, 0.78, 1.0)):
        play(build, share)
        snapshot(build, 0, i, row, backs=False)
    row += 1
for name, objs in loops.items():
    if any(o.type == "ARMATURE" for o in objs):
        others = [o for o in (broken if name.endswith("_damaged") else whole) if o not in objs]
        for i in range(6):
            play(objs, i / 6)
            snapshot((damaged if name.endswith("_damaged") else body) + others + objs, 0, i, row)
        row += 1
for o in list(bpy.data.objects):
    if o not in made:
        bpy.data.objects.remove(o)
for o in made:
    bpy.context.collection.objects.link(o)
lib.show_team(os.path.basename(folder))
lib.studio(size, 6, row, 420, out)
