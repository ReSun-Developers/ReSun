# dock-host-client Specification

## Purpose
Docking between a host building (`DockHostComponent`) and its client units (`DockClientComponent`): finding a host, the slot and its queue, unloading, and release.

## Requirements

### Requirement: Dock interaction via HarvestComponent targeter
Dock interaction SHALL be handled by HarvestComponent's `get_order_for_target()` returning an ENTER order when the target has DockHostComponent. SelectionManager.request_dock() SHALL be removed. DockHostComponent.request_dock() remains as the low-level dock binding API (called by HarvestComponent's execute callback).

#### Scenario: Docking via order targeter
- **WHEN** a harvester is selected and cursor is over a DockHostComponent entity
- **THEN** HarvestComponent.get_order_for_target() SHALL return ENTER cursor and dock execute callback

#### Scenario: DockHostComponent.request_dock stays
- **WHEN** HarvestComponent's execute callback needs to bind to a dock
- **THEN** it SHALL call DockHostComponent.request_dock() directly (not through SelectionManager)

#### Scenario: SelectionManager.request_dock removed
- **WHEN** SelectionManager.request_dock() is called
- **THEN** it SHALL not exist (method removed)

### Requirement: Dock host rejects foreign dockers
`DockHostComponent.request_dock()` SHALL compare the docker entity's owner (`StatsComponent.player_id` on the docker's parent entity) against the host building's own owner (`StatsComponent.player_id` on the component's parent). A request SHALL be rejected (returns `false`) when the owners differ or when either side has an unset owner id (`< 0` or missing `StatsComponent`). This gate applies to all callers regardless of how the docker discovered the host.

#### Scenario: Same owner docks
- **WHEN** a docker owned by player 1 requests a dock at a refinery owned by player 1
- **THEN** `request_dock()` SHALL behave as before the ownership rule (dock or queue normally)

#### Scenario: Foreign docker rejected
- **WHEN** a docker owned by player 2 requests a dock at a refinery owned by player 1
- **THEN** `request_dock()` SHALL return `false` and the docker SHALL not enter the dock or its queue

#### Scenario: Unset owner rejected
- **WHEN** either the docker entity or the host building has no `StatsComponent` or a negative `player_id`
- **THEN** `request_dock()` SHALL return `false`

### Requirement: Dock client discovers hosts across the whole scene
`DockClientComponent.find_nearest_host()` SHALL consider every `DockHostComponent` in the scene whose building is in the `entities` group, at any distance and wherever it sits in the tree. Dock hosts register in the `dock_hosts` group, so the cost of a search does not depend on the number of other entities. The host's entity id must match `can_dock_with` (when non-empty). Candidates SHALL be ranked by their distance in cells plus `occupancy_penalty` cells for each docker that uses the host or waits there. The penalty SHALL only rank: it never excludes a host. In addition, a candidate SHALL be skipped when its building owner does not exactly match the seeking entity's owner, or when either side has an unset owner id (`< 0` or missing `StatsComponent`).

#### Scenario: Map-loaded refinery is discoverable
- **WHEN** a refinery with DockHostComponent is a child of the map root (not under a `Buildings` node)
- **AND** a harvester calls `find_nearest_host()`
- **THEN** the refinery SHALL be returned when it is the nearest compatible same-owner host

#### Scenario: Player-built refinery is discoverable
- **WHEN** a refinery with DockHostComponent is a child of a `Buildings` node
- **AND** a harvester calls `find_nearest_host()`
- **THEN** the refinery SHALL be returned when it is the nearest compatible same-owner host

#### Scenario: Incompatible dock type is skipped
- **WHEN** a building's DockHostComponent entity id is not in the harvester's `can_dock_with`
- **THEN** `find_nearest_host()` SHALL skip it

#### Scenario: Occupancy ranking is preserved
- **WHEN** two compatible hosts are at similar distance but one has a longer queue
- **THEN** the less-occupied host SHALL rank first

#### Scenario: No compatible host
- **WHEN** no entity in the scene has a compatible DockHostComponent
- **THEN** `find_nearest_host()` SHALL return null

#### Scenario: Foreign-owned host is skipped
- **WHEN** the nearest dock-compatible building belongs to a different player than the harvester
- **THEN** `find_nearest_host()` SHALL skip it and consider only same-owner hosts

#### Scenario: Only foreign hosts exist
- **WHEN** every dock-compatible building belongs to other players
- **THEN** `find_nearest_host()` SHALL return null and the caller SHALL receive the existing failure path (`seek_dock` emits `dock_slot_failed`)

#### Scenario: Ownerless client finds nothing
- **WHEN** the seeking entity has no valid owner id
- **THEN** `find_nearest_host()` SHALL return null regardless of available hosts

#### Scenario: Far away
- **WHEN** a full harvester is 60 cells from the only refinery
- **THEN** it SHALL drive there and unload

#### Scenario: Only a busy host
- **WHEN** the only refinery has one harvester docked and three waiting
- **THEN** `find_nearest_host()` SHALL return it, and a fifth harvester lines up there

#### Scenario: Busy near, free a little farther
- **WHEN** one harvester uses a refinery and a free one is 6 cells farther away
- **THEN** the free one SHALL be returned, whether the busy one is 8 or 40 cells away; at 14 cells farther the busy one SHALL be returned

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

### Requirement: Reference unload cadence
Unloading SHALL be incremental at approximately 2.0 bales per real second, using the project's 2x TS time base (30 logic ticks/second): ~15 TS ticks per bail (HarvesterDumpRate = .016 min) gives 30/15 = 2.0 bales/s, so a full 28-bale load deposits in about 14 seconds. Because the rate is per real second and applied via `delta`, the host frame rate SHALL NOT change that duration.

#### Scenario: Unload rate default
- **WHEN** a `DockUnloadComponent` runs with default settings
- **THEN** its unload rate SHALL be approximately 2.0 bales/s

#### Scenario: Incremental deposit
- **WHEN** a full harvester unloads with an economy manager attached
- **THEN** credits SHALL be added gradually across the unload rather than all at once on docking

### Requirement: Clients are released when their host leaves the world
When a `DockHostComponent` leaves the scene tree (its building is sold, destroyed or unloaded), it SHALL release its current docker and every queued docker, and SHALL release its dock cell reservation. A released `DockClientComponent` SHALL be `IDLE` at once, SHALL stop moving, and SHALL emit `dock_cancelled` on its next `_process`. It SHALL NOT emit during the removal itself, so a client that is unloaded together with its host starts nothing. An order given between the loss and that tick SHALL take precedence. `find_nearest_host()` SHALL skip a host whose building is queued for deletion.

#### Scenario: Host lost in any dock state
- **WHEN** the host leaves the world while its client is `MOVING`, `ROTATING`, `UNLOADING` or `QUEUED`
- **THEN** the client is `IDLE` and emits `dock_cancelled` on its next tick

#### Scenario: Match is unloaded
- **WHEN** the world that contains both the host and the client is removed, in either order
- **THEN** no `dock_cancelled` is emitted and no move is issued

#### Scenario: Order right after the loss
- **WHEN** the player orders the harvester to another refinery before its next tick
- **THEN** it drives to the ordered refinery, even if a third one is nearer

#### Scenario: Dock cell is freed
- **WHEN** the host leaves the world while a client approaches, or while the dock waits for a client to vacate
- **THEN** the dock cell is no longer reserved

#### Scenario: Dying host is not offered
- **WHEN** a sold refinery is still in the tree at the end of its last frame and another refinery is in range
- **THEN** `find_nearest_host()` returns the other refinery

### Requirement: Requests while the dock is vacated join the queue
After a docker leaves while others wait, the slot stays closed until the dock cell is clear or the vacate timeout has passed. `request_dock()` SHALL queue every docker that asks in that time, including the one that just left, and SHALL NOT dock it ahead of the queue. A queued client that leaves the scene tree SHALL be removed from the queue.

#### Scenario: The leaver asks again
- **WHEN** a docker gives its slot back while another one waits, and asks for the same dock before the cell is clear
- **THEN** it joins the queue behind the waiting docker and unloads after it

#### Scenario: A newcomer asks in the gap
- **WHEN** a third docker asks while the dock cell is being vacated
- **THEN** the first docker in the queue gets the slot and the newcomer waits

#### Scenario: A waiting client dies
- **WHEN** a queued harvester is destroyed and the refinery is lost afterwards
- **THEN** the clients behind it in the queue are released like the others

### Requirement: A closing host lets its clients go
A dock host SHALL be closed from the moment its building starts to fold up for a sale or undeploy, or is queued for deletion, and while its owner has switched it off. When the folding starts or the building is switched off, the host SHALL release its current docker, every queued docker and its dock cell reservation, in the same way as when it leaves the world. A closed host SHALL NOT be returned by `find_nearest_host()`, and `request_dock()` SHALL neither dock nor queue anyone. `seek_dock()` with a closed host as the specific host SHALL return false and leave the client `IDLE`. A building without a usable `BUILDUP` clip does not fold up, so its host is open until the sale commits.

#### Scenario: Sold with a clip while in use
- **WHEN** a refinery with a `BUILDUP` clip is sold while a harvester drives to it, rotates, unloads or queues there
- **THEN** the harvester is released with its remaining cargo when the folding starts, and heads for another refinery while the sold one still folds up

#### Scenario: Looking for a dock during the folding
- **WHEN** the only refinery in range folds up and a loaded harvester looks for a dock
- **THEN** none is found, and a request to the folding refinery neither docks nor queues it

#### Scenario: Direct order to a closing refinery
- **WHEN** the player orders a loaded harvester to a refinery that folds up
- **THEN** it does not go there, and its delivery retry picks the nearest open refinery

#### Scenario: Sold without a clip
- **WHEN** a refinery without a `BUILDUP` or `SELL` clip is sold
- **THEN** its host is open until the sale, which commits at once, and its harvester is released when the building is gone

#### Scenario: Switched off in power mode
- **WHEN** a service depot with a unit on its dock and another one waiting is switched off
- **THEN** both are released, and nobody can dock or queue until it is switched on again

### Requirement: Hosts that cannot be reached are skipped
When a client's move to its host finds no path, the client SHALL check whether the terrain alone, without units and buildings, leaves a way to the dock. If there is none, it SHALL give the slot back, emit `dock_cancelled` on its next tick, and remember the host as cut off. `find_nearest_host()` SHALL skip a host that is cut off for this client until the terrain changes (`TerrainSystem.height_snapshot_generation`, which a destroyed or repaired bridge also advances) or an order names that host. When no other host is left and the client stands somewhere else than where it last found one cut off, the nearest cut off host SHALL be returned after all, because the way can be open from there. A way that only units or buildings block SHALL NOT count as cut off.

#### Scenario: Nearest refinery across a river
- **WHEN** the nearest refinery is behind a river without a bridge and another one can be reached
- **THEN** the harvester turns round at the bank and unloads at the other one, and the next search returns that one at once

#### Scenario: The way opens
- **WHEN** a bridge makes the way to a cut off refinery passable
- **THEN** `find_nearest_host()` considers it again

#### Scenario: Taken to the other side
- **WHEN** the only refinery was cut off from where the harvester stood, and the player drives it round the obstacle
- **THEN** its next search returns that refinery; at the place where it gave up, it returns null and starts no path search

#### Scenario: Boxed in by units
- **WHEN** idle units surround the harvester, so that its move finds no path
- **THEN** it keeps its slot and tries again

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
