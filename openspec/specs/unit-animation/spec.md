# unit-animation Specification

## Purpose
How instanced units animate: clips authored in the unit's model are sampled into a pose texture, gameplay state selects the clip, and the vertex shader plays it per instance.

## Requirements

### Requirement: Body clips of instanced units
An instanced unit whose `ArtData` lists body clips SHALL play them on its MultiMesh instance. Skinned meshes, meshes animated as nodes, and spinning parts inside the body SHALL all follow the source animation. Units without body clips SHALL render through the static path, with custom data beyond the owner colour left at 0. A model that lacks a listed animation SHALL log a warning and play the clips it has.

#### Scenario: Poses match the source
- **WHEN** a clip of a model with skinned and rigid parts is baked
- **THEN** its vertices, posed at any time of the clip, match the engine's own playback of that animation, apart from the angle at which a turning part starts

#### Scenario: Fast rotor
- **WHEN** a clip spins a rotor by 60 degrees between two of its keys
- **THEN** the rotor keeps its size and turns in the right direction

#### Scenario: Unit without clips
- **WHEN** a unit without body clips is registered
- **THEN** it uses the same mesh, material and custom data as before

### Requirement: Gameplay state selects the clip
A unit SHALL play `IDLE` while it stands and `MOVE` while it is in motion, both looping: it drives or walks, turns before or during a move, or, with a locomotor that `steps_to_turn`, turns to aim. `FIRE` SHALL play once per shot and then return to the looping clip. A unit in motion SHALL ignore `FIRE`. `DIE` SHALL play once and be final. Without a move clip the unit SHALL keep idling, and without an idle clip it SHALL show its rest pose. Animation SHALL NOT influence the simulation, and SHALL pause with it.

#### Scenario: Walk and stop
- **WHEN** a unit starts moving and later stops, for any reason
- **THEN** it shows `MOVE` and then `IDLE`

#### Scenario: Fire once
- **WHEN** a standing unit fires
- **THEN** `FIRE` plays to its end once and the unit returns to `IDLE`

#### Scenario: Model loads during a move
- **WHEN** a unit's model finishes loading while the unit is already moving
- **THEN** it shows `MOVE`

#### Scenario: Squad out of step
- **WHEN** several units start to walk on the same tick
- **THEN** they are at different points of the walk cycle

#### Scenario: Match clock restarts
- **WHEN** the match clock is reset while units exist
- **THEN** their clips continue

#### Scenario: Walker turns to aim
- **WHEN** a standing walker turns its body to a target
- **THEN** its `MOVE` clip plays during the turn, goes on from the step where it last stopped, and `FIRE` plays with the first shot after it

### Requirement: Fog ghosts hold their pose
A unit frozen as a fog ghost SHALL keep the pose it had when it entered fog, also after it is destroyed there. When it is seen again it SHALL show its current clip.

#### Scenario: Frozen and revealed
- **WHEN** a walking enemy enters fog and is later revealed
- **THEN** its ghost shows one unchanging pose, and the revealed unit shows its current clip

#### Scenario: Destroyed in fog
- **WHEN** a unit is destroyed while it is a fog ghost
- **THEN** the ghost keeps its pose and no death animation plays

### Requirement: Corpses
A ground unit that dies in view and has a `DIE` clip SHALL leave its instance behind until the clip has played and 90 more ticks have passed. The entity itself SHALL be removed exactly as without a clip. The number of corpses SHALL be limited to 128, and a corpse SHALL give up its slot when a living unit needs it. Units removed alive, killed out of sight, or killed in the air SHALL leave no corpse.

#### Scenario: Death in view
- **WHEN** a visible soldier with a `DIE` clip is killed
- **THEN** its cell, selection and kill credit are handled at once, and its instance plays `DIE`, lies still and disappears

#### Scenario: Too many corpses
- **WHEN** a corpse would exceed the limit
- **THEN** the oldest corpse disappears

#### Scenario: Full bucket
- **WHEN** a unit needs a slot in a full bucket that holds a corpse
- **THEN** the corpse disappears and the unit gets the slot

#### Scenario: Unit loads into a transport
- **WHEN** a unit is removed without dying
- **THEN** no corpse remains

#### Scenario: Unit leaves a transport
- **WHEN** a unit that was taken out of the scene tree is put back
- **THEN** it is drawn as an instance again and its clips follow its state

### Requirement: Turning parts keep their size and direction in a clip change
A new clip SHALL blend over from the pose shown before. A part that turns on through a clip, such as a wheel, rotor, drill or barrel, SHALL keep its size and stay on its axle during the blend, and SHALL NOT turn backwards. In a clip that does not turn it, it SHALL stand at the angle at which the move clip stopped (the idle clip, if the unit has no move clip), and the next move clip SHALL go on from there. If a new clip has the part at another angle, the part SHALL catch up within the blend in the direction in which it turns. A clip that starts while the blend before it still runs SHALL blend from whichever of its two poses weighs more. All other parts SHALL blend evenly from pose to pose, including parts that a clip scales to nothing, limbs that circle, and links of a track belt.

#### Scenario: Vehicle stops
- **WHEN** a vehicle stops with its wheels at any angle
- **THEN** the wheels stand still at that angle and keep their size

#### Scenario: Wheel on a moving axle
- **WHEN** a vehicle stops whose wheel sits on an arm that swings in the move clip
- **THEN** the wheel stands on its axle

#### Scenario: Vehicle starts
- **WHEN** a standing vehicle starts to move
- **THEN** its wheels turn at the speed of the move clip from the first tick on, without a jump

#### Scenario: Shot is interrupted
- **WHEN** a unit moves off while the fire clip turns its barrel
- **THEN** the barrel finishes its turn within the blend and keeps its size

#### Scenario: Walker starts
- **WHEN** a walker starts to walk
- **THEN** its legs blend from standing to walking, and their joints stay closed

### Requirement: Track belts run with the ground
The texture of a belt that a unit's model marks SHALL move along the belt as far as the ground under it passes by, taken from the way that the unit really moved: ahead, backward, and per side while it turns. A way to the side, a change of height and a flight below a Carryall SHALL NOT move the belts. A belt SHALL stand while the unit stands. A fog ghost SHALL keep its belts as they were. This SHALL work with and without body clips, and SHALL NOT need a node or a draw call per unit.

#### Scenario: Drive
- **WHEN** a unit speeds up, drives on slow ground, uphill and through a curve
- **THEN** the lugs on the ground stay where they are on the ground

#### Scenario: Turn on the spot
- **WHEN** a unit turns to the left where it stands
- **THEN** its right belts run ahead and its left belts run back, each as far as its middle moves over the ground

#### Scenario: Reverse
- **WHEN** a unit moves backward
- **THEN** its belts run backward

#### Scenario: Stop
- **WHEN** a unit stands, or is pushed aside
- **THEN** its belts stand

### Requirement: Belts are marked by name
A mesh object or a bone whose name starts with `belt__` and the length of one repeat in whole millimetres SHALL be a belt, whatever follows after a `_` or `.`. A name with the prefix but without a length SHALL log a warning and be no belt. Direction and scale SHALL come from the mesh and its UV map. A model without a belt SHALL be baked with the same vertex channels and drawn with the same material and instance data as before.

#### Scenario: Copy in Blender
- **WHEN** the second belt of a model is called `belt__120.001`
- **THEN** both belts have a repeat of 0.12 m

#### Scenario: One mesh
- **WHEN** hull and belts are one skinned mesh and the bones of the belts have such names
- **THEN** only the vertices of these bones run, and the model stays one draw call

#### Scenario: No belt
- **WHEN** a model has no such name
- **THEN** its instances carry no further data

### Requirement: Harvesters show their load
A part of a unit's model whose object or bone name starts with `load__` and a way in whole millimetres SHALL be the load. What hangs from such an object or bone SHALL belong to the same load, whatever its own name. The model SHALL be made with a full hold, and the part SHALL sink straight down, in the axes of the model, by that way times the empty share of the hold, whatever kinds of resource are in it. This SHALL hold for every harvester, SHALL work with and without body clips, and SHALL NOT need a node or a draw call per unit. The part keeps its painted colour. A unit in fog SHALL keep the load that it was last seen with. A name with the prefix but without a way SHALL log a warning and be no load.

#### Scenario: Half full
- **WHEN** a harvester with room for 28 bales carries 14 and its model has a part `load__150`
- **THEN** the part is 75 mm lower than in the model

#### Scenario: Round
- **WHEN** a harvester harvests, drives to its refinery and unloads
- **THEN** the load rises bit by bit, stays, and falls bit by bit until it is out of sight

#### Scenario: Weed eater
- **WHEN** a weed eater collects veins and unloads them at the Tiberium Waste Facility
- **THEN** its load rises and falls in the same way

#### Scenario: Fog
- **WHEN** an enemy harvester fills up in the fog
- **THEN** its ghost shows the old load until the harvester is seen again

#### Scenario: No mark
- **WHEN** the model of a harvester has no such part
- **THEN** it looks the same whatever it carries
