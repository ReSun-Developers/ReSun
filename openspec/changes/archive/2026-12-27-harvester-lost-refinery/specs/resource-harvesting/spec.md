## ADDED Requirements

### Requirement: Harvester resumes after losing its refinery
When the refinery that a harvester drives to, unloads at or waits for is sold or destroyed, the harvester SHALL keep its remaining cargo and continue without an order. With room left and a field available it SHALL harvest; otherwise it SHALL deliver to another refinery in search range. With no such refinery it SHALL stop, wait and retry until there is one.

#### Scenario: Another refinery in range
- **WHEN** the refinery is lost while a loaded harvester drives, rotates, unloads or queues there, and no field is available
- **THEN** the harvester unloads its remaining cargo at the other refinery

#### Scenario: No refinery left
- **WHEN** the only refinery is lost and a new one is built later
- **THEN** the harvester stops with its cargo, and unloads at the new refinery once it is there

#### Scenario: Partly unloaded with a field available
- **WHEN** the refinery is lost during the unload and a harvestable field exists
- **THEN** the harvester goes back to the field
