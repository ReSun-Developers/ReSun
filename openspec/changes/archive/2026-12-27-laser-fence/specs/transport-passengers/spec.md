## MODIFIED Requirements

### Requirement: Unload via the deploy command
The system SHALL unload a transport through the deploy command: the deploy hotkey on a selected transport, or hovering the selected transport and clicking when the DEPLOY cursor shows. The DEPLOY cursor SHALL show on hover-self only when `can_unload()` holds: the transport has passengers, is stationary, and stands on land (`get_land_type` is not water). Click-initiated unload SHALL additionally require the transport to be the only selected entity: with a mixed selection the click resolves to load or converge instead, while the deploy hotkey unloads regardless. Unload SHALL eject passengers one at a time, one per `GlobalRules.unload_interval` seconds, each re-added at the nearest free land cell. A cell with a structure, a wall or an energy barrier that is on SHALL NOT count as free.

#### Scenario: Deploy hotkey unloads selected transport
- **WHEN** the player presses the deploy hotkey with a transport selected that satisfies `can_unload()`
- **THEN** the transport begins ejecting passengers one per unload interval

#### Scenario: Hover-self deploy cursor
- **WHEN** the player hovers the selected stationary loaded transport standing on land
- **THEN** the cursor shows DEPLOY and clicking starts the unload

#### Scenario: Unload blocked while moving
- **WHEN** the transport's MovementController reports moving
- **THEN** `can_unload()` is false, no DEPLOY cursor shows on hover-self, and the deploy hotkey does not start an unload

#### Scenario: Unload blocked on water
- **WHEN** an amphibious transport stands on a water cell
- **THEN** `can_unload()` is false and no unload starts

#### Scenario: Subterranean transport unloads only surfaced
- **WHEN** a subterranean transport is ordered to unload
- **THEN** the unload starts only while the transport is stationary (surfaced); it cannot stop underground and unload there

#### Scenario: Sequential eject pacing
- **WHEN** an unload ejects multiple passengers
- **THEN** exactly one passenger is re-added per `GlobalRules.unload_interval` seconds until the transport is empty

#### Scenario: Ejected passenger placement
- **WHEN** a passenger is ejected
- **THEN** it re-enters the scene tree at the nearest free land cell with its pre-boarding health, veterancy, and weapons restored

#### Scenario: Unload beside a laser fence
- **WHEN** a transport unloads beside a laser fence that is on
- **THEN** no passenger is put into the cell of a section
