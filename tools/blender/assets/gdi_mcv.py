"""Mobile Construction Vehicle of both sides, 2.65 m long and 1.85 m wide. Front is +Y.

Shapes after Westwood's renders (cyv_01 to cyv_03, consta001, constb): four boat-shaped track units under broad lids, on the
right a long hood over a striped bumper, on the left the driver's cab with a louvred nose, slanting windscreen and slotted side
plate, behind it a row of skylights, between them a belt over a roller with handrails, and over everything the crane, one huge
armoured beam of four telescoping sections with a forked end on a column at the back. Size and layout after the voxel model
(MCV, 0.059 m per voxel). The paint is a sandy olive that suits both sides; no emblem, because GDI and Nod share the model.
The functions ring, block, pod, guard, outline and paint_tracks also serve other vehicles, which import them from here."""
import math

NAME = "gdi_mcv"
FOLDER = "vehicles/gdi"
ART = ("vehicles/gdi_mcv_art.tres", "vehicles/nod_mcv_art.tres")
SIZE = 1024
GRADE = (4, 0.85, 1.06)  # see paint_lib.grade
PARTS = ["hull", "lid", "skirt", "team", "cab", "glasshouse", "dark", "steel", "boom", "keel", "belt", "track", "lip", "lamp", "tail", "red", "pipe", "step"]

PODS = {"f": (-0.060, 0.950), "r": (-1.270, -0.130)}  # back and front end of each pair
TRACK_H, ROAD_R = 0.235, 0.078  # of the vehicles that use pod()
CRANE = (0.055, -0.930, 0.660)  # joint of the beam


def ring(y, pts):
    """Outline for a loft towards +Y from (x, z) points that run counter-clockwise seen from behind (x right, z up)."""
    return [(x, y, z) for x, z in pts[::-1]]


def block(b, y0, y1, x0, x1, z0, z1, part, cut=0.03, front=0.0, back=0.0, top=None, floor=False):
    """Armour block: upper edges cut off, the roof shorter than the foot by front and back."""
    def layer(z, i, f, r):
        return [(x0 + i, y0 + r, z), (x1 - i, y0 + r, z), (x1 - i, y1 - f, z), (x0 + i, y1 - f, z)]

    share = (z1 - cut - z0) / (z1 - z0)
    b.loft([layer(z0, 0, 0, 0), layer(z1 - cut, 0, front * share, back * share), layer(z1, cut, front + cut * 0.6, back + cut * 0.6)], part, top=top, floor=floor)


def track_outline(y0, y1, h, inset=0.0):
    """Track seen from the side, (y, z): flat below, both ends rising."""
    i = inset
    return [(y0 + 0.20 + i * 0.4, i), (y1 - 0.20 - i * 0.4, i), (y1 - 0.055 - i, h * 0.42), (y1 - i, h * 0.72), (y1 - 0.04 - i, h - i),
            (y0 + 0.04 + i, h - i), (y0 + i, h * 0.72), (y0 + 0.055 + i, h * 0.42)]


def pod(b, xs, ys, h, r, wheels, bone_of, track="track", well="well"):
    """Track with a recessed side and turning road wheels, on the right side; the guard is not included."""
    (x0, x1), (y0, y1) = xs, ys
    outer, inner = track_outline(y0, y1, h), track_outline(y0, y1, h, 0.030)
    put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
    b.loft([put(outer, x0), put(outer, x1), put(inner, x1), put(inner, x1 - 0.055)], [track, track, well], top=well)
    ends = (y0 + 0.215, y1 - 0.215)
    for i in range(wheels):
        y = ends[0] + (ends[1] - ends[0]) * i / (wheels - 1)
        b.bone = bone_of(i)
        with b.at(loc=(x1 - 0.055, y, r + 0.030), rot=(0, 90, 0)):
            b.lathe((0, 0, 0), [(r, 0.0, "wheel"), (r, 0.042, "wheel"), (r * 0.45, 0.034, "wheel"), (0, 0.055, "wheel")], 9)


def guard(b, xs, ys, part):
    """Broad plate over a track: sloping ends and outer side, a second plate on top, a skirt."""
    (x0, x1), (y0, y1) = xs, ys
    x1 += 0.022
    b.loft([[(x0, y0 - 0.015, 0.205), (x1, y0 - 0.015, 0.205), (x1, y1 + 0.02, 0.205), (x0, y1 + 0.02, 0.205)],
            [(x0, y0 - 0.015, 0.262), (x1, y0 - 0.015, 0.262), (x1, y1 + 0.02, 0.248), (x0, y1 + 0.02, 0.248)],
            [(x0, y0 + 0.060, 0.335), (x1 - 0.085, y0 + 0.060, 0.335), (x1 - 0.085, y1 - 0.130, 0.335), (x0, y1 - 0.130, 0.335)]], part)
    b.prism([(x0 + 0.030, y0 + 0.13, 0.334), (x1 - 0.115, y0 + 0.13, 0.334), (x1 - 0.115, y1 - 0.21, 0.334), (x0 + 0.030, y1 - 0.21, 0.334)],
            [(x0 + 0.045, y0 + 0.145, 0.356), (x1 - 0.130, y0 + 0.145, 0.356), (x1 - 0.130, y1 - 0.225, 0.356), (x0 + 0.045, y1 - 0.225, 0.356)], part)


def tub(b, y0, y1):
    """Track unit on the right side: tread that slopes at both ends, leaning side plate with a notch, broad lid."""
    def side(x, d, low, high):
        return [(x, y0 + 0.265 + d, low), (x, y1 - 0.265 - d, low), (x, y1 - 0.020 - d, high), (x, y0 + 0.020 + d, high)]

    b.loft([side(0.600, 0, 0, 0.290), side(0.835, 0, 0, 0.290)], "track", floor=False)
    b.loft([side(0.800, -0.012, 0.020, 0.286), [(x + 0.040 * (z > 0.1), y, z) for x, y, z in side(0.862, -0.012, 0.020, 0.286)]], "skirt", floor=False)
    lid = lambda x0, x1, d, z: [(x0, y0 + d, z), (x1, y0 + d, z), (x1, y1 - d, z), (x0, y1 - d, z)]
    b.loft([lid(0.560, 0.915, -0.020, 0.270), lid(0.560, 0.920, -0.024, 0.300), lid(0.560, 0.780, 0.080, 0.352)], "lid", floor=False)
    # Folded corner of the side plate, hatch, step.
    b.prism([(0.895, y1 - 0.200, 0.200), (0.915, y1 - 0.200, 0.200), (0.915, y1 - 0.060, 0.200), (0.895, y1 - 0.060, 0.200)],
            [(0.915, y1 - 0.260, 0.272), (0.950, y1 - 0.260, 0.272), (0.950, y1 - 0.020, 0.272), (0.915, y1 - 0.020, 0.272)], "skirt", floor=True)
    b.box((0.680, (y0 + y1) / 2 - 0.10, 0.352), (0.130, 0.260, 0.030), "lid", taper=0.012)
    b.box((0.885, (y0 + y1) / 2 - 0.12, 0.100), (0.050, 0.200, 0.022), "steel", floor=True)


def right_side(b):
    """Hood over the bumper, low deck, block at the back."""
    def cross(y, zs, zt, x0=0.030, x1=0.600, k=0.105):
        return ring(y, [(x0, 0.150), (x1, 0.150), (x1, zs), (x1 - k, zt), (x0 + 0.030, zt), (x0, zt - 0.030)])

    b.loft([cross(-0.050, 0.390, 0.500), cross(-0.030, 0.400, 0.540), cross(0.640, 0.400, 0.555), cross(1.030, 0.300, 0.330, 0.035, 0.590, 0.060), cross(1.060, 0.285, 0.300, 0.045, 0.580, 0.040)], "team", floor=True)
    # Raised spine of the hood, on which the beam rests.
    b.loft([cross(0.300, 0.530, 0.580, 0.040, 0.330, 0.050), cross(0.560, 0.530, 0.585, 0.040, 0.330, 0.050), cross(0.780, 0.450, 0.470, 0.060, 0.300, 0.030)], "team", floor=True)
    # Bumper: round grey roll above a striped plate.
    b.slab([(1.045, 0.070), (1.140, 0.050), (1.175, 0.085), (1.165, 0.195), (1.120, 0.225), (1.045, 0.225)], "x", 0.020, 0.600, "lip")
    for x in (0.095, 0.525):
        b.beam((x, 1.050, 0.262), (x, 1.074, 0.260), 0.080, 0.040, "lamp")
    # Low deck with folded parts of the yard.
    b.loft([cross(-0.460, 0.380, 0.440), cross(-0.040, 0.380, 0.440)], "hull", floor=False, cap=False)
    block(b, -0.420, -0.250, 0.250, 0.560, 0.430, 0.500, "steel", 0.018)
    block(b, -0.225, -0.075, 0.250, 0.560, 0.430, 0.490, "dark", 0.018)
    # Block at the back, falling off behind.
    b.loft([cross(-1.250, 0.345, 0.380), cross(-1.215, 0.370, 0.415), cross(-0.900, 0.420, 0.540), cross(-0.470, 0.420, 0.545), cross(-0.440, 0.400, 0.500)], "team", floor=True)
    b.box((0.440, -0.690, 0.552), (0.180, 0.260, 0.030), "steel", taper=0.014)


def left_side(b):
    """Cab with its louvred nose, side plate, skylights, engine at the back. Built on the right, then mirrored."""
    def cross(y, low, zs, zt, x0=0.150, x1=0.600, k=0.040):
        return ring(y, [(x0, low), (x1, low), (x1, zs), (x1 - k, zt), (x0 + k, zt), (x0, zs)])

    with b.at(mirror=True):
        b.loft([cross(-1.250, 0.150, 0.340, 0.370), cross(-1.210, 0.150, 0.385, 0.420), cross(0.430, 0.150, 0.385, 0.420)], "hull", floor=True, cap=False)
        # Nose: long wedge with a chin that recedes below the lamps.
        b.loft([cross(0.400, 0.150, 0.420, 0.455), cross(0.930, 0.150, 0.420, 0.455), cross(1.120, 0.170, 0.375, 0.395, 0.165, 0.590, 0.020), cross(1.285, 0.235, 0.330, 0.342, 0.185, 0.575, 0.012),
                cross(1.310, 0.245, 0.320, 0.332, 0.190, 0.570, 0.012)], "cab", floor=True)
        for x in (0.205, 0.555):
            b.prism([(x - 0.022, 0.960, 0.430), (x + 0.022, 0.960, 0.430), (x + 0.022, 1.300, 0.325), (x - 0.022, 1.300, 0.325)],
                    [(x - 0.016, 0.990, 0.497), (x + 0.016, 0.990, 0.497), (x + 0.016, 1.290, 0.372), (x - 0.016, 1.290, 0.372)], "cab")
        for k in range(5):
            y = 1.020 + 0.056 * k
            b.beam((0.230, y, 0.434 - 0.33 * (y - 0.99)), (0.530, y, 0.434 - 0.33 * (y - 0.99)), 0.026, 0.026, "step")
        b.box((0.380, 1.309, 0.288), (0.330, 0.020, 0.056), "dark", floor=True)
        for x in (0.250, 0.510):
            b.beam((x, 1.312, 0.288), (x, 1.327, 0.288), 0.072, 0.038, "lamp")
        # Canopy with the slanting windscreen.
        b.loft([cross(0.270, 0.395, 0.460, 0.520, 0.190, 0.560, 0.055), cross(0.330, 0.395, 0.540, 0.605, 0.180, 0.570, 0.055), cross(0.690, 0.430, 0.540, 0.612, 0.180, 0.570, 0.055),
                cross(0.900, 0.430, 0.446, 0.458, 0.195, 0.555, 0.045)], "cab", floor=True)
        b.box((0.375, 0.500, 0.612), (0.200, 0.170, 0.030), "cab", taper=0.014)
        # Upright side plates with slots.
        b.loft([[(x, 0.330 + d, 0.200), (x, 0.780 - d, 0.200), (x, 0.780 - d, 0.420), (x, 0.670 - d, 0.590 - d), (x, 0.330 + d, 0.590 - d)] for x, d in ((0.575, 0), (0.625, 0), (0.640, 0.015))], "cab", floor=True)
        # Skylights.
        sky = lambda y, z, w: ring(y, [(0.375 - w, 0.410), (0.375 + w, 0.410), (0.375 + w * 0.62, z), (0.375 - w * 0.62, z)])  # noqa: E731
        b.loft([sky(-0.930, 0.425, 0.150), sky(-0.790, 0.545, 0.180), sky(0.080, 0.545, 0.180), sky(0.230, 0.430, 0.180)], "glasshouse", floor=False)
        for y in (-0.625, -0.355, -0.085):
            b.loft([sky(y - 0.024, 0.560, 0.188), sky(y + 0.024, 0.560, 0.188)], "cab")
        # Engine cover and exhausts at the back.
        block(b, -1.200, -0.960, 0.190, 0.560, 0.410, 0.480, "team", 0.030, 0.02, 0.05)
        for x in (0.270, 0.480):
            b.tube([(x, -1.080, 0.460), (x, -1.080, 0.550), (x, -1.140, 0.590)], 0.034, 6, "pipe", cap=True)
    b.tube([(-0.560, 0.300, 0.50), (-0.565, 0.220, 0.86)], [0.010, 0.004], 3, "dark")


def middle(b):
    """Dark belly, belt over its roller with rails, column of the crane, stepped machinery and rollers behind."""
    b.loft([ring(y, [(-0.600, 0.090), (0.600, 0.090), (0.600, 0.260), (-0.600, 0.260)]) for y in (-1.215, 1.000)], "dark", floor=True)
    b.box((-0.060, -0.200, 0.330), (0.200, 1.900, 0.160), "dark")
    # Belt.
    b.tube([(-0.150, 0.800, 0.430), (0.028, 0.800, 0.430)], 0.088, 12, "belt")
    for x, d in ((-0.153, 1), (0.031, -1)):
        r = lambda k, q: (x - 0.004 * d, 0.800 + q * math.cos(math.tau * k / 12), 0.430 + q * math.sin(math.tau * k / 12))
        b.face([b.bm.verts.new(r(k * d, 0.088)) for k in range(12)][::-1], "pipe")
    b.prism([(-0.150, -0.500, 0.460), (0.028, -0.500, 0.460), (0.028, 0.810, 0.460), (-0.150, 0.810, 0.460)], [(-0.150, -0.500, 0.505), (0.028, -0.500, 0.505), (0.028, 0.810, 0.518), (-0.150, 0.810, 0.518)], "belt")
    # Handrail on the side of the cab.
    b.tube([(-0.168, 0.300, 0.44), (-0.168, 0.300, 0.590), (-0.168, -0.480, 0.590), (-0.168, -0.480, 0.42)], 0.010, 4, "steel")
    for y in (0.040, -0.220):
        b.tube([(-0.168, y, 0.44), (-0.168, y, 0.590)], 0.008, 3, "steel")
    # Column.
    x, y, z = CRANE
    b.loft([ring(v, [(x - 0.150, 0.300), (x + 0.150, 0.300), (x + 0.150, h - 0.060), (x + 0.110, h), (x - 0.110, h), (x - 0.150, h - 0.060)]) for v, h in ((-1.200, 0.560), (-1.130, 0.655), (-0.780, 0.655), (-0.620, 0.480))], "hull", floor=True)
    b.tube([(x - 0.175, y, 0.610), (x + 0.175, y, 0.610)], 0.066, 8, "steel", cap=True)
    # Stepped machinery at the back, bumpers with rounded edges, tail lamps.
    for cx, y, w, z1 in ((0.330, -1.262, 0.500, 0.300), (0.250, -1.270, 0.300, 0.345), (-0.375, -1.262, 0.420, 0.300)):
        b.box((cx, y, (z1 + 0.19) / 2), (w, 0.044, z1 - 0.19), "dark", floor=True)
    for cx in (0.315, -0.375):
        b.slab([(-1.220, 0.060), (-1.220, 0.215), (-1.290, 0.215), (-1.320, 0.180), (-1.320, 0.095), (-1.290, 0.060)], "x", cx - 0.250, cx + 0.250, "keel")
        for s in (-1, 1):
            b.box((cx + 0.215 * s, -1.292, 0.250), (0.070, 0.030, 0.044), "tail", floor=True)


def crane(b):
    """The beam: flat roof, leaning armoured flanks, each section a little smaller; dark steps below; fork at the tip."""
    def cross(y, w, h, low=0.0):
        return ring(y, [(-w, low), (w, low), (w * 0.985, low + 0.040), (w * 0.60, h), (-w * 0.60, h), (-w * 0.985, low + 0.040)])

    with b.at(loc=CRANE, rot=(-2.4, 0, 0)):
        sections = ((-0.370, 0.560, 0.205, 0.190), (0.560, 1.060, 0.188, 0.174), (1.060, 1.420, 0.172, 0.158), (1.420, 1.680, 0.157, 0.143))
        rows = [cross(-0.420, 0.190, 0.070), cross(-0.375, 0.205, 0.180)]
        for y0, y1, w, h in sections:
            rows += [cross(y0 + (0.012 if y0 > 0 else 0.03), w, h), cross(y1, w, h)]
        b.loft(rows, "boom", top="dark")
        # Fork: upper tongue and lower plate, open between them.
        b.loft([cross(1.640, 0.142, 0.143, 0.082), cross(1.840, 0.120, 0.128, 0.082)], "boom", floor=False)
        b.loft([cross(1.640, 0.156, 0.045, 0.0), cross(1.900, 0.138, 0.041, 0.0)], "boom", floor=False)
        b.tube([(-0.070, 1.790, 0.062), (0.070, 1.790, 0.062)], 0.028, 7, "steel", cap=True)
        b.box((0, 1.790, -0.030), (0.110, 0.090, 0.060), "keel", taper=-0.010, floor=True)
        # Keel in steps.
        for y0, y1, w, d in ((-0.250, 0.480, 0.130, 0.075), (0.440, 0.760, 0.115, 0.050), (0.740, 1.000, 0.100, 0.030)):
            b.prism([(-w, y0, -d), (w, y0, -d), (w, y1, -d), (-w, y1, -d)], [(-w, y0, 0.01), (w, y0, 0.01), (w, y1 + 0.03, 0.01), (-w, y1 + 0.03, 0.01)], "keel", floor=True)
        # Lifting rams on both sides.
        for s in (-1, 1):
            b.tube([(0.165 * s, 0.080, -0.180), (0.165 * s, 0.330, -0.030)], 0.026, 6, "steel")


def shape(b, variant):
    b.bone = "tracks"
    for y0, y1 in PODS.values():
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                tub(b, y0, y1)
    b.bone = "body"
    middle(b)
    right_side(b)
    left_side(b)
    b.bone = "crane"
    crane(b)
    b.bone = "beacon"
    b.lathe((-0.375, 0.500, 0.628), [(0.030, 0, "dark"), (0.024, 0.012, "red"), (0.018, 0.034, "red"), (0, 0.040, "red")], 7)


JOINTS = {"tracks": (None, (0, 0, 0.1)), "body": (None, (0, 0, 0.25)), "crane": ("body", CRANE), "beacon": ("body", (-0.375, 0.500, 0.625))}


def flash(t, times):
    return ((0, 0, 0), (0, 0, 0), (1, 1, 1) if (times * t) % 1 < 0.25 else (0.05, 0.05, 0.05))


def idle(t):
    a = math.tau * t
    return {"body": ((0, 0, 0.0025 * math.sin(8 * a)), (0, 0.2 * math.sin(6 * a), 0)), "crane": ((0, 0, 0), (0.25 * math.sin(a), 0, 0)), "beacon": flash(t, 4)}


def move(t):
    """The heavy body rocks over the tracks, the beam follows late."""
    a = math.tau * t
    return {"body": ((0, 0, 0.007 * math.sin(2 * a)), (0.7 * math.sin(a), 0.5 * math.sin(2 * a + 1), 0)), "crane": ((0, 0, 0), (0.6 * math.sin(a - 0.7) + 0.3, 0, 0.3 * math.sin(2 * a))),
            "tracks": ((0, 0, 0.0025 * math.sin(3 * a)), (0, 0, 0)), "beacon": flash(t, 1)}


CLIPS = {"idle": (4.0, idle), "move": (0.8333, move)}


def outline(u, v, cu, cv, hu, hv, r, width):
    """Closed line with round corners around (cu, cv)."""
    import numpy as np
    from paint_lib import step

    d = np.hypot(np.maximum(np.abs(u - cu) - hu + r, 0), np.maximum(np.abs(v - cv) - hv + r, 0)) - r
    return step(width, width * 0.4, np.abs(d))


def paint_tracks(t, height, axles, radius):
    """Links on the tracks, dark recesses, road wheels. axles: their places along Y."""
    from paint_lib import line, metal, mix, noise, rgb, step

    import numpy as np

    p, n = t.p, t.n
    s = t["track"]
    metal(t, s, rgb(64, 62, 60), 1.6, 0.6, 0.45)
    q = p[s]
    # Distance along the band, good enough on the flat parts and the ends.
    steep = np.abs(n[s, 1]) > 0.6
    along = np.where(steep, q[:, 2], q[:, 1])
    side = np.abs(n[s, 0]) > 0.7
    gap = line(along, 0.052, 0.014) * ~side
    edge = line(np.where(np.abs(q[:, 2] - height / 2) < height * 0.36, q[:, 2], q[:, 1]), 0.052, 0.016) * side
    t.col[s] *= 1 - 0.75 * np.maximum(gap, edge)[:, None]
    t.h[s] -= 0.008 * np.maximum(gap, edge)
    t.col[s] = mix(t.col[s], rgb(112, 86, 60), 0.45 * step(0.46, 0.70, noise(q, 9, 4, 53)))
    s = t["well"]
    metal(t, s, rgb(44, 42, 40), 0.5, 0.8, 0.2)
    s = t["wheel"]
    metal(t, s, rgb(132, 118, 92), 1.0, 0.55, 0.45)
    axles = np.array(axles)
    y = p[s, 1]
    v = y - axles[np.argmin(np.abs(y[:, None] - axles[None]), axis=1)]
    w = p[s, 2] - radius - 0.030
    a, r = np.degrees(np.arctan2(w, v)), np.hypot(v, w) / radius
    hole = step(0.30, 0.22, np.hypot((r - 0.64) * 1.4, ((a % 120) - 60) * np.radians(1) * r * 0.75))
    dark = np.maximum(hole, 0.8 * step(0.90, 0.95, r))
    t.col[s] *= 1 - 0.75 * dark[:, None]
    t.h[s] -= 0.004 * hole


def paint(t, variant):
    from gdi_carryall import coat, darken, glaze, lamps, tint, warning
    from paint_lib import line, metal, mix, noise, rgb, stamp, step, team_paint, text_mask

    import numpy as np

    p, n = t.p, t.n
    x, y, z = p.T
    ax, flip = np.abs(x), np.sign(x)
    lamps(t)
    coat(t, t["hull"], (142, 112, 62), patch=(152, 122, 71))
    coat(t, t["lid"], (134, 110, 64), patch=(144, 119, 71))
    coat(t, t["skirt"], (112, 89, 51), patch=(122, 98, 57))
    coat(t, t["boom"], (172, 139, 80), patch=(182, 149, 90))
    coat(t, t["glasshouse"], (128, 104, 62))
    coat(t, t["step"], (110, 88, 52))
    metal(t, t["dark"], rgb(46, 45, 44), 0.9, 0.62, 0.4)
    metal(t, t["keel"], rgb(62, 58, 52), 1.0, 0.6, 0.4)
    metal(t, t["steel"], rgb(132, 130, 124), 1.1, 0.46, 0.6)
    metal(t, t["pipe"], rgb(96, 84, 72), 1.0, 0.55, 0.5)
    metal(t, t["belt"], rgb(72, 74, 76), 0.8, 0.7, 0.2)
    metal(t, t["lip"], rgb(124, 124, 120), 1.0, 0.5, 0.5)
    for name, shade in (("team", 0.86), ("cab", 0.84)):
        team_paint(t, t[name], shade, 0.72)
        s = t[name]
        run = step(0.52, 0.74, noise(p[s], (24, 24, 2.4), 4, 24)) * (np.abs(n[s, 2]) < 0.75)
        t.col[s] *= (1 - 0.20 * run)[:, None]

    # --- crane: slanting joints between the armour plates, a darker edge at every section
    s = t["boom"]
    tilt = math.radians(2.4)
    v = (y[s] - CRANE[1]) * math.cos(tilt) - (z[s] - CRANE[2]) * math.sin(tilt)
    h = (z[s] - CRANE[2]) * math.cos(tilt) + (y[s] - CRANE[1]) * math.sin(tilt)
    flank = np.abs(n[s, 0]) > 0.35
    main = (v > -0.36) & (v < 1.62)
    darken(t, s, line(v + 0.55 * h, 0.120, 0.012) * flank * main, 0.75, 0.005)
    tone = (np.floor((v + 0.55 * h) / 0.120) * 0.618) % 1
    t.col[s] *= np.where(flank & main, 0.88 + 0.22 * tone, 1.04)[:, None]
    for end in (0.560, 1.060, 1.420):
        darken(t, s, step(0.030, 0.0, v - end) * (v > end - 0.004), 0.6)
        t.col[s] = mix(t.col[s], np.minimum(t.col[s] * 1.4, 1), 0.7 * step(0.026, 0.016, np.abs(v - end + 0.030)))
    roof = n[s, 2] > 0.8
    darken(t, s, np.max([outline(x[s] - CRANE[0], v, 0, c, 0.070, w, 0.012, 0.007) for c, w in ((0.050, 0.260), (0.810, 0.170), (1.240, 0.110))], 0) * roof, 0.5)
    warning(t, s, v + 0.8 * (x[s] - CRANE[0]), (v > 1.700) & (h < 0.060), 0.090)

    # --- cab: windscreen of two panes, side windows, slots in the side plate
    s = t["cab"]
    u, v, w = ax[s], y[s], z[s]
    left = x[s] < 0
    k = (v - 0.690) / 0.210  # 0 at the roof, 1 at the foot of the windscreen
    screen = left & (v > 0.700) & (v < 0.893) & (w > 0.44) & (n[s, 2] > 0.25) & (n[s, 1] > 0.2)
    half = 0.150 + 0.025 * k
    pane = screen & (k > 0.08) & (k < 0.90) & (np.abs(u - 0.375) < half - 0.012) & (np.abs(u - 0.375) > 0.011)
    window = left & (np.abs(n[s, 0]) > 0.5) & (u < 0.21) & (w > 0.452) & (w < 0.532) & (v > 0.380) & (v < 0.720)
    glaze(t, s, (pane | window).astype(np.float32), np.where(pane, 1 - k, (w - 0.45) / 0.08), (30, 38, 44), (176, 204, 212))
    t.team[s] = np.where(pane | window, 0, t.team[s])
    plate = left & (u > 0.622) & (np.abs(n[s, 0]) > 0.7)
    slot = np.max([step(0.011, 0.007, np.abs(v - c)) for c in (0.420, 0.500, 0.580)], 0) * step(0.090, 0.082, np.abs(w - 0.460))
    darken(t, s, slot * plate, 0.9, 0.008)
    darken(t, s, outline(v, w, 0.500, 0.285, 0.110, 0.050, 0.012, 0.007) * plate, 0.55)
    # Louvre bay between the cheeks is dark.
    bay = left & (u > 0.226) & (u < 0.534) & (v > 0.985) & (v < 1.275) & (n[s, 2] > 0.6) & (w < 0.46)
    darken(t, s, bay.astype(np.float32), 0.72, 0.006)
    # --- skylights: panes and panels take turns
    s = t["glasshouse"]
    v = y[s]
    cell = [(-0.590, -0.390), (-0.320, -0.120), (0.105, 0.205)]
    glass = np.zeros(s.sum(), bool)
    for lo, hi in cell:
        glass |= (v > lo + 0.012) & (v < hi - 0.006)
    glass &= (z[s] > 0.437) & ((z[s] < 0.532) | (n[s, 2] > 0.9) & (np.abs(ax[s] - 0.375) < 0.098))
    glaze(t, s, glass.astype(np.float32), (z[s] - 0.42) / 0.12, (30, 38, 44), (170, 198, 206))
    post = line(ax[s] - 0.375, 9, 0.014) * glass
    t.col[s] = mix(t.col[s], rgb(112, 92, 56), post)

    # --- hood and blocks
    s = t["team"]
    v, w = y[s], z[s]
    right = x[s] > 0
    top = n[s, 2] > 0.75
    darken(t, s, step(0.013, 0.008, np.abs(w - 0.262)) * ((v > 1.0) & right), 0.85, 0.006)
    darken(t, s, step(0.010, 0.006, np.abs(w - 0.290)) * ((np.abs(n[s, 0]) > 0.8) & right & (v > 0)), 0.6)
    darken(t, s, outline(x[s], v, 0.440, 0.330, 0.045, 0.190, 0.015, 0.007) * (top & right & (v > 0)), 0.55)
    darken(t, s, line(v, 0.044, 0.017) * step(0.120, 0.113, np.abs(v - 0.200)) * (np.abs(n[s, 0]) > 0.5) * (np.abs(w - 0.340) < 0.034) * (right & (x[s] > 0.55)), 0.8, 0.006)
    darken(t, s, line(x[s], 0.050, 0.018) * step(0.100, 0.093, np.abs(v + 1.060)) * ((n[s, 2] > 0.5) & right & (np.abs(x[s] - 0.300) < 0.200) & (v < -0.9)), 0.75, 0.006)
    darken(t, s, outline(v, w, -0.700, 0.330, 0.170, 0.055, 0.015, 0.007) * ((n[s, 0] > 0.8) & right), 0.6)
    darken(t, s, line(v, 0.036, 0.014) * (top & ~right & (np.abs(v + 1.08) < 0.06)), 0.7, 0.005)
    # Bumper: black and yellow plate below the grey roll, worn at the edge.
    s = t["lip"]
    face = (z[s] < 0.190) & (y[s] > 1.10)
    warning(t, s, x[s] - 0.9 * z[s], face, 0.150)
    # Steel hatches, folded parts.
    s = t["steel"] & (n[:, 2] > 0.8) & (z > 0.48) & (x > 0.2)
    darken(t, s, line(y[s], 0.034, 0.014) * step(0.110, 0.100, np.abs(x[s] - 0.420)), 0.75, 0.005)
    s = t["belt"]
    round_ = y[s] > 0.72
    a = np.arctan2(z[s] - 0.430, y[s] - 0.800) * 0.088
    darken(t, s, line(np.where(round_, a, y[s]), 0.046, 0.013), 0.55, 0.004)
    s = t["keel"] & (y < -1.21)
    darken(t, s, line(x[s], 0.060, 0.022), 0.6, 0.006)
    s = t["dark"] & (n[:, 1] < -0.7) & (z > 0.19)
    darken(t, s, line(z[s], 0.030, 0.012), 0.6, 0.005)

    # --- track units
    s = t["track"]
    metal(t, s, rgb(92, 82, 66), 1.5, 0.65, 0.4)
    sloped = np.abs(n[s, 1]) > 0.4
    along = np.where(sloped, z[s] * 1.32, y[s])
    darken(t, s, line(along, 0.046, 0.016) * (np.abs(n[s, 0]) < 0.6), 0.8, 0.010)
    grain = noise(p[s], (60, 14, 60), 3, 57)
    t.col[s] = mix(t.col[s], rgb(150, 122, 84), 0.45 * step(0.45, 0.70, grain))
    s = t["skirt"] & (np.abs(n[:, 0]) > 0.6)
    v, w = y[s], z[s]
    for y0, y1 in PODS.values():
        m = (y0 + y1) / 2
        here = (v > y0) & (v < y1)
        darken(t, s, np.maximum(line(v - m - 0.150, 9, 0.010), line(v - m + 0.190, 9, 0.010)) * here, 0.65)
        tint(t, s, stamp(text_mask("CYV"), 0.5 + flip[s] * (v - m - 0.020) / 0.150, (w - 0.165) / 0.062) * here, (222, 214, 190), 0.8)
    s = t["lid"] & (n[:, 2] > 0.4)
    for y0, y1 in PODS.values():
        m = (y0 + y1) / 2
        darken(t, s, outline(ax[s], y[s], 0.855, m, 0.038, 0.330, 0.012, 0.006), 0.5)
    # Dust from below.
    s = t["team cab hull lid skirt dark lip keel"]
    dust = step(0.34, 0.04, z[s] + 0.14 * (noise(p[s], 7, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 88, 60), 0.55 * dust)
    t.team[s] *= 1 - 0.45 * dust
