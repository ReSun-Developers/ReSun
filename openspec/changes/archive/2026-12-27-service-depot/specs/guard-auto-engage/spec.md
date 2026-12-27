## MODIFIED Requirements

### Requirement: Guard-area stance
A `GuardComponent` SHALL expose a guard-area stance entered when the guard-area order moves its entity: the stance records the entity's assigned destination as its anchor, keeps the existing idle stand-and-shoot acquisition (weapon-range radius, hold-ground, visibility, throttle), and walks the unit back to the anchor when the unit is idle, not engaged, and farther from the anchor than a small displacement threshold. Displacement SHALL be measured on the horizontal (XZ) plane, so a unit hovering above its anchor is not displaced. An order that finds no path SHALL anchor the unit where it stands.

The stance SHALL be cleared by any player order that replaces it — a move of any length, an attack on an entity or on the ground whether or not the target is already in range, or a boarding move away from the anchor — by the Stop command, by the unit leaving the scene tree (boarding a transport), and by a return move that finds no path. A return move that ends farther from the anchor than the displacement threshold (the anchor is occupied or cut off) SHALL NOT be repeated: the unit SHALL take the position it reached as its new anchor. While the anchor is a dock cell that somebody uses or waits for, the unit SHALL NOT start a return move, and SHALL guard from where it stands. Guard Area SHALL NOT add a second targeting path: acquisition remains the existing Mode A scan.

#### Scenario: Unit guards the ordered area after arriving
- **WHEN** a unit with a `GuardComponent` receives the guard-area order and finishes moving to its assigned destination
- **THEN** it SHALL be in the guard-area stance and acquire a hostile that enters weapon range with the existing hold-ground behavior

#### Scenario: Displaced unit returns to the anchor
- **WHEN** a unit in the guard-area stance is idle, not engaged, and farther from its anchor than the displacement threshold
- **THEN** it SHALL request a move back to the anchor position

#### Scenario: Player move clears the stance
- **WHEN** the player issues a normal move of any length to a unit in the guard-area stance
- **THEN** the guard-area stance SHALL be cleared and the unit SHALL NOT return to the old anchor

#### Scenario: Attack order clears the stance
- **WHEN** the player orders a unit in the guard-area stance to attack an entity or a ground position, in or out of weapon range
- **THEN** the stance SHALL be cleared
- **AND** an engagement the unit acquired by itself SHALL NOT clear it

#### Scenario: Unloaded passenger has no stance
- **WHEN** a unit in the guard-area stance boards a transport and is unloaded elsewhere
- **THEN** it SHALL stay where it was unloaded and SHALL NOT walk back to the old anchor

#### Scenario: Stop clears the stance
- **WHEN** the Stop command is applied to a unit in the guard-area stance
- **THEN** the stance SHALL be cleared

#### Scenario: Unreachable anchor abandons the stance
- **WHEN** the stance's return move fails to find a path to the anchor
- **THEN** the stance SHALL be cleared instead of retrying every tick

#### Scenario: Occupied anchor is not retried
- **WHEN** other units occupy the cells within the displacement threshold of the anchor and a return move ends outside it
- **THEN** the unit SHALL stop requesting moves and guard from the position it reached

#### Scenario: Anchor is a dock in use
- **WHEN** a unit that guards the pad of a service depot has made room, and two damaged units use the depot one after the other
- **THEN** both are repaired, and the unit goes back only then

#### Scenario: Jumpjet lands at the anchor
- **WHEN** a jumpjet flies to its assigned destination under a guard-area order
- **THEN** it SHALL land there and stay in the stance

#### Scenario: Order without a path
- **WHEN** a unit receives a guard-area order for a destination it has no path to
- **THEN** its anchor SHALL be its current position

#### Scenario: Unarmed selection has no stance
- **WHEN** a unit has no `GuardComponent` and receives the guard-area order
- **THEN** it SHALL only move to the target; no guard-area stance SHALL exist
