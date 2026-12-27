"""Nod Tiberium Silo (GASILO), 2x2 cells: five Z-shaped claws hold a see-through dome on a round concrete foot, with an
outlet box, its hoses and three riser pipes on the player's side. Under the dome lies a dark basin.

After the original sprite; the claws follow Rewire's model. The dome ("glass") and what is in it ("fill") are models of
their own: "glass" has a transparent material, "fill" is moved by a clip "fill" of one second that is not played but set, as in
gdi_silo: its position in seconds is the level, 0 empty, 1 full. Here a heap grows until it fills the dome. See own_exports()."""
import math
import random
import sys

from buildup_poses import Bone, disc, late, ramp
from gdi_component_tower import concrete, dirt, grooves, prune, solid, torn, wounds

NAME = "nod_silo"
FOLDER, ART = "structures/nod", "structures/nod/nod_silo_art.tres"
SIZE = {"": 1024, "damaged": 1024, "glass": 512, "glass_damaged": 512, "fill": 512}
VARIANTS = ("", "damaged", "glass", "glass_damaged", "fill")
PARTS = ["foot", "slab", "neck", "steel", "dark", "glass", "team", "hub", "box", "hose", "lamp", "basin", "shard", "torn", "mass", "crystal"]
BEVEL = 0.012
# All five lamps flash together: white, blue, gone. 16 frames of two ticks.
CHASE = {"seconds": 32 / 15, "steps": 12, "row_delay": 0, "warm": (0.8, 0.8, 0.8), "pale": (0.75, 0.75, 1.0), "flare": (0.55, 0.55, 1.0), "deep": (0.3, 0.3, 1.0)}

MIDDLE = (-0.10, 0.10, 0.0)
CLAWS = {"right": 3, "back right": 69, "back": 138, "left": 226, "front": 291}
# Side view of a claw as (distance from the middle, height), counter-clockwise: a plain, solid Z. The arm runs straight from
# the hub to the horn, the middle stroke comes back to the foot, the blade stands on the ground.
CLAW = [(0.13, 0.955), (0.55, 0.905), (0.95, 0.795), (1.33, 0.60), (1.17, 0.36), (1.50, 0.0), (2.09, 0.0), (2.10, 0.035),
        (1.53, 0.60), (1.75, 0.84), (1.72, 0.90), (0.50, 1.020), (0.13, 1.035)]
WIDTH = [(0.0, 0.050), (0.9, 0.062), (1.25, 0.092), (1.6, 0.085), (2.1, 0.030)]
LAMP = (1.67, 0.885)
DOME = [(1.27, 0.565, "glass"), (1.17, 0.680, "glass"), (0.93, 0.788, "glass"), (0.58, 0.882, "glass"), (0.20, 0.935, "glass")]
# Bottom of the contents: the floor of the basin.
FLOOR = 0.485


def shrink(line, d):
    """The outline moved inwards by d."""
    out = []
    n = len(line)
    for i in range(n):
        (x0, y0), (x, y), (x1, y1) = line[i - 1], line[i], line[(i + 1) % n]
        a, c = math.hypot(x - x0, y - y0), math.hypot(x1 - x, y1 - y)
        nx, ny = -(y - y0) / a - (y1 - y) / c, (x - x0) / a + (x1 - x) / c
        k = min(1.6, 2 / max(nx * nx + ny * ny, 1e-6))
        out.append((x + nx * k * d, y + ny * k * d))
    return out


def blade(b, line, part="team", cut=0.022):
    """Plate standing on the X axis with bevelled edges; WIDTH says how thick it is along the way."""
    import numpy as np

    far, wide = zip(*WIDTH)
    small = shrink(line, cut)

    def ring(points, side, less):
        return [(x, side * (float(np.interp(x, far, wide)) - less), z) for x, z in points]

    with solid(b):
        b.loft([ring(small, 1, 0), ring(line, 1, cut), ring(line, -1, cut), ring(small, -1, 0)], part)


def hole(b, parts, center, radius, inward, seed=1, fine=0.09, edge="torn", stretch=(1, 1, 1)):
    """Breaks an opening with a ragged, thick edge into every face of these parts around `center`.
    inward: where the thickness of the shell goes. Something dark has to be behind it."""
    import bmesh
    from mathutils import Vector

    bm, rng, c = b.bm, random.Random(seed), Vector(center)
    ids = {b.ids[p] for p in parts.split()}
    far = lambda p: Vector((q / s for q, s in zip(p - c, stretch))).length / radius  # noqa: E731

    def touched():
        def near(f):
            if f[b.part] not in ids:
                return False
            tri = [v.co for v in f.verts]
            from mathutils.geometry import closest_point_on_tri

            return any(far(closest_point_on_tri(c, tri[0], tri[i], tri[i + 1])) < 1.3 for i in range(1, len(tri) - 1))

        return [f for f in bm.faces if near(f)]

    bm.normal_update()
    bmesh.ops.triangulate(bm, faces=touched())
    for _ in range(7):
        long = [e for e in {e for f in touched() for e in f.edges} if e.calc_length() > fine * 1.5]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3 and f[b.part] in ids and far(f.calc_center_median()) < 3])
    wild = {}

    def ragged(p):
        d = p - c
        key = round(math.atan2(d.x + d.z * 0.7, d.y) * 3)
        return 0.78 + 0.34 * wild.setdefault(key, rng.random())

    gone = [f for f in bm.faces if f[b.part] in ids and far(f.calc_center_median()) < ragged(f.calc_center_median())]
    lost = set(gone)
    rim = [e for f in gone for e in f.edges if any(g not in lost for g in e.link_faces)]
    pairs = []
    for e in rim:
        g = next(g for g in e.link_faces if g not in lost)
        loop = next(x for x in g.loops if x.edge == e)
        pairs.append((loop.vert, loop.link_loop_next.vert, g))
        e.seam = True
    bone = {g: g[b._bone] for _, _, g in pairs} if b.bones else {}
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    down, low = Vector(inward), {}
    for v in {v for p in pairs for v in p[:2]}:
        v.co += Vector([rng.uniform(-0.16, 0.16) * fine for _ in range(3)])
        low[v] = bm.verts.new(v.co + down * rng.uniform(0.8, 1.2))
    for v0, v1, g in pairs:
        f = b.face((v1, v0, low[v0], low[v1]), edge)
        if bone:
            f[b._bone] = bone[g]
    # A fresh copy without gaps: new parts must land behind the old ones, at() and solid() count on it.
    b.bm = bm.copy()
    bm.free()
    b.part = b.bm.faces.layers.int["part"]
    if b.bones:
        b._bone = b.bm.faces.layers.int["bone"]


def outlet(b, damaged):
    """Box at the foot towards the player, its grille and the hoses that go into the ground."""
    b.bone = "box"
    with b.at(rot=(0, 0, -45)):
        b.loft([[(1.05, -0.33, 0.03), (1.74, -0.33, 0.03), (1.74, 0.33, 0.03), (1.05, 0.33, 0.03)], [(1.05, -0.33, 0.12), (1.74, -0.33, 0.12), (1.74, 0.33, 0.12), (1.05, 0.33, 0.12)],
                [(1.05, -0.29, 0.40), (1.55, -0.29, 0.40), (1.55, 0.29, 0.40), (1.05, 0.29, 0.40)], [(1.05, -0.26, 0.43), (1.52, -0.26, 0.43), (1.52, 0.26, 0.43), (1.05, 0.26, 0.43)]], "box", floor=False)
        for y in (-0.255, -0.128, 0, 0.128, 0.255):
            b.beam((1.735, y, 0.10), (1.545, y, 0.425), 0.040, 0.050, "steel")
        b.box((2.13, 0, 0.045), (0.34, 0.50, 0.06), "box", taper=0.02)
        for y in (-0.16, 0, 0.16):
            if damaged and y > 0:
                b.tube([(1.66, y, 0.20), (1.80, y, 0.21), (1.88, y + 0.02, 0.24), (1.93, y + 0.05, 0.31)], 0.052, 7, "hose", cap=True)
                b.tube([(2.12, y, 0.02), (2.11, y, 0.10), (2.10, y + 0.02, 0.13)], 0.052, 7, "hose", cap=True)
                continue
            b.tube([(1.66, y, 0.20), (1.80, y, 0.21), (1.96, y, 0.20), (2.08, y, 0.14), (2.12, y, 0.04)], 0.052, 7, "hose")
            b.lathe((2.12, y, 0), [(0.075, 0.06, "steel"), (0.075, 0.095, "steel"), (0.045, 0.10, "steel")], 8)


def place(a, r, z):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z


HOLES = ((-46, 1.02, 0.752, 0.25), (-113, 1.07, 0.725, 0.21))  # in the damaged dome: angle, distance, height, size


def glass(b, damaged):
    with b.at(loc=MIDDLE):
        b.lathe((0, 0, 0), DOME, 30)
        if damaged:
            for (a, r, z, size), seed in zip(HOLES, (3, 8)):
                hole(b, "glass", place(a, r, z), size, (0, 0, -0.03), seed, 0.10, "glass")


def heap(r):
    """Height of the contents over FLOOR when the silo is full: a little below the glass."""
    line = [(z - FLOOR, q) for q, z, _ in DOME]
    for (z0, r0), (z1, r1) in zip(line, line[1:]):
        if r1 <= r <= r0:
            return z0 + (z1 - z0) * (r0 - r) / (r0 - r1)
    return line[-1][0]


def fill(b):
    """Raw Tiberium: a rough heap with big crystals lying and standing in it."""
    from mathutils import Vector

    rng = random.Random(11)
    n = 22
    b.bone = "heap"
    with b.at(loc=(MIDDLE[0], MIDDLE[1], FLOOR)):
        rings = []
        for r, full in ((1.150, 0.0), (1.06, 0.56), (0.86, 0.74), (0.58, 0.84), (0.30, 0.88)):
            row = []
            for i in range(n):
                a = math.tau * (i + rng.uniform(-0.22, 0.22) * (full > 0)) / n
                q = r * (rng.uniform(0.96, 1.03) if full else 1)
                row.append(b.bm.verts.new((q * math.cos(a), q * math.sin(a), heap(q) * full * rng.uniform(0.80, 1.0))))
            rings.append(row)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                b.face((lo[i], lo[j], hi[j]), "mass")
                b.face((lo[i], hi[j], hi[i]), "mass")
        top = b.bm.verts.new((0, 0, heap(0.2) * 0.86))
        for i in range(n):
            b.face((rings[-1][i], rings[-1][(i + 1) % n], top), "mass")
        b._seam(rings[0][0], rings[1][0])
        for r, count in ((0.99, 19), (0.74, 14), (0.44, 8)):
            for i in range(count):
                q, a = r * rng.uniform(0.93, 1.06), 360 * (i + rng.uniform(-0.25, 0.25)) / count + 40 * r
                base = Vector(place(a, q, heap(q) * 0.62))
                thick, long = rng.uniform(0.050, 0.092), rng.uniform(0.26, 0.42)
                way, tilt = math.radians(a + rng.uniform(-100, 100)), math.radians(rng.uniform(38, 68))
                d = Vector((math.cos(way) * math.sin(tilt), math.sin(way) * math.sin(tilt), math.cos(tilt)))
                side = d.orthogonal().normalized()
                other = d.cross(side)
                turn = rng.uniform(0, math.tau)

                def crystal(long):
                    ring = lambda c, w: [c + (side * math.cos(turn + math.tau * k / 6) + other * math.sin(turn + math.tau * k / 6)) * w for k in range(6)]  # noqa: B023, E731
                    return ring(base, thick), ring(base + d * long * 0.66, thick * 0.88), base + d * long  # noqa: B023

                # Shorter until all of it stays below the glass.
                while long > 0.08 and any(math.hypot(v.x, v.y) > 1.12 or v.z > heap(math.hypot(v.x, v.y)) - 0.018 for v in (*crystal(long)[1], crystal(long)[2])):
                    long *= 0.92
                if long < 0.12:
                    continue
                low, high, tip = crystal(long)
                low, high, tip = [b.bm.verts.new(v) for v in low], [b.bm.verts.new(v) for v in high], b.bm.verts.new(tip)
                for k in range(6):
                    j = (k + 1) % 6
                    b.face((low[k], low[j], high[j], high[k]), "crystal")
                    b.face((high[k], high[j], tip), "crystal")
                b._seam(low[0], high[0])
        prune(b, ("mass",))


def shape(b, variant):
    damaged = variant == "damaged"
    if variant.startswith("glass"):
        glass(b, variant == "glass_damaged")
        return
    if variant == "fill":
        fill(b)
        return
    b.bone = "slab"
    with b.at(loc=MIDDLE):
        b.lathe((0, 0, 0), [(1.64, 0.0, "slab"), (1.64, 0.030, "slab"), (1.62, 0.045, "slab"), (1.30, 0.045, "slab")], 20)
        b.bone = "foot"
        b.lathe((0, 0, 0), [(1.46, 0.04, "foot"), (1.44, 0.10, "foot"), (1.14, 0.40, "foot"), (1.10, 0.42, "neck"), (1.08, 0.50, "neck")], 40)
        b.bone = "pan"
        b.lathe((0, 0, 0), [(1.02, 0.44, "dark"), (1.20, 0.49, "dark"), (1.305, 0.53, "neck"), (1.315, 0.560, "neck"), (1.27, 0.585, "neck"), (1.225, 0.580, "neck")], 40)
        # The basin under the glass, a funnel to the outlet.
        b.lathe((0, 0, 0), [(1.238, 0.578, "basin"), (1.150, 0.485, "basin"), (0.30, 0.485, "basin"), (0.26, 0.38, "basin"), (0.0, 0.38, "basin")], 20)
        b.lathe((0, 0, 0), [(0.215, 0.92, "hub"), (0.215, 1.045, "hub"), (0.185, 1.065, "hub"), (0.10, 1.065, "hub"), (0.085, 1.045, "dark"), (0.0, 1.045, "dark")], 16)
        # Riser pipes up the foot.
        b.bone = "box"
        for i, a in enumerate((-20.5, -14, -7.5)):
            with b.at(rot=(0, 0, a)):
                top = 0.24 if damaged and i == 2 else 0.42
                b.tube([(1.56, 0, 0.03), (1.55, 0, 0.085), (1.50, 0, 0.13), (1.50 - (top - 0.13) * 0.98, 0, top)], 0.036, 7, "steel", cap=damaged)
                b.beam((1.38, -0.07, 0.255), (1.38, 0.07, 0.255), 0.055, 0.03, "dark")
        outlet(b, damaged)
        for name, turn in CLAWS.items():
            b.bone = f"claw {name}"
            with b.at(rot=(0, 0, turn)):
                claw(b, name if damaged else "")
        if damaged:
            debris(b)
    prune(b, ("slab", "foot", "basin"))
    quarter(b, "slab foot neck dark basin")


def quarter(b, parts):
    """More seams on wide round parts, every quarter turn: their pieces pack much better into the texture."""
    ids = {b.ids[p] for p in parts.split()}
    for e in b.bm.edges:
        u, v = ((q.co.x - MIDDLE[0], q.co.y - MIDDLE[1]) for q in e.verts)
        if min(math.hypot(*u), math.hypot(*v)) < 0.05 or e.link_faces[0][b.part] not in ids:
            continue
        a, c = (math.degrees(math.atan2(w[1], w[0])) for w in (u, v))
        if abs((a - 45 + 45) % 90 - 45) < 0.5 and abs((c - 45 + 45) % 90 - 45) < 0.5:
            e.seam = True


def claw(b, broken):
    if broken == "right":
        # The arm snapped: a stump at the hub, and the blade still stands.
        blade(b, [(0.13, 0.955), (0.38, 0.93), (0.43, 0.965), (0.40, 0.985), (0.47, 1.01), (0.13, 1.035)])
        blade(b, [(1.17, 0.36), (1.50, 0.0), (2.09, 0.0), (2.10, 0.035), (1.60, 0.53), (1.52, 0.50), (1.47, 0.58), (1.38, 0.50), (1.30, 0.53)])
        return
    if broken == "left":
        blade(b, CLAW[:5] + [(1.47, 0.03), (1.52, 0.17), (1.62, 0.15), (1.63, 0.29), (1.76, 0.37)] + CLAW[8:])
    else:
        blade(b, CLAW)
    b.lathe((LAMP[0], 0, LAMP[1] - 0.02), [(0.036, 0.0, "lamp"), (0.032, 0.040, "lamp"), (0.0, 0.055, "lamp")], 6)


def debris(b):
    b.bone = "slab"
    # The rest of the arm lies in front of the foot.
    with b.at(loc=(1.66, -0.78, 0.10), rot=(90, 0, -28)):
        with b.at(loc=(-1.0, 0, -0.86)):
            blade(b, [(0.72, 0.80), (0.95, 0.795), (1.22, 0.70), (1.26, 0.80), (1.20, 0.90), (0.95, 0.94), (0.78, 0.96)])
    for x, y, s, yaw, part in ((-1.52, -1.02, 0.10, 20, "team"), (-1.36, -1.26, 0.07, 65, "team"), (-1.62, -0.78, 0.06, 40, "team"), (1.52, -1.02, 0.07, 10, "steel"), (0.62, -1.58, 0.08, 40, "shard"), (0.42, -1.66, 0.05, 15, "shard")):
        b.box((x, y, 0.03 + s * 0.25), (s, s * 0.8, s * 0.6), part, yaw=yaw, taper=s * 0.16)


def lights(b, damaged):
    for name, turn in CLAWS.items():
        if damaged and name == "right":
            continue
        a = math.radians(turn)
        x, y, z = MIDDLE[0] + LAMP[0] * math.cos(a), MIDDLE[1] + LAMP[0] * math.sin(a), LAMP[1] + 0.02
        b.glow((x + 0.045, y - 0.045, z + 0.035), (0.612, -0.612, 0.5), 0.30, 0.26, 0)


def buildup():
    """The dome comes first, then the foot lifts it; the claws swing around from the first one, last the pipes."""
    x, y, _ = MIDDLE

    def dome(f):
        s = max(0.05, ramp(f, 1, 4.0, "smooth"))
        return (0, 0, -0.42 * (1 - ramp(f, 4.0, 6.5, "smooth"))), 0, (s, s, 1)

    def swing(start, turn):
        first = CLAWS["back right"]
        way = (turn - first) % 360

        def pose(f):
            if f < start:
                return (0, 0, -30.0), 0, (1, 1, 1)
            up = 0 if start > 5 else -0.42 * (1 - ramp(f, 4.0, 6.5, "smooth"))
            grown = ramp(f, start, start + 1.6)
            return (0, 0, up), -math.radians(way * (1 - ramp(f, start, start + 2.4, "smooth"))) if start > 5 else 0, (max(0.1, grown),) * 3 if start < 5 else (1, 1, 1)

        return pose

    table = {"slab": Bone((x, y, 0), disc(5, 7)), "foot": Bone((x, y, 0), late(0.45, 4.0, 6.5)), "pan": Bone((x, y, 0), dome),
             "box": Bone((x, y, 0), late(0.46, 13.2, 16.5))}
    for name, start in (("back right", 1.6), ("back", 6.8), ("left", 8.2), ("front", 9.8), ("right", 11.4)):
        table[f"claw {name}"] = Bone((x, y, 0), swing(start, CLAWS[name]), axis="Z")
    return 19, table


# --- Materials of the two see-through parts. The painter and the exporter know only opaque ones.

CLEAREST, DENSEST = 0.13, 0.95  # opacity of the glass where t.team is 1 and 0


def own_exports():
    """Only inside Blender: "glass" gets a blended material whose opacity is the alpha of its base texture."""
    import asset_lib

    opaque = asset_lib.final_material

    def final_material(name, folder, strength):
        mat = opaque(name, folder, strength)
        if name.startswith(f"{NAME}_glass"):
            nt = mat.node_tree
            base = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image.name.startswith("base"))
            base.image.name = "glass_colour"  # else the previews would tint it as team colour
            base.image.alpha_mode = "STRAIGHT"
            nt.links.new(base.outputs["Alpha"], nt.nodes["Principled BSDF"].inputs["Alpha"])
            mat.surface_render_method = "BLENDED"
        return mat

    asset_lib.final_material = final_material


if "bpy" in sys.modules:
    own_exports()
# They stand in the art file beside the lamps and need no power. "fill" grows from the bottom of the basin.
LEVELS = {"heap": (None, (MIDDLE[0], MIDDLE[1], FLOOR))}, {"fill": (1.0, lambda t: {"heap": ((0, 0, 0), (0, 0, 0), (max(t, 0.001),) * 3)})}
LOOPS = {"glass": (None, None, "ACTIVE", False), "glass_damaged": (None, None), "fill": (*LEVELS, "ACTIVE", False)}
# Until the game sets the level (#439) the clip runs once and stays at its end: full.
CLIP_DATA = {"fill": {"clip_name": "fill", "loop": False}}
NEXT_ROLE = {"fill": "FILL"}


def hull(t, sel, colour, grime=1.0):
    """Nod's worn dark steel, as on the War Factory: soft tones, brown runs, paler edges."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    q = t.p[sel]
    fine, runs = noise(q, 24, 3, 2), noise(q, (6, 6, 0.9), 4, 3)
    c = mix(colour * 0.80, colour * 1.22, noise(q, 1.7, 5, 1))
    c = mix(c, rgb(88, 74, 46), 0.45 * grime * step(0.52, 0.72, noise(q, (3.0, 3.0, 1.0), 4, 4)))
    c = mix(c, colour * 0.45, 0.50 * step(0.56, 0.74, runs))
    c = mix(c, colour * 0.45, 0.55 * step(0.55, 0.15, t.ao[sel]))
    c = mix(c, np.minimum(colour * 2.1, 1), 0.60 * t.edge[sel] * step(0.38, 0.6, fine))
    t.col[sel] = c * (0.88 + 0.24 * fine)[:, None]
    t.rough[sel] = 0.62 + 0.25 * (runs - 0.5)
    t.metal[sel] = 0.3
    t.h[sel] += 0.0015 * fine


def paint_glass(t, variant):
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p
    x, y = p[:, 0] - MIDDLE[0], p[:, 1] - MIDDLE[1]
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    t.ao[:] = 1
    t.col[:] = mix(rgb(120, 140, 184), rgb(74, 86, 120), step(0.95, 1.24, r))
    # How dense: a faint veil, more of it at the rim, where one looks through the glass at a flat angle.
    dense = 0.02 + 0.30 * step(1.00, 1.26, r) + 0.12 * step(0.34, 0.22, r)
    # Reflections of the sky, one or two in each field, as in the sprite; soft at the sides.
    for at, wide, r0, r1 in ((-108, 4.5, 0.72, 1.08), (-98, 2.0, 0.80, 1.00), (-50, 3.6, 0.55, 0.80), (-32, 4.5, 0.66, 0.98), (-22, 2.0, 0.74, 0.90), (32, 3.5, 0.76, 1.05), (-160, 4.0, 0.76, 1.05)):
        off = np.abs(a - at - 14 * (r - r0)) / wide
        shine = step(1.0, 0.2, off) * step(r0, r0 + 0.10, r) * step(r1, r1 - 0.10, r)
        t.col[:] = mix(t.col, rgb(214, 220, 240), 0.9 * shine)
        dense = np.maximum(dense, 0.62 * shine)
    t.rough[:], t.metal[:] = 0.12, 0.0
    if variant == "glass_damaged":
        near = np.min([np.hypot(x - q * math.cos(math.radians(c)), y - q * math.sin(math.radians(c))) - size for c, q, _, size in HOLES], axis=0)
        # Cracks run out from each hole and thin away; white like broken glass.
        crack = np.zeros(len(p))
        rng = random.Random(6)
        for c, q, _, size in HOLES:
            u, v = x - q * math.cos(math.radians(c)), y - q * math.sin(math.radians(c))
            far, way = np.hypot(u, v), np.degrees(np.arctan2(v, u))
            for i in range(9):
                turn, long = 40 * i + rng.uniform(-14, 14), size + rng.uniform(0.12, 0.42)
                # Straight pieces with kinks, not waves.
                bend = 13 * (np.abs((far * 3.4 + 0.37 * i) % 1 - 0.5) - 0.25)
                off = np.abs((way - turn - bend + 180) % 360 - 180) * math.pi / 180 * far
                crack = np.maximum(crack, step(0.011, 0.004, off) * (far < long))
        edge = step(0.10, 0.0, near + 0.04 * (noise(p, 9, 3, 4) - 0.5))
        t.col[:] = mix(t.col, rgb(206, 214, 230), np.maximum(crack, 0.5 * edge))
        dense = np.maximum(dense, np.maximum(0.85 * crack, 0.30 * edge))
    t.team[:] = 1 - np.clip(dense, 0, 1)

    def save(size, **more):
        """The usual files, then the opacity put into the alpha of the base texture."""
        from PIL import Image

        type(t).save(t, size, **more)
        path = f"{t.folder}/base.png"
        im = np.asarray(Image.open(path)).astype(np.float32)
        im[..., 3] = 255 * (CLEAREST + (DENSEST - CLEAREST) * np.clip(im[..., 3] / 127.5 - 1, 0, 1))
        Image.fromarray(np.rint(im).astype(np.uint8)).save(path, optimize=True)

    t.save = save


def paint_fill(t):
    """Raw Tiberium in one calm green, as in gdi_silo but lighter, because the glass here is darker. Light and shade come
    from the scene; nothing glows."""
    import numpy as np
    from paint_lib import mix, noise, rgb, step

    p = t.p
    t.ao[:] = np.maximum(t.ao, 0.40)
    s = t["mass"]
    lumps, fine = noise(p[s], 9, 3, 3), noise(p[s], 30, 3, 4)
    t.col[s] = mix(rgb(46, 98, 38), rgb(94, 154, 64), step(0.32, 0.74, lumps)) * (0.66 + 0.66 * fine)[:, None]
    t.col[s] = mix(t.col[s], rgb(26, 60, 24), 0.6 * step(0.95, 0.55, t.ao[s]))
    s = t["crystal"]
    t.col[s] = mix(rgb(84, 146, 60), rgb(128, 184, 88), noise(p[s], 7, 3, 9)) * (0.86 + 0.28 * noise(p[s], 34, 3, 10))[:, None]
    t.col[s] *= (0.72 + 0.28 * step(0.45, 0.90, t.ao[s]))[:, None]
    t.glow[:] = 0
    t.rough[:], t.metal[:] = 0.50, 0.0
    t.rough[s] = 0.34
    t.h[:] += 0.004 * noise(p, 30, 3, 6)


def paint(t, variant):
    import numpy as np
    from paint_lib import line, metal, mix, noise, rgb, step, team_paint

    if variant.startswith("glass"):
        paint_glass(t, variant)
        return
    if variant == "fill":
        paint_fill(t)
        return
    p, n = t.p, t.n
    x, y, z = p[:, 0] - MIDDLE[0], p[:, 1] - MIDDLE[1], p[:, 2]
    r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x))
    # The slab lies bare for a while during the buildup.
    s = t["slab"]
    t.ao[s] = np.maximum(t.ao[s], 0.55 * step(1.52, 1.44, r[s]))
    concrete(t, s)
    t.col[s] *= rgb(196, 196, 204)
    s = t["foot"]
    concrete(t, s, 0.6)
    t.col[s] *= rgb(140, 141, 150)
    # Dark runs from under the neck, and one seam between the cast sections, under each claw.
    streak = noise(np.stack([x / np.maximum(r, 0.1) * 9, y / np.maximum(r, 0.1) * 9, z * 0.8], 1).astype(np.float32), 1.0, 4, 3)
    t.col[s] = mix(t.col[s], rgb(34, 32, 30), 0.55 * step(0.52, 0.74, streak[s]) * step(0.08, 0.36, z[s]))
    seam = np.min([np.abs((a[s] - c + 180) % 360 - 180) for c in (-39 - 60, -45 - 78, 36, 103, 180)], axis=0) * np.pi / 180 * r[s]
    grooves(t, s, step(0.012, 0.005, seam) * (z[s] > 0.10), 0.5, 0.004)
    hull(t, t["neck"], rgb(56, 56, 62), 0.6)
    metal(t, t["dark"], rgb(26, 26, 30), 0.6, 0.6, 0.5)
    metal(t, t["steel"], rgb(128, 130, 140), 1.0, 0.45, 0.6)
    hull(t, t["hub"], rgb(62, 62, 68), 0.5)
    hull(t, t["box"], rgb(66, 66, 71), 0.8)
    metal(t, t["hose"], rgb(40, 40, 45), 0.6, 0.6, 0.3)
    team_paint(t, t["team"], 0.86, 0.68)
    # Between the neck and the foot: a band of slots.
    s = t["neck"] & (z < 0.52) & (r < 1.13)
    grooves(t, s, step(0.3, 0.5, np.abs((a[s] / 6) % 1 - 0.5) * 2) * step(0.415, 0.43, z[s]), 0.75, 0.01)
    # Basin: nearly black steel, ribs that run down to the outlet, a green tide line.
    s = t["basin"]
    t.col[s] = mix(rgb(38, 39, 44), rgb(74, 75, 82), noise(p[s], 3, 4, 9)) * (1 - 0.6 * line(a[s], 30, 2.6) * (r[s] > 0.34))[:, None]
    t.col[s] = mix(t.col[s], rgb(34, 62, 26), 0.5 * step(0.52, 0.72, noise(p[s], 5, 4, 12)) * step(0.5, 0.9, r[s]))
    t.col[s] *= (1 - 0.75 * step(0.31, 0.28, r[s]))[:, None]
    t.rough[s], t.metal[s] = 0.7, 0.3
    s = t["shard"]
    t.col[s], t.rough[s] = rgb(112, 124, 154), 0.2
    # Outlet box: warning stripes on its top edge, dark grille between the bars.
    u, v = (x - y) * math.sqrt(0.5), (x + y) * math.sqrt(0.5)
    s = t["box"] & (u < 1.77)
    face = s & (n[:, 0] - n[:, 1] > 0.9) & (z > 0.10)
    t.col[face] *= 0.30
    t.h[face] -= 0.01 * step(0.13, 0.15, z[face])
    top = s & (n[:, 2] > 0.9)
    stripe = ((u[top] + v[top]) / 0.10) % 1 < 0.5
    edge = (u[top] > 1.43)[:, None]
    t.col[top] = np.where(edge, np.where(stripe[:, None], rgb(176, 130, 38), rgb(24, 23, 22)) * (0.8 + 0.35 * noise(p[top], 18, 3, 8))[:, None], t.col[top])
    lid = np.maximum(np.abs(u[top] - 1.26) - 0.10, np.abs(v[top]) - 0.17)
    grooves(t, top & True, step(0.012, 0.005, np.abs(lid)), 0.6)
    s = t["hose"]
    grooves(t, s, line(u[s] + z[s], 0.040, 0.014), 0.45, 0.004)
    s = t["lamp"]
    t.col[s], t.glow[s], t.rough[s] = rgb(206, 208, 226), rgb(110, 112, 150), 0.25
    torn(t, t["torn"])
    dirt(t, t["foot steel hose box team"], 0.20, 0.45)
    if variant == "damaged":
        spots = []
        for c, q, h, size, k in ((-46, 1.20, 0.60, 0.30, 0.6), (-113, 1.22, 0.58, 0.28, 0.6), (3, 1.35, 0.62, 0.34, 0.8), (226, 1.62, 0.25, 0.26, 0.7)):
            spots.append((MIDDLE[0] + q * math.cos(math.radians(c)), MIDDLE[1] + q * math.sin(math.radians(c)), h, size, k))
        wounds(t, t["foot slab team"], spots, 1.0)
