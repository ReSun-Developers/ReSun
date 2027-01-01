"""Close look with a perspective camera: blender -b --python view.py -- <out.png> <final.blend> <camera x,y,z> <target x,y,z> <lens mm> [w h]"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402

out, path, eye, target, lens, *wh = sys.argv[sys.argv.index("--") + 1:]
eye, target = (Vector([float(v) for v in a.split(",")]) for a in (eye, target))
bpy.ops.wm.open_mainfile(filepath=path)
scene = bpy.context.scene
lib.show_team(os.path.basename(out))
for o in bpy.data.objects:
    if o.type == "ARMATURE":
        o.data.pose_position = "REST"
bpy.ops.mesh.primitive_plane_add(size=200)
ground = bpy.data.materials.new("ground")
ground.use_nodes = True
ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.20, 0.14, 0.08, 1)
bpy.context.object.data.materials.append(ground)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 4.5
# From the camera's left and above.
away = (target - eye).to_2d()
sun.rotation_euler = (math.radians(50), 0, math.atan2(away.y, away.x) - math.pi / 2 - math.radians(48))
bpy.context.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
back = scene.world.node_tree.nodes["Background"]
back.inputs[0].default_value, back.inputs[1].default_value = (0.75, 0.66, 0.50, 1), 0.7
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.location, cam.data.lens = eye, float(lens)
cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
bpy.context.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
scene.cycles.device = "GPU"
scene.cycles.samples = 48
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = (int(v) for v in wh) if wh else (1000, 1000)
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
