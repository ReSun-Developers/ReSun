## ADDED Requirements

### Requirement: Units ordered to one cell

A unit that gets a move order to a cell where it cannot stay SHALL be sent to a free cell beside
it at once. It cannot stay on a cell that is occupied, or to which another unit is already on its
way. The claim of that other unit SHALL end when its move ends, for whatever reason: arrival,
another order, a stop, its destruction, or when it is loaded. The destination of an enemy SHALL NOT
count, units that share cells SHALL NOT claim cells against each other, and an exact-target move
(boarding) SHALL keep its cell.

Every search for a free cell during a move SHALL go around the cell that was ordered, or around the
end of the way when the ordered cell cannot be reached. Of the free cells in the innermost ring that
has one, the unit SHALL take the nearest to itself. A cell whose terrain does not carry the unit
SHALL NOT count as free. The search SHALL go 12 cells far. Cells to which a straight way leads from
the ordered cell SHALL go first, and any other cell SHALL only be taken when there is none. When the
way to such a replacement closes and the unit already is within the relocation radius of the ordered
cell, it SHALL stay where it is. A unit that is farther away and finds no way to the replacement
SHALL drive to the ordered cell first, when nobody rests there and there is a way to it.
A unit at rest that makes room for another one SHALL NOT be sent to a cell that does not carry it.

A soldier whose way ends early SHALL take a place in the last cell of the way, or in the one before
it when that is full, and SHALL NOT go on straight to the cell that it cannot reach.

#### Scenario: Large group
- **WHEN** 20 vehicles are ordered to one cell in open terrain
- **THEN** each comes to rest in a cell of its own, one of them on the ordered cell, and none more than 3 cells away from it

#### Scenario: Cell another unit drives to
- **WHEN** a vehicle is ordered to a free cell to which another vehicle of the same player is on its way
- **THEN** it drives to a cell beside it

#### Scenario: Claim ends
- **WHEN** the first vehicle is stopped, destroyed, loaded or sent elsewhere, and then a second one is ordered to the cell
- **THEN** the second one drives to the ordered cell

#### Scenario: Group in front of a wall
- **WHEN** a group is ordered to a cell behind a wall whose only gap is on the far side, and there is a way to that cell
- **THEN** all of them get behind the wall

#### Scenario: River bank
- **WHEN** a group is ordered to a cell beside a river
- **THEN** all of them come to rest on that side, and none in the water

### Requirement: New path for a cell on the way

A unit SHALL plan a new path when the next cell on its path is closed: by a unit at rest that it
cannot share the cell with, or by a building that is solid for it. Units that only pass through the
cell SHALL NOT be a reason.

#### Scenario: Vehicles that meet
- **WHEN** two vehicles drive towards each other on one line
- **THEN** both get to their destination with the path they had from the start

### Requirement: Stop in a taken cell

`stop()` SHALL NOT leave a unit in a cell where it cannot stay, whatever the unit was doing: moving,
turning, waiting, or standing before a gate or a closed way. The unit SHALL go to the nearest free
cell. In a cell where it can stay, a unit that is not moving SHALL stop at once. A vehicle that has
no way to a free cell because units at rest stand all around it SHALL leave over them in a straight
line, but not over a building, a cliff or terrain it cannot enter. Without such a line it SHALL stay.

#### Scenario: Stopped while turning
- **WHEN** two vehicles are in one cell and one of them gets a stop order while it turns
- **THEN** both come to rest in cells of their own, side by side

#### Scenario: Stopped in a crowd
- **WHEN** the cell is taken and all cells around it are too
- **THEN** the vehicle comes to rest on the nearest free cell outside the crowd

### Requirement: Attack approach in a group

A ground unit that has to get closer to its target SHALL be sent to a free cell within the range of
its weapon: one that is not occupied, to which no other unit is on its way, and where a sharing unit
still finds a place. Of those nearest to the ideal place it SHALL take the nearest to itself.

#### Scenario: Group attacks one target
- **WHEN** ten vehicles, or ten soldiers, are ordered to attack one target that stands still
- **THEN** all of them get to a place from which they fire, and each vehicle has a cell of its own
