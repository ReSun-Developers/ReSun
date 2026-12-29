"""Writes the colours of materials.py into the table and the picture of TEXTURING.md: python3 palette.py"""

import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import materials as m

HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = (
    ("GDI", "gdi_pale gdi_light gdi_main gdi_dark gdi_shade gdi_sand gdi_olive gdi_brown gdi_red"),
    ("Nod", "nod_panel nod_light nod_main nod_dark"),
    ("Metal", "polished steel_light steel steel_dark primer machinery gap"),
    ("Ground, dirt", "concrete_light concrete concrete_rim stain mud rust soot"),
    ("Other", "team warning rubber glass"),
)


def srgb(name):
    c = np.asarray(m.P[name], np.float64)
    return tuple(int(round(v * 255)) for v in c)


def lch(c):
    c = np.asarray(c) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]) @ c / (0.9505, 1.0, 1.089)
    x, y, z = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    a, b = 500 * (x - y), 200 * (y - z)
    return round(116 * y - 16), round(float(np.hypot(a, b))), round(float(np.degrees(np.arctan2(b, a)) % 360))


def main():
    path = os.path.join(HERE, "TEXTURING.md")
    text = open(path).read()
    for name in m.P:
        colour = srgb(name)
        value = "%d, %d, %d" % lch(colour)
        text, n = re.subn(rf"^\| `{name}` \| [^|]*\| [^|]*\|", f"| `{name}` | {','.join(map(str, colour))} | {value} |", text, flags=re.M)
        if not n and name not in ("concrete_light", "concrete_rim"):
            print("not in the table:", name)
    open(path, "w").write(text)
    font = ImageFont.truetype("DejaVuSans.ttf", 15)
    w, h = 150, 92
    im = Image.new("RGB", (130 + 9 * w, len(ROWS) * h), (24, 24, 26))
    d = ImageDraw.Draw(im)
    for r, (title, names) in enumerate(ROWS):
        d.text((10, r * h + 34), title, fill=(230, 230, 230), font=font)
        for i, name in enumerate(names.split()):
            x, y, colour = 130 + i * w, r * h, srgb(name)
            d.rectangle((x, y + 4, x + w - 6, y + h - 28), fill=colour)
            d.text((x, y + h - 25), name, fill=(230, 230, 230), font=font)
    im.save(os.path.join(HERE, "texturing", "00_palette.png"), optimize=True)


if __name__ == "__main__":
    main()
