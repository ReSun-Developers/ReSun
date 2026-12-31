"""Nod laser fence post, one cell. After the original (NAPOST): the beds of two fences cross under a dark dome, a head on
a ribbed neck carries two horns, and a slim mast stands on each side. A mast with a fence before it shows its emitters;
they and the neck glow only while the post has power."""
import math

import kit
import walls
from buildup_poses import Bone, late, rise

import nod_laser_fence as fence

NAME = "nod_laser_fence_post"
FOLDER, ART = "structures/nod", "structures/nod/nod_laser_fence_post_art.tres"
AO_IN_COLOUR = 0.0
SIZE = {"": 1024, "damaged": 1024, "energy": 256, "energy_damaged": 256}
VARIANTS = ("", "damaged", "energy", "energy_damaged")
PARTS = ["rail", "bed", "bar", "beam", "debris", "dome", "neck", "head", "rim", "horn", "mast", "node", "hot", "torn", "hole", "blue", "coil"]
CONNECTS = fence.CONNECTS
ALWAYS = [(0, 0xFFFF)]
PIECES = {"base": (0, ALWAYS), "dome": (0, ALWAYS), "masts": (0, ALWAYS), "head": (0, ALWAYS), "arm": (6, walls.ARM)}
DOME = (0.92, 0.92, 0.66)  # size of the dome against the measures in dome()
MAST = 0.84  # distance of the masts from the middle
RINGS, PITCH = 3, 0.132  # rings of light that make up the pulse, lowest first; the dark neck shows between them
HORNS = ((0.14, 0.14), (-0.14, -0.14))
# Bolts between the horns: (along the line through both, height); the horns stand at +-0.2 and end at 2.24.
BOLTS = {
    "wave": [(-0.27, 2.20), (-0.15, 2.17), (-0.09, 1.99), (0.0, 2.10), (0.07, 1.97), (0.15, 2.15), (0.28, 2.24)],
    "dip": [(-0.21, 2.22), (-0.12, 2.12), (-0.06, 1.95), (0.03, 1.91), (0.11, 2.08), (0.21, 2.20)],
    "bow": [(-0.21, 2.00), (-0.27, 2.17), (-0.17, 2.36), (-0.04, 2.31), (0.08, 2.40), (0.22, 2.29), (0.21, 2.04)],
    "climb": [(-0.03, -0.16), (0.03, -0.07), (-0.03, 0.03), (0.035, 0.16)],
}
STARS = [(MAST, 0), (0, MAST), (-MAST, 0), (0, -MAST)]
TIP = 1.40  # height of the stars on the masts
SPARKS = ((0.23, -0.17, 0.82), (0.15, -0.24, 0.56))
STEPS, LOOP = 12, 3.2  # NAPOST_A: 12 frames of 4/15 s


def base(b, damaged):
    for k in range(4):
        with b.at(rot=(0, 0, 90 * k)):
            for s in (-1, 1):
                fence.rail(b, s, 0.56, 1.0)  # begins under the slab
            # Two bars of the bed, as the fence goes on with them.
            b.face([b.bm.verts.new(p) for p in ((-0.36, 0.58, 0.012), (0.36, 0.58, 0.012), (0.36, 1.0, 0.012), (-0.36, 1.0, 0.012))], "bed")
            for y in (0.68, 0.875):
                if damaged and (k, y) == (3, 0.68):
                    continue
                lo = [(-0.355, y - 0.085, 0.012), (0.355, y - 0.085, 0.012), (0.355, y + 0.085, 0.012), (-0.355, y + 0.085, 0.012)]
                b.prism(lo, [(px * 1.0, y + (py - y) * 0.65, 0.055) for px, py, _ in lo], "bar")
    c = 0.605
    b.prism([(-c, -c, 0), (c, -c, 0), (c, c, 0), (-c, c, 0)], [(0.02 - c, 0.02 - c, 0.075), (c - 0.02, 0.02 - c, 0.075), (c - 0.02, c - 0.02, 0.075), (0.02 - c, c - 0.02, 0.075)], "rail")


def drop_scraps(b, first):
    """After kit.burst(): takes away what hangs on the shell by one corner only."""
    import bmesh

    b.bm.faces.ensure_lookup_table()
    left, groups = set(b.bm.faces[first:]), []
    while left:
        group, todo = set(), [left.pop()]
        while todo:
            f = todo.pop()
            group.add(f)
            near = {g for e in f.edges for g in e.link_faces if g in left}
            left -= near
            todo += near
        groups.append(group)
    groups.sort(key=len)
    bmesh.ops.delete(b.bm, geom=[f for g in groups[:-1] for f in g], context="FACES")
    b.bm.verts.ensure_lookup_table()
    b.bm.faces.ensure_lookup_table()


def dome(b, damaged):
    profile = [(0.67, 0.02), (0.668, 0.11), (0.635, 0.215), (0.575, 0.32), (0.49, 0.41), (0.385, 0.48), (0.24, 0.53)]
    collar = [(0.24, 0.53, "neck"), (0.235, 0.56, "neck"), (0.19, 0.56, "neck")]
    if not damaged:
        b.lathe((0, 0, 0), [(r, z, "dome") for r, z in profile] + collar[1:], 28)
        b.lathe((0, 0, 0), [(0.225, 0.50, "node"), (0.0, 0.50, "node")], 14)  # a dark lid in the collar, until the neck stands there
        return
    # The same shell, blown open towards the camera; dark works behind it.
    b.bm.faces.ensure_lookup_table()
    first = len(b.bm.faces)
    b.lathe((0, 0, 0), [(r, z, "dome") for r, z in profile], 28)

    def inside(p):
        a = math.degrees(math.atan2(p.y, p.x))
        u, v = (a + 48 + 4 * math.sin(p.z * 23)) / 25, (p.z - 0.25) / 0.15
        turn = math.atan2(v, u)
        return math.hypot(u, v) < 1 + 0.13 * math.sin(5 * turn + 0.8) + 0.10 * math.sin(9 * turn + 2.0)

    kit.burst(b, first, inside, (0, 0, 0.05), 0.05, 0.06, 4)
    drop_scraps(b, first)
    b.lathe((0, 0, 0), collar, 28)
    b.lathe((0, 0, 0), [(0.52, 0.02, "hole"), (0.49, 0.20, "hole"), (0.36, 0.38, "hole"), (0.18, 0.46, "hole")], 14)
    # A bent rib and pipes inside.
    for a, lean in ((-62, 7), (-35, -9)):
        c, d, e, g = math.cos(math.radians(a)), math.sin(math.radians(a)), math.cos(math.radians(a + lean)), math.sin(math.radians(a + lean))
        b.tube([(0.57 * c, 0.57 * d, 0.06), (0.55 * e, 0.55 * g, 0.22), (0.43 * c, 0.43 * d, 0.37)], 0.020, 5, "node")
    b.tube([(0.10, -0.54, 0.15), (0.30, -0.42, 0.20), (0.46, -0.30, 0.15), (0.54, -0.12, 0.20)], 0.034, 6, "node")


def head(b, damaged):
    ribs = [(0.150, 0.340, "coil")]
    for i in range(6):
        z = 0.405 + 0.094 * i
        ribs += [(0.190, z, "neck"), (0.190, z + 0.030, "neck"), (0.140, z + 0.045, "coil")]
    ribs[-1] = (*ribs[-1][:2], "neck")
    ribs.append((0.135, 0.985, "neck"))
    b.lathe((0, 0, 0), ribs + [(0.0, ribs[-1][1], "node")] * damaged, 12)
    pot = [(0.13, 0.98, "head"), (0.23, 1.06, "head"), (0.285, 1.18, "head"), (0.285, 1.38, "head"), (0.265, 1.44, "rim"), (0.34, 1.475, "rim"),
           (0.345, 1.52, "rim"), (0.27, 1.53, "head"), (0.22, 1.47, "node"), (0.0, 1.45, "node")]
    # Broken off its neck it leans over, turned about the lower rim.
    with b.at(loc=(-0.11, 0.05, 0.02), rot=(6, 9, 0)) if damaged else b.at():
        b.lathe((0, 0, 0), pot, 16)
        for k, (x, y) in enumerate(HORNS):
            broken = damaged and k == 0
            b.lathe((x, y, 0), [(0.050, 1.45, "horn"), (0.045, 1.66, "horn"), (0.068, 1.70, "node"), (0.060, 1.80, "node"), (0.034, 1.83, "horn")]
                    + ([(0.030, 1.88, "horn"), (0, 1.86, "horn")] if broken else [(0.028, 2.02, "horn"), (0.0, 2.24, "horn")]), 8)
    if damaged:
        b.beam((0.52, -0.60, 0.12), (0.80, -0.44, 0.10), 0.05, 0.05, "horn")


def masts(b, damaged):
    for k, (x, y) in enumerate(STARS):
        short = damaged and k == 3
        b.lathe((x, y, 0), [(0.10, 0.05, "mast"), (0.095, 0.13, "mast"), (0.050, 0.17, "mast")]
                + ([(0.046, 0.70, "mast"), (0.0, 0.76, "mast")] if short else
                   [(0.046, 0.98, "node"), (0.105, 1.03, "node"), (0.105, 1.09, "node"), (0.044, 1.14, "mast"), (0.050, 1.30, "mast"), (0.0, 1.58, "mast")]), 8)
    if damaged:
        for x, y, s, yaw, what in ((0.62, -0.66, 0.15, 20, "debris"), (0.40, -0.78, 0.11, 60, "debris"), (0.76, -0.30, 0.10, 35, "debris")):
            b.box((x, y, 0.07 + s * 0.2), (s, s * 0.8, s * 0.5), what, yaw=yaw, taper=s * 0.14)


def star(b, at, r, part, long=1.0):
    x, y, z = at
    ring = [b.bm.verts.new((x + r * 0.5 * dx, y + r * 0.5 * dy, z)) for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    up, down = b.bm.verts.new((x, y, z + r * long)), b.bm.verts.new((x, y, z - r * long))
    for i in range(4):
        j = (i + 1) % 4
        b.face((ring[i], ring[j], up), part)
        b.face((ring[j], ring[i], down), part)


def arm(b):
    """Emitters of the mast towards +Y. Their nozzles reach the border of the cell, where the beams of the section start."""
    y = MAST + 0.075
    b.box((0, y - 0.02, 0.72), (0.05, 0.05, 0.84), "node")
    b.beam((0, y + 0.012, 0.32), (0.0001, y + 0.012, 1.12), 0.016, 0.016, "hot")
    for z in fence.BEAMS:
        b.box((0, y - 0.02, z), (0.085, 0.07, 0.07), "node")
        star(b, (0, y + 0.03, z), 0.085, "hot", 1.25)
        b.tube([(0, y, z), (0, 1.0, z)], 0.028, 6, "beam", cap=True)


def bolt(b, points, seed, r=0.027):
    """Bolt in the plane of the horns."""
    k = math.sqrt(0.5)
    path = [(k * s + 0.02 * math.sin(seed + 5.1 * i), k * s - 0.02 * math.sin(seed + 5.1 * i), z) for i, (s, z) in enumerate(points)]
    b.tube(path, [r * (0.45 if i in (0, len(path) - 1) else 1.0) for i in range(len(path))], 3, "blue")


def ring(b, i, sides):
    b.bone = f"ring{i}"
    b.lathe((0, 0, 0.38 + PITCH * i), [(r, z, "blue") for r, z in ((0.180, 0.002), (0.212, 0.0), (0.217, 0.020), (0.180, 0.025))], sides)


def energy(b, damaged):
    if damaged:
        # A thin pulse that dies on the broken neck, sparks there, and bits of an arc at the whole horn.
        for i in range(2):
            ring(b, i, 12)
        for i, (x, y, z) in enumerate(SPARKS):
            b.bone = f"spark{i}"
            star(b, (x, y, z), 0.25, "blue")
            b.tube([(x - 0.10, y - 0.02, z - 0.13), (x + 0.03, y - 0.03, z - 0.05), (x - 0.03, y - 0.02, z + 0.06), (x + 0.09, y, z + 0.15)], [0.006, 0.022, 0.022, 0.006], 3, "blue")
        b.bone = "climb"
        bolt(b, [(s, z + 2.0) for s, z in BOLTS["climb"]], 2.0)
        b.bone = "bow"
        bolt(b, BOLTS["bow"][1:5], 4.0, 0.022)
        return
    for i in range(RINGS):
        ring(b, i, 16)
    for i, (name, points) in enumerate(BOLTS.items()):
        b.bone = name
        bolt(b, [(s, z + 2.0) for s, z in points] if name == "climb" else points, 1.0 + 2.7 * i)
    for i, (x, y) in enumerate(STARS):
        b.bone = f"star{i}"
        star(b, (x, y, TIP), 0.20, "blue", 1.1)


def shape(b, variant):
    if variant.startswith("energy"):
        energy(b, variant.endswith("damaged"))
        return
    for name, build in (("base", base), ("dome", dome), ("masts", masts), ("head", head)):
        b.bone = name
        with b.at(scale=DOME) if name == "dome" else b.at():
            build(b, variant == "damaged")
    b.bone = "arm"
    with b.at(loc=(6, 0, 0)):
        arm(b)


def shown(on, size=1.0):
    k = size if on else 0.001
    return (k, k, k)


def ramp(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def flash(step, start, end, seed=0.0):
    """Size of a bolt that burns between two steps of the original: there at once, trembling, gone at once."""
    if not start <= step < end:
        return 0.0
    return 0.90 + 0.14 * math.sin(seed + 9.0 * step)


def climbing(step, rings, top, speed):
    """The pulse comes out of the dome at step 10 of 12 and goes up evenly. A ring at the height `top` gets narrower
    and is gone, inside the bowl of the head; under the dome it is out of sight."""
    pose = {}
    for i in range(rings):
        rest = 0.38 + PITCH * i
        z = 0.348 - PITCH * (rings - 1) + speed * ((step - 10) % STEPS)
        z += PITCH * i
        k = ramp(0.22, 0.30, z) * (1 - ramp(top + 0.08, top + 0.13, z))
        wide = k * (1 - 0.34 * ramp(top - 0.02, top + 0.08, z))
        pose[f"ring{i}"] = ((0, 0, z - rest if k else 0.0), (0, 0, 0), (max(wide, 0.001), max(wide, 0.001), max(k, 0.001)))
    return pose


def flow(t):
    """One pulse of light climbs from the dome up the neck into the head, then the neck is dark. The masts flash with it,
    the near ones first; bolts between the horns all the time. Steps and shapes as in the original."""
    step = t * STEPS % STEPS
    pose = climbing(step, RINGS, 0.98, 0.130)
    for i in range(4):
        first = 0.9 if i in (0, 3) else 1.9
        size = ramp(first, first + 0.35, step) * (1 - ramp(first + 0.8, 5.6, step))
        pose[f"star{i}"] = ((0, 0, 0), (0, 0, 0), shown(size > 0.02, max(size, 0.001)))
    for name in BOLTS:
        pose[name] = ((0, 0, 0), (0, 0, 0), shown(False))
    along = math.sqrt(0.5)
    for name, start, end, low, high, turn, wide, tall in (
        ("climb", 0.0, 0.9, 0.02, 0.24, 0, 1.0, 1.0), ("wave", 1.0, 1.95, 0.0, 0.05, 0, 1.0, 1.0), ("climb", 2.0, 2.9, -0.08, 0.22, 180, 1.0, 1.0),
        ("bow", 3.0, 4.1, -0.05, 0.05, 0, 1.0, 1.0), ("dip", 5.0, 5.95, 0.0, 0.07, 0, 1.0, 1.05), ("bow", 7.0, 7.9, -0.06, 0.02, 180, 1.0, 0.55),
        ("dip", 9.0, 9.95, 0.02, 0.08, 180, 1.1, 0.75), ("climb", 10.2, 10.8, -0.10, 0.10, 0, 0.8, 0.8), ("bow", 11.0, 11.95, -0.12, -0.04, 0, 1.0, 0.75),
    ):  # fmt: skip
        size = flash(step, start, end, start)
        if size:
            x = (0.20 * along if turn == 0 else -0.20 * along) if name == "climb" else 0.0
            rise = low + (high - low) * (step - start) / (end - start)
            pose[name] = ((x, x, rise), (0, 0, turn), (wide * size, wide * size, tall * size))
    return pose


def flicker(t):
    """Broken: the pulse is thin, stutters and dies half way up; sparks where it ends."""
    step = t * STEPS % STEPS
    pose = climbing(step, 2, 0.70, 0.105)
    for name, (move, turn, (wide, _, tall)) in pose.items():
        # Never narrower than the ribs of the neck, or the ring is lost in it.
        k = math.sin(7.0 * step + 1.0)
        pose[name] = (move, turn, (wide * (0.98 + 0.02 * k), wide * (0.98 + 0.02 * k), tall * (0.85 + 0.30 * k)))
    for i, times in enumerate((((3.9, 4.7), (11.2, 11.6)), ((6.0, 6.8), (9.0, 9.5)))):
        size = max(flash(step, a, b, a) * (1 - 0.6 * (step - a) / (b - a)) for a, b in times)
        pose[f"spark{i}"] = ((0, 0, 0), (0, 0, 40 * step), shown(size, size))
    # The head leans: the tip of the whole horn is at (0.10, -0.32, 2.23).
    size = flash(step, 1.0, 2.7)
    pose["climb"] = ((0.07, -0.31, 0.13 * (step - 1.4)), (0, 0, 0), shown(size, size))
    size = max(flash(step, 3.0, 3.7), 0.6 * flash(step, 7.0, 7.4), 0.6 * flash(step, 10.9, 11.4))
    pose["bow"] = ((0.29, -0.13, 0.0), (0, 0, 0), shown(size, size))
    return pose


def pivots(names):
    return {n: (None, p) for n, p in names.items()}


RING_PIVOTS = {f"ring{i}": (0, 0, 0.38 + PITCH * i) for i in range(RINGS)}
BOLT_PIVOTS = {"wave": (0, 0, 2.10), "dip": (0, 0, 2.10), "bow": (0, 0, 2.20), "climb": (0, 0, 2.0)}
LOOPS = {
    "energy": (pivots({**RING_PIVOTS, **BOLT_PIVOTS, **{f"star{i}": (x, y, TIP) for i, (x, y) in enumerate(STARS)}}), {"flow": (LOOP, flow)}),
    "energy_damaged": (pivots({**{f"ring{i}": RING_PIVOTS[f"ring{i}"] for i in range(2)}, **{f"spark{i}": p for i, p in enumerate(SPARKS)},
                               "climb": BOLT_PIVOTS["climb"], "bow": (-0.10, -0.10, 2.20)}), {"flicker": (LOOP, flicker)}),
}
CLIP_DATA = {"energy": {"hidden_offline": True}}
NO_SHADOW = ("energy", "energy_damaged")


def buildup():
    away = lambda f: ((0, 0, -30.0), 0, (0.001, 0.001, 0.001))  # noqa: E731
    return 12, {"base": Bone((0, 0, 0), rise(0.10, 1, 2)), "dome": Bone((0, 0, 0), rise(0.60, 1.6, 5, spread=0.5)),
                "masts": Bone((0, 0, 0), late(1.62, 2.6, 8)), "head": Bone((0, 0, 0), late(1.75, 4.5, 12)), "arm": Bone((6, 0, 0), away)}


def paint(t, variant):
    from paint_lib import fractures, line, mix, noise, rgb, step

    import numpy as np

    p = t.p
    x, y, z = p.T
    if variant.startswith("energy"):
        t.col[:], t.rough[:] = rgb(40, 52, 150), 0.5
        t.glow[:] = mix(rgb(34, 48, 250), rgb(170, 190, 255), step(0.45, 0.60, noise(p, 9, 2, 71)))
        # The pulse: the top ring is nearly white, those below it are deeper blue.
        last = 2 if variant.endswith("damaged") else RINGS
        s = (np.hypot(x, y) < 0.225) & (z < 0.38 + PITCH * last - 0.05)
        up = np.floor((z[s] - 0.375) / PITCH) / (last - 1)
        t.glow[s] = mix(mix(rgb(22, 30, 240), rgb(66, 86, 250), step(0.0, 0.5, up)), rgb(84, 104, 250) if variant.endswith("damaged") else rgb(135, 152, 250), step(0.5, 1.0, up))
        t.ao[:] = 1.0
        return
    from materials_nod import nod_black, nod_grime, nod_steel

    import materials as m

    damaged = variant == "damaged"
    fence.paint_bed(t, damaged, True)
    angle, r = np.degrees(np.arctan2(y, x)), np.hypot(x, y)
    # The dome: a smooth cap of dark steel on a skirt of eight plates; streaks run down it, dust lies where it flattens out.
    s = t["dome"]
    brow = 0.26
    for k in range(9):
        one = s & (z > brow if k == 8 else (z <= brow) & (np.floor((angle + 180) / 45) % 8 == k))
        m.coat(t, one, "nod_main", -12 + 3 * ((k * 0.618) % 1), 20 + k)
    seam = np.radians(np.minimum((angle[s] + 180) % 45, 45 - (angle[s] + 180) % 45)) * r[s]
    m.seam(t, s, np.where(z[s] < brow, np.minimum(seam, brow - z[s]), z[s] - brow), "flap")
    t.h[s] *= 0.5
    nod_grime(t, s, np.radians(angle[s]) * 0.6, z[s] - 0.6 * r[s], 0.7, 9)
    m.darken(t, s, 6 * step(0.30, 0.02, z[s]) + 6 * (noise(p[s], 2.2, 3, 90) - 0.5))
    m.smudge(t, s, "mud", 0.45 * step(0.16, 0.0, z[s] + 0.10 * (noise(p[s], 6, 4, 91) - 0.5)))
    t.rough[s] = np.clip(t.rough[s] + 0.12, 0, 0.9)
    # Ribs and masts as paint, not as bare metal, which mirrors the ground and looks like wood.
    nod_steel(t, t["neck"], "nod_panel", 8.0, 0.8, 0.34)
    # The neck has no light of its own: between two pulses of the energy model it is dark.
    nod_steel(t, t["coil"], "machinery", -8.0)
    s = t["head"]
    nod_steel(t, s, "nod_light", -2.0)
    nod_grime(t, s, np.radians(angle[s]) * 0.28, z[s], 0.9, 11)
    slot = s & (z > 1.10) & (z < 1.52)
    nod_black(t, slot, step(13, 11.5, np.abs((angle[slot] + 45) % 90 - 45)) * step(1.15, 1.16, z[slot]) * step(1.37, 1.36, z[slot]))
    nod_steel(t, t["horn"], "nod_panel", 2.0)
    s = t["mast"]
    nod_steel(t, s, "nod_panel", 9.0, 1.0)
    around = np.stack([x[s] * 9, y[s] * 9, z[s] * 2.2], 1).astype(np.float32)
    m.darken(t, s, 9 * line(z[s], 0.13, 0.016) + 9 * step(0.50, 0.68, noise(around, 1.0, 3, 92)) + 8 * step(0.25, 0.05, z[s]))
    t.h[s] -= 0.003 * line(z[s], 0.13, 0.016)
    nod_steel(t, t["node"], "machinery", -16.0, 0.6, 0.6)
    s = t["rim"]
    nod_steel(t, s, "nod_panel", 36.0, 0.6, 0.36)
    m.darken(t, s, 9 * step(0.55, 0.70, noise(p[s], 13, 4, 93)))
    t.glow[s] = rgb(205, 212, 240) * (0.05 if damaged else 0.15)
    s = t["beam"]
    # Dark glass without power.
    t.glow[s], t.col[s], t.rough[s], t.ao[s] = rgb(255, 84, 14), rgb(50, 32, 32), 0.25, 1.0
    s = t["hot"]
    # Emitters: white in the middle, then yellow, orange towards the points; the rod between them is red.
    far = np.min([np.sqrt((x[s] - 6) ** 2 + (y[s] - MAST - 0.105) ** 2 + (z[s] - h) ** 2) for h in fence.BEAMS], 0)
    c = mix(rgb(255, 250, 220), rgb(255, 196, 60), step(0.018, 0.048, far))
    t.glow[s] = mix(c, rgb(255, 74, 14), step(0.050, 0.100, far))
    t.col[s], t.rough[s], t.ao[s] = rgb(58, 46, 42), 0.25, 1.0
    s = t["debris"]
    if s.any():
        fence.rubble(t, s)
    s = t["torn"]
    if s.any():
        m.coat(t, s, "nod_light", -5)
        m.darken(t, s, 26 * (noise(p[s], 22, 4, 94) - 0.5) + 12 * step(0.42, 0.58, noise(p[s], 6, 3, 97)))
        t.rough[s], t.metal[s] = 0.85, 0.1
    if damaged:
        s = t["dome head"]
        crack = (fractures(p * 1.1) * step(0.50, 0.62, noise(p, 1.9, 2, 32)))[s]
        m.darken(t, s, 13 * crack)
        t.h[s] -= 0.004 * crack
        d = np.sqrt((x - 0.36) ** 2 + (y + 0.40) ** 2 + (z - 0.17) ** 2) + 0.45 * (noise(p, 6, 4, 33) - 0.5)
        soot = np.maximum(~t["torn neck coil"] * step(0.52, 0.12, d), 0.8 * step(0.35, 0.08, np.hypot(r, z - 1.0) + 0.3 * (noise(p, 7, 4, 35) - 0.5))) * (x < 3)
        m.smudge(t, np.ones(len(p), bool), "gap", 0.72 * soot)
    s = t["hole"]
    if s.any():
        # After the soot, which is lighter than this black. What lies in the dome is black with soot, the slab as well; only the bent ribs come out of it.
        s = s | (t["rail"] & (r < 0.60)) | (t["node"] & (r < 0.60) & (z < 0.42))
        rib = t["node"][s]
        m.coat(t, s, "machinery", -12)
        nod_black(t, s, np.where(rib, 0.10 + 0.25 * step(0.4, 0.6, noise(p[s], 7, 3, 96)), 0.86 + 0.14 * step(0.35, 0.6, noise(p[s], 5, 4, 95))))
