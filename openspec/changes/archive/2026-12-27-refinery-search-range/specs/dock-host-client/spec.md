## MODIFIED Requirements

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

## ADDED Requirements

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
