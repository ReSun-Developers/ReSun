## ADDED Requirements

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
A dock host SHALL be closed from the moment its building starts to fold up for a sale or undeploy, or is queued for deletion. When the folding starts, the host SHALL release its current docker, every queued docker and its dock cell reservation, in the same way as when it leaves the world. A closed host SHALL NOT be returned by `find_nearest_host()`, and `request_dock()` SHALL neither dock nor queue anyone. `seek_dock()` with a closed host as the specific host SHALL return false and leave the client `IDLE`. A building without a usable `BUILDUP` clip does not fold up, so its host is open until the sale commits.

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
- **WHEN** a refinery without a `BUILDUP` clip is sold
- **THEN** its host is open until the sale, which commits at once, and its harvester is released when the building is gone
