"""Builds the buildup clip of the GDI Power Plant from its finished body and turbine.

blender -b --factory-startup --python gdi_power_plant_buildup.py -- <work folder>

One skinned mesh with the body's own UV map and texture, plus the turbine, so the last frame is the
finished building. Each part hangs on one bone; what has not appeared yet is under the ground. The
order follows the 20 frames of GAPOWRMK. Run after the body and the turbine are exported.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import asset_lib as lib  # noqa: E402
from buildup_lib import Bone, disc, finish, load, mix, ramp, rig, rise  # noqa: E402
from gdi_power_plant_spec import BODY_PARTS, CONE_BOTTOM, CONE_SEAMS, CONE_TOP, D, LID_HEIGHT  # noqa: E402

SPRITE_FRAMES = 20
SECONDS = 3.6  # BuildupTime=.06 minutes in rules.ini
SECTORS = 8
BASES = {"tower": (-D, D), "right": (D, D), "left": (-D, -D), "front": (D, -D)}
HINGE = Vector((-0.55, D, 0.10))
COLLAR_TOP = 1.08


def telescope(height):
    """The chimney comes out of the collar top first. All plates arrive together."""

    def pose(f):
        left = (CONE_TOP[1] - COLLAR_TOP) * (1 - ramp(f, 11.4, 17.6, "smooth"))
        down = min(left, height)
        s = 1 - 0.2 * down / height
        # Before that the stack waits lower, inside the foot.
        return (0, 0, -down - 1.2 * (1 - ramp(f, 9.5, 11.4))), 0, (s, s, 1)

    return pose


def foot(f):
    s = mix(0.35, 1, ramp(f, 1, 2.6))
    return (0, 0, 0), 0, (s, s, mix(0.03, 1, ramp(f, 1.2, 6.5, "smooth")))


def arm(f):
    """The passage with the ring of the first turbine comes up folded and swings down."""
    angle = -96 * (1 - ramp(f, 5.2, 10, "smooth"))
    return (0, 0, -2.75 * (1 - ramp(f, 1.0, 5.4, "smooth"))), math.radians(angle), (1, 1, 1)


def bones():
    x, y = BASES["tower"]
    out = {
        "plaza": Bone((0, 0, 0), disc(1.0, 2.2)),
        "foot": Bone((x, y, 0), foot),
        "arm": Bone(HINGE, arm),
        "collar": Bone((x, y, 0), rise(1.15, 4.5, 8.6)),
        "bracket": Bone((x, y, 0), rise(1.15, 7.6, 10.4, 0.7, 9.4)),
        "hub": Bone((0, 0, 0), rise(0.45, 8.0, 10.8, 0.75)),
        "dome": Bone((0, 0, 0.2), rise(0.5, 17.4, 19.4, 0.5)),
        "cabinet": Bone((-1.22, 0.06, 0), rise(0.6, 5.5, 8.4)),
        "feed": Bone((-1.7, 0.6, 0), rise(1.2, 8.4, 11.2)),
        "turbine": Bone((D, D, LID_HEIGHT), rise(1.5, 11.0, 16.4, 0.86, 15.2)),
    }
    heights = [CONE_BOTTOM[1], *CONE_SEAMS, CONE_TOP[1]]
    for i, top in enumerate(heights[1:]):
        out[f"cone_{i}"] = Bone((x, y, 0), telescope(top - COLLAR_TOP))
    for base, late in (("left", 0.0), ("front", 0.7)):
        x, y = BASES[base]
        out[f"pad_{base}"] = Bone((x, y, 0), disc(3.0 + late, 4.4 + late))
        out[f"lid_{base}"] = Bone((x, y, LID_HEIGHT), rise(0.95, 16.0 + late, 19.2 + late, 0.86, 18.4 + late))
        for i in range(SECTORS):
            begin = 11.6 + late + 0.52 * i
            out[f"wall_{base}_{i}"] = Bone((x, y, 0), rise(0.52, begin, begin + 1.7, 0.94))
    return out


def bone_of(part, c):
    """Bone for a face of the body with its centre at c."""
    near = min(BASES, key=lambda n: (c.x - BASES[n][0]) ** 2 + (c.y - BASES[n][1]) ** 2)
    r = math.hypot(c.x - BASES[near][0], c.y - BASES[near][1])
    if part in ("cone", "cone_inside"):
        z = max(c.z, CONE_BOTTOM[1] + 1e-3)
        return f"cone_{sum(z > s for s in CONE_SEAMS)}"
    if part in ("plaza", "hub", "dome", "collar", "cabinet"):
        return part
    if part in ("bracket", "insulator"):
        return "bracket"
    if part == "cable":
        return "hub"
    if part == "pipe":
        return "feed" if c.x < -1.3 and c.y > 0.3 else "hub"
    if part == "roof":
        return "cabinet" if c.x < -0.9 and c.y < 0.5 else "arm"
    if part == "ledge" or (part == "concrete" and near == "tower" and r > 0.5 and abs(r - (0.86 - 0.533 * c.z)) < 0.03):
        return "foot"
    if part in ("rim", "lid"):
        return "turbine" if near == "right" else f"lid_{near}"
    if near in ("left", "front"):
        a = math.degrees(math.atan2(c.y - BASES[near][1], c.x - BASES[near][0]))
        # The sweep starts at the far left corner and runs along the back, as in the sprite.
        return f"wall_{near}_{int(((170 - a) % 360) // (360 / SECTORS))}"
    return "arm"


def cut_body(blend):
    """Splits the body into its moving parts and adds what only the open building shows."""
    mesh = load(blend).data
    keep = mesh.attributes.new("normal0", "FLOAT_VECTOR", "CORNER")
    keep.data.foreach_set("vector", np.array([n.vector for n in mesh.corner_normals], np.float32).ravel())
    bm = bmesh.new()
    bm.from_mesh(mesh)
    part, uv = bm.faces.layers.int["part"], bm.loops.layers.uv.active
    normal = bm.loops.layers.float_vector["normal0"]
    names = {i + 1: n for i, n in enumerate(BODY_PARTS)}
    for z in CONE_SEAMS:
        faces = [f for f in bm.faces if names[f[part]] in ("cone", "cone_inside")]
        geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, 1), dist=1e-5)
    group = bm.faces.layers.int.new("bone")
    order = list(bones())
    for f in bm.faces:
        f[group] = order.index(bone_of(names[f[part]], f.calc_center_median()))

    def add(points, uvs, n, bone):
        f = bm.faces.new([bm.verts.new(p) for p in points])
        f.smooth = True
        f[group] = order.index(bone)
        for loop, w in zip(f.loops, uvs):
            loop[uv].uv, loop[normal] = w, n

    # The inside of the round walls, with the paint of the outside.
    for f in list(bm.faces):
        bone = order[f[group]]
        c = f.calc_center_median()
        ring = bone == "arm" and names[f[part]] == "concrete" and c.x > 0.4 and math.hypot(c.x - D, c.y - D) > 0.6
        if bone.startswith("wall_") or bone in ("foot", "collar") or ring:
            loops = list(f.loops)[::-1]
            middle = Vector((*min(BASES.values(), key=lambda q: math.hypot(c.x - q[0], c.y - q[1])), 0))
            points = [lp.vert.co for lp in loops]
            # A little smaller than the outside, so that the two never fight for a pixel.
            points = [Vector((*(middle + (p - middle) * 0.975).xy, p.z)) for p in points]
            g = bm.faces.new([bm.verts.new(p) for p in points])
            g.smooth = True
            g[group], g[part] = f[group], f[part]
            for new, old in zip(g.loops, loops):
                new[uv].uv, new[normal] = old[uv].uv, -old[normal]
    # Floors of the round bases, with the paint of an open spot of the plaza.
    top = [f for f in bm.faces if names.get(f[part]) == "plaza" and f.normal.z > 0.9][0]
    a, b, c = (lp.vert.co.xy.to_3d() for lp in list(top.loops)[:3])
    ua, ub, uc = (lp[uv].uv.copy() for lp in list(top.loops)[:3])
    inv = Matrix(((b.x - a.x, c.x - a.x), (b.y - a.y, c.y - a.y))).inverted()

    def paint(x, y):
        k = inv @ Vector((x - a.x, y - a.y))
        return ua + (ub - ua) * k.x + (uc - ua) * k.y

    n = 20
    for base, bone in (("left", "pad_left"), ("front", "pad_front"), ("right", "arm"), ("tower", "foot")):
        cx, cy = BASES[base]
        ring = [(0.84 * math.cos(math.tau * i / n), 0.84 * math.sin(math.tau * i / n)) for i in range(n)]
        for i in range(n):
            tri = [(0, 0), ring[i], ring[(i + 1) % n]]
            # The underside of the ring faces the player while it stands up. Its normal leans to the sun.
            for up in (1, -1) if base == "right" else (1,):
                pts = tri if up == 1 else tri[::-1]
                add([(cx + x, cy + y, 0.025) for x, y in pts], [paint(x * 0.27, y * 0.27 - 0.72) for x, y in pts],
                    Vector((0, 0, 1)) if up == 1 else Vector((0.6, -0.6, -0.5)).normalized(), bone)
    out = bpy.data.meshes.new("gdi_power_plant_buildup")
    # Every part needs its own vertices.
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
    turbine = load(os.path.join(work, "turbine", "final.blend"))
    turbine.data.transform(Matrix.Translation((D, D, LID_HEIGHT)))
    turbine.name = "turbine"
    for name in list(turbine.vertex_groups):
        turbine.vertex_groups.remove(name)
    turbine.vertex_groups.new(name="turbine").add(range(len(turbine.data.vertices)), 1.0, "REPLACE")
    for o in list(bpy.data.objects):
        if o not in (body, turbine):
            bpy.data.objects.remove(o)
    arm_obj = rig([body, turbine], bones(), SPRITE_FRAMES, SECONDS)
    for obj, folder in ((body, "body"), (turbine, "turbine")):
        obj.data.materials.clear()
        obj.data.materials.append(lib.final_material(obj.name, os.path.join(work, folder), 2.0))
        print("MODEL", obj.name, "triangles", len(obj.data.polygons), "bones", len(arm_obj.pose.bones))
    lib.export([arm_obj, body, turbine], os.path.join(work, "gdi_power_plant_buildup.glb"), animated=True,
               images=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(work, "buildup.blend"))


main()
