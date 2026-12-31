"""GDI Titan: two-legged walker with a big gun at its right side, 2.05 m high without cupola and sensor box. Front is +Y.

Sizes and places after Westwood's front view (sizes2) and the voxel gun, traced in metres; the shapes after the large render
(hi_res_titans, medmechsidebar): faceted carapace over a dark gap, two boat-shaped pods with a lamp in front that run into tail
blocks, all in the owner's colour, a steel gun under an armoured arm with a bulging disc, a bowl as belly with a thick shield before
it, steel drums from hip to knee with an armour box, shins that widen to a spur behind and a skirt over the foot, feet like wedges
with two broad toes. Joints, ring, socket and clip names are those of the first version. It walks with long, heavy steps, both feet down at each change.
The turning variant "turret" is everything above the waist ring; belly and legs are the body. The turret plays no clips, so the belly
moves little and a dark column hides the gap. Behind every ankle a steel spike hangs from the spur of the greave, with a hinge of its
own, so that its tip stays above the ground. Out of the renders on purpose: hoses, rods, hand rails, the beacon (thin or loose)."""
import math

from kit import prune, solid
from materials_gdi import bare_steel, black_openings, burnt_barrel, caked_mud, hull_light, hull_wear, nicks, rain_runs

NAME = "gdi_titan"
FOLDER, ART = "vehicles/gdi", "vehicles/gdi_titan_art.tres"
SIZE = {"": 896, "turret": 896}
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.007
SHARP = 24
VARIANTS = ("", "turret")
PARTS = ["shell", "roof", "under", "pod", "core", "breast", "lamp", "sensor", "lip", "mouth", "cupola", "smoke", "antenna", "disc", "arm", "breech", "sleeve", "barrel", "bore",
         "spot", "exhaust", "belly", "ring", "axle", "shield", "drum", "bar", "armour", "shin", "lever", "ankle", "foot", "toe", "spike", "ball"]

RING = 1.165
MUZZLE = 1.72
SOCKETS = [("main", "turret", (0, 0, RING), MUZZLE, True, (0.655, 0, 0.165))]
# Side view of the leg: hip, knee and ankle as (y, z). The knee is bent at rest.
LEG_X = 0.365
TOE = (0.215, 0.060)
HEEL = -0.330
SPIKE = (-0.318, 0.338), (-0.475, 0.048), 0.060, 0.038  # hinge inside the spur, tip, their radii
HIP, ANKLE, UPPER, LOWER = (-0.03, 0.965), (-0.055, 0.180), 0.385, 0.480
GUN = (0.655, 1.330)
CUPOLA = (0.085, 0.000)
BOX = (-0.155, -0.690, -0.330, 1.880, 2.445)  # sensor box: middle x, back, front, foot, top


def bend(hip, ankle):
    """Turn of thigh and shin around X, in degrees from hanging straight down, for a knee that points forward."""
    y, z = ankle[0] - hip[0], hip[1] - ankle[1]
    d = min(math.hypot(y, z), UPPER + LOWER - 1e-4)
    a = math.atan2(y, z)
    thigh = a + math.acos((UPPER**2 + d**2 - LOWER**2) / (2 * UPPER * d))
    shin = a - math.acos((LOWER**2 + d**2 - UPPER**2) / (2 * LOWER * d))
    return math.degrees(thigh), math.degrees(shin)


REST = bend(HIP, ANKLE)
KNEE = (HIP[0] + UPPER * math.sin(math.radians(REST[0])), HIP[1] - UPPER * math.cos(math.radians(REST[0])))


def thigh_at(s, off):
    """Place (y, z) at s of the way from hip to knee, `off` metres in front of that line."""
    dy, dz = KNEE[0] - HIP[0], KNEE[1] - HIP[1]
    return HIP[0] + dy * s - dz * off / UPPER, HIP[1] + dz * s + dy * off / UPPER


# Side views of the lower leg, (y, z): the greave with its spur behind, wedge of the foot, toes. The walk is tuned so that they never touch.
GREAVE = [(-0.115, 0.222), (0.222, 0.212), (0.160, 0.385), (0.262, 0.640), (0.225, 0.672), (0.125, 0.655), (-0.455, 0.385), (-0.475, 0.350), (-0.225, 0.272)]
FOOT = [(-0.330, 0), (0.190, 0), (0.190, 0.060), (0.165, 0.122), (-0.235, 0.150), (-0.295, 0.140), (-0.330, 0.060)]
TOES = [(0.241, 0), (0.610, 0), (0.610, 0.028), (0.470, 0.100), (0.255, 0.118), (0.241, 0.055)]


def box_line():
    """Side view of the armour box on the thigh."""
    return [thigh_at(s, o) for s, o in ((0.76, 0.03), (0.93, 0.185), (0.88, 0.245), (0.09, 0.245), (0.01, 0.185), (0.01, 0.03))]


def shrunk(outline, by):
    """Outline of (y, z), counter-clockwise, with every edge moved inwards; hollow corners are fine."""
    out, n = [], len(outline)
    for i, (y, z) in enumerate(outline):
        (ay, az), (cy, cz) = outline[i - 1], outline[(i + 1) % n]
        u, v = math.atan2(z - az, y - ay), math.atan2(cz - z, cy - y)
        turn = (v - u + math.pi) % math.tau - math.pi
        k, m = by / max(0.45, math.cos(turn / 2)), u + turn / 2 + math.pi / 2
        out.append((y + k * math.cos(m), z + k * math.sin(m)))
    return out


def slice_(b, part, x, outline, half, cut, round_=False):
    """Solid with this side view, chamfered at both sides, in two steps with round_; half: half its width, a number or a function of (y, z)."""
    wide = half if callable(half) else lambda y, z: half
    ends = [(shrunk(outline, cut), 1, 0.0), (outline, 1, cut)]
    if round_:
        ends.insert(1, (shrunk(outline, 0.3 * cut), 1, 0.3 * cut))
    rows = [[(x - wide(y, z) + c, y, z) for y, z in o] for o, _, c in ends] + [[(x + wide(y, z) - c, y, z) for y, z in o] for o, _, c in ends[::-1]]
    with solid(b):
        b.loft(rows, part)


def greave_half(y, z):
    """Half the width of the greave: a little wider at the bottom, running to a point at the tip of the spur."""
    return (0.150 - 0.055 * (z - 0.19)) * min(1.0, 0.36 + 0.64 * (y + 0.475) / 0.33)


def leg_side(b, name, mirror):
    x = LEG_X
    b.bone = f"thigh_{name}"
    with b.at(mirror=mirror):
        # Steel drum of the hip that runs down to the knee, narrower than the armour.
        d = math.atan2(KNEE[1] - HIP[1], KNEE[0] - HIP[0])
        line = [(HIP[0] + 0.188 * math.cos(d + math.radians(a)), HIP[1] + 0.188 * math.sin(d + math.radians(a))) for a in (82, 110, 138, 166, 194, 222, 250, 278)]
        line += [(KNEE[0] + 0.128 * math.cos(d + math.radians(a)), KNEE[1] + 0.128 * math.sin(d + math.radians(a))) for a in (-82, -48, -16, 16, 48, 82)]
        slice_(b, "drum", x, line, 0.086, 0.018)
        # One bar across the drum.
        (y0, z0), (y1, z1) = thigh_at(0.36, -0.150), thigh_at(0.36, 0.060)
        b.beam((x + 0.095, y0, z0), (x + 0.095, y1, z1), 0.040, 0.055, "bar")
        slice_(b, "armour", x, box_line(), 0.136, 0.034, round_=True)
    b.bone = f"shin_{name}"
    with b.at(mirror=mirror):
        # Greave: a plate before the knee, one slant behind down to the spur, a skirt that ends above the foot.
        slice_(b, "shin", x, GREAVE, greave_half, 0.026)
        # Lever behind the knee with its pin; the ankle stands free between skirt and foot.
        b.beam((x, -0.270, 0.470), (x, 0.055, 0.655), 0.130, 0.115, "lever")
        b.tube([(x - 0.112, -0.120, 0.570), (x + 0.112, -0.120, 0.570)], 0.058, 8, "lever", cap=True)
        with b.at(loc=(x, 0.020, 0), scale=(1, 1.1, 1)):
            b.tube([(0, 0, 0.115), (0, 0, 0.300)], 0.122, 10, "ankle")
    b.bone = f"spike_{name}"
    with b.at(mirror=mirror):
        b.tube([(x, *SPIKE[0]), (x, *SPIKE[1])], SPIKE[2:], 10, "spike", cap=True)
    b.bone = f"foot_{name}"
    with b.at(mirror=mirror):
        # Wedge that spreads to the ground; soles are never seen.
        low = [(x + u, v, 0) for u, v in ((-0.160, -0.330), (0.160, -0.330), (0.218, -0.260), (0.218, 0.190), (-0.218, 0.190), (-0.218, -0.260))]
        mid = [(px, y, 0.060) for px, y, _ in low]
        top = [(x + u, v, z) for u, v, z in ((-0.125, -0.295, 0.140), (0.125, -0.295, 0.140), (0.168, -0.235, 0.150), (0.172, 0.165, 0.122), (-0.172, 0.165, 0.122), (-0.168, -0.235, 0.150))]
        b.loft([low, mid, top], "foot", floor=False)
        # Ball joint at the outer corner of the heel.
        with b.at(loc=(x + 0.132, -0.330, 0.092), rot=(35, 0, 20)):
            b.lathe((0, 0, 0), [(0, -0.055, "ball"), (0.039, -0.039, "ball"), (0.055, 0, "ball"), (0.039, 0.039, "ball"), (0, 0.055, "ball")], 8)
    b.bone = f"toe_{name}"
    with b.at(mirror=mirror):
        b.tube([(x - 0.195, *TOE), (x + 0.195, *TOE)], 0.050, 7, "ankle", cap=True)
        # Two broad toes, a little apart at the tips.
        for a, dx in ((4, -0.108), (-4, 0.108)):
            with b.at(loc=(x + dx, TOE[0], 0), rot=(0, 0, a)):
                lo, up = ([(-0.101, 0.026, z), (0.101, 0.026, z), (0.096, 0.395, y), (-0.096, 0.395, y)] for z, y in ((0, 0), (0.055, 0.028)))
                hi = [(-0.078, 0.040, 0.118), (0.078, 0.040, 0.118), (0.076, 0.255, 0.100), (-0.076, 0.255, 0.100)]
                b.loft([lo, up, hi], "toe", floor=False)


def body(b):
    b.bone = "pelvis"
    known = set(b.bm.verts)
    # Bowl under the ring, deeper than wide.
    with b.at(scale=(1, 1.12, 1)):
        b.lathe((0, 0, 0), [(0, 0.860, "belly"), (0.130, 0.878, "belly"), (0.196, 0.945, "belly"), (0.216, 1.085, "belly"), (0.318, 1.125, "belly"),
                            (0.318, 1.152, "belly"), (0.300, 1.165, "ring"), (0.258, 1.165, "ring"), (0.258, 1.270, "ring"), (0, 1.270, "ring")], 16)
    # Flat at both sides, so that the armour of a lifted thigh passes the rim.
    for v in set(b.bm.verts) - known:
        if v.co.z < 1.2:
            v.co.x = max(-0.22, min(0.22, v.co.x))
    b.tube([(-0.290, *HIP), (0.290, *HIP)], 0.092, 10, "axle")
    # Thick shield that hangs before the hips.
    line = [(0.215, 0.755), (0.325, 0.765), (0.470, 1.000), (0.455, 1.075), (0.360, 1.140), (0.255, 1.145), (0.300, 1.030)]
    slice_(b, "shield", 0, line, 0.088, 0.024)
    leg_side(b, "r", False)
    leg_side(b, "l", True)


# Carapace, from the tail to the nose: half width, y and z of the rim, of the shoulder and of the roof.
SHELL = [((0.250, -0.830, 1.640), (0.215, -0.730, 1.880), (0.190, -0.680, 1.925)),
         ((0.425, -0.620, 1.645), (0.350, -0.565, 1.935), (0.310, -0.530, 1.980)),
         ((0.497, -0.250, 1.700), (0.405, -0.225, 1.990), (0.350, -0.215, 2.030)),
         ((0.497, 0.130, 1.710), (0.402, 0.115, 1.985), (0.348, 0.105, 2.025)),
         ((0.425, 0.430, 1.665), (0.330, 0.355, 1.920), (0.290, 0.320, 1.960)),
         ((0.255, 0.640, 1.628), (0.205, 0.500, 1.850), (0.185, 0.450, 1.890))]


def carapace(b):
    def ring(level, dz=0.0, k=1.0):
        side = [(s[level][0] * k, -0.08 + (s[level][1] + 0.08) * k, s[level][2] + dz) for s in SHELL]
        return side + [(-x, y, z) for x, y, z in side[::-1]]

    b.loft([ring(0, -0.040, 0.72), ring(0, -0.040, 0.988), ring(0), ring(1), ring(2)], ["under", "shell", "shell", "roof"], floor=False)
    # The roof as level strips from side to side, instead of one warped face.
    b.bm.faces.ensure_lookup_table()
    cap = b.bm.faces[-1]
    v, n = list(cap.verts), len(cap.verts)
    b.bm.faces.remove(cap)
    for i in range(n // 2 - 1):
        b.face((v[i], v[i + 1], v[n - 2 - i], v[n - 1 - i]), "roof")


def pod(b):
    """Side of the hull: pod with a lamp in front, a waist, and the block at the tail."""

    def cut(y, x0, x1, z0, z1, lean=0.105, c=0.035):
        zm = z0 + 0.56 * (z1 - z0)
        return [(x0, y, z1), (x1 - c, y, z1), (x1, y, z1 - c), (x1, y, zm), (x1 - lean, y, z0), (x0, y, z0)]

    b.loft([cut(-0.815, 0.225, 0.440, 1.200, 1.425), cut(-0.790, 0.205, 0.465, 1.180, 1.450), cut(-0.530, 0.205, 0.465, 1.225, 1.540), cut(-0.490, 0.225, 0.412, 1.310, 1.545),
            cut(-0.185, 0.225, 0.412, 1.330, 1.560), cut(-0.145, 0.190, 0.470, 1.270, 1.622), cut(0.130, 0.190, 0.470, 1.195, 1.622), cut(0.495, 0.190, 0.470, 1.245, 1.622),
            cut(0.525, 0.212, 0.448, 1.270, 1.600)], "pod")


def turret(b):
    from asset_lib import rect, rect_y

    # Drum on the ring, dark core of the hull and the gap below the carapace.
    b.lathe((0, 0, 0), [(0.260, 1.180, "ring"), (0.322, 1.183, "belly"), (0.322, 1.330, "belly")], 16)
    b.loft([rect(0, -0.080, 1.285, 0.270, 0.480, 0.05), rect(0, -0.070, 1.520, 0.270, 0.530, 0.05), rect(0, -0.070, 1.725, 0.340, 0.530, 0.08)], "core", cap=False)
    carapace(b)
    # Steel block that sits off centre between the pods.
    b.loft([rect_y(0.030, 0.360, 1.405, 0.165, 0.110, 0.02), rect_y(0.030, 0.445, 1.405, 0.165, 0.110, 0.02), rect_y(0.030, 0.470, 1.405, 0.140, 0.085, 0.015)], "breast", floor=False)
    for s in (-1, 1):
        with b.at(mirror=s < 0):
            pod(b)
            # Lamp: housing round a window that lies a little deeper.
            b.loft([rect_y(0.330, 0.500, 1.505, 0.066, 0.062, 0.018), rect_y(0.330, 0.536, 1.505, 0.066, 0.062, 0.018), rect_y(0.330, 0.536, 1.505, 0.052, 0.048, 0.012),
                    rect_y(0.330, 0.528, 1.505, 0.050, 0.046, 0.012)], "lamp", floor=False)
            # Three smoke dischargers, one behind the other.
            for i in range(3):
                y = 0.020 - 0.072 * i
                b.beam((0.350, y, 1.835), (0.590, y - 0.030, 1.970 - 0.018 * i), 0.054, 0.060, "smoke")
            b.tube([(0.120, -0.540, 1.375), (0.120, -0.690, 1.390)], 0.080, 10, "exhaust", cap=True)
    # Sensor box: a deep hood, open to the front.
    x, y0, y1, z0, z1 = BOX

    def hood(y, w, low, high, c):
        return [(x + u, y, v) for u, v in ((w * 1.08, low), (-w * 1.08, low), (-w, high - c), (-w + c, high), (w - c, high), (w, high - c))][::-1]

    with solid(b):
        b.loft([hood(y0, 0.079, z0, z1 - 0.035, 0.03), hood(y0 + 0.035, 0.099, z0, z1, 0.032), hood(y1 - 0.060, 0.099, z0, z1, 0.032), hood(y1, 0.099, z0, z1, 0.032), hood(y1, 0.075, z0 + 0.03, z1 - 0.026, 0.025), hood(y1 - 0.120, 0.070, z0 + 0.03, z1 - 0.032, 0.025)],
               ["sensor", "sensor", "lip", "lip", "mouth"], top="mouth")
    b.lathe((*CUPOLA, 0), [(0.212, 1.950, "cupola"), (0.212, 2.040, "cupola"), (0.146, 2.105, "cupola"), (0, 2.105, "cupola")], 14)
    # Search light on the brow, antenna.
    b.loft([rect_y(-0.150, 0.240, 1.960, 0.050, 0.050, 0.018), rect_y(-0.150, 0.360, 1.960, 0.050, 0.050, 0.018)], "spot")
    b.tube([(0.215, -0.440, 1.960), (0.215, -0.440, 2.110), (0.215, -0.447, 2.550), (0.215, -0.457, 3.150)], [0.040, 0.026, 0.021, 0.012], 6, "antenna", cap=True)
    arm(b)


def arm(b):
    """The gun: disc at the shoulder, armoured arm, and the steel gun below it."""
    from asset_lib import rect_y

    b.tube([(0.400, -0.050, 1.480), (0.680, -0.050, 1.480)], 0.115, 10, "axle")
    with b.at(loc=(0.735, -0.055, 1.490), rot=(0, 90, 0)):
        b.lathe((0, 0, 0), [(0.150, -0.105, "disc"), (0.205, -0.055, "disc"), (0.205, 0.020, "disc"), (0.150, 0.078, "disc"), (0, 0.105, "disc")], 16)
    # Arm over the gun, its nose cut like a wedge; a lamp beside it.
    slice_(b, "arm", 0.600, [(-0.050, 1.400), (0.560, 1.400), (0.605, 1.445), (0.505, 1.615), (0.275, 1.630), (0.225, 1.580), (-0.050, 1.580)], 0.115, 0.026)
    with solid(b):
        b.loft([[(0.772 - r * math.cos(math.tau * i / 10), y, 1.520 + r * math.sin(math.tau * i / 10)) for i in range(10)] for y, r in ((0.050, 0.060), (0.150, 0.080), (0.250, 0.080))], "spot")
    # Small gun on the arm.
    b.tube([(0.655, 0.330, 1.655), (0.655, 0.800, 1.655)], 0.026, 6, "smoke", cap=True)
    gx, gz = GUN
    # Breech between two frames, sleeve, barrel.
    b.loft([rect_y(gx, -0.300, gz - 0.010, 0.112, 0.118, 0.03), rect_y(gx, 0.150, gz - 0.010, 0.112, 0.118, 0.03)], "breech")
    for y0, y1 in ((-0.330, -0.240), (0.130, 0.225)):
        b.loft([rect_y(gx, y0, gz - 0.010, 0.138, 0.146, 0.035), rect_y(gx, y1, gz - 0.010, 0.138, 0.146, 0.035)], "sleeve")
    b.loft([rect_y(gx, 0.220, gz, 0.112, 0.116, 0.022), rect_y(gx, 0.815, gz, 0.112, 0.116, 0.022), rect_y(gx, 0.840, gz, 0.092, 0.096, 0.022)], "sleeve", floor=False)

    def round_(y, r):
        return [(gx - r * math.cos(math.tau * i / 16), y, gz + r * math.sin(math.tau * i / 16)) for i in range(16)]

    with solid(b):
        b.loft([round_(0.830, 0.080), round_(MUZZLE, 0.080), round_(MUZZLE, 0.058), round_(MUZZLE - 0.100, 0.054)],
               ["barrel", "barrel", "bore"], top="bore")


def shape(b, variant):
    import bmesh

    if variant:
        with b.at(loc=(0, 0, -RING)):
            turret(b)
        prune(b, turns=24, ups=(8, 30, 60))
    else:
        body(b)
    # Warped faces are cut before the exporter sees them.
    b.bm.normal_update()
    quads = [f for f in b.bm.faces if len(f.verts) == 4 and sum(abs((f.verts[i].co - f.verts[0].co).dot(f.normal)) for i in (2, 3)) > 0.0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")
    b.bm.normal_update()
    # Every hard edge is a border in the texture too; else one row of texels there belongs to both faces and draws a line.
    for e in b.bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(SHARP):
            e.seam = True


JOINTS = {"pelvis": (None, (0, 0, RING))}
for _side, _s in (("r", 1), ("l", -1)):
    JOINTS[f"thigh_{_side}"] = (None, (LEG_X * _s, *HIP))
    JOINTS[f"shin_{_side}"] = (f"thigh_{_side}", (LEG_X * _s, *KNEE))
    JOINTS[f"foot_{_side}"] = (f"shin_{_side}", (LEG_X * _s, *ANKLE))
    JOINTS[f"toe_{_side}"] = (f"foot_{_side}", (LEG_X * _s, *TOE))
    JOINTS[f"spike_{_side}"] = (f"shin_{_side}", (LEG_X * _s, *SPIKE[0]))
# The walk. 6 cells of speed are 3.6 m/s. A foot is on the ground for DOWN of the cycle, more than half of it, so that both are down at each change.
# The steps are long and few: the heel lands first, the foot stays flat behind until the leg is stretched or the greave would touch the toes, and
# leaves over the toe joint, while the toe plate stays level on the ground.
SPEED, SECONDS, DOWN = 3.6, 18 / 30, 11 / 18
TRAVEL = SPEED * SECONDS * DOWN  # metres that the body goes while a foot is down
LAND = 0.560  # how far before its place at rest the flat foot would be at touchdown
TOES_UP, SLAP = 12, 0.20  # degrees at touchdown; share of the contact after which the sole is flat
STRETCH = 0.985 * (UPPER + LOWER)  # longest distance from hip to ankle
DROP, BOB, CLEAR, DROOP = 0.050, 0.018, 0.075, 6  # how far the hips sink and move up and down, height of the swing, how far the toes hang in it
LATE = 0.05  # share of the cycle by which the hips follow the feet: they are lowest just after a foot lands
SWAY = 0.018  # how far the hips go over the standing foot; more would show, because the hull above the ring stands still


def level(leg, lean, pitch):
    """Turn of the foot in its joint so that it only pitches: the leg above it is turned forward by `leg` and to the side by `lean` (degrees)."""
    w, b, p = (math.radians(v) for v in (leg, lean, pitch))
    s, c = math.sin(b), math.cos(b)
    side, up = c * math.sin(p) * math.cos(w) - math.cos(p) * math.sin(w), math.sin(p) * math.sin(w) + c * math.cos(p) * math.cos(w)
    return tuple(math.degrees(v) for v in (math.atan2(side, up), -math.asin(s * math.cos(w)), math.atan2(s * math.sin(w), c)))


def legs(pose, feet, drop=0.0, side_shift=0.0):
    """feet: {side: (forward, lift, pitch, droop)}; the hips go down by drop. droop: how far the toes hang while the heel is up.
    side_shift: how far the hips go to the side; the legs lean against it, so the feet stay where they are."""
    for side, (forward, lift, pitch, droop) in feet.items():
        thigh, shin = bend((HIP[0], HIP[1] - drop), (ANKLE[0] + forward, ANKLE[1] + lift))
        t, s = thigh - REST[0], shin - REST[1]
        lean = math.degrees(math.asin(side_shift / (HIP[1] - ANKLE[1] - drop - lift)))
        pose[f"thigh_{side}"] = ((side_shift, 0, -drop), (t, lean, 0))
        pose[f"shin_{side}"] = ((0, 0, 0), (s - t, 0, 0))
        pose[f"spike_{side}"] = ((0, 0, 0), (swing(s, lift), 0, 0))
        pose[f"foot_{side}"] = ((0, 0, 0), level(s, lean, pitch))
        # While the heel is up the toe plate stays nearly level.
        pose[f"toe_{side}"] = ((0, 0, 0), (max(0.0, -pitch) - droop, 0, 0))
    return pose


def swing(shin, lift, low=0.029):
    """How far the spike turns back in its hinge, in degrees: not at all, unless its tip would come lower than `low`. shin: turn of
    the shin from rest; lift: height of the ankle over its place at rest."""
    a, (y, z) = math.radians(shin), (SPIKE[0][0] - ANKLE[0], SPIKE[0][1] - ANKLE[1])
    hinge = ANKLE[1] + lift + y * math.sin(a) + z * math.cos(a)
    y, z = SPIKE[1][0] - SPIKE[0][0], SPIKE[1][1] - SPIKE[0][1]
    for back in (i / 4 for i in range(400)):
        a = math.radians(shin - back)
        if hinge + y * math.sin(a) + z * math.cos(a) - SPIKE[3] * abs(math.sin(a + math.atan2(y, -z))) >= low:
            break
    return -back


def smooth(a, b, x):
    x = min(1.0, max(0.0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def hips(t):
    """How far the hips are down; highest over the standing foot, which landed at t = 0."""
    return DROP - BOB * math.cos(2 * math.tau * (t - 0.5 * DOWN - LATE))


def tipped(nose):
    """Ankle (forward, lift) of a foot that is up on its toe joint (nose down, degrees) or on its heel (below zero), against the flat foot."""
    a = math.radians(nose)
    pivot = TOE if nose > 0 else (HEEL, 0)
    y, z = ANKLE[0] - pivot[0], ANKLE[1] - pivot[1]
    return y * math.cos(a) + z * math.sin(a) - y, z * math.cos(a) - y * math.sin(a) - z


def space(forward, lift, nose, droop, drop):
    """Side view: how far the lower edge of the greave is above foot and toes."""
    shin = math.radians(bend((HIP[0], HIP[1] - drop), (ANKLE[0] + forward, ANKLE[1] + lift))[1] - REST[1])

    def turned(p, about, a):
        y, z = p[0] - about[0], p[1] - about[1]
        return y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)

    foot = -math.radians(nose)
    joint = turned(TOE, ANKLE, foot)
    hang = foot + math.radians(max(0.0, nose) - droop)
    top = [turned(p, ANKLE, foot) for p in ((-0.330, 0.060), (-0.295, 0.140), (-0.235, 0.150), (0.165, 0.122))]
    top += [(joint[0] + y, joint[1] + z) for y, z in (turned(p, TOE, hang) for p in ((0.255, 0.118), (0.470, 0.100), (0.610, 0.028)))]
    line = [(-0.225, 0.272), (-0.115, 0.222), (0.222, 0.212)]
    edge = [turned((p[0] + (q[0] - p[0]) * i / 8, p[1] + (q[1] - p[1]) * i / 8), ANKLE, shin) for p, q in zip(line, line[1:]) for i in range(9)]
    out = [z - (z0 + (z1 - z0) * (y - y0) / (y1 - y0)) for (y0, z0), (y1, z1) in zip(top, top[1:]) for y, z in edge if y0 <= y <= y1 and y1 - y0 > 0.001]
    return min(out, default=1.0)


def planted(g):
    """A foot on the ground at share g of its contact: forward, lift, nose down in degrees. Its point of contact goes back as fast as the ground."""
    nose, flat, drop = -TOES_UP * max(0.0, 1 - g / SLAP) ** 1.5, LAND - TRAVEL * g, hips(g * DOWN)
    if g > 0.3:
        for i in range(500):
            nose = i / 10
            y, z = tipped(nose)
            far = math.hypot(ANKLE[0] + flat + y - HIP[0], HIP[1] - drop - ANKLE[1] - z)
            if far <= STRETCH and space(flat + y, z, nose, 0, drop) >= 0.004:
                break
    y, z = tipped(nose)
    return flat + y, z, nose


def walk(t):
    """One foot over the whole cycle: forward, lift, pitch, droop. It is down from t = 0 to DOWN, then swings low over the ground."""
    t %= 1.0
    if t < DOWN:
        y, lift, nose = planted(t / DOWN)
        return y, lift, -nose, 0.0
    s, d = (t - DOWN) / (1 - DOWN), 1e-2
    y0, y1 = planted(1.0)[0], planted(0.0)[0]
    # The curve leaves and meets the ground with a part of the speed that the foot has there.
    pace = (1 - DOWN) / DOWN / d
    v0, v1 = (y0 - planted(1.0 - d)[0]) * pace * 0.5, (planted(d)[0] - y1) * pace * 0.5
    y = (2 * s**3 - 3 * s**2 + 1) * y0 + (s**3 - 2 * s**2 + s) * v0 + (3 * s**2 - 2 * s**3) * y1 + (s**3 - s**2) * v1
    nose = planted(1.0)[2] * (1 - smooth(0.0, 0.70, s)) - TOES_UP * smooth(0.60, 1.0, s)
    droop = DROOP * smooth(0.0, 0.25, s) * (1 - smooth(0.45, 0.80, s))
    # The foot comes level as early as the greave above it allows.
    for more in range(60):
        lift = tipped(nose + more)[1] + 0.395 * math.sin(math.radians(droop)) + CLEAR * math.sin(math.pi * s) ** 0.8
        if s > 0.7 or space(y, lift, nose + more, droop, hips(t)) >= 0.006:
            break
    return y, lift, -nose - more, droop


def idle(t):
    wave = math.sin(math.tau * t)
    drop = 0.008 + 0.005 * wave
    return legs({"pelvis": ((0, 0, -drop), (0, 0, 0))}, {"r": (0, 0, 0, 0), "l": (0, 0, 0, 0)}, drop)


def move(t):
    t += 5 / 18  # begins with the right foot flat under the body and the left one passing it: near to standing
    drop, sway = hips(t), math.cos(math.tau * (t - 0.5 * DOWN))
    pose = {"pelvis": ((SWAY * sway, 0, -drop), (0, 1.5 * sway, 0))}
    legs(pose, {"r": walk(t), "l": walk(t + 0.5)}, drop, SWAY * sway)
    # The spikes begin to give way before the ground asks for it, and come back slowly.
    for side, late in (("r", 0.0), ("l", 0.5)):
        back = 0.0
        for d in (i / 100 for i in range(-20, 21)):
            ask = legs({}, {side: walk(t + late + d)}, hips(t + d))[f"spike_{side}"][1][0]
            back = min(back, ask * (1 - smooth(0.03, 0.20, abs(d))))
        pose[f"spike_{side}"] = ((0, 0, 0), (back, 0, 0))
    return pose


def fire(t):
    """The hull above the ring cannot move, so hips and ring stand still: the shot only rocks the feet on their heels."""
    kick = (1 - t) ** 2 * min(1, t * 6)
    a = math.radians(3.0 * kick)
    dy, dz = ANKLE[0] - HEEL, ANKLE[1]
    foot = (dy * math.cos(a) - dz * math.sin(a) - dy, dy * math.sin(a) + dz * math.cos(a) - dz, 3.0 * kick, 0)
    return legs({}, {"r": foot, "l": foot})


CLIPS = {"idle": (3.0, idle), "move": (SECONDS, move), "fire": (0.5, fire)}


# --- Paint. Materials, seams and wear from materials.py; here only the layout.

def letters(t, sel, text, u, v, high, colour, k=0.85, wide=None, worn=0.24):
    """Stencil around (0, 0), `high` metres high, worn like the paint below it; worn: 0 for whole letters."""
    from paint_lib import mix, noise, stamp, step, text_mask

    import materials as m
    import numpy as np

    mask = text_mask(text)
    wide = wide or high * mask.shape[1] / mask.shape[0]
    ink = stamp(mask, 0.5 + u / wide, 0.5 + v / high) * step(worn, worn + 0.10, noise(t.p[sel], 24, 3, 55)) * k
    t.col[sel] = mix(t.col[sel], m.P[colour], ink)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.6), ink)


def sign(t, sel, u, v, size):
    """The official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, mix, noise, stamp, step

    import materials as m

    kept = step(0.12, 0.22, noise(t.p[sel], 24, 3, 56))
    t.col[sel] = mix(t.col[sel], m.P["gap"], 0.92 * kept * stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size))
    t.col[sel] = mix(t.col[sel], m.shade(m.P["gdi_pale"][None], 6)[0], 0.95 * kept * stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size))


def lens(t, sel, u, v, half, colour, glow):
    """Lit window: bright in the middle, darker towards its rim."""
    from paint_lib import mix, step

    import numpy as np

    w = step(-0.003, 0.003, np.minimum(half[0] - np.abs(u), half[1] - np.abs(v)))
    lit = 1 - 0.55 * step(0.3, 1.1, np.hypot(u / half[0], v / half[1]))
    t.col[sel] = mix(t.col[sel], np.array(colour, np.float32) * lit[:, None], w)
    t.glow[sel] = np.array(glow, np.float32) * (w * lit)[:, None]
    t.rough[sel] = mix(t.rough[sel], np.float32(0.2), w)
    t.metal[sel] *= 1 - w


WARM, RED = ((0.97, 0.93, 0.84), (0.62, 0.55, 0.41)), ((0.52, 0.07, 0.05), (0.30, 0.035, 0.02))


def paint_turret(t):
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    p, n = t.p, t.n
    x, y, z = p.T
    ax, flank = np.abs(x), np.abs(n[:, 0]) > 0.55

    # Carapace: few large plates, their joints on the bends of the form.
    s = t["shell"]
    m.coat(t, s, "gdi_main", 14)
    side = s & flank
    m.plates(t, side, y[side], z[side], [(-9, -0.235, -9, 9, "gdi_main", 0), (-0.235, 0.122, -9, 9, "gdi_light", 12), (0.122, 9, -9, 9, "gdi_light", 1)], "flap")
    m.vent(t, side, y[side] + 0.10 * (z[side] - 1.8), z[side], (-0.520, -0.345, 1.745, 1.880), 0.034, 0.028)
    brow = s & (n[:, 1] > 0.6) & (y > 0)
    m.coat(t, brow, "gdi_main", 9)
    m.darken(t, s & (n[:, 2] < -0.05), -7)  # the rim leans into the shade
    letters(t, brow, "B1570", -x[brow], z[brow] - 1.765, 0.078, "steel_light", 0.9, worn=0.08)
    # Two bolts at the lower corners of the brow.
    d = np.hypot(np.abs(x[brow]) - 0.205, z[brow] - 1.672)
    m.darken(t, brow, 26 * step(0.019, 0.015, d) - 10 * step(0.010, 0.006, d))
    m.coat(t, t["under core"], "machinery")
    s = t["roof"]
    m.coat(t, s, "gdi_light", 0)
    u, v = x[s], y[s]
    m.plates(t, s, u, v, [(-9, 9, -9, -0.225, "gdi_main", -3), (-9, -0.010, -0.225, 9, "gdi_light", 9), (-0.010, 9, -0.225, 9, "gdi_light", 2)], "flap")
    # Dark grille with thin bars.
    grille = m.hole(t, s, u, v, (-0.290, -0.140, 0.030, 0.215), "gap", 0.02, 0, deep=0.012)
    bars = step(0.36, 0.42, np.abs((v / 0.037) % 1 - 0.5)) * grille
    m.darken(t, s, -16 * bars)
    t.h[s] += 0.008 * bars

    # Cupola: vision blocks in its slope, a round hatch.
    s = t["cupola"]
    m.coat(t, s, "gdi_light", 11)
    du, dv = x[s] - CUPOLA[0], y[s] - CUPOLA[1]
    r, a = np.hypot(du, dv), np.degrees(np.arctan2(du, dv))
    slope = (n[s, 2] > 0.2) & (n[s, 2] < 0.95)
    near = np.min([np.abs((a - c + 180) % 360 - 180) for c in (-116, -58, 0, 58, 116)], axis=0)
    pane = step(22, 20, near) * step(0.150, 0.155, r) * step(0.208, 0.204, r) * slope
    t.col[s] = mix(t.col[s], m.P["gap"], pane)
    t.rough[s] = mix(t.rough[s], np.float32(0.60), pane)
    m.seam(t, s, np.where(slope, 9, r - 0.108), "flap")
    m.seam(t, s, np.where(slope | (r > 0.108), 9, dv + 0.030), "flap")

    # Pods in the owner's colour.
    s = t["pod"]
    m.coat(t, s, "team")
    side = s & flank & (ax > 0.33)
    u, v = y[side], z[side]
    crease = np.where(u > -0.145, 1.442, 9.0)
    m.seam(t, side, np.minimum(np.where(u > -0.13, np.abs(v - crease), 9), np.where((v > 1.442) | (u < 0), np.abs(u - 0.205), 9)), "flap")
    m.seam(t, side, np.where(u < -0.5, u + 0.700, 9), "flap")
    front = s & (n[:, 1] > 0.7) & (y > 0.4)
    m.hole(t, front, ax[front], z[front], (0.285, 0.390, 1.300, 1.345), "gap", 0, 0)
    back = s & (n[:, 1] < -0.7) & (y < -0.7)
    m.hole(t, back, ax[back], z[back], (0.258, 0.402, 1.340, 1.405), "machinery", 0.01, 0)
    lens(t, back, ax[back] - 0.330, z[back] - 1.3725, (0.058, 0.020), *RED)

    s = t["lamp"]
    m.coat(t, s, "machinery")
    s = s & (n[:, 1] > 0.7) & (y < 0.540)
    lens(t, s, ax[s] - 0.330, z[s] - 1.505, (0.050, 0.046), *WARM)
    s = t["breast"]
    m.coat(t, s, "steel", -3)
    f = s & (n[:, 1] > 0.7)
    m.seam(t, f, x[f] - 0.055, "flap")
    m.darken(t, f, 32 * step(0.026, 0.020, np.hypot(x[f] + 0.045, z[f] - 1.405)))

    # Sensor box: owner's colour outside, black inside.
    s = t["sensor"]
    m.coat(t, s, "team")
    side = s & flank
    m.seam(t, side, np.where(z[side] > 2.06, y[side] + 0.455, 9), "flap")
    m.seam(t, side, z[side] - 2.060, "flap")
    m.hole(t, side, y[side], z[side], (-0.415, -0.300, 2.290, 9), "machinery", 0, 0, deep=0.0)
    back = s & (n[:, 1] < -0.7)
    m.hatch(t, back, x[back], z[back], (BOX[0] - 0.056, BOX[0] + 0.056, 2.080, 2.340), 4, 0.02, seams="flap")
    m.coat(t, t["lip"], "machinery", 3)
    s = t["mouth"]
    m.coat(t, s, "gap")
    m.darken(t, s, -9 * step(0.16, 0.24, np.abs((z[s] / 0.075) % 1 - 0.5) - 0.10) * (n[s, 1] > 0.7))
    m.coat(t, t["smoke"], "machinery", -2)
    m.coat(t, t["antenna"], "gap", -4)

    # The gun.
    s = t["disc"]
    m.coat(t, s, "gdi_light", 11)
    s = t["arm"]
    m.coat(t, s, "gdi_main", 10)
    u, v = y[s], z[s]
    m.seam(t, s, np.where(np.abs(n[s, 0]) > 0.5, u - 0.262, np.where(n[s, 2] > 0.5, u - 0.262, 9)), "flap")
    f = s & flank & (y > 0.262)
    m.coat(t, f, "gdi_light", 0, 3)
    s = t["breech"]
    m.coat(t, s, "steel", -8)
    f = s & flank
    m.stripes(t, f, y[f] + 0.8 * z[f], step(-0.002, 0.002, m.box(y[f], z[f], -0.240, 0.130, 1.222, 1.282)), 0.110, 0.12)
    s = t["sleeve"]
    m.coat(t, s, "steel", -3)
    f = s & flank & (y > 0.235)
    for lo, hi in ((1.350, 1.392), (1.268, 1.310)):
        m.hole(t, f, y[f], z[f], (0.225, 0.800, lo, hi), frame=0, deep=0.02)
    f = s & (n[:, 2] > 0.7) & (y > 0.235)
    m.hole(t, f, x[f], y[f], (GUN[0] - 0.020, GUN[0] + 0.020, 0.640, 0.790), frame=0, deep=0.02)
    m.coat(t, s & (y < 0.226), "steel_dark", 0)
    s = t["barrel"]
    burnt_barrel(t, s, (y[s] - 0.80) / (MUZZLE - 0.80))
    m.coat(t, t["bore"], "gap", -4)
    s = t["bore"] & (n[:, 1] > 0.7) & (y > MUZZLE - 0.02)
    m.coat(t, s, "steel_dark", -8)
    s = t["spot"]
    m.coat(t, s, "machinery")
    f = s & (n[:, 1] > 0.7) & (x > 0.5)
    m.coat(t, f, "glass")
    for f, c, k in ((f, (0.772, 1.520), 0.022), (s & (n[:, 1] > 0.7) & (x < 0.5), (-0.150, 1.960), 0.036)):
        w = step(k, k - 0.006, np.hypot(x[f] - c[0], z[f] - c[1]))
        t.col[f], t.rough[f] = mix(t.col[f], np.array(WARM[0], np.float32) * 0.8, w), mix(t.rough[f], np.float32(0.15), w)
        t.glow[f] = np.array(WARM[1], np.float32) * 0.45 * w[:, None]
    s = t["exhaust"]
    m.coat(t, s, "steel_dark", -8)
    f = s & (n[:, 1] < -0.7)
    m.darken(t, f, 45 * step(0.062, 0.054, np.hypot(ax[f] - 0.120, z[f] - 1.390)))
    m.coat(t, t["axle ring"], "machinery")
    m.coat(t, t["belly"], "gdi_light", 4)  # lies in the shadow of the pods


def paint_body(t, x):
    """x: the true place; t.p has both legs on one side, so that they get the same paint."""
    import materials as m
    import numpy as np
    from paint_lib import step

    p, n = t.p, t.n
    y, z = p[:, 1], p[:, 2]
    s = t["belly"]
    m.coat(t, s, "gdi_dark", -2)
    m.coat(t, t["ring axle ankle"], "machinery")
    m.coat(t, t["shield"], "gdi_main", 9)

    # Drums: plain worn steel, ribs where the knee turns.
    s = t["drum"]
    m.coat(t, s, "steel", -2)
    m.coat(t, t["bar"], "steel", 2)
    m.coat(t, t["ball"], "steel", -24)
    m.coat(t, t["spike"], "steel_dark", -13)
    f = t["spike"]
    m.darken(t, f, -16 * step(0.110, 0.070, z[f]))  # its tip worn bright
    f = s & (np.abs(n[:, 0]) < 0.7) & (z < KNEE[1] + 0.11) & (y > KNEE[0] - 0.05)
    turn = np.arctan2(z[f] - KNEE[1], y[f] - KNEE[0]) * 0.128
    rib = step(0.16, 0.24, np.abs((turn / 0.046) % 1 - 0.5) - 0.10)
    m.darken(t, f, 8 + 30 * rib)
    t.h[f] -= 0.008 * rib

    # Armour on the thighs: number on its right, emblem on its left.
    s = t["armour"]
    m.coat(t, s, "gdi_light", 12)
    f = s & (n[:, 1] > 0.6) & (n[:, 2] > 0.2) & (n[:, 2] < 0.7)
    along = (z - HIP[1]) * (KNEE[1] - HIP[1]) / UPPER + (y - HIP[0]) * (KNEE[0] - HIP[0]) / UPPER
    v, u = 0.485 * UPPER - along, LEG_X * np.sign(x) - x
    g = f & (x > 0)
    letters(t, g, "13", u[g], v[g], 0.175, "gap", 0.97, wide=0.155, worn=0.10)
    g = f & (x < 0)
    sign(t, g, u[g], v[g], 0.190)

    # Greave and foot: large quiet faces, no joints.
    m.coat(t, t["shin"], "gdi_main", 18)
    m.coat(t, t["lever"], "steel", -14)
    m.coat(t, t["foot"], "gdi_light", 6)
    m.coat(t, t["toe"], "gdi_light", 6)


# --- Paint of the legs.

def soiled(t, x):
    """Lower legs in caked mud: about half of the feet, thinner towards the knee, less on top of the feet, closed at the soles and in the
    joints. x: the true place, so that the two legs differ; each part of each leg has the same share."""
    import numpy as np
    from paint_lib import noise, step

    sel = t["shin foot toe ankle ball spike"]
    shin, foot, toe, joint, ball, spike = (t[name][sel] for name in ("shin", "foot", "toe", "ankle", "ball", "spike"))
    n, side, at = t.n[sel], np.sign(x[sel]), t.p[sel].copy()
    at[:, 0] = x[sel]
    y, z, across = at[:, 1], at[:, 2], np.abs(at[:, 0]) - LEG_X
    rag = 0.55 * (noise(at, 9, 3, 81) - 0.5) + 0.45 * (noise(at, 34, 3, 82) - 0.5)
    share = np.interp(z, (0.10, 0.30, 0.45, 0.60, 0.68), (0.46, 0.46, 0.38, 0.20, 0.08))
    share = np.where((foot | toe) & (n[:, 2] > 0.6), 0.30, share)
    share = np.where(ball | spike, 0.16, np.where(joint, 0.30, share))
    sole = (foot | toe) * step(0.014, -0.006, z - 0.022 - 0.14 * rag)
    around = foot * (n[:, 2] > 0.5) * step(1.12, 0.96, np.hypot(across / 0.142, (y - 0.02) / 0.158) + 1.1 * rag)
    crease = (foot | toe) * step(0.050, 0.030, np.abs(y - TOE[0] - 0.012) + 0.26 * rag) * (n[:, 1] < 0.8)
    closed = np.maximum.reduce([sole, around, crease, joint * step(0.21, 0.14, z + 0.2 * rag)])
    groups = [part & one for part in (shin, foot, toe & (across < 0), toe & (across > 0), joint, ball, spike) for one in (side > 0, side < 0)]
    caked_mud(t, sel, share, 80, groups, closed, 0.30, at)


def used(t, variant, true):
    """Wear inside the faces, part by part. true: the places with their own side."""
    import numpy as np
    from paint_lib import step

    x, y, z = true.T
    if not variant:
        along = (z - HIP[1]) * (KNEE[1] - HIP[1]) / UPPER + (y - HIP[0]) * (KNEE[0] - HIP[0]) / UPPER
        for i, (part, low) in enumerate((("armour", along / UPPER), ("shin", step(0.68, 0.25, z)), ("foot toe", 0.7 + 0 * z), ("shield belly", step(1.15, 0.8, z)))):
            hull_wear(t, t[part], 200 + 30 * i, np.clip(low[t[part]], 0, 1), 1.0, true[t[part]])
        for i, (s, under, k, long) in enumerate(((t["armour"], along - 0.02, 0.45, 0.16), (t["shin"] & (np.abs(t.n[:, 2]) < 0.8), 0.665 - z, 0.40, 0.22), (t["shield"], 1.13 - z, 0.45, 0.20))):
            rain_runs(t, s, under[s], k, 340 + 4 * i, long, true[s])
        for i, (part, streak, dark) in enumerate((("drum", 1.0, 1.0), ("bar", 0.8, 0.5), ("lever", 1.0, 1.0), ("ankle axle", 0.4, 0.3), ("ball", 0.7, 0.4), ("spike", 0.6, 0.4))):
            s = t[part]
            bare_steel(t, s, 360 + 15 * i, along[s] if part == "drum" else None, streak, dark, true[s])
        return
    rim = [s[0] for s in SHELL]
    edge = [s[1] for s in SHELL]
    top = np.interp(y, [e[1] for e in edge], [e[2] for e in edge])
    foot = np.interp(y, [e[1] for e in rim], [e[2] for e in rim])
    s = t["shell"]
    front = step(0.35, 0.45, y[s])
    number = step(0.24, 0.17, np.abs(x[s])) * step(0.075, 0.035, np.abs(z[s] - 1.765)) * front  # stays legible, without a border
    hull_wear(t, s, 200, np.clip(1.15 * (top - z)[s] / (top - foot)[s] + 0.5 * front, 0, 1), 0.62 + 0.15 * front - 0.50 * number)
    rain_runs(t, s, (top - z)[s], 0.34 - 0.06 * front - 0.18 * number, 340, 0.20)
    s = t["roof cupola"]
    hull_wear(t, s, 230, 0.45 + 0.45 * step(-0.2, 0.4, y[s]), 0.70)
    s = t["pod"]
    hull_wear(t, s, 260, np.clip(step(1.60, 1.30, z[s]) + 0.4 * (y[s] > 0.45), 0, 1), 0.80)
    lid = np.interp(y, (-0.815, -0.53, -0.185, -0.145), (1.425, 1.54, 1.56, 1.622))
    rain_runs(t, s, (lid - z)[s], 0.55, 344, 0.17)
    s = s & (y > -0.13)
    rain_runs(t, s, 1.442 - z[s], 0.45, 348, 0.14)
    s = t["sensor"]
    hull_wear(t, s, 290, step(2.4, 2.0, z[s]))
    rain_runs(t, s, 2.43 - z[s], 0.50, 352, 0.30)
    s = t["disc arm"]
    hull_wear(t, s, 320, 0.6 + 0 * z[s])
    rain_runs(t, s, np.where(t["disc"], 1.690, 1.625)[s] - z[s], 0.50, 356, 0.20)
    for i, (part, streak, dark) in enumerate((("breech", 1.0, 0.7), ("sleeve", 1.0, 0.7), ("breast", 1.0, 0.7), ("exhaust", 0.4, 0.3))):
        bare_steel(t, t[part], 360 + 15 * i, None, streak, dark)


# Last change of tone of the upper part, measured in the game: parts, faces, L darker, share of the colour strength that stays.
TONES = (("shell", "top", -10, 1.06), ("shell", "side", -18, 1.08), ("roof", "top", -8, 1.06), ("cupola", "top", -13, 1.06), ("cupola", "side", -9, 1.06), ("disc arm", "top", -9, 1.06),
         ("disc arm", "side", -9, 1.08), ("pod sensor", "top", -8, 1.04), ("pod sensor", "side", -11, 1.04))


def paint(t, variant):
    import materials as m
    import numpy as np
    from paint_lib import noise, step

    on = np.ones(len(t.p), bool)
    baked, place, true = t.ao, t.p[:, 0].copy(), t.p.copy()
    # Small plates: less of the grain of rolled sheets, which looks like brushed wood here, and half of the clouds; the detail comes from used().
    kinds, patches, seams = m.KIND, m.PATCH, m.SEAM
    m.KIND = {**kinds, **{k: (0.5 * kinds[k][0], 0.45 * kinds[k][1], *kinds[k][2:]) for k in ("gdi", "team", "steel")}}
    m.PATCH = {k: (0.5 * a, 0.5 * b) for k, (a, b) in patches.items()}
    if variant:
        m.SEAM = {**seams, "flap": (0.021, 12.0, 0.003)}
        t.p[:, 2] += RING
        true = t.p
        # No dark borders where two volumes meet: inner corners get no ink.
        t.ao = 0.48 + 0.52 * baked
        paint_turret(t)
        painted, metal = t["shell roof pod sensor cupola disc arm belly"], t["breast breech sleeve barrel smoke lip exhaust spot lamp"]
        quiet = ~t["mouth bore"] & (t.glow.max(1) < 0.01)
    else:
        # The joints open while it walks and the feet leave the ground: nothing on the legs may keep a baked shadow.
        t.ao = 0.75 + 0.25 * baked
        # Shield and bowl cross the middle: they keep their true place, else their paint is an ink blot.
        t.p[:, 0] = np.where(t["shield belly ring"], place, np.abs(place))
        paint_body(t, place)
        painted, metal = t["belly shield armour shin foot toe"], t["drum lever ankle axle bar ball spike"]
        quiet = on
    # Its small plates take more of the brown patches than a wall does: turned back to the hue of the
    # buildings, and stronger, since the sprite of the Titan is more saturated than that of the MCV.
    m.retint(t, painted & (t.team < 0.5), 3.5 if variant else 4.5, 1.06)
    # The upper part stands out from the ground: its paint is lifted part by part, while openings, signs and joints stay dark.
    for part, where, by, strong in TONES if variant else ():
        s = t[part] & ((t.n[:, 2] > 0.45) == (where == "top"))
        m.darken(t, s, by * step(0.16, 0.34, t.col[s].max(1)))
        m.retint(t, s, 0, strong)
    if variant:
        # Lower plates a step darker, all over the face and with a soft change, so that the light falls on the form from above.
        z = true[:, 2]
        m.darken(t, t["shell"] & (t.n[:, 2] < 0.45), 15 * step(1.76, 1.62, z[t["shell"] & (t.n[:, 2] < 0.45)]))
        m.darken(t, t["pod"] & (t.n[:, 2] < 0.45), 13 * step(1.47, 1.41, z[t["pod"] & (t.n[:, 2] < 0.45)]))
        m.darken(t, t["sensor"] & (t.n[:, 2] < 0.45), 8 * step(2.20, 2.02, z[t["sensor"] & (t.n[:, 2] < 0.45)]))
        m.darken(t, t["breech sleeve breast"] & (t.n[:, 2] < 0.45), 6)
    hull_light(t, painted, 0.60 if variant else 1.0, at=true[painted])
    # Used, finer than on buildings; earth from the soles up to the knee.
    toes = t["toe"] if not variant else ~on
    m.flakes(t, painted & (t.team < 0.5) & ~toes, k=0.75, size=0.45)
    m.flakes(t, painted & (t.team > 0.5), k=0.55, size=0.45)
    m.weathered(t, painted & (t.team > 0.5))
    used(t, variant, true)
    nicks(t, painted, 60, 1.0, true[painted])
    nicks(t, metal, 64, 0.5, true[metal])
    if not variant:
        soiled(t, place)
    m.grime(t, painted, 0.5)
    m.contact(t, on, 0.3)
    m.finish(t, quiet, 0.4)
    # No white glints along bevels.
    t.rough[painted] = np.maximum(t.rough[painted], 0.55)
    t.rough[metal] = np.maximum(t.rough[metal], 0.46)
    m.darken(t, quiet, -5 * (noise(t.p[quiet], 1.1, 3, 97) - 0.5))  # half of its clouds taken back
    # Bare steel shows its own light tone, also in the nicks: as full metal it would only mirror the dark sky and ground.
    t.metal[painted | (t["drum bar lever ball spike"] if not variant else t["breast breech sleeve"])] *= 0.30
    if variant:
        black_openings(t, ~t["antenna spot barrel"])
    m.KIND, m.PATCH, m.SEAM = kinds, patches, seams
    t.p[:, 0] = place
    t.ao = (0.65 + 0.35 * baked) if not variant else 0.36 + 0.64 * baked


# The older paint, for the models that are not repainted by TEXTURING.md yet (they import these from here).
def plate(b, outline, x0, x1, bevel, part, side=1):
    """Plate from an outline of (y, z), counter-clockwise seen from +X, with a bevelled outer face."""
    small = []
    for i, (y, z) in enumerate(outline):
        (ay, az), (cy, cz) = outline[i - 1], outline[(i + 1) % len(outline)]
        u, v = (math.atan2(z - az, y - ay), math.atan2(cz - z, cy - y))
        # Both neighbouring edges move inwards by the bevel.
        k = bevel / max(0.35, math.cos(((v - u + math.pi) % math.tau - math.pi) / 2))
        m = u + ((v - u + math.pi) % math.tau - math.pi) / 2 + math.pi / 2
        small.append((y + k * math.cos(m), z + k * math.sin(m)))
    rows = [(x0, outline), (x1 - bevel, outline), (x1, small)]
    b.loft([[(x, y, z) for y, z in o] for x, o in rows], part)


def darken(t, sel, mask, amount=0.65, depth=0.003):
    t.col[sel] *= 1 - amount * mask[:, None]
    t.h[sel] -= depth * mask


def print_on(t, sel, mask, colour=(34, 28, 22), amount=0.92):
    from paint_lib import mix, noise, rgb

    worn = noise(t.p[sel], 26, 3, 41) < 0.76
    t.col[sel] = mix(t.col[sel], rgb(*colour), amount * mask * worn)


def warning(t, sel, u, mask, width=0.065):
    """Black and yellow stripes along u where the mask is set."""
    import numpy as np
    from paint_lib import noise, rgb

    worn = noise(t.p[sel], 26, 3, 43) < 0.76
    c = np.where(((u / width) % 1 < 0.5)[:, None], rgb(232, 190, 32), rgb(24, 22, 20))
    t.col[sel] = np.where((mask & worn)[:, None], c, t.col[sel])


def mud(t, sel, top, amount=0.75):
    """Dust and dried earth, dense at the ground and fading out evenly towards the height top."""
    from paint_lib import mix, noise, rgb, step

    q = t.p[sel]
    grain = noise(q, 34, 4, 66)
    cake = amount * step(top, 0.12 * top, q[:, 2] + 0.45 * top * (noise(q, 9, 4, 65) - 0.5))
    cake *= 0.80 + 0.35 * grain
    t.col[sel] = mix(t.col[sel], mix(rgb(96, 72, 48), rgb(138, 108, 72), grain), cake)
    t.rough[sel] = mix(t.rough[sel], 0.95, cake)
    t.metal[sel] *= 1 - cake
    t.h[sel] += 0.004 * cake * (grain - 0.4)


def metals(t):
    """Steel, dark joints, gun metal and lamps, for the parts of these names."""
    from paint_lib import metal, rgb

    for name, colour, args in (("steel", (150, 150, 154), (1.0, 0.38, 0.75)), ("dark", (62, 64, 69), (1.4, 0.5, 0.55)),
                               ("gun", (52, 53, 58), (1.4, 0.36, 0.8))):
        if name in t.ids:
            metal(t, t[name], rgb(*colour), *args)
    if "lamp" in t.ids:
        s = t["lamp"]
        t.col[s], t.rough[s], t.glow[s] = rgb(255, 246, 214), 0.15, rgb(255, 236, 184)
    if "tail" in t.ids:
        s = t["tail"]
        t.col[s], t.rough[s], t.glow[s] = rgb(190, 24, 16), 0.25, rgb(220, 26, 14)


def worn(t, sel, colour, wear=1.0, dirt=0.9):
    """GDI paint after years in the field: faded and brushed downwards, brown runs below the edges, chips."""
    from paint_lib import armour, mix, noise, rgb, step

    armour(t, sel, rgb(*colour), wear, dirt=dirt, scale=0.8)
    q = t.p[sel]
    c = t.col[sel] * (0.86 + 0.28 * noise(q, (30, 30, 3), 3, 63))[:, None]
    run = step(0.52, 0.66, noise(q, (22, 22, 1.6), 4, 67)) * (abs(t.n[sel, 2]) < 0.6)
    c = mix(c, rgb(58, 42, 26), 0.42 * dirt * run)
    grime = step(0.80, 0.35, t.ao[sel]) * step(0.35, 0.60, noise(q, 9, 4, 68))
    t.col[sel] = mix(c, rgb(46, 36, 26), 0.45 * dirt * grime)


def boxed(u, v, half_u, half_v, r=0.02):
    """Distance from the outline of a rounded rectangle around 0, 0; negative inside."""
    import numpy as np

    return np.hypot(np.maximum(np.abs(u) - half_u + r, 0), np.maximum(np.abs(v) - half_v + r, 0)) - r


def badge(t, sel, u, v, size):
    """Official emblem: dark disc, light fields."""
    from paint_lib import gdi_disc, gdi_emblem, noise, rgb, mix, stamp

    ok = noise(t.p[sel], 26, 3, 41) < 0.78
    disc, light = stamp(gdi_disc(), 0.5 + u / size, 0.5 + v / size), stamp(gdi_emblem(), 0.5 + u / size, 0.5 + v / size)
    t.col[sel] = mix(mix(t.col[sel], rgb(34, 28, 22), 0.94 * disc * ok), rgb(214, 182, 122), 0.95 * light * ok)
