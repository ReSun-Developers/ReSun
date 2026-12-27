## MODIFIED Requirements

### Requirement: Full harvester never strands after reaching the field
A harvester whose cargo is full SHALL not remain idle at a tiberium field. When it is ordered to harvest while full, any in-flight dock SHALL be cancelled at order time so the walk-to-field→unload chain is not disrupted by a busy dock client. After it reaches the field (TS-authentic walk-to-field behavior), it SHALL route to the nearest compatible same-owner refinery dock to unload. If a dock seek still cannot engage — no same-owner dock reachable or the client on retry cooldown — the harvester SHALL remain near the field on its retry cooldown loop and re-attempt docking until a friendly dock becomes reachable, retaining its full cargo. A harvest click SHALL issue only the harvest order: `MouseHandler` pass 2 must return after executing an interact order so the click does not additionally issue a move command that cancels the harvest and strands the full harvester.

#### Scenario: Full harvester ordered to harvest
- **WHEN** a full harvester is ordered to harvest a tiberium field
- **THEN** it SHALL walk to the field, then route to the nearest compatible same-owner refinery to unload

#### Scenario: In-flight dock cancelled on harvest order
- **WHEN** a full harvester with an in-flight dock (dock client busy, e.g. mid auto-deliver) is ordered to harvest a tiberium field
- **THEN** the in-flight dock SHALL be cancelled before the harvester walks to the field, and after reaching the field it SHALL route to a refinery to unload

#### Scenario: Dock seek cannot engage immediately
- **WHEN** a full harvester reaches the field and no same-owner dock is reachable, so the dock seek does not engage
- **THEN** the harvester SHALL schedule a dock retry and continue re-seeking until it reaches a friendly refinery

#### Scenario: No friendly refinery — idle with retry
- **WHEN** a full harvester cannot find any same-owner refinery it can reach (e.g. own refineries destroyed)
- **THEN** the harvester SHALL stay near the field with its cargo retained, re-attempting the dock seek on the retry cooldown, and SHALL NOT dock at or queue toward a foreign-owned refinery

#### Scenario: Player-ordered dock never strands
- **WHEN** a harvester is ordered to dock at a refinery while its dock client is busy or on retry cooldown
- **THEN** the harvester SHALL retry docking rather than stopping idle

#### Scenario: Harvest click never double-issues a move
- **WHEN** a player clicks a tiberium field (interact hitbox) with a harvester selected, so the HARVEST order executes
- **THEN** the click SHALL NOT also issue a MOVE order on the same click; `MouseHandler` pass 2 SHALL return after executing an interact order so the "no entity → move" fall-through does not cancel the harvest and strand the full harvester

#### Scenario: Non-full harvester unaffected
- **WHEN** a harvester with cargo space available is ordered to harvest a tiberium field
- **THEN** it SHALL harvest normally and only route to a refinery once full or the field is depleted

### Requirement: Harvester resumes after losing its refinery
When the refinery that a harvester drives to, unloads at or waits for is sold or destroyed, the harvester SHALL keep its remaining cargo and continue without an order. With room left and a field available it SHALL harvest; otherwise it SHALL deliver to another refinery that it can reach. With no such refinery it SHALL stop, wait and retry until there is one.

#### Scenario: Another refinery in range
- **WHEN** the refinery is lost while a loaded harvester drives, rotates, unloads or queues there, and no field is available
- **THEN** the harvester unloads its remaining cargo at the other refinery

#### Scenario: No refinery left
- **WHEN** the only refinery is lost and a new one is built later
- **THEN** the harvester stops with its cargo, and unloads at the new refinery once it is there

#### Scenario: Partly unloaded with a field available
- **WHEN** the refinery is lost during the unload and a harvestable field exists
- **THEN** the harvester goes back to the field
