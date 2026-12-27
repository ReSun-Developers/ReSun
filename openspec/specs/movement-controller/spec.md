# movement-controller Specification

## Purpose

`MovementController` owns a unit's path following, arrival bookkeeping, and sub-slot booking.
This capability defines the public surface callers use to query movement state and issue moves,
so path-planning internals can move behind the interface.

## Requirements

### Requirement: MovementController public query surface

`MovementController` SHALL expose public queries for every fact production callers and tests
need, so no caller reads a private field: `get_state() -> State`, `is_idle() -> bool`,
`get_surface_level() -> int`, `is_exact_move() -> bool`, `has_sub_slot() -> bool`, and
`get_sub_slot_position() -> Vector3`. `get_state()` SHALL return the current movement state;
`is_idle()` SHALL be true exactly when the state is `IDLE`; `get_surface_level()` SHALL return the
surface level the unit currently stands on or is stepping onto; `is_exact_move()` SHALL report
whether the current move keeps its occupied destination; `has_sub_slot()` and
`get_sub_slot_position()` SHALL report the current booking.

#### Scenario: Idle query
- **WHEN** the controller is in `IDLE`
- **THEN** `is_idle()` is true and `get_state()` returns `State.IDLE`

#### Scenario: Surface level query
- **WHEN** a unit stands on a bridge deck at level 1
- **THEN** `get_surface_level()` returns 1

#### Scenario: Booking query
- **WHEN** a sharing unit has booked a sub-slot on its destination cell
- **THEN** `has_sub_slot()` is true and `get_sub_slot_position()` returns that sub-slot's world
  position

### Requirement: Named move intents

`MovementController` SHALL expose one named intent per production move shape and SHALL NOT
require callers to pass positional behaviour flags:

- `move_to(target)` — plain path move;
- `player_move(target, cost_cache, terrain, end_level)` — bounded player order with the path
  cost cache, terrain source, and destination level;
- `exit_move(target)` — move that may unblock building footprints (production exit);
- `approach(target)` — move that preserves a jumpjet's current vertical zone (combat approach);
- `board(target)` — exact-target move onto an occupied destination (transport boarding);
- `return_to(target, end_level)` — silent move back to a held position on its surface level
  (guard-area return).

One private implementation SHALL sit behind the intents, and a private re-target SHALL serve the
controller's own repair, blocked-arrival, wait-scatter, scatter, and nudge moves. The public
intents SHALL emit `movement_started`, except `return_to`, which carries no new order; the private
re-target SHALL NOT emit it. A re-target of the current move SHALL keep that move's destination
level.

A non-sharing unit ordered to the cell it already stands on SHALL settle onto the destination and
arrive; that order SHALL NOT be reported as a path failure and SHALL NOT send the unit to another
cell. A move that finds no path SHALL release the sub-slot it booked before emitting
`pathfinding_failed`.

#### Scenario: Plain move
- **WHEN** a caller invokes `move_to(target)`
- **THEN** the controller paths to `target` and emits `movement_started` once

#### Scenario: Player move is bounded
- **WHEN** `player_move` is called with an occupied destination outside the order area
- **THEN** the relocation spiral stays inside `BoundsSystem.is_in_order_area`

#### Scenario: Exit move unblocks buildings
- **WHEN** `exit_move` is called toward a cell covered by a building footprint
- **THEN** the building footprint does not block that path

#### Scenario: Approach keeps the zone
- **WHEN** `approach` is called on an airborne jumpjet
- **THEN** the jumpjet stays in its air zone for the approach

#### Scenario: Board keeps the occupied destination
- **WHEN** `board` is called toward an occupied transport cell
- **THEN** the destination is not relocated and arrival fires on the occupied cell

#### Scenario: Order to the unit's own cell arrives
- **WHEN** an idle harvester standing on a refinery's dock cell is ordered to dock there
- **THEN** `movement_started` and `arrived` are each emitted once and the unit does not leave the cell

#### Scenario: Failed move keeps no claim
- **WHEN** a sharing unit that is walled in is ordered to another cell
- **THEN** `pathfinding_failed` is emitted and no `CellReservation` claim remains on that cell

#### Scenario: Internal re-target is silent
- **WHEN** the controller re-targets itself after a blocked arrival or a nudge
- **THEN** `movement_started` is not emitted

#### Scenario: Return move is silent and keeps its level
- **WHEN** `return_to(target, 1)` is called on an idle unit standing on a bridge deck
- **THEN** the unit moves to `target` on level 1 and arrives without emitting `movement_started`

### Requirement: Sub-slot booking verbs

`MovementController` SHALL own sub-slot booking through two public verbs.
`place_at_sub_slot(cell, level = -1)` SHALL book a sub-slot for the cell at `level` (defaulting to
the unit's current surface), move the controller's parent to the booked world position on
success, and return whether the booking succeeded. `release_sub_slot()` SHALL drop the booking
and release every `CellReservation` claim held by the parent. Callers SHALL NOT read
`CellReservation` or compute a sub-slot position to snap a unit into place.

#### Scenario: Placement books and snaps
- **WHEN** `place_at_sub_slot(cell)` succeeds
- **THEN** the parent's world position equals the booked `CellSubPositions.get_sub_position(...)`
  and `has_sub_slot()` is true

#### Scenario: Full cell refuses placement
- **WHEN** every sub-slot on the cell is claimed
- **THEN** `place_at_sub_slot(cell)` returns false and the parent does not move

#### Scenario: Release drops booking and claims
- **WHEN** `release_sub_slot()` is called on a unit holding a claim
- **THEN** `has_sub_slot()` is false and the cell's claim count drops

### Requirement: Single arrival tail

Every move that reaches its destination SHALL finish through one shared arrival helper. The
helper SHALL clear the sub-slot booking and hybrid/landing flags, zero the speed ramp, set the
state to `IDLE`, release the SpatialHash cell reservation and all `CellReservation` claims, and
clear the debug path. It SHALL offer the cell-entry trigger and emit `arrived` only for a
completed move, not for `stop()` or `_finish_stop()`.

#### Scenario: Moving arrival announces
- **WHEN** a moving unit reaches its final waypoint
- **THEN** the state becomes `IDLE`, bookings and claims are released, and `arrived` is emitted

#### Scenario: Wait arrival announces
- **WHEN** a waiting unit's destination clears and it settles onto the destination
- **THEN** the same arrival bookkeeping runs and `arrived` is emitted

#### Scenario: Stop does not announce
- **WHEN** `stop()` completes
- **THEN** the same bookkeeping runs but `arrived` is not emitted

#### Scenario: Detached subscriber is safe
- **WHEN** an `arrived` subscriber detaches the mover (boarding a transport)
- **THEN** the post-arrival cell tracking is skipped and no freed parent is read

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

### Requirement: Shared destination

Of several units on their way to the same cell, the first one there SHALL keep it: a unit at its
destination SHALL NOT leave because of another unit that is still moving to that cell and can
go elsewhere. It SHALL still wait, and then look for the nearest free cell, when the cell is
occupied by a unit at rest, a unit with another destination, a unit that waits there for its way
to clear, an exact-target mover (boarding), a unit in flight, or a building that is solid for it.
Sharing units SHALL still ignore each other.

#### Scenario: Vehicles meet at one cell
- **WHEN** several vehicles are ordered to one cell and reach it at the same time
- **THEN** all come to rest, exactly one of them on the ordered cell and no two in one cell

#### Scenario: Destination taken at the last moment
- **WHEN** another vehicle is parked on the destination just before a vehicle gets there
- **THEN** the arriving vehicle comes to rest beside it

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
