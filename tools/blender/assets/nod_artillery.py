"""Nod Artillery on the move, 2.8 m long with the gun. Front is +Y.

Size, layout and team areas after the original voxel model (ART2, 0.059 m per voxel), details after its sidebar icon:
two long flat track pods, each with two running units under thick side armour, an open deck between them, a howitzer lying flat on top
with a big pale muzzle brake beyond the front, a spade arm sticking up at the back. nod_deployed_artillery.py uses the parts of this
file: hull(), stabilisers(), mount(), gun() and their paint. The paint of Nod's vehicles (skin, enamel, belt, lens ...) is in
nod_tick_tank.py until it moves into materials_nod.py."""
import math

from kit import prune, ring, solid

NAME = "nod_artillery"
FOLDER, ART = "vehicles/nod", "vehicles/nod_artillery_art.tres"
SIZE = 1024
AO_IN_COLOUR = 0.0
BEVEL = 0.007
SHARP = 31
PARTS = ["hull", "skirt", "team", "steel", "dark", "track", "ridge", "lamp", "tail", "nose", "box",
         "sled", "breech", "barrel", "muzzle", "gdark", "gteam", "mteam", "mdark", "msteel", "leg", "pad", "torn"]

TRUNNION = (0.0, -0.42, 0.600)  # the gun turns up and down here
BORE = 0.165  # height of the barrel over the trunnion
MUZZLE = 1.900  # its end in front of the trunnion
X0, X1 = 0.270, 0.598  # tracks of the right pod; the side armour overlaps their outer edge
# Track of the front unit seen from the side, (y, z); the rear one is its mirror image.
RUN = [(0.205, 0.0), (0.900, 0.0), (0.985, 0.040), (1.055, 0.130), (1.062, 0.235), (1.000, 0.315), (0.110, 0.315), (0.095, 0.180), (0.130, 0.050)]
HIP = (0.600, 0.0, 0.400)  # stabiliser leg
SLEEVE, SLIDE = 0.315, 0.262  # length of its outer half, how far the inner one comes out
JACKS = (-0.64, 0.70)


def plate(b, pts, x0, x1, inset, part):
    """Plate facing +X from an outline of (y, z), its outer face smaller by inset."""
    cy, cz = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
    b.prism([(x0, y, z) for y, z in pts], [(x1, y - math.copysign(inset, y - cy), z - math.copysign(inset, z - cz)) for y, z in pts], part)


def across(b, part, rows):
    """Loft towards +X from outlines of (y, z)."""
    b.loft([[(x, y, z) for y, z in outline] for x, outline in rows], part)


def pod(b, torn=False):
    """Right pod: two running units under thick armour, a common upper part, lids in the owner's colour. torn: the front armour is broken off."""
    for end in (1, -1):
        def way(outline):
            return [(end * y, z) for y, z in outline]

        with solid(b):
            across(b, "track", [(X0, way(RUN)), (X1, way(RUN))])
            # Armour, 12 cm thick, its rim cut at an angle; the lower run of the track shows below it.
            side = [(0.170, 0.088), (0.900, 0.088), (1.018, 0.205), (1.018, 0.318), (0.985, 0.362), (0.112, 0.362), (0.092, 0.340), (0.092, 0.165)]
            face = [(0.182, 0.112), (0.890, 0.112), (0.994, 0.214), (0.994, 0.308), (0.970, 0.338), (0.124, 0.338), (0.116, 0.330), (0.116, 0.176)]
            if torn and end > 0:
                side = [(0.170, 0.088), (0.375, 0.088), (0.345, 0.150), (0.440, 0.185), (0.395, 0.245), (0.505, 0.290), (0.480, 0.362), (0.112, 0.362), (0.092, 0.340), (0.092, 0.165)]
                face = [(0.182, 0.112), (0.350, 0.112), (0.322, 0.158), (0.415, 0.196), (0.372, 0.250), (0.478, 0.296), (0.462, 0.338), (0.124, 0.338), (0.116, 0.330), (0.116, 0.176)]
            across(b, "skirt", [(0.505, way(side)), (0.612, way(side)), (0.636, way(face))])
            # Final drive between the links, with a tow bar.
            nose = [(0.940, 0.085), (1.050, 0.085), (1.092, 0.150), (1.092, 0.255), (1.050, 0.315), (0.940, 0.315)]
            across(b, "nose", [(0.350, way(nose)), (0.505, way(nose))])
        b.box((0.4275, end * 1.095, 0.205), (0.210, 0.052, 0.062), "steel", floor=True, taper=0.008)
    # Upper part; it is narrower over the gap, where the stabiliser hangs.
    for y0, y1, x in ((0.090, 0.950, 0.606), (-0.990, -0.090, 0.606), (-0.095, 0.095, 0.545)):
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
            ring(0.968, [(0.325, 0.360), (0.559, 0.360), (0.559, 0.452), (0.545, 0.467), (0.339, 0.467), (0.325, 0.452)])], "box")
    b.beam((0.442, 0.960, 0.4205), (0.442, 0.976, 0.4205), 0.196, 0.062, "lamp")
    bar = [(0.258, 0.355), (0.626, 0.355), (0.626, 0.452), (0.606, 0.474), (0.278, 0.474), (0.258, 0.452)]
    b.loft([ring(0.562, bar), ring(0.680, bar)], "team")
    # Large cover over the rear quarter, with a flap down the side.
    b.loft([ring(-0.978, [(0.262, 0.360), (0.628, 0.360), (0.628, 0.432), (0.605, 0.455), (0.285, 0.455), (0.262, 0.432)]),
            ring(-0.945, [(0.258, 0.360), (0.632, 0.360), (0.632, 0.450), (0.605, 0.480), (0.285, 0.480), (0.258, 0.450)]),
            ring(-0.470, [(0.258, 0.360), (0.632, 0.360), (0.632, 0.450), (0.605, 0.480), (0.285, 0.480), (0.258, 0.450)]),
            ring(-0.438, [(0.262, 0.360), (0.628, 0.360), (0.628, 0.432), (0.605, 0.455), (0.285, 0.455), (0.262, 0.432)])], "team")
    b.box((0.4275, -0.985, 0.398), (0.170, 0.030, 0.044), "tail", floor=True)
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
            b.tube([(0.205, -0.950, 0.225), (0.205, -1.030, 0.235)], 0.040, 8, "steel", cap=True)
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
    b.loft([sect(-0.330, 0.140, 0.100, 0.255, 0.050), sect(-0.290, 0.150, 0.100, 0.290, 0.060), sect(0.245, 0.150, 0.100, 0.290, 0.060), sect(0.280, 0.140, 0.100, 0.265, 0.050)], "breech")
    b.loft([sect(-0.610, 0.116, 0.050, 0.205, 0.035), sect(-0.560, 0.132, 0.060, 0.232, 0.035), sect(-0.320, 0.132, 0.060, 0.232, 0.035)], "breech", cap=False)
    b.loft([sect(-0.740, 0.095, 0.020, 0.195, 0.03), sect(-0.600, 0.108, 0.020, 0.215, 0.03)], "gdark", cap=False)
    b.box((0, -0.02, 0.292), (0.140, 0.40, 0.024), "breech", taper=0.010)
    # Collar with the two recoil cylinders in front of it.
    b.loft([sect(0.262, 0.146, 0.012, 0.262, 0.050), sect(0.360, 0.146, 0.012, 0.262, 0.050), sect(0.378, 0.130, 0.028, 0.248, 0.045)], "sled")
    for x in (-0.108, 0.108):
        b.tube([(x, 0.36, 0.090), (x, 0.590, 0.090), (x, 0.612, 0.090)], [0.036, 0.036, 0.024], 7, "gdark", cap=True)
    # Long round barrel in steps: a thick jacket with rings, a sleeve, a pale collar, then the slim tube.
    line = [(0.370, 0.108), (0.520, 0.106), (0.528, 0.114), (0.552, 0.114), (0.560, 0.105), (0.690, 0.103), (0.712, 0.084), (0.990, 0.079), (0.990, 0.090), (1.052, 0.090), (1.052, 0.062), (1.480, 0.055)]
    with b.at(loc=(0, 0, BORE), rot=(-90, 0, 0)):
        b.lathe((0, 0, 0), [(r, v, "sled" if 0.98 < v < 1.05 else "barrel") for v, r in line], 12)
    # Muzzle brake: square and flared, only a little thicker than the jacket, an open slot through both sides.
    m = MUZZLE - 1.0
    b.loft([sect(m + 0.540, 0.058, BORE - 0.058, BORE + 0.058, 0.018), sect(m + 0.580, 0.082, BORE - 0.080, BORE + 0.086, 0.020), sect(m + 0.690, 0.085, BORE - 0.084, BORE + 0.092, 0.020)], "muzzle")
    b.loft([sect(m + 0.680, 0.050, BORE - 0.060, BORE + 0.060, 0.012), sect(m + 0.880, 0.050, BORE - 0.060, BORE + 0.060, 0.012)], "gdark", floor=False, cap=False)
    for z0, z1 in ((BORE - 0.086, BORE - 0.040), (BORE + 0.040, BORE + 0.095)):
        b.box((0, m + 0.780, (z0 + z1) / 2), (0.172, 0.200, z1 - z0), "muzzle", floor=True)
    b.loft([sect(m + 0.870, 0.086, BORE - 0.086, BORE + 0.095, 0.014), sect(m + 0.980, 0.090, BORE - 0.090, BORE + 0.100, 0.022), sect(m + 1.000, 0.076, BORE - 0.076, BORE + 0.086, 0.022)], "muzzle")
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
    prune(b, keep=("gun",), turns=24, ups=(8, 30, 60))  # last: Builder.at() counts vertices, so nothing may be built after it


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


def paint_hull(t, on):
    """Paint of hull() and stabilisers()."""
    import materials as m
    import materials_nod as nod
    import numpy as np
    import nod_tick_tank as tank
    from paint_lib import mix, noise, rgb, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, ay = np.abs(x), np.abs(y)
    flank, top = np.abs(n[:, 0]) > 0.6, n[:, 2] > 0.7
    # Side armour: one calm grey; a joint in the middle of each half, closed doors where the jacks come out when it digs in.
    s = on & t["skirt"]
    tank.skin(t, s, "nod_main", 12, 21, rust=0.45)
    f = s & flank
    m.seam(t, f, np.abs(ay[f] - 0.400), "vehicle")
    for at in JACKS:
        m.hatch(t, f, y[f], z[f], (at - 0.052, at + 0.052, 0.060, 0.345), 0, 0.01, seams="flap")
    # Upper part and tube.
    tank.skin(t, on & t["dark"], "machinery", -4, 22, wear=0.6)
    s = on & t["ridge"]
    tank.skin(t, s, "nod_light", -4, 23, rust=0.25)
    m.seam(t, s, np.min([np.abs(y[s] - c) for c in (-0.22, 0.34)], axis=0), "vehicle")
    # Deck: planks, a darker channel between them.
    s = on & t["hull"]
    tank.skin(t, s, "nod_dark", 3, 24, wear=0.8, rust=0.3)
    f = s & top & (z > 0.37)
    m.seam(t, f, np.min([np.abs(y[f] - c) for c in (-0.12, 0.33)], axis=0), "vehicle")
    f = s & top & (z < 0.37) & (ax < 0.13)
    m.darken(t, f, 7)
    f = s & top & (z < 0.37) & (y > 0.05) & (y < 0.66)
    nod.nod_slot(t, f, ((y[f] / 0.075 + 0.5) % 1 - 0.5) * 0.075, 0.095 - ax[f], 0.022, 0.012)
    # Metal; the supports are the light parts of the original.
    tank.skin(t, on & t["steel"], "steel_dark", -14, 25)
    tank.skin(t, on & t["pad"], "steel_dark", 9, 26)
    tank.skin(t, on & t["nose box"], "machinery", -2, 27)
    tank.skin(t, on & t["leg"], "steel", -5, 28)
    s = on & t["track"]
    tank.belt(t, s, tank.round_the(RUN, ay[s], z[s]), ax[s] - (X0 + X1) / 2, mud=0.35, bars=0.35, tone=-12)

    dark = on & t["skirt dark ridge hull steel pad nose box"]
    m.finish(t, dark, 0.4)
    s = on & t["skirt track nose hull pad"] & (z < 0.45)
    w = 0.25 * step(0.20, 0.03, z[s] + 0.14 * (noise(p[s], 9, 4, 42) - 0.5))
    t.col[s] = mix(t.col[s], rgb(90, 72, 48), w)
    t.rough[s] = mix(t.rough[s], np.float32(0.9), w)
    # Soot round the exhausts.
    s = on & t["hull steel nose"] & (y < -0.90) & (ax < 0.40)
    m.smudge(t, s, "gap", 0.6 * step(0.16, 0.04, np.hypot(ax[s] - 0.205, z[s] - 0.235) + 0.06 * (noise(p[s], 14, 3, 43) - 0.5)))

    # The owner's colour: lids at the front, covers at the back, on each a flap and a vent.
    s = on & t["team"]
    tank.enamel(t, s, 0, 6, cuts=1.0)
    f = s & top & (y < -0.44)
    m.hatch(t, f, ax[f], y[f], (0.330, 0.560, -0.760, -0.520), 3, 0.02, seams="flap")
    nod.nod_slot(t, f, ((y[f] / 0.034 + 0.5) % 1 - 0.5) * 0.034, np.minimum(0.050 - np.abs(y[f] + 0.850), 0.090 - np.abs(ax[f] - 0.445)), 0.013, 0.008)
    f = s & top & (y > 0.70)
    m.seam(t, f, np.abs(y[f] - 0.760), "flap")

    # Black: grille in the bow, exhausts.
    s = on & t["hull"] & (np.abs(n[:, 1]) > 0.7) & (ax < 0.20)
    nod.nod_slot(t, s, ((z[s] / 0.034 + 0.5) % 1 - 0.5) * 0.034, np.minimum(0.150 - ax[s], 0.075 - np.abs(z[s] - 0.235)), 0.015, 0.010)
    s = on & t["steel"] & (y < -1.02) & (ax < 0.25)
    nod.nod_black(t, s, step(0.032, 0.026, np.hypot(ax[s] - 0.205, z[s] - 0.235)))
    # Two headlights in each box.
    s = on & t["lamp"]
    near = np.where(ax[s] < 0.442, 0.392, 0.492)
    tank.lens(t, s, np.hypot(ax[s] - near, z[s] - 0.4205), 0.034)
    s = on & t["tail"]
    t.col[s], t.glow[s], t.rough[s] = rgb(128, 18, 12), rgb(150, 18, 10), 0.3
    # The sign on the rear half of each side, clear of the jack that comes down there when it digs in.
    s = on & t["skirt"] & flank & (ax > 0.60)
    tank.sign(t, s, np.sign(x[s]) * (y[s] + 0.350), z[s] - 0.226, 0.180, worn=0.6, tone=190)


def paint_gun(t, on, at, pitch=0.0):
    """Paint of mount() and gun(); the trunnion is at `at` and the barrel is raised by pitch degrees. Everything is painted in the axes of the
    level gun, so that patches and scratches are the same on the vehicle and on the emplacement."""
    import materials as m
    import materials_nod as nod
    import numpy as np
    import nod_tick_tank as tank
    from paint_lib import noise, step

    m.edge_distance(t)  # in the true axes, before they change
    old, turned = t.p[on].copy(), t.n[on].copy()
    c, sn = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    q = old - np.array(at, np.float32)
    up = t["mteam msteel mdark"][on]  # the mount stays level
    for new, was in ((t.p, q), (t.n, turned)):
        level = np.stack([was[:, 0], was[:, 1] * c + was[:, 2] * sn, was[:, 2] * c - was[:, 1] * sn], 1)
        new[on] = np.where(up[:, None], was, level)
    t.p[~on] += 100  # finish() looks for creases near every point; those of the hull are in other axes
    p, n = t.p, t.n
    x, y, z = p.T
    ax = np.abs(x)
    flank, top = np.abs(n[:, 0]) > 0.7, n[:, 2] > 0.7

    tank.skin(t, on & t["sled"], "nod_light", 0, 31, rust=0.25)
    tank.skin(t, on & t["breech"], "nod_main", -1, 32, rust=0.35)
    tank.skin(t, on & t["gdark mdark"], "machinery", 0, 33, rust=0.25)
    tank.skin(t, on & t["msteel"], "steel_dark", 23, 34)
    tank.skin(t, on & t["barrel"], "machinery", -5, 35, wear=0.7, black=True)
    s = on & t["barrel"]
    m.darken(t, s, -10 * step(0.700, 0.690, y[s]) + 12 * step(0.028, 0.0, np.abs(y[s] - 1.085)))  # the jacket is paler; a shadow in front of the collar
    s = on & t["sled"] & (y > 0.95)
    m.darken(t, s, -9)
    # Muzzle brake: the pale part of the original, clean, dark only inside its openings.
    s = on & t["muzzle"]
    tank.skin(t, s, "polished", -2, 36, wear=0.3, rain=0.6)
    m.darken(t, s, 12 * step(0.13, 0.03, np.abs(y[s] - MUZZLE + 0.220) + 0.05 * (noise(p[s], 14, 3, 58) - 0.5)) + 12 * step(MUZZLE - 0.05, MUZZLE, y[s] + 0.03 * (noise(p[s], 20, 3, 59) - 0.5)))

    # Joints: lid at the back of the housing, plate behind the collar.
    s = on & t["breech"]
    f = s & top & (y < -0.32)
    m.hatch(t, f, x[f], y[f], (-0.085, 0.085, -0.530, -0.360), 3, 0.02, seams="flap")
    f = s & flank & (y > -0.30)
    m.seam(t, f, np.abs(y[f] - 0.190), "flap")
    s = on & t["sled"] & (y > 0.25) & (y < 0.9)
    m.seam(t, s, np.abs(y[s] - 0.312), "flap")
    dark = on & t["sled breech gdark mdark msteel barrel"]
    m.finish(t, dark, 0.35)

    s = on & t["gteam mteam"]
    tank.enamel(t, s, 0, 8)
    f = on & t["mteam"] & flank
    m.darken(t, f, 26 * step(0.009, 0.004, np.abs(np.hypot(y[f] - 0.008, z[f] + 0.01) - 0.054)))

    # Black: louvres of the housing, slot that the gun slides in, bore.
    s = on & t["breech"] & flank & (y > -0.30)
    nod.nod_slot(t, s, (((y[s] + 0.02) / 0.048 + 0.5) % 1 - 0.5) * 0.048, np.minimum(0.034 - np.abs(z[s] - 0.193), 0.165 - np.abs(y[s] + 0.02)), 0.017, 0.010)
    s = on & t["sled"] & flank & (y < 0.24)
    nod.nod_slot(t, s, z[s] - 0.030, 0.350 - np.abs(y[s] + 0.13), 0.022, 0.012)
    s = on & t["muzzle"] & (n[:, 1] > 0.8) & (y > MUZZLE - 0.05)
    nod.nod_black(t, s, step(0.050, 0.044, np.hypot(x[s], z[s] - BORE)))
    t.p[on], t.n[on] = old, turned
    t.p[~on] -= 100


def paint(t, variant):
    import numpy as np

    gun_parts = t["sled breech barrel muzzle gdark gteam mteam mdark msteel"]
    paint_gun(t, gun_parts, TRUNNION)
    paint_hull(t, ~gun_parts)
