## MODIFIED Requirements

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

## ADDED Requirements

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
