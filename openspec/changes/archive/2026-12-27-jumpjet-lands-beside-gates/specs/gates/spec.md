## MODIFIED Requirements

### Requirement: Waiting at a gate
A ground unit SHALL stop before it enters a gate cell while the gate is not fully open. If the gate lets it through, it SHALL ask the gate to open and go on when it is open or gone. Otherwise it SHALL plan a new path, and stop if there is none. A path that only touches the corner of a gate cell SHALL NOT hold a unit up. A stop order SHALL end the wait at once, and SHALL NOT lead a unit into a gate that is not open. Flying units and units that dig SHALL ignore gates. A unit that moves off a taken destination cell, infantry that is sent to a full cell and an attacker that looks for a place to fire from SHALL NOT choose a gate cell. A jumpjet SHALL NOT land in a gate cell, whoever owns the gate and whether it is open or not; an order to do so SHALL end at the nearest cell where it can land. A bridge above a gate is no gate cell.

#### Scenario: Barrier still moving
- **WHEN** an own unit reaches a gate that is opening
- **THEN** it is in no gate cell before the gate is open

#### Scenario: Gate closes after the path was planned
- **WHEN** an enemy unit has planned its path through an open gate that closes before it arrives
- **THEN** the unit stops outside

#### Scenario: Gate removed while a unit waits
- **WHEN** the gate is sold or destroyed
- **THEN** the unit goes on, and the cells are free, with no gate and no reservation left

#### Scenario: Jumpjet ordered onto a gate
- **WHEN** a jumpjet is ordered onto a gate cell, or a gate is built below it before it lands
- **THEN** it lands beside the gate

#### Scenario: Jumpjet ordered onto a bridge above a gate
- **WHEN** a jumpjet is ordered onto a bridge cell with a gate below it
- **THEN** it lands on that cell of the bridge
