## MODIFIED Requirements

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
