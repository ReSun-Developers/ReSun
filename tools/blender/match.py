"""Model from the game camera at the scale of the original sprite: blender -b --python match.py -- <out.png> <work folder>/<NAME> <width px> <height px>

Transparent picture, 4 times the sprite's scale (16.97 px per metre), origin in the middle."""
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402

out, folder, w, h = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
for name in sorted(os.listdir(folder)):
    path = os.path.join(folder, name, "final.blend")
    if "damaged" in name or name.startswith("turret") or not os.path.exists(path):
        continue
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = src.objects
    for o in dst.objects:
        bpy.context.collection.objects.link(o)
lib.show_team(os.path.basename(folder))
scene.frame_set(0)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.rotation_euler = 4.0, (0.9, 0, -1.08)
bpy.context.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.33, 0.37, 0.45, 1)
w, h = int(w) * 4, int(h) * 4
cam = lib.game_camera(max(w, h) / (4 * 16.97), (0, 0, 0))
cam.location += Vector((0.612372, -0.612372, 0.5)) * 100
cam.data.clip_end = 500
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 16
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = w, h
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
