# Modelling guideline

How the shapes of ReSun's buildings, vehicles and aircraft are built, so that all of them look like one set.
`TEXTURING.md` does the same for paint, `GUIDE.md` explains the scripts, `docs/model-authoring-contract.md` the files and
budgets. Where `GUIDE.md` says something else about shapes, this file wins.

**Status: in use.** The GDI Construction Yard and the MCV were built by these rules and accepted in December 2026. How the other models
measure up is in `modelling/WORKLIST.md`.

Every rule carries its source, so that you know how much to trust it:

| Mark | Meaning |
|---|---|
| **[S]** | measured on the original sprites and voxel models |
| **[R]** | measured or seen on Westwood's renders and concept art |
| **[W]** | measured on finished Rewire scenes |
| **[P]** | published by other studios, engine or hardware makers |
| **[T]** | our own visibility test with the game's camera and sun |
| **[O]** | measured on our own 86 models, December 2026 |
| **[U]** | decided in review of our models |
| **[C]** | our conclusion, not measured |

## 1. The idea in ten sentences

1. The sprite decides **which** design it is, the render decides **how** its parts are built. [R]
2. A building is 1 or 2 large volumes, a few medium ones and about ten small ones; everything else is texture.
3. If a model looks too simple, add a **medium volume** or thicken what is there. Never add small plates.
4. One part per asset is the hero: it is bigger than it would really be, and it makes the black shape recognisable.
5. GDI is upright, blunt and stands on a slab. Nod leans in, is pointed and grows out of the ground.
6. Nothing free-standing is thinner than 5 cm, and legs get thicker downwards.
7. Upper edges of large blocks get a modelled chamfer; a baked rounding of 1 cm cannot be seen in the game.
8. Every part starts inside its neighbour or ends in a foot, socket or flange.
9. Few openings, but deep and dark.
10. The model is judged in plain grey, at game size, next to finished models, before any paint.

## 2. Which source decides what

| Question | Ask |
|---|---|
| Layout, proportions, height, team areas, what moves | sprite or voxel model |
| How a part is built, how parts meet, thickness, what is behind a door | Westwood's render of the asset, then of a relative |
| How to simplify, how many parts are enough, backs | Rewire, for method only: never its layout |
| What is visible at all | the tables in this file |

The renders of these assets show another design than the game and are no guide to layout: GDI power plant, GDI helipad, the
silo concepts, the refinery plan, early Wolverine and Titan, the Orca Bomber cut-outs. [R]

## 3. What the player sees

| Zoom at 1080p | Pixels per metre | One pixel is |
|---|---|---|
| closest | 108 | 0.9 cm |
| normal | 54 | 1.9 cm |
| widest | 22 | 4.6 cm |

- Design at 45 to 54 pixels per metre, then check at 22 and 108. One pixel of the original sprite is 5.9 cm.
- The camera looks down 30° from +X and -Y. On a low building half of what is seen is roof; from a height of about 0.4 of
  the side upwards, the two walls together show more than the roof. [S] [T]
- The -Y wall and the roof are sunlit, the +X wall is in shade: there depth has to come from the shape, not from shadows.

## 4. Volumes: large, medium, small

Counted on the visible picture, without the slab:

| Class | Share of the picture, each | GDI | Nod | Together |
|---|---|---|---|---|
| Large | 10 % or more | 2 to 3 | 1 to 3 | 50 to 65 % |
| Medium | 3 to 10 % | 3 to 6 | 2 to 5 | about 20 to 30 % |
| Small | 0.5 to 3 % | 8 to 12 | 6 to 10 | about 15 % |
| Smaller | under 0.5 % | texture | texture | Rewire's scenes hold half of their objects here, for 2 % of the picture |

Sources: 33 Rewire models [W], 17 renders [R], 23 buildings from the sprites [S]; they agree within a part or two. Exceptions are
tall stacks (GDI radar) and walkers, which are chains of medium parts.

- **Richness comes from medium volumes**: a door drum, a porch, a roof block, a knee drum. That is where the renders differ from a
  model that looks "too simple". [R]
- Small parts sit together in one or two groups on the roof, bow or turret. Large faces stay empty for the paint. [R]
- Equal parts come in twos or threes, in rows of 3 to 8 at most, all the same size. [S] [W]
- Not five blocks of the same size: then nothing leads the eye.

![Four versions of one building](modelling/00_volumes.png)

A has no leading volume. B and C read at once, also at game size. D is C with 70 small plates: 840 more triangles, only noise.

## 5. Form of the two sides

| | GDI | Nod |
|---|---|---|
| Body | block, drum, half vault, cut from flat faces | cone, mound, folded skirt, shell |
| Walls, from the ground | body 75 to 90°, plus **one** planned slope of 40 to 65° | towers 76 to 85°, halls 55 to 66°, skirts 40 to 60°, very flat ones 25 to 40° |
| Upwards | tiers set back 10 to 35 cm; trays may lean out about 15° | keeps narrowing; at half the height a sixth of the base is left |
| Base | slab with straight edges and cut corners | meets the soil with limbs, fins or a skirt |
| Structure | outside: frames, ribs, foot blocks, ring caps | is the skin: folds, ribs from top to bottom |
| Ends | cut off, blunt | pointed, on a foot or socket |
| Symmetry | parts are symmetric, the group is not | one axis or centre, broken by one limb |
| Curves | in one direction only: arch, drum | in two directions: shell, neck |
| Signature | 1 to 3 ring caps of 1.2 to 1.5 m | 3 to 6 limbs that reach the ground |

- **How steep is a GDI wall?** Sprites and Rewire have mostly upright bodies, the renders of the war factory and barracks lean 45 to 66°.
  So: upright by default, the slope where the sprite of that building shows it. [S] [R] [W]
- Angle alone does not tell the sides apart; base, structure and ends do. [R]
- Refinery, silo and construction yard are one design for both sides in the original. Our variants differ in paint and base. [S]
- Vehicles: GDI is one long block with a wedge nose that fills 91 % of its rectangle from above. Nod is a narrower core between
  pods, wheels or tracks (76 %), about 20 % shorter. [S]
- For a unit the render wins over the voxel model as soon as they differ in form; the voxel model only gives the size. The first MCV followed the
  voxels and was rejected. [U]
- Aircraft: GDI is a fat body with separate ducts on short thick wings. Nod is one flowing body whose wings grow out of it. [S] [R]

## 6. Proportions

**Buildings** [S]

- Low: halls 1.6 to 1.8 m, 90 % of the mass below 1.1 m (GDI) or 1.4 m (Nod). Height comes from **one** thing: dish, chimney, tower, tail.
- The body covers 40 to 50 % of the footprint, 50 to 70 % with the slab. Nothing passes the left or right corner of the footprint.
- With an exit the body stands at the back and the slab fills the front.
- Hero part: 40 to 60 % of the footprint's width, at least 1.2 m. [W] [S]
- Doors for vehicles 2.0 to 2.4 m wide and 1.0 to 1.4 m high. Walls 1.0 m, gates 1.25 to 1.5 m, GDI tower 1.35 m.

**Units** [S]

| | |
|---|---|
| Length : width : height | GDI about 2.65 x 1.35 x 0.95 m, Nod 2.1 x 1.25 x 0.9 m; measure the voxel model |
| Tracks or wheels | 20 to 33 % of the width on each side; 12 to 18 cm above the ground |
| Turret | 45 to 65 % of the hull's length; never a small box on a large hull |
| Barrel | 12 to 24 cm thick, whatever the real calibre would be |
| Nose | lower than the rear, about half of the full height at the front fifth |
| Walker's legs | half or more of the height; shin at least 0.3 m or 28 % of the body's width, foot 40 % |

- **Against chicken legs:** dark core, separate armour in front with a gap, a visible drum at the joint, the shin wider at the bottom,
  a foot with toes up to three times as long as the shin is wide. [R] [S] [U]
- Units are too large beside buildings, and that is right: an ordinary vehicle is half to two thirds as high as a hall, Titan and
  Mammoth Mk. II are taller. Do not correct it. [S]

## 7. Thickness

| Part | Never under | Good |
|---|---|---|
| Antenna, rail, cable | 5 cm | 6 to 8 cm |
| Free plate, fin, rib | 8 cm | 10 to 15 cm |
| Strut, leg of a mast | 8 cm | 12 to 20 cm |
| Pipe | 10 cm | 12 to 20 cm |
| Barrel | 12 cm | 12 to 25 cm |
| Frame, girder, door cheek on a building | 15 cm | 20 to 40 cm |
| Roof sheet or cap that hangs over | 8 cm | 9 to 17 cm |
| Any carrying part of a building | 15 cm | 24 cm and more |
| Slab | 2 cm | 3 to 5 cm |

![Poles and pipes at 30 pixels per metre](modelling/02_thin_parts.png)

- 5 cm is one pixel at the widest zoom: thinner parts break up into dots and flicker. [T] Real sizes do not matter here; Blizzard,
  Lemon Sky and the Age of Empires teams all enlarge thin parts and role parts on purpose. [P]
- At most 5 % of the outline is thinner than 35 cm. [S]
- Rewire's later versions made the same parts thicker each time (collar disc 7 to 13 cm, masts 1 to 3 cm radius). [W]

## 8. Edges

| Modelled chamfer, one flat face | What it does |
|---|---|
| 4 cm | a full line of light along the edge |
| 6 to 10 cm | a visible narrow face: main edges of buildings |
| 12 cm and more | changes the outline: use it as a shape, not on every edge |

![Chamfers at 45 pixels per metre](modelling/01_chamfers.png)

Above: modelled. Below: only baked into the normal map.

- **Chamfer the 10 to 20 edges that matter**: upper edges of large blocks, rims, door frames, the top of a wall. The rest stays sharp;
  in Rewire's models only 0 to 25 % of the edge length has a chamfer. [W]
- GDI 5 to 8 cm, Nod 3 to 6 cm, units about 1.5 % of their length but at least 3 cm. [W] [R]
- No chamfer where a block meets the ground: it would seem to float. [T]
- **The baked rounding (`BEVEL`) of 0.8 to 1.5 cm is invisible** at 30 to 60 pixels per metre; 4.5 to 6 cm would show, and still weaker than a
  modelled 2 cm. Leave it for close views and do not count on it. [T] (Tested in Blender with matte paint, not in the game.)

- Keep sloped ends in one plane, and bends either clearly sharper than `SHARP` or not there at all: a small bend is shaded smooth, and the part looks
  like a pillow. [U]

## 9. Depth

Three depths are enough [W]: **5 cm** a line, **8 to 17 cm** a step, **23 to 39 cm** a storey.

- Openings: one to three per building, dark inside, at least 40 cm deep. [S] Smaller doors, windows and vents are 15 to 40 % of
  their smaller side deep; under 15 cm they look painted, so paint them. [T]
- A recess deeper than about half of its opening hides what is in it (the war factory's door was "too far inside"). [T] [U]
- Doors stand in a frame, drum or porch that is thicker than the door and sticks out 15 to 50 cm. [S] [R]
- Something hanging over by 10 to 30 cm makes a dark line below it and separates two volumes better than a seam does. [R] [W]

## 10. Modelled or painted

| Height or depth from the surface | Do |
|---|---|
| under 5 cm: seams, rivets, hatches, slats, stripes, plates, signs | paint it |
| 5 to 8 cm | paint it, unless it breaks the outline or moves |
| 8 to 12 cm: rims, ribs, caps, kerbs | model it if there are few and they belong to a large form |
| over 12 cm, holes from 15 cm | model it |

- Nothing shorter than about 25 cm is worth a mesh, except lamps and what stands free against the ground or sky. [W] [T]
- **No extra plates laid on a wall.** In versions that were rejected such plates covered 11 to 17 % of the picture, in accepted ones 0 to 5 %. Limit: 5 %, never
  over 10 %. [U] [O] In Rewire's scenes parts under 30 cm use a third of the triangles for
  2 to 4 % of the picture. [W]
- Emblems, bolts, brick lines, corrugation, trusses: always paint. [W] [R]

## 11. How parts meet

- A part that stands on or against another one **starts inside it**. Never let two faces lie in one plane: they flicker. [W]
- Every pipe ends in a wall, a ground socket or a flange, after one or two bends. Every strut and leg has a foot 1.5 to 4 times as wide. [R]
- What moves has a round part on its axis and a gap of 4 to 5 cm around it. [R] [T]
- After building, remove what is hidden: faces inside other parts and under the slab. `prune` does most of it.

- A part that belongs to another asset (the MCV in the Construction Yard) is built and painted by that asset's own functions, so both stay the same.
  Leave out what the building hides, such as the belly between the tracks. [U]
- Ask of every small shape in a render what it **does**. The bar at the tip of the MCV's crane was its folded hook. [U]

## 12. The kit

Shared parts have **fixed sizes** in all assets. That is what makes different buildings share one scale. [W]

| Part | Size |
|---|---|
| GDI ring cap on a drum | 1.2 to 1.5 m across, 0.35 to 0.5 m high; 1.4 m is the usual one |
| Fan in a cup | 0.5 to 0.9 m, 6 to 12 blades, no deeper than a third of its width |
| Roof lamp on a bracket | 18 cm across, 30 cm long, on both sides |
| Large pipe | 12 to 20 cm; steel stacks 25 to 34 cm |
| Nod fin | 10 to 25 cm thick, 0.5 to 1 m long |
| Nod collar or mouth ring | 1.2 to 1.7 m |
| Joint drum of a walker | 0.22 to 0.38 m |
| Track pod | 0.3 to 0.35 m wide |

Sizes come from the sprites and renders; keep the sprite's size where it is clearly another one. Kit parts are small volumes only. Large and
medium ones are designed for each building, otherwise all buildings look alike.

**Today every asset draws its own**: lamps in 46 assets from about 60 functions, six different wheels, floors from 2 to 19 cm high. [O] Helpers for the
shapes are in `assets/kit.py`; for a part it does not have, take the one from a finished model with the right size, do not draw a new one. New
floors: top at 5 cm.

## 13. Triangles

Budgets: vehicle or aircraft 2,500, small building 4,000, large 8,000, damaged 10,000 (`docs/model-authoring-contract.md`). They are upper
limits, not aims: Rewire's buildings need only about 2,000 to 2,300 visible triangles, and our war factory 1,464.

| Across | Sides of a round part |
|---|---|
| pipe, mast, barrel to 0.25 m | 6 to 8 |
| 0.4 to 0.7 m | 10 to 12 |
| 1 m | 16 |
| 1.6 m | 16 to 20 |
| 2.5 m | 24 |
| 4 m and more | 24 to 32 |

- The number of parts does not decide: 230 are fine on the refinery, 280 were too many on an earlier war factory, because there most were plates. [O]
- Our counts are fine; many triangles are too **small**. At normal zoom about two thirds of the visible ones cover less than 8 pixels, and small
  triangles cost more to draw. Fewer small parts help twice. [T] [P]
- The automatic LOD removes almost nothing from models of separate hard-edged parts, so the full model must be right for the widest zoom. [T]
  (Calculated outside the game.)
- One mesh for everything that stands still, one more for each part that moves; at most ten per asset. [P]

## 14. Moving parts and buildup

- A moving part is a closed body of its own with its pivot on the axis, hinge or ground; no part belongs to two moving groups. [W]
- GDI is assembled: slab, blocks, unfolding parts, equipment, ring caps and antennas last. Nod grows: the body rises out of the ground in the
  first fifth to half of the time, then the limbs swing down one by one, dirt last. [S]
- So build ribs, fins, petals, panels and storeys as separate bodies from the start. Total time about 2 seconds. [U]

## 15. Damaged state

- The same model, same place, same height. Damage **takes away**; nothing bends or leans. [S] [U]
- Two or three wounds of 0.8 to 1.0 m, together about a fifth of the surface, and at least one of them in the outline. [S]
- Where: roof, rims, mouths, ends of limbs, stacks. Feet, slab and frames stay. GDI breaks in panels and holes, Nod at the ends of its limbs
  and in vertical tears. [S]
- In the hole: a dark back, one or two beams of 10 cm or more, a broken edge at least 8 cm thick with sharp corners, never a soft bowl. [P] [W]
- What broke off lies next to the place, inside the footprint. [S]

## 16. Order of work

1. Look at all references at full size. Write down the volumes: large, medium, small, the hero part, the angles, the openings.
2. **Draw the wireframe on the sprite** (`trace.py`, below), or on the flat views of the voxel model for a vehicle. The numbers of the
   first shape come from it, not from a guess.
3. Build only the large and medium volumes. Lay the model's edges over the sprite (`trace.py model`), correct, repeat. Look at them **grey and black** at 54 and 22 pixels per metre beside two finished models of the same
   side. Do not go on before the shape is right.
4. Add openings, overhangs and feet, then the small groups.
5. Chamfer the edges that matter, thicken what is too thin, remove hidden faces, check the triangles.
6. Separate what moves; damaged version by cutting the finished model.
7. Only now paint (`TEXTURING.md`).

### The wireframe

The sprite is enlarged ten times and the edges of every large and medium volume are drawn on it **in metres**, so the drawing is a measurement.

1. `trace.py grid <id>`: the ground in metres and height rulers on the sprite. Look at the render next to it: it tells what the pixels are.
2. Start with what stands on the ground: a point there has z = 0, so one pixel gives x and y (`trace.py at <id> <px> <py> z=0`). Then go up:
   an edge straight above a known corner has its x and y, the pixel gives z. A slope is known by its two ends.
3. Write `trace.json`: one entry per volume (hall, tower, block, slot, ramp, chimney, slab), with the outline that is pushed through the
   building where there is one. Six to fifteen volumes; also openings and the ends of ribs, not rivets.
4. `trace.py lines <id> trace.json`: every line must lie on the edge it means, within a pixel. Correct until it does. Check with a second
   feature (does the far end fit as well?): a wrong depth fits at one end only.
5. Build with these numbers. `trace.py model <id> <work> trace.json` draws the model's edges over the sprite and prints the overlap, the four
   outer ends and the distance of every volume. Aim: overlap above 0.93 (0.90 with thin masts or soft Nod shapes), ends within 1.5 px,
   volumes within 1 px in the middle and 2 px for 90 %. `--sprite 02_damaged` does the same for the wounds.

Where the player asked for something else than the sprite, the player's word counts; say so in the asset file. The wireframe gives size and
place only: bevels, thickness, depth of openings and materials come from the render and from this guide.

## 17. Mistakes to avoid

| Mistake | Instead |
|---|---|
| Too simple, so small plates were added | one medium volume, or thicker frames |
| Parts laid on a wall like stickers | start inside the wall, or paint it |
| Real thickness of pipes, masts, barrels | table in section 7 |
| Thin legs, narrowing downwards | section 6 |
| Every edge rounded by the bake, none in the mesh | chamfer 10 to 20 edges |
| Door far inside its opening | 15 to 40 % of its smaller side |
| Nod building as an upright box, GDI block that narrows like a cone | section 5 |
| Several towers of similar height | one hero part |
| Pipe that ends in the air or at the surface | into a socket |
| Round knobs with many sides | 6 to 8 sides, or paint |

## 18. Checklist before an asset is shown

- [ ] Recognisable as a black shape at 22 pixels per metre, next to the other models of its side.
- [ ] One hero part; 1 to 3 large, 2 to 6 medium volumes; small ones in one or two groups.
- [ ] Edges laid over the sprite with `trace.py model`: overlap, ends and volumes inside the limits of section 16.
- [ ] Angles, base and ends fit the side (section 5).
- [ ] Nothing free-standing under 5 cm, carrying parts and legs by the tables.
- [ ] Chamfers on the main upper edges, none at the ground.
- [ ] No plates, seams or emblems as geometry; nothing under 25 cm without a reason.
- [ ] Every part starts in another one or has a foot; no two faces in one plane; no step under 1 cm between two parts (it shows as a dotted line).
- [ ] Triangles within the budget, sides of round parts by the table.
- [ ] Damaged version: same height, sharp broken edges, wound in the outline.
