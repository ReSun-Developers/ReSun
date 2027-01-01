"""Pictures of a wall as the game puts it together.

blender -b --python sheet_walls.py -- <out.png> <work folder>/<NAME>             a fenced yard
... -- <out.png> <work folder>/<NAME> grid body[,damaged,ruined]                 all 16 shapes like the sheets of the original
... -- <out.png> <work folder>/<NAME> plan <plan.json>                           any layout, see plan()

grid and plan: transparent, ZOOM times the scale of the original (16.97 px per metre), shadows on the ground."""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402

out, folder, *more = sys.argv[sys.argv.index("--") + 1:]
ZOOM, PX = 10, 16.9706
bpy.ops.wm.read_factory_settings(use_empty=True)
sets = {}


def load(path):
    if path not in sets:
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        sets[path] = [(o, o.matrix_world.copy() if o.parent else o.matrix_basis.copy()) for o in dst.objects if o.type == "MESH"]
    return sets[path]


def put(path, at, mask=None):
    """A model at a place; mask: only the pieces of a wall that show with these neighbours."""
    for o, own in load(path):
        if mask is None or int(o.name.split("__")[1][:4], 16) >> mask & 1:
            copy = bpy.data.objects.new("copy", o.data)
            copy.matrix_world = Matrix(at) @ own
            bpy.context.collection.objects.link(copy)


def state(name):
    return os.path.join(folder, name, "final.blend")


def neighbours(x, y, cells):
    return sum(bit for bit, near in ((1, (x, y + 1)), (2, (x + 1, y)), (4, (x, y - 1)), (8, (x - 1, y))) if near in cells)


def yard():
    cells = {(x, 0) for x in range(6)} | {(0, y) for y in range(5)} | {(x, 4) for x in range(5)} | {(4, y) for y in range(5)} | {(2, y) for y in range(5)} | {(7, 1)}
    cells |= {(x, 2) for x in range(5)}
    cells -= {(1, 0)}
    ruined = {(2, 3), (4, 1)} if os.path.exists(state("ruined")) else set()
    for x, y in cells:
        name = "ruined" if (x, y) in ruined else "damaged" if (x, y) in ((3, 0), (0, 3), (2, 1), (5, 0)) else "body"
        put(state(name), Matrix.Translation((2 * x - 6, 2 * y - 4, 0)), neighbours(x, y, cells))
    lib.studio(15, 1, 1, 1300, out)


def render(width, height, middle):
    """middle: the point on the ground in the middle of the picture; sizes in pixels of the original."""
    scene = bpy.context.scene
    lib.show_team(os.path.basename(folder))
    bpy.ops.mesh.primitive_plane_add(size=600)
    bpy.context.object.is_shadow_catcher = True
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 4.0, (math.radians(50), 0, math.radians(-62))
    bpy.context.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    back = scene.world.node_tree.nodes["Background"]
    back.inputs[0].default_value, back.inputs[1].default_value = (0.55, 0.62, 0.75, 1), 0.6
    cam = lib.game_camera(max(width, height) / PX, middle)
    cam.location += Vector((0.612372, -0.612372, 0.5)) * 100
    cam.data.clip_end = 600
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    scene.cycles.device = "GPU"
    scene.cycles.samples = 48
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = width * ZOOM, height * ZOOM
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)


def ground(x, y):
    """Place on the ground that lies x to the right and y below the origin, in pixels of the original."""
    return (Vector((0.7071, 0.7071, 0)) * x + Vector((0.7071, -0.7071, 0)) * 2 * y) / PX


def grid(names):
    # 8 x 2 pictures of 48 x 48 pixels, state below state; the middle of the cell lies 36 pixels from the top.
    for i, name in enumerate(names):
        for m in range(16):
            put(state(name), Matrix.Translation(ground(m % 8 * 48 + 24, (2 * i + m // 8) * 48 + 36)), m)
    render(384, 96 * len(names), ground(192, 48 * len(names)))


def plan(path):
    """{"size": [width, height], "origin": [x, y of cell 0,0], "cells": {"x,y": "body"|"damaged"|"ruined"}, "joins": ["x,y", ...] cells
    that walls join though no wall stands there, "models": [[final.blend, x, y, degrees[, z]], ...] with x, y in cells}"""
    p = json.load(open(path))
    cells = {tuple(int(v) for v in k.split(",")): name for k, name in p["cells"].items()}
    joins = set(cells) | {tuple(int(v) for v in k.split(",")) for k in p.get("joins", ())}
    for (x, y), name in cells.items():
        put(state(name), Matrix.Translation((2 * x, 2 * y, 0)), neighbours(x, y, joins))
    for file, x, y, turn, *z in p.get("models", ()):
        put(file, Matrix.Translation((2 * x, 2 * y, z[0] if z else 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z"))
    (w, h), (ox, oy) = p["size"], p["origin"]
    render(w, h, ground(w / 2 - ox, h / 2 - oy))


if not more:
    yard()
elif more[0] == "grid":
    grid(more[1].split(","))
else:
    plan(more[1])
