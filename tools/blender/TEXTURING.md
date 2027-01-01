# Texturing guideline

> The GDI War Factory was the first reference on 2026-12-29. **[G]** marks adjustments from that trial and
> **[S]** the comparison with the sprite on matching ground. The [texture review list](texturing/WORKLIST.md)
> gives examples from both factions, vehicles and aircraft. Repeat day and night checks for the asset under review.
>
> Start with the palette and material functions in `materials.py`, `materials_gdi.py` and `materials_nod.py`.
> See `assets/gdi_war_factory.py` for the placement of seams and wear.

How every ReSun model is textured, so that all of them look as if one art team had made them. It replaces the paint rules of `GUIDE.md`.
See [Modelling](MODELLING.md) for shapes, the [pipeline guide](GUIDE.md) for rigs and export, and the
[material contract](../../docs/model-authoring-contract.md#material) for texture channels.

It rests on a study of December 2026: the original sprites and voxel models (69 assets, measured pixel by pixel), 267 renders and concept
drawings by Westwood, the layered textures and scenes of the Rewire mod, an audit of our own 86 models, and published practice.
Marks: **[M]** measured, **[D]** our decision where the sources differ or are silent, **[T]** still to be tested on real models in the game.
L, C, h are lightness (0 to 100), colourfulness and hue in CIE Lab. "Lit" is a finished picture, "base" the base colour texture.

![Palette](texturing/00_palette.png)

**Scope.** Use the material, mask and readability checks across the roster. Choose the palette and contrast
targets for the relevant faction and asset class. For each surface, match the finish, markings and wear to
its function and references. A named example applies to that design. Record deliberate exceptions in its recipe.

## 1. The idea in ten sentences

1. **Same material, same recipe, everywhere.** An asset chooses materials and places plates; it never invents a colour, a noise or a seam.
2. The set is held together by **one palette, one contrast range, one line width and one detail size**, not by equal shares of each paint. [M]
3. **Realistic paint, wear in the right places.** Every surface has grain, patches of older paint and scuffs, as in Westwood's renders. The big contrast still comes from
   form, dark gaps, steel, team colour and the slab, not from noise. A first test with calm paint looked like a toy. **[G]**
4. GDI is **blocks of ochre plates in three close tones** beside grey steel and near-black machinery.
5. Nod is **one dark skin** whose lines and streaks follow the form, with red as separate parts and edge lines.
6. Plates have **clearly different sizes and follow the structure**. Never a grid, never bricks, never boards.
7. Start visible building detail at 3 cm on walls and 4 to 6 cm on roofs. Check its contrast at playing size.
8. **Dirt has a cause and a place**: foot, corner, rim, below a vent, contact edge. Two thirds of every surface stay quiet.
9. **No sunlight in the paint.** The game's sun moves around our units; cast shadows belong to the engine. The only shading is that of `finish()`, which has no direction except up. **[S]**
10. An asset is finished when it **stands beside four others of its faction without standing out**, at the game camera.

## The world behind the paint

Every mark on a model must be explained by the world it stands in. If you cannot say what made it, leave it out. The setting is our reading of the
original game. Check these paint suggestions **[D]** against the reference for each asset.

**The planet.** Around 2030 Tiberium has poisoned much of the Earth: dry ground, dust, ion storms, little that is new. Nothing has been washed for a long time.
So dust lies on top of things and at their feet, metal is dull, and repairs are made with what was at hand.

| | GDI | Nod |
|---|---|---|
| Who | a regular army with factories and supply lines, far from home | a secret brotherhood, half army and half cult, short of supplies but with strange technology |
| A base is | delivered in modules by the MCV, set down on a slab, used hard | grown out of the ground, hidden, meant to frighten |
| So the paint shows | standard ochre from many batches; replaced plates in another tone; grey primer below | one dark skin, no batches and no colourful repairs; bare metal where it is worn |
| Marks | serial numbers, warning stripes, work lamps: safety rules of an army | the emblem as a holy sign, red light from inside; no numbers, no safety stripes |
| Wear comes from | vehicles, tools, boots, loading, weather | earth, digging, heat of lasers and exhausts |
| Looks after things | yes: broken parts are replaced | only weapons and signs are kept clean |

**Tiberium leaves traces only where it is handled.** Refinery, silo, harvester, waste facility and weed eater: green dust in corners and below hoppers, bleached paint
where it has eaten the surface, a faint glow only in the crystals themselves. Never on a barracks or a tank.

**The job of the asset decides its dirt:**

| Job | Traces |
|---|---|
| Factory, depot | prints of tracks out of the door, oil, scuffed door frames, soot at the vents |
| Power plant | heat and soot at the chimney, clean pads for the turbines |
| Refinery, silo, harvester | Tiberium dust, spills, the heaviest wear of the set |
| Barracks | boot dirt at the door, otherwise tidy |
| Radar, tech and upgrade center | clean and cared for, only dust and rain marks |
| Hand, temple, obelisk | the emblem and red parts clean, dirt only at the foot |
| Tank, walker | mud from below, scratches in front, soot at muzzle and exhaust |
| Digging vehicles | earth up to the middle of the hull, nose worn to bare metal |
| Aircraft | dust at the belly, soot behind the engines, flakes along the direction of flight |

## 2. Where the original decides, and where we differ

| Question | Follow |
|---|---|
| Where are team colour, steel, dark gaps, slab, lamps? | the **sprite** or voxel model |
| How does the inside of such an area look? | Westwood's **renders**: barracks, war factory, Hover MLRS, Carryall, Nod radar, EMP Cannon, Tick Tank, Banshee |
| How do we keep the set together? | **Rewire's method**: three base textures and fixed presets for the whole set |
| How worn is it? | **more than the sprites**, which have almost no visible wear, less than the early refinery and dropship in the December study [D] |

Not models for colour or surface, although they are Westwood's: the renders of the GDI Power Plant (white brick), GDI Radar (black speckle), Orca Bomber
(lemon yellow), the early Wolverine, and everything in coloured light. Westwood was not uniform; the 256 colours of the game hid it. We have no
such filter, so our rules are tighter than their practice.

References are private and only looked at. Style and method may be taken over, pictures never.

## 3. Palette

Base colour, sRGB, written by `palette.py` from `materials.py`. These are the only colours for these materials. Tolerance for the median of a finished material on open surface: 3 L, 4 C, 3 degrees of hue.

| Name | sRGB | L, C, h | Use |
|---|---|---|---|
| `gdi_main` | 102,86,42 | 37, 28, 89 | half of all GDI paint |
| `gdi_light` | 123,104,50 | 45, 33, 89 | a quarter |
| `gdi_dark` | 71,61,36 | 26, 17, 89 | a quarter |
| `gdi_pale` | 129,112,63 | 48, 30, 91 | trims, emblem, at most 5 % |
| `gdi_shade` | 56,48,31 | 20, 12, 87 | second paint: undersides, recessed walls |
| `gdi_sand` | 128,108,68 | 47, 25, 85 | patches of bleached paint inside a plate |
| `gdi_olive` | 88,78,50 | 33, 18, 91 | patches of old, dull paint |
| `gdi_brown` | 86,65,40 | 29, 19, 74 | patches of an older coat |
| `nod_main` | 78,78,76 | 33, 1, 110 | half of all Nod plating |
| `nod_light` | 90,89,88 | 38, 1, 75 | a quarter |
| `nod_dark` | 67,66,65 | 28, 1, 75 | a quarter |
| `nod_panel` | 110,109,106 | 46, 2, 97 | stone-grey parts (radar mound, domes, gate wings), at most a quarter |
| `steel_light` | 168,167,161 | 68, 3, 103 | trims, caps, doors |
| `steel` | 150,149,143 | 62, 3, 103 | steel of **both** factions |
| `steel_dark` | 116,114,110 | 48, 2, 91 | frames |
| `gdi_red` | 84,40,31 | 22, 25, 38 | worn red primer: walls behind pipes, roof between machinery; at most a tenth of a building |
| `primer` | 58,58,59 | 24, 1, 290 | bared metal where paint has flaked |
| `machinery` | 52,51,49 | 21, 1, 91 | frames, joints, fans, open machinery |
| `gap` | 25,23,22 | 8, 1, 54 | gaps, slots, openings; the darkest value there is |
| `concrete` | 138,137,114 | 57, 13, 107 | all slabs, walls and pavement, both factions |
| `concrete_light`, `concrete_rim` | 149,148,124 / 115,111,84 | 61 / 46 | clouds in the middle / towards the rim |
| `stain` | 136,110,57 | 48, 33, 84 | ochre stains, the typical dirt of the original |
| `mud` | 83,65,40 | 29, 19, 77 | wheels, tracks, soles, lowest part |
| `rust` | 111,63,43 | 32, 28, 48 | next to machinery only |
| `soot` | 43,39,36 | 16, 3, 66 | below vents, round wounds |
| `team` | 156,155,152 | 64, 2, 97 | under the team mask |
| `warning` | 187,143,33 | 62, 60, 84 | with `gap` as its black |
| `polished` | 177,177,173 | 72, 2, 110 | bare metal that shines: factory door, pistons |
| `rubber` | 47,43,40 | 18, 3, 66 | tyres, tracks, hoses |
| `glass` | 31,39,44 | 15, 5, 245 | all windows and canopies |

- **As dark as the original sprite; only the team colour may be brighter.** Compare hull, metal, door and concrete with the sprite before a repaint is shown: at most 3 L and 5 degrees of
  hue apart. Team colour may be 5 to 8 L lighter: that contrast is what makes a building stand out. GDI paint is olive rather than orange (h 85 to 95 in the picture). **[S]**
- **These are colours of the texture, not of the picture.** The sun of the game lifts sunlit paint by about 20 L. The first palette, taken straight from the colours of the
  original's voxel models (GDI main L 54, team 76, concrete 60), looked like pastel plastic with white concrete. It became 8 to 10 L darker **[G]**, and
  GDI paint again 10 to 18 L darker beside the sprite **[S]**.
- **Steel and concrete are slightly warm** (C 2 to 11), because the sky of the game colours neutral grey blue. **[G]**
- **Where the hues come from.** GDI: ochre of the voxel models L 49 to 63, C 36 to 51, h 81 to 85; Rewire L 49 and 58, h 88; hue 87 is the version the user preferred
  ("less red"). Nod: voxel steel L 29 to 33, Rewire L 36 and 41. Steel in the original is neutral grey on both sides (C 0), Nod uses more and darker
  steel. Concrete: Rewire L 60, original slabs 26 to 35 L lighter than the building. [M] The exact choice inside those ranges is ours [D][T].
- **GDI shows two yellows**: the fixed paint, browner and darker, and team colour, which is clean and lighter. Never paint a bright gold yourself: that is
  the place of the team colour. The old value (196,140,52) of our guide was such a gold.
- No tinted steel (lilac, blue, olive), no second concrete. The blue-grey of module caps and depot pad is steel under the sky, not a paint.
- An asset may have **one accent of its own** (blue strip of the Upgrade Center, copper tank of the refinery, violet of the Firestorm Generator).
  It is named as such in the asset file.

## 4. Values and contrast

| Lit picture, sprite scale (17 px per metre), without slab | GDI building | Nod building | GDI vehicle | Nod vehicle |
|---|---|---|---|---|
| Median L | 40 (33-48) | 33 (26-40) | 40 (34-55) | 32 (24-36) |
| Range, 5 to 95 % | 53 (45-75) | 52 (39-62) | 70 (55-75) | 54 (41-69) |
| Darker than L 20 | 12 % | 22 % | 20 % | 21 % |
| Grey pixels (C below 8) | 27 % | 61 % | 32 % | 78 % |
| Strongest colour, C at 95 % | 44 | 62 | 50 | 61 |
| Contrast of detail of 6-12 / 12-24 / 24-47 cm | 3.8 / 4.2 / 3.7 | 3.3 / 3.9 / 3.5 | 4.7 / 5.1 / 4.2 | 3.8 / 4.1 / 3.4 |

[M], median and the usual range of the originals. The December audit measured a range of 32 to 48 and a contrast shortfall of 20 to 50 % between 12 and 47 cm.

- **Every asset needs all three**: real dark (`gap`, `machinery`), its middle paint, and something light (trim, slab, team colour).
- The missing contrast sits at **12 to 50 cm**: plates, hatches, trims, slots, dark gaps, bands. More fine noise does not help.
- Neighbouring materials differ by at least 10 L; neighbouring plates of one paint by 7 to 11 L. (Sprites 3 to 8, Rewire 3 to 10; Westwood's
  barracks render, 16 L, is the exception.) With steps of 6 L the plates could not be told apart in the game. **[G]**
- **Patches inside a plate**: faded and dull paint, 0.3 to 0.8 m, ragged border, +-7 L on GDI paint, +-6 on team paint, +-4 on Nod. **A patch ends at the seam of its plate**; every plate has its own.
  That is what makes it worn paint and not camouflage. Without them the building looked like clay. **[G]**
- **What makes a building pop**, all in `finish()`: ink in inner corners, sides 5 L darker than tops, the lowest metre up to 9 L darker.
  **No light line along outer edges and none beside seams**: we tried both and they look drawn. Dark painted edges were tried too: burnt dashes when thin, soot when
  soft. An edge is light only where it is worn, in short ragged places. The ground does the rest: it is darker and duller than every building. **[S]**
- No other gradient over a whole wall. The original has none. [M]
- Buildings may be lighter or darker as a whole. They may not be made of different stuff.

## 5. Plates and lines

![Right](texturing/01_right.png)

**Layout**
- A plate is 0.5 to 2 m on buildings, 0.25 to 0.8 m on vehicles. On one wall the largest is at least three times the smallest in area.
- Plates follow the structure: edges of the form, floors, doors, ribs. On slopes and round bodies lines run along the form or to one point (Nod).
- Lines meet as a **T**, not as a cross. Never equal spacing. **Never rows of similar plates with shifted joints: that is a brick wall** (it was our first try).
- A hatch, vent, number or emblem lies **inside one plate** and never across a seam.
- Tones: half main, a quarter light, a quarter dark. A tone belongs to a whole plate and changes at a seam.
- Nod has **no patchwork**: bands of 0.8 to 1.3 m along the form, 5 L apart.

**Lines: three kinds, nothing else**

| Kind | Width | Strength | How |
|---|---|---|---|
| Gap between two volumes | 6 to 12 cm | `gap` | modelled, or painted where it is flat |
| Seam in a plate, building | 5 cm walls, 6 cm roofs | 11 L darker on average: a core of 2 to 3 cm in a soft shadow **[S]** | texture and normal map, 6 mm deep |
| Seam in a plate, vehicle or aircraft | 3 cm, hatches 2 cm | 12 L darker | texture and normal map, 3 mm deep |

- An evenly soft line looks engraved in clay close up; an evenly thin one vanishes when zoomed out. The core with its shadow works for both. **[G]**
- Never a black line inside a plate.
- Use the widths in the table for each class. A 1 cm seam keeps about a fifth (roofs) to a third (walls) of its contrast at medium zoom and vanishes. [calculated]
- Vents: 3 to 6 slots in `gap`, 5 cm slot, 4 cm bar, in a frame of the darker tone.
- Rivets: none as a pattern. Single large bolts (6 cm or more) on hubs and flanges only.

**Texture or mesh.** Plate tones, seams, hatches, vents, stripes, numbers, windows that lie flat and all wear are texture. Mesh is for what changes the outline, casts a
shadow of its own or moves: frames, ribs, pipes, lamp housings, deep doors. No thin extra plates laid on a wall.

## 6. Materials

Roughness and metallic are fixed per material. Mottling is a soft change of tone over about 0.6 m; grain is finer than 5 cm.

| Material | Mottling, grain | Roughness | Metallic | Belongs to it |
|---|---|---|---|---|
| GDI paint | +-2.8 L, +-3.4 L; patches of sand, olive and brown | 0.40 | 0 | plates in three tones, seams, flakes at edges, stains at the foot |
| Nod plating | +-3 L, +-3 L | 0.32 | 0 | bands, few long lines [T] |
| Team paint | +-2.8 L, +-3.6 L; no other colours | 0.33 | 0 | whole parts, dust and flakes at edges |
| Steel | +-3.5 L, +-3 L | 0.36 | 1 | trims, frames, caps; no plates |
| Polished metal | clouds +-12 L | 0.20 | 0.75 | few parts: factory door, pistons, Stealth Generator's ball |
| Machinery | +-2.5 L, +-2.5 L | 0.42 | 0 | quiet; it is the dark outline |
| Bare spots | bright steel, borders of dark primer | 0.34, primer 0.62 | 1, primer 0 | where paint has flaked |
| Concrete | clouds +-6 L, speckle +-4.5 L | 0.92 | 0 | see section 8 |
| Rubber | +-2 L | 0.85 | 0 | mud on the outer face |
| Glass | flat | 0.07 | 0 | follow the reference for framing, keep the glass clean |
| Dirt of any kind | | 0.88 | 0 | lies on all of them |

**Clean metal is glossy, dirt on it is matt.** That difference makes painted metal look like painted metal. The first test had 0.62 to 0.70 for all paint and was called dull and matt. Roughness
changes by +-0.15 in soft clouds, and every sheet is dented by up to 9 mm over about 30 cm (`DENT`), so that light breaks up on it instead of lighting it evenly. **[G]**

**Metallic is 0 or 1, nothing between**, except on borders: half metal looks like grey plastic. Paint, primer and dirt are 0, bare steel is 1 and has a light colour, since that colour is its
reflection. The one exception is polished metal at 0.75, which keeps the factory door from mirroring the sky. It needs a calm sky without a sun in it. **[S]**

## 7. Wear and dirt

An asset picks one step for the whole body. **`used` is the normal case.** The numbers are our starting values. [D][T]

| | clean | used | heavy |
|---|---|---|---|
| For | Banshee, Stealth Tank, lab-like buildings, team paint | nearly everything | Harvester, refinery, Tick Tank skirt, Devil's Tongue |
| Stains and mud, share of the body | 2 % | 6 % | 12 % |
| Flakes, share of the paint | 0 | about 4 % | about 8 % |
| Streaks per wall | 0 | below vents only | below vents and at two or three seams |

- **Stains**: soft, 0.2 to 0.5 m; at the foot, in corners, at the rim of slabs. On concrete and Nod `stain`; on GDI paint `mud`, since `stain` is almost the colour of the paint. **[G]** The most typical dirt of the original. [M]
- **Flakes**: ragged bites of 3 to 25 cm down to dark `primer`, in clusters at edges, corners and seams, with a paler rim; on an open face only where a cluster runs out. Never evenly scattered. **[G]**
- **Worn edges, in moderation**: short ragged chips on some edges and corners, most of every edge plain. Never along a whole edge, never on all edges of a part. **[S]**
- **Runs**: 5 to 15 cm wide, 0.2 to 0.6 m long, straight down; they start under a seam, an edge or a vent and fade out. Never over the full height.
- **Settled dirt**: ragged, up to 0.3 m wide, along about half of the seams, and where volumes meet. It ties the seams to the surface. **[G]**
- **Mud**: wheels, tracks, soles up to the knee, lowest 15 % of a hull, ragged border. **Soot**: below exhausts and vents, one or two places.
- **Dust on grey metal**: `gdi_olive`, `stain` and `soot` in thin streaks along the slope. `rust` in blotches on grey turns pink under our sky. **[T]**
- **Rust**: at most 2 % of the visible surface, always at machinery, feet or pipes.
- Dirt lies **over** team colour, numbers and stripes, at half strength on team colour.
- "Too clean" is answered with stains at the foot, darker gaps, one more plate tone and flaked paint at edges and seams. Not with noise over everything.

## 8. Ground slabs, walls, pavement

- One concrete for both factions, L 57 in the texture and about 69 in the game, the lightest large surface and the calmest: contrast about a third of the building's. [M]
- Ochre stains within 0.5 m of the rim, ragged; the middle stays clean. **No tiles, no joints and no drawn cracks**: thin lines over the slab
  look like pen strokes. Its life comes from fine speckle, soft weathered fields and traffic. **[G]**
- Straight edges with cut corners, or a clean ellipse. The outline is never wavy.
- Used areas only where used: in front of a vehicle door the warning field, prints of tracks (`tracks`) that fan out from the door to the front **and to both sides**, up to the rim of the slab (`curve`), faded: they are seen on the second look, not the first **[S]**, a smear of rubber, at most two oil stains. **[G]**
- Walls, gate posts and pavement use the same concrete, so that wall, gate and tower join without a change of colour. Pavement gets clouds and stains too; blank is wrong.

## 9. Team colour

- Whole parts: caps, rings, ribs, domes, doors, one roof panel. On Nod also lines of 12 to 18 cm along an edge, which draw the outline. No scattered small patches.
- Share of the visible surface: GDI 12 to 25 %, Nod 10 to 25 %; signature buildings up to 45 % (Construction Yard, Hand of Nod). Originals: 22 % and 15 % in the median. [M]
- `team` under the mask, 60 to 72 L; no plate tones, hardly any dirt; a dark seam where it ends.
- Everything the player owns shows some, addons too. Walls and sandbags do not, as in the original.

## 10. Lamps, windows, numbers, stripes

- Lamps: 0 to 8 per asset, 6 to 20 cm. Headlights and work lamps warm white (255,236,200), tail lamps (190,24,16). Blue-white only for energy: Firestorm, laser, EMP.
- Match the reference for glass, frames and spacing. Paint shallow dark windows directly on the wall.
  Only add a frame if visible in the reference. Keep deep openings and moving shutters in the model.
  See the [Nod War Factory example](texturing/WORKLIST.md#examples) for frameless glazing on sloped walls.
  Reserve lit office windows for civilian buildings.

- Numbers and emblems: from `paint_lib` only, large, one per side, on a quiet plate, worn like the paint below them.
- Warning stripes: `warning` and `gap`, equally wide; stripe 8 cm on vehicles, 25 to 30 cm on ramps. At most two places per asset.

## 11. Damaged state

- Follow the damaged sprite for the position and extent of each break. Keep the surviving surfaces
  consistent with the healthy model, including team markings. In the measured examples roughly three
  quarters of the building retained the original paint. [M]
- Use a dark interior, jagged exposed metal and local soot around a breach. Check at game zoom that the
  damage is legible without darkening the whole building. Place cracks in the slab where the reference
  shows them.

## 12. GDI, Nod; buildings, vehicles, aircraft

| | GDI | Nod |
|---|---|---|
| Leading paint | ochre, three tones per wall | dark grey, nearly one tone |
| Lines | plates, hatches, frames | few, long, along the form |
| Steel, share | about 25 % | about 50 %, darker |
| Wear | stains, flakes at corners | faint streaks, stains at the foot |
| Never | speckles, wooden boards, orange | ochre paint, brown clouds, bark |

- Vehicles take the **same paint** as the buildings of their side. They have fewer tones (one per part, 6 to 9 L apart), stronger seams and more dark parts.
- **Vehicles need finer wear than buildings.** The first MCV had the marks of a building: bare patches of 20 cm and dirt that filled every corner. Use `size=0.45`
  for `flakes` and `chips`, `finish(..., 0.4)`, `contact(..., 0.3)`, `grime(..., 0.5)`, `seams="flap"` for hatches and `rim=0.020` for raised plates. **[T]**
- Lamps are a dark housing with a lens painted in its face, bright in the middle; a whole box in one light colour looks like a toy block. **[T]**
- A vehicle that is part of a building (the MCV in the Construction Yard) is painted by the same functions as the vehicle, in its own coordinates (`turned`). **[T]**
- Aircraft are the cleanest. Flakes lie along the direction of flight.
- Camouflage: Westwood's renders have it on GDI vehicles and aircraft, never on buildings; the sprites have none. We leave it out. [D]

## 13. Technical rules

### Masters and runtime textures

Keep **2048 × 2048 source maps** for new or repainted model surfaces outside the game repository,
alongside the Blender sources. Keep base colour with its team mask, normal, ORM and any emission together.
Keep higher-resolution originals if supplied. Some earlier recipes produced only smaller maps. Repaint or
rebake from the source when revisiting those assets. Enlarging a small export cannot recover missing detail.

| Stage | What to keep or measure |
|---|---|
| Authoring | Keep the 2K PNGs and matching UVs before making any smaller game copies. The [radar repaint](GUIDE.md#repainting-the-accepted-gdi-radar) shows how to keep full-size dish masters. |
| Painting | `SIZE` sets the output resolution per variant. `DOUBLE = True` supersamples the paint and shrinks it back to `SIZE`. This alone saves no separate master. Leave `FAST` unset for final output. |
| Runtime | Choose the WebP resolution by projected detail and surface area. Start around 140 texels per metre (typical range 100–185). Compare adjacent parts for consistent sharpness. Small lamps, doors or dishes can use smaller maps. |

For a recipe without a separate master step, set the relevant variants to 2048 for the source bake and
keep the result in a separate authoring folder. Make reduced copies in the installation work folder only
when the smaller version preserves the UV layout and reads clearly in Redot. Keep the team mask in alpha
and the three ORM channels separate. Compare the installed model at normal zoom with nearby faction assets.
See [Export and import](../../docs/model-authoring-contract.md#export-and-import).

### Surface response

- Apply occlusion once. Use `AO_IN_COLOUR = 0.0` for new recipes and store occlusion in ORM.
  Check the recipe, `Painter.save()` and the shader for duplicate shading. Keep contact dirt within
  0.15 m of a crease, at most a quarter darker. Leave directional light to the engine.
- No value darker than `gap` or lighter than sRGB 240.
- Set hue and brightness through the shared palette. Reserve `GRADE` for existing colour corrections.
- Inspect oblique roofs and distant moving parts in Redot. Compare the source with the imported map
  and check normal maps, roughness and mipmaps before compensating with heavier seams or noise.

## 14. Order of painting

1. Materials by part, from the palette. Look at it at game size: do the big areas read? If not, no detail will save it.
2. Plate layout by hand: list of plates with tone. Then seams from the preset.
3. Team parts.
4. Vents, hatches, windows, stripes, number or emblem; one centre of interest per side, two thirds quiet.
5. Wear step: stains, mud, streaks, flakes, in this order, each at its cause.
6. `finish()` over everything but slabs, lamps and torn metal. Occlusion, normal map and roughness come from the same data, not by hand.
7. Carry the original materials into the damaged version. Align soot, exposed metal and fractures with the
   actual breaks. Compare the intact and damaged references side by side at the same zoom.
8. Check the installed WebPs on the in-game terrain. If the hull melts into the ground, inspect its value
   against the sprite and a nearby faction building. If glass, painted armour and bare metal look alike,
   check roughness and metallic separately before changing the palette.

## 15. Mistakes to avoid

![Wrong](texturing/02_wrong.png)

- Speckles all over; even grids; brick patterns; long streaks that read as wood or bark; soft clouds of 1 m that read as camouflage.
- One roughness for everything, no metal: dull and matt. Paint in one even tone: a toy.
- Drawn lines on a slab.
- Seams of 1 cm; rivet rows; noise as "texture"; a bright line along every edge.
- Copying the nearest finished asset file and changing its numbers. Our six different styles come from exactly that.
- Changing a shared palette to fix a single asset. Compare several examples under the same light. Change shared materials only when the problem recurs across the group.
- Fixing light with paint. Check exposure, metallic and roughness, then compare the affected asset against its neighbours.

## 16. Checklist before an asset is shown

Compare the model with four finished assets of its faction using the game camera in Redot.

1. Would you think another person made it? Squint, then look at it in grey.
2. Do all colours come from the palette, with at most one named accent?
3. Real dark, middle and light all there? Team colour in whole parts, share in range?
4. Can you name the centre of interest and the quiet areas?
5. Plates of different sizes, no grid, no bricks, no boards? Nothing across a seam?
6. Does every stain, streak and chip have a cause?
7. Still readable at 17 px per metre beside the original sprite or voxel view?
8. Day and night; a red, a yellow and a dark blue owner.
9. Where section 4 covers the asset class, check its ranges. Explain deviations in more than three measures.
10. Check the saved masters, installed WebPs and, where applicable, the regenerated cameo after a repaint.
