"""Mobile Construction Vehicle of both sides, 2.70 m long and 1.85 m wide. Front is +Y.

Shapes after Westwood's renders (cyv_01 to cyv_03, consta001, constb), not after the voxel model: four boat-shaped track units, each
under one folded sheet; the driver's cab on the left with a louvred nose and a raised skylight behind it, a long hood over a striped
bumper on the right, a conveyor between them, and over everything the crane, a level armoured beam of telescoping sections.
The Construction Yard is this vehicle unfolded: gdi_construction_yard.py builds its vehicle from pod, belly, cab and boom, and
paints it with paint_vehicle and paint_boom, which therefore work in the coordinates of the vehicle and of the beam.
No emblem, because GDI and Nod share the model. Older running gear for other vehicles is in kit.py."""
from math import cos, sin, tau

from kit import prune

NAME = "gdi_mcv"
FOLDER = "vehicles/gdi"
ART = ("vehicles/gdi_mcv_art.tres", "vehicles/nod_mcv_art.tres")
SIZE = 1024
AO_IN_COLOUR = 0.0  # shadow only in the occlusion map
BEVEL = 0.007
SHARP = 24
PARTS = ["hull", "cab", "hood", "lid", "pod", "track", "belly", "belt",
         "roller", "bumper", "glasshouse", "glass", "boom", "keel", "claw", "steel", "flood", "tail"]
PODS = ((-1.29, -.43), (-.17, .776))
JOINT = (.013, -.985, .645)


def across(b, part, rows):
    b.loft([[(x, y, z) for y, z in outline] for x, outline in rows], part)


def along(b, part, rows):
    b.loft([[(x, y, z) for x, z in reversed(outline)] for y, outline in rows], part)


def shoulder(l, r, base, eave, roof, bevel):
    return [(l, base), (r, base), (r, eave), (r-bevel, roof),
            (l+bevel, roof), (l, eave)]


def pod(b, y0, y1, out=0.0):
    """One running unit, with a folded mudguard cantilevered from the hull."""
    with b.at(loc=(out, 0, 0)):
        def circuit(d):
            return [(y0+.185+d, 0), (y1-.185-d, 0), (y1-.145-d, .023),
                    (y1-.040-d, .205), (y1-.032-d, .268), (y1-.07-d, .300),
                    (y0+.07+d, .300), (y0+.032+d, .268), (y0+.040+d, .205),
                    (y0+.145+d, .023)]
        across(b, "track", [(.489, circuit(.014)), (.508, circuit(0)),
                            (.827, circuit(0)), (.847, circuit(.014))])

        # One plain plate as the side; its lower third leans in to the ground.
        def cheek(low, inset, high):
            d = .165 - .56*low + inset
            return [(y0+d, low), (y1-d, low), (y1-.006-inset, .285),
                    (y1-.13-inset, high), (y0+.13+inset, high), (y0+.006+inset, .285)]
        across(b, "pod", [(.78, cheek(.016, 0, .335)), (.862, cheek(.016, 0, .335)),
                          (.898, cheek(.130, .004, .335))])

        def wing(x, lift, cut):
            a, c = y0+cut, y1-cut
            h = .362+lift
            return x, [(a, h-.115), (a+.115, h-.055), (c-.115, h-.055),
                       (c, h-.115), (c, h-.062), (c-.125, h),
                       (a+.125, h), (a, h-.062)]
        across(b, "lid", [wing(.474, .050, .013), wing(.59, .016, -.018),
                          wing(.875, 0, -.018), wing(.925, -.007, .012)])


def belly(b, y0, y1, x0=-.54, x1=.54):
    p = [(x0+.055, .074), (x1-.055, .074), (x1, .132), (x1, .244),
         (x0, .244), (x0, .132)]
    along(b, "belly", [(y0, p), (y1, p)])


def cab(b, back=-1.235):
    """Port sponson, raised skylight and driving position."""
    with b.at(mirror=True):
        section = shoulder(.118, .547, .122, .37, .407, .037)
        along(b, "hull", [(back, shoulder(.15, .521, .169, .321, .361, .04)),
                          (back+.09, section), (.674, section)])
        def roof(y, h):
            return y, shoulder(.141, .522, .365, .412, h, (h-.412)*.62)
        rows = [roof(back+.074, .439), roof(back+.261, .552)] if back < -.8 else [roof(back, .552)]
        along(b, "glasshouse", rows+[roof(.168, .552), roof(.319, .44)])

        wall = shoulder(.115, .567, .134, .607, .636, .029)
        end = shoulder(.136, .544, .157, .594, .619, .025)
        along(b, "cab", [(.295, end), (.333, wall), (.738, wall), (.773, end)])
        # A continuous skin from the brow to the chin. The inside pair of
        # edges drops below the cheeks to form the floor of the louvre bay.
        def prow(y, low, high, bed, w, bevel):
            l, r = .336-w, .336+w
            return y, [(l, low), (r, low), (r, high-bevel), (r-bevel, high),
                       (r-.052, high), (r-.062, bed), (l+.062, bed),
                       (l+.052, high), (l+bevel, high), (l, high-bevel)]
        along(b, "cab", [prow(.714, .15, .618, .618, .187, .03),
                         prow(.782, .15, .606, .606, .187, .03),
                         prow(.942, .15, .478, .478, .187, .019),
                         prow(1.015, .155, .462, .462, .179, .016),
                         prow(1.068, .178, .455, .358, .166, .01),
                         prow(1.267, .250, .392, .338, .156, .009),
                         prow(1.29, .250, .384, .384, .155, .009),
                         prow(1.34, .250, .368, .368, .154, .009)])
        for x in (.247, .425):
            b.box((x, 1.338, .306), (.095, .036, .056), "flood", floor=True)
        for x in (.2595, .4125):
            with b.at(loc=(x, .86, .516), rot=(-38.66, 0, 0)):
                b.box((0, 0, 0), (.139, .19, .062), "glass", floor=True, taper=.006)


def belt(b, y0=-.64):
    y, z = 1.027, .49
    cradle = [(y0+.02, .285), (.926, .285), (1.015, .391),
              (1.015, .449), (y0+.02, .449)]
    across(b, "hull", [(-.09, cradle), (.052, cradle)])
    p = [(y0, .408), (y, .408), (y, .558), (y0, .558)]
    across(b, "belt", [(-.098, p), (.087, p)])
    def drum(x, r):
        return x, [(y+r*cos(i*tau/20), z+r*sin(i*tau/20)) for i in range(20)]
    across(b, "roller", [drum(-.114, .069), drum(-.098, .088),
                         drum(.09, .088), drum(.106, .069)])
    b.tube([(-.13, y, z), (-.058, y, z)], .037, 12, "steel", cap=True)


def boom(b, ends=(1.15, 1.61, 2.125), fork=.185, back=-.315, spare=0.0):
    """Telescoping trapezoidal sections with a stepped underside. With `spare` the sections go that much further into each other, and
    hang on bones of their own ("boom", "boom 2", "boom 3"), so that they can slide out."""
    first = b.bone
    for i, end in enumerate(ends):
        if spare and i:
            b.bone = f"{first} {i+1}"
        w = (.207, .172, .137)[i]  # clearly narrower towards the tip
        h = (.185, .163, .141)[i]
        low = i*.009
        profile = [(-w, low), (w, low), (w-.073+i*.013, h), (-w+.073-i*.013, h)]
        start = back if not i else ends[i-1]-.055-spare
        along(b, "boom", [(start, profile), (end, profile)])
    tip, b.bone = b.bone, first
    for a, c, w, z in [(back+.09, ends[0]-.08, .121, -.076),
                       (ends[0]-.14, ends[1]-.11, .096, -.036)]:
        top = .05 if z < -.05 else .033
        rail = [(a, z), (c, z), (c+.075, top), (a, top)]
        across(b, "keel", [(-w, rail), (w, rail)])
    e, b.bone = ends[-1], tip
    # The plate from which the hook hangs.
    b.box((0, e+(fork-.06)/2, .033), (.26, fork+.06, .052), "boom", floor=True)


def hook(b, e=2.125):
    """The claw of the yard, drawn in: its winch and the four folded legs lie on the plate at the tip of the crane."""
    b.tube([(-.125, e+.035, .112), (.125, e+.035, .112)], .052, 10, "claw", cap=True)
    for x in (-.105, -.036, .036, .105):
        b.beam((x, e+.05, .098), (x*.92, e+.205, .086), .042, .046, "claw")
        b.beam((x*.92, e+.195, .100), (x*.80, e+.245, .012), .034, .034, "claw")


def bumper(b, l, r, y, direction):
    def rim(d):
        return [(y+direction*t, z) for t, z in
                [(-.118, .068+d), (-.025, .068+d), (-d, .093+d),
                 (-d, .191-d), (-.025, .216-d), (-.118, .216-d)]][::direction]
    across(b, "bumper", [(l, rim(.017)), (l+.025, rim(0)),
                          (r-.025, rim(0)), (r, rim(.017))])


def shape(b, variant=""):
    first_face = len(b.bm.faces)
    b.bone = "tracks"
    for a, c in PODS:
        pod(b, a, c)
        with b.at(mirror=True):
            pod(b, a, c)
    b.bone = "body"
    belly(b, -1.244, 1.015, -.492, .547)
    cab(b)
    # Loading well under the conveyor. The front coaming ends under the drum.
    deck = [(-.475, .171), (1.093, .171), (1.093, .333),
            (1.046, .378), (.81, .384), (.62, .312), (-.475, .312)]
    across(b, "hull", [(-.312, deck), (.104, deck)])
    belt(b)
    main = shoulder(.024, .612, .128, .438, .538, .063)
    along(b, "hood", [
        (-1.255, shoulder(.067, .578, .152, .299, .336, .034)),
        (-.962, main), (.792, main),
        (1.125, shoulder(.027, .612, .128, .31, .346, .029)),
        (1.15, shoulder(.038, .601, .141, .296, .33, .022))])
    bumper(b, .009, .62, 1.218, 1)
    bumper(b, -.548, -.061, -1.34, -1)
    bumper(b, .07, .588, -1.34, -1)
    for x in (-.45, -.21, .17, .50):
        b.box((x, -1.245, .262), (.085, .07, .05), "tail", floor=True)
    with b.at(loc=JOINT):
        stand = [(-.264, -.42), (.372, -.42), (.151, .035), (-.231, .035)]
        across(b, "hull", [(-.139, stand), (.139, stand)])
        b.tube([(-.155, 0, 0), (.155, 0, 0)], .079, 16, "steel", cap=True)
        with b.at(rot=(1.8, 0, 0)):
            b.bone = "crane"
            boom(b)
            hook(b)
    settle(b, first_face)
    prune(b, spare=lambda bone, part, normal: part == "cab", turns=24, ups=(10, 30, 60))


def settle(b, first=0):
    """Fixes the diagonals on twisted transitions before the exporter sees them."""
    import bmesh

    b.bm.normal_update()
    b.bm.faces.ensure_lookup_table()
    quads = [f for f in b.bm.faces[first:] if len(f.verts) == 4
             and abs((f.verts[3].co-f.verts[0].co).dot(f.normal)) + abs((f.verts[2].co-f.verts[0].co).dot(f.normal)) > .0005]
    bmesh.ops.triangulate(b.bm, faces=quads, quad_method="BEAUTY")


JOINTS = {"tracks": (None, (0, 0, 0.1)), "body": (None, (0, 0, 0.25)), "crane": ("body", JOINT)}


def idle(t):
    a = tau * t
    return {"body": ((0, 0, 0.0025 * sin(8 * a)), (0, 0.2 * sin(6 * a), 0)), "crane": ((0, 0, 0), (0.25 * sin(a), 0, 0))}


def move(t):
    """The heavy body rocks over the tracks, the beam follows late."""
    a = tau * t
    return {"body": ((0, 0, 0.007 * sin(2 * a)), (0.7 * sin(a), 0.5 * sin(2 * a + 1), 0)), "crane": ((0, 0, 0), (0.6 * sin(a - 0.7) + 0.3, 0, 0.3 * sin(2 * a))),
            "tracks": ((0, 0, 0.0025 * sin(3 * a)), (0, 0, 0))}


CLIPS = {"idle": (4.0, idle), "move": (0.8333, move)}


# --- Paint. q and n are positions and normals in the coordinates of the vehicle; `on` are its texels.

def paint_pods(t, q, n, on):
    """Treads, plain armoured sides, folded covers."""
    import materials as m
    import numpy as np
    from paint_lib import mix, noise, step, stamp, text_mask

    x, y, z = q.T
    ax = np.abs(x)
    s = on & t["track"]
    m.coat(t, s, "machinery")
    # Links: two rows of cleats, shifted by half a link, dark gaps between them.
    steep = (np.abs(n[s, 1]) > 0.4) | (np.abs(n[s, 2]) < 0.9)
    along = np.where(steep, z[s] * 1.155, y[s]) + 0.030 * (ax[s] > 0.668)
    f = np.abs((along / 0.060) % 1 - 0.5)
    face = np.abs(n[s, 0]) < 0.6
    cleat = step(0.18, 0.26, f) * face * step(0.006, 0.014, np.abs(ax[s] - 0.668))
    t.col[s] = mix(t.col[s], m.P["steel_dark"], 0.55 * cleat)
    m.darken(t, s, 12 * (1 - cleat) * face)
    t.h[s] += 0.014 * cleat
    m.smudge(t, s, "mud", 0.35 + 0.40 * step(0.40, 0.62, noise(t.p[s], 8, 4, 53)))
    m.bared(t, s, 0.6 * cleat * step(0.55, 0.66, noise(t.p[s], 14, 3, 54)))

    s = on & t["pod"]
    m.coat(t, s, "gdi_main", -4)
    s = s & (ax > 0.80) & (np.abs(n[:, 0]) > 0.6)
    u, v = y[s], z[s]
    layout = []
    for i, (a, c) in enumerate(PODS):
        k = a + (0.55, 0.36)[i] * (c - a)
        layout += [(a - 0.2, k, -9, 9, "gdi_main"), (k, c + 0.12, 0.150, 9, "gdi_light"), (k, c + 0.12, -9, 0.150, "gdi_main", -3)]
    m.plates(t, s, u, v, layout, "vehicle")
    for a, c in ((-1.05, -0.92), (0.40, 0.53)):
        m.vent(t, s, u, v, (a, c, 0.205, 0.285), 0.030, 0.025)
    letters = np.max([stamp(text_mask("CYV"), 0.5 + np.sign(x[s]) * (u - c) / 0.17, (v - 0.225) / 0.070) for c in (-0.60, 0.29)], axis=0)
    t.col[s] = mix(t.col[s], m.P["steel_light"], 0.75 * letters * step(0.36, 0.48, noise(t.p[s], 22, 3, 55)))

    s = on & t["lid"]
    m.coat(t, s, "gdi_shade")
    s = s & (n[:, 2] > 0.2)
    m.coat(t, s, "gdi_main", 0, 7)
    for i, (a, c) in enumerate(PODS):
        here = s & (y > a - 0.05) & (y < c + 0.05)
        u, v = ax[here], y[here]
        m.seam(t, here, np.minimum(np.abs(v - a - 0.128), np.abs(c - 0.128 - v)), "vehicle")
        m.raised(t, here, u, v, (0.655, 0.845, a + 0.24, a + 0.52), 6, 0.008, 0.03, rim=0.020)
        m.hatch(t, here, u, v, (0.655, 0.845, c - 0.32, c - 0.19), -5, 0.02, seams="flap")


def paint_cab(t, q, n, on):
    """Driver's side: hull, skylight, cab in the owner's colour with its nose."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = -q[:, 0], q[:, 1], q[:, 2]  # x to the outside
    s = on & t["hull"] & (x > 0.117)
    m.coat(t, s, "gdi_main")
    side = s & (np.abs(n[:, 0]) > 0.7)
    m.plates(t, side, y[side], z[side], [(-9, -0.72, -9, 9, "gdi_main"), (-0.72, -0.12, 0.25, 9, "gdi_dark"), (-0.72, -0.12, -9, 0.25, "gdi_main"), (-0.12, 9, -9, 9, "gdi_light")], "vehicle")
    m.vent(t, side, y[side], z[side], (-0.60, -0.36, 0.275, 0.350), 0.030, 0.025)
    top = s & (n[:, 2] > 0.7)
    m.plates(t, top, x[top], y[top], [(-9, 9, -9, -0.62, "gdi_dark"), (-9, 9, -0.62, 0.02, "gdi_main"), (-9, 9, 0.02, 9, "gdi_light")], "vehicle")

    s = on & t["glasshouse"]
    m.coat(t, s, "gdi_light")
    v, roof = y[s], n[s, 2] > 0.9
    up = np.where(roof, 0.5, (z[s] - 0.412) / 0.14)
    in_ = np.where(roof, np.minimum(x[s] - 0.245, 0.420 - x[s]), 1.0)
    for a, c in ((-0.98, -0.72), (-0.60, -0.34), (-0.16, 0.10)):
        pane = np.minimum(np.minimum(np.minimum(v - a, c - v), in_), np.where(roof, 1.0, np.minimum(up - 0.14, 0.88 - up) * 0.15))
        m.darken(t, s, 9 * step(-0.026, -0.020, pane))
        k = step(-0.002, 0.003, pane)
        t.col[s] = mix(t.col[s], m.P["glass"], k)
        t.rough[s] = mix(t.rough[s], np.float32(0.10), k)
        t.h[s] -= 0.006 * k
    m.seam(t, s, np.min([np.abs(v - c) for c in (-1.03, -0.66, -0.25, 0.166)], axis=0), "vehicle")
    s = on & t["glass"]
    m.coat(t, s, "glass")
    rim = np.maximum(step(0.002, 0.03, t.bend[s]), n[s, 2] < 0.6)  # a dull seal round the panes, which would glitter
    t.rough[s] = mix(t.rough[s], np.float32(0.7), rim)
    t.col[s] = mix(t.col[s], m.P["gap"], rim)

    s = on & t["cab"]
    m.coat(t, s, "team")
    side = s & (np.abs(n[:, 0]) > 0.7)
    u, v = y[side], z[side]
    m.seam(t, side, np.minimum(np.where(v > 0.24, np.abs(u - 0.755), 9), np.where((u < 0.74) & (u > 0.31), np.abs(v - 0.290), 9)), "vehicle")
    m.seam(t, side, np.where(u > 0.76, np.abs(v - 0.262 - 0.12 * (u - 0.76)), 9), "vehicle")
    for a in (0.420, 0.515, 0.610):
        m.hole(t, side, u, v, (a - 0.016, a + 0.016, 0.385, 0.535), frame=0)
    m.hatch(t, side, u, v, (0.43, 0.61, 0.165, 0.255), 4, 0.02, seams="flap")
    roof = s & (n[:, 2] > 0.9) & (z > 0.6)
    m.hatch(t, roof, x[roof], y[roof], (0.23, 0.45, 0.42, 0.64), 4, 0.03, seams="flap")
    # The bay in the nose is dark, with bars across it.
    bay = s & (n[:, 2] > 0.3) & (np.abs(x - 0.336) < 0.112) & (y > 0.985) & (y < 1.292) & (z < 0.452)
    m.coat(t, bay, "gap")
    bars = step(0.10, 0.17, np.abs((y[bay] / 0.052) % 1 - 0.5) - 0.12)
    t.col[bay] = mix(t.col[bay], m.P["steel_dark"], 0.8 * bars)
    t.h[bay] += 0.010 * bars
    under = s & (n[:, 2] < -0.25)
    m.coat(t, under, "gdi_shade")


def paint_middle(t, q, n, on):
    """Belly, loading well, conveyor, post of the crane, lamps, bumpers."""
    import materials as m
    import numpy as np
    from paint_lib import mix, step

    x, y, z = q.T
    m.coat(t, on & t["belly"], "machinery", 3)
    s = on & t["hull"] & (x > -0.117)
    m.coat(t, s, "machinery", 4)
    post = s & (z > 0.225) & (y < JOINT[1] + 0.40) & (np.abs(x - JOINT[0]) < 0.145)
    m.coat(t, post, "gdi_main")
    m.seam(t, post, z[post] - 0.45, "vehicle")
    s = on & t["belt"]
    m.coat(t, s, "rubber", 4)
    bar = step(0.16, 0.24, np.abs((y[s] / 0.070) % 1 - 0.5) - 0.12)
    m.darken(t, s, 9 - 14 * bar)
    t.h[s] += 0.008 * bar
    rail = np.abs(np.abs(x[s] + 0.0055) - 0.080) < 0.011
    t.col[s] = mix(t.col[s], m.P["steel_dark"], 0.8 * rail)
    s = on & t["roller"]
    m.coat(t, s, "steel_dark")
    m.darken(t, s, 15 * step(0.013, 0.007, np.abs(np.abs(x[s] + 0.004) - 0.060)))
    m.darken(t, s, 18 * (np.abs(n[s, 0]) > 0.6))
    m.coat(t, on & t["steel"], "steel_dark", -6)
    s = on & t["bumper"]
    m.coat(t, s, "machinery", 2)
    lip = s & (z > 0.185) & (y > 0)
    m.coat(t, lip, "steel_dark")
    front = s & (y > 0) & (n[:, 1] > 0.3) & (z < 0.200)
    m.stripes(t, front, x[front] - 0.8 * z[front], np.ones(front.sum(), np.float32), 0.165, 0.35)
    # Lamps: a dark housing with a lens in its face.
    for name, spots, half, colour, glow in (("flood", (-0.247, -0.425), (0.036, 0.019), (0.97, 0.93, 0.84), (0.62, 0.55, 0.41)),
                                            ("tail", (-0.45, -0.21, 0.17, 0.50), (0.031, 0.015), (0.52, 0.07, 0.05), (0.30, 0.035, 0.02))):
        s = on & t[name]
        m.coat(t, s, "machinery")
        u = np.min([np.abs(x[s] - c) for c in spots], axis=0) if s.any() else x[s]
        v = np.abs(z[s] - (0.306 if name == "flood" else 0.262))
        lens = step(-0.003, 0.003, np.minimum(half[0] - u, half[1] - v)) * (np.abs(n[s, 1]) > 0.7)
        # A bright middle, darker towards the rim: a lens, not a block of light.
        lit = 1 - 0.55 * step(0.3, 1.0, np.hypot(u / half[0], v / half[1]))
        t.col[s] = mix(t.col[s], np.array(colour, np.float32) * lit[:, None], lens)
        t.glow[s] = np.array(glow, np.float32) * (lens * lit)[:, None]
        t.rough[s] = mix(t.rough[s], np.float32(0.2), lens)


def paint_hood(t, q, n, on):
    """Long hood: ochre plates, its front slope in the owner's colour."""
    import materials as m
    import numpy as np

    x, y, z = q.T
    s = on & t["hood"]
    m.coat(t, s, "gdi_main")
    top = s & (n[:, 2] > 0.5)
    u, v = x[top], y[top]
    m.plates(t, top, u, v, [(-9, 9, -9, -0.92, "gdi_main", 2), (-9, 0.36, -0.92, -0.10, "gdi_main"), (0.36, 9, -0.92, -0.38, "gdi_light"), (0.36, 9, -0.38, -0.10, "gdi_dark"),
                            (-9, 9, -0.10, 0.42, "gdi_light"), (-9, 9, 0.42, 9, "gdi_main")], "vehicle")
    m.vent(t, top, u, v, (0.40, 0.53, -0.82, -0.52), 0.032, 0.026)
    m.hatch(t, top, u, v, (0.12, 0.30, -0.74, -0.44), 5, 0.03, seams="flap")
    m.raised(t, top, u, v, (0.14, 0.50, 0.02, 0.30), 6, 0.010, 0.03, rim=0.020)
    m.hole(t, top, u, v, (0.40, 0.52, 0.52, 0.66), "machinery", 0.02, 0.03)
    side = s & (np.abs(n[:, 0]) > 0.7)
    m.plates(t, side, y[side], z[side], [(-9, -0.45, -9, 9, "gdi_main"), (-0.45, 0.30, 0.285, 9, "gdi_light"), (-0.45, 0.30, -9, 0.285, "gdi_dark"), (0.30, 9, -9, 9, "gdi_main")], "vehicle")
    m.vent(t, side, y[side], z[side], (-0.30, 0.10, 0.325, 0.405), 0.030, 0.025)
    front = s & (y > 0.800)
    m.coat(t, front, "team")
    m.seam(t, s, np.where(n[s, 1] < 0.9, y[s] - 0.800, 9), "vehicle")
    slope = front & (n[:, 2] > 0.7)
    m.hatch(t, slope, x[slope], y[slope], (0.13, 0.51, 0.90, 1.05), 4, 0.03, seams="flap")
    face = front & (n[:, 1] > 0.7)
    m.seam(t, face, z[face] - 0.255, "vehicle")


def paint_boom(t, q, n, on, ends=(1.15, 1.61, 2.125), back=-0.315):
    """The beam in the owner's colour: a plain top, overlapping plates with straight joints on the flanks. q and n in its own coordinates."""
    import materials as m
    import numpy as np
    from paint_lib import step

    x, y, z = q.T
    s = on & t["boom"]
    m.coat(t, s, "team")
    v = y[s]
    at, k, gaps = back, 0, (0.170, 0.130, 0.190, 0.145, 0.160)
    joints = []
    while at < ends[-1] - 0.10:
        at += gaps[k % 5]
        k += 1
        if min(abs(at - e) for e in ends) > 0.05:
            joints.append(at)
    joints = np.array(joints)
    i = np.searchsorted(joints, v)
    ahead = joints[np.minimum(i, len(joints) - 1)] - v
    near = np.min(np.abs(v[:, None] - joints[None]), axis=1)
    level = np.abs(n[s, 0]) > 0.5  # the flanks
    m.darken(t, s, 5.0 * ((i * 0.618) % 1 - 0.5) * level)
    m.seam(t, s, np.where(level & (np.abs(n[s, 1]) < 0.7), near, 9), "vehicle")
    # Every plate lies over the next one.
    t.h[s] += 0.003 * step(0.05, 0.0, np.where(ahead > 0, ahead, 9)) * level
    for e in ends[:-1]:
        m.darken(t, s, 16 * step(0.045, 0.005, y[s] - e) * (y[s] > e))
    m.coat(t, on & t["boom"] & (np.abs(n[:, 1]) > 0.8) & (np.abs(z - 0.09) < 0.06) & (np.abs(x) < 0.12), "machinery")
    s = on & t["claw"]
    m.coat(t, s, "steel_dark", 2)
    m.darken(t, s, 14 * step(0.0, 0.05, np.abs((x[s] / 0.050) % 1 - 0.5) - 0.25) * (y[s] < ends[-1] + 0.085) * (z[s] > 0.10))
    s = on & t["keel"]
    m.coat(t, s, "machinery")
    rib = step(0.16, 0.24, np.abs((y[s] / 0.115) % 1 - 0.5) - 0.12)
    m.darken(t, s, 7 - 9 * rib)
    t.h[s] += 0.008 * rib


def turned(p, loc, rot):
    """Positions or, with loc 0, normals in the coordinates of something that was built with b.at(loc, rot)."""
    import numpy as np

    a, b, c = np.radians(rot)
    x = np.array(((1, 0, 0), (0, np.cos(a), -np.sin(a)), (0, np.sin(a), np.cos(a))))
    y = np.array(((np.cos(b), 0, np.sin(b)), (0, 1, 0), (-np.sin(b), 0, np.cos(b))))
    z = np.array(((np.cos(c), -np.sin(c), 0), (np.sin(c), np.cos(c), 0), (0, 0, 1)))
    return ((p - np.asarray(loc)) @ (z @ y @ x)).astype(np.float32)


def paint_vehicle(t, q, n, on):
    for part in (paint_pods, paint_cab, paint_middle, paint_hood):
        part(t, q, n, on)


def wear(t, on, ground=0.0):
    """Used, like the buildings, but finer; mud from below. Chips only here and there, never along a whole edge."""
    import materials as m

    paint_ = on & t["hull cab hood lid pod glasshouse boom"]
    m.flakes(t, paint_ & (t.team < 0.5), k=0.75, size=0.45)
    m.flakes(t, paint_ & (t.team > 0.5), k=0.55, size=0.45)
    m.weathered(t, paint_ & (t.team > 0.5))
    m.rubbed(t, on & t["belly keel roller bumper steel claw"])
    # Not on the thin rims of the nose and the ends of the beam, which would be all edge.
    m.chips(t, paint_ & ~(t["boom"] & (t.ao < 0.6)) & ~(t["cab"] & (t.ao < 0.75)), size=0.45)
    m.foot(t, on & t["pod belly hull hood cab bumper"], ground, 0.20, k=0.6)
    m.grime(t, on & t["hull cab hood lid pod glasshouse"], 0.5)


def paint(t, variant):
    import materials as m
    import numpy as np

    on = np.ones(len(t.p), bool)
    paint_vehicle(t, t.p, t.n, on)
    tilt = (1.8, 0, 0)
    paint_boom(t, turned(t.p, JOINT, tilt), turned(t.n, 0, tilt), on)
    wear(t, on)
    m.contact(t, on, 0.3)
    m.finish(t, ~t["flood tail"], 0.4)
