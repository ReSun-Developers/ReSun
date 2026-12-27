"""Nod Advanced Power Plant (NAAPWR), 2x3 cells: the Nod Power Plant with two small chimneys on a flat dish behind it.

In the original sprite the big chimney is that of the Power Plant and the small ones are the same shape at about half the
size, so the shapes and the paint of the approved Power Plant are used here, moved, scaled and turned."""
import math
import os

from buildup_poses import Bone, late, mix, ramp, rise
from nod_power_plant_spec import (
    CONE_BOTTOM, CONE_TOP, DEAD_LAMPS, FIN_THICKNESS, FINS, LAMP_AZIMUTHS, LAMP_HALF_ANGLE, LAMP_ROWS, PLATE, PLATE_EDGE,
    PLATE_RADIUS, PLATE_TOP, RING_BOTTOM, SPLIT, TOWER, cone_radius,
)

NAME = "nod_advanced_power_plant"
FOLDER, ART = "structures/nod", "structures/nod/nod_advanced_power_plant_art.tres"
SIZE = 2048
VARIANTS = ("", "damaged")
PARTS = ["tower", "band", "ring", "inside", "foot", "plate", "under", "fin", "leg", "box", "pipe", "sleeve", "hose", "conduit", "wall"]
BEVEL = 0.012
CHASE = {"seconds": 2.4, "steps": 9, "warm": (0.6, 0.6, 0.65), "pale": (0.8, 0.8, 0.86), "flare": (0.65, 0.65, 0.75), "deep": (0.45, 0.45, 0.52)}

BACK_BY = -1.0  # the Power Plant stands this far from its own place, along Y
DISH, DISH_RADIUS = (0.36, 1.50), 1.41
SMALL = 0.53  # size of the small chimneys against the big one
CHIMNEYS = {"right": (1.07, 1.64), "rear": (-0.43, 1.64)}
# Where the gap of the damaged small chimneys looks to. The gap is built at GAP and then turned there.
GAP, GAPS = 108.0, {"right": -78.0, "rear": -62.0}
# The fin that stands on the dish has to look out of it.
RIGHT_FIN = {"right": (45, 0.86, 2.16)}
RINGS = [(0.655, RING_BOTTOM), (0.715, 2.53), (0.725, 2.60), (0.685, 2.665), (0.715, 2.70), (0.71, 2.775), (0.65, 2.835)]
HOSE = [(1.28, 0.80, 0.98), (1.52, 0.80, 0.98), (1.69, 0.74, 0.84), (1.77, 0.62, 0.60), (1.79, 0.40, 0.36),
        (1.75, 0.14, 0.20), (1.65, -0.12, 0.15), (1.46, -0.30, 0.16)]


def smooth(line, steps):
    """Points along a rounded line through the given ones (Catmull-Rom)."""
    import numpy as np

    p = [np.array(q, float) for q in line]
    p = [2 * p[0] - p[1], *p, 2 * p[-1] - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return out + [p[-2]]


def power_plant():
    """The builder of the Power Plant as a module. It is a script that starts itself in its last line, which is left out."""
    import types

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "nod_power_plant.py")
    text = open(path).read().rstrip()
    module = types.ModuleType("nod_power_plant")
    module.__file__ = path
    exec(compile(text.removesuffix("\nmain()"), path, "exec"), module.__dict__)
    return module


def turned(split, by):
    return [(z, left + by, right + by) for z, left, right in split]


def big_shell():
    r1 = CONE_TOP[0]
    return [(1.17, 0.0, "foot"), (1.13, 0.40, "foot"), (1.02, 0.56, "foot"), (*CONE_BOTTOM, "tower"), (cone_radius(1.45), 1.45, "tower"),
            (*CONE_TOP, "band"), (r1 + 0.005, RING_BOTTOM, "ring"), *[(r, z, "ring") for r, z in RINGS[1:]], (0.585, 2.845, "ring"),
            (0.55, 2.80, "inside"), (0.60, 1.75, "inside"), (0.0, 1.75, "inside")]


def small_shell():
    r1 = CONE_TOP[0]
    return [(1.20, 0.0, "foot"), (1.17, 0.36, "foot"), (1.02, 0.56, "foot"), (*CONE_BOTTOM, "tower"), (*CONE_TOP, "band"),
            (r1 + 0.005, RING_BOTTOM - 0.06, "ring"), (0.725, 2.50, "ring"), (0.725, 2.60, "ring"), (0.685, 2.655, "ring"), (0.72, 2.71, "ring"),
            (0.70, 2.80, "ring"), (0.60, 2.845, "ring"), (0.55, 2.78, "inside"), (0.60, 1.75, "inside"), (0.0, 1.75, "inside")]


def plant(b, npp, damaged):
    """The Power Plant in its own coordinates."""
    polar = npp.polar
    b.bone = "tower"
    if damaged:
        npp.split_chimney(b, big_shell())
    else:
        b.lathe((*TOWER, 0), big_shell(), npp.SEGS)
    b.bone = "plate"
    b.lathe((*PLATE, 0), [(1.38, 0.0, "under"), (1.38, 0.50, "under"), (1.60, 0.545, "plate"), (PLATE_RADIUS, 0.565, "plate"), (PLATE_RADIUS, PLATE_EDGE, "plate"),
                          (1.60, 0.635, "plate"), (1.25, 0.665, "plate"), (0.52, PLATE_TOP, "plate")], 40)
    all_fins = {**FINS, **RIGHT_FIN}
    for name in all_fins:
        b.bone = f"fin {name}"
        npp.FINS = {name: all_fins[name]}
        npp.fins(b, damaged)
    npp.FINS = all_fins
    b.bone = "legs"
    for azimuth, r, size in ((-57, 1.42, (0.42, 0.74, 0.50)), (-112, 1.40, (0.40, 0.56, 0.44))):
        x, y, _ = polar(r, azimuth, 0, PLATE)
        b.box((x, y, size[2] / 2), size, "leg", yaw=azimuth, taper=0.05)
    b.bone = "vent"
    x, y, _ = polar(1.22, -100, 0, PLATE)
    b.box((x, y, 0.69), (0.24, 0.34, 0.07), "leg", yaw=-100, taper=0.03)
    b.bone = "box"
    b.box((1.33, -0.37, 0.21), (0.34, 0.40, 0.42), "box", yaw=-45, taper=0.02)
    # Thick pipe out of the plate; it runs on into the right chimney.
    b.bone = "pipe"
    line = smooth([(1.02, 0.02, 0.62), (1.05, 0.10, 0.84), (1.10, 0.28, 0.97), (1.14, 0.55, 1.0)], 2)
    b.tube([*line, (1.13, 1.50, 0.98), (1.09, 2.30, 0.90)], 0.115, 10, "pipe")
    for y0, y1, r in ((0.56, 0.98, 0.155), (1.22, 1.42, 0.15)):
        b.tube([(1.14 - (y - 0.55) * 0.01, y, 1.0 - (y - 0.55) * 0.02) for y in (y0, y1)], r, 10, "sleeve", cap=True)
    b.lathe((1.02, 0.02, 0.66), [(0.19, 0.0, "sleeve"), (0.17, 0.05, "sleeve"), (0.11, 0.06, "sleeve")], 10)
    b.bone = "hose"
    b.tube(smooth(HOSE, 2), 0.125, 10, "hose")
    b.bone = "lines"
    b.tube(smooth([(1.46, 0.98, 0.70), (1.62, 0.98, 0.98), (1.90, 0.78, 0.86), (1.94, 0.60, 0.52)], 2), 0.026, 5, "conduit")
    b.tube([(1.36, -0.16, 0.62), (1.62, -0.24, 0.60), (1.72, -0.30, 0.36), (1.60, -0.42, 0.32), (1.46, -0.46, 0.32)], 0.028, 5, "conduit")
    b.bone = "conduits"
    b.tube([polar(cone_radius(z) + 0.055, a, z) for a, z in ((-122, 1.98), (-104, 0.62))], 0.024, 5, "conduit")
    b.tube([polar(cone_radius(z) + 0.055, -55, z) for z in (1.58, 0.62)], 0.022, 5, "conduit")
    top = [polar(1.02, 60, 1.62)] if damaged else [polar(0.62, 62, 2.42), polar(0.83, 62, 2.42)]
    b.tube([*top, polar(1.17, 62, 0.86), polar(1.17, 62, 0.64)], 0.032, 4, "conduit")
    b.bone = "feed"
    b.tube(smooth([polar(0.90, -72, 0.92), polar(1.08, -72, 0.95), polar(1.17, -72, 0.84), polar(1.18, -72, 0.64)], 2), 0.055, 7, "box")
    if damaged:
        b.bone = "plate"
        npp.wreck(b)


def chimney(b, npp, name, damaged):
    turn = GAPS[name] - GAP if damaged else 0.0
    a = math.radians(turn)
    x, y = CHIMNEYS[name]
    # The shapes of the Power Plant stand around TOWER.
    loc = (x + SMALL * TOWER[1] * math.sin(a), y - SMALL * TOWER[1] * math.cos(a), 0)
    b.bone = f"chimney {name}"
    with b.at(loc=loc, rot=(0, 0, turn), scale=SMALL):
        if damaged:
            keep = npp.SEGS, npp.SPLIT
            npp.SEGS, npp.SPLIT = 20, turned(SPLIT, GAP + 20)
            npp.split_chimney(b, small_shell())
            npp.SEGS, npp.SPLIT = keep
        else:
            b.lathe((*TOWER, 0), small_shell(), 20)


def at_chimney(name, azimuth, z, off=0.03):
    """Place on the wall of a small chimney; z in metres."""
    a, r = math.radians(azimuth), cone_radius(z / SMALL) * SMALL + off
    return (CHIMNEYS[name][0] + r * math.cos(a), CHIMNEYS[name][1] + r * math.sin(a), z)


def annex(b, npp, damaged):
    b.bone = "dish"
    b.lathe((*DISH, 0), [(DISH_RADIUS, 0.0, "plate"), (DISH_RADIUS, 0.075, "plate"), (1.36, 0.105, "plate"), (0.95, 0.155, "plate"), (0.40, 0.19, "plate"), (0.0, 0.19, "plate")], 36)
    for name in CHIMNEYS:
        chimney(b, npp, name, damaged)
    b.bone = "links"
    # Machine between the chimneys; nothing joins the two.
    b.box((0.32, 1.42, 0.42), (0.46, 0.44, 0.62), "box", taper=0.05)
    b.box((0.32, 1.42, 0.76), (0.34, 0.32, 0.09), "leg", taper=0.03)
    b.tube(smooth([(0.44, 1.24, 0.52), (0.52, 1.02, 0.54), (0.56, 0.86, 0.42), (0.56, 0.74, 0.16)], 2), 0.065, 8, "box")
    b.tube(smooth([(0.22, 1.24, 0.66), (0.16, 0.98, 0.70), (0.10, 0.78, 0.70)], 2), 0.055, 8, "pipe")
    # Two thin pipes down the right chimney, each on its own: out of the wall near the top and into its foot. One is torn off.
    b.bone = "loops"
    for azimuth, top in ((-58, 1.02), (-24, 0.88)):
        line = [(top, -0.02), (top - 0.025, 0.030), (top - 0.07, 0.040), (0.34, 0.040), (0.29, 0.0)]
        if damaged and azimuth == -58:
            line = [(0.66, 0.075), (0.56, 0.045), (0.34, 0.040), (0.29, 0.0)]
        b.tube([at_chimney("right", azimuth, z, off) for z, off in line], 0.021, 6, "conduit", cap=damaged)
    b.tube([at_chimney("rear", *p) for p in ((-88, 0.42), (-84, 1.05))], 0.016, 5, "conduit")
    if damaged:
        for x, y, s, part in ((1.32, 0.42, 0.10, "ring"), (1.62, 0.94, 0.08, "tower"), (0.92, 0.72, 0.07, "tower"), (1.86, 0.86, 0.09, "plate"), (1.72, 0.42, 0.06, "plate")):
            on = math.hypot(x - DISH[0], y - DISH[1]) < DISH_RADIUS
            b.box((x, y, s * 0.25 + 0.09 * on), (s, s * 0.8, s * 0.5), part, yaw=x * 200, taper=s * 0.16)


def shape(b, variant):
    npp = power_plant()
    damaged = variant == "damaged"
    with b.at(loc=(0, BACK_BY, 0)):
        plant(b, npp, damaged)
    annex(b, npp, damaged)


def lights(b, damaged):
    """As on the Power Plant: strips in front of the lamps, and shells that darken the rings once per cycle."""
    uv = b.bm.loops.layers.uv.get("UVMap") or b.bm.loops.layers.uv.new("UVMap")

    def polar(r, azimuth, z):
        a = math.radians(azimuth)
        return (TOWER[0] + r * math.cos(a), TOWER[1] + r * math.sin(a), z)

    def shell(gap, segs):
        first = len(b.bm.faces)
        b.lathe((*TOWER, 0), [(r + 0.010, z, "light") for r, z in RINGS] + [(0.585, 2.856, "light"), (0.54, 2.805, "light")], segs)
        b.bm.faces.ensure_lookup_table()

        def dims(vert):
            if gap is None:
                return 1.0
            off = math.degrees(math.atan2(vert.co.y - TOWER[1], vert.co.x - TOWER[0])) - gap
            return min(1.0, max(0.0, (abs((off + 180) % 360 - 180) - 25) / 12))

        for f in b.bm.faces[first:]:
            for loop in f.loops:
                loop[uv].uv = (2 + dims(loop.vert), 0.5)
        for f in [f for f in b.bm.faces[first:] if all(loop[uv].uv.x < 2.001 for loop in f.loops)]:
            b.bm.faces.remove(f)

    with b.at(loc=(0, BACK_BY, 0)):
        for row, z in enumerate(LAMP_ROWS):
            for column, azimuth in enumerate(LAMP_AZIMUTHS):
                if damaged and (row, column) in DEAD_LAMPS:
                    continue
                half, r = 3 * LAMP_HALF_ANGLE, 0.012
                f = b.face([b.bm.verts.new(polar(cone_radius(z + dz) + r, azimuth + da * half, z + dz)) for dz, da in ((-0.05, -1), (-0.05, 1), (0.05, 1), (0.05, -1))], "light")
                for loop, (u, w) in zip(f.loops, ((0, 0.02), (1, 0.02), (1, 0.98), (0, 0.98))):
                    loop[uv].uv = (u, row + w)
        shell((SPLIT[-1][1] + SPLIT[-1][2]) / 2 if damaged else None, 32)
    for name, (x, y) in CHIMNEYS.items():
        with b.at(loc=(x, y - SMALL * TOWER[1], 0), scale=SMALL):
            shell(GAPS[name] if damaged else None, 20)


# --- Buildup, after the 19 frames of the sprite.

FIN_START = {"left": 4.8, "far_left": 6.0, "front": 7.2, "back": 9.6, "right": 11.0}


def fin(azimuth, start):
    """Comes out of its slot standing on end, slides down the wall and folds out."""
    a = math.radians(azimuth)

    def pose(f):
        inside = -0.55 * (1 - ramp(f, start, start + 0.9))
        up = 0.62 * (1 - ramp(f, start + 0.5, start + 1.9, "smooth")) - 30.0 * (f < start)
        angle = -98 * (1 - ramp(f, start + 1.4, start + 3.2, "smooth"))
        return (inside * math.cos(a), inside * math.sin(a), up), math.radians(angle), (1, 1, 1)

    axis = (-math.sin(a), math.cos(a), 0)
    return Bone((TOWER[0] + 1.02 * math.cos(a), TOWER[1] + BACK_BY + 1.02 * math.sin(a), 0.05), pose, axis)


def grow(start, end):
    def pose(f):
        return (0, 0, -30.0 * (f < start)), 0, (1, 1, max(0.02, ramp(f, start, end, "smooth")))

    return pose


def buildup():
    from mathutils import Vector

    tower = (TOWER[0], TOWER[1] + BACK_BY, 0)

    def plate(f):
        """Waits inside the tower's foot and grows out from under it."""
        s = mix(0.42, 1, ramp(f, 7.0, 10.4, "smooth"))
        return (0, 0, -30.0 * (f < 6.9)), 0, (s, s, 1)

    def dish(f):
        s = max(0.02, ramp(f, 1.0, 2.4))
        return (0, 0, -0.2 * (1 - ramp(f, 1.0, 1.6))), 0, (s, s, 1)

    out = {
        "tower": Bone(tower, rise(2.95, 1.0, 5.2)), "plate": Bone(tower, plate), "legs": Bone((0, 0, 0), late(0.6, 11.6, 13.8)), "vent": Bone((0, 0, 0), late(0.12, 13.0, 14.0)),
        "box": Bone((0, 0, 0), late(0.5, 13.2, 15.0)), "feed": Bone((0, 0, 0), late(0.5, 13.8, 15.4)), "pipe": Bone((0, 0, 0), late(1.25, 14.0, 16.6)),
        "hose": Bone((0, 0, 0), late(1.15, 15.4, 18.0)), "lines": Bone((0, 0, 0), late(1.1, 16.4, 18.6)), "conduits": Bone((*tower[:2], PLATE_EDGE), grow(13.0, 16.4)),
        "dish": Bone((*DISH, 0), dish), "chimney right": Bone((0, 0, 0), late(1.60, 3.4, 7.4)), "chimney rear": Bone((0, 0, 0), late(1.60, 6.6, 10.2)),
        "links": Bone((0, 0, 0), late(1.25, 10.8, 14.0)), "loops": Bone((0, 0, 0.18), grow(12.0, 15.0)),
    }
    for name, (azimuth, _, _) in FINS.items():
        bone = fin(azimuth, FIN_START[name])
        bone.axis = Vector(bone.axis)
        out[f"fin {name}"] = bone
    return 19, out


# --- Paint


class View:
    """Some texels of the painter as if they stood in the place of the Power Plant: its paint functions work on them."""

    def __init__(self, t, where, center, turn, scale, onto):
        import numpy as np

        self.__dict__.update({k: v for k, v in t.__dict__.items() if k != "p"})
        self.t, self.where = t, where
        c, s = math.cos(math.radians(-turn)), math.sin(math.radians(-turn))
        q = (t.p - np.array((*center, 0), np.float32)) / scale
        self.p = np.stack([q[:, 0] * c - q[:, 1] * s + onto[0], q[:, 0] * s + q[:, 1] * c + onto[1], q[:, 2]], 1).astype(np.float32)

    def __getitem__(self, names):
        return self.t[names] & self.where


def rings(t, ang):
    import numpy as np
    from paint_lib import line, step

    s = t["ring"]
    z, r = t.p[s, 2], np.hypot(t.p[s, 0] - TOWER[0], t.p[s, 1] - TOWER[1])
    t.col[s] *= (1 - 0.75 * step(0.030, 0.008, np.abs(z - 2.668)) * (r > 0.66))[:, None]
    t.col[s] *= (1 - 0.4 * line(ang[s] + 7, 30, 0.8))[:, None]
    s = t["foot"]
    joint = line(ang[s] + 22.5, 45, 1.0)
    t.col[s] *= (1 - 0.5 * joint[:, None]) * (0.55 + 0.45 * step(0.0, 0.2, t.p[s, 2]))[:, None]


def paint(t, variant):
    import numpy as np
    import nod_power_plant_paint as npp
    from paint_lib import RUST, around, line, metal, mix, noise, rgb, step, team_paint
    from scipy.spatial import cKDTree

    damaged = variant == "damaged"
    p, z = t.p, t.p[:, 2]
    PALE = npp.PALE
    far = {n: np.hypot(p[:, 0] - x, p[:, 1] - y) for n, (x, y) in {**CHIMNEYS, "big": (TOWER[0], TOWER[1] + BACK_BY)}.items()}
    nearest = {n: far[n] / (1.17 if n == "big" else 1.17 * SMALL) for n in far}
    own = {n: nearest[n] == np.min(list(nearest.values()), axis=0) for n in nearest}
    dish = (z < 0.25) & (np.hypot(p[:, 0] - DISH[0], p[:, 1] - DISH[1]) < DISH_RADIUS + 0.02)
    towers = t["tower band ring inside foot wall"]
    big = View(t, np.where(towers, own["big"], ~dish), (0, BACK_BY), 0, 1, (0, 0))
    metal(t, t["foot"], PALE * 0.72, 0.8, 0.6, 0.4)
    metal(t, t["band"], rgb(24, 24, 26), 0.5, 0.6, 0.2)
    team_paint(t, t["ring"], 0.88, 0.70)
    team_paint(t, t["fin"], 0.86, 0.66)
    metal(t, t["leg"], PALE * 0.80, 0.9, 0.6, 0.4)
    metal(t, t["box"], rgb(30, 30, 36), 0.9, 0.55, 0.3)
    metal(t, t["under"], rgb(34, 34, 40), 0.3, 0.9, 0.1)
    metal(t, t["pipe"], rgb(74, 60, 44), 1.0, 0.6, 0.5)
    metal(t, t["sleeve"], PALE * 0.95, 1.0, 0.45, 0.5)
    metal(t, t["conduit"], rgb(186, 186, 196), 0.5, 0.45, 0.4)
    # Only seen during the buildup, before other parts shade them.
    t.ao[t["foot"] & (z > 0.06)] = 1.0
    s = t["plate"] & dish
    t.ao[s] = np.maximum(t.ao[s], step(0.70, 0.30, np.min([nearest["right"][s], nearest["rear"][s]], axis=0) * SMALL))
    ang, _, streaks = around(big.p, *TOWER)
    npp.tower(big, ang, streaks, damaged)
    npp.plate(big, damaged)
    rings(big, ang)
    s = t["band"]
    t.h[s] += 0.006 * line(z[s], 0.06, 0.02)
    # The dish has the paint of the plate, without its louvres and with less yellow.
    view = View(t, dish, DISH, 180, DISH_RADIUS / PLATE_RADIUS, PLATE)
    npp.plate(view, damaged)
    keep = npp.FINS, npp.LAMP_ROWS
    npp.FINS, npp.LAMP_ROWS = {}, ()
    views = {}
    for name, center in CHIMNEYS.items():
        turn = GAPS[name] - GAP if damaged else 0
        view = views[name] = View(t, towers & own[name], center, turn, SMALL, TOWER)
        a, _, streaks = around(view.p, *TOWER)
        npp.tower(view, a, streaks, False)
        rings(view, a)
        s = view["inside"]
        t.col[s] = rgb(84, 82, 78) * (0.5 + noise(p[s], (6, 6, 1.5), 4, 9))[:, None] * step(1.75, 2.75, view.p[s, 2])[:, None]
        t.rough[s] = 0.95
    npp.FINS, npp.LAMP_ROWS = keep
    s = big["inside"]
    t.col[s] = rgb(84, 82, 78) * (0.5 + noise(p[s], (6, 6, 1.5), 4, 9))[:, None] * step(1.75, 2.75, z[s])[:, None]
    t.col[s] *= 1 - 0.5 * line(ang[s], 15, 1.6)[:, None]
    t.rough[s] = 0.95
    s = t["fin"]
    t.col[s] *= (0.62 + 0.38 * step(0.0, 0.30, z[s]))[:, None]
    s = t["leg"] & (np.abs(t.n[:, 2]) < 0.5) & (z > 0.14) & (z < 0.36)
    slat = line(z[s], 0.055, 0.024)
    t.col[s] *= 1 - 0.6 * slat[:, None]
    t.h[s] -= 0.010 * slat
    s = t["box"] & (np.abs(p[:, 0] - 0.32) < 0.25) & (p[:, 1] > 1.18) & (z > 0.45) & (z < 0.70) & (np.abs(t.n[:, 2]) < 0.5)
    slat = line(z[s], 0.060, 0.026)
    t.col[s] = mix(t.col[s] * 1.5, rgb(12, 12, 14), slat)
    t.h[s] -= 0.010 * slat
    s = t["pipe sleeve"]
    t.col[s] = mix(t.col[s], RUST, 0.5 * step(0.55, 0.72, noise(p[s], 7, 4, 10)))
    # Ribs along the hose.
    metal(t, t["hose"], rgb(46, 46, 54), 0.4, 0.7, 0.1)
    s = t["hose"]
    path = np.array(smooth(HOSE, 60)) + (0, BACK_BY, 0)
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    rib = 0.5 + 0.5 * np.cos(length[cKDTree(path).query(p[s], workers=8)[1]] / 0.075 * 2 * np.pi)
    t.col[s] *= (0.35 + 1.0 * step(0.25, 0.75, rib))[:, None]
    t.h[s] += 0.014 * rib
    if damaged:
        npp.damage(big, ang)
        for view in views.values():
            npp.damage(view, npp.turn(around(view.p, *TOWER)[0], GAP + 20))
