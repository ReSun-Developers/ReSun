## Purpose
Power mode lets a player switch single own structures off to save their power, and on again (TS `TogglePower`). It covers the mode itself, which structures it accepts, what a switched-off structure does, and what its owner sees and hears.

## Requirements

### Requirement: Power mode
The sidebar SHALL offer a power mode beside sell and repair, entered and left with its button or with the `power_mode` input action (default key P). `OrderSystem.is_power_mode()` SHALL be true while its `PowerOrderGenerator` is active. A left click on a switchable structure SHALL switch it off, or on again when it is off. The mode SHALL stay active for further clicks until the player leaves it, with the button, the key, a right click or Escape, or enters another mode. It SHALL NOT be entered while a building is being placed.

#### Scenario: Several structures in a row
- **WHEN** the player enters the mode and clicks three own switchable structures
- **THEN** all three are switched off and the mode is still active

#### Scenario: Leaving the mode
- **WHEN** the player right-clicks in power mode
- **THEN** the mode ends, and structures that are off stay off

#### Scenario: Key during placement
- **WHEN** the player presses P while a building is being placed
- **THEN** no mode is entered

### Requirement: Which structures can be switched
A structure SHALL be switchable when it belongs to the acting player, is alive, its data has `toggle_power = true`, it drains power or is `powered`, it is no deployed vehicle, and no structure transition runs on it. The mode SHALL also refuse a placed structure while its `BUILDUP` clip plays. Over a switchable structure the cursor SHALL be `POWER`, over everything else `POWER_BLOCKED` without an order. `BuildingManager.switch_power(building, on)` SHALL check the same conditions, except for the clip, and SHALL do nothing when the structure already is in the wanted state. `EntityData.toggle_power` SHALL default to true.

#### Scenario: Structure that the rules exclude
- **WHEN** the player points at an own tech center, which drains power but has `toggle_power = false`
- **THEN** the cursor is `POWER_BLOCKED` and a click changes nothing

#### Scenario: Enemy structure
- **WHEN** the player points at an enemy radar
- **THEN** the cursor is `POWER_BLOCKED`

#### Scenario: Structure without power
- **WHEN** the player points at an own wall
- **THEN** the cursor is `POWER_BLOCKED`

#### Scenario: During buildup and sale
- **WHEN** the structure unfolds, folds up, or plays its buildup after placement
- **THEN** the cursor is `POWER_BLOCKED`

#### Scenario: Order that runs twice
- **WHEN** the order to switch a structure off is carried out twice
- **THEN** the structure is off

### Requirement: Switched-off structure
A switched-off structure SHALL add neither output nor drain to the grid, including that of its upgrades, and SHALL be offline. It SHALL stay switched off through low power, recovery, repair and a change of the owner, until its owner switches it on. Switched on in low power, a `powered` structure SHALL stay offline until the grid recovers, and SHALL NOT go online for a moment in between.

#### Scenario: Drain
- **WHEN** a radar with `power = -50` is switched off and on again
- **THEN** the drain of its owner falls by 50 and rises by 50, and the radar does not work in between

#### Scenario: Blackout while switched off
- **WHEN** low power begins and ends while a radar is switched off
- **THEN** the radar stays offline and emits no `power_state_changed`

#### Scenario: Its own drain causes the low power
- **WHEN** a powered radar is switched on and its drain exceeds the output
- **THEN** the grid is in low power and the radar never goes online

#### Scenario: Captured
- **WHEN** a switched-off structure gets a new owner
- **THEN** it stays off, drains nothing from the new owner, and only the new owner can switch it

### Requirement: Feedback for the owner
Each switched-off structure of the local player SHALL show a blinking icon, except while it unfolds or folds up. Other players SHALL see no icon, only that the structure is dark and still. Switching SHALL play `EVA_BUILDING_OFFLINE` or `EVA_BUILDING_ONLINE` when the game has that recording, and SHALL be silent without a warning otherwise.

#### Scenario: Enemy view
- **WHEN** a structure is switched off and belongs to another player
- **THEN** no icon is shown above it
