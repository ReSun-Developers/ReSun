"""Sidebar icon: blender -b --python cameo.py -- <name in cameos.py> <out folder>

Orthographic camera at the angle of the game. Camera, light, floor and wall are the same for all icons; the model is scaled and
moved to fill the same part of the picture. Writes <name>.png (1000 x 720) and, for addons, <name>.json with the place of the arrow."""
import json, math, os, random, sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cameos import CAMEOS, MODELS  # noqa: E402

name, folder = sys.argv[sys.argv.index("--") + 1:]
spec = CAMEOS[name]
backdrop = spec.get("backdrop", "ground")
assert backdrop in ("ground", "clouds", "concrete", "grid")  # structures and vehicles, aircraft, infantry, superweapons
team = "nod" if name.startswith("nod_") else "gdi"
W, H = 1000, 720
# left, right, bottom, top of the model in the picture: 2 of the 90 pixels in the sidebar are cut off at the top and the bottom
BOX = spec.get("box", (0.03, 0.97, -2 / 90, 1 + 2 / 90))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = W, H
link = bpy.context.collection.objects.link

# --- model
root = bpy.data.objects.new("root", None); link(root)
model, host = [], set()


def neighbours(cell, cells):
    x, y = cell
    return sum(bit for bit, near in ((1, (x, y + 1)), (2, (x + 1, y)), (4, (x, y - 1)), (8, (x - 1, y))) if near in cells)


def load(part, at=(0, 0, 0), turn=0.0, scale=1.0, mask=None, is_host=False):
    """`mask`: only the pieces of a wall that show with these neighbours."""
    part, _, only = part.partition("#")
    file = part if part.endswith(".blend") else part + "/final.blend"
    with bpy.data.libraries.load(os.path.join(MODELS, "Nod" if team == "nod" else "GDI", file)) as (src, dst):
        dst.objects = [only] if only else src.objects
    place = bpy.data.objects.new("place", None); link(place); place.parent = root
    place.location, place.rotation_euler.z = at, math.radians(turn)
    place.scale = (scale,) * 3
    for o in dst.objects + [o.parent for o in dst.objects if only and o.parent]:
        if o.type not in ("MESH", "ARMATURE") or (mask is not None and not int(o.name.split("__")[1][:4], 16) >> mask & 1): continue
        link(o)
        if o.type == "ARMATURE": o.data.pose_position = "POSE" if "frame" in spec else "REST"; o.hide_render = True
        if o.parent is None: o.parent = place
        if o.type == "MESH":
            model.append(o)
            if is_host: host.update(o.data.materials)


lift, slot = spec.get("lift", 0.0), Vector(spec.get("slot", (0, 0, 0)))
for part, *where in spec.get("parts", ()): load(part, *where, is_host="slot" in spec)
for part, at, turn in spec.get("addon", ()): load(part, Vector(at) + Vector((0, 0, lift)), turn)
for part in spec.get("wall", ()):
    for cell in spec["cells"]: load(part, (2 * cell[0], 2 * cell[1], spec.get("raise", 0)), 0, mask=neighbours(cell, spec["cells"]), is_host="slab" in spec)
if "plasma_well" in spec:
    # The activation icon isolates the well and its suspended cap. Remove the
    # floor and supporting structure in the render scene only.
    import bmesh
    cx, ground, radius = spec["plasma_well"]
    mesh = model[0].data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    outside = [v for v in bm.verts if v.co.z < ground or math.hypot(v.co.x - cx, v.co.y) > radius]
    bmesh.ops.delete(bm, geom=outside, context="VERTS")
    bm.to_mesh(mesh)
    bm.free()
    lamp = bpy.data.objects.new("plasma", bpy.data.lights.new("plasma", "POINT"))
    link(lamp)
    lamp.parent, lamp.location = root, (cx, 0, 0.93)
    lamp.data.energy, lamp.data.color, lamp.data.shadow_soft_size = 1150, (0.78, 0.8, 1), 0.45
if "frame" in spec: scene.frame_set(spec["frame"])
if "slab" in spec:  # pavement is only a skin; the original icon shows a thick plate
    x0, y0, x1, y1, thick = spec["slab"]
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    o.scale, o.location, o.parent = (x1 - x0, y1 - y0, thick), ((x0 + x1) / 2, (y0 + y1) / 2, thick / 2 - 0.002), root
    m = bpy.data.materials.new("slab"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.075, 0.08, 0.082, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    o.data.materials.append(m); model.append(o)
COLOUR = {"gdi": (0.86, 0.50, 0.06, 1), "nod": (0.80, 0.02, 0.015, 1)}[team]
for mat in {m for o in model for m in o.data.materials if m}:
    nt = mat.node_tree
    base = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("base")), None)
    bsdf = nt.nodes.get("Principled BSDF")
    if not base or not bsdf: continue
    amount, tint = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMix")
    amount.inputs["From Min"].default_value, amount.inputs["From Max"].default_value = 1.0, 0.5
    tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
    nt.links.new(base.outputs["Alpha"], amount.inputs["Value"]); nt.links.new(amount.outputs["Result"], tint.inputs["Factor"])
    nt.links.new(base.outputs["Color"], tint.inputs[6]); tint.inputs[7].default_value = COLOUR
    shade = nt.nodes.new("ShaderNodeMix"); shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
    grey = spec.get("dim", 1.0) if mat in host else 1.0
    shade.inputs["Factor"].default_value, shade.inputs[7].default_value = 1.0, (grey, grey, grey, 1)
    nt.links.new(tint.outputs[2], shade.inputs[6]); nt.links.new(shade.outputs[2], bsdf.inputs["Base Color"])

# --- camera: as in the game
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); link(cam); scene.camera = cam
pitch = math.radians(30)
view = Vector((-math.cos(pitch) * 0.7071, math.cos(pitch) * 0.7071, -math.sin(pitch)))
target = Vector((0, 0, 1.15))
cam.location = target - view * 13.0
cam.rotation_euler = view.to_track_quat("-Z", "Y").to_euler()
cam.data.type, cam.data.ortho_scale = "ORTHO", 6.0
right, ahead = Vector((0.7071, 0.7071, 0)), Vector((-0.7071, 0.7071, 0))

def bounds():
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    shown = [o.evaluated_get(graph) for o in model] if "frame" in spec else model  # as posed
    points = (o.matrix_world @ v.co for o in shown for v in o.data.vertices)
    # The deployed vehicles store a spare turret under the floor for the buildup.
    if spec.get("above_ground"):
        points = (p for p in points if p.z >= -0.001)
    pts = [world_to_camera_view(scene, cam, p) for p in points]
    return min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts)

def onscreen(p):
    bpy.context.view_layer.update(); return world_to_camera_view(scene, cam, root.matrix_world @ Vector(p))


if "at" in spec:  # addons: fixed scale, the slot at a fixed place
    root.scale = (spec["scale"],) * 3
    for _ in range(3):
        p = onscreen(slot); root.location += right * (spec["at"][0] - p.x) * 6.0 + ahead * (spec["at"][1] - p.y) * 6.0 * H / W / math.sin(pitch)
    tip = onscreen(slot + Vector(spec.get("arrow", (0, 0, 0))))
    json.dump({"tip": [tip.x, tip.y]}, open(os.path.join(folder, name + ".json"), "w"))
else:
    for _ in range(14 if model else 0):
        l, r, b, t = bounds()
        root.scale *= min((BOX[1] - BOX[0]) / (r - l), (BOX[3] - BOX[2]) / (t - b))
        l, r, b, t = bounds()
        root.location += right * ((BOX[0] + BOX[1]) / 2 - (l + r) / 2) * 5.5
        root.location += ahead * ((BOX[2] + BOX[3]) / 2 - (b + t) / 2) * 8.0
if model: print("# box", name, [round(v, 3) for v in bounds()], "scale", round(root.scale[0], 3))

# --- shader helpers
def new(nt, kind, **kw):
    n = nt.nodes.new("ShaderNode" + kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n

def ramp(nt, src, stops):
    n = new(nt, "ValToRGB"); e = n.color_ramp.elements
    while len(e) < len(stops): e.new(0.5)
    for el, (p, c) in zip(e, stops): el.position, el.color = p, (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
    nt.links.new(src, n.inputs[0]); return n.outputs[0]

def tex(nt, kind, coord, scale, **kw):
    n = new(nt, kind); n.inputs["Scale"].default_value = scale
    for k, v in kw.items(): n.inputs[k].default_value = v
    nt.links.new(coord, n.inputs["Vector"]); return n

def times(nt, a, b):
    n = new(nt, "Mix", data_type="RGBA", blend_type="MULTIPLY"); n.inputs["Factor"].default_value = 1
    nt.links.new(a, n.inputs[6]); nt.links.new(b, n.inputs[7]); return n.outputs[2]

def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree, m.node_tree.nodes["Principled BSDF"]

def fade(nt, stops):
    """Grey by the height in the picture."""
    c, s = new(nt, "TexCoord"), new(nt, "SeparateXYZ")
    nt.links.new(c.outputs["Window"], s.inputs[0]); return ramp(nt, s.outputs["Y"], stops)

# --- floor
dirt = backdrop == "ground"
FADE = [(0.0, 1.0), (0.24, 0.62), (0.40, 0.16), (0.52, 0.0)] if dirt else [(0.0, 1.0), (0.25, 0.7), (0.42, 0.2), (0.55, 0.0)]
n = 700; size = 16.0
bpy.context.view_layer.update(); graph = bpy.context.evaluated_depsgraph_get()
def covered(p):
    return scene.ray_cast(graph, Vector((p.x, p.y, -2)), Vector((0, 0, 1)), distance=9)[0]
bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=size)
floor = bpy.context.object
if dirt:
    for v in floor.data.vertices:
        p = v.co
        h = noise.fractal(p * 1.1, 1.0, 2.0, 5) * 0.05 + abs(noise.noise(p * 4.2)) * 0.10 + abs(noise.noise(p * 9.0 + Vector((7, 3, 1)))) * 0.05
        v.co.z = h - 0.09
        if v.co.z > -0.01 and max(abs(p.x), abs(p.y)) < 5 and covered(p): v.co.z = -0.01  # nothing pokes through a flat model
for p in floor.data.polygons: p.use_smooth = True
def see_through(nt, shader, alpha):
    """The far end of the floor gives way to the wall."""
    clear, mix = new(nt, "BsdfTransparent"), new(nt, "MixShader")
    nt.links.new(alpha, mix.inputs[0]); nt.links.new(clear.outputs[0], mix.inputs[1]); nt.links.new(shader, mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
def earth(name, stone):
    m, nt, b = material(name)
    co = new(nt, "TexCoord").outputs["Object"] if not stone else new(nt, "NewGeometry").outputs["Position"]
    big, fine = tex(nt, "TexNoise", co, 2.2, Detail=8.0), tex(nt, "TexNoise", co, 16.0, Detail=8.0, Roughness=0.7)
    a = ramp(nt, big.outputs[0], [(0.3, (0.050, 0.026, 0.011)), (0.5, (0.135, 0.075, 0.030)), (0.7, (0.25, 0.155, 0.070))])
    if stone: a = ramp(nt, new(nt, "ObjectInfo").outputs["Random"], [(0, (0.085, 0.048, 0.022)), (0.6, (0.21, 0.135, 0.068)), (1, (0.40, 0.30, 0.20))])
    c = times(nt, a, ramp(nt, fine.outputs[0], [(0.3, 0.35), (0.65, 1.0)]))
    nt.links.new(times(nt, c, fade(nt, FADE)), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.9
    b.inputs["Specular IOR Level"].default_value = 0.15
    bump = new(nt, "Bump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.03
    nt.links.new(fine.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    see_through(nt, b.outputs[0], fade(nt, [(0.40, 1.0), (0.54, 0.0)])); return m
if dirt:
    floor.data.materials.append(earth("dirt", False))
    stone_mat = earth("stone", True); random.seed(5); kinds = []
    for k in range(6):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1, location=(0, 0, -50)); o = bpy.context.object
        for v in o.data.vertices: v.co *= 1 + 0.55 * noise.noise(v.co * 1.3 + Vector((k * 9, 0, 0))) + 0.12 * noise.noise(v.co * 4)
        o.data.materials.append(stone_mat); kinds.append(o.data); bpy.data.objects.remove(o)
    floor.hide_viewport = True; bpy.context.view_layer.update(); graph = bpy.context.evaluated_depsgraph_get()
    spots = []
    for _ in range(3200):
        p = right * random.uniform(-4, 4) + ahead * random.uniform(-4.5, 2.5)
        if covered(p): continue
        spots.append(p)
    floor.hide_viewport = False
    for p in spots:
        r = 0.020 + 0.070 * random.random() ** 4
        o = bpy.data.objects.new("stone", random.choice(kinds)); link(o); o.location = p + Vector((0, 0, r * 0.15 - 0.02))
        o.scale = (r, r * random.uniform(0.7, 1.1), r * random.uniform(0.45, 0.8)); o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6.3))
elif backdrop == "concrete":
    m, nt, b = material("concrete"); co = new(nt, "TexCoord").outputs["Object"]
    big, fine = tex(nt, "TexNoise", co, 1.3, Detail=10.0, Roughness=0.65), tex(nt, "TexNoise", co, 24.0, Detail=6.0, Roughness=0.7)
    slab = tex(nt, "TexBrick", co, 1.0, **{"Mortar Size": 0.018, "Mortar Smooth": 0.2, "Brick Width": 1.9, "Row Height": 1.9, "Color1": (1, 1, 1, 1), "Color2": (0.72, 0.74, 0.78, 1), "Mortar": (0.08, 0.08, 0.09, 1)})
    slab.offset = 0
    c = times(nt, ramp(nt, big.outputs[0], [(0.32, (0.050, 0.058, 0.063)), (0.52, (0.115, 0.130, 0.138)), (0.72, (0.20, 0.222, 0.23))]), ramp(nt, fine.outputs[0], [(0.3, 0.55), (0.6, 1.0)]))
    c = times(nt, times(nt, c, slab.outputs["Color"]), fade(nt, FADE))
    nt.links.new(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    bump = new(nt, "Bump"); bump.inputs["Strength"].default_value = 0.35; bump.inputs["Distance"].default_value = 0.02
    nt.links.new(fine.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    see_through(nt, b.outputs[0], fade(nt, [(0.40, 1.0), (0.54, 0.0)])); floor.data.materials.append(m)
else:
    bpy.data.objects.remove(floor)  # in the air

# --- wall: fills the picture far behind the model; only its own light reaches it
D = 26.0; ww = 6.0
bpy.ops.mesh.primitive_plane_add(size=1); wall = bpy.context.object
wall.matrix_world = Matrix.Translation(cam.location + view * D) @ cam.rotation_euler.to_matrix().to_4x4() @ Matrix.Diagonal((ww * 1.1, ww * 1.1 * H / W, 1, 1))
m, nt, b = material("wall"); nt.nodes.remove(b)
tc = new(nt, "TexCoord").outputs["Window"]; sep = new(nt, "SeparateXYZ"); nt.links.new(tc, sep.inputs[0])
stretch = new(nt, "Mapping"); stretch.inputs["Scale"].default_value = (W / H, 1, 1); nt.links.new(tc, stretch.inputs[0]); co = stretch.outputs[0]
cloud, rough = tex(nt, "TexNoise", co, 7.0, Detail=12.0, Roughness=0.62), tex(nt, "TexNoise", co, 20.0, Detail=10.0, Roughness=0.75)
def calc(op, a, b_):
    n = new(nt, "Math", operation=op)
    for i, v in enumerate((a, b_)):
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n.outputs[0]
wobble = calc("MULTIPLY", calc("SUBTRACT", cloud.outputs[0], 0.5), 0.10)
glow = ramp(nt, calc("ADD", sep.outputs["Y"], wobble), [(0.735, 0.0), (0.80, 0.10), (0.88, 0.42), (1.0, 1.0)])
side = calc("ABSOLUTE", calc("SUBTRACT", sep.outputs["X"], 0.5), 0)
drop = calc("SUBTRACT", 1.0, sep.outputs["Y"])
corner = ramp(nt, calc("ADD", calc("ADD", side, calc("MULTIPLY", drop, 0.35)), wobble), [(0.40, 1.0), (0.51, 0.12), (0.56, 0.03)])
stone = times(nt, ramp(nt, cloud.outputs[0], [(0.30, (0.15, 0.19, 0.205)), (0.5, (0.235, 0.285, 0.305)), (0.72, (0.40, 0.455, 0.475))]), ramp(nt, rough.outputs[0], [(0.32, 0.45), (0.62, 1.15)]))
light = times(nt, times(nt, stone, glow), corner)
em = new(nt, "Emission"); em.inputs["Strength"].default_value = 0.95; nt.links.new(light, em.inputs[0])
last = em.outputs[0]
def also(colour, strength=1.0):
    """Adds light to the wall."""
    global last
    e, add = new(nt, "Emission"), new(nt, "AddShader")
    nt.links.new(colour, e.inputs[0]); e.inputs["Strength"].default_value = strength
    nt.links.new(last, add.inputs[0]); nt.links.new(e.outputs[0], add.inputs[1]); last = add.outputs[0]

if backdrop == "clouds":
    def billow(dx, dy, scale, seed):
        move = new(nt, "Mapping"); move.inputs["Location"].default_value = (seed + dx, dy, seed); move.inputs["Scale"].default_value = (1, 1.35, 1)
        nt.links.new(co, move.inputs[0])
        return tex(nt, "TexNoise", move.outputs[0], scale, Detail=6.0, Roughness=0.45, Distortion=0.0).outputs[0]
    def bank(seed, scale, cover, bright):
        """Clouds lit from the upper left. `cover`: density by the height in the picture."""
        here = billow(0, 0, scale, seed); toward = billow(-0.03, 0.04, scale, seed)
        body = ramp(nt, calc("ADD", here, calc("SUBTRACT", ramp(nt, sep.outputs["Y"], cover), 0.5)), [(0.36, 0.0), (0.56, 0.45), (0.85, 1.0)])
        lit = ramp(nt, calc("ADD", 0.5, calc("MULTIPLY", calc("SUBTRACT", here, toward), 3.2)), [(0.25, (0.030, 0.032, 0.035)), (0.5, (0.075, 0.079, 0.083)), (0.85, (0.27, 0.277, 0.28))])
        also(times(nt, body, lit), bright)
    # Keep the shared fog at the top. Aircraft fly above a lower cloud bank.
    bank(3.0, 1.9, [(0.0, 0.78), (0.20, 0.62), (0.40, 0.36), (0.52, 0.12)], 1.0)
if backdrop == "grid":
    step = 1 / 7
    def line(coord, start, width):
        """1 on a line, 0 between; distance to the nearest one."""
        d = calc("ABSOLUTE", calc("SUBTRACT", calc("FRACT", calc("DIVIDE", calc("ADD", coord, start), step), 0), 0.5), 0)
        return ramp(nt, calc("SUBTRACT", 0.5, d), [(0.0, 1.0), (width, 0.6), (width * 1.6, 0.10), (width * 4, 0.0)])
    x, y = sep.outputs["X"], calc("MULTIPLY", sep.outputs["Y"], H / W)
    up = line(x, step / 2 - 0.5, 0.045); across = line(y, step - 0.115, 0.045)
    up = times(nt, up, ramp(nt, sep.outputs["Y"], [(0.0, 1.0), (0.36, 0.75), (0.56, 0.0)]))
    across = times(nt, across, ramp(nt, sep.outputs["Y"], [(0.0, 1.0), (0.385, 0.75), (0.40, 0.0)]))
    green = new(nt, "RGB"); green.outputs[0].default_value = (0.028, 0.17, 0.022, 1)
    also(times(nt, up, green.outputs[0]), 0.9); also(times(nt, across, green.outputs[0]), 0.9)
    knot = new(nt, "RGB"); knot.outputs[0].default_value = (0.40, 0.42, 0.24, 1)
    also(times(nt, times(nt, up, across), knot.outputs[0]), 0.8)
nt.links.new(last, nt.nodes["Material Output"].inputs["Surface"]); wall.data.materials.append(m)
wall.visible_diffuse = wall.visible_glossy = wall.visible_shadow = False

# --- light: warm from the upper left, cold from behind, as if from the wall
def sun(name, yaw, height, power, colour, angle):
    o = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN")); link(o)
    o.data.energy, o.data.color, o.data.angle = power, colour, math.radians(angle)
    d = (right * math.sin(math.radians(yaw)) - ahead * math.cos(math.radians(yaw))) * math.cos(math.radians(height)) + Vector((0, 0, math.sin(math.radians(height))))
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()  # yaw 0 = from the camera
sun("key", -52, 46, 5.2, (1.0, 0.93, 0.82), 3)
sun("rim", 150, 32, 2.8, (0.72, 0.86, 1.0), 8)
sun("fill", 40, 22, 0.7, (0.95, 0.9, 0.85), 40)
scene.world = bpy.data.worlds.new("w"); scene.world.use_nodes = True
back = scene.world.node_tree.nodes["Background"]; back.inputs[0].default_value, back.inputs[1].default_value = (0.55, 0.62, 0.72, 1), 0.32

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences; prefs.compute_device_type = "CUDA"; prefs.get_devices()
scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "GPU", 128, True
scene.cycles.transparent_max_bounces = 16
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
scene.render.filepath = os.path.join(folder, name + ".png")
bpy.ops.render.render(write_still=True)
