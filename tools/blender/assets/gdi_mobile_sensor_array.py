"""GDI Mobile Sensor Array, 2.3 m long. Front is +Y.

Layout and size after the voxel model (LPST, 0.059 m per voxel): cab on the left in front, the lying mast on the right, a housing with a sloping
front and a thick antenna behind the cab, four track pods under grey guards. Forms after Westwood's press render: raked cab with three search
lights on its roof, a mast of flat plates in bolted clamps, thick rams, mesh grilles, stabiliser legs with cone feet, an orange beacon.
gdi_deployed_sensor_array.py builds the same machine standing on its legs with the mast up; nod_mobile_sensor_array.py paints it for Nod."""
import math

from gdi_amphibious_apc import RED, WARM, dress, emblem, glazed, lens, letters, mesh
from kit import bevelled, prune, solid
from materials_gdi import bare_steel, caked_mud, hull_wear, rain_runs

NAME = "gdi_mobile_sensor_array"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_mobile_sensor_array_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.007
SHARP = 24
PARTS = ["hull", "sill", "cab", "pane", "box", "spot", "guard", "track", "well", "wheel", "deck", "bed", "house", "vent", "beacon", "locker", "yoke", "ram", "rod", "reel", "aerial", "leg", "foot", "tail",
         "mast", "clamp", "tip", "core", "joint", "dish", "back", "feed", "torn"]
MAST_PARTS = "mast clamp tip core"  # raised with the mast; painted lying down

POD_X = (0.375, 0.665)
PODS = {"f": (0.020, 1.045), "r": (-1.100, -0.035)}
TRACK_H, ROAD_R, ROAD_Z = 0.235, 0.080, 0.108
PIVOT = (0.20, -0.570, 0.62)           # the mast turns around X here
SLIDE = 0.20                           # and slides this far through its yoke as it rises, or its tail would go through the deck
RAM_FOOT, RAM_AT = (0.30, 0.43), 0.30  # (y, z) of the rams' feet; how far from the pivot they hold the mast when it lies
RAM_X = (0.105, 0.295)
MAST_X, MAST_Z, HALF, TALL = 0.20, 0.725, 0.152, 0.158
CLAMPS = (-0.715, 0.045, 0.555)
LEG_X, LEG_Y, LEG_LONG = 0.360, {1: 1.090, -1: -1.145}, 0.300
LEG_UP, FOOT_UP = 0.050, 0.120         # how much higher they are when folded
SLOPE = ((0.050, 0.430), (-0.270, 0.880))  # (y, z) of the sloping front of the housing
SPOTS = (-0.285, -0.160, -0.035)


def axle_y(pair, i):
    y0, y1 = PODS[pair]
    return y0 + 0.215 + (y1 - y0 - 0.43) * i / 2


def ring_z(z, x0, x1, y0, y1, cut):
    from asset_lib import rect

    return rect((x0 + x1) / 2, (y0 + y1) / 2, z, (x1 - x0) / 2, (y1 - y0) / 2, cut)


def running_gear(b, bone, axles=True):
    """Four pods: a band with a sunken side, three road wheels, a thick guard whose ends slope down."""
    x0, x1 = POD_X
    for pair, (y0, y1) in PODS.items():
        for s in (-1, 1):
            with b.at(mirror=s < 0):
                b.bone = bone

                def band(i):
                    return [(y0 + 0.20 + 0.4 * i, i), (y1 - 0.20 - 0.4 * i, i), (y1 - 0.055 - i, TRACK_H * 0.42), (y1 - i, TRACK_H * 0.72), (y1 - 0.04 - i, TRACK_H - i),
                            (y0 + 0.04 + i, TRACK_H - i), (y0 + i, TRACK_H * 0.72), (y0 + 0.055 + i, TRACK_H * 0.42)]

                put = lambda line, x: [(x, y, z) for y, z in line]  # noqa: E731
                b.loft([put(band(0), x0), put(band(0), x1), put(band(0.030), x1), put(band(0.030), x1 - 0.060)], ["track", "track", "well"], top="well")
                g1 = x1 + 0.024
                b.loft([[(x0 - 0.01, y0 - 0.018, 0.196), (g1, y0 - 0.018, 0.196), (g1, y1 + 0.018, 0.196), (x0 - 0.01, y1 + 0.018, 0.196)],
                        [(x0 - 0.01, y0 - 0.018, 0.250), (g1, y0 - 0.018, 0.250), (g1, y1 + 0.018, 0.250), (x0 - 0.01, y1 + 0.018, 0.250)],
                        [(x0 - 0.01, y0 + 0.055, 0.338), (g1 - 0.070, y0 + 0.055, 0.338), (g1 - 0.070, y1 - 0.055, 0.338), (x0 - 0.01, y1 - 0.055, 0.338)]], "guard")
                for i in range(3):
                    b.bone = f"axle_{pair}{i}" if axles else bone
                    r = ROAD_R
                    with b.at(loc=(x1 - 0.060, axle_y(pair, i), ROAD_Z), rot=(0, 90, 0)):
                        b.lathe((0, 0, 0), [(r, 0, "wheel"), (r, 0.046, "wheel"), (r * 0.72, 0.050, "wheel"), (r * 0.40, 0.062, "wheel"), (0, 0.062, "wheel")], 11)
    b.bone = bone


def hull(b):
    b.box((0, -0.03, 0.225), (0.76, 2.10, 0.23), "deck", floor=True)
    # Bright sill between the guards and the deck, end beams that carry the legs.
    for s in (-1, 1):
        b.box((0.362 * s, -0.03, 0.358), (0.066, 2.08, 0.060), "sill", taper=0.014)
    for y0, y1, lean in ((1.00, 1.058, -0.012), (-1.115, -1.05, 0.012)):
        lo = [(-0.41, y0, 0.150), (0.41, y0, 0.150), (0.41, y1, 0.150), (-0.41, y1, 0.150)]
        hi = [(x, y + (lean if (y > 0) == (y == max(y0, y1, key=abs)) else 0), 0.345) for x, y, _ in lo]
        b.prism(lo, hi, "hull", floor=True)
    # Cab: a block with a raked wind screen, a thick roof that hangs over it.
    b.loft([ring_z(0.340, -0.362, 0.034, 0.500, 1.052, 0.045), ring_z(0.592, -0.362, 0.034, 0.500, 1.046, 0.045), ring_z(0.612, -0.345, 0.020, 0.512, 1.026, 0.040),
            ring_z(0.838, -0.315, 0.004, 0.525, 0.905, 0.040)], ["cab", "cab", "pane"], floor=False)
    b.loft([ring_z(0.826, -0.345, 0.022, 0.505, 0.955, 0.045), ring_z(0.846, -0.362, 0.034, 0.490, 0.975, 0.050), ring_z(0.888, -0.362, 0.034, 0.490, 0.965, 0.050),
            ring_z(0.928, -0.318, 0.004, 0.535, 0.900, 0.050)], "cab")
    # Three search lights on a bar on its roof.
    b.box((-0.160, 0.800, 0.948), (0.310, 0.060, 0.060), "spot")
    for x in SPOTS:
        with b.at(loc=(x, 0.755, 0.988), rot=(-90, 0, 0)):
            b.lathe((0, 0, 0), [(0.034, 0, "spot"), (0.054, 0.060, "spot"), (0.054, 0.140, "spot"), (0.044, 0.142, "spot"), (0.042, 0.130, "spot"), (0, 0.130, "spot")], 10)
    # Two lamp boxes in front.
    for x, z in ((-0.190, 0.380), (0.205, 0.400)):
        b.prism([(x - 0.100, 1.03, z - 0.052), (x + 0.100, 1.03, z - 0.052), (x + 0.100, 1.138, z - 0.044), (x - 0.100, 1.138, z - 0.044)],
                [(x - 0.100, 1.03, z + 0.062), (x + 0.100, 1.03, z + 0.062), (x + 0.092, 1.126, z + 0.050), (x - 0.092, 1.126, z + 0.050)], "box", floor=True)
    # Reel on the low deck behind the cab.
    b.tube([(-0.300, 0.330, 0.450), (-0.030, 0.330, 0.450)], 0.085, 10, "reel")
    for x in (-0.300, -0.030):
        b.tube([(x - 0.016, 0.330, 0.450), (x + 0.016, 0.330, 0.450)], 0.112, 10, "yoke", cap=True)
    # Housing with the sloping front: chamfered along its outline.
    bevelled(b, [(-1.050, 0.340), (0.062, 0.340), SLOPE[0], SLOPE[1], (-0.985, 0.880), (-1.050, 0.800)], "x", -0.362, 0.026, "house", 0.030, 0.030)
    b.prism([(-0.275, -0.740, 0.870), (-0.055, -0.740, 0.870), (-0.055, -0.420, 0.870), (-0.275, -0.420, 0.870)],
            [(-0.250, -0.715, 0.925), (-0.080, -0.715, 0.925), (-0.080, -0.450, 0.925), (-0.250, -0.450, 0.925)], "vent")
    b.lathe((-0.290, -0.345, 0), [(0.036, 0.872, "beacon"), (0.034, 0.925, "beacon"), (0.018, 0.948, "beacon"), (0, 0.950, "beacon")], 8)
    b.lathe((-0.165, -0.890, 0), [(0.060, 0.872, "aerial"), (0.052, 0.930, "aerial"), (0.029, 0.945, "aerial"), (0.024, 1.220, "aerial"), (0.012, 1.500, "aerial"), (0, 1.500, "aerial")], 7)
    # Tail: locker, lamps.
    b.box((-0.180, -1.105, 0.440), (0.290, 0.120, 0.190), "locker", taper=0.020, floor=True)
    for s in (-1, 1):
        b.box((0.375 * s, -1.090, 0.385), (0.075, 0.070, 0.075), "tail", floor=True)


def mast_bed(b):
    """What the mast lies on: trestle in front, yoke at the pivot. It stays down."""
    b.loft([ring_z(0.340, 0.048, 0.378, 0.470, 1.048, 0.030), ring_z(0.480, 0.048, 0.378, 0.470, 1.036, 0.030), ring_z(0.545, 0.080, 0.330, 0.520, 0.975, 0.030)], "bed", floor=False)
    for x0, x1 in ((0.008, 0.0425), (0.3575, 0.412)):
        bevelled(b, [(PIVOT[1] + u, v) for u, v in ((-0.155, 0.340), (0.185, 0.340), (0.085, 0.690), (0.040, 0.722), (-0.040, 0.722), (-0.080, 0.690))], "x", x0, x1, "yoke", 0.010, 0.010)
    b.tube([(0.400, PIVOT[1], PIVOT[2]), (0.438, PIVOT[1], PIVOT[2])], 0.056, 10, "yoke", cap=True)
    y, z = RAM_FOOT
    b.box((0.200, y, z - 0.040), (0.320, 0.110, 0.090), "yoke", taper=0.016)


def mast(b):
    """The mast as it lies on the vehicle: a foot, two lengths and a thicker head, dark steel clamps over the joints."""
    from asset_lib import rect_y

    x, z = MAST_X, MAST_Z
    at = lambda y, by=0.0, cut=0.040: rect_y(x, y, z, HALF + by, TALL + by, cut)  # noqa: E731
    b.loft([at(-1.062, -0.028, 0.0236), at(-1.036), at(-0.700)], "mast")
    b.loft([at(-0.730), at(0.050)], "mast", cap=False)
    b.loft([at(0.040, -0.014), at(0.560, -0.014)], "mast", cap=False)
    b.loft([at(0.545, -0.010), at(0.590, 0.010, 0.048), at(0.950, 0.010, 0.048), at(0.990, -0.026, 0.027)], "mast")
    # The first clamp ends up between the plates of the yoke: thin at its sides.
    y = CLAMPS[0]
    b.loft([rect_y(x, q, z, HALF + 0.004, TALL + 0.016, 0.041) for q in (y - 0.032, y + 0.032)], "clamp")
    for y in CLAMPS[1:]:
        b.loft([at(y - 0.032, 0.016, 0.046), at(y + 0.032, 0.016, 0.046)], "clamp")
    # Eye of the rams below, round shutter at the tip: the dish comes out here.
    b.box((x, PIVOT[1] + RAM_AT, z - TALL), (0.27, 0.095, 0.050), "clamp", floor=True, taper=0.012)
    with b.at(loc=(x, 0.984, z), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(0.122, -0.01, "tip"), (0.122, 0.022, "tip"), (0.100, 0.032, "tip"), (0.078, 0.012, "tip"), (0, 0.012, "tip")], 12)


def slid(lift):
    """How far the mast has moved along itself: early, before its tail comes down to the deck."""
    return SLIDE * math.sin(math.radians(min(90.0, 1.5 * lift)))


def ram_line(lift):
    """Feet and eyes of the rams with the mast raised by `lift` degrees: length and angle in the plane of (y, z)."""
    a = math.radians(lift)
    u, v = RAM_AT + slid(lift), MAST_Z - TALL - PIVOT[2]
    y = PIVOT[1] + u * math.cos(a) - v * math.sin(a) - RAM_FOOT[0]
    z = PIVOT[2] + u * math.sin(a) + v * math.cos(a) - RAM_FOOT[1]
    return math.hypot(y, z), math.atan2(z, y)


CYLINDER, STAGE, OUT = 0.54, 0.56, 0.32  # lengths of cylinder and stage; how far the stage comes out


def rams(b, lift, bones=(None, None, None)):
    """Cylinder and two stages; those that are inside the cylinder with the mast down are left out then."""
    length, a = ram_line(lift)
    first, _ = ram_line(0)
    last, _ = ram_line(90)
    slide = OUT * (length - first) / (last - first)
    at = lambda x, s: (x, RAM_FOOT[0] + s * math.cos(a), RAM_FOOT[1] + s * math.sin(a))  # noqa: E731
    for x in RAM_X:
        parts = [(0.0, CYLINDER, 0.047, "ram", 9)]
        parts += [(slide, slide + STAGE, 0.035, "rod", 8), (length - 0.51, length, 0.026, "rod", 7)] if lift else [(length - 0.10, length, 0.026, "rod", 7)]
        for (s0, s1, r, part, n), bone in zip(parts, bones):
            if bone:
                b.bone = bone
            b.tube([at(x, s0), at(x, s1)], r, n, part, cap=True)


def legs(b, out, bone=None):
    """Four legs on hinges at the end beams; folded in front of the beam or standing beside the tracks."""
    for sy in (1, -1):
        for sx in (1, -1):
            turn = sy * (10 if out else 180)
            if bone:
                b.bone = "leg_" + bone(sx, sy)
            with b.at(mirror=sx < 0):
                with b.at(loc=(LEG_X, LEG_Y[sy], 0 if out else LEG_UP), rot=(0, 0, turn)):
                    b.beam((0.0, 0, 0.215), (LEG_LONG + 0.02, 0, 0.190), 0.070, 0.082, "leg")
                    b.tube([(0, 0, 0.148), (0, 0, 0.272)], 0.050, 8, "yoke", cap=True)
            if bone:
                b.bone = "foot_" + bone(sx, sy)
            with b.at(mirror=sx < 0):
                with b.at(loc=(LEG_X, LEG_Y[sy], 0 if out else LEG_UP + FOOT_UP), rot=(0, 0, turn)):
                    b.lathe((LEG_LONG, 0, 0), [(0.064, 0, "foot"), (0.060, 0.026, "foot"), (0.030, 0.085, "foot"), (0.030, 0.270, "foot"), (0, 0.270, "foot")], 8)


def close(b, spare=None):
    """Last steps of the mesh: what nobody sees goes, flat triangles, a border in the texture at every hard edge."""
    import bmesh

    prune(b, turns=24, ups=(4, 14, 30, 60), spare=spare)
    b.bm.normal_update()
    quads = [f for f in b.bm.faces if len(f.verts) == 4 and sum(abs((f.verts[i].co - f.verts[0].co).dot(f.normal)) for i in (2, 3)) > 0.0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")
    b.bm.normal_update()
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(SHARP):
            e.seam = True


def shape(b, variant):
    running_gear(b, "tracks")
    b.bone = "body"
    hull(b)
    mast_bed(b)
    legs(b, False)
    rams(b, 0)
    b.bone = "mast"
    mast(b)
    close(b)


JOINTS = {"tracks": (None, (0, 0, 0.1)), "body": (None, (0, 0, 0.25)), "mast": ("body", PIVOT),
          **{f"axle_{p}{i}": (None, (0, axle_y(p, i), ROAD_Z)) for p in PODS for i in range(3)}}


def idle(t):
    a = math.tau * t
    return {"body": ((0, 0, 0.0020 * math.sin(8 * a)), (0, 0.20 * math.sin(6 * a), 0)), "mast": ((0, 0, 0), (0.10 * (1 + math.sin(6 * a + 1)), 0, 0))}


def move(t):
    """5 turns of the road wheels at 3.6 m/s."""
    a = math.tau * t
    pose = {"body": ((0, 0, 0.007 * math.sin(2 * a)), (0.8 * math.sin(a), 0.6 * math.sin(2 * a + 1), 0)),
            "mast": ((0, 0, 0), (0.30 * (1 + math.sin(2 * a - 0.8)), 0, 0)), "tracks": ((0, 0, 0.0025 * math.sin(3 * a)), (0, 0, 0))}
    for name in JOINTS:
        if name.startswith("axle"):
            pose[name] = ((0, 0, 0), (-1800 * t, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (5 * math.tau * ROAD_R / 3.6, move)}


# --- Paint in the coordinates of the vehicle with the mast down, also for the deployed model.

# The underside of the mast is what one sees of it when it stands: lighter, against the olive that hull_light() lays on undersides.
TONES = (("house", "all", -11, 1.15), ("bed", "all", -10, 1.15), ("hull", "all", 2, 1.08), ("cab pane", "all", -8, 1.13), ("mast", "all", -13, 1.12), ("mast", "under", -9, 1.10), ("mast", "top", 9, 1.0), ("sill locker leg", "all", -9, 1.06))
PAINTED = "hull sill cab pane house bed locker leg mast beacon"
METAL = "guard clamp yoke ram rod foot spot vent tip joint"


def running_paint(t):
    """Tracks, sunken sides and road wheels; the same on both sides of the war."""
    import materials as m
    import numpy as np
    from paint_lib import step

    x, y, z = t.p.T
    s = t["track"]
    m.coat(t, s, "rubber", 5)
    side = np.abs(t.n[s, 0]) > 0.7
    along = np.where(np.abs(t.n[s, 1]) > 0.6, z[s], y[s])
    edge = np.where((z[s] > 0.05) & (z[s] < 0.19) & side, z[s], y[s])
    d = np.abs((np.where(side, edge, along) / 0.066) % 1 - 0.5)
    gap = step(0.30, 0.42, d)
    m.darken(t, s, 14 * gap - 8 * step(0.24, 0.05, d))
    t.h[s] += 0.014 * step(0.40, 0.22, d)
    m.coat(t, t["well"], "machinery", -14)
    s = t["wheel"]
    m.coat(t, s, "steel_dark", -2)
    axles = np.array([axle_y(q, i) for q in PODS for i in range(3)])
    v = y[s] - axles[np.argmin(np.abs(y[s][:, None] - axles), axis=1)]
    w = z[s] - ROAD_Z
    r, a = np.hypot(v, w), np.degrees(np.arctan2(w, v))
    bolt = np.hypot(r - 0.045, ((a % 72) - 36) * np.radians(1) * 0.045)
    m.darken(t, s, 30 * step(0.013, 0.009, bolt) + 26 * step(0.066, 0.071, r) + 12 * step(0.008, 0.003, np.abs(r - 0.030)))


def windows(t):
    """Two panes in front, two on each side, in the frame that is painted already."""
    import numpy as np

    s = t["pane"]
    x, y, z = t.p[s].T
    front, flank = t.n[s, 1] > 0.42, np.abs(t.n[s, 0]) > 0.8
    rake = np.interp(z, (0.612, 0.838), (1.026, 0.905))
    sill = np.minimum(z - 0.640, 0.822 - z)
    glazed(t, s, np.where(front, np.minimum(np.minimum(0.122 - np.abs(x + 0.160), np.abs(x + 0.160) - 0.009), sill),
                          np.where(flank, np.minimum(np.minimum(y - 0.590, rake - 0.072 - y), np.minimum(np.abs(y - 0.755) - 0.010, sill)), -1.0)))


def layout(t):
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, top = np.abs(x), n[:, 2] > 0.8
    running_paint(t)

    # Guards: grey plates with a joint and a row of slots, warning stripes worn thin at the outer ends.
    s = t["guard"]
    m.coat(t, s, "steel_dark", -17)
    f = s & (n[:, 2] > 0.5)
    front = y[f] > -0.01
    v = y[f] - np.where(front, 0.53, -0.57)
    m.seam(t, f, np.abs(v) - 0.180, "flap")
    slot = step(0.018, 0.013, np.abs((v / 0.056) % 1 - 0.5) * 0.056) * step(0.126, 0.120, np.abs(v)) * step(0.046, 0.040, np.abs(ax[f] - 0.480))
    m.darken(t, f, 34 * slot)
    t.h[f] -= 0.008 * slot

    m.coat(t, t["hull"], "gdi_dark", 8)
    f = t["hull"] & (np.abs(n[:, 1]) > 0.7)
    m.stripes(t, f, x[f] + z[f], step(0.100, 0.108, ax[f]) * step(0.345, 0.335, ax[f]) * step(0.200, 0.206, z[f]) * step(0.330, 0.322, z[f]), 0.120, 0.45)
    m.coat(t, t["sill"], "team", 0)
    s = t["deck"]
    m.coat(t, s, "machinery", 2)
    f = s & top
    tread = np.maximum(step(0.38, 0.46, np.abs((y[f] / 0.050) % 1 - 0.5)), 0)
    m.darken(t, f, 9 * tread)
    t.h[f] -= 0.004 * tread

    # Cab: front plate and door in the owner's colour, slats below the wind screen, panes in painted posts.
    s = t["cab"]
    m.coat(t, s, "gdi_light", 3)
    f = s & (n[:, 1] > 0.7) & (z < 0.61)
    m.coat(t, f, "team", 0)
    u, v = x[f] + 0.164, z[f] - 0.520
    slat = step(0.36, 0.44, np.abs((v / 0.034) % 1 - 0.5)) * step(0.120, 0.114, np.abs(u)) * step(0.053, 0.048, np.abs(v))
    m.darken(t, f, 34 * slat)
    t.h[f] -= 0.010 * slat
    f = s & (n[:, 0] < -0.8) & (z < 0.61)
    u, v = -(y[f] - 0.765), z[f] - 0.470
    m.hatch(t, f, u, v, (-0.165, 0.165, -0.108, 0.108), -3, 0.02, seams="flap")
    emblem(t, f, u, v, 0.185)
    m.coat(t, t["pane"], "gdi_dark", 6)
    windows(t)
    f = t["cab"] & top & (z > 0.90)
    m.hatch(t, f, x[f], y[f], (-0.265, -0.050, 0.590, 0.755), 5, 0.03, seams="flap")

    # Lamps.
    s = t["box"]
    m.coat(t, s, "machinery", 4)
    f = s & (n[:, 1] > 0.8)
    u, v = np.where(x[f] < 0, x[f] + 0.190, x[f] - 0.205), z[f] - np.where(x[f] < 0, 0.383, 0.403)
    lens(t, f, np.abs(u) - 0.046, v, (0.034, 0.034), *WARM, True)
    s = t["spot"]
    m.coat(t, s, "machinery", 9)
    f = s & (n[:, 1] > 0.8) & (y > 0.86)
    u = np.min([np.abs(x[f] - c) for c in SPOTS], axis=0)
    lens(t, f, u, z[f] - 0.988, (0.040, 0.040), *WARM, True)
    s = t["beacon"]
    m.coat(t, s, "gdi_brown", 0)
    f = s & (z > 0.895)
    t.col[f], t.team[f], t.rough[f] = np.array((0.80, 0.33, 0.05), np.float32) * (0.75 + 0.4 * noise(p[f], 40, 2, 7))[:, None], 0, 0.25
    t.glow[f] = (0.42, 0.13, 0.01)
    s = t["tail"]
    m.coat(t, s, "machinery", 2)
    f = s & (n[:, 1] < -0.7)
    lens(t, f, ax[f] - 0.375, z[f] - 0.385, (0.027, 0.027), *RED)

    # Housing: calm plates, a big mesh grille on the slope, the number and a grille on its side.
    s = t["house"]
    m.coat(t, s, "gdi_main", 7)
    f = s & (n[:, 1] > 0.5) & (n[:, 2] > 0.3)
    v = (z[f] - 0.655) / math.sin(math.atan2(0.45, 0.32))
    mesh(t, f, x[f] + 0.168, v, np.minimum(0.130 - np.abs(x[f] + 0.168), 0.200 - np.abs(v)))
    m.seam(t, f, np.minimum(0.145 - np.abs(x[f] + 0.168), 0.215 - np.abs(v)), "flap")
    m.darken(t, f, 24 * step(0.012, 0.008, np.abs(v)) * step(0.130, 0.126, np.abs(x[f] + 0.168)))
    f = s & (n[:, 0] < -0.8)
    m.plates(t, f, y[f], z[f], [(-9, -0.780, -9, 9, "gdi_main", 9), (-0.780, 9, 0.470, 9, "gdi_light", 4), (-0.780, 9, -9, 0.470, "gdi_dark", 9)], "flap")
    letters(t, f, "07", -(y[f] + 0.520), z[f] - 0.665, 0.200)
    m.vent(t, f, y[f], z[f], (-0.985, -0.835, 0.500, 0.740), 0.030, 0.024)
    f = s & (n[:, 0] > 0.8)
    m.plates(t, f, y[f], z[f], [(-9, -0.600, -9, 9, "gdi_main", 7), (-0.600, 9, -9, 9, "gdi_light", 1)], "flap")
    m.hatch(t, f, y[f], z[f], (-0.500, -0.270, 0.440, 0.780), -4, 0.03, seams="flap")
    f = s & top & (z > 0.87)
    m.seam(t, f, y[f] + 0.785, "flap")
    s = t["vent"]
    m.coat(t, s, "machinery", 12)
    f = s & top
    m.darken(t, f, 24 * step(0.24, 0.30, np.abs((y[f] / 0.044) % 1 - 0.5)) * step(0.078, 0.072, np.abs(x[f] + 0.165)))
    m.coat(t, t["aerial"], "machinery", -8)
    s = t["bed"]
    m.coat(t, s, "gdi_main", 11)
    f = s & (n[:, 0] > 0.8)
    m.hatch(t, f, y[f], z[f], (0.560, 0.960, 0.372, 0.468), 4, 0.015, seams="flap")
    s = t["locker"]
    m.coat(t, s, "team", 0)
    f = s & (n[:, 1] < -0.8)
    m.seam(t, f, z[f] - 0.485, "flap")
    m.darken(t, f, 34 * step(0.030, 0.026, np.abs(np.abs(x[f] + 0.180) - 0.075)) * step(0.012, 0.008, np.abs(z[f] - 0.485)))
    s = t["reel"]
    m.coat(t, s, "machinery", 0)
    m.darken(t, s, -12 * np.cos(x[s] / 0.036 * math.tau))
    t.h[s] += 0.010 * np.cos(x[s] / 0.036 * math.tau)
    m.coat(t, t["leg"], "gdi_light", 2)
    m.coat(t, t["ram"], "steel_dark", -14)
    m.coat(t, t["rod"], "steel", -9)
    m.coat(t, t["foot"], "steel_dark", -14)
    s = t["yoke"]
    m.coat(t, s, "steel_dark", -12)
    # Plain disc with one round bolt on the pivot and on the reel.
    f = s & (np.abs(n[:, 0]) > 0.8)
    r = np.where(y[f] < 0, np.hypot(y[f] - PIVOT[1], z[f] - PIVOT[2]), np.hypot(y[f] - 0.330, z[f] - 0.450))
    m.darken(t, f, 10 * step(0.007, 0.003, np.abs(r - 0.028)) - 6 * step(0.026, 0.022, r))

    # Mast: foot, first length in the owner's colour, second length, head; bolts beside the clamps.
    s = t["mast"]
    m.coat(t, s, "gdi_light", 15)  # the sign of the machine, light yellow in the sprite
    f = s & (y > CLAMPS[0]) & (y < CLAMPS[1])
    m.coat(t, f, "team", 0, 4)
    f = s & (y > CLAMPS[2])
    m.coat(t, f, "gdi_light", 13)
    f = s & (np.abs(n[:, 1]) < 0.3)
    flat = np.abs(n[f, 0]) > 0.8
    u = np.where(flat, z[f] - MAST_Z, x[f] - MAST_X)
    straight = np.maximum(np.abs(n[f, 0]), np.abs(n[f, 2])) > 0.9
    bolt = np.min([np.hypot(y[f] - c - e, np.abs(u) - o) for c in CLAMPS for e in (-0.058, 0.058) for o in (0.030, 0.092)], axis=0)
    m.darken(t, f, straight * (18 * step(0.017, 0.012, bolt) - 14 * step(0.011, 0.007, bolt)))
    t.h[f] += 0.010 * straight * step(0.014, 0.009, bolt)
    f = s & (np.abs(n[:, 0]) > 0.8)
    m.hatch(t, f, y[f], z[f], (0.165, 0.440, MAST_Z - 0.092, MAST_Z + 0.092), -4, 0.02, seams="flap")
    m.vent(t, f, y[f], z[f], (0.665, 0.880, MAST_Z - 0.085, MAST_Z + 0.085), 0.030, 0.024)
    letters(t, f, "07", (y[f] + 0.335) * np.sign(n[f, 0]), z[f] - MAST_Z, 0.180)
    f = s & (np.abs(n[:, 2]) > 0.9)
    m.hatch(t, f, x[f], y[f], (MAST_X - 0.085, MAST_X + 0.085, -0.560, -0.120), 4, 0.02, seams="flap")
    m.vent(t, f, x[f], y[f], (MAST_X - 0.080, MAST_X + 0.080, 0.655, 0.880), 0.030, 0.024)
    m.coat(t, t["clamp"], "steel_dark", -18)
    s = t["tip"]
    m.coat(t, s, "machinery", 10)
    f = s & (n[:, 1] > 0.8)
    m.darken(t, f, 12 * step(0.008, 0.004, np.abs(np.hypot(x[f] - MAST_X, z[f] - MAST_Z) - 0.045)))
    if t["core"].any():
        m.coat(t, t["core"], "machinery", -10)


def soiled(t):
    """Earth: on the tracks and wheels, in ragged patches on the guards' skirts, the end beams, legs and feet."""
    import numpy as np

    sel = t["track well wheel guard hull leg foot sill locker cab house"]
    x, y, z = t.p[sel].T
    band, wheel, skirt, foot, upper = (t[q][sel] for q in ("track", "wheel well", "guard hull", "leg foot", "sill locker cab house"))
    share = np.where(band, 0.26, np.where(wheel, 0.16, 0.0))
    share = np.where(skirt, np.interp(z, (0.19, 0.25, 0.30), (0.34, 0.10, 0.0)), share)
    share = np.where(foot, np.interp(z, (0.0, 0.20, 0.30), (0.45, 0.20, 0.05)), share)
    share = np.where(upper, np.interp(z, (0.34, 0.46), (0.05, 0.0)), share)
    side, rear = np.sign(x), y < -0.01
    groups = [part & (side == k) & (rear == q) for part in (band, wheel, skirt, foot, upper) for k in (1, -1) for q in (False, True)]
    caked_mud(t, sel, share, 80, groups, None, 0.28)


def worn(t):
    import numpy as np

    z = t.p[:, 2]
    for i, (part, low, k) in enumerate((("cab", 0.6, 0.9), ("house", 0.6, 1.0), ("mast", 0.5, 1.0), ("bed hull", 0.8, 0.9), ("sill locker leg", 0.6, 0.7))):
        hull_wear(t, t[part], 200 + 30 * i, np.full(int(t[part].sum()), low), 0.6 * k)
    steep = np.abs(t.n[:, 2]) < 0.35
    for i, (part, under, k, long) in enumerate((("cab", 0.600 - z, 0.55, 0.16), ("house", 0.850 - z, 0.65, 0.24), ("mast", 0.850 - z, 0.50, 0.16), ("locker", 0.520 - z, 0.5, 0.12))):
        s = t[part] & steep
        rain_runs(t, s, np.maximum(under[s], 0), k, 340 + 4 * i, long)
    for i, (part, streak, dark) in enumerate((("guard", 0.15, 0.25), ("clamp", 0.4, 0.4), ("ram foot", 0.4, 0.5), ("vent spot tip", 0.3, 0.3), ("yoke", 0.15, 0.0))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


def paint(t, variant):
    dress(t, layout, PAINTED, METAL, TONES, worn, soiled)
