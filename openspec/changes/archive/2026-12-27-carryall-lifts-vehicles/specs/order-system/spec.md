## ADDED Requirements

### Requirement: Destinations a unit type refuses
A unit whose `EntityData.move_to_shroud` is false SHALL NOT take a move order of the local player to a cell in the shroud. Explored cells in the fog SHALL be accepted. When no selected unit that can move accepts the cell, the cursor SHALL be MOVE_BLOCKED and no order SHALL be produced. In a mixed selection the other units SHALL go.

#### Scenario: Unexplored cell
- **WHEN** only a Carryall is selected and the player points at a cell in the shroud
- **THEN** the cursor shows MOVE_BLOCKED and a click gives no order

#### Scenario: Mixed selection
- **WHEN** a Carryall and a tank are ordered to a cell in the shroud
- **THEN** the tank goes and the Carryall stays
