"""Renders models from the game camera: blender -b --python preview.py -- <out.png> <size> <clay|real> <blend>[@x,y,z] ..."""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402

out, size, look, *items = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
for item in items:
    path, _, at = item.partition("@")
    offset = [float(v) for v in at.split(",")] if at else (0, 0, 0)
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = src.objects
    for o in dst.objects:
        if o.type != "MESH":
            continue
        bpy.context.collection.objects.link(o)
        o.location = offset
scene = bpy.context.scene
bpy.ops.mesh.primitive_plane_add(size=60)
ground = bpy.data.materials.new("ground")
ground.use_nodes = True
ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.085, 0.05, 1)
ground.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95
bpy.context.object.data.materials.append(ground)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 4.0
sun.data.angle = 0.03
# Light from the lower left of the screen, as in the original sprites.
sun.rotation_euler = (math.radians(52), 0, math.radians(-62))
bpy.context.collection.objects.link(sun)
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.75, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
lib.game_camera(float(size))
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
scene.cycles.device = "GPU"
scene.cycles.samples = 48
scene.view_settings.view_transform = "Standard"
if look == "clay":
    clay = bpy.data.materials.new("clay")
    scene.view_layers[0].material_override = clay
scene.render.resolution_x = scene.render.resolution_y = 1100
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
