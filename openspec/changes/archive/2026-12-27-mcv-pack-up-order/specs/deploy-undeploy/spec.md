## ADDED Requirements

### Requirement: Packed-up unit follows its order
When a structure is ordered to a ground position and packs up for it, the resulting unit SHALL drive there without a second order. The structure SHALL leave the world, and release its foundation cells, before the unit gets the order. An undeploy without a target SHALL leave the unit where it appears. A target without a path SHALL leave the unit idle and commandable.

#### Scenario: Order to a distant cell
- **WHEN** a selected Construction Yard is ordered to a free cell 12 cells away
- **THEN** it packs up, and the MCV drives to that cell and stays selected

#### Scenario: Order into the old footprint
- **WHEN** the ordered cell is part of the yard's own foundation
- **THEN** the MCV drives to that cell

#### Scenario: Unreachable target
- **WHEN** the ordered cell is enclosed by buildings
- **THEN** the MCV does not enter it, and follows the next order

#### Scenario: Group order
- **WHEN** two yards and a unit are ordered to one spot
- **THEN** all three end up around it, each on its own cell

### Requirement: The swap needs its source
A deploy or undeploy SHALL replace its source only if the source is still in play when the swap runs. When the source was destroyed, sold or unloaded with its world before that, in the same frame included, no unit or structure SHALL appear. A structure destroyed before its swap SHALL count as a destroyed building.

#### Scenario: MCV destroyed in the frame of the swap
- **WHEN** an MCV is destroyed after it starts to transform and before the yard appears
- **THEN** no yard appears and no cell is reserved

#### Scenario: Yard destroyed in the frame of the swap
- **WHEN** a yard is destroyed after it is folded up and before the MCV appears
- **THEN** no MCV appears, tech and trigger counts drop once, and the destroyed events are offered

#### Scenario: Match change in the frame of the swap
- **WHEN** the match world is removed between the order and the swap
- **THEN** neither a unit nor a structure appears in the next match
