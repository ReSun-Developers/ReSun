## ADDED Requirements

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
