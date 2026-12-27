## MODIFIED Requirements

### Requirement: Active unload is never evicted
The dock host SHALL evict its current docker after `stale_timeout` seconds without progress. Progress is a cell that the docker has not been on since it got the slot, the arrival on the dock cell, the start of the unload, and cargo unloaded. The travel time as such SHALL NOT count, however long the way is. While the current docker is actively unloading, the host SHALL NOT evict it for exceeding `stale_timeout`. The docker SHALL deposit its entire accepted cargo before the dock releases it; release SHALL occur only when cargo is empty, the cargo is rejected, or the docker is no longer valid.

#### Scenario: Full unload completes past the stale window
- **WHEN** a docked harvester with 28 bales of accepted cargo unloads at about 2.0 bales/s (about 14 s) with `stale_timeout = 5.0`
- **THEN** the dock SHALL NOT evict it mid-unload, no `dock_timeout` SHALL be emitted, and cargo SHALL reach 0 before `docker_undocked`

#### Scenario: Credits equal cargo bales times value
- **WHEN** the full load above completes
- **THEN** the refinery owner SHALL receive `28 x 25 = 700` credits and `TransportComponent.cargo` SHALL be empty

#### Scenario: Stuck docker is still evicted
- **WHEN** a docker occupies the dock and never begins or completes unloading within `stale_timeout`
- **THEN** the host SHALL still evict it and emit `dock_timeout`

#### Scenario: Rejected cargo still leaves
- **WHEN** a docker carrying an unaccepted resource category finishes the approach
- **THEN** the dock SHALL release it without depositing credits

#### Scenario: Long approach
- **WHEN** a partly loaded harvester is ordered to a refinery 18 cells away, about 7 s of driving, and there is a field next to it
- **THEN** it keeps the slot, arrives and unloads, and no `dock_timeout` is emitted

#### Scenario: Stuck on the way
- **WHEN** a harvester with the slot stands still, or moves to and fro between two cells
- **THEN** the host evicts it about 5 s later, and the next one in the queue unloads

## ADDED Requirements

### Requirement: An order to another host replaces the current dock
`seek_dock()` with a specific host SHALL cancel a dock at another host in any state, and start at the ordered one in the same call. The unloaded part of the cargo stays with the client. When the client already drives to, uses or queues at the ordered host, the call SHALL return true and change nothing: no new move, and the slot and the queue stay as they are. An order to a closed host SHALL NOT cancel the current dock.

#### Scenario: Another refinery
- **WHEN** the player orders a harvester that drives to, rotates at, unloads at or queues at one refinery to another one
- **THEN** it keeps its remaining cargo, heads for the ordered refinery, and the next harvester gets its old place

#### Scenario: The same refinery
- **WHEN** the player orders it to the refinery it already uses or waits for
- **THEN** it goes on, and keeps its place in the queue

#### Scenario: Refinery that is being sold
- **WHEN** the player orders a harvester that is docking to a refinery that is being sold
- **THEN** it stays with the refinery it has

### Requirement: Waiting units keep the dock reachable
`find_wait_cell()` SHALL return the nearest free cell that the unit can drive to from the dock cell, ignoring other units. A wait cell SHALL NOT touch the dock cell, a pad (bib) or impassable ground, and all wait cells SHALL have the same checkerboard colour, so that units on them cannot close a ring or a passage. Where no such cell is free, any free cell off the pads SHALL do. A client SHALL reserve its wait cell until it arrives, gets the slot, is cancelled or leaves the world. A harvester that has nothing to do and stands on a dock cell SHALL drive to a wait cell.

A docker with the slot that finds a unit idling on the dock cell SHALL send it to a wait cell and try again, unless that unit belongs to an enemy. Making room is not an order: the unit keeps its attack target or guard area.

#### Scenario: More harvesters than the surroundings hold
- **WHEN** five or ten harvesters are sent to one refinery with no field on the map, on open ground, in a corner of the map, or where the dock opens into a passage four cells wide
- **THEN** all of them unload, and the dock cell is free afterwards

#### Scenario: Unit parked on the dock
- **WHEN** an own unit idles on the dock cell while a harvester approaches
- **THEN** it drives off and the harvester unloads

#### Scenario: Tank that attacks from the dock
- **WHEN** an own tank with an attack order stands on the dock cell
- **THEN** it makes room and keeps its target

#### Scenario: Enemy unit parked on the dock
- **WHEN** an enemy unit stands there
- **THEN** it is not moved
