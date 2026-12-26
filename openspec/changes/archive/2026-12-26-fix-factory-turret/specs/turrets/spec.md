## MODIFIED Requirements

### Requirement: Continuous turret aim
A `yaw_free` socket SHALL continuously face the entity's current order target. While the entity has a live combat target, the socket SHALL slew toward that target every physics tick regardless of whether the target is inside weapon range (so a turret tracks during the chase). While the entity has no combat target and its `MovementController` sibling `is_moving()`, the socket SHALL slew toward `MovementController.get_target_position()`. When the entity has no combat target and is not moving, the socket SHALL realign to its rest orientation (`yaw` toward `0.0`, the chassis forward). Fixed sockets (`yaw_free = false`) and entities without a `MovementController` SHALL be unaffected. Combat aim SHALL take precedence over movement/idle aim within a tick, and no socket SHALL advance its yaw more than once per tick. Combat aim SHALL cover every `yaw_free` socket of the entity, including one that no weapon uses, one shared by several weapons, and one that waits for its shot in a `STAGGER` burst. While the entity's `PowerComponent` reports offline, its sockets SHALL hold their yaw.

#### Scenario: Target tracked during the chase
- **WHEN** a `yaw_free` mount has a live target outside weapon range and the body is driving toward it
- **THEN** the turret yaws toward the target that tick (it does not stay frozen until the target is in range)

#### Scenario: Movement destination tracked
- **WHEN** a `yaw_free` mount has no combat target and the entity is moving
- **THEN** the turret yaws toward the movement destination

#### Scenario: Attack target wins over movement
- **WHEN** an entity with a `yaw_free` mount is moving and also has a live combat target in a different direction
- **THEN** the turret faces the combat target, not the movement destination

#### Scenario: Idle realigns to chassis forward
- **WHEN** a `yaw_free` mount has no combat target and the entity is not moving
- **THEN** the turret yaws back toward its rest orientation

#### Scenario: Fixed socket does not move
- **WHEN** the entity moves or has a target and its socket has `yaw_free = false`
- **THEN** the socket yaw stays at its rest orientation

#### Scenario: Socket without a weapon
- **WHEN** the Mammoth Mk.II has a live combat target
- **THEN** its chaingun socket, which no mount group references, turns to the target like the rocket sockets

#### Scenario: Socket shared by two weapons
- **WHEN** two weapons use one socket with `rotation_speed = 180.0` and the target is 90 degrees off
- **THEN** a tick of 0.1 seconds advances the yaw by 18 degrees

#### Scenario: Target moves during a burst
- **WHEN** the target moves while a `STAGGER` burst waits for its second socket
- **THEN** both sockets keep turning to the target

#### Scenario: Power lost while engaged
- **WHEN** a powered structure goes offline while its turret is aimed at a live target
- **THEN** the turret holds its yaw, and aims again once power returns

### Requirement: Fire discipline
When a mount group becomes ready, its sockets SHALL fire according to `fire_mode`. `SALVO` SHALL fire every socket on the same tick after an optional `fire_delay` wind-up (`0.0` = immediate). When a shot kills the target at once, the remaining sockets of the volley SHALL NOT fire and the group SHALL still rearm. `STAGGER` SHALL fire sockets in listed order, each `fire_delay` seconds after the previous. The rearm cooldown SHALL be shared by the group and set to `weapon.rate_of_fire / 30.0` seconds.

#### Scenario: Salvo fires together
- **WHEN** a `SALVO` group with `fire_delay = 0.0` becomes ready
- **THEN** all its sockets fire on the same physics tick

#### Scenario: Salvo ends with its target
- **WHEN** the first shot of a `SALVO` group kills the target in the tick it is fired
- **THEN** the second socket does not fire, and nothing lands on the shooter's own cell

#### Scenario: Stagger spaces the shots
- **WHEN** a `STAGGER` group with `fire_delay = 0.3` has three sockets and becomes ready at `t`
- **THEN** the shots occur at `t`, `t + 0.3`, and `t + 0.6`

#### Scenario: Group rearm cooldown
- **WHEN** a group with `weapon.rate_of_fire = 20` fires
- **THEN** the next group shot is delayed by `0.667` seconds

### Requirement: Structure turret rendering
Entities that are not instanced (buildings, including the deployed Tick Tank) SHALL render each socket through a node-tree child mesh yawed by the socket yaw, with visibility following the entity's fog state. The child mesh SHALL be at the socket pivot from the moment it is created. The deployed Tick Tank SHALL declare a `yaw_free` socket whose weapon can track a target while the deployed structure is stationary.

#### Scenario: Deployed structure turret tracks
- **WHEN** the deployed Tick Tank has an in-range target off its facing
- **THEN** its turret child yaws toward the target and fires

#### Scenario: Placement preview
- **WHEN** a structure with a socket is spawned as a detached preview that does not process
- **THEN** its turret mesh is drawn at the socket pivot
