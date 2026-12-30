## ADDED Requirements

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
