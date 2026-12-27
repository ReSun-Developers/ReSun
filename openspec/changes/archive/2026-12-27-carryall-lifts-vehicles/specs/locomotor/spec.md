## ADDED Requirements

### Requirement: Flight and landing
A unit with an `is_fly` locomotor SHALL fly in a straight line to its target at `EntityData.flight_level`, or at `GlobalRules.flight_level` when that is 0, above the surface below. In the air it SHALL NOT block a cell. It SHALL come down on the topmost surface of the cell it stops on, and block that cell from the start of the descent.

It SHALL come down only on a cell inside the play area that no unit or structure occupies and that `Locomotor.landing_locomotor` can pass (empty: any terrain). For a target cell that does not fit, also if it was taken during the flight, it SHALL use the nearest one within 8 cells. Without one it SHALL stay in the air. Two aircraft SHALL NOT take the same landing cell, also if they arrive at the same moment. An aircraft that attacks SHALL stop on a cell within range that no other aircraft has taken. A move to a kept position (`approach`, `board`) SHALL NOT be relocated. When stopped it SHALL end on the next suitable cell.

#### Scenario: Over obstacles
- **WHEN** an aircraft is ordered across water and a structure that stop a vehicle
- **THEN** it flies straight over both and lands on the ordered cell

#### Scenario: Same cell for two
- **WHEN** two aircraft are ordered to one cell
- **THEN** they land on two neighbouring cells

#### Scenario: Group attack
- **WHEN** several aircraft attack one target from the same side
- **THEN** each fires from a cell of its own

#### Scenario: Stopped over water
- **WHEN** an aircraft is stopped over water near a shore
- **THEN** it lands on the shore

#### Scenario: Occupancy
- **WHEN** an aircraft flies over a cell
- **THEN** the cell is not blocked, and it is blocked once the aircraft has landed on it
