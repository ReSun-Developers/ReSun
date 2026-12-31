## ADDED Requirements

### Requirement: Upgrade Center modules
The GDI Upgrade Center SHALL accept any two modules in installation order, including two copies of one module. Tiberian Sun SHALL include Seeker Control and Ion Cannon Uplink. Only the Firestorm layer SHALL add Drop Pod Node. These modules SHALL use the normal upgrade power and placement rules. They SHALL have one `idle` body animation and no buildup. They SHALL remain unavailable for production and absent from the normal sidebar until their superweapons are implemented.

#### Scenario: Two modules fill the center
- **WHEN** a center receives a Seeker Control and an Ion Cannon Uplink
- **THEN** it consumes 150 additional power and rejects a third module

#### Scenario: Firestorm layer
- **WHEN** the Firestorm entity layer is loaded after Tiberian Sun
- **THEN** Drop Pod Node becomes available to map authors alongside the base modules

#### Scenario: Superweapons are unavailable
- **WHEN** a player meets the tech level and owns all required structures
- **THEN** the three modules are still absent from the normal build menu

### Requirement: Health and power of upgrade models
An upgrade with a damaged model SHALL show it while host health is at or below 50%, even when the host has no damaged model. Otherwise the upgrade SHALL show its intact model. An upgrade's idle animation SHALL pause when its host is offline and resume when it comes online. A fog ghost SHALL keep the last seen pose.

#### Scenario: Damaged module and repair
- **WHEN** the host falls to half health and is then repaired above half
- **THEN** the upgrade changes to its damaged model and back in the same slot

#### Scenario: Power outage
- **WHEN** an upgrade is installed on an offline host or a host loses power
- **THEN** the visible upgrade holds its pose until power returns
