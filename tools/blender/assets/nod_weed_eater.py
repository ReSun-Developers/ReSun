"""Nod Weed Eater, 2.15 m long, so a good deal smaller than the harvester (2.9 m), as in the original. Front is +Y.

Size, plan, wheels and team areas after the original voxel model (WEED, 0.059 m per voxel): a wide stepped scoop with a
prong at each end, a low pale cab on the left beside dark machinery with pipes, a dark neck, a big tank that sits a little
right of the middle over a chassis in the owner's colour. Two framed bays of the scoop and the round dark tank after the
original's sidebar picture. No Westwood render of it was found.

It docks at the Tiberium Waste Facility with its back in the mouth of the tunnel (nod_tiberium_waste_facility.py, tunnel()): the truck
stands 2 m from the middle of the building and looks away from it, so the mouth begins at y = -0.88, its middle is at x = 0.10, it is
0.54 m wide on each side and 0.59 m high, with a deck 0.125 m and rails 0.215 m high (0.335 to 0.425 m from its middle). Whatever is higher
or wider than that ends before y = -0.88; only the outlet of the tank, a round flange on the axis of the mouth, reaches into it."""
import math

from kit import prune

NAME = "nod_weed_eater"
FOLDER, ART = "vehicles/nod", "vehicles/nod_weed_eater_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL = 0.007
PARTS = ["cab", "roof", "glass", "team", "steel", "dark", "filter", "engine", "pipe", "scoop", "step", "bay", "tank", "lid", "outlet", "tyre", "rim", "lamp", "tail", "strip"]

TANK_X = 0.095
TANK = (-0.872, -0.115)  # back and front of the tank, y
OUTLET = (0.330, 0.165)  # height of its middle and its radius
HOOPS = (-0.330, -0.655)
# name: (y, radius, half width, distance from the middle)
AXLES = {"a": (0.385, 0.1250, 0.062, 0.525), "b": (0.055, 0.1250, 0.062, 0.525), "c": (-0.640, 0.1875, 0.085, 0.475)}
NECK, HINGE = (0.0, -0.080, 0.30), (0, 0.560, 0.260)
SLOPE = [(0.910, 0.060), (0.800, 0.140), (0.690, 0.245), (0.580, 0.385)]  # face of the scoop, (y, z)


def cut_box(x0, x1, y0, y1, z, cut):
    from asset_lib import rect

    return rect((x0 + x1) / 2, (y0 + y1) / 2, z, (x1 - x0) / 2, (y1 - y0) / 2, cut)


def wheel(b, r, w, segs):
    """Around the Z axis, outside up; every other corner of the tread stands out."""
    first = len(b.bm.verts)
    b.lathe((0, 0, 0), [(0, -w * 0.8, "tyre"), (r * 0.90, -w, "tyre"), (r, -w * 0.72, "tyre"), (r, w * 0.72, "tyre"), (r * 0.90, w, "tyre"),
                        (r * 0.62, w * 0.94, "rim"), (r * 0.52, w * 0.60, "rim"), (r * 0.24, w * 0.66, "rim"), (r * 0.20, w * 1.05, "rim"), (0, w * 1.05, "rim")], segs)
    b.bm.verts.ensure_lookup_table()
    for v in b.bm.verts[first:]:
        if abs(math.hypot(v.co.x, v.co.y) - r) < 1e-4:
            i = round((math.degrees(math.atan2(v.co.y, v.co.x)) - 135) / (360 / segs)) % segs
            grow = 1.0 if (i % 2 == 0) == (v.co.z > 0) else 0.955
            v.co.x, v.co.y = v.co.x * grow, v.co.y * grow


def mudguard(b, x0, x1, ys, z, drop, part="team", thick=0.045):
    """Flat plate over the wheels, both ends turned down."""
    y0, y1 = ys
    line = [(y0 - 0.030, z - drop), (y0 + 0.045, z), (y1 - 0.045, z), (y1 + 0.030, z - drop)]
    b.loft([[(x1, y, h), (x0, y, h), (x0, y, h + thick), (x1, y, h + thick)] for y, h in line], part)


def front(b):
    from asset_lib import rect_y

    b.loft([cut_box(-0.440, 0.440, -0.135, 0.545, 0.115, 0.03), cut_box(-0.440, 0.440, -0.135, 0.545, 0.335, 0.03)], "dark")
    for y in (AXLES["a"][0], AXLES["b"][0]):
        b.tube([(-0.47, y, 0.125), (0.47, y, 0.125)], 0.034, 6, "steel")
    mudguard(b, -0.615, -0.365, (-0.130, 0.550), 0.305, 0.075)
    mudguard(b, 0.455, 0.615, (-0.130, 0.550), 0.305, 0.075)
    b.loft([cut_box(-0.370, 0.460, 0.470, 0.575, 0.300, 0.0), cut_box(-0.370, 0.460, 0.470, 0.570, 0.362, 0.0)], "team")
    # Cab: low box with cut corners, dark window band in front, pale roof panel.
    b.loft([cut_box(-0.400, 0.110, 0.060, 0.465, 0.325, 0.030), cut_box(-0.405, 0.115, 0.055, 0.470, 0.445, 0.035), cut_box(-0.375, 0.085, 0.080, 0.425, 0.545, 0.045),
            cut_box(-0.335, 0.045, 0.115, 0.385, 0.582, 0.040)], ["cab", "cab", "roof"], top="roof")
    b.prism([(-0.345, 0.420, 0.452), (0.055, 0.420, 0.452), (0.055, 0.474, 0.452), (-0.345, 0.474, 0.452)],
            [(-0.330, 0.390, 0.530), (0.040, 0.390, 0.530), (0.040, 0.440, 0.530), (-0.330, 0.440, 0.530)], "glass", floor=True)
    b.prism([(-0.412, 0.170, 0.452), (-0.370, 0.170, 0.452), (-0.370, 0.375, 0.452), (-0.412, 0.375, 0.452)],
            [(-0.390, 0.180, 0.525), (-0.350, 0.180, 0.525), (-0.350, 0.350, 0.525), (-0.390, 0.350, 0.525)], "glass", floor=True)
    # Pale locker beside the cab, as in the original, and the headlights.
    b.loft([cut_box(-0.485, -0.400, 0.215, 0.420, 0.345, 0.012), cut_box(-0.480, -0.400, 0.220, 0.415, 0.445, 0.012)], "steel")
    for x in (-0.520, 0.555):
        b.loft([rect_y(x, 0.420, 0.420, 0.042, 0.080, 0.014), rect_y(x, 0.545, 0.420, 0.046, 0.086, 0.014)], "steel")
        b.beam((x, 0.540, 0.462), (x, 0.552, 0.462), 0.070, 0.062, "lamp")
    # Machinery on the right: block with cut corners, a flat air filter on it, two hoses over the scoop.
    b.loft([cut_box(0.140, 0.500, 0.085, 0.520, 0.325, 0.03), cut_box(0.140, 0.500, 0.085, 0.520, 0.500, 0.03), cut_box(0.175, 0.475, 0.115, 0.470, 0.575, 0.04)], "engine")
    b.lathe((0.330, 0.270, 0), [(0.132, 0.560, "filter"), (0.132, 0.618, "filter"), (0.108, 0.646, "filter"), (0.0, 0.646, "filter")], 14)
    for x, top in ((0.225, 0.545), (0.400, 0.520)):
        b.tube([(x, 0.400, top), (x, 0.500, top + 0.022), (x, 0.590, top - 0.045), (x, 0.640, 0.335)], 0.046, 7, "pipe")
    b.tube([(0.468, 0.130, 0.480), (0.468, 0.130, 0.700), (0.468, 0.090, 0.760)], 0.030, 6, "steel", cap=True)
    # Pale rail behind, big duct from the machinery into the tank.
    b.box((0.325, 0.060, 0.455), (0.370, 0.060, 0.250), "steel", taper=0.012)
    b.tube([(0.310, 0.050, 0.470), (0.310, -0.090, 0.478), (0.270, -0.200, 0.520)], [0.105, 0.112, 0.112], 9, "pipe")


def neck(b):
    b.loft([cut_box(-0.200, 0.200, -0.300, 0.060, 0.170, 0.03), cut_box(-0.200, 0.200, -0.300, 0.060, 0.400, 0.03)], "dark")
    b.lathe((0, NECK[1], 0), [(0.125, 0.395, "steel"), (0.125, 0.440, "steel"), (0.095, 0.455, "steel"), (0, 0.455, "steel")], 10)
    for x in (-0.150, 0.110):
        b.tube([(x, 0.100, 0.420), (x, -0.030, 0.490), (x + 0.02, -0.180, 0.480)], 0.028, 6, "pipe")


def rear(b):
    from kit import solid

    x0, x1 = TANK_X - 0.355, TANK_X + 0.355
    y0, y1 = TANK
    b.loft([cut_box(-0.300, 0.330, -0.850, -0.260, 0.160, 0.05), cut_box(-0.330, 0.390, -0.865, -0.215, 0.340, 0.05)], "dark")
    b.tube([(-0.42, AXLES["c"][0], 0.1875), (0.42, AXLES["c"][0], 0.1875)], 0.050, 7, "steel")
    # Chassis frame in the owner's colour, with the guards over the wheels.
    b.loft([cut_box(x0 - 0.025, x1 + 0.025, y0 - 0.010, -0.235, 0.335, 0.07), cut_box(x0 - 0.030, x1 + 0.030, y0 - 0.012, -0.230, 0.440, 0.07)], "team", floor=True)
    mudguard(b, -0.580, x0 + 0.010, (-0.840, -0.395), 0.405, 0.060, thick=0.055)
    mudguard(b, x1 - 0.010, 0.580, (-0.840, -0.395), 0.405, 0.060, thick=0.055)
    # Tank: a box with a broad flat top, as in the voxel model, a little wider at its foot.
    b.loft([cut_box(x0 + 0.045, x1 - 0.045, y0 + 0.045, y1 - 0.045, 0.425, 0.10), cut_box(x0 - 0.025, x1 + 0.025, y0, y1, 0.500, 0.09), cut_box(x0 - 0.002, x1 + 0.002, y0 + 0.006, y1 - 0.006, 0.752, 0.085),
            cut_box(x0 + 0.032, x1 - 0.032, y0 + 0.040, y1 - 0.040, 0.805, 0.08), cut_box(x0 + 0.092, x1 - 0.092, y0 + 0.100, y1 - 0.100, 0.860, 0.06)], "tank", floor=False)
    b.loft([cut_box(x0 + 0.205, x1 - 0.205, y0 + 0.205, y1 - 0.205, 0.850, 0.05), cut_box(x0 + 0.215, x1 - 0.215, y0 + 0.215, y1 - 0.215, 0.880, 0.05)], "lid", floor=False)
    # Pale strip on the front edge of the tank.
    b.beam((TANK_X - 0.245, y1 - 0.028, 0.708), (TANK_X + 0.245, y1 - 0.028, 0.708), 0.065, 0.070, "strip")
    # Outlet: a pipe out of the tank's foot that ends in a flange with a round valve; it goes into the tunnel of the waste facility.
    z, r = OUTLET
    with b.at(loc=(TANK_X, 0, z), rot=(90, 0, 0)):
        b.lathe((0, 0, 0), [(r * 0.80, 0.800, "outlet"), (r * 0.80, 0.985, "outlet"), (r, 1.000, "outlet"), (r, 1.055, "outlet"), (r * 0.86, 1.068, "outlet"), (r * 0.70, 1.068, "outlet"), (r * 0.62, 1.035, "outlet"), (0.0, 1.050, "outlet")], 14)
    for s in (-1, 1):  # lamps on the back of the frame, struts that carry the flange
        b.box((TANK_X + 0.290 * s, y0 - 0.020, 0.388), (0.095, 0.040, 0.050), "tail", floor=True)
        with solid(b):
            b.beam((TANK_X + 0.215 * s, y0 + 0.030, 0.360), (TANK_X + 0.120 * s, -1.020, 0.330), 0.055, 0.075, "team")


def scoop(b):
    b.bone = "scoop"
    line = SLOPE
    # Dark bay plates, pale steps across them.
    b.slab([(0.560, 0.055), (0.890, 0.030)] + line, "x", -0.470, 0.470, "bay")
    for (y, z), h in zip([(0.868, 0.082), (0.770, 0.160), (0.672, 0.256)], (0.050, 0.055, 0.055)):
        b.prism([(-0.468, y - 0.045, z - 0.02), (0.468, y - 0.045, z - 0.02), (0.468, y + 0.035, z - 0.030), (-0.468, y + 0.035, z - 0.030)],
                [(-0.468, y - 0.050, z + h), (0.468, y - 0.050, z + h), (0.468, y + 0.012, z + h * 0.62), (-0.468, y + 0.012, z + h * 0.62)], "step")
    # Lip on the ground, top edge, cheeks and the divider between the bays.
    b.prism([(-0.520, 0.850, 0.022), (0.520, 0.850, 0.022), (0.520, 0.955, 0.022), (-0.520, 0.955, 0.022)],
            [(-0.520, 0.850, 0.082), (0.520, 0.850, 0.082), (0.520, 0.950, 0.040), (-0.520, 0.950, 0.040)], "scoop", floor=True)
    b.beam((-0.520, 0.578, 0.385), (0.520, 0.578, 0.385), 0.070, 0.062, "scoop")
    cheek = [(0.530, 0.050), (0.900, 0.022), (0.945, 0.090), (0.820, 0.200), (0.715, 0.305), (0.620, 0.430), (0.530, 0.430)]
    # The outer cheeks run out into the prongs, in one face.
    outer = [(0.530, 0.050), (0.860, 0.025), (0.915, 0.078), (0.980, 0.075), (0.980, 0.135), (0.870, 0.152), (0.820, 0.200), (0.715, 0.305), (0.620, 0.430), (0.530, 0.430)]
    for x0, x1 in ((0.468, 0.525), (-0.525, -0.468), (-0.024, 0.024)):
        b.slab([(y - 0.012, z - 0.012) for y, z in cheek] if abs(x0) < 0.1 else outer, "x", x0, x1, "scoop")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            # Prong: from the cheek down to the ground.
            b.loft([[(0.525, y, z - h), (0.468, y, z - h), (0.468, y, z + h), (0.525, y, z + h)] for y, z, h in ((0.978, 0.105, 0.030), (1.075, 0.045, 0.026))], "scoop")
            b.beam((0.320, 0.520, 0.190), (0.320, 0.600, 0.160), 0.070, 0.070, "steel")
    # Holders on the top edge.
    for x in (-0.410, -0.110, 0.110):
        b.box((x, 0.560, 0.432), (0.050, 0.075, 0.070), "dark", taper=0.008)


def shape(b, variant):
    b.bone = "front"
    front(b)
    b.bone = "rear"
    neck(b)
    rear(b)
    scoop(b)
    for name, (y, r, w, x) in AXLES.items():
        b.bone = f"axle_{name}"
        for s in (-1, 1):
            with b.at(loc=(x * s, y, r), rot=(0, 90 * s, 0)):
                wheel(b, r, w, 16 if r > 0.15 else 12)
    prune(b, keep=("axle_a", "axle_b", "axle_c", "scoop"), turns=24, ups=(8, 30, 60))


JOINTS = {"front": (None, (0, 0.2, 0.25)), "rear": (None, NECK), "scoop": ("front", HINGE),
          **{f"axle_{n}": ("rear" if n == "c" else None, (0, y, r)) for n, (y, r, _, _) in AXLES.items()}}


def idle(t):
    a = math.tau * t
    return {"front": ((0, 0, 0.0015 * math.sin(9 * a)), (0, 0.10 * math.sin(7 * a), 0)), "scoop": ((0, 0, 0), (0.6 * (1 - math.cos(a)), 0, 0))}


def move(t):
    """3.6 m/s: in 0.6667 s the small wheels turn three times and the big ones twice."""
    a = math.tau * t
    pose = {"front": ((0, 0, 0.004 * math.sin(2 * a)), (0.5 * math.sin(a), 0.5 * math.sin(2 * a + 1), 0)),
            "rear": ((0, 0, 0), (0, 0, 0.9 * math.sin(a))), "scoop": ((0, 0, 0), (4.0 + 0.9 * math.sin(2 * a), 0, 0))}
    for n, turns in (("a", 3), ("b", 3), ("c", 2)):
        pose[f"axle_{n}"] = ((0, 0, 0), (-360 * turns * t, 0, 0))
    return pose


CLIPS = {"idle": (4.0, idle), "move": (0.6667, move)}


def paint(t, variant):
    import materials as m
    import materials_nod as nod
    import nod_tick_tank as tank
    import numpy as np
    from paint_lib import line, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    up, flank = n[:, 2] > 0.8, np.abs(n[:, 0]) > 0.8
    m.edge_distance(t)

    # --- Dark steel in steps: tank and machinery near black, cab a pale worn grey, scoop bare steel.
    tank.skin(t, t["tank"], "nod_dark", -10, 1, wear=0.7, rust=0.10, rain=0.0)
    s = t["tank"]  # runs in space, not per side of the box, so that they do not change at the corners; the top as dark as in the voxel model
    m.darken(t, s, 7 * step(0.56, 0.72, noise(p[s] * np.array((34, 34, 1.6), np.float32), 1.0, 3, 76)) * step(0.80, 0.40, np.abs(n[s, 2])) + 4 * step(0.5, 0.9, n[s, 2]))
    tank.skin(t, t["lid"], "nod_dark", -11, 2, wear=0.4, rust=0.1)
    tank.skin(t, t["dark"], "machinery", -10, 3, wear=0.5, black=True)
    tank.skin(t, t["engine"], "machinery", -2, 4, wear=1.0, rust=0.4)
    tank.skin(t, t["filter"], "machinery", 0, 5)
    tank.skin(t, t["pipe"], "machinery", -4, 6, wear=0.0, rain=0.0)
    tank.skin(t, t["cab"], "nod_main", 3, 7, rust=0.25)
    tank.skin(t, t["roof"], "nod_panel", 3, 8, rain=0.5)
    tank.skin(t, t["steel"], "steel_dark", 5, 9, rust=0.3)
    tank.skin(t, t["strip"], "steel_dark", 19, 10, rust=0.2)
    tank.skin(t, t["outlet"], "steel_dark", -8, 11, rust=0.6)
    tank.skin(t, t["scoop"], "steel_dark", 16, 12, wear=1.3, rust=0.3)
    tank.skin(t, t["step"], "steel_dark", 7, 13, wear=1.5, rust=0.4)
    tank.skin(t, t["bay"], "machinery", -8, 14, wear=0.4, rust=0.8)

    # Tank: two hoops and a joint under the shoulder as paint, lid on top.
    s = t["tank"]
    hoop = np.min([np.abs(y[s] - c) for c in HOOPS], axis=0)
    m.seam(t, s, hoop - 0.038, "flap")
    m.darken(t, s, -6 * step(0.034, 0.028, hoop))
    s = t["tank"] & (np.abs(n[:, 1]) > 0.8)
    m.seam(t, s, np.where(z[s] < 0.640, np.abs(np.abs(x[s] - TANK_X) - 0.180), 9), "flap")
    s = t["lid"] & up
    m.hatch(t, s, x[s], y[s], (TANK_X - 0.105, TANK_X + 0.105, sum(TANK) / 2 - 0.130, sum(TANK) / 2 + 0.130), 3, 0.03, seams="flap")
    # Cab: hatch in the roof, door behind the side window.
    s = t["roof"] & up
    m.hatch(t, s, x[s], y[s], (-0.240, -0.050, 0.180, 0.325), 4, 0.03, seams="flap")
    s = t["cab"] & (n[:, 0] < -0.8)
    m.seam(t, s, np.abs(y[s] - 0.160), "flap")
    s = t["outlet"]  # bolts of the flange
    r, a = np.hypot(x[s] - TANK_X, z[s] - OUTLET[0]), np.degrees(np.arctan2(z[s] - OUTLET[0], x[s] - TANK_X))
    face = n[s, 1] < -0.6
    m.darken(t, s, 24 * face * step(0.012, 0.008, np.hypot(r - OUTLET[1] * 0.78, ((a / 36) % 1 - 0.5) * 36 / 57.3 * r)))

    m.finish(t, t["tank lid dark engine filter pipe cab roof steel strip outlet scoop step bay"], 0.4)
    t.metal[t["steel strip scoop step outlet"]] = 0.3

    # --- Black and ribs.
    s = t["engine"] & (np.abs(n[:, 2]) < 0.6)
    u = np.where(np.abs(n[s, 0]) > 0.6, y[s], x[s])
    nod.nod_slot(t, s, ((u / 0.052) % 1 - 0.5) * 0.052, np.minimum(z[s] - 0.375, 0.475 - z[s]), 0.014, 0.008)
    s = t["cab"] & (n[:, 1] < -0.7)
    nod.nod_slot(t, s, ((z[s] / 0.040) % 1 - 0.5) * 0.040, np.minimum(np.minimum(z[s] - 0.350, 0.435 - z[s]) + 0.01, 0.140 - np.abs(x[s] + 0.145)), 0.012, 0.006)
    s = t["pipe"]  # hoses and duct: thick round ribs
    along = np.where(y[s] > 0.33, (y[s] - 0.9 * z[s]) / 0.050, y[s] / 0.056)
    rib = 0.5 + 0.5 * np.cos(along * math.tau)
    m.darken(t, s, 15 - 24 * step(0.25, 0.75, rib))
    t.h[s] += 0.010 * rib
    s = t["filter"] & (np.abs(n[:, 2]) < 0.5)
    a = np.degrees(np.arctan2(y[s] - 0.270, x[s] - 0.330))
    nod.nod_black(t, s, 0.8 * step(0.18, 0.26, np.abs((a / 20) % 1 - 0.5)) * (z[s] < 0.615) * (z[s] > 0.570))
    s = t["outlet"] & (n[:, 1] < -0.6)  # the valve: four dark sectors
    r, a = np.hypot(x[s] - TANK_X, z[s] - OUTLET[0]), np.degrees(np.arctan2(z[s] - OUTLET[0], x[s] - TANK_X))
    nod.nod_black(t, s, step(0.092, 0.086, r) * step(0.026, 0.032, r) * step(30, 27, np.abs((a % 90) - 45)))
    s = t["bay"]  # chute behind the steps: dark, with stubs of cut veins in it
    nod.nod_black(t, s, 0.6 * step(0.35, 0.55, noise(p[s], (6, 9, 9), 3, 71)))

    # --- What it eats: scraps of veins, rusty orange and slimy, in the corners of the scoop and round the outlet.
    s = t["bay step"]
    q = np.stack([x[s] * 9, y[s] * 26, z[s] * 26], 1).astype(np.float32)
    w = step(0.61, 0.66, noise(q, 1.0, 4, 72)) * step(0.42, 0.58, noise(p[s], 3.5, 2, 73))
    t.col[s] = mix(t.col[s], mix(rgb(96, 46, 22), rgb(138, 82, 34), step(0.4, 0.7, noise(p[s], 40, 2, 74))), 0.85 * w)
    t.rough[s] = mix(t.rough[s], np.float32(0.40), w)
    t.h[s] += 0.006 * w
    s = t["outlet"]
    w = 0.7 * step(0.56, 0.64, noise(p[s], (20, 20, 8), 4, 75) + 0.10 * step(0.36, 0.20, z[s]))
    t.col[s] = mix(t.col[s], rgb(100, 56, 26), w)

    # --- Glass, lamps.
    s = t["glass"]
    c = mix(rgb(9, 11, 14), rgb(40, 48, 54), step(0.45, 0.535, z[s])) * (0.9 + 0.2 * noise(p[s], 20, 2, 51))[:, None]
    post = np.where(np.abs(n[s, 1]) > 0.5, line(x[s] + 0.145, 9, 0.026), line(y[s] - 0.275, 9, 0.022))
    t.col[s], t.rough[s], t.metal[s] = mix(c, rgb(34, 34, 36), post), 0.14 + 0.46 * post, 0
    s = t["lamp"]
    middle = np.where(x[s] < 0, -0.520, 0.555)
    tank.lens(t, s, np.maximum(np.abs(x[s] - middle), np.abs(z[s] - 0.462)), 0.036)
    s = t["tail"]
    core = step(0.0, 0.008, np.minimum(0.036 - np.abs(np.abs(x[s] - TANK_X) - 0.290), 0.018 - np.abs(z[s] - 0.388))) * (n[s, 1] < -0.5)
    t.col[s], t.glow[s], t.rough[s] = mix(np.broadcast_to(rgb(30, 14, 13), (len(core), 3)), rgb(150, 20, 13), core), rgb(170, 18, 10) * core[:, None], 0.3

    # --- The owner's colour.
    s = t["team"]  # bare spots at a few places instead of a dashed line along the edges
    spots = ((1, -0.780, 0.090), (1, 0.330, 0.120), (-1, -0.470, 0.130), (-1, 0.060, 0.050), (-1, 0.480, 0.060))
    near = np.max([step(0.0, 0.05, half + 0.08 * (noise(p[s], 10, 3, 61) - 0.5) - np.abs(y[s] - c)) * (x[s] * side > 0) for side, c, half in spots], axis=0)
    tank.enamel(t, s, 4, 1, chips=near.astype(np.float32))
    s = t["team"] & up & (y < -0.2) & (ax > 0.40)
    m.darken(t, s, 14 * step(0.009, 0.005, np.abs(y[s] + 0.620)))
    s = t["team"] & up & (y > -0.2) & (y < 0.5) & (ax > 0.46)
    m.darken(t, s, 14 * step(0.009, 0.005, np.abs(y[s] - 0.215)))
    s = t["tank"] & flank
    tank.sign(t, s, np.sign(x[s] - TANK_X) * (y[s] - sum(HOOPS) / 2), z[s] - 0.592, 0.225, worn=0.4, tone=215)

    # --- Wheels.
    s = t["tyre rim"]
    axles = np.array([(cy, r, w, cx) for cy, r, w, cx in AXLES.values()])
    near = axles[np.argmin(np.abs(y[s][:, None] - axles[None, :, 0]), axis=1)]
    v, w = y[s] - near[:, 0], z[s] - near[:, 1]
    a, r, out = np.degrees(np.arctan2(w, v)), np.hypot(v, w) / near[:, 1], ax[s] - near[:, 3]
    tyre = t["tyre"][s]
    t.ao[s] = np.maximum(t.ao[s], 0.7)
    rubber = mix(rgb(32, 31, 30), rgb(56, 51, 46), noise(p[s], 14, 4, 52))
    lug = line(a + 260 * np.abs(out), 22.5, 8) * step(0.86, 0.93, r)
    rubber = mix(rubber * (1 - 0.6 * lug)[:, None], rgb(92, 70, 46), 0.55 * step(0.46, 0.66, noise(p[s], 8, 4, 53)) * step(0.6, 0.95, r) * (1 - 0.5 * lug))
    tank.skin(t, t["rim"], "steel_dark", 0, 15, rust=0.15)
    hole = step(0.125, 0.095, np.hypot(r - 0.38, ((a + 30) % 60 - 30) * np.radians(1) * 0.38)) * (r < 0.52)
    rim = t.col[s] * (1 - 0.85 * hole)[:, None]
    t.col[s] = np.where(tyre[:, None], rubber, rim)
    t.rough[s], t.metal[s] = np.where(tyre, 0.92, t.rough[s]), 0
    t.h[s] -= np.where(tyre, 0.006 * lug, 0.004 * hole)

    # Mud from below, earth on the scoop's lip.
    s = t["cab team steel dark engine tank scoop step outlet rim"]
    w = 0.45 * step(0.34, 0.06, z[s] + 0.18 * (noise(p[s], 9, 4, 42) - 0.5)) * step(0.36, 0.58, noise(p[s], 6, 3, 43) + 0.05) * (1 - 0.5 * t.team[s])
    t.col[s] = mix(t.col[s], rgb(86, 68, 46), w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)
