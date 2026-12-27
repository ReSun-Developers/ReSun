# resource-storage Specification

## ADDED Requirements

### Requirement: Silos show the fill level
A structure whose art has a `FILL` clip SHALL show the fill level of its owner's storage: stored value divided by capacity, from 0 to 1, in the first category of its own `EntityData.storage_capacity`, or in the primary category without one. Free credits SHALL NOT count, and without any capacity the level SHALL be 0. All such structures of a player SHALL show the same level. The level SHALL follow deposits, spending, storage buildings that come or go, and a change of the owner, and SHALL move there at a speed of 1 second from empty to full. A structure SHALL show the present level at once when it appears. While the level does not change, it SHALL cause no work per frame.

#### Scenario: Deposit
- **WHEN** a player whose only storage is one silo has 750 stored
- **THEN** the silo shows half of its clip

#### Scenario: More room
- **WHEN** the player builds a refinery
- **THEN** the level of every silo falls, because the same amount fills less of the capacity

#### Scenario: Other owner
- **WHEN** a silo gets another owner
- **THEN** it shows the level of that player

#### Scenario: Nothing changes
- **WHEN** the level has been reached
- **THEN** the silo does nothing until the next change

### Requirement: Silo data declares storage capability
The GDI and Nod silo `EntityData` resources SHALL declare `storage_capacity` for the tiberium category (1500).

#### Scenario: Shipped silos
- **WHEN** the silo entity data is loaded
- **THEN** `storage_capacity["tiberium"]` is 1500
