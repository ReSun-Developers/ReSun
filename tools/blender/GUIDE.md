# Making a ReSun model from code

## Which instructions apply?

Use these guides for new models and revisions. The engine contract defines what Redot can load and
animate. The art guides describe how to make a model read at game scale.

| Scope | Where to look |
|---|---|
| Every asset | [Modelling](MODELLING.md) for the silhouette and geometry, [Texturing](TEXTURING.md) for materials and readability. |
| A feature the asset uses | [Model authoring contract](../../docs/model-authoring-contract.md) for pivots, masks, sockets, animation roles and imports. Skip checks for features the asset lacks. |
| One asset | Its original references, `assets/<id>.py`, art resource and any explicit revision brief. Keep exceptions with the recipe. |

The examples in the [modelling](modelling/WORKLIST.md) and [texturing](texturing/WORKLIST.md) review lists
illustrate specific decisions. Use the same comparison method for the next asset and judge the result against
its own references. For a texture-only request, preserve the approved geometry, UVs and animations.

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

- Start with the original sprite or voxel views for scale, layout, team areas and motion. Compare several
  Westwood renders or concept drawings for how the large shapes meet. Use fan art to clarify unseen sides.
  If references are missing, find more and file them in the asset's external reference folder with their sources.
- Build original geometry. Judge the large and medium shapes in clay before adding detail.
  Model visible depth, silhouette and motion. Paint flat markings, shallow windows, seams and wear.
- **Paint, colours, seams, wear, slabs, team colour**: `TEXTURING.md`.
- **No crossing painted panel lines ("grid") on flat surfaces.** A seam follows a real part or is one closed outline.
- Match the reference for lamps. Use warm white headlights and small red tail lights where present.
- Numbers are big stencils like "01"; Nod carries its emblem (`nod_emblem`), never a number.
- Use the [faction palette](TEXTURING.md#3-palette). Check the ground contact and slab outline against the original.
- **Team colour** (`team_paint`): light neutral grey that the game tints with the owner's colour. Put it where the
  sprite has it (`10_team_colour_areas*.png`; for voxels the pure gold or red parts). Never paint red or gold yourself
  where the owner's colour belongs. GDI vehicles: the gold hull is ordinary paint; choose a few plates for the team.
- For damage, compare the original damaged sprite with the healthy state. Match missing volumes,
  exposed interiors and broken equipment. Keep surviving team areas readable and debris inside the footprint.

## What went wrong in the first round (read twice)

The first models were rejected because they were made from the small sprite and imagination: too tall, too clean, too simple,
wrong emblems. So:

1. Open the references at full size. Identify the main volumes and their proportions. When the sprite and
   render disagree, keep the game's layout and use the render to resolve construction and surface detail.
2. Draw and compare the edges with `trace.py` using [the wireframe procedure](MODELLING.md#the-wireframe).
   Check a unit from the front, side and top. Check the shape in Redot before moving on.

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
  along the ground, depth is halved. A footprint W x D has W cells along X (to the lower right) and D cells along Blender −Y (to the
  lower left). Voxel models: 1 voxel is about 0.059 m.
- Use the [triangle recommendations](../../docs/model-authoring-contract.md#triangle-counts). An extra
  moving part or a clearer silhouette can justify a higher count. Remove faces hidden in every state.
- Keep 2048 × 2048 source maps for new paint. Choose the installed resolution per variant following
  [Masters and runtime textures](TEXTURING.md#masters-and-runtime-textures).
- Share one opaque material where possible. Follow the contract for separate moving objects and clip materials.

## The asset file

Each generated model has a Python recipe in `tools/blender/assets/<id>.py`. This abbreviated example
uses the [Kodiak](assets/gdi_kodiak.py) variant names and installed resolutions. Choose variants to
match the actual moving parts and damage states of your asset.

```python
NAME = "gdi_kodiak"                       # same as the file
FOLDER = "structures/gdi"                # under games/ts/assets/models
ART = "structures/gdi/gdi_kodiak_art.tres"  # under games/ts/art; a tuple if several art files share the model
SIZE = {"": 2048, "damaged": 2048, "bow": 64, "bow_damaged": 64, "landing": 256, "landing_damaged": 256}
VARIANTS = ("", "damaged", "bow", "bow_damaged", "landing", "landing_damaged")  # "" is the body
PARTS = ["pod", "front", ...]            # names of surfaces, for the painter
AO_IN_COLOUR = 0.0                       # store occlusion in ORM
BEVEL = 0.012                            # baked edge radius in metres
def shape(b, variant): ...               # inside Blender; import asset_lib only in here
def paint(t, variant): ...               # plain Python; import paint_lib and numpy only in here
```

`b.box, prism, loft, slab, lathe, tube, beam, ridge` take a part name last (`lathe` per band). Outlines are
counter-clockwise from outside, else the face is inside out (it renders black or is missing: check). `with b.at(loc, rot,
scale, mirror=True)` moves everything built inside. `t["pod front"]` selects texels. Read `t.p` (metres),
`t.n`, `t.ao` and `t.edge`. Write `t.col, t.rough, t.metal, t.team, t.glow, t.h` (height in metres).
Use `rgb()` for colours. The glow colour has a fixed strength.

**Existing paint corrections.** Some older recipes use `GRADE` to adjust an entire hue range after
`paint()`. Start new work from the shared materials. Compare the asset against its faction before
changing a shared colour. See [Texturing](TEXTURING.md#3-palette).

**Units.** Set `b.bone = "hull"` before building parts on that bone. Define the hierarchy in
`JOINTS = {bone: (parent or None, pivot)}` and the clips in `CLIPS = {"idle": (seconds, pose), "move": ...}`.
See `rig_lib.rig` for poses and [unit animation](../../docs/model-authoring-contract.md#unit-animation)
for optional roles. Match both ends of a loop and fit the stride or wheel rotation to the unit's speed
(`speed * 0.6` metres per second). Check a walker moving forward, stopping and turning in place. For tracked vehicles
follow the [belt and UV rules](../../docs/model-authoring-contract.md#track-belts).
A turret that turns separately is a variant with its origin on the turning ring and the barrel along +Y, and
`SOCKETS = [("main", "turret", (x, y, z of the ring), barrel length)]`. With exactly one socket every weapon follows it.
If the barrel does not start at the pivot, `True, (x, y, z)` follow: how far from it. Of a pair, give the left one.
The GDI RPG example uses `REST_YAW = {"main": 90}` for a west-facing rest pose. Keep the barrel along local +Y.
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

For a simple buildup, return the sprite frame count and `{bone: Bone(pivot, pose)}` from `buildup()`.
Set `b.bone` for each moving group. Follow `05_buildup.gif` for the order and timing of the motion.
Use `rise`, `late` and `disc` as appropriate. For equipment stored in a separate loop or turret GLB,
include its geometry in the buildup where the reference shows it unfolding. See `SOURCES` below.
Check the [handoff to the assembled model](../../docs/model-authoring-contract.md#buildup-and-sell-clips).
Where baked shadows would show before their source arrives, clear that part of the floor with `t.ao[...] = 1`.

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

## Integration and review

Keep `.blend` files, source maps and working renders outside the game repository. For a generated asset,
run the following from the repository root. Export `BLENDER` as the path to the executable and
`REFERENCES` as the path to the external `ts` reference library. Set `id` to the asset name and `work`
to an absolute path outside the repository. The Python steps use NumPy, SciPy and Pillow.
For the hand-authored GDI Radar, follow the [radar procedure](#repainting-the-accepted-gdi-radar).

```bash
python3 tools/blender/make.py "$id" "$work" shape
```

The `shape` step saves `$work/$id/body/shape.blend` and the other variants. Follow the
[wireframe procedure](MODELLING.md#the-wireframe) to compare them with the reference. For the in-game check, export the shape with a plain grey material to a
temporary GLB in a scratch copy of the project. Point the test art resource at it, import and inspect
with the gameplay camera. Keep these temporary files out of the final change.

After correcting the silhouette, build the full asset. The installer updates an **existing** art
resource at the recipe's `ART` path. For a new asset, create that `ArtData` resource with its `id`
and link it from `EntityData.art_data`. If it is missing, the installer can finish with only the models.

```bash
python3 tools/blender/make.py "$id" "$work"
python3 tools/blender/install.py "$id" "$work"
redot --headless --import
```

Check the [exported files](../../docs/model-authoring-contract.md#export-and-import) and look at the result
in Redot. Keep the game camera, zoom, lighting, owner colour and terrain constant for before/after comparisons.
For each affected state, supply a still or short clip with the original reference. Ask a second reviewer to
check the silhouette, surfaces and transitions. When splitting work, agree who owns the recipe, shared
helpers, installation and review so one contributor's export cannot overwrite another's changes.
An author assigned only a recipe should keep temporary files in `$work/$id/tmp` and leave shared
libraries, imports and commits to the designated integrator.

## Sidebar icons

Regenerate the cameo when the model, paint or visible pose changes. Compare the original 64 × 48 TS
icon and the previous render with the revision at sidebar size. Keep each image's aspect ratio. Use the
original to position the main mass, allowing for the name and cost drawn by the game. Keep important
details clear of the edges. The TS composition can crop a tall stack or mast.

- `cameos.py` selects the model parts, pose and background. Adjust `box` (left, right, bottom, top in
  normalized image coordinates) for scale and placement. Increasing both vertical bounds moves the
  model up. Match the reference using the cameo recipe without moving the gameplay origin.
- Use ground for buildings and vehicles, clouds for aircraft, concrete for infantry and a green grid for
  powers. Keep the fog at the top. Use the idle pose unless the icon depicts a specific action.
- Float an upgrade over its actual mounting point on a dimmed host. Check the arrow, team rim and
  weapon facing. Verify the model facing in game independently of the icon.
- For a model with a separate power icon, keep the unit and power recipes distinct. In the merged TS set,
  both Hunter-Seeker unit icons use ground. The `_hunter_seeker_special` recipes use a grid and a static
  timer drawn by `cameo_finish.py`. The Drop Pod icon uses three closed pods in flight. Firestorm Defense
  shows the active generator well. These are compositions for those powers only.

Before rendering, copy the approved `final.blend` files to
`$RESUN_MODELS/<GDI or Nod>/<asset>/<variant>/` with their source textures. Check the paths
in `cameos.py` for hand-authored assets. Set `id` to the cameo key in `CAMEOS`. From the repository
root, use a fresh render folder so arrow data from an earlier pose cannot carry over.

```bash
mkdir -p "$work/render" "$work/masters"
"$BLENDER" -b --factory-startup --python-exit-code 1 --python tools/blender/cameo.py -- "$id" "$work/render"
python3 tools/blender/cameo_finish.py "$work/render" "$work/masters" games/ts/assets/cameos "$id"
redot --headless --import
```

The renderer writes a 1000 × 720 image. The finishing step saves the master and a 250 × 180 WebP.
For an assigned icon, verify the corresponding `ArtData.cameo_path` and check the sidebar in game.
Label unassigned artwork, model previews and shared icons explicitly on comparison sheets. A power
image by itself does not enable a gameplay ability.
