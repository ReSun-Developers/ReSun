"""Second step of the sidebar icons: draws the arrow of the addons and writes the picture for the game.

python3 cameo_finish.py <folder with the renders> <folder for the masters> <games/ts/assets/cameos> <names ...>"""
import json
import os
import sys

from PIL import Image, ImageDraw

SIZE = (250, 180)  # twice the slot of the sidebar at 1080p, exactly the slot at 4K


def arrow(im, tip):
    k = 4
    w, h = im.size
    u = h * k / 48  # one pixel of the original icons
    x, y = tip[0] * w * k, (1 - tip[1]) * h * k

    def shape(g):
        layer = Image.new("L", (w * k, h * k), 0)
        d = ImageDraw.Draw(layer)
        d.rectangle((x - 0.55 * u - g, y - 6.4 * u - g, x + 0.55 * u + g, y - 1.2 * u), fill=255)
        side = [(2.9 * u + g * 1.5, -2.9 * u), (2.1 * u + g * 0.3, -3.7 * u - g * 1.4)]
        d.polygon([(x, y + g * 1.5)] + [(x + a, y + b) for a, b in side] + [(x, y - 1.6 * u - g * 0.2)] + [(x - a, y + b) for a, b in reversed(side)], fill=255)
        return layer.resize(im.size, Image.LANCZOS)

    im.paste((8, 8, 8), (0, 0), shape(0.32 * u).point(lambda v: int(v * 0.75)))
    im.paste((232, 232, 228), (0, 0), shape(0))
    return im


if __name__ == "__main__":
    renders, masters, game, *names = sys.argv[1:]
    for name in names:
        picture = Image.open(f"{renders}/{name}.png").convert("RGB")
        place = f"{renders}/{name}.json"
        if os.path.exists(place):
            picture = arrow(picture, json.load(open(place))["tip"])
        picture.save(f"{masters}/{name}.png")
        picture.resize(SIZE, Image.LANCZOS).save(f"{game}/{name}_cameo.webp", quality=92, method=6)
