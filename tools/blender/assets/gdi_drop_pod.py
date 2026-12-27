"""GDI drop pod for ONE soldier: a slim armoured capsule, 1.2 m long and 0.33 m wide, 1.55 m across the open shells. Front (the nose) is +Y.

After Westwood's trailer and press kit picture: a long tub with a faceted, pointed nose, an armoured hatch hinged at the tail,
under it a lid of teal glass, inside a quilted berth with a console behind the head. After the voxel model (DPOD) and the mark
it leaves (DROPPOD): the hatch is one of four narrow shells hinged round the tail that fold out like a flower.
At rest and in "idle" it has landed: stuck in the ground nose first, hatch and glass up, the side shells down as props.
"move" and "fire": on its way down at 45 degrees, glass shut, the four shells out as brakes."""
import math

from gdi_dropship import block, bulb

NAME = "gdi_drop_pod"
FOLDER, ART = "aircraft/gdi", "aircraft/gdi_drop_pod_art.tres"
SIZE = 512
GRADE = (8.5, 0.85, 1.06, "lining pad inner console screen glass earth")  # see paint_lib.grade
SHARP = 32
PARTS = ["tub", "nose", "hatch", "flap_r", "flap_l", "flap_b", "inner", "lining", "rim", "team", "glass", "bar", "pad", "console", "screen", "steel", "dark", "gun", "jet", "earth", "lamp", "white"]
BEVEL = 0.006

K = 0.86  # the numbers below are for a pod of 1.4 m; this brings it to the size of the voxel model
TILT, HEIGHT = -13.0, 0.225  # how the landed pod lies: nose down, middle above the ground
# Hinges in the axes of the pod: x, y, z. Angles: landed, falling.
HINGE = {"hatch": (0, -0.500, 0.060), "glass": (0, -0.400, 0.050), "flap_r": (0.170, -0.500, -0.078), "flap_l": (-0.170, -0.500, -0.078), "flap_b": (0, -0.500, -0.130)}
LANDED = {"hatch": 101.0, "glass": 52.0, "flap_r": 76.0, "flap_l": 76.0, "flap_b": 0.0}
FALLING = {"hatch": 74.0, "glass": 0.0, "flap_r": 74.0, "flap_l": 74.0, "flap_b": 74.0}
DROOP = 17.0


def opened(name, angle, droop=0.0):
    """Turn of a lid around its hinge as a matrix."""
    from mathutils import Matrix

    def r(a, axis):
        return Matrix.Rotation(math.radians(a), 3, axis)

    if name == "flap_r":
        return r(droop, "Y") @ r(-angle, "Z")
    if name == "flap_l":
        return r(-droop, "Y") @ r(angle, "Z")
    return r(-angle if name == "flap_b" else angle, "X")


def degrees(m):
    return tuple(math.degrees(a) for a in m.to_euler("XYZ"))


def solid(b):
    """Turns the faces built inside outwards; for closed bodies."""
    import contextlib

    import bmesh

    @contextlib.contextmanager
    def turn():
        count = len(b.bm.faces)
        yield
        b.bm.faces.ensure_lookup_table()
        bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces[count:])

    return turn()


def trough(b, rows, thick, out, inner, rim):
    """Shell along +Y. rows: (y, [(x, z), ...]) with the outline counter-clockwise, x right and z up; the inside lies `thick`
    towards the middle."""
    def shrink(pts):
        out = []
        for i, (x, z) in enumerate(pts):
            (ax, az), (bx, bz) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            dx, dz = bx - ax, bz - az
            k = thick / math.hypot(dx, dz)
            out.append((x - dz * k, z + dx * k))
        return out

    with solid(b):
        _trough(b, rows, [(y, shrink(pts)) for y, pts in rows], out, inner, rim)


def _trough(b, rows, inside, out, inner, rim):
    o = [[b.bm.verts.new((x, y, z)) for x, z in pts] for y, pts in rows]
    n = [[b.bm.verts.new((x, y, z)) for x, z in pts] for y, pts in inside]
    m = len(o[0]) - 1
    for k in range(len(rows) - 1):
        for i in range(m):
            b.face((o[k + 1][i], o[k + 1][i + 1], o[k][i + 1], o[k][i]), out)
            b.face((n[k][i], n[k][i + 1], n[k + 1][i + 1], n[k + 1][i]), inner)
        b.face((o[k + 1][0], o[k][0], n[k][0], n[k + 1][0]), rim)
        b.face((o[k][m], o[k + 1][m], n[k + 1][m], n[k][m]), rim)
        for q in (o, n):
            for i in (0, m):
                b._seam(q[k][i], q[k + 1][i])
    for i in range(m):
        b.face((o[0][i], o[0][i + 1], n[0][i + 1], n[0][i]), rim)
        b.face((o[-1][i + 1], o[-1][i], n[-1][i], n[-1][i + 1]), rim)
        for q in (o, n):
            b._seam(q[0][i], q[0][i + 1])
            b._seam(q[-1][i], q[-1][i + 1])


def tub(b):
    def row(y, w, low):
        half = [(0.42 * w, low), (0.86 * w, low + 0.045), (w, low + 0.110), (w, 0.050)]
        return y, [(-x, z) for x, z in half[::-1]] + half

    trough(b, [row(-0.520, 0.140, -0.115), row(-0.400, 0.160, -0.135), row(0.220, 0.160, -0.140), row(0.300, 0.150, -0.135)], 0.022, "tub", "inner", "rim")
    # Raised rail along the edge, as in the trailer: two steps, a dark port at its front end.
    for s in (-1, 1):
        with b.at(mirror=s < 0), solid(b):
            b.loft([[(0.150, y, -0.050), (w - 0.006, y, -0.040), (w, y, 0.050), (0.150, y, 0.064)] for y, w in ((-0.500, 0.160), (-0.420, 0.180), (0.200, 0.180), (0.262, 0.172))], "tub")
            b.loft([[(0.140, y, -0.050), (0.177, y, -0.044), (0.177, y, 0.050), (0.140, y, 0.058)] for y in (0.266, 0.312)], "dark")
    # Bulkheads at both ends.
    b.box((0, -0.500, -0.020), (0.26, 0.050, 0.19), "dark")
    b.box((0, 0.300, -0.030), (0.28, 0.050, 0.17), "lining")


def nose(b):
    def sec(y, w, low, top):
        h = top - low
        half = [(0.42 * w, low), (0.86 * w, low + 0.17 * h), (w, low + 0.45 * h), (0.93 * w, low + 0.68 * h), (0.42 * w, top)]
        return [half[0]] and [(x, y, z) for x, z in [half[0]] + [(-x, z) for x, z in half] + half[:0:-1]]

    b.loft([sec(0.306, 0.166, -0.146, 0.142), sec(0.372, 0.172, -0.150, 0.158)], "team", floor=True, cap=False)
    b.loft([sec(0.366, 0.164, -0.144, 0.146), sec(0.560, 0.122, -0.124, 0.080), sec(0.730, 0.058, -0.088, 0.002), sec(0.815, 0.018, -0.060, -0.030)], ["nose", "nose", "steel"], floor=False)


def berth(b):
    # Quilted bed: a long roll with a raised head end; green side cushions; console with slats behind it.
    rolls = [(-0.250, 0.060, -0.030), (-0.235, 0.078, -0.012), (-0.090, 0.082, -0.022), (0.080, 0.080, -0.034), (0.225, 0.074, -0.044), (0.245, 0.055, -0.060)]
    with solid(b):
        b.loft([[(-w, y, -0.110), (w, y, -0.110), (w, y, top - 0.045), (0.55 * w, y, top - 0.008), (0, y, top), (-0.55 * w, y, top - 0.008), (-w, y, top - 0.045)] for y, w, top in rolls], "pad")
    b.box((0, -0.325, -0.030), (0.200, 0.090, 0.150), "console", taper=0.012)
    b.box((0, -0.302, 0.060), (0.130, 0.050, 0.050), "console", taper=0.010)
    b.box((0.108, -0.130, -0.050), (0.040, 0.220, 0.070), "lining", taper=0.008)
    b.box((-0.108, -0.130, -0.050), (0.040, 0.220, 0.070), "lining", taper=0.008)
    b.box((0.085, 0.120, -0.045), (0.050, 0.130, 0.060), "screen", taper=0.010)
    # Rifle rack on the far side, hose of the mask.
    b.beam((-0.105, 0.020, -0.030), (-0.105, 0.225, -0.040), 0.026, 0.034, "dark")
    b.tube([(-0.07, -0.300, 0.050), (-0.115, -0.240, 0.045), (-0.100, -0.180, 0.000)], 0.010, 5, "dark")


def tail(b):
    from asset_lib import rect_y

    b.loft([rect_y(0, -0.600, -0.030, 0.100, 0.085, 0.030), rect_y(0, -0.520, -0.030, 0.145, 0.120, 0.035)], "steel", cap=False)
    with b.at(loc=(0, -0.590, -0.030), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(0.080, -0.02, "steel"), (0.074, 0.030, "steel"), (0.092, 0.090, "steel"), (0.074, 0.090, "dark"), (0.050, 0.035, "dark"), (0.044, 0.030, "jet"), (0, 0.030, "jet")], 12)
    # Hinges.
    for (x, y, z), axis in ((HINGE["hatch"], "x"), (HINGE["flap_b"], "x"), (HINGE["flap_r"], "z"), (HINGE["flap_l"], "z")):
        with b.at(loc=(x, y - 0.012, z), rot=(0, 90, 0) if axis == "x" else (0, 0, 0)):
            b.lathe((0, 0, 0), [(0, -0.075, "dark"), (0.024, -0.075, "dark"), (0.024, 0.075, "dark"), (0, 0.075, "dark")], 7)


def arc(name, y, k=1.0, lift=0.0):
    """Outline of a closed shell at y."""
    if name == "hatch":
        w = 0.172 * k
        return y, [(w, 0.056), (0.93 * w, 0.120 + lift), (0.45 * w, 0.182 * (0.35 + 0.65 * k) + lift), (-0.45 * w, 0.182 * (0.35 + 0.65 * k) + lift), (-0.93 * w, 0.120 + lift), (-w, 0.056)]
    if name == "glass":
        w = 0.146 * k
        return y, [(w, 0.050), (0.92 * w, 0.096 + lift), (0.42 * w, 0.150 * (0.45 + 0.55 * k) + lift), (-0.42 * w, 0.150 * (0.45 + 0.55 * k) + lift), (-0.92 * w, 0.096 + lift), (-w, 0.050)]
    if name == "flap_b":
        return y, [(-0.105 * k, -0.140), (-0.062 * k, -0.166), (0.062 * k, -0.166), (0.105 * k, -0.140)]
    return y, [(0.150, -0.078 - 0.056 * k), (0.183, -0.078 - 0.026 * k), (0.189, -0.078), (0.183, -0.078 + 0.030 * k)]


def shell(b, name):
    """One closed shell in the axes of the pod."""
    if name == "glass":
        trough(b, [arc(name, -0.390, 0.86, -0.030), arc(name, -0.250), arc(name, 0.080), arc(name, 0.285, 0.72, -0.045)], 0.010, "glass", "glass", "bar")
        # Bars: two along the roof, three hoops.
        for s in (-1, 1):
            b.tube([(0.053 * s, -0.390, 0.108), (0.061 * s, -0.250, 0.150), (0.061 * s, 0.080, 0.150), (0.044 * s, 0.285, 0.085)], 0.008, 4, "bar")
        for y, k, d in ((-0.250, 1, 0), (-0.085, 1, 0), (0.080, 1, 0)):
            pts = arc(name, y, k, d)[1]
            b.tube([(x, y, z) for x, z in pts], 0.008, 4, "bar")
        return
    if name == "hatch":
        trough(b, [arc(name, -0.500, 0.86, -0.012), arc(name, -0.380), arc(name, 0.160), arc(name, 0.390, 0.90, -0.010)], 0.020, name, "lining", "rim")
        # Plate in the owner's colour on the roof, lock at the front edge.
        with solid(b):
            b.loft([[(-w, y, z), (w, y, z), (w * 0.88, y, z + 0.014), (-w * 0.88, y, z + 0.014)] for y, w, z in ((-0.330, 0.066, 0.178), (0.110, 0.066, 0.178))], "team")
        b.box((0, 0.330, 0.158), (0.070, 0.050, 0.030), "dark", taper=0.006)
    elif name == "flap_b":
        trough(b, [arc(name, -0.490, 0.8), arc(name, -0.380), arc(name, 0.150), arc(name, 0.400, 0.45)], 0.018, name, "lining", "rim")
    else:
        with b.at(mirror=name == "flap_l"):
            trough(b, [arc(name, -0.490, 0.7), arc(name, -0.380), arc(name, 0.150), arc(name, 0.400, 0.35)], 0.018, name, "lining", "rim")
            with solid(b):
                b.loft([[(0.183, y, -0.104), (0.193, y, -0.102), (0.199, y, -0.078), (0.193, y, -0.056), (0.183, y, -0.054)] for y, k in ((-0.200, 0.9), (0.020, 0.9))], "team")


def earth(b):
    """Clods thrown up where the nose went in."""
    import random

    rng = random.Random(4)
    for i in range(11):
        a = math.radians(-70 + 32 * i + rng.uniform(-9, 9))
        r = rng.uniform(0.11, 0.19)
        x, y, s = 1.05 * r * math.sin(a), 0.660 + 1.25 * r * math.cos(a), rng.uniform(0.045, 0.090)
        with b.at(loc=(x, y, -0.012), rot=(0, 0, rng.uniform(0, 90))):
            ring = [(s * rng.uniform(0.8, 1.35) * math.cos(math.tau * k / 5), s * rng.uniform(0.8, 1.35) * math.sin(math.tau * k / 5)) for k in range(5)]
            top = (rng.uniform(-0.3, 0.3) * s, rng.uniform(-0.3, 0.3) * s)
            b.loft([[(x, y, 0) for x, y in ring], [(0.5 * x + top[0], 0.5 * y + top[1], s * rng.uniform(0.40, 0.75)) for x, y in ring]], "earth", floor=False)


def shape(b, variant):
    with b.at(loc=(0, 0, HEIGHT * K), rot=(TILT, 0, 0), scale=K):
        b.bone = "hull"
        tub(b)
        nose(b)
        berth(b)
        tail(b)
        for s in (-1, 1):
            bulb(b, (0.166 * s, 0.312, -0.030), 0.013, "lamp", (0.2 * s, 1, 0))
        b.bone = "beacon"
        bulb(b, (0, -0.545, 0.108), 0.018, "white", (0, -0.4, 1))
        # Guns in the ports beside the nose.
        b.bone = "gun"
        for s in (-1, 1):
            b.tube([(0.182 * s, 0.290, 0.012), (0.182 * s, 0.400, 0.006)], 0.014, 6, "gun", cap=True)
            b.tube([(0.182 * s, 0.400, 0.006), (0.182 * s, 0.505, 0.000)], 0.009, 6, "gun", cap=True)
        for name, h in HINGE.items():
            b.bone = name
            droop = DROOP if name in ("flap_r", "flap_l") else 0
            with b.at(loc=h, rot=degrees(opened(name, LANDED[name], droop))):
                with b.at(loc=[-c for c in h]):
                    shell(b, name)
    b.bone = "earth"
    with b.at(scale=K):
        earth(b)


def world(p):
    """Point of the pod in the axes of the model."""
    a = math.radians(TILT)
    x, y, z = p
    return K * x, K * (y * math.cos(a) - z * math.sin(a)), K * (y * math.sin(a) + z * math.cos(a) + HEIGHT)


JOINTS = {"hull": (None, (0, 0, HEIGHT * K)), "gun": ("hull", world((0, 0.30, 0.01))), "beacon": ("hull", world((0, -0.545, 0.100))), "earth": (None, (0, 0.66 * K, 0)),
          **{n: ("hull", world(h)) for n, h in HINGE.items()}}


def swing(name, angle, droop=0.0):
    """Turn of the bone that brings a lid from its landed place to this angle."""
    from mathutils import Matrix

    lie = Matrix.Rotation(math.radians(TILT), 3, "X")
    rest = opened(name, LANDED[name], DROOP if name in ("flap_r", "flap_l") else 0)
    return (0, 0, 0), degrees(lie @ opened(name, angle, droop) @ rest.inverted() @ lie.inverted())


def lamp(on):
    return (0, 0, 0), (0, 0, 0), (1, 1, 1) if on else (0.02, 0.02, 0.02)


def idle(t):
    # The glass lid still sways a little on its springs.
    return {"glass": swing("glass", LANDED["glass"] + 0.8 * math.sin(math.tau * t)), "beacon": lamp((2 * t) % 1 < 0.14)}


def falling(t, on):
    a = math.tau * t
    out = {n: swing(n, FALLING[n] + (3.0 * math.sin(4 * a + i * 1.7) if n != "glass" else 0)) for i, n in enumerate(HINGE)}
    out["beacon"] = lamp(on)
    out["earth"] = (0, 0, 0.1), (0, 0, 0), (0.001, 0.001, 0.001)
    return out


def move(t):
    a = math.tau * t
    shake = (0.006 * math.sin(3 * a), 0.006 * math.sin(5 * a + 1), 0.45 + 0.008 * math.sin(4 * a))
    return {**falling(t, (2 * t) % 1 < 0.25), "hull": (shake, (-45 - TILT + 0.8 * math.sin(3 * a + 1), 1.2 * math.sin(2 * a), 0))}


def fire(t):
    """The two guns beside the nose fire bursts on the way down."""
    kick = min(1, t * 6) * (1 - t)
    burst = 0.5 + 0.5 * math.cos(t * 8 * math.tau)
    turn = math.radians(-45 - TILT)
    back = 0.035 * kick * burst
    return {**falling(t, t < 0.2), "gun": ((0, -back * math.cos(math.radians(TILT)), -back * math.sin(math.radians(TILT))), (0, 0, 0)),
            "hull": ((0, -0.012 * kick * math.cos(turn), 0.45 + 0.012 * kick), (-45 - TILT + 1.2 * kick * burst, 0, 0))}


CLIPS = {"idle": (3.0, idle), "move": (1.0, move), "fire": (0.6, fire)}


def paint(t, variant):
    from gdi_dropship import darken, emblem, mustard, outline, print_on, signals, warning
    from paint_lib import armour, line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    n = t.n

    def rot(a, axis):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return np.array({"X": ((1, 0, 0), (0, c, -s), (0, s, c)), "Y": ((c, 0, s), (0, 1, 0), (-s, 0, c)), "Z": ((c, -s, 0), (s, c, 0), (0, 0, 1))}[axis], np.float32)

    # Every texel in the axes of the closed pod.
    q = ((t.p - (0, 0, HEIGHT * K)) @ rot(TILT, "X") / K).astype(np.float32)
    m = n @ rot(TILT, "X")
    turns = {"hatch": rot(LANDED["hatch"], "X"), "glass": rot(LANDED["glass"], "X"), "flap_r": rot(DROOP, "Y") @ rot(-LANDED["flap_r"], "Z"), "flap_l": rot(-DROOP, "Y") @ rot(LANDED["flap_l"], "Z")}

    def closed(sel, name):
        return (q[sel] - HINGE[name]) @ turns[name] + HINGE[name], m[sel] @ turns[name]

    mustard(t, t["tub"], (164, 118, 58), scale=1.6)
    mustard(t, t["nose"], (170, 122, 58), scale=1.6)
    mustard(t, t["hatch"], (142, 100, 48), scale=1.6)
    mustard(t, t["flap_r flap_l flap_b"], (122, 90, 46), scale=1.6)
    mustard(t, t["rim"], (124, 94, 56), scale=1.6)
    team_paint(t, t["team"], 0.86, 0.74)
    armour(t, t["lining"], rgb(152, 134, 96), 0.5, 0.3, 1.5)
    armour(t, t["inner"], rgb(66, 96, 90), 0.4, 0.3, 1.5)
    armour(t, t["console"], rgb(66, 78, 74), 0.7, 0.2, 1.5)
    metal(t, t["steel"], rgb(104, 98, 90), 1.0, 0.5, 0.6)
    metal(t, t["dark"], rgb(40, 38, 36), 0.6, 0.6, 0.4)
    metal(t, t["gun"], rgb(66, 64, 62), 1.0, 0.42, 0.6)
    metal(t, t["bar"], rgb(112, 78, 44), 1.2, 0.5, 0.3)
    # Quilt: cross seams, worn olive cloth.
    s = t["pad"]
    y, x = q[s, 1], q[s, 0]
    t.col[s] = mix(rgb(118, 112, 66), rgb(150, 140, 88), noise(q[s], 30, 3, 31))
    seam = np.maximum(line(y, 0.052, 0.010), 0.6 * line(y, 0.013, 0.004))
    darken(t, s, seam, 0.50, 0.004)
    t.rough[s] = 0.92
    # Teal glass with a pale sky in it, scratches.
    s = t["glass"]
    p, k = closed(s, "glass")
    shine = step(0.35, 0.75, noise(p, (7, 3.5, 7), 3, 35) + 0.25 * k[:, 2])
    t.col[s] = mix(rgb(30, 68, 72), rgb(116, 166, 164), shine)
    t.col[s] *= (0.90 + 0.2 * noise(p, 40, 2, 36))[:, None]
    t.rough[s], t.metal[s] = 0.16 + 0.15 * shine, 0.0
    # Console: slats, one lit screen; the small panel beside the legs glows softly.
    s = t["console"] & (m[:, 1] > 0.6)
    darken(t, s, line(q[s, 2], 0.020, 0.010), 0.75, 0.004)
    lit = step(0.004, 0.0, np.maximum(np.abs(q[s, 0]) - 0.040, np.abs(q[s, 2] - 0.058) - 0.012))
    t.glow[s] = rgb(80, 210, 170) * lit[:, None]
    s = t["screen"]
    t.col[s], t.rough[s] = rgb(48, 62, 54), 0.4
    lit = step(0.004, 0.0, np.maximum(np.abs(q[s, 0] - 0.085) - 0.013, np.abs(q[s, 1] - 0.120) - 0.048)) * (m[s, 2] > 0.7) * (0.45 + 0.55 * line(q[s, 1], 0.018, 0.010))
    t.glow[s] = rgb(90, 200, 90) * 0.8 * lit[:, None]
    # Rail: hoops as in the trailer, "GDI 01" at the head end on both sides.
    side = np.sign(q[:, 0])
    s = t["tub"] & (np.abs(m[:, 0]) > 0.4)
    hoops = np.min([np.abs(q[s, 1] - v) for v in (-0.210, 0.010)], axis=0)
    darken(t, s, step(0.007, 0.004, hoops), 0.6)
    s = t["tub"] & (np.abs(m[:, 0]) > 0.6) & (np.abs(q[:, 0]) > 0.165)
    print_on(t, s, stamp(text_mask("GDI 01"), side[s] * (q[s, 1] + 0.330) / 0.230 + 0.5, (q[s, 2] + 0.024) / 0.056), (226, 214, 184), 0.85)
    # Nose: two joints, soot towards the tip.
    s = t["nose"]
    darken(t, s, step(0.007, 0.004, np.abs(q[s, 1] - 0.545)), 0.65)
    # Hatch: ribs across, emblem of the owner's army on the plate, stripes at the lock.
    s = t["hatch"]
    p, k = closed(s, "hatch")
    darken(t, s, step(0.007, 0.004, np.min([np.abs(p[:, 1] - v) for v in (-0.365, 0.135)], axis=0)), 0.6)
    warning(t, s, p[:, 0] + p[:, 1], (p[:, 1] > 0.150) & (p[:, 1] < 0.215) & (k[:, 2] > 0.5), 0.050)
    s = t["team"]
    p, k = closed(s, "hatch")
    top = np.zeros(len(n), bool)
    top[np.flatnonzero(s)[(k[:, 2] > 0.8) & (np.abs(p[:, 0]) < 0.07) & (p[:, 1] < 0.12)]] = True
    top &= q[:, 1] < -0.25
    p, k = closed(top, "hatch")
    # Read from behind, when the hatch stands up.
    emblem(t, top, 0.5 + p[:, 0] / 0.105, 0.5 + (p[:, 1] - 0.020) / 0.105)
    print_on(t, top, stamp(text_mask("01"), 0.5 + p[:, 0] / 0.090, 0.5 + (p[:, 1] + 0.130) / 0.090))
    # Lining of the shells: ribs.
    s = t["lining"]
    for name in ("hatch", "flap_r", "flap_l"):
        p, k = closed(s, name)
        near = (p[:, 1] > -0.52) & (p[:, 1] < 0.41) & (np.abs(p[:, 0]) < 0.20) & (np.abs(p[:, 2]) < 0.185)
        darken(t, s, line(p[:, 1], 0.085, 0.012) * near, 0.45, 0.004)
    # Scorched from the way down: nose, leading edges, underside; dust at the ground.
    s = t["tub nose team steel flap_b"] & (q[:, 1] < 0.9)
    burnt = step(0.42, 0.80, q[s, 1] + 0.30 * (noise(q[s], 7, 4, 33) - 0.5)) * (np.abs(q[s, 0]) < 0.2)
    burnt = np.maximum(burnt, 0.6 * step(-0.09, -0.16, q[s, 2] + 0.06 * (noise(q[s], 9, 3, 37) - 0.5)) * (q[s, 1] > -0.55))
    t.col[s] = mix(t.col[s], rgb(36, 30, 27), 0.80 * burnt)
    t.rough[s] = np.maximum(t.rough[s], 0.9 * burnt)
    s = t["earth"]
    t.col[s] = mix(rgb(52, 38, 26), rgb(104, 78, 52), noise(t.p[s], 22, 4, 38))
    t.rough[s] = 0.97
    signals(t, {"jet": ((110, 60, 36), (170, 78, 26))})
