# carryall Specification

## Purpose
Defines how an aircraft with `EntityData.carryall` picks up a vehicle, carries it and sets it down, and what happens to the vehicle meanwhile.

## Requirements

### Requirement: Which vehicles can be lifted
An empty Carryall SHALL offer a TOTE cursor and order over a living vehicle of its own player or of an ally. It SHALL NOT offer it over infantry, aircraft, structures, enemy or ownerless vehicles, over a vehicle that another Carryall carries or is on its way to, or while it carries a vehicle itself. It SHALL NOT offer it over a vehicle that deploys, unloads passengers, turns or unloads at a dock other than a service depot, travels underground, stands on a structure's cell, or stands below a bridge deck.

#### Scenario: Allied vehicle
- **WHEN** a Carryall is selected and the player clicks an allied vehicle
- **THEN** the cursor shows TOTE and the Carryall flies there

#### Scenario: Refused targets
- **WHEN** the target is infantry, an aircraft, a structure or an enemy vehicle
- **THEN** no TOTE cursor or order is offered

#### Scenario: Second vehicle
- **WHEN** a loaded Carryall is selected and the player clicks another own vehicle
- **THEN** the click selects that vehicle and the load stays on the hook

#### Scenario: Two Carryalls for one vehicle
- **WHEN** two Carryalls are ordered onto one vehicle
- **THEN** one of them picks it up and the other one gets no order

### Requirement: Picking up
A vehicle that is to be picked up SHALL drop its orders, an order to a service depot included, its target and its guard area and stand still. The Carryall SHALL fly over it, lower itself to the height of `EntityData.cargo_offset`, turn to the vehicle's heading, and take it on the hook. It SHALL follow a vehicle that was moved without an order. An order to the vehicle, its loss, another order to the Carryall, or the Stop command SHALL call the lift off, and the vehicle SHALL then be free for another Carryall.

#### Scenario: Vehicle gets a new order
- **WHEN** the vehicle is ordered away while the Carryall is on its way
- **THEN** it follows that order, and the Carryall lands without a load

#### Scenario: Vehicle is pushed aside
- **WHEN** another unit pushes the waiting vehicle to another cell
- **THEN** the Carryall picks it up there

#### Scenario: Vehicle is lost
- **WHEN** the vehicle is destroyed or sold before it is on the hook
- **THEN** the Carryall lands and can lift another one

### Requirement: A carried vehicle is out of play
While carried, a vehicle SHALL hang at `cargo_offset` below the aircraft and turn with it. It SHALL NOT block or reserve a cell, be selected, be hit, fire, move, take orders that were given before the lift, or reveal the map. Units that attack it SHALL lose their target, shots already on their way SHALL miss it, and nobody SHALL board it. It SHALL keep its health, rank, cargo and passengers, and mission triggers SHALL still count it. The Carryall SHALL fly as fast as without a load.

#### Scenario: Selected vehicle is lifted
- **WHEN** a selected vehicle is taken on the hook
- **THEN** it leaves the selection, and a group order still queued for it has no effect

#### Scenario: Cells
- **WHEN** the Carryall has left with the vehicle
- **THEN** the vehicle's old cell is free and neither reserved nor claimed

#### Scenario: Attacker
- **WHEN** an enemy fires at a vehicle that is lifted
- **THEN** the enemy loses its target

### Requirement: Setting down
A loaded Carryall that is ordered to the ground SHALL set the vehicle down on the centre of the ordered cell. The deploy command, or a click on the Carryall when it is the only selected unit, SHALL set it down below. The cell SHALL be one an aircraft can land on and the vehicle can stand on, and no part of a structure, its bib included. Otherwise the nearest such cell SHALL be used, and if there is none the load SHALL stay on the hook until the next order. The vehicle SHALL then block its cell, reveal the map and take orders again, and the Carryall SHALL land on a cell of its own. A stopped Carryall SHALL keep its load.

#### Scenario: Free cell
- **WHEN** a loaded Carryall is ordered to a free cell
- **THEN** the vehicle stands there, takes orders, and the Carryall lands next to it

#### Scenario: Blocked cell
- **WHEN** the cell holds a unit, a structure or water, also if that happened after the order
- **THEN** the vehicle is set down on the nearest suitable cell and can drive away

#### Scenario: No room at all
- **WHEN** no suitable cell is near
- **THEN** the Carryall hovers there with its load, and the next order works

#### Scenario: Bridge
- **WHEN** the ordered cell has a bridge deck
- **THEN** the vehicle stands on the deck

#### Scenario: Slope and fog
- **WHEN** the ordered cell is a slope, or explored ground in the fog
- **THEN** the vehicle is set down there

### Requirement: Loss of the Carryall
When a Carryall is destroyed, its load and everybody in it SHALL be destroyed with it, whatever is below, and the kills SHALL be credited to the attacker. A Carryall that leaves the map in another way SHALL take its load along. A vehicle that still waits for the Carryall SHALL be unharmed and free.

#### Scenario: Shot down with a load
- **WHEN** a Carryall with a loaded transport is shot down over land or water
- **THEN** the transport and its passengers are lost, triggers no longer count them, and the attacker gets the kills
