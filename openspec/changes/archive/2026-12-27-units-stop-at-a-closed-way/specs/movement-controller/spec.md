## ADDED Requirements

### Requirement: Closed way
A ground unit SHALL NOT enter a building that appears on its path after the path was planned. It SHALL plan again before that building and take another way when there is one. When there is none, it SHALL stop on its cell, or on a free cell beside it when another unit has that cell, and emit `pathfinding_failed` once. A new order without a way SHALL end the move before it in the same manner. A unit that is inside a building SHALL keep its path, because that is its way out.

#### Scenario: Building closes the gap
- **WHEN** a unit is on its way through the only gap in a wall and a building closes it
- **THEN** the unit stops in front of it, becomes idle and never stands on a cell of the building

#### Scenario: Straight infantry leg
- **WHEN** a building appears in the middle of a straight leg of an infantry path
- **THEN** the soldier plans again before the building

#### Scenario: Longer way round
- **WHEN** the gap closes and another gap is open
- **THEN** the unit goes through the other gap to its target and `pathfinding_failed` is not emitted

#### Scenario: Gap opens again
- **WHEN** the building is gone and the unit gets a new order
- **THEN** it goes through the gap

#### Scenario: Produced unit
- **WHEN** a vehicle leaves the factory over the factory's own cells
- **THEN** it reaches its exit cell

### Requirement: Waiting for units in the way
When other units and not a building close the only way, the unit SHALL wait on its cell in `WAIT` and look up to ten times, 0.6 seconds apart, whether they have gone. It SHALL go on without a new order when they have. After that the order SHALL end like at a closed way. It SHALL NOT start a path search while the obstacle is still there. `stop()` SHALL end the wait at once.

#### Scenario: Obstacle leaves
- **WHEN** a vehicle parked in the only gap leaves after two seconds
- **THEN** the waiting unit goes on to its target

#### Scenario: Obstacle stays
- **WHEN** the vehicle stays in the gap
- **THEN** the order ends after about six seconds and `pathfinding_failed` is emitted once

### Requirement: Shared dead ends
A path search that found no way SHALL be remembered for a short time, and another unit with the same locomotor SHALL use its result instead of an own search when its start and its goal are near those of that search and connected to them. It SHALL search itself when a cell that was closed for that search is open for it, and when its goal is a cell that is taken. A change to building cells, terrain heights or bridges SHALL drop the results, and so SHALL one second of game time.

#### Scenario: Group before a closed gap
- **WHEN** 24 units lose the same way in the same moment
- **THEN** they need fewer than 24 searches together

#### Scenario: Unit with another way
- **WHEN** one unit is shut in and another one near it is not
- **THEN** the second one still finds its way

#### Scenario: Obstacle that does not stop everybody
- **WHEN** enemy infantry in the only gap stops a vehicle, and a crusher beside it gets the same order
- **THEN** the crusher drives through the gap

#### Scenario: Boarding round a wall
- **WHEN** two soldiers behind a wall are ordered into the same transport
- **THEN** both walk round the wall and board
