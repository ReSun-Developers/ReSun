# building-upgrades Specification

## Purpose

A building upgrade is an add-on that is placed on a structure instead of on the ground: the weapons of the component tower, the turbine of the power plant. This spec says which structure takes it and what it does there.

## Requirements

### Requirement: Upgrade data
`EntityData` SHALL have `powers_up_building: String` (default `""`), the id of the structure an upgrade is placed on, and `upgrade_slots: int` (default `0`), the number of upgrades a structure takes. An entity with a `powers_up_building` is an upgrade. `ArtData.power_up1_loc`, `power_up2_loc` and `power_up3_loc` of the host SHALL be the positions of the first three upgrades, in world units from the host's origin. Further upgrades SHALL be at the origin.

#### Scenario: Defaults
- **WHEN** a structure sets neither field
- **THEN** it is no upgrade and takes none

### Requirement: Fitting host
A structure SHALL take an upgrade when its id is the upgrade's `powers_up_building`, it belongs to the player who places the upgrade, it has a free slot, it is alive, and it neither unfolds nor folds up.

#### Scenario: Two turbines
- **WHEN** a player places three turbines on one power plant with two slots
- **THEN** the first two are installed and the third is refused

#### Scenario: One weapon per tower
- **WHEN** a component tower has a weapon and another one is placed on it
- **THEN** it is refused

#### Scenario: Wrong place
- **WHEN** an upgrade is placed on free ground, on another kind of structure or on an enemy's structure
- **THEN** it is refused and nothing is charged

### Requirement: Installed upgrade
An installed upgrade SHALL be a part of its host and SHALL NOT be an entity: it SHALL NOT occupy cells, count as a structure or be selectable. Installing SHALL restore the host to full health. The host's power SHALL be its own plus that of its upgrades. The upgrades SHALL be lost with the host without a refund, and SHALL stay on it when its owner changes.

#### Scenario: Power plant output
- **WHEN** a power plant with `power = 100` gets two turbines with `power = 50`
- **THEN** its owner's output rises from 100 to 200

#### Scenario: Owner change
- **WHEN** that plant gets another owner
- **THEN** the new owner's output rises by 200 and the old owner's falls by 200

### Requirement: Weapon of an upgrade
The first installed upgrade with weapons SHALL arm the host with its weapons and its sockets, moved to its slot, in place of the host's own. The turret SHALL turn at the host's `rotation_speed`. Low power SHALL silence the weapon only when the host is `powered`. When the upgrade is taken out, the host SHALL have its own weapons again.

#### Scenario: Tower with a Vulcan cannon
- **WHEN** a component tower has a Vulcan cannon and a visible enemy is in range
- **THEN** the tower fires at it from the slot

#### Scenario: Low power
- **WHEN** the owner of that tower has low power
- **THEN** the tower keeps firing, because it is not `powered`

### Requirement: Upgrade visuals
Each installed upgrade SHALL be drawn in its slot with the model of its own art, or with a box of `placeholder_size` when there is none, and its sockets SHALL be drawn like those of a structure. It SHALL share the visibility, owner colour, power state, damaged-body swap and fog ghost of the host's body. A fog ghost SHALL show the upgrades as last seen. An `IDLE` body clip in the upgrade's art SHALL loop that animation of its model.

#### Scenario: Upgrade under fog
- **WHEN** an enemy installs an upgrade on a structure that the local player sees as a fog ghost
- **THEN** the ghost does not change, and the upgrade appears when the structure is seen again

### Requirement: Upgrades in a map
A map entity entry MAY have `upgrades`, a list of upgrade ids. MapLoader SHALL install them in that order before it applies `current_health`, and SHALL warn about and skip one that the structure does not take. An upgrade that is an entity entry of its own SHALL be skipped with a warning. The map editor SHALL keep the list when it saves, and SHALL NOT offer upgrades as entities to place.

#### Scenario: Plant with a turbine
- **WHEN** a map entry has `"id": "GDI_POWER_PLANT"` and `"upgrades": ["GDI_POWER_TURBINE"]`
- **THEN** the plant is loaded with one turbine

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
