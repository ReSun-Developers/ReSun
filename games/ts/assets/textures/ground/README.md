# Ground textures of the LATs

One texture set per LAT, shown on flat ground and slopes and blended with its neighbours
by `shaders/maps/LatGround.gdshader`. The files here are generated placeholders
(`python tools/ground_placeholders.py`). To replace one, overwrite its files.

## Files

| File | Content |
|---|---|
| `<lat>_albedo.png` | Base colour, sRGB. Alpha is not used. |
| `<lat>_normal.png` | Optional. Tangent space normals, OpenGL convention (green points up in the image). |
| `<lat>_roughness.png` | Optional. Grey, 0 = smooth, 1 = rough. |

`<lat>` is the id of the land type: `clear`, `rough`, `sand`, `pavement`, `green`,
`crystal`, `mold`. A missing normal map is flat, a missing roughness map fully rough. A LAT
without an albedo shows the `clear` texture. With no albedo at all in a theater, the
terrain tiles keep their own materials.

## Rules for new textures

- Seamless on all four sides, seen straight from above. No borders to other LATs: the
  shader makes all edges.
- Baked light and shadow only as soft occlusion. The sun of the map lights the ground.
- Slopes use the same texture, lightened or darkened by the side they face. If they stand out
  too little or too much with new textures, change `slope_shading` of the theater
  (`games/ts/theaters/`, default in `scripts/data/TheaterData.gd`), not the texture.
- One repeat covers `tile_size` metres (default 8 m, a cell is 2 m). Texture u runs along
  world x and v along world z, starting at the corner of the grid. So a pattern of 2 m,
  such as the slabs of the pavement, lines up with the cells.
- The edge to other LATs runs along the border of the cells, slightly ragged. A line of the
  texture on that border, like the joints of the placeholder pavement, shows as an outline
  of the patch. Put it inside the cell if that is not wanted.
- Any size works. Sets of one size and one import format load fastest and may be
  VRAM-compressed; otherwise all are scaled to the largest one and kept uncompressed.
- Import with mipmaps (`mipmaps/generate=true`).

## Paths and theaters

`games/ts/art/terrain/ground/<lat>_ground.tres` (`GroundArtData`) names the set:

- `texture_base`: path without the suffix, e.g. `res://games/ts/assets/textures/ground/sand`
- `theater_overrides`: theater id -> other base path, e.g. `"snow": "res://.../snow/sand"`
- `tile_size`: metres per repeat

## A new LAT

1. A `LandType` in `games/ts/land_types/` with `is_lat = true` and a `lat_priority`,
   registered in `global_rules.tres`.
2. Its speeds in the locomotors.
3. A texture set and a `GroundArtData` entry.

It then blends with every other LAT.
