# Texturing guideline

> **Draft.** The layout rules are measured; the exact colours, the amount of wear, "shadow only once" and grey steel as non-metal are still being tested in
> the game, first on the GDI War Factory. Do not repaint other models by it yet.

How every ReSun model is textured, so that all of them look as if one art team had made them. It replaces the paint rules of `GUIDE.md`.
Shapes, sizes, rigs and export stay in `GUIDE.md`; channels and file formats in `docs/model-authoring-contract.md`.

It rests on a study of December 2026: the original sprites and voxel models (69 assets, measured pixel by pixel), 267 renders and concept
drawings by Westwood, the layered textures and scenes of the Rewire mod, an audit of our own 86 models, and published practice.
Marks: **[M]** measured, **[D]** our decision where the sources differ or are silent, **[T]** still to be tested on real models in the game.
L, C, h are lightness (0 to 100), colourfulness and hue in CIE Lab. "Lit" is a finished picture, "base" the base colour texture.

![Palette](texturing/00_palette.png)

## 1. The idea in ten sentences

1. **Same material, same recipe, everywhere.** An asset chooses materials and places plates; it never invents a colour, a noise or a seam.
2. The set is held together by **one palette, one contrast range, one line width and one detail size**, not by equal shares of each paint. [M]
3. **Calm base paint.** Contrast comes from form, dark gaps, steel, team colour and the light slab, not from noise in the paint. [M]
4. GDI is **blocks of ochre plates in three close tones** beside grey steel and near-black machinery.
5. Nod is **one dark skin** whose lines and streaks follow the form, with red as separate parts and edge lines.
6. Plates have **clearly different sizes and follow the structure**. Never a grid, never bricks, never boards.
7. **Nothing that should be seen is smaller than 3 cm** on walls and 4 to 6 cm on roofs. Smaller things are left out.
8. **Dirt has a cause and a place**: foot, corner, rim, below a vent, contact edge. Two thirds of every surface stay quiet.
9. **No light in the paint.** The game's sun moves around our units; shadows belong to the engine.
10. An asset is finished when it **stands beside four others of its faction without standing out**, at the game camera.

## 2. Where the original decides, and where we differ

| Question | Follow |
|---|---|
| Where are team colour, steel, dark gaps, slab, lamps? | the **sprite** or voxel model |
| How does the inside of such an area look? | Westwood's **renders**: barracks, war factory, Hover MLRS, Carryall, Nod radar, EMP Cannon, Tick Tank, Banshee |
| How do we keep the set together? | **Rewire's method**: three base textures and fixed presets for the whole set |
| How worn is it? | **more than the sprites**, which have almost no visible wear, less than our refinery and dropship have today [D] |

Not models for colour or surface, although they are Westwood's: the renders of the GDI Power Plant (white brick), GDI Radar (black speckle), Orca Bomber
(lemon yellow), the early Wolverine, and everything in coloured light. Westwood was not uniform; the 256 colours of the game hid it. We have no
such filter, so our rules are tighter than their practice.

References are private and only looked at. Style and method may be taken over, pictures never.

## 3. Palette

Base colour, sRGB. These are the only colours for these materials. Tolerance for the median of a finished material on open surface: 3 L, 4 C, 3 degrees of hue.

| Name | sRGB | L, C, h | Use |
|---|---|---|---|
| `gdi_main` | 151,126,66 | 54, 36, 87 | half of all GDI paint |
| `gdi_light` | 169,141,77 | 60, 38, 87 | a quarter |
| `gdi_dark` | 134,111,59 | 48, 32, 86 | a quarter |
| `gdi_pale` | 183,158,99 | 66, 34, 88 | trims, emblem, at most 5 % |
| `gdi_shade` | 107,86,49 | 38, 25, 82 | second paint: undersides, recessed walls, bared primer |
| `nod_main` | 78,78,76 | 33, 1, 90 | half of all Nod plating |
| `nod_light` | 90,89,88 | 38, 1, 90 | a quarter |
| `nod_dark` | 67,66,65 | 28, 1, 90 | a quarter |
| `nod_panel` | 110,109,106 | 46, 1.5, 90 | stone-grey parts (radar mound, domes, gate wings), at most a quarter |
| `steel_light` | 151,150,148 | 62, 1, 90 | trims, caps, doors |
| `steel` | 120,119,117 | 50, 1, 90 | steel of **both** factions |
| `steel_dark` | 85,85,83 | 36, 1, 90 | frames, bare metal in chips |
| `machinery` | 45,44,42 | 18, 1.5, 90 | frames, joints, fans, open machinery |
| `gap` | 28,27,26 | 10, 1, 90 | gaps, slots, openings; the darkest value there is |
| `concrete` | 148,145,129 | 60, 9, 100 | all slabs, walls and pavement, both factions |
| `concrete_light`, `concrete_rim` | 164,161,146 / 130,124,104 | 66 / 52 | clouds in the middle / towards the rim |
| `stain` | 141,115,74 | 50, 27, 80 | ochre stains, the typical dirt of the original |
| `mud` | 101,82,53 | 36, 20, 80 | wheels, tracks, soles, lowest part |
| `rust` | 111,63,43 | 32, 28, 48 | next to machinery only |
| `soot` | 43,39,36 | 16, 3, 75 | below vents, round wounds |
| `team` | 187,187,187 | 76, 0 | under the team mask |
| `warning` | 214,171,41 | 72, 67, 87 | with `gap` as its black |
| `rubber` | 47,43,40 | 18, 3, 75 | tyres, tracks, hoses |
| `glass` | 31,39,44 | 15, 5, 250 | all windows and canopies |

- **Why these values.** GDI: ochre of the voxel models L 49 to 63, C 36 to 51, h 81 to 85; Rewire L 49 and 58, h 88; hue 87 is the version the user preferred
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

[M], median and the usual range of the originals. Ours today: range 32 to 48, and 20 to 50 % too little contrast between 12 and 47 cm.

- **Every asset needs all three**: real dark (`gap`, `machinery`), its middle paint, and something light (trim, slab, team colour).
- The missing contrast sits at **12 to 50 cm**: plates, hatches, trims, slots, dark gaps, bands. More fine noise does not help.
- Neighbouring materials differ by at least 10 L; neighbouring plates of one paint by 4 to 8 L, never more than 10. (Sprites 3 to 8, Rewire 3 to 10. The strong
  patchwork of Westwood's barracks render, 16 L, is the exception and not our model.)
- No gradient over a whole wall. The original has none. [M]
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
| Seam in a plate, building | 5 cm walls, 6 cm roofs | 9 L darker than its plate | texture and normal map, 4 mm deep |
| Seam in a plate, vehicle or aircraft | 3 to 4 cm | 14 L darker | texture and normal map, 3 mm deep |

- Never a black line inside a plate. No painted light edge beside a seam: the normal map does it and turns with the light.
- Nothing narrower than 3 cm. A 1 cm seam, our usual one today, keeps about a fifth (roofs) to a third (walls) of its contrast at medium zoom and vanishes. [calculated]
- Vents: 3 to 6 slots in `gap`, 5 cm slot, 4 cm bar, in a frame of the darker tone.
- Rivets: none as a pattern. Single large bolts (6 cm or more) on hubs and flanges only.

**Texture or mesh.** Plate tones, seams, hatches, vents, stripes, numbers, windows that lie flat and all wear are texture. Mesh is for what changes the outline, casts a
shadow of its own or moves: frames, ribs, pipes, lamp housings, deep doors. No thin extra plates laid on a wall.

## 6. Materials

Roughness and metallic are fixed per material. Mottling is a soft change of tone over about 0.6 m; grain is finer than 5 cm.

| Material | Mottling, grain | Roughness | Metallic | Belongs to it |
|---|---|---|---|---|
| GDI paint | +-3 L, +-0.5 L | 0.70 | 0 | plates in three tones, seams, stains at the foot |
| Nod plating | +-3 L, +-1 L, fine streaks along the form +-2 L | 0.62 | 0 | bands, few long lines |
| Team paint | +-2 L, none | 0.62 | 0 | whole parts, cleanest paint of the asset |
| Steel | +-3 L, none | 0.50 | 0 | trims, frames, caps; no plates |
| Polished metal | clouds +-6 L | 0.30 | 1, base above sRGB 180 | few parts: factory door, pistons, Stealth Generator's ball |
| Machinery | +-1 L, none | 0.65 | 0 | quiet; it is the dark outline |
| Concrete | clouds +-5 L, +-1.5 L | 0.92 | 0 | see section 8 |
| Rubber | +-2 L | 0.85 | 0 | mud on the outer face |
| Glass | flat | 0.12 | 0 | lighter frame; no dirt, no noise |

Metallic is 0 or 1. Grey "steel" is painted or dull metal and gets 0. Full metal needs something to reflect and turns dark without it: check polished parts in the game first. [T]

## 7. Wear and dirt

An asset picks one step for the whole body. **`used` is the normal case.** The numbers are our starting values. [D][T]

| | clean | used | heavy |
|---|---|---|---|
| For | Banshee, Stealth Tank, lab-like buildings, team paint | nearly everything | Harvester, refinery, Tick Tank skirt, Devil's Tongue |
| Stains and mud, share of the body | 2 % | 6 % | 12 % |
| Chips, share of the paint | 0 | 1 % | 3 % |
| Streaks per wall | 0 | below vents only | below vents and at two or three seams |

- **Stains**: soft, 0.2 to 0.5 m, 5 to 8 L, colour `stain`; at the foot, in corners, at the rim of slabs. The most typical dirt of the original. [M]
- **Chips**: 6 cm or larger, `gdi_shade` or `steel_dark`; only at outer corners, door edges and where something rubs. Never spread over a face, never a line along every edge.
- **Streaks**: 8 to 15 cm wide, 0.2 to 0.6 m long, straight down; they start at a vent, bolt or seam and fade out. Never over the full height.
- **Mud**: wheels, tracks, soles up to the knee, lowest 15 % of a hull, ragged border. **Soot**: below exhausts and vents, one or two places.
- **Rust**: at most 2 % of the visible surface, always at machinery, feet or pipes.
- Dirt lies **over** team colour, numbers and stripes, at half strength on team colour.
- "Too clean" is answered with stains at the foot, darker gaps and one more plate tone. Not with noise over everything.

## 8. Ground slabs, walls, pavement

- One concrete for both factions, L 60, the lightest large surface and the calmest: contrast about a third of the building's. [M]
- Ochre stains within 0.5 m of the rim, ragged; the middle stays clean. 4 to 6 thin cracks or joints that spread from the door, 4 cm, 7 L darker. **No tiles.**
- Straight edges with cut corners, or a clean ellipse. The outline is never wavy.
- Used areas only where used: tyre marks and the warning field in front of a door.
- Walls, gate posts and pavement use the same concrete, so that wall, gate and tower join without a change of colour. Pavement gets clouds and stains too; blank is wrong.

## 9. Team colour

- Whole parts: caps, rings, ribs, domes, doors, one roof panel. On Nod also lines of 12 to 18 cm along an edge, which draw the outline. No scattered small patches.
- Share of the visible surface: GDI 12 to 25 %, Nod 10 to 25 %; signature buildings up to 45 % (Construction Yard, Hand of Nod). Originals: 22 % and 15 % in the median. [M]
- `team` under the mask, 70 to 82 L; no plate tones, hardly any dirt; a dark seam where it ends.
- Everything the player owns shows some, addons too. Walls and sandbags do not, as in the original.

## 10. Lamps, windows, numbers, stripes

- Lamps: 0 to 8 per asset, 6 to 20 cm. Headlights and work lamps warm white (255,236,200), tail lamps (190,24,16). Blue-white only for energy: Firestorm, laser, EMP.
- Windows: `glass` in a lighter frame. No lit office windows; that is the look of civilian buildings.
- Numbers and emblems: from `paint_lib` only, large, one per side, on a quiet plate, worn like the paint below them.
- Warning stripes: `warning` and `gap`, equally wide; stripe 8 cm on vehicles, 25 to 30 cm on ramps. At most two places per asset.

## 11. Damaged state

- **Three quarters of the building stay exactly as they were.** No soot film, no darker paint overall. [M]
- One to three wounds of 1 to 2 m with a jagged edge: inside `gap` and dark rust, edge light bare metal, soot within 0.3 m. They must be seen at the game camera: ours today
  darken the building but add no contrast.
- Things crack and break; they do not bend. Cracks keep the team colour. The slab breaks into pieces at the rim.

## 12. GDI, Nod; buildings, vehicles, aircraft

| | GDI | Nod |
|---|---|---|
| Leading paint | ochre, three tones per wall | dark grey, nearly one tone |
| Lines | plates, hatches, frames | few, long, along the form |
| Steel, share | about 25 % | about 50 %, darker |
| Wear | stains, chips at corners | faint streaks, stains at the foot |
| Never | speckles, wooden boards, orange | ochre paint, brown clouds, bark |

- Vehicles take the **same paint** as the buildings of their side. They have fewer tones (one per part, 6 to 9 L apart), stronger seams and more dark parts.
- Aircraft are the cleanest. Chips lie along the direction of flight.
- Camouflage: Westwood's renders have it on GDI vehicles and aircraft, never on buildings; the sprites have none. We leave it out. [D]

## 13. Technical rules

- **Texel density**: 140 per metre, allowed 100 to 185. The size of the texture follows from the surface, not from taste. Parts of one asset within 10 %.
- Paint at double size and shrink, also for 2048.
- **Shadow only once.** Today it is applied up to three times: in the recipe, in `Painter.save()` and by the shader. Rule: occlusion goes into the ORM texture; the base
  colour gets only contact dirt within 0.15 m of a crease, at most a quarter darker. Nothing in the paint depends on the direction of a face. [T]
- No value darker than `gap` or lighter than sRGB 240.
- Hue and brightness are set in the palette. `GRADE` is a repair for old assets and disappears with the library.
- In the game (checked in the code, effect to be tested [T]): `TeamColor.gdshaderinc` samples without the anisotropic filter that the ground has, so roofs are softer than they need to be; the
  imports leave `roughness/src_normal` empty, so nothing softens glitter in the distance.

## 14. Order of painting

1. Materials by part, from the palette. Look at it at game size: do the big areas read? If not, no detail will save it.
2. Plate layout by hand: list of plates with tone. Then seams from the preset.
3. Team parts.
4. Vents, hatches, windows, stripes, number or emblem; one centre of interest per side, two thirds quiet.
5. Wear step: stains, mud, streaks, chips, in this order, each at its cause.
6. Occlusion, normal map and roughness come from the same data, not by hand.
7. Damaged version: a copy plus wounds.

## 15. Mistakes to avoid

![Wrong](texturing/02_wrong.png)

- Speckles all over; even grids; brick patterns; long streaks that read as wood or bark; soft clouds of 1 m that read as camouflage.
- Seams of 1 cm; rivet rows; noise as "texture"; a bright line along every edge.
- Copying the nearest finished asset file and changing its numbers. Our six different styles come from exactly that.
- Correcting one asset after a remark such as "too dark". **Change the palette or the material and repaint the whole group**, or say why this asset is an exception.
- Fixing light with paint. If everything looks washed out, it is the light, not the texture.

## 16. Checklist before an asset is shown

Beside four finished assets of its faction, at the game camera:
1. Would you think another person made it? Squint, then look at it in grey.
2. Do all colours come from the palette, with at most one named accent?
3. Real dark, middle and light all there? Team colour in whole parts, share in range?
4. Can you name the centre of interest and the quiet areas?
5. Plates of different sizes, no grid, no bricks, no boards? Nothing across a seam?
6. Does every stain, streak and chip have a cause?
7. Still readable at 17 px per metre, and next to the original sprite?
8. Day and night; a red, a yellow and a dark blue owner.
9. Measured: at most 3 of the 8 values of section 4 outside their range. More is allowed only with a reason (own character), not by accident.
