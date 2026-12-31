"""Nod War Factory. The sloped foundry walls carry a trussed steel roof, two exhausts
and an inspection gallery. Positive X is the clear vehicle lane. The red strips
are the faces of the four pairs of braces in Westwood's CONCEPTB front elevation.
"""
import math

import numpy as np

from buildup_poses import GONE, Bone, late, mix, move, ramp, rise, turn
from nod_hand_of_nod import rubble, soot, torn, unit, wound

NAME = "nod_war_factory"
FOLDER, ART = "structures/nod", "structures/nod/nod_war_factory_art.tres"
AO_IN_COLOUR = 0.0
DOUBLE = True
SIZE = {"": 2048, "damaged": 2048, "door": 1024, "door_damaged": 1024, "vents": 256}
VARIANTS = ("", "damaged", "door", "door_damaged", "vents")
PARTS = ["skin", "return", "track", "eave", "gallery", "cap", "lip", "glass", "grille", "fan",
         "truss", "brace", "stripe", "shoe", "collar", "flue", "plug", "vessel", "hall", "floor", "lamp",
         "pad", "slat", "joint", "visor", "glow", "torn", "conduit", "lead"]
BEVEL = 0.009
ROOF, HEAD, RIDGE = 1.17, 1.40, 1.63
DOOR = (1.36, 1.25)
SLATS, HINGE = 7, 1.46
VENTS = [(-0.43, y) for y in (-1.015, 0, 1.015)]
CHIMNEY, STACK, DRUM = (-1.99, 0.89), (-2.06, -0.33), (-2.41, -1.11)
HOLE = (-1.59, -2.35, 0.64)
NORMAL = unit((1, 0, 0.6))
# Stations from the doorway down one side to the curved back. The lower
# station and the coping are independent so the taper eases around the ends.
PROFILE = [
    ((0.87, 1.36), (0.168, 1.268)), ((0.87, 1.65), (0.168, 1.46)),
    ((0.45, 2.18), (-0.245, 1.825)), ((-0.31, 2.815), (-0.91, 1.84)),
    ((-0.93, 2.815), (-1.245, 1.84)), ((-1.66, 2.815), (-1.69, 1.84)),
    ((-2.27, 2.815), (-2.16, 1.84)), ((-2.82, 2.815), (-2.57, 1.84)),
    ((-3.30, 2.53), (-2.93, 1.57)), ((-3.72, 2.04), (-3.19, 1.24)),
    ((-3.85, 1.45), (-3.25, 0.76)), ((-3.85, 0.70), (-3.25, 0.36)),
    ((-3.85, 0), (-3.25, 0)),
]


def front(z):
    return 0.87 - 0.60 * z


def perimeter(z, inset=0):
    side = []
    for (x0, y0), (xt, yt) in PROFILE:
        x, y = mix(x0, xt, z / ROOF), mix(y0, yt, z / ROOF)
        dx, dy = unit((x + 1.48, y))
        side.append((x - dx * inset, y - dy * inset, z))
    return side + [(x, -y, h) for x, y, h in side[-2::-1]]


def quad(b, corners, part):
    b.face([b.bm.verts.new(p) for p in corners], part)


def skin(b, damaged):
    b.bone = "hull"
    # Run the surface over the parapet and back down the inside in a single strip.
    levels = [(0, 0), (0.53, 0), (ROOF, 0), (ROOF, 0.135), (0.93, 0.235), (0.012, 0.34)]
    materials = ("skin", "skin", "eave", "hall", "hall")
    rings = [[b.bm.verts.new(v) for v in perimeter(z, inset)] for z, inset in levels]
    for k, (lo, hi) in enumerate(zip(rings, rings[1:])):
        for j in range(len(lo) - 1):
            front_pier = j in (0, len(lo) - 2)
            if k >= 2 and (j < 4 or j >= len(lo) - 5):
                continue
            b.face((lo[j], lo[j + 1], hi[j + 1], hi[j]), "track" if front_pier else materials[k])
            if k in (2, 3):
                b._seam(lo[j], lo[j + 1])
            if j in (1, 3, 8, 16, 21, 23):
                b._seam(lo[j], hi[j])
    crown(b, rings[2])
    if damaged:
        wound(b, HOLE, 0.435, 0.18, ("skin", "return", "lip"), seed=37,
              away=(0, 0.90, -0.40), squash=(1.34, 0.86, 0.9), cuts=3)
    # Front jambs, the sides of the tunnel, its soffit and the flush floor.
    for sign in (-1, 1):
        a, c = (
            (front(0) + 0.017, sign * 1.435, 0.04), (front(HEAD) + 0.017, sign * 1.321, HEAD))
        b.beam(a, c, 0.129, 0.085, "track")
        side = [(front(0), sign * DOOR[0], 0), (-0.89, sign * DOOR[0], 0),
                (-0.89, sign * DOOR[1], HEAD), (front(HEAD), sign * DOOR[1], HEAD)]
        quad(b, side if sign < 0 else side[::-1], "hall")
        # Close off the wedge where the tunnel opens onto the curved hall.
        web = [side[1], (-0.86, sign * 2.50, 0.0), (-0.86, sign * 1.72, 1.14), side[2]]
        quad(b, web if sign < 0 else web[::-1], "hall")
        b.box((-0.76, sign * 1.24, 0.63), (0.095, 0.106, 1.25), "track")
        b.box((-0.765, sign * 1.18, 0.89), (0.065, 0.027, 0.28), "lamp", floor=True)
    quad(b, [(front(HEAD), -DOOR[1], HEAD), (-0.89, -DOOR[1], HEAD),
             (-0.89, DOOR[1], HEAD), (front(HEAD), DOOR[1], HEAD)], "hall")
    low = perimeter(0.012, 0.32)
    quad(b, [(front(0), -1.36, 0.012), (front(0), 1.36, 0.012), (-0.86, 1.36, 0.012),
             (-0.86, 2.56, 0.012), *low[4:-4], (-0.86, -2.56, 0.012), (-0.86, -1.36, 0.012)], "floor")


def crown(b, rim):
    # Carry the jambs and sloped side walls up to the vent deck. The rear
    # face recedes towards the door, leaving the truss roof exposed.
    foot = rim[:5] + rim[-5:]
    deck = [(-0.108, 1.165), (-0.108, 1.27), (-0.285, 1.453),
            (-0.694, 1.453), (-0.852, 1.279)]
    top = [b.bm.verts.new((x, y, RIDGE)) for x, y in deck + [(x, -y) for x, y in deck[::-1]]]
    # Follow the full door opening up to the lintel before tapering in.
    left, right = [b.bm.verts.new((front(HEAD), sign*DOOR[1], HEAD)) for sign in (-1, 1)]
    for i in range(len(foot)-1):
        p, q = foot[i:i+2]
        a, c = top[i:i+2]
        if i == 0:
            b.face([p, q, c, a, right], "track")
        elif i == 8:
            b.face([p, q, left, c, a], "track")
        else:
            b.face([p, q, c, a], "gallery" if i in (2, 3, 5, 6) else "skin")
        b._seam(p, q)
        b._seam(a, c)
        if i in (1, 4, 5, 8):
            b._seam(p, a)
    b.face([left, right, top[0], top[-1]], "track")
    b._seam(left, right)
    b._seam(top[0], top[-1])
    b.face(top, "cap")
    for i, (x, y) in enumerate(VENTS):
        b.bone = f"vent{i}"
        with b.at(loc=(x, y, RIDGE), scale=(0.69, 1, 1)):
            b.lathe((0, 0, 0), [(0.452, -0.035, "collar"), (0.452, 0.05, "lip"),
                               (0.415, 0.098, "lip"), (0.371, 0.098, "return"),
                               (0.363, 0.062, "fan"), (0, 0.062, "fan")], 18)


def trusses(b, damaged):
    """Four braced bays over a continuous deck inside the parapet."""
    b.bone = "hull"
    stations = [(-3.17, 0.84), (-2.65, 1.70), (-2.09, 1.82), (-1.51, 1.81), (-0.93, 1.76)]
    for x, w in stations:
        b.box((x, 0, 1.102), (0.085, 2*w, 0.132), "truss", floor=True)
    for y in (-1.08, -0.36, 0.36, 1.08):
        x0 = -3.08 if abs(y) > 1 else -3.19
        b.box(((x0 - 0.91)/2, y, 1.123), (-0.91-x0, 0.072, 0.102), "truss", floor=True)
    for i, ((u, _), (v, _)) in enumerate(zip(stations, stations[1:])):
        for j in range(5):
            if (not i and j in (0, 4)) or (damaged and (i, j) in ((1, 0), (2, 0), (2, 2))):
                continue
            y0, y1 = -1.76 + 0.704*j, -1.76 + 0.704*(j+1)
            if (i+j) % 2:
                y0, y1 = y1, y0
            b.beam((u, y0, 1.094), (v, y1, 1.094), 0.042, 0.070, "brace")
    # Extend under the parapet and the rear of the gallery on every side.
    # This deck stays intact under the broken braces of the damaged model.
    z = 1.046
    edge = perimeter(z, 0.10)[4:-4]
    quad(b, [(-0.88, 1.795, z), *edge, (-0.88, -1.795, z)], "grille")
    # Close the recess between the gallery and the underside of the lintel.
    quad(b, [(-0.88, -1.795, z), (-0.88, 1.795, z),
             (-0.88, 1.27, HEAD), (-0.88, -1.27, HEAD)], "hall")


def machinery(b, damaged):
    b.bone = "chimney"
    x, y = CHIMNEY
    b.lathe((x, y, 0), [(0.287, 1.0, "collar"), (0.25, 1.31, "flue"), (0.129, 1.67, "flue"),
                         (0.107, 3.18, "collar"), (0.206, 3.18, "collar"), (0.206, 3.245, "lip"),
                         (0.104, 3.25, "flue"), (0.103, 3.80, "lip"), (0.074, 3.80, "return"),
                         (0.072, 3.60, "return"), (0, 3.60, "return")], 14)
    for i in range(5):
        h = i * math.tau / 5
        u, v = math.cos(h), math.sin(h)
        b.beam((x+0.192*u, y+0.192*v, 3.227), (x+0.097*u, y+0.097*v, 3.686), 0.021, 0.025, "collar")
    b.bone = "stack"
    x, y = STACK
    top = 2.58 if damaged else 3.08
    b.lathe((x, y, 0), [(0.172, 1, "collar"), (0.168, 1.29, "lip"), (0.113, 1.38, "flue"),
                         (0.10, top-0.09, "collar"), (0.113, top-0.08, "flue"), (0.113, top, "lip"),
                         (0.075, top, "return"), (0.072, top-0.22, "return"), (0, top-0.22, "return")], 12)
    b.bone = "drum"
    x, y = DRUM
    # Low circular vessel with a rolled lip, recessed lid and small filler.
    b.lathe((x, y, 0), [(0.452, 1.046, "vessel"), (0.452, 1.345, "vessel"),
                         (0.479, 1.361, "vessel"), (0.479, 1.413, "vessel"),
                         (0.429, 1.455, "vessel"), (0.379, 1.455, "vessel"),
                         (0.353, 1.434, "vessel"), (0, 1.434, "vessel")], 24)
    b.lathe((x, y, 0), [(0.087, 1.429, "plug"), (0.079, 1.464, "plug"),
                         (0.047, 1.464, "return"), (0.044, 1.444, "return"),
                         (0, 1.444, "return")], 12)
    if damaged:
        wound(b, (x + 0.29, y - 0.23, 1.434), 0.170, 0.115, ("vessel",),
              seed=17, away=(0, 0, -1), cuts=2)
        b.tube([(-2.01, -0.02, 1.32), (-1.55, 0.58, 1.27)], 0.098, 10, "flue", cap=True)


def outriggers(b, damaged):
    # Each pair shares one folded red crown. The two shafts splay out
    # below the bend, leaving the space between them open.
    pairs = [((-0.204, 1.360, RIDGE), ((0.864, 1.96), (0.46, 2.46))),
             ((-2.834, 1.491, ROOF), ((-3.85, 2.026), (-3.54, 2.465)))]
    for i, (root, tips) in enumerate(pairs):
        for s in (-1, 1):
            b.bone = f"legs{i}" + ("b" if s < 0 else "a")
            a = np.array(root) * (1, s, 1)
            outward = unit((1-2*i, s, 0))
            across = np.cross((0, 0, 1), outward)

            def point(r, z, w):
                return a + outward*r + (0, 0, z) + across*w

            # Short return onto the rim, as in the side elevation of CONCEPTB.
            # Loft across the pair. The toe of the bend meets both rails.
            profile = [(0.000, -0.024), (0.030, 0.045), (0.087, 0.068),
                       (0.147, 0.041), (0.225, -0.067), (0.183, -0.095),
                       (0.112, 0.003), (0.065, 0.010), (0.049, -0.028)]
            width = 0.122
            b.loft([[point(r, z, w) for r, z in profile] for w in (-width, width)], "stripe")
            for j, (x, y) in enumerate(tips):
                mid = (j-0.5)*width*s*(1-2*i)
                p = point(0.183, -0.095, mid)
                q = np.array((x, s*y, 0.062))
                axis = unit(q - p)
                side = unit(np.cross((0, 0, 1), axis))
                up = np.cross(axis, side)
                stop = 0.49 if damaged and s < 0 and not i and j else 1.0

                def shoulder(inner, outer):
                    return [point(*rz, mid + w) for rz, w in
                            ((inner, -width/2), (inner, width/2), (outer, width/2), (outer, -width/2))]

                def foot(w, lo, hi):
                    return [tuple(p + stop*(q-p) + side*u + up*v) for u, v in
                            ((-w, lo), (w, lo), (w, hi), (-w, hi))]

                b.loft([shoulder((0.083, -0.165), profile[5]), foot(0.086, -0.14, 0.012)], "shoe")
                b.loft([shoulder(profile[5], profile[4]), foot(0.067, 0.007, 0.051)], "stripe", floor=False)
                if stop == 1:
                    b.box((x, s*y, 0.054), (0.188, 0.177, 0.107), "collar",
                          yaw=math.degrees(math.atan2(s*y-a[1], x-a[0])), taper=0.016)


APRON_R = 2.88
APRON_X = 3.97 - APRON_R


def apron(b):
    # A true semicircle tangent to the two straight runs along the walls.
    b.bone = "pad"
    def edge(r, z):
        arc = [(APRON_X + r*math.cos(a), r*math.sin(a), z) for a in np.linspace(-math.pi/2, math.pi/2, 21)]
        return [(-1.46, -r, z), *arc, (-1.46, r, z), (-1.46, 2.64, z),
                (-0.23, 2.42, z), (0.46, 1.91, z), (0.80, 1.56, z),
                (0.80, -1.56, z), (0.46, -1.91, z), (-0.23, -2.42, z), (-1.46, -2.64, z)]
    low, high = [[b.bm.verts.new(p) for p in edge(r, z)]
                 for r, z in ((APRON_R, -0.01), (APRON_R - 0.022, 0.036))]
    b.face(high, "pad")
    for i, p in enumerate(low):
        j = (i+1) % len(low)
        b.face([p, low[j], high[j], high[i]], "pad")
        b._seam(high[i], high[j])
        # Split the thin outer rim at the ends, tangents and nose so it
        # doesn't force the whole atlas to shrink to fit one long island.
        if i in (0, 1, 11, 21, 22, 23, 24, 29, 30):
            b._seam(p, high[i])


def shutter(b, damaged):
    """Thin interlocking plates, with a folded return on the lower edge."""
    for k in range(SLATS):
        b.bone = f"d{k}"

        def row(h, offset):
            z = (k+h)*HEAD/SLATS
            w = mix(*DOOR, z/HEAD) - 0.004
            return [(front(z)+offset, y, z) for y in (-w, w)]
        profile = [(0, -0.052), (0, 0), (0.085, 0.014), (0.91, 0.014),
                   (0.96, -0.017), (1.01, -0.017), (1.01, -0.052)]
        # Sections run anticlockwise in XZ, so extrude from +Y to -Y.
        b.loft([[row(h, d)[side] for h,d in profile] for side in (1,0)], "slat")
    b.bone = "visor"
    # The inspection band stays on the lintel as the door slides behind it.
    def at(y, z, depth):
        return tuple(np.array((front(z), y, z)) + NORMAL*depth)
    stations = [(-1.383, 1.185), (-1.05, 1.147), (-0.80, 1.024), (0.8, 1.024), (1.05, 1.147),
                (1.29 if damaged else 1.383, 1.255 if damaged else 1.185)]
    def rib(y, base):
        return [at(y,z,d) for z,d in ((base, 0.029), (base, 0.105), (base+0.042, 0.13),
                (base+0.092, 0.125), (base+0.099, 0.077), (1.417, 0.077),
                (1.422, 0.108), (1.466, 0.093), (1.466, 0.029))]
    rings = [[b.bm.verts.new(p) for p in rib(*st)] for st in stations[::-1]]
    parts = ["joint", "lip", "visor", "lip", "glass", "lip", "visor", "joint", "joint"]
    for a, c in zip(rings, rings[1:]):
        for i, material in enumerate(parts):
            j = (i+1) % len(a)
            b.face((a[i], a[j], c[j], c[i]), material)
            if i in (0, 4, 5, 8):
                b._seam(a[i], c[i])
    for end in (rings[0][::-1], rings[-1]):
        b.face(end, "visor")
        for u, v in zip(end, end[1:]+end[:1]):
            b._seam(u, v)
    for s in (-1, 1):
        b.tube([at(s*1.04, HINGE+0.02, 0.07), at(s*1.298, HINGE+0.02, 0.07)], 0.046, 8, "collar", cap=True)


def wall_cables(b, damaged):
    """Two dark risers and one lighter roof lead on each side of the hull."""
    b.bone = "hull"
    foot, rim = PROFILE[4][0][1], PROFILE[4][1][1]
    for sign in (-1, 1):
        # The wall slopes inwards. Leave room for the tube between the
        # two embedded ends, then turn the upper end into the wall.
        def at(x, z, offset=0.052):
            return (x, sign*(mix(foot, rim, z/ROOF) + offset), z)

        for base, top, height in ((-0.88, -0.96, 0.82), (-0.58, -0.71, 0.74)):
            b.tube([at(base, 0.009, 0.021), at(top, height-0.045),
                    at(top, height, -0.055)], 0.031, 5, "conduit")

        # Return over the parapet and into the roof. On the torn side the
        # broken lead hangs from the rim instead of crossing the opening.
        broken = damaged and sign < 0
        lead = [at(-1.46, ROOF-0.055, -0.125), at(-1.46, ROOF+0.042, -0.038),
                at(-1.46, ROOF+0.042, 0.058), at(-1.46, ROOF-0.04)]
        if broken:
            lead.extend([(-1.32, -2.19, 0.86), (-1.18, -2.41, 0.53)])
        else:
            lead.extend([at(-1.46, 0.86), at(-1.56, 0.69), at(-1.51, 0.635),
                         at(-1.12, 0.635), at(-1.08, 0.68), at(-1.14, 0.765),
                         at(-1.16, 0.785, -0.055)])
        b.tube(lead, 0.033, 5, "lead", cap=broken)


def shape(b, variant):
    damaged = variant.endswith("damaged")
    if variant.startswith("door"):
        shutter(b, damaged)
    elif variant == "vents":
        for i, (x, y) in enumerate(VENTS):
            b.bone = f"v{i}"
            with b.at(loc=(x, y, RIDGE), scale=(0.69, 1, 1)):
                b.lathe((0, 0, 0), [(0.362, 0.068, "glow"), (0, 0.068, "glow")], 18)
    else:
        import asset_lib

        asset_lib.unwrap = roomy
        skin(b, damaged)
        wall_cables(b, damaged)
        trusses(b, damaged)
        machinery(b, damaged)
        outriggers(b, damaged)
        apron(b)
        if damaged:
            rubble(b, ((-1.75, -2.92, 0.14, "skin"), (-1.33, -2.94, 0.1, "lip"), (0.61, -2.3, 0.15, "stripe"),
                       (0.89, -2.56, 0.11, "shoe"), (0.83, -2.27, 0.12, "collar"), (1.06, 1.75, 0.09, "track")))


ROOM = {"hall": 0.45, "floor": 0.42, "grille": 0.52, "lamp": 0.5, "pad": 0.75,
        "stripe": 0.84, "shoe": 0.7, "truss": 0.75, "brace": 0.70, "torn": 0.8}



def roomy(obj, size, gap=6):
    """asset_lib.unwrap() with a share of the texture for every island: ROOM by part, and a third for what looks away from the game's camera,
    which never turns. This keeps the visible surfaces sharp without a second atlas."""
    import bmesh
    import bpy
    from asset_lib import activate
    from mathutils import Vector

    activate(obj)
    obj.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bm = bmesh.from_edit_mesh(obj.data)
    uv, part, view = bm.loops.layers.uv.active, bm.faces.layers.int["part"], Vector((0.612372, -0.612372, 0.5))
    left = set(bm.faces)
    while left:
        island, todo = [], [left.pop()]
        while todo:
            f = todo.pop()
            island.append(f)
            for loop in f.loops:
                for other in loop.edge.link_faces:
                    if other in left and any((k[uv].uv - loop[uv].uv).length < 1e-6 for k in other.loops if k.vert == loop.vert):
                        left.discard(other)
                        todo.append(other)
        seen = sum(f.calc_area() * max(0.0, f.normal.dot(view)) for f in island) / max(1e-9, sum(f.calc_area() for f in island))
        k = ROOM.get(PARTS[island[0][part] - 1], 1.0) * (0.35 if seen < 0.03 else 1.0)
        middle = sum((loop[uv].uv for f in island for loop in f.loops), Vector((0, 0))) / sum(len(f.loops) for f in island)
        for f in island:
            for loop in f.loops:
                loop[uv].uv = middle + (loop[uv].uv - middle) * k
    bmesh.update_edit_mesh(obj.data)
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="ANY", shape_method="CONCAVE", margin_method="FRACTION", margin=gap / size)
    bpy.ops.object.mode_set(mode="OBJECT")


def opening(t):
    """Slide from the first stage, as in NAWEAP_B. Stack only behind the fixed header."""
    pose = {"visor": ((0, 0, 0), (0, 0, 0))}
    for k in range(SLATS):
        base = k * HEAD / SLATS
        lift = min(t*1.25, HEAD - base - 0.012)
        # Each slat follows the same inclined rails until it enters the
        # pocket. Feed the leading slats deeper into the lintel.
        pocket = min(1.0, max(0.0, (base + lift - 1.20) / 0.18))
        back = (0.048 + k*0.085) * pocket
        pose[f"d{k}"] = ((-0.60*lift - back, 0, lift), (0, 0, 0))
    return pose


def flashing(t):
    """1, 2, 3, 2: one vent after the other lights up while a unit is made."""
    now = (0, 1, 2, 1)[int(t * 4) % 4]
    on = 0.18 < (t * 4) % 1 < 0.82
    return {f"v{i}": ((0, 0, 0) if on and i == now else (0, 0, -0.13), (0, 0, 0)) for i in range(3)}


HINGE_AT = tuple(np.array((front(HINGE + 0.02), 0, HINGE + 0.02)) + NORMAL * 0.07)
LIFT = ({**{f"d{k}": (None, (0, 0, 0)) for k in range(SLATS)}, "visor": (None, HINGE_AT)}, {"open": (1.2, opening)})
# It opens without power as well, or a blackout would stop it with a unit in it.
LOOPS = {"door": (*LIFT, "DOOR", False), "door_damaged": LIFT,
         "vents": ({f"v{i}": (None, (*VENTS[i], RIDGE)) for i in range(3)}, {"flash": (4.16, flashing)}, "PRODUCTION")}


def risen():
    """The parts of the building: the roof lifts the walls out of the ground, the props rise with them, vents and machines come up, then the yard."""
    table = {"hull": Bone((-1.4, 0, 0), rise(1.45, 1, 12, 0.92, ease="smooth"))}
    for name, (x, y) in (("legs0a", (0, 1.5)), ("legs0b", (0, -1.5)), ("legs1a", (-3.0, 1.6)), ("legs1b", (-3.0, -1.6))):
        # They come up at their final place, at the outer corners, together with the head they lean on.
        table[name] = Bone((x, y, 0.0), lambda f: ((0, 0, -1.50 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    for i in range(3):
        table[f"vent{i}"] = Bone((*VENTS[i], RIDGE), lambda f, i=i: ((0, 0, -2.6 if f < 7 else -0.20 * (1 - ramp(f, 8 + i * 0.6, 9.5 + i * 0.6)) - 1.45 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    table["drum"] = Bone((*DRUM, 1.16), lambda f: ((0, 0, -3.0 if f < 7 else -0.55 * (1 - ramp(f, 8.5, 12)) - 1.45 * (1 - ramp(f, 1, 12, "smooth"))), 0, (1, 1, 1)))
    table["chimney"] = Bone((*CHIMNEY, 0), late(2.75, 12.5, 19))
    table["stack"] = Bone((*STACK, 0), late(1.95, 13.5, 18))

    def pave(f):
        s = mix(0.45, 1, ramp(f, 15, 20))
        return (0, 0, -30.0 if f < 14.5 else -0.09 * (1 - ramp(f, 14.5, 15.5))), 0, (s, mix(0.8, 1, ramp(f, 15, 18)), 1)

    table["pad"] = Bone((0.3, 0, 0), pave)
    return table


def matrix(bone, f):
    at, _, scale = bone.pose(f)  # none of the parts turns
    return move(*np.add(bone.pivot, at)) @ np.diag([*scale, 1.0]) @ move(*np.negative(bone.pivot))


def inside(z):
    """Where the ground cuts the inside of the hull, z above its foot: back and half width of the pit, front and half width of the lane."""
    ring = np.array(perimeter(z, 0.32 - 0.14 * z))
    return ring[:, 0].min(), np.abs(ring[:, 1]).max(), front(z), mix(*DOOR, min(1.0, z / HEAD)) + 0.03


SHUT = (15.6, 21.8)  # the door comes down last, as in the sprite's buildup
FLOORS, SPLIT = ("lane", "bed"), -0.74  # where the lane under the head ends and the bed of the pit begins


# The game hides the door, a model of its own, until the building stands. So the clip is made of both models and ends with the closed door in the
# very place where the real one takes over. The floor under the lane and the bed of the pit lie apart from the hull: they are there from the start.
SOURCES = [(NAME, "", np.eye(4), [(lambda bone, part, c: part == "floor", (SPLIT, 0, 0), (1, 0, 0))], lambda bone, part, c: FLOORS[c.x < SPLIT] if part == "floor" else bone),
           (NAME, "door", np.eye(4), [], lambda bone, part, c: bone)]


def unfold(f, table=risen()):
    out = {name: matrix(bone, f) for name, bone in table.items()}
    hull = out["hull"]
    # The door stands open while the hull comes up, then its own clip runs backwards.
    for name, (at, (_, angle, _)) in opening(1 - ramp(f, *SHUT, "smooth")).items():
        pivot = HINGE_AT if name == "visor" else (0, 0, 0)
        out[name] = hull @ move(*np.add(pivot, at)) @ turn("Y", angle) @ move(*np.negative(pivot))
    # The floor stays level with the ground and is as large as the inside of the hull at that height.
    deep = -hull[2, 3]
    if deep > ROOF:
        out["lane"] = out["bed"] = GONE
    else:
        (x0, y0, f0, w0), (x1, y1, f1, w1) = inside(0.012), inside(0.012 + deep)
        for name, end0, end1, wide in (("bed", x0, x1, y1 / y0), ("lane", f0, f1, w1 / w0)):
            out[name] = move(0, 0, deep) @ hull @ move(SPLIT, 0, 0) @ np.diag([(end1 - SPLIT) / (end0 - SPLIT), wide, 1, 1]) @ move(-SPLIT, 0, 0)
    return out


def buildup():
    return {"buildup": (2.0, 22, 4, unfold)}


def front_windows(t, sel, u, v, centres, half, base, top):
    import materials as m
    from paint_lib import mix as blend, step

    for c in centres:
        glass = m.hole(t, sel, u, v, (c-half, c+half, base, top), "glass", 0.02, 0.026, 9.0, 0.026)
        glint = glass * step(top-0.085, top-0.020, v)
        t.col[sel] = blend(t.col[sel], m.P["steel_dark"], 0.10*glass + 0.18*glint)
        t.metal[sel] = blend(t.metal[sel], np.float32(0.64), glass)
        t.rough[sel] = blend(t.rough[sel], np.float32(0.48), glass)
        t.ao[sel] *= 1 - 0.35*glass


def door_paint(t, damaged):
    import materials as m
    from materials_nod import nod_black
    from paint_lib import noise, step

    x, y, z = t.p.T
    m.coat(t, t["joint"], "gap")
    m.coat(t, t["lip collar"], "steel_dark", 2)
    m.coat(t, t["visor"], "nod_panel", 9)
    s = t["glass"]
    m.coat(t, s, "nod_panel", 10)
    front_windows(t, s, y[s], z[s], (-0.60, -0.2, 0.2, 0.60), 0.175, 1.18, 1.457)
    front_windows(t, s, y[s], z[s], (-1.133, 1.133), 0.184, 1.316, 1.457)
    s = t["slat"]
    m.coat(t, s, "nod_panel", -5)
    u, v = y[s], z[s]
    row = v * SLATS / HEAD
    edge = np.abs((row+0.5) % 1 - 0.5) * HEAD / SLATS
    m.darken(t, s, 6 * (np.floor(row) % 2) + 10 * step(0.06, 0.09, abs(u)-1.12))
    m.seam(t, s, edge, "vehicle")
    # Stiffening straps run across all seven moving slats.
    dist = np.minimum(abs(abs(u)-0.79), abs(abs(u)-1.148))
    strap = step(0.062, 0.047, dist)
    runoff = noise(t.p[s], (2, 7, 1.7), 3, 425) - 0.5
    m.darken(t, s, 46*runoff - 26*strap)
    m.seam(t, s, dist - 0.062, "flap")
    t.h[s] += 0.01*strap
    m.seam(t, s, u, "vehicle")
    for centre in (-1.148, -0.79, 0.79, 1.148):
        catch = step(0.021, 0.012, np.hypot(u-centre, edge-0.094))
        m.darken(t, s, 19*catch)
        t.h[s] -= 0.005*catch
    nod_black(t, t["slat"] & (t.n[:, 0] < -0.2), 0.88)
    m.foot(t, s, high=0.28, k=0.4)
    m.contact(t, s, 0.18)
    t.rough[s], t.metal[s] = np.clip(t.rough[s], 0.54, 0.75), 0.39
    m.retint(t, t["visor glass slat"], to=(266, 3.8))
    if damaged:
        soot(t, (0.32, 0.69, 0.97), 0.79)
        soot(t, (0.64, -1.02, 0.45), 0.48)
        m.chips(t, s, "heavy", 1.4)


def yard_paint(t, damaged):
    import materials as m
    from materials_nod import crack_lines, nod_black, nod_slab
    from paint_lib import mix as blend, noise, rgb, step

    s = t["pad"]
    p = t.p[s]
    x, y = p[:, 0], p[:, 1]
    across = np.abs(y)
    rim = APRON_R - np.hypot(np.maximum(x-APRON_X, 0), y)
    toe = np.hypot(np.maximum(x-0.85, 0), np.maximum(across-1.61, 0))
    nod_slab(t, s, rim, toe, stains=0.57, warm=True)
    m.retint(t, s, strong=0.32)
    # Start on the inner edge of the pad underneath the bottom slat.
    # The sprite covers 27 pixels across the mouth, inside both jambs.
    end = 1.95 + 0.29 * (across/1.12)**2
    marking = step(0.78, 0.79, x) * step(end+0.01, end, x) * step(1.125, 1.115, across)
    worn = step(0.17, 0.30, noise(p, 14, 4, 176))
    band = step(0.24, 0.26, np.abs(((x-y)/0.564) % 1-0.5))
    red = marking*worn*band
    t.col[s] = blend(t.col[s], rgb(219, 219, 219), red)
    t.team[s] = red
    t.rough[s] = blend(t.rough[s], np.float32(0.55), red)
    nod_black(t, s, marking*worn*(1-band))
    # Traffic leaves a broad faded path with the occasional clearer print.
    # The nominal track centres are 12.5 sprite pixels apart at the door.
    wear = step(3.96, 2.92, x) * (0.18 + 0.82*step(end-0.18, end+0.12, x))
    offset = across - 0.52
    drift = (x-1.95) * 0.066
    m.tracks(t, s, x, offset, 0.43*wear, wide=0.36)
    m.tracks(t, s, x+0.042, offset-drift, 0.17*wear, seed=3, wide=0.39)
    m.tracks(t, s, x-0.02, offset+drift, 0.12*wear, seed=6, wide=0.36)
    if damaged:
        cracks = [[(0.57,-2.91), (0.71,-2.45), (1.36,-2.06), (1.78,-2.13), (2.24,-1.69)],
                  [(1.36,-2.06), (1.69,-2.53), (2.15,-3)], [(2.05,2.95), (2.3,2.44), (2.75,2.54), (3.15,2.02)]]
        m.cracks(t, s, crack_lines(p[:, :2], cracks, 0.033))


def side_glazing(t, sel, upper):
    """Three flush panes painted directly onto each sloping wall."""
    import materials as m
    from paint_lib import mix as blend, rgb, step

    u, _, z = t.p[sel].T
    if upper:
        # The upper row narrows towards the vent deck.
        h = (z - 1.231) / 0.308
        left, right = -1.119 + 0.253*h, -0.371 + 0.022*h
        height, clip = 0.402, 0.025
    else:
        # The rear edge leans back under the drum.
        h = (z - 0.658) / 0.367
        left, right = -2.175 - 0.170*h, -1.560 + 0.018*h
        height, clip = 0.478, 0.082

    rear, front = u-left, right-u
    bottom, top = height*h, height*(1-h)
    corner = (front+bottom-clip)*0.707
    edge = np.minimum.reduce((rear, front, bottom, top, corner))
    bank = step(-0.005, 0.005, edge)

    # Narrow gaps expose the same wall paint in shadow. No trim or relief.
    along = rear / (right-left)
    gap = np.minimum(abs(along-0.305), abs(along-0.685))
    pane = step(0.013, 0.029, gap)
    shade = step(0.0, 0.056, np.minimum(top, rear))
    sky = step(0.34, 0.91, h + 0.12*along)
    centre = (along > 0.305) & (along < 0.685)
    dark = np.broadcast_to(m.P["gap"], (len(u), 3))
    glass = blend(dark, rgb(55, 66, 75), sky)
    glass *= (shade*(0.78 - 0.20*centre))[:, None]
    t.col[sel] = blend(t.col[sel], glass, bank*pane)
    t.ao[sel] = blend(t.ao[sel], 0.135 + 0.14*shade, bank)
    t.metal[sel] = blend(t.metal[sel], 0.69, bank*pane)
    t.rough[sel] = blend(t.rough[sel], 0.45, bank*pane)


def wall_dashes(t, sel):
    """Follow the sprite on both sloping walls, including the rear turn."""
    from materials_nod import nod_black
    from paint_lib import step

    x, _, z = t.p[sel].T
    # Four separate black strokes. The last turns onto the front chamfer.
    dashes = np.zeros_like(x)
    for start, end in ((-3.10, -2.45), (-2.30, -1.75), (-1.30, -0.75), (-0.55, -0.115)):
        dashes += step(0, 0.012, np.minimum(x-start, end-x))
    # The front dash dips as it wraps onto the shallower facet.
    line_z = 0.548 - 0.084*np.clip((x+0.55)/0.435, 0, 1)
    nod_black(t, sel, dashes * step(0.041, 0.031, abs(z-line_z)))

def wall_paint(t):
    import materials as m

    x, y, z = t.p.T
    s = t["skin"]
    # Measure the courses around the slope.
    u = np.arctan2(x[s]+1.55, np.abs(y[s])) * 2.65
    v = z[s]
    course = (u+0.52)/1.07
    m.coat(t, s, "nod_main", -13)
    m.darken(t, s, 5*(np.floor(course) % 2) - 4*(v > 0.54))
    # Keep the area behind the cables and glass free of vertical seams.
    joint = s & ((x < -2.43) | (x > -0.42))
    m.seam(t, joint, (1.07*(course-np.round(course)))[joint[s]], "wall")
    rear = s & (x < -3.09) & (z > 0.54)
    for sign in (-1, 1):
        m.vent(t, rear, sign*y[rear], z[rear], (0.12, 0.80, 0.676, 0.956), 0.046, 0.031)
    m.foot(t, s, high=0.24, k=0.5)
    m.coat(t, t["gallery"], "nod_main", -12)


def paint(t, variant):
    import materials as m
    from materials_nod import calm_red, unround
    from paint_lib import mix as blend, noise, rgb, step

    x, y, z = t.p.T
    if variant == "vents":
        mask = step(0.022, 0.013, np.abs((x+0.43+0.045) % 0.09-0.045))
        t.col[:] = blend(np.broadcast_to(m.P["gap"], t.p.shape), rgb(232, 73, 42), mask)
        t.glow[:] = rgb(255, 68, 34)*mask[:, None]
        t.rough[:] = 0.52
        return
    unround(t, reach=0.016)
    if variant.startswith("door"):
        door_paint(t, variant.endswith("damaged"))
        return
    damaged = variant == "damaged"
    for parts, material, tone in [
        ("shoe", "nod_dark", 2), ("track", "nod_light", 4), ("eave", "nod_light", -3),
        ("truss", "steel", 6), ("brace", "nod_panel", 8), ("cap", "nod_light", -7),
        ("lip", "steel_light", 6), ("collar", "steel_dark", 5), ("return", "gap", 0),
        ("hall", "machinery", 0), ("floor", "machinery", -3), ("vessel", "steel_dark", -13),
        ("flue", "steel_light", 5), ("lamp", "steel_light", 5),
        ("grille", "nod_main", -6),
    ]:
        m.coat(t, t[parts], material, tone)
    wall_paint(t)
    m.coat(t, t["conduit"], "machinery", -7)
    m.coat(t, t["lead"], "nod_light", -1)
    t.rough[t["conduit lead"]] = 0.63
    t.metal[t["conduit lead"]] = 0.35
    calm_red(t, t["stripe"], 23, seed=3, low=z[t["stripe"]])
    t.ao[t["stripe"]] = np.maximum(t.ao[t["stripe"]], 0.94)
    m.coat(t, t["plug"], "steel", 2)
    calm_red(t, t["fan"], 6, seed=7)
    s = t["fan"]
    fins = np.abs((x[s]+0.43+0.045) % 0.09-0.045)
    m.darken(t, s, 22*step(0.029, 0.041, fins))
    t.h[s] += 0.012*step(0.04, 0.015, fins)
    s = t["floor"]
    m.seam(t, s, np.abs(y[s])-0.92, "roof")
    t.glow[t["lamp"]] = rgb(255, 226, 190)*0.43
    s = t["flue"]
    top = np.where(y[s] > 0, 3.80, 2.58 if damaged else 3.08)
    m.seam(t, s, z[s]-top+0.16, "vehicle")
    m.darken(t, s, 21*step(0.19, 0.015, top-z[s]))
    s = t["vessel"]
    m.seam(t, s, z[s]-1.331, "vehicle")
    radius = np.hypot(x[s]-DRUM[0], y[s]-DRUM[1])
    m.darken(t, s, 9*step(1.346, 1.304, z[s]) - 5*step(0.35, 0.39, radius)*step(1.41, 1.453, z[s]))
    m.contact(t, t["skin cap track eave collar gallery"], 0.39)
    s = t["skin track shoe cap truss"]
    m.chips(t, s, "used", 0.72)
    # Separate the painted shell from the pale trim under the overcast game sky.
    paint = t["skin cap track shoe eave gallery"] & (t.metal < 0.50)
    t.metal[paint] = 0.44
    t.rough[paint] = np.clip(t.rough[paint], 0.62, 0.76)
    s = t["return hall floor grille brace"]
    t.metal[s], t.rough[s] = 0.47, 0.74
    s = t["flue lip vessel"]
    t.metal[s] = 0.47
    t.rough[s] = np.clip(t.rough[s], 0.39, 0.6)
    m.darken(t, t["flue"], -5)
    s = t["skin gallery"] & (t.rough < 0.85)
    t.metal[s], t.rough[s] = 0.64, 0.48
    t.ao[s] *= 0.60
    # Keep the sloping lower shell matte against the sky.
    s = t["skin"] & (z < 0.54)
    t.metal[s] = 0.76
    t.rough[s] = 0.63
    m.retint(t, t["skin gallery"], to=(265, 2.4))
    # Cold galvanised steel under the warm game sky. Broad oxidation
    # follows the exposed faces of the trusses, above the service deck.
    s = t["truss brace"]
    weather = noise(t.p[s], (3.4, 4.7, 2.0), 3, 269) - 0.5
    m.darken(t, s, 38*weather - 9*step(0.06, 0.62, t.n[s, 2]))
    m.retint(t, t["truss brace grille lip flue collar vessel"], to=(266, 5.2))
    side = t["skin"] & (abs(y) > 1.80) & (x > -2.52) & (x < -1.30) & (z > 0.55)
    side_glazing(t, side, upper=False)
    side_glazing(t, t["gallery"], upper=True)
    wall_dashes(t, t["skin"] & (abs(y) > 1.78) & (x > -3.2) & (x < 0))
    yard_paint(t, damaged)
    if damaged:
        from scipy.spatial import cKDTree

        torn(t, t["torn"])
        surrounding = t["skin eave return vessel plug collar truss"]
        d, _ = cKDTree(t.p[t["torn"]][::3]).query(t.p[surrounding], distance_upper_bound=0.6, workers=4)
        m.wounds(t, surrounding, np.minimum(d, 1.0))
        for point, radius in ((HOLE, 0.93), ((*DRUM, 1.42), 0.57), ((*STACK, 2.58), 0.33),
                              ((-1.72, 0.49, 1.13), 0.71), ((0.37, -2.06, 0.69), 0.42)):
            soot(t, point, radius)
