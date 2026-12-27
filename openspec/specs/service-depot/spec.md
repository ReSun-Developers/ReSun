# service-depot Specification

## Purpose
Repair of damaged vehicles and aircraft at a service depot: the order, the paid steps, the queue, and the arm and lights that show the work.

## Requirements

### Requirement: Order to the service depot

A building whose `EntityData.unit_repair` is true and that has a dock position SHALL be a service depot. A damaged vehicle or aircraft SHALL offer an ENTER order (priority 15) for an open service depot of the same player. Infantry, whole units and depots of other players SHALL give no such order. A harvester SHALL NOT offer its unload order for a service depot. The same order again SHALL keep the unit's place in the queue.

#### Scenario: Damaged tank
- **WHEN** a damaged tank is selected and the cursor is over an own service depot
- **THEN** the cursor is ENTER and a click sends the tank to the middle of the depot

#### Scenario: Refused units
- **WHEN** the selected unit is whole, is infantry, or the depot belongs to an enemy
- **THEN** there is no ENTER order

### Requirement: Repair in paid steps

A depot SHALL repair the unit on its pad every `ceil(unit_repair_rate * 900)` logic frames by `repair_step` health, the first time as soon as the unit is parked. A step SHALL cost `max(1, int(price / (strength / repair_step) * repair_percent))` credits of the unit's owner, with integer divisions, paid before the health is added. Without the credits for a step, health and credits SHALL stay as they are, the unit SHALL keep its place, and the repair SHALL go on when the credits are there. The depot SHALL NOT turn the unit. When the unit is whole it SHALL drive off the pad to a free cell.

#### Scenario: Full repair
- **WHEN** a unit that lacks 100 of 400 health and costs 1000 credits is repaired in steps of 8 health at 20 percent
- **THEN** it takes 13 steps of 4 credits, and the unit leaves the depot with full health

#### Scenario: No credits
- **WHEN** the owner cannot pay the next step
- **THEN** the unit waits on the pad with unchanged health, and the repair goes on once credits arrive

### Requirement: One unit at a time

A depot SHALL repair one unit at a time. Other units SHALL wait near it and take their turn in the order in which they came. A unit that loses its slot while it is still damaged SHALL ask for it again. When a unit gets the slot, idle units that stand on the depot SHALL drive off it; units of an enemy SHALL NOT be moved.

#### Scenario: Three units
- **WHEN** three damaged units are sent to one depot
- **THEN** all three are repaired, never two at once, and none stays on the pad

#### Scenario: Long way
- **WHEN** the depot gives the slot away before the unit has arrived
- **THEN** the unit still gets its repair

#### Scenario: Pad is taken
- **WHEN** a unit was stopped on the pad, or units are parked on the depot, and a damaged unit is sent there
- **THEN** they make room and the damaged unit is repaired

### Requirement: End of the repair

A move, stop, deploy or attack order, for a harvester an order to a field or a refinery, and an aircraft ordered to lift the unit, SHALL end the repair and free the depot, also for a unit that waits or is on its way. When the depot is sold or destroyed, its units SHALL be free for other orders. In both cases the health gained so far SHALL stay, and no more credits SHALL be taken.

#### Scenario: Move order
- **WHEN** a unit under repair is ordered to move
- **THEN** it leaves and does not come back

#### Scenario: Lifted by a Carryall
- **WHEN** a Carryall is ordered to a unit that waits, drives in or is under repair
- **THEN** the next unit is served, no more credits are taken for the lifted one, and it does not go back after it is set down

#### Scenario: Depot sold or destroyed
- **WHEN** the depot goes away while one unit is on it and another one waits
- **THEN** both units obey the next order

### Requirement: Arm and floor lights

While a depot repairs, its `PRODUCTION` clips SHALL play in a loop, and they SHALL be hidden otherwise. Its `SPECIAL` clip SHALL play the animation `extend` once, `work` in a loop while the repair goes on, and `retract` once when it ends or pauses. A running `extend` or `retract` SHALL reach its end before the next animation starts. Missing animations SHALL be skipped. The repair SHALL NOT wait for a clip and SHALL be the same without any.

#### Scenario: Arm during a repair
- **WHEN** a unit is repaired at a depot whose arm has all three animations
- **THEN** the arm plays `extend`, `work` and `retract` in this order and rests folded in

#### Scenario: Unit leaves early
- **WHEN** the unit leaves while the arm still extends
- **THEN** the arm finishes `extend` and then plays `retract`

#### Scenario: Depot without clips
- **WHEN** the depot's art has no clips
- **THEN** units are repaired all the same
