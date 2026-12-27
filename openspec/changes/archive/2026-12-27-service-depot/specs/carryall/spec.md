## MODIFIED Requirements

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
