## ADDED Requirements

### Requirement: Deployed vehicle
A structure with a 1x1 foundation and a non-empty `undeploys_into` SHALL count as a deployed vehicle and not as a base building. It SHALL NOT satisfy the adjacency requirement of a new building, SHALL NOT appear in the placement grid as a source of build radius, and SHALL NOT be sellable. The sell cursor over it SHALL be SELL_BLOCKED.

#### Scenario: Build radius
- **WHEN** the only friendly structure within reach of a footprint is a deployed Tick Tank
- **THEN** a building with `adjacent > 0` cannot be placed there

#### Scenario: Sale
- **WHEN** the player points the sell cursor at their own deployed Tick Tank
- **THEN** the cursor is SELL_BLOCKED, and `sell_building` returns false and refunds nothing

#### Scenario: Construction Yard
- **WHEN** a Construction Yard, which has a 3x3 foundation, undeploys into an MCV
- **THEN** it still gives build radius and can be sold

### Requirement: Vehicles with a deployed form
The Tick Tank, the Nod artillery, the sensor array of each side and the ICBM launcher SHALL deploy into their structure and pack up into the same vehicle. Each side's sensor array SHALL have a deployed form that belongs to that side. The ICBM launcher SHALL NOT be buildable.

Before it unfolds, the vehicle SHALL turn to its `deploy_rotation`: +X for the Tick Tank, the sensor arrays and the ICBM launcher, -Z for the artillery. A unit that has packed up SHALL face its own `deploy_rotation`.

#### Scenario: Turn before unfolding
- **WHEN** a Tick Tank that looks to -X is ordered to deploy
- **THEN** it looks to +X when the structure takes its place

#### Scenario: Facing after packing up
- **WHEN** a deployed Tick Tank packs up
- **THEN** the Tick Tank appears looking to +X

#### Scenario: Deployed weapon
- **WHEN** an enemy is in weapon range of a deployed Tick Tank or a deployed artillery and is ordered as its target
- **THEN** it fires at the enemy without moving

### Requirement: State carried by the swap
A deploy and an undeploy SHALL carry over owner and health ratio. When both forms have the same `strength`, the current health SHALL be the same after the swap, however often it is repeated, and SHALL be at least 1. Between a vehicle and its deployed vehicle form, the experience SHALL carry over in both directions. A Construction Yard SHALL take no rank from its MCV.

#### Scenario: There and back
- **WHEN** a damaged veteran Tick Tank deploys and packs up again
- **THEN** it has the same hit points, experience, rank and owner

### Requirement: No target while a unit deploys
From an accepted deploy order until the swap or a cancel, the unit SHALL NOT take a target, neither from an order nor from its guard scan.

#### Scenario: Enemy next to a deploying tank
- **WHEN** a Tick Tank is ordered to deploy with an enemy in weapon range on its other side
- **THEN** it completes the turn and unfolds

### Requirement: No deployed vehicle below a bridge
A cell with a bridge deck SHALL NOT be a valid deploy cell for a deployed vehicle.

#### Scenario: Deploy on a bridge
- **WHEN** a Tick Tank on a high bridge is ordered to deploy
- **THEN** it does not unfold on the ground below, and uses the nearest valid cell without a deck, if there is one

### Requirement: One unit per deploy cell
A cell SHALL NOT be chosen for a deploy while another unit with an accepted deploy order has chosen a foundation that covers it. The hold SHALL end when that unit unfolds, is stopped or leaves the world. A unit that cannot reach its cell because it was taken on the way SHALL choose again, and SHALL be commandable when there is no other cell.

#### Scenario: Column of tanks
- **WHEN** six Tick Tanks in two rows are ordered to deploy while they drive
- **THEN** all six unfold, each on its own cell

#### Scenario: One free cell for two tanks
- **WHEN** two Tick Tanks are ordered to deploy and only one cell in reach is free
- **THEN** the first one deploys there, and the second one is refused and follows the next order
