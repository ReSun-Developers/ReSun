"""Nod Hunter-Seeker droid, 1.25 m high. Front is +Y.

The original used one droid for both sides, so this one is a close cousin of gdi_hunter_seeker.py: flat curved head, cameras on a stalk,
telescopic neck, small pointed body with thrusters. As on the picture in the game it flies on two fans in the owner's colour, on arms at
the sides. Nod's shapes: a sharp, hooded head with one red eye, and a body made of four folded claws that open a little like fingers."""
import math

from gdi_hunter_seeker import CAMERA, cameras, fan, floating, glass, leaning, lens, neck, plate, shell, spare, spin, thruster
from kit import prune

NAME = "nod_hunter_seeker"
FOLDER, ART = "vehicles/nod", "vehicles/nod_hunter_seeker_art.tres"
SIZE = 576
AO_IN_COLOUR = 0.0
SHARP = 38
PARTS = ["hull", "limb", "beak", "claw", "team", "ring", "steel", "dark", "gun", "eye", "lens", "jet", "blade"]
CLAWS = {f"claw{k}": 45 + 90 * k for k in range(4)}
HINGE = (0.132, 0.508)  # distance from the middle and height
FANS = {"rotor_l": -1, "rotor_r": 1}
ARM = (0.315, -0.092, 0.990)
TILT = (6, 24)  # each fan leans back and outwards

# Outer line of a folded claw, from its hinge down to the tip: distance from the middle, height, half width, thickness.
CLAW = [(0.152, 0.562, 0.092, 0.030), (0.176, 0.505, 0.110, 0.040), (0.166, 0.405, 0.094, 0.042), (0.128, 0.285, 0.064, 0.040), (0.078, 0.165, 0.032, 0.032), (0.026, 0.085, 0.010, 0.014)]


def claw(b):
    """One claw on +Y: a keeled plate that follows the body and hooks in under it."""
    rings = []
    for i, (y, z, w, d) in enumerate(CLAW):
        (y0, z0), (y1, z1) = CLAW[max(i - 1, 0)][:2], CLAW[min(i + 1, len(CLAW) - 1)][:2]
        k = math.hypot(y1 - y0, z1 - z0)
        u, v = -(z1 - z0) / k, (y1 - y0) / k  # points out of the body
        back = w * w * 0.9 / max(y, 0.05)     # the plate bends round the body
        rings.append([(-w, y - back - u * d, z - v * d), (w, y - back - u * d, z - v * d), (w, y - back, z), (0, y + 0.012 * u, z + 0.012 * v), (-w, y - back, z)][::-1])
    b.loft(rings, "claw")


def shape(b, variant):
    b.bone = "base"
    b.lathe((0, 0, 0), [(0, 0.205, "gun"), (0.064, 0.285, "dark"), (0.092, 0.350, "dark"), (0.122, 0.457, "dark"), (0.130, 0.552, "limb"), (0.166, 0.562, "limb"), (0.166, 0.590, "limb"),
                        (0.142, 0.590, "gun"), (0.130, 0.508, "gun"), (0.060, 0.506, "gun")], 16)
    for a in (0, 90, 180, 270):
        with b.at(rot=(0, 0, a)):
            thruster(b, 0.112, 0.360, 0.052, "dark")
    for name, a in CLAWS.items():
        b.bone = name
        with b.at(rot=(0, 0, a)):
            claw(b)
    b.bone = "base"
    neck(b)
    # Head: long and flat, with a hood over one deep eye and a hooked beak under it.
    b.bone = "head"
    b.loft([shell(-0.205, 0.864, 0.894, 0.040), shell(-0.130, 0.850, 0.920, 0.090), shell(-0.020, 0.836, 0.946, 0.138), shell(0.120, 0.810, 0.964, 0.162), shell(0.250, 0.786, 0.964, 0.156),
            shell(0.360, 0.776, 0.940, 0.128), shell(0.430, 0.780, 0.910, 0.098)], "hull")
    b.loft([shell(0.170, 0.768, 0.812, 0.128), shell(0.340, 0.750, 0.798, 0.112), shell(0.460, 0.732, 0.784, 0.070), shell(0.560, 0.690, 0.724, 0.018)], "beak")
    b.loft([shell(0.240, 0.938, 0.984, 0.120), shell(0.380, 0.918, 0.968, 0.108), shell(0.490, 0.894, 0.924, 0.062)], "limb")
    plate(b, -0.020, 0.230, 0.990, 0.098, "team")
    lens(b, (0, 0.432, 0.846), (4, 0, 0), 0.060, deep=0.05)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            b.prism([(0.060, -0.130, 0.856), (0.130, 0.050, 0.854), (0.130, 0.050, 0.912), (0.060, -0.120, 0.900)],
                    [(0.205, -0.115, 0.982), (0.210, -0.035, 0.982), (0.210, -0.035, 1.026), (0.205, -0.115, 1.026)], "limb")
    for name, s in FANS.items():
        fan(b, (ARM[0] * s, ARM[1], ARM[2]), (TILT[0], TILT[1] * s, 0), 0.78, "team", name, "ring")
    cameras(b)
    prune(b, keep=(*FANS, *CLAWS, "jet"), spare=spare, turns=24, ups=(3, 14, 32, 60))
    b.bm.normal_update()


JOINTS = {"base": (None, (0, 0, 0.45)), "head": ("base", (0, 0, 0.62)), "camera": ("head", (0, CAMERA[1] - 0.05, CAMERA[2])), **{n: ("head", (ARM[0] * s, ARM[1], ARM[2])) for n, s in FANS.items()},
          **{n: ("base", (-HINGE[0] * math.sin(math.radians(a)), HINGE[0] * math.cos(math.radians(a)), HINGE[1])) for n, a in CLAWS.items()}}


def grip(pose, degrees, turns):
    """Opens the claws, each around its own hinge, and turns the fans against each other."""
    for n, a in CLAWS.items():
        r = math.radians(a)
        pose[n] = ((0, 0, 0), (degrees * math.cos(r), degrees * math.sin(r), 0))
    for n, s in FANS.items():
        pose[n] = spin(s * turns, TILT[0], TILT[1] * s)
    return pose


# The fans turn 24 and 32 degrees from one frame of the clip to the next, see gdi_hunter_seeker.py.
CLIPS = {"idle": (4.0, lambda t: grip(floating(t), 6 - 6 * math.cos(2 * math.tau * t), 8 * t)), "move": (1.5, lambda t: grip(leaning(t), 2 + 2 * math.sin(math.tau * t), 4 * t))}


def paint(t, variant):
    import materials as m
    import numpy as np
    from nod_tick_tank import enamel, sign, skin
    from paint_lib import rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    r = np.hypot(x, y)

    def joint(sel, d, width=0.012, by=20):
        """Seam between two plates."""
        w = step(width, 0.4 * width, np.abs(d))
        m.darken(t, sel, by * w)
        t.h[sel] -= 0.003 * w

    skin(t, t["hull"], "machinery", 6, 1, wear=0.7, rain=0.6, black=True)
    skin(t, t["limb"], "nod_main", 6, 2, wear=0.8, rain=0.5)
    skin(t, t["beak"], "steel_dark", -8, 3, wear=0.8, rain=0.4)
    skin(t, t["claw"], "nod_main", 2, 4, wear=0.35, rain=0.9)
    skin(t, t["steel"], "steel_dark", 0, 5, wear=0.6)
    skin(t, t["dark gun"], "machinery", -6, 6, wear=0.5, black=True)
    skin(t, t["blade"], "steel_dark", -14, 7, wear=0.0, rain=0.0)
    s = t["hull"] & (y > -0.18)
    joint(s, y[s] - 0.288 - 0.3 * (z[s] - 0.86))
    # Claws: a band across the shoulder in the owner's colour, darker towards the point.
    s = t["claw"]
    m.darken(t, s, 10 * step(0.32, 0.14, z[s]))
    s = t["gun steel"] & (r < 0.10) & (z > 0.50) & (z < 0.80)
    m.darken(t, s, 14 * step(0.012, 0.006, np.abs(((z[s] - 0.50) / 0.055) % 1 - 0.5) * 0.055))
    m.finish(t, t["hull limb beak claw steel dark gun"], 0.35)
    t.metal[t["limb beak claw steel"]] = 0.3
    enamel(t, t["team ring"], 4, 2, chips=0.7)
    s = t["claw"] & (z > 0.400) & (z < 0.492) & (r > 0.115)
    enamel(t, s, 2, 3, chips=0.15)
    s = t["claw"] & (r > 0.115)
    joint(s, np.minimum(np.abs(z[s] - 0.397), np.abs(z[s] - 0.495)), 0.010, 10)
    # The sign on both cheeks.
    s = t["hull"] & (np.abs(n[:, 0]) > 0.45) & (y > -0.05) & (y < 0.28)
    sign(t, s, np.sign(x[s]) * (y[s] - 0.194), z[s] - 0.884, 0.142, worn=0.2)
    glass(t, "eye", (120, 14, 8), (255, 92, 60), (232, 34, 16))
    glass(t, "lens", (60, 8, 6), (170, 40, 28), (120, 16, 8))
    s = t["jet"]
    t.col[s], t.rough[s], t.glow[s], t.metal[s] = rgb(255, 140, 70), 0.4, rgb(235, 82, 28), 0
    t.ao[t["blade"]] = t.ao[t["blade"]].clip(0.8, 1)
    t.rough[t["blade"]], t.metal[t["blade"]] = 0.62, 0.2
