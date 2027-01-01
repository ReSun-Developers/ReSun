"""Helpers for building ReSun models from code in Blender (run inside Blender)."""
import contextlib
import math
import os
import zipfile

import bmesh
import bpy
import numpy as np

# Azimuth (degrees, Blender XY) that points away from the game camera; UV seams go there.
BACK = 135.0


class Builder:
    """Collects parts into one mesh. Every face carries the number of its part for the texture painter."""

    def __init__(self, parts):
        self.bm = bmesh.new()
        self.part = self.bm.faces.layers.int.new("part")
        self.ids = {name: i + 1 for i, name in enumerate(parts)}
        self.bones, self.bone = [], None  # set b.bone to a name; the faces that follow hang on it
        self._bone = None

    def __setattr__(self, key, value):
        object.__setattr__(self, key, value)
        if key == "bone" and value is not None:
            if self._bone is None:
                object.__setattr__(self, "_bone", self.bm.faces.layers.int.new("bone"))
                object.__setattr__(self, "part", self.bm.faces.layers.int["part"])
            if value not in self.bones:
                self.bones.append(value)

    @contextlib.contextmanager
    def at(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, mirror=False):
        """Everything built inside is turned (degrees around X, then Y, then Z), moved and, with
        mirror, reflected to the other side (x becomes -x)."""
        from mathutils import Euler, Matrix, Vector

        nv, nf = len(self.bm.verts), len(self.bm.faces)
        yield
        turn = Euler([math.radians(a) for a in rot], "XYZ").to_matrix() @ Matrix.Diagonal(np.broadcast_to(scale, 3).tolist())
        self.bm.verts.ensure_lookup_table()
        for v in self.bm.verts[nv:]:
            v.co = turn @ v.co + Vector(loc)
            if mirror:
                v.co.x = -v.co.x
        if mirror:
            self.bm.faces.ensure_lookup_table()
            bmesh.ops.reverse_faces(self.bm, faces=self.bm.faces[nf:])

    def loft(self, rings, part, top=None, floor=True, cap=True):
        """Skin over a stack of outlines with equally many points, each counter-clockwise from above
        (or from the end the stack grows to). part may be a list, one per layer."""
        rows = [[self.bm.verts.new(p) for p in ring] for ring in rings]
        n = len(rows[0])
        for k, (lo, hi) in enumerate(zip(rows, rows[1:])):
            layer = part[k] if isinstance(part, (list, tuple)) else part
            for i in range(n):
                j = (i + 1) % n
                self.face((lo[i], lo[j], hi[j], hi[i]), layer)
            self._seam(lo[0], hi[0])
        last = part[-1] if isinstance(part, (list, tuple)) else part
        first = part[0] if isinstance(part, (list, tuple)) else part
        if cap:
            self.face(rows[-1], top or last)
        if floor:
            self.face(rows[0][::-1], first)
        for ring, there in ((rows[0], floor), (rows[-1], cap)):
            for i in range(n if there else 0):
                self._seam(ring[i], ring[(i + 1) % n])

    def slab(self, outline, normal_axis, lo, hi, part):
        """Plate cut from an outline of (u, v) and as thick as lo to hi along the axis "x", "y" or "z".
        Seen from the end of the axis the outline runs counter-clockwise with u, v = y, z / z, x / x, y."""
        put = {"x": lambda u, v, w: (w, u, v), "y": lambda u, v, w: (v, w, u), "z": lambda u, v, w: (u, v, w)}[normal_axis]
        bottom, top = ([put(u, v, w) for u, v in outline] for w in (lo, hi))
        self.prism(bottom, top, part, floor=True)

    def face(self, verts, part):
        f = self.bm.faces.new(verts)
        f[self.part] = self.ids[part]
        if self.bone is not None:
            f[self._bone] = self.bones.index(self.bone)
        f.smooth = True
        return f

    def _seam(self, a, b):
        e = self.bm.edges.get((a, b))
        if e:
            e.seam = True

    def lathe(self, center, profile, segs, back=BACK):
        """profile: [(radius, z, part of the band that starts here)], listed so that the outside is
        on the right hand when walking along it: bottom to top for an outer wall."""
        cx, cy, cz = center
        rings = []
        for r, z, _ in profile:
            if r <= 1e-6:
                rings.append([self.bm.verts.new((cx, cy, cz + z))])
                continue
            ring = []
            for i in range(segs):
                a = math.radians(back) + math.tau * i / segs
                ring.append(self.bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), cz + z)))
            rings.append(ring)
        for k in range(len(profile) - 1):
            lo, hi, part = rings[k], rings[k + 1], profile[k][2]
            for i in range(segs):
                j = (i + 1) % segs
                if len(lo) == 1:
                    self.face((lo[0], hi[j], hi[i]), part)
                elif len(hi) == 1:
                    self.face((lo[i], lo[j], hi[0]), part)
                else:
                    self.face((lo[i], lo[j], hi[j], hi[i]), part)
        slope = [
            math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(profile[:-1], profile[1:])
        ]
        for k, s in enumerate(slope):
            if abs(math.sin(s)) > 0.3 and len(rings[k]) > 1 and len(rings[k + 1]) > 1:
                self._seam(rings[k][0], rings[k + 1][0])
            if k and len(rings[k]) > 1:
                turn = abs((s - slope[k - 1] + math.pi) % math.tau - math.pi)
                if turn > math.radians(40) or profile[k][2] != profile[k - 1][2]:
                    for i in range(segs):
                        self._seam(rings[k][i], rings[k][(i + 1) % segs])

    def prism(self, bottom, top, part, top_part=None, floor=False):
        """Block between two polygons with the same number of points, both counter-clockwise from above."""
        lo = [self.bm.verts.new(p) for p in bottom]
        hi = [self.bm.verts.new(p) for p in top]
        n = len(lo)
        for i in range(n):
            j = (i + 1) % n
            self.face((lo[i], lo[j], hi[j], hi[i]), part)
        self.face(hi, top_part or part)
        if floor:
            self.face(lo[::-1], part)
        for ring in (lo, hi):
            for i in range(n):
                self._seam(ring[i], ring[(i + 1) % n])
        for i in range(n):
            self._seam(lo[i], hi[i])

    def box(self, center, size, part, yaw=0.0, top_part=None, floor=False, taper=0.0):
        cx, cy, cz = center
        hx, hy, hz = (s / 2 for s in size)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

        def ring(z, t):
            pts = [(-hx + t, -hy + t), (hx - t, -hy + t), (hx - t, hy - t), (-hx + t, hy - t)]
            return [(cx + x * c - y * s, cy + x * s + y * c, cz + z) for x, y in pts]

        self.prism(ring(-hz, 0.0), ring(hz, taper), part, top_part, floor)

    def beam(self, a, b, width, height, part):
        """Box along the line a-b."""
        a, b = np.array(a, float), np.array(b, float)
        d = (b - a) / np.linalg.norm(b - a)
        side = np.cross((0, 0, 1.0), d)
        side = side / np.linalg.norm(side) * width / 2
        up = np.cross(d, side)
        up = up / np.linalg.norm(up) * height / 2
        # The outline runs counter-clockwise seen from the end b.
        ring = [-side - up, side - up, side + up, -side + up]
        self.prism([a + r for r in ring], [b + r for r in ring], part, floor=True)

    def ridge(self, center, azimuth, width, outer, inner, part):
        """Raised bar on a round body. outer and inner are the same number of (radius, z), from the bottom
        up; the ends and the inside, which touch the body, get no faces."""
        a = math.radians(azimuth)
        e, t = np.array((math.cos(a), math.sin(a), 0)), np.array((-math.sin(a), math.cos(a), 0))

        def points(line, side):
            return [
                self.bm.verts.new(np.array(center) + e * r + t * side * width / 2 + (0, 0, z)) for r, z in line
            ]

        ol, il, orr, ir = points(outer, -1), points(inner, -1), points(outer, 1), points(inner, 1)
        for k in range(len(outer) - 1):
            self.face((ol[k], orr[k], orr[k + 1], ol[k + 1]), part)
            self.face((orr[k], ir[k], ir[k + 1], orr[k + 1]), part)
            self.face((il[k], ol[k], ol[k + 1], il[k + 1]), part)

    def tube(self, points, radius, segs, part, cap=False):
        """Round pipe through the points, without twist."""
        pts = [np.array(p, float) for p in points]
        t0 = pts[1] - pts[0]
        n = np.cross(t0, (0, 0, 1.0))
        if np.linalg.norm(n) < 1e-6:
            n = np.array((1.0, 0, 0))
        rings = []
        for i, p in enumerate(pts):
            before = pts[i] - pts[i - 1] if i else pts[1] - pts[0]
            after = pts[i + 1] - pts[i] if i < len(pts) - 1 else before
            t = before / np.linalg.norm(before) + after / np.linalg.norm(after)
            t /= np.linalg.norm(t)
            n = n - t * np.dot(n, t)
            n /= np.linalg.norm(n)
            b = np.cross(t, n)
            r = radius[i] if isinstance(radius, (list, tuple)) else radius
            rings.append(
                [
                    self.bm.verts.new(p + r * (n * math.cos(a) + b * math.sin(a)))
                    for a in (math.tau * k / segs for k in range(segs))
                ]
            )
        for lo, hi in zip(rings[:-1], rings[1:]):
            for i in range(segs):
                j = (i + 1) % segs
                self.face((lo[i], lo[j], hi[j], hi[i]), part)
            self._seam(lo[0], hi[0])
        if cap:
            self.face(rings[-1], part)
            self.face(rings[0][::-1], part)
            for ring in (rings[0], rings[-1]):
                for i in range(segs):
                    self._seam(ring[i], ring[(i + 1) % segs])

    def glow(self, center, normal, width, height, row, up=(0, 0, 1)):
        """Strip for ChaseLights.gdshader in front of a lamp: the lamp is the middle 40 % of it.
        Rows flash one after the other; the same number flashes together."""
        uv = self.bm.loops.layers.uv.get("UVMap") or self.bm.loops.layers.uv.new("UVMap")
        n = np.array(normal, float) / np.linalg.norm(normal)
        side = np.cross(up, n)
        side /= np.linalg.norm(side)
        top = np.cross(n, side)
        c = np.array(center, float) + 0.012 * n
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        f = self.face([self.bm.verts.new(c + side * x * width / 2 + top * y * height / 2) for x, y in corners], "light")
        for loop, (x, y) in zip(f.loops, corners):
            loop[uv].uv = ((x + 1) / 2, row + 0.5 + 0.48 * y)

    def beams(self, center, radius):
        """Upright square that faces the front (-Y) around a turning light, for the four beams that ChaseLights.gdshader turns in it,
        clockwise as seen from the front."""
        uv = self.bm.loops.layers.uv.get("UVMap") or self.bm.loops.layers.uv.new("UVMap")
        corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        f = self.face([self.bm.verts.new((center[0] + x * radius, center[1], center[2] + y * radius)) for x, y in corners], "light")
        for loop, (x, y) in zip(f.loops, corners):
            loop[uv].uv = (4.5 + x / 2, 0.5 + y / 2)

    def finish(self, name, sharp_angle=38.0):
        self.bm.normal_update()  # else concave outlines are cut wrongly
        bmesh.ops.triangulate(self.bm, faces=self.bm.faces[:])
        self.bm.normal_update()
        mesh = bpy.data.meshes.new(name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.set_sharp_from_angle(angle=math.radians(sharp_angle))
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def rect(cx, cy, z, hx, hy, cut=0.0):
    """Outline for Builder.loft: a rectangle around (cx, cy) at height z, its corners cut off."""
    if not cut:
        return [(cx - hx, cy - hy, z), (cx + hx, cy - hy, z), (cx + hx, cy + hy, z), (cx - hx, cy + hy, z)]
    c = cut
    return [(cx + x, cy + y, z) for x, y in (
        (-hx + c, -hy), (hx - c, -hy), (hx, -hy + c), (hx, hy - c), (hx - c, hy), (-hx + c, hy), (-hx, hy - c), (-hx, -hy + c))]


def rect_y(cx, y, cz, hx, hz, cut=0.0):
    """The same for a stack that grows towards +Y, the front."""
    return [(2 * cx - x, y, v) for x, v, _ in rect(cx, cz, 0, hx, hz, cut)]


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def unwrap(obj, size, gap=6):
    """Unfolds along the seams and packs with one texel density for the whole model."""
    activate(obj)
    obj.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(
        rotate=True, rotate_method="ANY", shape_method="CONCAVE", margin_method="FRACTION",
        margin=gap / size,
    )
    bpy.ops.object.mode_set(mode="OBJECT")


def _bake_image(name, size):
    img = bpy.data.images.new(name, size, size, alpha=True, float_buffer=True, is_data=True)
    img.generated_color = (0, 0, 0, 0)
    return img


def bake_maps(obj, size, path, bevel=0.012, ground=True):
    """Bakes what the painter needs: part, position, normal, rounded-edge normal and occlusion."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "CUDA"
    scene.cycles.device = "GPU"
    mat = bpy.data.materials.new("bake")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    target = nt.nodes.new("ShaderNodeTexImage")
    nt.nodes.active = target
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "part"
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 16
    bev.inputs["Radius"].default_value = bevel
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.9
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    floor = None
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=20)
        floor = bpy.context.object
    activate(obj)
    maps = {}

    def run(name, samples, socket=None, normal=None):
        target.image = _bake_image(name, size)
        scene.cycles.samples = samples
        if normal is None:
            nt.links.new(socket, emit.inputs["Color"])
            nt.links.new(emit.outputs[0], out.inputs["Surface"])
            bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True)
        else:
            nt.links.new(bev.outputs[0], diff.inputs["Normal"])
            nt.links.new(diff.outputs[0], out.inputs["Surface"])
            bpy.ops.object.bake(type="NORMAL", normal_space=normal, margin=0, use_clear=True)
        buf = np.empty(size * size * 4, np.float32)
        target.image.pixels.foreach_get(buf)
        maps[name] = buf.reshape(size, size, 4)[..., :3]

    run("part", 1, attr.outputs["Color"])
    run("pos", 1, geo.outputs["Position"])
    run("nrm", 1, geo.outputs["Normal"])
    run("tan", 48, normal="TANGENT")
    run("obj", 48, normal="OBJECT")
    run("ao", 64, ao.outputs["AO"])
    if floor:
        bpy.data.objects.remove(floor)
    save_packed(
        path, part=np.rint(maps["part"][..., 0]).astype(np.uint8), pos=maps["pos"], nrm=maps["nrm"],
        tan=maps["tan"], obj=maps["obj"], ao=maps["ao"][..., 0],
    )


def save_packed(path, **arrays):
    """Like np.savez_compressed, but with the fastest level: about a quarter of np.savez's size."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as f:
        for name, data in arrays.items():
            with f.open(name + ".npy", "w", force_zip64=True) as g:
                np.lib.format.write_array(g, np.asanyarray(data))


def final_material(name, folder, emission_strength):
    """The one material of the model, as docs/model-authoring-contract.md asks for."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]

    def tex(kind, space):
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(os.path.join(folder, f"{kind}.png"))
        node.image.name = kind
        node.image.colorspace_settings.name = space
        if kind == "base":
            node.image.alpha_mode = "CHANNEL_PACKED"
        return node

    nt.links.new(tex("base", "sRGB").outputs["Color"], bsdf.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex("orm", "Non-Color").outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
    group = bpy.data.node_groups.get("glTF Material Output")
    if group is None:
        group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    occ = nt.nodes.new("ShaderNodeGroup")
    occ.node_tree = group
    nt.links.new(sep.outputs[0], occ.inputs["Occlusion"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex("normal", "Non-Color").outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs[0], bsdf.inputs["Normal"])
    nt.links.new(tex("emission", "sRGB").outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def export(objs, path, animated=False, images=True, mode="SCENE"):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", use_selection=True, export_animations=animated,
        export_animation_mode=mode, export_anim_scene_split_object=False,
        export_anim_slide_to_zero=True, export_force_sampling=True,
        export_image_format="AUTO" if images else "NONE",
    )


def game_camera(size, target=(0, 0, 0.8)):
    """Orthographic camera at the angle of scenes/hud/Camera01.tscn. size = visible height in metres."""
    from mathutils import Matrix, Vector

    cam = bpy.data.objects.new("GameCamera", bpy.data.cameras.new("GameCamera"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size
    d = Vector((0.612372, -0.612372, 0.5))
    right = Vector((0.707107, 0.707107, 0))
    up = d.cross(right)
    m = Matrix((right, up, d)).transposed().to_4x4()
    m.translation = Vector(target) + d * 60
    cam.matrix_world = m
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def show_team(name):
    """For pictures only: tints the team areas (alpha of the base texture) like the game does. Gold for GDI, red for Nod."""
    colour = (0.80, 0.02, 0.015, 1) if "nod_" in name else (0.86, 0.50, 0.06, 1)
    for mat in bpy.data.materials:
        nt = mat.node_tree
        base = nt and next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("base")), None)
        bsdf = nt and nt.nodes.get("Principled BSDF")
        if not base or not bsdf or not base.outputs["Color"].links:
            continue
        # alpha 1 = none, 0.5 = all team colour
        amount = nt.nodes.new("ShaderNodeMapRange")
        amount.inputs["From Min"].default_value, amount.inputs["From Max"].default_value = 1.0, 0.5
        tint = nt.nodes.new("ShaderNodeMix")
        tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
        nt.links.new(base.outputs["Alpha"], amount.inputs["Value"])
        nt.links.new(amount.outputs["Result"], tint.inputs["Factor"])
        nt.links.new(base.outputs["Color"], tint.inputs[6])
        tint.inputs[7].default_value = colour
        nt.links.new(tint.outputs[2], bsdf.inputs["Base Color"])


def studio(size, columns, rows, cell, out):
    """Ground, sun and game camera for a contact sheet of columns x rows views, each `size` metres wide; renders it."""
    from mathutils import Vector

    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=600)
    ground = bpy.data.materials.new("ground")
    ground.use_nodes = True
    ground.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.13, 0.085, 0.05, 1)
    bpy.context.object.data.materials.append(ground)
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 4.0
    sun.rotation_euler = (math.radians(52), 0, math.radians(-62))
    bpy.context.collection.objects.link(sun)
    scene.world = bpy.data.worlds.new("w")
    scene.world.use_nodes = True
    back = scene.world.node_tree.nodes["Background"]
    back.inputs[0].default_value, back.inputs[1].default_value = (0.55, 0.62, 0.75, 1), 0.6
    middle = Vector((0.7071, -0.7071, 0)) / 0.5 * (rows - 1) / 2 * size
    cam = game_camera(size * max(columns, rows), middle + Vector((0, 0, size * (0.36 if size < 5 else 0.18))))
    cam.location += Vector((0.612372, -0.612372, 0.5)) * 200
    cam.data.clip_end = 1000
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    scene.cycles.device = "GPU"
    scene.cycles.samples = 32
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = columns * cell, rows * cell
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)


def report(obj):
    lo = [min(v.co[i] for v in obj.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in obj.data.vertices) for i in range(3)]
    print("MODEL", obj.name, "triangles", len(obj.data.polygons),
          "from", [round(v, 2) for v in lo], "to", [round(v, 2) for v in hi])


def pipeline(mode, work, targets, size, finish=None, animated=()):
    """The steps every model goes through. targets: (build function, folder name, texture size, ground).

    shape: builds only. bake: also unfolds and bakes the maps for the painter. export: puts the painted
    textures on and writes the GLB. finish(obj, name) may add animation before the export."""
    for build, name, res, ground in targets:
        folder = os.path.join(work, name)
        os.makedirs(folder, exist_ok=True)
        blend = os.path.join(folder, "unwrapped.blend")
        if mode in ("shape", "bake"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            obj = build()
            report(obj)
            if mode == "bake":
                unwrap(obj, res)
                bpy.ops.wm.save_as_mainfile(filepath=blend)
                bake_maps(obj, res, os.path.join(folder, "maps.npz"), ground=ground)
            else:
                bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "shape.blend"))
        elif mode == "export":
            bpy.ops.wm.open_mainfile(filepath=blend)
            obj = next(o for o in bpy.data.objects if o.type == "MESH")
            mat = final_material(obj.name, folder, 2.0)
            obj.data.materials.clear()
            obj.data.materials.append(mat)
            if finish:
                finish(obj, name)
            obj.data.attributes.remove(obj.data.attributes["part"])
            export([obj], os.path.join(folder, obj.name + ".glb"), animated=name in animated)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder, "final.blend"))
