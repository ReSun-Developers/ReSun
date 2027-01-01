"""Turns the PNG textures of glTF models into WebP. Nothing else in the file changes.

    python3 glb_webp.py <in.glb> <out.glb> [quality, default 92] [--lossless-normals]     textures inside the .glb
    python3 glb_webp.py --links <in.glb> <out.glb>       a model that names the image files next to it: x.png -> x.webp
    python3 glb_webp.py --image <in.png> <out.webp> [quality] [--lossless]                 one texture

From Python: encode(), save(), convert(), link(). Needs Pillow only."""
import copy
import io
import json
import struct
import sys

from PIL import Image

EXTENSION = "EXT_texture_webp"


def read(path):
    """Description and binary part of a .glb."""
    with open(path, "rb") as f:
        raw = f.read()
    magic, _, length = struct.unpack_from("<3I", raw)
    size, kind = struct.unpack_from("<2I", raw, 12)
    assert magic == 0x46546C67 and kind == 0x4E4F534A and length == len(raw), path
    data, at = json.loads(raw[20:20 + size]), 20 + size
    if at == len(raw):
        return data, b""
    size, kind = struct.unpack_from("<2I", raw, at)
    assert kind == 0x004E4942 and at + 8 + size == len(raw), path
    return data, raw[at + 8:]


def pack(data, binary):
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode()
    text += b" " * (-len(text) % 4)
    binary += bytes(-len(binary) % 4)
    tail = struct.pack("<2I", len(binary), 0x004E4942) + binary if binary else b""
    return struct.pack("<5I", 0x46546C67, 2, 20 + len(text) + len(tail), len(text), 0x4E4F534A) + text + tail


def encode(png, quality=92, lossless=False):
    """PNG bytes -> WebP bytes. The alpha is always stored without loss, and the colour stays where alpha is 0 (exact)."""
    image = Image.open(io.BytesIO(png))
    assert image.mode in ("RGB", "RGBA"), f"mode {image.mode}: WebP has 8 bit colour only"
    out = io.BytesIO()
    how = {"lossless": True, "quality": 80, "method": 4} if lossless else {"quality": quality, "alpha_quality": 100, "method": 6}
    image.save(out, "WEBP", exact=True, **how)
    return out.getvalue()


def save(source, target, quality=92, lossless=False):
    """One texture file: x.png -> x.webp."""
    with open(source, "rb") as f:
        out = encode(f.read(), quality, lossless)
    with open(target, "wb") as f:
        f.write(out)


def normal_maps(data):
    """Numbers of the images that a material uses as its normal map."""
    links = [m[key] for m in data.get("materials", []) for key in ("normalTexture",) if key in m]
    return {data["textures"][x["index"]]["source"] for x in links}


def _use_extension(data, changed):
    for texture in data.get("textures", []):
        if texture.get("source") in changed:
            texture.setdefault("extensions", {})[EXTENSION] = {"source": texture.pop("source")}
    for key in ("extensionsUsed", "extensionsRequired"):
        names = data.setdefault(key, [])
        if EXTENSION not in names:
            names.append(EXTENSION)


def link(data):
    """For a model with image files next to it: names x.webp where it named x.png. Returns a new description."""
    data, changed = copy.deepcopy(data), set()
    for i, image in enumerate(data.get("images", [])):
        if image.get("uri", "").endswith(".png"):
            image["uri"], image["mimeType"] = image["uri"][:-4] + ".webp", "image/webp"
            changed.add(i)
    if changed:
        _use_extension(data, changed)
    return data


def convert(source, target, quality=92, lossless_normals=False):
    """The .glb with its embedded PNG images as WebP. Returns (bytes before, bytes after) of the images."""
    data, binary = read(source)
    normals = normal_maps(data)
    images = {x["bufferView"]: i for i, x in enumerate(data.get("images", [])) if x.get("mimeType") == "image/png" and "bufferView" in x}
    before = after = 0
    out = bytearray()
    for i, view in enumerate(data.get("bufferViews", [])):
        assert view["buffer"] == 0
        start = view.get("byteOffset", 0)
        part = binary[start:start + view["byteLength"]]
        if i in images:
            before += len(part)
            part = encode(part, quality, lossless_normals and images[i] in normals)
            after += len(part)
            data["images"][images[i]]["mimeType"] = "image/webp"
        out += bytes(-len(out) % 4)
        view["byteOffset"], view["byteLength"] = len(out), len(part)
        out += part
    if images:
        out += bytes(-len(out) % 4)
        data["buffers"][0]["byteLength"] = len(out)
        _use_extension(data, set(images.values()))
        with open(target, "wb") as f:
            f.write(pack(data, bytes(out)))
    else:
        with open(source, "rb") as a, open(target, "wb") as b:
            b.write(a.read())
    return before, after


def main():
    flags = {x for x in sys.argv[1:] if x.startswith("--")}
    source, target, *more = [x for x in sys.argv[1:] if not x.startswith("--")]
    quality = int(more[0]) if more else 92
    if "--links" in flags:
        data, binary = read(source)
        with open(target, "wb") as f:
            f.write(pack(link(data), binary))
    elif "--image" in flags:
        save(source, target, quality, "--lossless" in flags)
    else:
        before, after = convert(source, target, quality, "--lossless-normals" in flags)
        print(f"{target}: textures {before / 1e6:.2f} -> {after / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
