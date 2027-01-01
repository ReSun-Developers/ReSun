"""Texture painting from baked maps (run with Python 3, numpy, scipy and Pillow)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree

_LATTICE = np.random.default_rng(7).random((64, 64, 64)).astype(np.float32)


def noise(p, freq, octaves=4, seed=0):
    """Smooth 3D noise in 0..1; freq is a number or one per axis, in features per metre."""
    out, amp, total = 0.0, 1.0, 0.0
    q = p * np.asarray(freq, np.float32) + seed * 17.3
    for _ in range(octaves):
        i = np.floor(q)
        f = q - i
        f = f * f * (3 - 2 * f)
        i = i.astype(np.int32) & 63
        j = (i + 1) & 63
        v = 0.0
        for cx, wx in ((i[:, 0], 1 - f[:, 0]), (j[:, 0], f[:, 0])):
            for cy, wy in ((i[:, 1], 1 - f[:, 1]), (j[:, 1], f[:, 1])):
                v = v + wx * wy * (_LATTICE[cx, cy, i[:, 2]] * (1 - f[:, 2]) + _LATTICE[cx, cy, j[:, 2]] * f[:, 2])
        out = out + amp * v
        total += amp
        amp *= 0.5
        q = q * 2.03 + 5.1
    return out / total


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def line(x, period, width):
    """1 on lines of the given width repeating every period, with soft sides."""
    d = np.abs((x / period + 0.5) % 1 - 0.5) * period
    return 1 - step(width * 0.5, width, d)


def rgb(r, g, b):
    return np.array((r, g, b), np.float32) / 255


def mix(a, b, t):
    """Blends colours, or one value per texel, with one weight per texel."""
    if np.ndim(t) and np.shape(a) != np.shape(t):
        t = t[:, None]
    return a + (b - a) * t


def text_mask(text, height=256):
    font = ImageFont.truetype("DejaVuSansCondensed-Bold.ttf", height)
    box = font.getbbox(text)
    img = Image.new("L", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(img).text((-box[0], -box[1]), text, fill=255, font=font)
    return np.asarray(img, np.float32) / 255


# Outlines of the two official emblems (0 to 100, y down), redrawn as polygons after Westwood's press kit.
GDI_LIGHT = (
    (
        (69.9, 82.3), (70.2, 83), (75, 86.4), (79.1, 83.7), (72.9, 79.8), (70.7, 81.2),
    ),
    (
        (19.3, 81.5), (31.8, 90.7), (34.5, 88.1), (35.4, 88), (38.1, 89.7), (45.5, 91.9), (51.4, 92.6), (56.1, 92.6),
        (61.8, 91.9), (65.9, 91), (72.6, 88.3), (72.5, 87.9), (65, 82.9), (63.7, 80.6), (53.2, 76.4), (52, 76.5),
        (40.8, 81.4), (31.7, 89.6), (30.6, 89.2), (29.6, 88.1), (29.7, 87.6), (37.1, 81.8), (37.7, 81), (37.1, 81),
        (28.6, 87.2), (27.9, 87.2), (26, 86), (25.6, 85.2), (35.5, 79.6), (36.2, 78.8), (24.8, 84.5), (24.2, 84.5),
        (21.7, 83), (20.6, 81.8), (21.1, 81.4), (34.5, 76.9), (34.8, 76.4),
    ),
    (
        (12.8, 55.6), (12.6, 58.3), (14.2, 65.5), (17.1, 72.1), (20.1, 75.6), (19.7, 76.2), (15.1, 77.9), (14.8, 78.4),
        (16.3, 79.4), (16.7, 78.3), (28.9, 74.8), (32.4, 73.4), (33.2, 71.9), (28.3, 68), (27.7, 66.8), (26.7, 66.7),
        (13.6, 55.9),
    ),
    (
        (19.3, 33.1), (17.1, 35.8), (16.3, 38.5), (16.5, 39.1), (32.9, 52.4), (30.1, 40.6), (20.1, 33.3),
    ),
    (
        (31.3, 9), (33.1, 10.8), (33.1, 11.6), (34, 11.6), (39.5, 16.3), (41.2, 18.2), (41.2, 19), (39.7, 21.7),
        (38.7, 22.1), (30.6, 17.5), (37.7, 23.8), (37.1, 26.5), (38.1, 30.2), (37.4, 30.6), (32, 27.4), (31.4, 27.4),
        (39.5, 35.9), (40.9, 42.4), (40.1, 42.8), (36.6, 41), (35.9, 41), (41.7, 45.7), (45.6, 61), (42, 63.6),
        (40.5, 63.6), (15, 42.5), (14.3, 43.2), (13, 46.8), (12.6, 50.2), (13.2, 51.7), (35.8, 69.8), (42.6, 65.3),
        (43.9, 65.2), (44.5, 64), (47.1, 62.2), (39.3, 26.5), (39.3, 25), (41.3, 21.2), (42.2, 20.6), (59.5, 49),
        (59.9, 49.3), (61, 48.3), (57.5, 41.4), (57.9, 40.6), (82.7, 59.1), (84.8, 62.1), (85, 64.4), (86.4, 66.1),
        (86.4, 69), (84.9, 69.9), (84.2, 69.9), (83.7, 69.1), (83.5, 67.5), (82.2, 66.5), (82.3, 68.8), (81.8, 69.2),
        (78.9, 66.1), (77.7, 66.1), (71.5, 63.7), (68.8, 63.2), (64.2, 64.6), (63.4, 65.5), (62.9, 65.5), (62.6, 66.7),
        (59.5, 70.7), (59.4, 71.4), (63.7, 74.9), (64.9, 75.4), (73.7, 76.8), (80.8, 82.3), (82.9, 81.4), (88, 75.7),
        (91.2, 70.4), (93.5, 64.8), (95, 57.9), (95.1, 51.3), (93.9, 44.3), (92, 38.9), (88.3, 32.3), (84.8, 28.1),
        (80, 23.8), (75, 20.5), (70.3, 18.2), (64.5, 16.3), (57.2, 15.1), (50.3, 15.1), (42.8, 16.2),
    ),
)
NOD_FRAME = (
    (34.7, 8.1), (65.2, 8.1), (99.9, 65.6), (83, 91.9), (17.1, 91.9), (0.1, 65.6),
)
NOD_INNER = (
    (37, 11.9), (62.8, 11.9), (94.1, 65.6), (81.2, 86), (18.7, 86), (5.7, 65.6),
)
NOD_TAIL = (
    (53.4, 21.7), (48.8, 21.8), (46.4, 23.1), (40.2, 23.5), (36.1, 24.9), (33.9, 26.5), (33.2, 27.9), (32.8, 31.6),
    (30.1, 33.9), (28.7, 37.4), (27.8, 46.2), (28.1, 49.1), (30.3, 51.2), (32.7, 51.9), (34.9, 54.8), (36.1, 57.8),
    (36.1, 59.7), (34.9, 63.7), (37.7, 60.1), (37.3, 58.9), (38, 58.2), (38, 56.8), (35.3, 46.8), (33.4, 43.9),
    (37.3, 37.8), (37.4, 34.5), (36.9, 33.1), (37.9, 32.5), (39.2, 35.5), (41.1, 35.6), (45.7, 33.3), (46, 32),
    (47.2, 32), (49.6, 30.1), (49.8, 32.8), (51.8, 34.1), (59.4, 35.8), (60.1, 35.3), (59.3, 33.7), (61.7, 32.2),
    (62.5, 33.3), (61.5, 35.6), (62.5, 35.7), (62.8, 36.4), (60.9, 38.2), (61.9, 40.4), (63.3, 40.4), (62.5, 41.8),
    (65.1, 44.4), (69.4, 47), (70.4, 46.6), (71, 47.8), (70.8, 48.6), (69.4, 49), (66.2, 48.7), (65.5, 49.9),
    (65.1, 53.1), (66.3, 53.5), (66.7, 54.4), (65.2, 54.6), (65.3, 56.2), (67.5, 63), (66.7, 63.4), (63.8, 61.4),
    (63, 60.1), (59.7, 61.7), (55.3, 67), (52.4, 74.1), (50.6, 72.8), (48.8, 68.9), (45.4, 69.3), (40.3, 72.4),
    (36.3, 76.1), (34.6, 78.8), (34.7, 80.2), (35.6, 81.6), (35.6, 80.4), (37.3, 78), (38.1, 78.4), (37.4, 79.5),
    (37.5, 81.5), (36.3, 82.1), (37.8, 84.4), (43.8, 84.8), (45.3, 84.1), (46.3, 84.6), (52.1, 83.3), (54.9, 81.7),
    (57, 79.2), (58.8, 77.9), (64.1, 76.5), (69.2, 73.5), (73.4, 68.6), (74.7, 63), (77.8, 56.1), (78.3, 48.8),
    (76.8, 44.6), (75.8, 43.3), (75.5, 40.6), (73.7, 36.1), (71.1, 35.8), (70.9, 34.2), (72.7, 34), (72.1, 32.8),
    (69.5, 30.5), (68.5, 30.5), (65.8, 28.7), (64.8, 28.6), (64.4, 29.6), (62.9, 30), (62.6, 29.2), (63.5, 27.9),
    (57.1, 23.1),
)


def _filled(size, *polygons):
    """Mask of polygons with coordinates from 0 to 100; (points, 0) cuts out."""
    k, img = size / 100, Image.new("L", (size, size))
    d = ImageDraw.Draw(img)
    for points, value in polygons:
        d.polygon([(x * k, y * k) for x, y in points], fill=value)
    return np.asarray(img, np.float32) / 255


def nod_emblem(size=512):
    """The Brotherhood's sign: frame and scorpion's tail (1, red or team colour) on black (0). Wider than high: 100 x 84,
    centred in a square, so stamp it into a square. On light paint first darken nod_shield(), which is the whole sign."""
    return _filled(size, (NOD_FRAME, 255), (NOD_INNER, 0), (NOD_TAIL, 255))


def nod_shield(size=512):
    return _filled(size, (NOD_FRAME, 255))


def gdi_emblem(size=512):
    """GDI's sign: the light fields (1) round the eagle (0). Paint gdi_disc() in dark or gold first, then these light."""
    return _filled(size, *((p, 255) for p in GDI_LIGHT))


def gdi_disc(size=512):
    a = (np.arange(size) + 0.5) / size - 0.5
    return (np.hypot(a[None], a[:, None]) < 0.498).astype(np.float32)


def stamp(mask, u, v):
    """Reads a picture at u (0..1 left to right) and v (0..1 bottom to top); 0 outside."""
    h, w = mask.shape
    return ndimage.map_coordinates(mask, [(1 - v) * h, u * w], order=1, cval=0.0)


BARE = rgb(120, 116, 108)
RUST = rgb(112, 62, 30)


def around(p, cx, cy):
    """Angle in degrees, radius, and a point for noise that runs in vertical streaks."""
    a = np.arctan2(p[:, 1] - cy, p[:, 0] - cx)
    r = np.hypot(p[:, 0] - cx, p[:, 1] - cy)
    return np.degrees(a), r, np.stack([np.cos(a), np.sin(a), p[:, 2] * 0.12], 1).astype(np.float32)


def turn(a, b):
    return (a - b + 180) % 360 - 180


def metal(t, sel, colour, wear=1.0, rough=0.5, metallic=0.5):
    p = t.p[sel]
    big, fine = noise(p, 3.0, 4, 1), noise(p, 22.0, 3, 2)
    c = mix(colour * 0.80, colour * 1.12, big)
    c = mix(c, colour * 1.5, 0.75 * wear * t.edge[sel] * step(0.35, 0.6, fine))
    c = mix(c, colour * 0.45, 0.6 * step(0.5, 0.15, t.ao[sel]))
    t.col[sel] = c * (0.92 + 0.16 * fine[:, None])
    t.rough[sel] = rough + 0.25 * (big - 0.5)
    t.metal[sel] = metallic
    t.h[sel] += 0.0015 * fine


def armour(t, sel, colour, wear=1.0, dirt=1.0, scale=1.0):
    """Painted plate that has seen the field: faded patches, runs of dirt, scratches and bare edges.
    scale: 1 for units of about two metres, smaller numbers for coarser wear on bigger things."""
    p = t.p[sel]
    big, mid, fine = noise(p, 3.5 * scale, 4, 21), noise(p, 13 * scale, 3, 22), noise(p, 46 * scale, 3, 23)
    run = noise(p, (17 * scale, 17 * scale, 2.6 * scale), 4, 24)
    c = mix(colour * 0.78, colour * 1.14, big)
    c = mix(c, colour * np.array((0.62, 0.56, 0.52), np.float32), 0.55 * dirt * step(0.52, 0.72, run))
    c = mix(c, colour * 0.42, 0.55 * step(0.62, 0.12, t.ao[sel]))
    # Edges first lose their gloss, then the paint; larger chips in a few places.
    edge = t.edge[sel] * step(0.30, 0.60, mid)
    c = mix(c, np.minimum(colour * 1.45, 1), 0.55 * wear * edge)
    chip = np.maximum(step(0.74, 0.79, fine * 0.55 + 0.45 * t.edge[sel] * wear), step(0.76, 0.79, mid) * wear)
    c = mix(c, rgb(86, 74, 62), 0.85 * chip)
    t.col[sel] = c * (0.93 + 0.14 * fine[:, None])
    t.rough[sel] = 0.58 + 0.28 * (big - 0.5) + 0.1 * dirt * step(0.52, 0.72, run)
    t.metal[sel] = 0.55 * chip
    t.h[sel] += 0.0008 * mid - 0.0015 * chip


def team_paint(t, sel, shade, chips=0.62):
    """Light neutral paint that takes the owner's colour; chipped to bare metal on the edges."""
    p = t.p[sel]
    big, fine = noise(p, 4.0, 4, 3), noise(p, 26.0, 3, 4)
    v = shade * (0.80 + 0.28 * big) * (0.55 + 0.45 * step(0.1, 0.6, t.ao[sel]))
    c = np.repeat(v[:, None], 3, 1)
    chip = step(chips, chips + 0.05, fine * 0.75 + 0.35 * t.edge[sel])
    seam = step(chips - 0.06, chips, fine * 0.75 + 0.35 * t.edge[sel])
    c = mix(c, c * 0.45, seam)
    c = mix(c, BARE * 0.8, chip)
    t.col[sel], t.team[sel] = c, 1 - chip
    t.rough[sel] = 0.62 + 0.2 * (big - 0.5)
    t.metal[sel] = 0.6 * chip
    t.h[sel] -= 0.002 * chip


def grade(t, shift, saturation, brightness, spare=""):
    """Shifts the ochre and mustard paint of a finished painting. shift: hue in degrees (positive: less red, more yellow);
    saturation and brightness: factors; all on the sRGB values as they stand in the texture. Set by GRADE in the asset
    file. Leaves alone: team colour, glow, grey steel, glass, reds and greens; it fades in softly between them and the
    paint. spare: names of parts to leave out altogether, such as cloth, tyres or earth."""
    c = t.col
    high, low = c.max(1), c.min(1)
    span = np.maximum(high - low, 1e-6)
    hue = np.where((c[:, 0] >= c[:, 1]) & (c[:, 1] >= c[:, 2]), 60 * (c[:, 1] - c[:, 2]) / span, -1.0)
    sat = span / np.maximum(high, 1e-6)
    w = step(10, 20, hue) * step(60, 50, hue) * step(0.10, 0.26, sat)
    w = w * (1 - np.clip(t.team, 0, 1)) * step(0.15, 0.02, t.glow.max(1))
    if spare:
        w[t[spare]] = 0
    on = w > 0
    w, hue, sat, high = w[on], hue[on], sat[on], high[on]
    # What is yellow already, like warning stripes, moves less, so that nothing turns green.
    hue = hue + shift * w * step(60, 42, hue)
    sat = np.clip(sat * (1 + (saturation - 1) * w), 0, 1)
    high = high * (1 + (brightness - 1) * w)
    low = high * (1 - sat)
    t.col[on] = np.stack([high, low + (high - low) * np.clip(hue, 0, 60) / 60, low], 1)


def fractures(p):
    """Straight, branching breaks: the borders between random cells, wide where they start."""
    rng = np.random.default_rng(31)
    out = np.zeros(len(p))
    q = p + 0.05 * np.stack([noise(p, 6, 3, 36 + i) - 0.5 for i in range(3)], 1)
    for count, width in ((420, 0.016), (1500, 0.007)):
        seeds = rng.uniform((-2, -2, -0.2), (2, 2, 3), (count, 3))
        d, _ = cKDTree(seeds).query(q, k=2, workers=8)
        w = width * (0.35 + 1.3 * noise(p, 2.5, 2, 40 + count))
        out = np.maximum(out, step(w, w * 0.3, d[:, 1] - d[:, 0]))
    return out


class Painter:
    def __init__(self, folder, parts):
        self.folder = folder
        m = np.load(f"{folder}/maps.npz")
        self.size = m["part"].shape[0]
        self.on = m["part"] > 0
        self.part = m["part"][self.on]
        self.ids = {n: i + 1 for i, n in enumerate(parts)}
        self.p = m["pos"][self.on].astype(np.float32)
        self.n = m["nrm"][self.on]
        self.ao = np.clip(m["ao"][self.on], 0, 1)
        self.tan = m["tan"] * 2 - 1
        rounded = m["obj"][self.on] * 2 - 1
        bend = 1 - np.sum(rounded * self.n, axis=1) / np.maximum(np.linalg.norm(rounded, axis=1), 1e-6)
        # Outer edges, where paint wears off.
        self.bend = np.clip(bend * 6, 0, 1)
        self.edge = self.bend * step(0.35, 0.7, self.ao)
        k = len(self.p)
        self.col = np.zeros((k, 3), np.float32)
        self.rough = np.full(k, 0.8, np.float32)
        self.metal = np.zeros(k, np.float32)
        self.team = np.zeros(k, np.float32)
        self.glow = np.zeros((k, 3), np.float32)
        self.h = np.zeros(k, np.float32)  # metres
        # Texels per metre, from neighbouring positions.
        d = np.linalg.norm(m["pos"][:, 1:] - m["pos"][:, :-1], axis=2)[self.on[:, 1:] & self.on[:, :-1]]
        self.density = 1 / np.median(d[d > 0])

    def __getitem__(self, names):
        return np.isin(self.part, [self.ids[n] for n in names.split()])

    def save(self, out_size, ao_in_colour=0.45):
        s = self.size
        near = ndimage.distance_transform_edt(~self.on, return_distances=False, return_indices=True)

        def full(v):
            a = np.zeros((s, s) + v.shape[1:], np.float32)
            a[self.on] = v
            return a[near[0], near[1]]

        def shrink(a):
            f = s // out_size
            return a.reshape(out_size, f, out_size, f, -1).mean((1, 3)) if f > 1 else a.reshape(s, s, -1)

        def write(name, a):
            a = np.clip(shrink(a)[::-1] * 255 + 0.5, 0, 255).astype(np.uint8)
            Image.fromarray(a.squeeze()).save(f"{self.folder}/{name}.png", optimize=True)

        col = self.col * (1 - ao_in_colour * (1 - self.ao[:, None]))
        write("base", np.dstack([full(col), full(1 - 0.5 * np.clip(self.team, 0, 1))]))
        write("orm", np.dstack([full(self.ao), full(self.rough), full(self.metal)]))
        write("emission", full(self.glow))
        h = full(self.h)
        tan = self.tan[near[0], near[1]].copy()
        tan[..., 0] -= np.gradient(h, axis=1) * self.density
        tan[..., 1] -= np.gradient(h, axis=0) * self.density
        tan[..., 2] = np.maximum(tan[..., 2], 0.2)
        tan = shrink(tan / np.linalg.norm(tan, axis=2, keepdims=True))
        tan /= np.linalg.norm(tan, axis=2, keepdims=True)
        a = np.clip((tan[::-1] * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
        Image.fromarray(a).save(f"{self.folder}/normal.png", optimize=True)
        print(self.folder.split("/")[-1], "texels per metre", round(self.density * out_size / s),
              "used", f"{self.on.mean():.0%}")
