"""Nod Artillery on the move, 2.8 m long with the gun. Front is +Y.

Size, layout and team areas after the original voxel model (ART2, 0.059 m per voxel), details after its sidebar icon:
two long flat track pods, each split in the middle, an open deck between them, a howitzer lying flat on top with a big
pale muzzle brake beyond the front, a spade arm sticking up at the back. nod_deployed_artillery.py uses the parts of this
file: hull(), stabilisers(), mount(), gun() and their paint."""
import math

from gdi_mcv import ring
from nod_tick_tank import darken, sign

NAME = "nod_artillery"
FOLDER, ART = "vehicles/nod", "vehicles/nod_artillery_art.tres"
SIZE = 1024
PARTS = ["hull", "skirt", "team", "steel", "dark", "track", "ridge", "lamp", "tail",
         "sled", "breech", "barrel", "muzzle", "gdark", "gteam", "mteam", "mdark", "msteel", "leg", "pad", "torn"]

TRUNNION = (0.0, -0.42, 0.600)  # the gun turns up and down here
BORE = 0.165  # height of the barrel over the trunnion
X0, X1 = 0.264, 0.585  # tracks of the right pod; the side plate lies outside
HIP = (0.600, 0.0, 0.400)  # stabiliser leg
SLEEVE, SLIDE = 0.315, 0.262  # length of its outer half, how far the inner one comes out
JACKS = (-0.64, 0.70)


def plate(b, pts, x0, x1, inset, part):
    """Plate facing +X from an outline of (y, z), its outer face smaller by inset."""
    cy, cz = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
    b.prism([(x0, y, z) for y, z in pts], [(x1, y - math.copysign(inset, y - cy), z - math.copysign(inset, z - cz)) for y, z in pts], part)


def pod(b, torn=False):
    """Right pod: two track units, a common upper part, lids in the owner's colour. torn: most of the front side plate is gone."""
    for end in (1, -1):
        line = [(0.125, 0.0), (0.970, 0.0), (1.055, 0.055), (1.080, 0.150), (1.060, 0.245), (0.990, 0.310), (0.080, 0.310), (0.092, 0.050)]
        side = [(0.128, 0.050), (0.975, 0.050), (1.022, 0.085), (1.030, 0.300), (0.990, 0.352), (0.108, 0.352), (0.094, 0.300), (0.100, 0.085)]
        if end < 0:
            line, side = ([(-y, z) for y, z in o[::-1]] for o in (line, side))
        b.slab(line, "x", X0, X1, "track")
        if torn and end > 0:
            side = [(0.128, 0.050), (0.395, 0.050), (0.362, 0.112), (0.455, 0.150), (0.402, 0.205), (0.500, 0.262), (0.470, 0.352), (0.108, 0.352), (0.094, 0.300), (0.100, 0.085)]
        plate(b, side, X1, 0.622, 0.014, "skirt")
        # Guard over the end of the track, with a ledge.
        with b.at(rot=(0, 0, 0 if end > 0 else 180), loc=(0 if end > 0 else 2 * 0.4245, 0, 0)):
            b.loft([[(0.340, 1.030, 0.040), (0.509, 1.030, 0.040), (0.509, 1.072, 0.040), (0.340, 1.072, 0.040)],
                    [(0.340, 1.030, 0.150), (0.509, 1.030, 0.150), (0.509, 1.094, 0.150), (0.340, 1.094, 0.150)],
                    [(0.340, 1.030, 0.290), (0.509, 1.030, 0.290), (0.509, 1.070, 0.290), (0.340, 1.070, 0.290)]], "skirt")
            b.box((0.4245, 1.090, 0.215), (0.225, 0.045, 0.050), "steel", floor=True, taper=0.006)
    # Upper part; it is narrower over the gap, where the stabiliser hangs.
    for y0, y1, x in ((0.090, 0.930, 0.612), (-1.030, -0.090, 0.612), (-0.095, 0.095, 0.545)):
        b.loft([[(X0, y0, 0.300), (x, y0, 0.300), (x, y1, 0.300), (X0, y1, 0.300)], [(X0, y0, 0.350), (x, y0, 0.350), (x, y1, 0.350), (X0, y1, 0.350)],
                [(X0, y0, 0.372), (x - 0.03, y0, 0.372), (x - 0.03, y1, 0.372), (X0, y1, 0.372)]], "dark")
    # Long rounded ridge between the lids.
    ridge = [(0.300, 0.365), (0.545, 0.365), (0.535, 0.398), (0.485, 0.428), (0.365, 0.428), (0.310, 0.398)]
    b.loft([ring(-0.46, ridge), ring(0.60, ridge)], "ridge", floor=False, cap=False)
    # Front lid falls towards the front; in it the dark box with the headlights. Bar behind it.
    b.loft([ring(0.735, [(0.262, 0.340), (0.632, 0.340), (0.632, 0.395), (0.614, 0.412), (0.279, 0.412), (0.262, 0.395)]),
            ring(0.955, [(0.262, 0.322), (0.632, 0.322), (0.632, 0.372), (0.614, 0.390), (0.279, 0.390), (0.262, 0.372)]),
            ring(1.050, [(0.262, 0.288), (0.632, 0.288), (0.632, 0.320), (0.614, 0.336), (0.279, 0.336), (0.262, 0.320)])], "team")
    b.loft([ring(0.790, [(0.325, 0.380), (0.559, 0.380), (0.559, 0.455), (0.545, 0.470), (0.339, 0.470), (0.325, 0.455)]),
            ring(0.968, [(0.325, 0.360), (0.559, 0.360), (0.559, 0.452), (0.545, 0.467), (0.339, 0.467), (0.325, 0.452)])], "dark")
    for x in (0.386, 0.498):
        b.beam((x, 0.960, 0.4225), (x, 0.977, 0.4225), 0.084, 0.050, "lamp")
    bar = [(0.258, 0.355), (0.626, 0.355), (0.626, 0.452), (0.606, 0.474), (0.278, 0.474), (0.258, 0.452)]
    b.loft([ring(0.562, bar), ring(0.680, bar)], "team")
    # Large cover over the rear quarter, with a flap down the side.
    b.loft([ring(-0.978, [(0.262, 0.360), (0.628, 0.360), (0.628, 0.432), (0.605, 0.455), (0.285, 0.455), (0.262, 0.432)]),
            ring(-0.945, [(0.258, 0.360), (0.632, 0.360), (0.632, 0.450), (0.605, 0.480), (0.285, 0.480), (0.258, 0.450)]),
            ring(-0.470, [(0.258, 0.360), (0.632, 0.360), (0.632, 0.450), (0.605, 0.480), (0.285, 0.480), (0.258, 0.450)]),
            ring(-0.438, [(0.262, 0.360), (0.628, 0.360), (0.628, 0.432), (0.605, 0.455), (0.285, 0.455), (0.262, 0.432)])], "team")
    plate(b, [(-0.880, 0.300), (-0.700, 0.300), (-0.680, 0.320), (-0.680, 0.415), (-0.900, 0.415), (-0.900, 0.320)], 0.605, 0.646, 0.008, "team")
    b.box((0.4245, -1.028, 0.342), (0.170, 0.030, 0.044), "tail", floor=True)
    # Clevis of the stabiliser.
    for y in (-0.062, 0.062):
        b.slab([(y - 0.018, 0.340), (y + 0.018, 0.340), (y + 0.018, 0.445), (y - 0.018, 0.445)], "x", 0.520, 0.628, "steel")


def hull(b, torn=False):
    """The two pods and the open deck between them."""
    b.loft([ring(-0.975, [(-0.272, 0.13), (0.272, 0.13), (0.272, 0.330), (-0.272, 0.330)]), ring(-0.930, [(-0.272, 0.09), (0.272, 0.09), (0.272, 0.352), (-0.272, 0.352)]),
            ring(0.700, [(-0.272, 0.09), (0.272, 0.09), (0.272, 0.352), (-0.272, 0.352)]), ring(0.745, [(-0.272, 0.14), (0.272, 0.14), (0.272, 0.330), (-0.272, 0.330)])], "hull")
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            pod(b, torn and s > 0)
            # Planks beside the channel and the frame of the grille in the bow.
            b.prism([(0.128, -0.945, 0.350), (0.262, -0.945, 0.350), (0.262, 0.722, 0.350), (0.128, 0.722, 0.350)],
                    [(0.142, -0.935, 0.388), (0.262, -0.935, 0.388), (0.262, 0.708, 0.388), (0.142, 0.708, 0.388)], "hull")
            b.box((0.200, 0.748, 0.235), (0.105, 0.030, 0.150), "skirt", floor=True, taper=0.004)
            b.tube([(0.205, -0.950, 0.225), (0.205, -1.030, 0.235)], 0.040, 8, "steel", cap=True)
    b.box((0, 0.747, 0.225), (0.190, 0.012, 0.150), "dark", floor=True)
    b.box((0, -0.978, 0.245), (0.240, 0.020, 0.130), "dark", floor=True)
    # Ring under the mount.
    b.lathe((0, TRUNNION[1], 0), [(0.250, 0.350, "steel"), (0.250, 0.384, "steel"), (0.228, 0.402, "dark"), (0, 0.402, "dark")], 18)


def sleeve(b):
    """Outer half of a stabiliser leg, from the hip along +X."""
    b.loft([[(x, -w, -h), (x, w, -h), (x, w, h), (x, -w, h)] for x, w, h in ((-0.045, 0.028, 0.030), (0.0, 0.040, 0.044), (SLEEVE, 0.036, 0.034))], "leg")
    b.box((SLEEVE - 0.03, 0, 0), (0.030, 0.088, 0.084), "steel", floor=True)


def slider(b):
    """Inner half with its toe, pushed in."""
    b.loft([[(x, -0.024, -0.022), (x, 0.024, -0.022), (x, 0.024, 0.022), (x, -0.024, 0.022)] for x in (0.02, 0.350)], "leg")


def pad(b):
    """Foot, around the toe; it always stays level."""
    b.box((0, 0, 0.012), (0.060, 0.064, 0.050), "steel", floor=True)
    b.prism([(-0.075, -0.082, -0.050), (0.075, -0.082, -0.050), (0.075, 0.082, -0.050), (-0.075, 0.082, -0.050)],
            [(-0.045, -0.072, -0.012), (0.045, -0.072, -0.012), (0.045, 0.072, -0.012), (-0.045, 0.072, -0.012)], "pad", floor=True)


def leg_at(angle, out):
    """Where the toe is with the leg `angle` degrees below level and pushed out by `out` (0 to 1): (x, z)."""
    a, r = math.radians(angle), 0.350 + SLIDE * out
    return HIP[0] + r * math.cos(a), HIP[2] - r * math.sin(a)


STOWED = (90.0, 0.0)


def stabilisers(b, angle, out, bones=False, broken=()):
    for s, side in ((1, "r"), (-1, "l")):
        x, z = leg_at(angle, out)
        with b.at(mirror=s < 0):
            if bones:
                b.bone = f"leg_{side}"
            with b.at(loc=HIP, rot=(0, angle, 0)):
                sleeve(b)
            if side in broken:
                continue
            if bones:
                b.bone = f"slide_{side}"
            a = math.radians(angle)
            with b.at(loc=(HIP[0] + SLIDE * out * math.cos(a), 0, HIP[2] - SLIDE * out * math.sin(a)), rot=(0, angle, 0)):
                slider(b)
            if bones:
                b.bone = f"pad_{side}"
            with b.at(loc=(x, 0, z)):
                pad(b)


def mount(b, lift=0.0, bones=None):
    """What carries the gun: cheeks on a turntable. bones: names for the turntable and for what goes up."""
    _, y, z = TRUNNION
    if bones:
        b.bone = bones[0]
    b.lathe((0, y, 0), [(0.212, 0.400, "msteel"), (0.212, 0.424, "msteel"), (0.196, 0.436, "mdark"), (0, 0.436, "mdark")], 14)
    if bones:
        b.bone = bones[1]
    z += lift
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            cheek = [(y - 0.105, z - 0.135), (y + 0.120, z - 0.135), (y + 0.095, z + 0.020), (y + 0.055, z + 0.058), (y - 0.040, z + 0.058), (y - 0.082, z + 0.020)]
            plate(b, cheek, 0.150, 0.203, 0.010, "mteam")
            b.slab([(y - 0.150, z - 0.170), (y + 0.165, z - 0.170), (y + 0.165, z - 0.080), (y - 0.150, z - 0.080)], "x", 0.118, 0.186, "msteel")
            b.tube([(0.10, y + 0.008, z - 0.010), (0.218, y + 0.008, z - 0.010)], 0.036, 8, "msteel", cap=True)
            if lift:
                for v in (y - 0.105, y + 0.120):
                    b.tube([(0.152, v, 0.40), (0.152, v, z - 0.160)], 0.026, 6, "msteel")
    # Mast; when the gun is down it goes on below the deck, where nobody sees it.
    foot = 0.40 if lift else 0.43
    b.box((0, y + 0.008, (z - 0.12 + foot) / 2), (0.200, 0.170, z - 0.12 - foot), "mdark")


def gun(b):
    """Howitzer around its trunnion, barrel along +Y."""
    def sect(y, hw, z0, z1, c):
        return ring(y, [(-hw + c, z0), (hw - c, z0), (hw, z0 + c), (hw, z1 - c), (hw - c, z1), (-hw + c, z1), (-hw, z1 - c), (-hw, z0 + c)])

    # Pale sled that the gun slides on.
    b.loft([sect(-0.560, 0.100, -0.010, 0.115, 0.02), sect(-0.440, 0.118, -0.055, 0.115, 0.02), sect(0.250, 0.118, -0.060, 0.115, 0.02), sect(0.330, 0.100, -0.010, 0.115, 0.02)], "sled")
    # Recoil housing on top, lower at the back.
    b.loft([sect(-0.330, 0.140, 0.100, 0.250, 0.035), sect(-0.290, 0.150, 0.100, 0.287, 0.040), sect(0.245, 0.150, 0.100, 0.287, 0.040), sect(0.280, 0.140, 0.100, 0.262, 0.035)], "breech")
    b.loft([sect(-0.610, 0.116, 0.050, 0.205, 0.035), sect(-0.560, 0.132, 0.060, 0.232, 0.035), sect(-0.320, 0.132, 0.060, 0.232, 0.035)], "breech", cap=False)
    b.loft([sect(-0.740, 0.095, 0.020, 0.195, 0.03), sect(-0.600, 0.108, 0.020, 0.215, 0.03)], "gdark", cap=False)
    for x in (-0.075, 0.075):
        b.box((x, -0.02, 0.290), (0.080, 0.40, 0.022), "breech", taper=0.010)
    # Collar with the two recoil cylinders in front of it.
    b.loft([sect(0.262, 0.152, 0.005, 0.238, 0.035), sect(0.380, 0.152, 0.005, 0.238, 0.035), sect(0.398, 0.138, 0.020, 0.224, 0.035)], "sled")
    for x in (-0.112, 0.112):
        b.tube([(x, 0.38, 0.150), (x, 0.600, 0.150), (x, 0.625, 0.150)], [0.044, 0.044, 0.030], 7, "gdark", cap=True)
    b.tube([(0, v, BORE) for v in (0.38, 0.640, 0.655, 1.020, 1.035, 1.180)], [0.082, 0.082, 0.070, 0.066, 0.058, 0.058], 10, "barrel")
    b.box((0, 0.920, 0.092), (0.080, 0.120, 0.050), "gdark", floor=True)
    b.box((0, 1.050, 0.232), (0.040, 0.060, 0.040), "gdark", taper=0.006)
    # Muzzle brake: a square sleeve, then a taller head with an open slot on both sides.
    b.loft([sect(1.150, 0.075, 0.095, 0.232, 0.018), sect(1.170, 0.092, 0.080, 0.250, 0.022), sect(1.440, 0.092, 0.080, 0.250, 0.022), sect(1.470, 0.080, 0.085, 0.245, 0.018)], "muzzle")
    b.loft([sect(1.440, 0.052, 0.100, 0.240, 0.012), sect(1.672, 0.052, 0.100, 0.240, 0.012)], "gdark", floor=False, cap=False)
    for z0, z1 in ((0.066, 0.122), (0.224, 0.310)):
        back = 1.465 if z0 < 0.1 else 1.500
        b.slab([(back, z0 + 0.012), (back + 0.03, z0), (1.670, z0), (1.670, z1), (back + 0.03, z1), (back, z1 - 0.030 * (z0 > 0.1))], "x", -0.092, 0.092, "muzzle")
    b.loft([sect(1.670, 0.092, 0.066, 0.310, 0.012), sect(1.790, 0.092, 0.066, 0.310, 0.022), sect(1.810, 0.078, 0.080, 0.296, 0.022)], "muzzle")
    # Shovel at the back, bent like a claw.
    shovel = [(-0.612, -0.122), (-0.612, 0.040), (-0.680, 0.070), (-0.722, 0.120), (-0.728, 0.232), (-0.775, 0.232), (-0.840, 0.165), (-0.852, 0.040), (-0.800, -0.060), (-0.715, -0.122)]
    b.slab(shovel, "x", -0.142, 0.142, "gteam")
    # Spade arm, on the right, up and backwards.
    b.box((0.140, -0.545, 0.145), (0.080, 0.135, 0.120), "gdark", floor=True, taper=0.012)
    b.beam((0.147, -0.530, 0.140), (0.147, -0.780, 0.420), 0.092, 0.094, "gdark")
    b.beam((0.147, -0.765, 0.404), (0.147, -0.945, 0.605), 0.074, 0.076, "gdark")
    b.slab([(-0.900, 0.560), (-0.925, 0.500), (-0.985, 0.590), (-1.000, 0.655), (-0.940, 0.640)][::-1], "x", 0.098, 0.196, "gdark")


def shape(b, variant):
    b.bone = "hull"
    hull(b)
    stabilisers(b, *STOWED)
    mount(b)
    b.bone = "gun"
    with b.at(loc=TRUNNION):
        gun(b)


JOINTS = {"hull": (None, (0, 0, 0.2)), "gun": ("hull", TRUNNION)}


def idle(t):
    return {"hull": ((0, 0, 0.0012 * math.sin(math.tau * 9 * t)), (0, 0.06 * math.sin(math.tau * 7 * t), 0))}


def move(t):
    a = math.tau * t
    return {"hull": ((0, 0, 0.004 * math.sin(3 * a)), (0.45 * math.sin(2 * a), 0.25 * math.sin(3 * a + 1), 0)), "gun": ((0, 0, 0), (0.35 * math.sin(2 * a - 0.8), 0, 0))}


def fire(t):
    kick = (1 - t) ** 2 * min(1, t * 8)
    return {"hull": ((0, -0.015 * kick, 0), (1.0 * kick, 0, 0)), "gun": ((0, -0.10 * kick, 0), (0, 0, 0))}


CLIPS = {"idle": (2.0, idle), "move": (0.9, move), "fire": (0.5, fire)}


def paint_parts(t, on):
    """Base coat of every part."""
    from paint_lib import armour, metal, rgb, team_paint

    armour(t, t["hull"] & on, rgb(84, 84, 89), 0.9, 0.5)
    armour(t, t["skirt"] & on, rgb(116, 116, 122), 0.9, 0.6)
    armour(t, t["ridge"] & on, rgb(126, 126, 132), 0.9, 0.4)
    armour(t, t["sled"] & on, rgb(132, 132, 138), 0.9, 0.4)
    armour(t, t["breech"] & on, rgb(66, 66, 71), 0.9, 0.4)
    armour(t, t["muzzle"] & on, rgb(196, 196, 198), 0.7, 0.4)
    metal(t, t["barrel"] & on, rgb(88, 88, 94), 0.9, 0.42, 0.7)
    metal(t, t["dark gdark mdark"] & on, rgb(42, 42, 46), 0.8, 0.6, 0.4)
    metal(t, t["steel msteel"] & on, rgb(138, 138, 145), 0.9, 0.42, 0.7)
    metal(t, t["leg"] & on, rgb(182, 182, 186), 0.8, 0.45, 0.5)
    metal(t, t["pad"] & on, rgb(70, 70, 75), 1.2, 0.55, 0.5)
    team_paint(t, t["team gteam mteam"] & on, 0.84, 0.69)
    for name, colour, glow in (("lamp", (255, 250, 232), (255, 244, 210)), ("tail", (190, 24, 16), (220, 26, 14))):
        s = t[name] & on
        t.col[s], t.glow[s], t.rough[s] = rgb(*colour), rgb(*glow), 0.22


def paint_hull(t, on):
    """Details of hull() and stabilisers()."""
    import numpy as np
    from gdi_mcv import outline
    from paint_lib import line, metal, mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, ay = np.abs(x), np.abs(y)
    # Side plates: one outline on each half, bolts inside it.
    s = t["skirt"] & on & (np.abs(n[:, 0]) > 0.8) & (ax > 0.60)
    darken(t, s, outline(ay[s], z[s], 0.565, 0.200, 0.405, 0.112, 0.03, 0.009), 0.65)
    bolts = step(0.011, 0.007, np.hypot((ay[s] - 0.565 + 0.09) % 0.18 - 0.09, np.abs(z[s] - 0.200) - 0.088)) * (np.abs(ay[s] - 0.565) < 0.38)
    t.col[s] = mix(t.col[s], rgb(136, 136, 142), 0.6 * bolts)
    t.h[s] += 0.003 * bolts
    # Tracks: bars across every link.
    s = t["track"] & on
    metal(t, s, rgb(64, 62, 61), 1.0, 0.75, 0.5)
    along = np.where(np.abs(n[s, 1]) > 0.6, z[s], y[s])
    bars = line(along, 0.050, 0.024)
    t.col[s] *= (0.60 + 0.75 * bars)[:, None]
    t.h[s] += 0.005 * bars
    # Ridge: ribs across near its ends, seams where the plates meet.
    s = t["ridge"] & on
    mid = np.abs(y[s] - 0.06)
    darken(t, s, np.maximum.reduce([line(y[s], 0.045, 0.016) * (mid > 0.32) * (mid < 0.44), line(mid - 0.12, 9, 0.010)]), 0.7, 0.005)
    # Covers in the owner's colour: a line that follows the edge, vents near the hull.
    s = t["team"] & on & (n[:, 2] > 0.8) & (y < -0.40)
    darken(t, s, outline(ax[s], y[s], 0.445, -0.708, 0.130, 0.205, 0.025, 0.008), 0.55)
    darken(t, s, line(y[s] + 0.845, 0.034, 0.015) * (np.abs(y[s] + 0.845) < 0.045) * step(0.085, 0.078, np.abs(ax[s] - 0.445)), 0.75, 0.005)
    s = t["team"] & on & (n[:, 2] > 0.8) & (y > 0.50) & (y < 0.72)
    darken(t, s, step(0.010, 0.006, np.hypot(np.abs(ax[s] - 0.442) - 0.135, y[s] - 0.621)), 0.7)
    # Deck: plates of the planks, floor of the channel, grilles at both ends.
    s = t["hull"] & on & (n[:, 2] > 0.8) & (z > 0.37)
    darken(t, s, np.maximum.reduce([line(y[s] - c, 9, 0.010) for c in (-0.12, 0.33)]), 0.65)
    s = t["hull"] & on & (n[:, 2] > 0.8) & (z < 0.37) & (ax < 0.13)
    t.col[s] *= 0.62
    darken(t, s, line(y[s], 0.060, 0.016) * step(0.100, 0.092, ax[s]), 0.6, 0.004)
    s = t["dark"] & on & (np.abs(n[:, 1]) > 0.8) & (ax < 0.13)
    t.col[s] *= 1.6
    darken(t, s, line(z[s], 0.030, 0.014), 0.85, 0.006)
    s = t["steel"] & on & (y < -1.02) & (ax < 0.25)
    darken(t, s, step(0.030, 0.025, np.hypot(ax[s] - 0.205, z[s] - 0.235)), 0.9)
    # Headlight boxes and guards.
    s = t["dark"] & on & (n[:, 2] > 0.8) & (y > 0.79) & (ax > 0.33)
    t.col[s] *= 0.8
    # Dust low down.
    s = t["hull skirt team steel ridge leg pad"] & on & (z < 0.6)
    dust = step(0.30, 0.04, z[s] + 0.14 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(112, 96, 74), 0.36 * dust * (1 - 0.6 * t.team[s]))
    # The sign on the rear half of each side plate, clear of the jack that comes down there when it digs in.
    s = t["skirt"] & on & (np.abs(n[:, 0]) > 0.8) & (ax > 0.60)
    sign(t, s, np.sign(x[s]) * (y[s] + 0.450), z[s] - 0.200, 0.235)


def paint_gun(t, on, at, pitch=0.0):
    """Details of mount() and gun(); the trunnion is at `at` and the barrel is raised by pitch degrees."""
    import numpy as np
    from gdi_mcv import outline
    from paint_lib import line, step

    c, sn = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    q, m = t.p - np.array(at, np.float32), t.n
    x, y, z = q[:, 0], q[:, 1] * c + q[:, 2] * sn, q[:, 2] * c - q[:, 1] * sn
    ny, nz = m[:, 1] * c + m[:, 2] * sn, m[:, 2] * c - m[:, 1] * sn
    ax = np.abs(x)
    # Housing: louvres on the flanks and one long lid on top.
    s = t["breech"] & on & (np.abs(m[:, 0]) > 0.8) & (y > -0.30)
    darken(t, s, line(y[s], 0.048, 0.018) * step(0.045, 0.039, np.abs(z[s] - 0.180)) * step(0.170, 0.162, np.abs(y[s] + 0.02)), 0.8, 0.006)
    s = t["breech"] & on & (nz > 0.8) & (y < -0.32)
    darken(t, s, outline(x[s], y[s], 0, -0.445, 0.085, 0.075, 0.02, 0.008), 0.6)
    # Sled: slot that the gun slides in.
    s = t["sled"] & on & (np.abs(m[:, 0]) > 0.8) & (y < 0.24)
    darken(t, s, step(0.014, 0.009, np.abs(z[s] - 0.030)) * step(0.36, 0.352, np.abs(y[s] + 0.13)), 0.8, 0.006)
    s = t["sled"] & on & (y > 0.25)
    darken(t, s, line(y[s] - 0.322, 9, 0.012), 0.7)
    # Barrel: rings; bore.
    s = t["barrel"] & on
    darken(t, s, np.maximum.reduce([line(y[s] - v, 9, 0.010) for v in (0.647, 0.84, 1.028)]), 0.6)
    s = t["muzzle"] & on & (ny > 0.8) & (y > 1.75)
    darken(t, s, step(0.047, 0.042, np.hypot(x[s], (z[s] - 0.180) * 0.8)), 0.93, 0.010)
    s = t["muzzle"] & on & (np.abs(m[:, 0]) > 0.8) & (y < 1.46)
    darken(t, s, line(y[s] - 1.405, 9, 0.010), 0.6)
    # Shovel: three ribs down its back.
    s = t["gteam"] & on & (np.abs(m[:, 0]) < 0.5) & (y < -0.70)
    darken(t, s, line(x[s], 0.070, 0.010), 0.55, 0.004)
    s = t["mteam"] & on & (np.abs(m[:, 0]) > 0.8)
    darken(t, s, step(0.008, 0.004, np.abs(np.hypot(q[s, 1] - 0.008, q[s, 2] + 0.01) - 0.052)), 0.6)


def paint(t, variant):
    import numpy as np

    every = np.ones(len(t.p), bool)
    paint_parts(t, every)
    paint_hull(t, every)
    paint_gun(t, every, TRUNNION)
