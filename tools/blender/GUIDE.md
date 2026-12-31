# Making a ReSun model from code

One Python file per asset: `tools/blender/assets/<id>.py`. `make.py` builds it in Blender, bakes, paints and exports;
`install.py` puts it into the game. **How textures are painted is in `TEXTURING.md`. Where this file says something else about paint, colour or wear, `TEXTURING.md` wins. The same holds for `MODELLING.md` and shapes, sizes and edges.**

Read first, in this order:

1. this file, and `docs/model-authoring-contract.md` for the background;
2. a finished example: `assets/gdi_wolverine.py` (walker), `assets/nod_attack_buggy.py` (wheels, gun),
   `assets/nod_laser_turret.py` (structure with damage, turret and buildup);
3. `asset_lib.py` (class `Builder`), `paint_lib.py`, and `rig_lib.py` or `buildup_poses.py`.

## Local Blender sources

The game uses the committed GLBs and WebP files. For authoring on another machine,
set `RESUN_MODELS` to the external Blender directory containing `GDI/` and `Nod/`
before rendering cameos. Set `RADAR_MODEL` to the radar source directory for repaints,
for example `export RADAR_MODEL="$RESUN_MODELS/GDI/gdi_radar"`.

## Repainting the accepted GDI Radar

Keep the hand-authored meshes, UVs and animations. Use the two commands in
[`assets/gdi_radar.py`](assets/gdi_radar.py) in a separate work folder. The script reads
`gdi_radar_game_clay.blend`, `gdi_radar_textured.blend` and the original `textures_2k/`
under `RADAR_MODEL`. Keep those inputs intact for later repaints. Skip `make.py` and `install.py`.

The body and damaged body use 2048 px maps. The two dishes keep 2048 px originals
in `masters/` and use 1024 px maps in the game. Convert only `base`, `orm` and `normal`
in the four runtime folders with `glb_webp.py --image` at quality 92. Leave the existing
emission map, five GLBs and art resource untouched. Check the bare platform during
buildup, the active dish and the two damaged parts in Redot.

## What the models must look like

- **Follow Westwood's own renders closely**, then the original sprite or voxel model for size, proportions and team
  areas, then fan art. The silhouette must be recognisable from the game camera at a glance. Look at every reference
  picture of the asset before you write a line, and compare your sheet with them before you call it done.
  An own design instead of the original one is not wanted: if you cannot follow the references, stop and say so.
- New shapes from scratch. Never copy geometry or pictures from the references; they are private.
- **Bulky, layered shapes**: separate armour plates over dark, visible joints and gaps; bevelled or tapered blocks
  (`loft` with cut corners) instead of plain boxes; no thin "chicken legs"; real depth at doors, intakes, windows.
- **Paint, colours, seams, wear, slabs, team colour**: `TEXTURING.md`.
- **No crossing painted panel lines ("grid") on flat surfaces.** A seam follows a real part or is one closed outline.
- Small detail (rivets, vents, seams, stripes, numbers) is painted; what changes the silhouette is modelled.
- Units have lamps: headlights at the front (`glow` warm white), small red tail lights where they fit.
- Numbers are big stencils like "01"; Nod carries its emblem (`nod_emblem`), never a number.
- GDI: ochre paint (palette in `TEXTURING.md`), grey steel, dark joints, some black-yellow warning stripes. Nod: near
  black and dark grey steel, bare bluish metal, red only as team colour and glow, rounded and claw-like forms. Buildings
  in both sets stand on worn concrete or metal plates, as in the sprites.
- **Team colour** (`team_paint`): light neutral grey that the game tints with the owner's colour. Put it where the
  sprite has it (`10_team_colour_areas*.png`; for voxels the pure gold or red parts). Never paint red or gold yourself
  where the owner's colour belongs. GDI vehicles: the gold hull is ordinary paint; choose a few plates for the team.
- Damaged: the same building with one or two big wounds (a hole with visible inside and torn edge, a broken part),
  cracks, soot around the wounds, a little debris inside the footprint. Things crack and break, they do not bend like
  rubber. Damage keeps the team colour. Moving parts that are broken in the sprite stand still or go dark.

## What went wrong in the first round (read twice)

The first models were rejected because they were made from the small sprite and imagination: too tall, too clean, too simple,
wrong emblems. So:

1. **Official pictures decide.** `renders/westwood_*`, `renders/trailer_*` and `concept_art/` in the asset's reference folder are
   Westwood's own; `fan_art/rewire_model_*` are six views of faithful fan models, good for how parts connect and for the backs. Before
   any code, open every picture at full size (not only the overview) and write down for yourself a list of 15 to 25 parts: what it
   is, where, how big against the whole, which colour. Build that list. Tick it off against your sheet at the end. The sprite or voxel
   model decides size on the ground, height and team areas; where a render and the game model differ in layout, keep the
   game's layout and take shapes, parts and surfaces from the render.
2. **Proportions are measured, not guessed.** First draw the wireframe on the sprite (`trace.py`, `MODELLING.md` section 16). Buildings: `$M match <id>` lays the original sprite (with its ground plate) and your model
   side by side at the same scale. Aim for overlap above 0.90, width and height within 3 %, top within 2 px. Units: measure the ratios in
   `03_*front_side_back_top.png` and in the renders (length : width : height, size of cabin, engines, legs against the body).
   Wings, legs, arms and necks carry the body: when in doubt thicker, never thinner than in the picture.
3. **Surfaces have life, in fixed places.** Plates in close tones, dark gaps, stains at the foot: see `TEXTURING.md`, sections 5 to 7.
4. **Emblems only from `paint_lib`**: `gdi_disc()` + `gdi_emblem()`, `nod_shield()` + `nod_emblem()` (read their docstrings; both
   are square masks, the Nod sign is wider than high inside its square). Never draw your own. Upright, not mirrored on either side,
   large enough to be read from the game camera where the original shows one.
5. Preview pictures show the team colour as gold (GDI) or red (Nod), like the original.

`$M compare <id>` puts your last sheet above the references in one picture. Look at it with Read before every new round, and be
hard on yourself: would somebody who knows the original recognise it at once and find nothing missing?

## Numbers

- 1 unit = 1 metre. A cell is 2 x 2 m. +Z up, **front is +Y**, right is +X. Origin: centre of the footprint, on the
  ground. Aircraft: origin under the middle, on the ground, resting on its gear (the game lifts it).
- The game camera is orthographic, looks down 30 degrees, and **stands towards +X and -Y**. On screen +X goes to the
  lower right, +Y to the upper right, -Y to the lower left. Sides facing -X and +Y are never seen on buildings: keep them
  simple (but closed). Units turn, so all their sides count.
- Sprites: a cell is 48 x 24 px. Lengths along the screen's horizontal: 16.97 px per metre; heights: 14.7 px per metre;
  along the ground, depth is halved. A footprint W x D has W cells along X (to the lower right) and D cells along Y (to the
  lower left). Voxel models: 1 voxel is about 0.059 m.
- Recommended triangles: vehicle or aircraft with its turrets 2,500; 1x1 and small structures 4,000; larger structures
  8,000. Up to 1.3 times that is fine, more is not; the damaged body counts on its own. Leave out faces nobody can see.
- Textures (`SIZE`): the size that gives 140 texels per metre (allowed 100 to 185); the painter prints the value.
- Everything opaque. One mesh and one material per file; `Builder` and `make.py` see to that.

## The asset file

```python
NAME = "gdi_kodiak"                       # same as the file
FOLDER = "structures/gdi"                # under games/ts/assets/models
ART = "structures/gdi/gdi_kodiak_art.tres"  # under games/ts/art; a tuple if several art files share the model
SIZE = {"": 1024, "damaged": 1024, "dish": 512}   # or one number
VARIANTS = ("", "damaged", "dish")       # "" is the body
PARTS = ["wall", "team", ...]            # names of surfaces, for the painter
BEVEL = 0.008                            # metres, baked rounded edges; about 0.015 for large buildings
def shape(b, variant): ...               # inside Blender; import asset_lib only in here
def paint(t, variant): ...               # plain Python; import paint_lib and numpy only in here
```

`b.box, prism, loft, slab, lathe, tube, beam, ridge` take a part name last (`lathe` per band). Outlines are
counter-clockwise from outside, else the face is inside out (it renders black or is missing: check). `with b.at(loc, rot,
scale, mirror=True)` moves everything built inside. `t["wall team"]` selects texels; `t.p` (metres), `t.n`, `t.ao`,
`t.edge`, and to write: `t.col, t.rough, t.metal, t.team, t.glow, t.h` (height in metres). Colours come from `rgb()`; `glow` is
colour, the strength is fixed.

**Paint that is off as a whole.** `GRADE = (hue, saturation, brightness[, "parts to leave out"])` in the asset file shifts
the ochre and mustard paint after `paint()`: hue in degrees (positive: more yellow, less red), the other two are factors.
GDI vehicles use about `(4, 0.85, 1.06)` to match the buildings. Team colour, glow, steel, glass, reds and greens stay, and
what is yellow already moves less. Name the parts that are ochre but not paint, such as tyres, rust, cloth or earth. Compare
in the game next to a building: the ochre of both should have a hue of about 43 to 46 degrees there. After a change
`$M <id> paint export` is enough; do not repaint by hand what `GRADE` can do.

**Units.** `b.bone = "hull"` before building the parts that hang on that bone, `JOINTS = {bone: (parent or None, pivot)}`,
`CLIPS = {"idle": (seconds, pose), "move": ..., "fire": ...}` (`rig_lib.rig` explains poses). No `die`. `move` loops: it must
end as it starts, and a stride or wheel turn must fit the unit's speed (`speed * 0.6` metres per second, from
`games/ts/entities`). Tracks: hull rocks a little, road wheels may turn. Up to about 12 bones. The gun kicks back in `fire`.
A turret that turns separately is a variant with its origin on the turning ring and the barrel along +Y, and
`SOCKETS = [("main", "turret", (x, y, z of the ring), barrel length)]`. With exactly one socket every weapon follows it.
If the barrel does not start at the pivot, `True, (x, y, z)` follow: how far from it. Of a pair, give the left one.
Use `REST_YAW = {"main": 180}` to turn a mounted turret around at rest while keeping the local barrel along +Y.
Sockets do not play clips. If the unit has no separate turret in the original, use no socket.

**Aircraft with tilting engines.** Add a non-looping `taking_off` clip to `CLIPS` and assign
`AnimClipData.Role.TAKING_OFF` in the art resource alongside `IDLE` and `MOVE`. Match the first pose
to the parked aircraft and the last to its cruising attitude. The renderer samples this clip by height
and runs it backwards on descent. A longer authored clip gives more samples for the turn. Flight speed
still comes from movement settings. See `assets/gdi_dropship.py` and `games/ts/art/aircraft/gdi_dropship_art.tres`.

**Structures.** Body plus `"damaged"` (same outer shape, own unwrapping). What moves in the sprite
(`11_moving_part_*`, `06_working.gif`) becomes either

- `LOOPS = {"dish": (joints, {"spin": (seconds, pose)}[, role[, needs power]])}`: a variant of its own, built in the
  coordinates of the building, with bones and a pose as above; role is "ACTIVE" (default), "DOOR" (rests at the first
  frame, opens forwards), "PRODUCTION" or another role of `AnimClipData`. Add a variant `"dish_damaged"` with its own
  `LOOPS` entry if the damaged building moves differently. What moves must not also be in the body; or
- lamps that blink: `def lights(b, damaged)` with `b.glow(center, normal, width, height, row)` in front of a lamp painted in
  the body, and `CHASE = {"seconds": 2.4, "steps": 9, "warm": (r, g, b), ...}` (colours 0 to 1, see
  `shaders/entities/ChaseLights.gdshader`). Rows flash one after the other. Leave the damaged ones out for dead lamps.

Timing of the original: one sprite frame lasts 900 / Rate ticks of 1/15 s (`[NAME_A]` in the ini, folder below).

`def buildup(): return frames of the sprite, {bone: Bone(pivot, pose)}` and `b.bone = ...` for every part of the body
(only for variants "" and "damaged"; loops and turrets appear when it is finished). It lasts 2 s. Follow the original's
`05_buildup.gif`: which part comes when, and how. `rise`, `late`, `disc` are the usual moves; `late` for anything that
would show through the ground or walls before its turn. Everything must be in place in the last frame. Occlusion is
baked for the finished building: where a big part leaves a bare floor behind for a while, set `t.ao[...] = 1` there.

The game does not draw the backs of faces, and `prune` removes what the finished building hides. So a part that moves alone may
be open towards the player and show the terrain through it. Let parts that hide each other's open sides move with the same
curve (roof and wall, corner and side), or spare those faces from `prune`. The step prints how much of it the game camera sees
("backs seen during the buildup") and warns above 1 % (`HOLLOW` in `buildup_lib.py`): then look at that frame. The inside of an
open hall may be fine. Where neither helps, `buildup()` may return two more values, the seconds and a list
`(bone, number of the part, [polygons])`: faces that only the buildup mesh gets (`insides()` of the Component Tower). Row 2 of
the contact sheet shows the buildup without backs, as the game does.

**Clips from several models** (example: the Construction Yard, which unfolds out of the MCV). The asset lists
`SOURCES = [(asset, variant, matrix, cuts, piece)]`: each model with its own textures, where it stands, planes that cut it into
pieces, and `piece(bone, part, centre)`, which names the bone of every face or returns None to leave it out. What two models
share comes from one of them only. `buildup()` then returns `{clip: (seconds, last frame, frames held at the end, pose)}`; the
pose gives a matrix per piece. Hold no frames when the last pose is reached at the end, else the building stands still before it
is ready. `"sell"` is the clip of the sale (role SELL); without it the game plays the buildup backwards.

**Lamps that burn during a clip:** `LAMPS_ON = {name: (role, seconds, place, reach, colour, [(second, energy)], width of the
glow)}`. `install.py` writes a scene with the light, its shadows and the glow. Measure the flicker on the sprite; do not invent it.

**A yard at work:** a clip with the role PRODUCTION on a building that makes buildings plays once whenever one is placed, and
shows its first frame at rest. So everything it brings (crate, cart) must be out of sight in the first and the last frame.
Sections that slide out of each other overlap by at least the way they slide (`SPARE`).

Emission goes dark when the building has no power. That is right for almost everything.

## Working

`$M` stands for a small wrapper script on your own machine; it is not in the repository. It sets `BLENDER` to the Blender program,
calls the scripts of this folder (`make.py`, `sheet.py` or `sheet_structure.py`, `sheet_walls.py`, `backfaces.py`, `view.py`) with a
work folder outside the repository, and puts pictures of model and references together. Without it: `python3 make.py <id> <work folder> [steps]`.

- `$M <id> shape` checks the geometry and prints the triangle count in seconds; `$M <id>` runs all steps (20 to 90 s);
  `$M <id> paint export` after changes to `paint` only. `VARIANTS=body,dish $M <id> ...` does only those variants.
- `$M sheet <id> <metres per view> [turret@x,y,z]` renders the contact sheet from the game camera (path is printed): look at
  it with Read. Metres per view: about 1.6 times the length for units, 1.4 times the width in metres plus the height for buildings.
- `$M faces <id>` prints the share of inside-out faces per variant. The sheets draw both sides of a face, the game does not;
  fix anything above about 0.5 % that is not an opening another part covers.
- `$M view <id> body <eye> <target> <lens>` for a close-up, such as `2.5,-3,2 0,0,0.8 60`.

Work in rounds: references, shape, sheet, compare, correct; then paint; then motion. Two or three full rounds are normal.
Check in the last sheet: silhouette against the reference, no holes or inside-out faces, no floating or poking parts, no
flicker (two faces in one plane), feet or wheels on the ground, team areas, lamps, damage, every moment of each clip.

References live in a private folder outside the repository, `ts/{vehicles,aircraft,structures/gdi,structures/nod}/<id>/`, plus the
`_shared` folders next to them (Westwood renders and concept art of several assets, listed in their `SOURCES.md`). The
original data: `art.ini` and `rules.ini` of the game, also outside the repository. If something is
missing, a web search is fine, but do not fetch from totemarts.games, ren-x.com or other sites that refuse bots, and
send nothing about this project or its people anywhere.

Rules of the shared folder: write only your own files `tools/blender/assets/<your id>.py`. Do not change the libraries,
other assets, `games/`, `scripts/` or references; no git; do not run Redot, `install.py` or imports. Temporary files go into
`<work folder>/<your id>/tmp`. Something missing in the libraries: write the helper in
your asset file and mention it in your report. Stop only programs that you started.

## Sidebar icons

`cameos.py` lists what stands in which icon, `cameo.py` renders one (1000 x 720), `cameo_finish.py` draws the arrow and writes the 250 x 180 WebP.
Then set `cameo_path` in the art data. The camera is orthographic at the angle of the game; camera, light and background never change, only the
model is scaled and moved. Four backgrounds, as in the original: ground for buildings and vehicles, low clouds for aircraft, concrete for infantry,
a green grid for superweapons including both Hunter-Seekers. Keep the same fog at the top of each.
Addons float above their slot with an arrow, the building behind them is darker. No text in the picture: the
sidebar writes name and cost. A tall building loses 2 of the 90 pixels at the top and the bottom. Render the icon again when its model changes.
