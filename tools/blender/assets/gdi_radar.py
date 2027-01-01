"""GDI Radar (GARADR), 2x2 cells. The model in the game was modelled by hand and its shape is accepted: this file only PAINTS it.

make.py must not build it (there is no shape() here; the older model built by code is in the history of this file). Source of
the meshes, bones and clips: MODEL/gdi_radar_textured.blend. Textures, in this order:
    blender -b --factory-startup --python assets/gdi_radar.py -- <work folder>       bakes maps on the accepted meshes
    python3 assets/gdi_radar.py <work folder> [body damaged dish dish_damaged]       writes base, orm, normal and emission.png
Then only the .webp files next to the models are written new (glb_webp.save); the .glb files stay byte for byte the same.

Walls and the owner's fields are painted anew from the palette. Glass, steel, lamps, masts, dome, dish and the black edges of the
wounds keep the paint they had, without the shade that was painted into it."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

NAME = "gdi_radar"
FOLDER, ART = "structures/gdi", "structures/gdi/gdi_radar_art.tres"
MODEL = os.environ.get("RADAR_MODEL", "/mnt/work2/Blender 5/ReSun/Models/GDI/gdi_radar")

try:
    import materials as m
    import materials_gdi as g
    import numpy as np
    import paint_lib
    from paint_lib import mix, noise, step
    from PIL import Image
    from scipy import ndimage
except ImportError:  # inside Blender, which only bakes
    paint_lib = None

PARTS = ["Aerial", "Annex roof", "Apron", "Battered support", "Bearing", "Cab canopy", "Cab floor", "Cabin", "Central footing", "Central spindle", "Dome cradle", "Equipment room", "Feed", "Feed horn",
         "Feed strut", "Fork", "Hub", "Leg", "Mast rail", "Mounting plate", "Pier", "Pier bed", "Probe", "Prow", "Radio head", "Radome", "Rear core", "Receiver", "Reflector", "Relay globe", "Relay horn",
         "Service link", "Signal bracket", "Station pad", "Trunnion", "Turntable", "Vault abutment", "Vaulted east wing", "West annex", "West relay housing"]
# part: material, L up or down
WALLS = {"West annex": ("gdi_main", -3), "Service link": ("gdi_main", -2), "Annex roof": ("gdi_main", 0), "Vaulted east wing": ("gdi_main", 2), "Vault abutment": ("gdi_main", -2), "Central footing": ("gdi_main", -4),
         "Pier bed": ("gdi_main", -1), "Prow": ("gdi_main", 1), "Pier": ("gdi_main", 0), "Battered support": ("gdi_light", -2), "Rear core": ("gdi_dark", 0), "Cab floor": ("gdi_light", -1), "Cab canopy": ("gdi_light", 1),
         "Equipment room": ("gdi_main", 0), "Mounting plate": ("gdi_main", 1), "Mast rail": ("gdi_main", 1), "Signal bracket": ("gdi_dark", 2), "Station pad": ("gdi_main", -3), "West relay housing": ("gdi_main", 0),
         "Radio head": ("gdi_main", 1), "Turntable": ("gdi_main", 1), "Trunnion": ("gdi_main", 0)}


class Radar(paint_lib.Painter if paint_lib else object):
    def __getitem__(self, names):
        """Parts whose names have blanks, the longest first."""
        ids = []
        for part in sorted(PARTS, key=len, reverse=True):
            if part in names:
                ids.append(self.ids[part])
                names = names.replace(part, "")
        assert not names.strip(), names
        return np.isin(self.part, ids)


def picture(variant, kind):
    """A texture of the accepted model as it was before this paint."""
    file = f'{MODEL}/textures_2k/{variant or "body"}/{kind}.png'
    return np.asarray(Image.open(file).convert("RGBA").resize((2048, 2048), Image.Resampling.BICUBIC), np.float32)[::-1] / 255


def merged(variant, work):
    """Maps of the model; the body's texture also serves the parts that only the buildup has."""
    a = dict(np.load(f'{work}/maps/gdi_radar{"_" + variant if variant else ""}/maps.npz'))
    if not variant:
        b = np.load(f'{work}/maps/gdi_radar_buildup/maps.npz')
        extra = (b["part"] > 0) & (a["part"] == 0)
        for k in a:
            a[k][extra] = b[k][extra]
    return a


def paint(variant, out):
    folder = f'{out}/{variant or "body"}'
    os.makedirs(folder, exist_ok=True)
    np.savez(folder + "/maps.npz", **merged(variant, out))
    t = Radar(folder, PARTS)
    old, orm, nrm = (picture(variant, kind) for kind in ("base", "orm", "normal"))
    glow = picture(variant, "emission")[t.on][:, :3]
    c, ao = old[t.on][:, :3], orm[t.on][:, 0]
    lift = 1 / (0.30 + 0.70 * ao)[:, None] ** 0.45  # the present colour has the shade painted in, the game adds it again
    # The buildup packs its dish into the body atlas. Use the same treatment
    # for the feed and hub on both sides of the transition.
    dish = t["Feed horn Feed strut Fork Hub Probe Reflector Trunnion Turntable"]
    lift[dish] = np.minimum(lift[dish], 1.12)
    # What lies under the drawn joints.
    clean = np.dstack([ndimage.grey_closing(old[..., i], size=(13, 13)) for i in range(3)])[t.on]
    team = ndimage.grey_closing(2 - 2 * old[..., 3], size=(13, 13))[t.on] if old[..., 3].min() < 0.9 else np.zeros(len(ao), np.float32)
    high = clean.max(1)
    ochre = (high - clean.min(1)) / np.maximum(high, 0.02) > 0.24
    x, y, z = t.p.T
    n = t.n
    t.part[t["Annex roof"] & (z > 0.82)] = t.ids["Station pad"]  # its underside is the nearest of the two
    wall = np.zeros(len(x), bool)
    for part in WALLS:
        wall |= t[part]
    wall &= (ochre | t["Station pad"] & (high > 0.10)) & (team < 0.5) & (c[:, 2] < c[:, 0] * 1.05)
    wall &= ~(t["West relay housing"] & (z > 1.02))  # the thin aerials
    boxes = t["Annex roof Service link"]
    ours = (team >= 0.5) & t["Annex roof Service link West annex Vaulted east wing Central footing Prow"] | boxes  # up to the edge: no dark line round it
    wall &= ~ours
    if not variant:
        # The radome, its legs and the adjoining buildings arrive later.
        bare = ((t["Station pad"] & (n[:, 2] > 0.75))
                | (t["Central footing"] & ((n[:, 0] > 0.7) | (n[:, 1] < -0.7)))
                | (t["West annex"] & (n[:, 0] > 0.7)))
        # finish() also finds nearby creases on the feet. Keep their ink off
        # the deck until the radome has risen and the legs actually touch.
        feet = t["Leg"] & (z < 0.34)
        g.quiet(t, bare | feet)
        t.edge[bare | feet] = 0
        pad = t["Station pad"] & (n[:, 2] > 0.98) & (z < 0.30)
        rows, cols = np.nonzero(t.on)
        t.tan[rows[pad], cols[pad]] = (0, 0, 1)
        wall |= bare & ~ours
    for i, (part, (kind, tone)) in enumerate(WALLS.items()):
        m.coat(t, wall & t[part], kind, tone, i + 1)
    if not variant.startswith("dish"):
        layout(t, wall, x, y, z, n)
    m.coat(t, ours, "team", 6)
    seams(t, ours, x, y, z, n)
    paint_ = wall | ours
    if ours.any():
        g.hull_wear(t, ours, 404, step(0.6, 0.2, z[ours]).astype(np.float32), 0.35)
        m.weathered(t, ours, 0.06)
    g.hull_light(t, wall, 0.45, 401)
    g.pitted(t, wall, 402, 0.55)
    g.hull_wear(t, wall, 403, step(1.0, 0.2, z[wall]).astype(np.float32), 0.42)
    m.flakes(t, wall, "used", size=0.7)
    wing = t["Vaulted east wing"]
    m.chips(t, wall & (noise(t.p, 1.6, 3, 405) > np.where(wing, 0.56, 0.48)), size=0.6)
    g.nicks(t, paint_, 406)
    foot = wall & (np.abs(n[:, 2]) < 0.6) & (z < 0.9)
    m.foot(t, foot, 0.04, 0.34, k=0.55)
    m.grime(t, wall, 0.55)
    m.contact(t, paint_, 0.28)
    m.finish(t, paint_, 0.7)
    t.metal[paint_] = np.minimum(t.metal[paint_], 0.3)
    if not variant.startswith("dish"):
        features(t, wall, x, y, z, n)
    # The rest keeps its paint, freed from the shade that was painted in.
    rest = ~paint_
    t.col[rest] = np.clip(c[rest] * lift[rest], 0, 1)
    t.rough[rest], t.metal[rest] = orm[t.on][rest, 1], orm[t.on][rest, 2]
    t.team[rest] = np.clip(2 - 2 * old[t.on][rest, 3], 0, 1)
    t.glow[:] = glow
    m.darken(t, rest & t["Hub"], 9)
    reflector(t, rest & t["Reflector"])
    if variant == "damaged":
        rest = np.maximum(rest, burnt(t, paint_, high * lift[:, 0], c * lift, old[..., :3].max(-1)))
    # Store every master at 2K. The game uses half-resolution maps for the dish.
    t.save(2048, 0.0)
    # Bumps of what was kept stay as they were.
    full = np.zeros(t.on.shape, np.float32)
    full[t.on] = rest
    full = ndimage.gaussian_filter(full, 1.0)[::-1, :, None]
    new = np.asarray(Image.open(folder + "/normal.png").convert("RGB"), np.float32)
    was = nrm[::-1, :, :3] * 255
    # A nearly flat grain on the dish turns into a net of 4 x 4 blocks when the game compresses it.
    calm = (np.abs(was[..., :2] - 127.5).max(-1, keepdims=True) < 9)
    was = np.where(calm, np.array((128, 128, 255), np.float32), was)
    Image.fromarray(np.clip(new * (1 - full) + was * full + 0.5, 0, 255).astype(np.uint8)).save(folder + "/normal.png")
    os.remove(folder + "/maps.npz")
    if variant.startswith("dish"):
        master = f"{out}/masters/{variant}"
        os.makedirs(master, exist_ok=True)
        for key in ("base", "orm", "normal", "emission"):
            path = f"{master}/{key}.png"
            os.replace(f"{folder}/{key}.png", path)
            # Average the mask separately from colour, as in Painter.save.
            a = np.asarray(Image.open(path), np.float32)
            small = a.reshape(1024, 2, 1024, 2, -1).mean((1, 3))
            Image.fromarray((small + 0.5).astype(np.uint8)).save(f"{folder}/{key}.png")


def reflector(t, sel):
    """The dish keeps its ribs and its colour; new is that it is matt, with pale worn fields and brown stains as on the sprite."""
    if not sel.any():
        return
    p = t.p[sel]
    ribs = step(0.16, 0.24, t.col[sel].max(1))
    pale = step(0.55, 0.66, noise(p, (1.7, 1.7, 1.7), 5, 411))
    stain = step(0.50, 0.65, noise(p, (2.6, 2.6, 2.6), 5, 412))
    m.darken(t, sel, ribs * (2 - 7 * pale + 9 * stain))
    m.retint(t, sel, strong=0.80, w=ribs)
    m.smudge(t, sel, "gdi_brown", 0.28 * ribs * stain)
    w, much = g.spots(t, sel, 500, (0.006, 0.018), 413, 0.7)
    m.darken(t, sel, 14 * w * much)
    t.rough[sel], t.metal[sel] = np.maximum(t.rough[sel], 0.72), np.minimum(t.metal[sel], 0.05)


def faces(t, sel, n):
    return sel & (np.abs(n[:, 1]) > 0.75), sel & (np.abs(n[:, 0]) > 0.75), sel & (n[:, 2] > 0.75)


def layout(t, wall, x, y, z, n):
    """Few joints, where the building would be put together; they never cross."""
    front, side, top = faces(t, wall, n)
    s = top & t["Cab canopy"]
    m.plates(t, s, x[s], y[s], [(-9, 0.02, -9, 9, "gdi_light", -5), (0.02, 9, -9, -0.42, "gdi_light", -10), (0.02, 9, -0.42, 9, "gdi_light", -7)], "roof")
    s = wall & t["Cab canopy"] & ~top
    m.seam(t, s, np.where(np.abs(n[s, 1]) > np.abs(n[s, 0]), np.minimum(np.abs(x[s] + 0.52), np.abs(x[s] - 0.34)), np.abs(y[s] + 0.42)))
    s = (front | side) & t["Pier"]
    m.seam(t, s, np.where(n[s, 0] > 0.75, 9, z[s] - 1.10))
    s = wall & t["Battered support"] & (n[:, 2] < 0.75)
    m.seam(t, s, np.where(np.abs(n[s, 1]) > np.abs(n[s, 0]), z[s] - 1.86, z[s] - 1.60))
    s = side & t["Vaulted east wing"]
    m.seam(t, s, z[s] - 0.44)
    s = front & t["Vaulted east wing"]
    m.plates(t, s, x[s], z[s], [(-9, 1.27, -9, 9, "gdi_main", 0), (1.27, 9, -9, 9, "gdi_main", 3)])
    s = top & t["Vaulted east wing"]
    m.plates(t, s, x[s], y[s], [(-9, 1.265, -9, 0.30, "gdi_main", 3), (-9, 1.265, 0.30, 9, "gdi_main", 0), (1.265, 9, -9, 9, "gdi_light", -4)], "roof")
    s = top & t["Station pad"]
    m.plates(t, s, x[s], y[s], [(-9, 1.10, -9, 9, "gdi_main", -3), (1.10, 9, -9, -1.10, "gdi_main", -6), (1.10, 9, -1.10, 9, "gdi_main", -1)], "roof")
    s = (front | side) & t["Station pad"]
    m.seam(t, s, np.where(np.abs(n[s, 1]) > 0.75, x[s] - 0.92, y[s] + 1.42))
    s = front & t["West annex"]
    m.seam(t, s, np.where(z[s] < 0.46, np.minimum(np.abs(x[s] + 0.66), np.abs(x[s] + 1.72)), 9))
    s = side & t["West annex"]
    m.seam(t, s, y[s] + 1.22)
    s = top & t["Pier bed Central footing"]
    m.plates(t, s, x[s], y[s], [(-9, -0.55, -9, 9, "gdi_main", -2), (-0.55, 9, -9, 0.70, "gdi_main", 1), (-0.55, 9, 0.70, 9, "gdi_main", -4)], "roof")
    s = wall & t["Prow"]
    m.seam(t, s, np.where(np.abs(n[s, 2]) < 0.9, x[s] - 0.10, 9))
    s = (front | side) & t["Equipment room"]
    m.seam(t, s, np.where(np.abs(n[s, 0]) > 0.75, y[s] - 0.62, x[s] + 0.10))
    s = top & t["Mounting plate Mast rail Equipment room"]
    m.seam(t, s, np.where(x[s] < -0.85, y[s] - 0.62, 9), "roof")


def seams(t, ours, x, y, z, n):
    front, side, top = faces(t, ours, n)
    s = top & t["Annex roof West annex"]
    m.seam(t, s, np.minimum(np.abs(x[s] + 1.02), np.where(x[s] < -1.02, np.abs(y[s] + 1.34), 9)), "roof")
    s = top & t["Service link"]
    m.seam(t, s, y[s] + 1.30, "roof")
    s = front & t["Service link"]
    m.hatch(t, s, x[s], z[s], (-0.24, 0.10, 0.10, 0.32), 3, 0.03)


def features(t, wall, x, y, z, n):
    """Openings, drawn once more in the shared way at the places they have always had."""
    front, side, top = faces(t, wall, n)
    s = front & t["West annex"]
    m.vent(t, s, x[s], z[s], (-1.60, -0.76, 0.10, 0.42), 0.040, 0.036)
    s = side & t["Pier"] & (x > 0.5)
    m.vent(t, s, y[s], z[s], (-0.21, 0.01, 1.07, 1.22), 0.030, 0.026)
    s = top & t["Cab canopy"]
    m.vent(t, s, x[s], y[s], (0.12, 0.40, -0.66, -0.40), 0.036, 0.034)
    s = top & t["Vaulted east wing"]
    m.vent(t, s, x[s], y[s], (1.33, 1.56, 0.09, 0.44), 0.040, 0.036)
    s = wall & t["Prow"] & (y < -0.4)
    rail = step(0.012, 0.006, np.abs(np.abs(x[s] + 0.175) - 0.065))
    rung = step(0.012, 0.006, np.abs((z[s] / 0.052) % 1 - 0.5) * 0.052) * (np.abs(x[s] + 0.175) < 0.065)
    on = np.maximum(rail, rung) * (z[s] > 0.44) * (z[s] < 0.80)
    m.darken(t, s, 24 * on)
    t.h[s] += 0.008 * on


def burnt(t, sel, high, was, raw):
    """The wounds of the damaged model keep the paint they have: black, and brown towards their borders."""
    p, part = t.p[sel], t.part[sel]
    usual = np.ones(len(high), np.float32)
    for i in np.unique(part):
        here = sel & (t.part == i)
        usual[here] = np.median(high[here])
    full = np.zeros(t.on.shape, np.float32)
    full[t.on] = np.where(sel, step(0.72, 0.42, high / usual), 0)
    # The hole in the prow is slatted: without its slats and without the thin joints.
    prow = np.zeros(t.on.shape, bool)
    prow[t.on] = sel & t["Prow"] & (np.linalg.norm((t.p - (-0.12, -0.85, 0.66)) / (0.34, 0.6, 0.15), axis=1) < 1)
    hole = ndimage.binary_closing((ndimage.grey_closing(raw, size=(6, 6)) < 0.16) & prow, iterations=7) & prow
    full = np.maximum(full, ndimage.binary_dilation(hole, iterations=3))
    w = np.clip(ndimage.gaussian_filter(full, 2.0)[t.on] * 1.2, 0, 1)
    near = np.minimum.reduce([np.linalg.norm((t.p - c) / r, axis=1) for c, r in (((-1.55, -1.60, 0.55), 0.60), ((-0.08, -1.45, 0.25), 0.60), ((-0.10, -0.85, 0.65), 0.36), ((0.32, -0.90, 2.50), 0.75), ((0.72, -0.10, 1.50), 0.70), ((1.20, -0.08, 0.80), 0.55))])
    w = (w * step(1.0, 0.8, near))[sel]
    t.col[sel] = mix(t.col[sel], was[sel] * 0.9, w)
    t.team[sel] *= 1 - step(0.4, 0.9, w)
    t.rough[sel] = mix(t.rough[sel], np.float32(0.85), w)
    m.darken(t, sel, 9 * step(1.05, 0.55, near[sel] + 0.5 * (noise(p, 4, 4, 407) - 0.5)) * (1 - w))
    all_ = np.zeros(len(high), np.float32)
    all_[sel] = w
    return all_


def bake(work, size=2048):
    """In Blender: the maps for the painter from the accepted model with its own UV map. Nothing is unwrapped, changed or saved.
    The names of the parts come from the clay model that the accepted one was made from: the nearest surface counts."""
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    import asset_lib

    bpy.ops.wm.open_mainfile(filepath=MODEL + "/gdi_radar_game_clay.blend")
    clay = []
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name != "Backdrop":
            clay.append((o.name.split(".")[0], [tuple(o.matrix_world @ v.co) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]))
    trees = [(PARTS.index(name) + 1, BVHTree.FromPolygons(v, f)) for name, v, f in clay]
    bpy.ops.wm.open_mainfile(filepath=MODEL + "/gdi_radar_textured.blend")
    for o in bpy.data.objects:
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"
    for name in ("gdi_radar", "gdi_radar_buildup", "gdi_radar_damaged", "gdi_radar_dish", "gdi_radar_dish_damaged"):
        source = bpy.data.objects[name]
        o = source.copy()
        o.data = source.data.copy()
        o.modifiers.clear()
        o.parent, o.matrix_world = None, source.matrix_world
        bpy.context.scene.collection.objects.link(o)
        for other in bpy.data.objects:
            other.hide_render = other is not o and other.type == "MESH"
        ids = []
        for p in o.data.polygons:
            at = [o.matrix_world @ Vector(p.center)] + [o.matrix_world @ o.data.vertices[i].co.lerp(p.center, 0.3) for i in p.vertices]
            ids.append(min((sum(tree.find_nearest(q)[3] for q in at), i) for i, tree in trees)[1])
        o.data.attributes.new("part", "INT", "FACE").data.foreach_set("value", ids)
        o.data.uv_layers.active_index = 0
        o.data.uv_layers[0].active_render = True
        os.makedirs(f'{work}/maps/{name}', exist_ok=True)
        asset_lib.bake_maps(o, size, f'{work}/maps/{name}/maps.npz', bevel=0.012, ground=True)
        bpy.data.objects.remove(o)


if __name__ == "__main__":
    if "--" in sys.argv:
        bake(sys.argv[sys.argv.index("--") + 1])
    else:
        for v in sys.argv[2:] or ("body", "damaged", "dish", "dish_damaged"):
            paint("" if v == "body" else v, sys.argv[1])
