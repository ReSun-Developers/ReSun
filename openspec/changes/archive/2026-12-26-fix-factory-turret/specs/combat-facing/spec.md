## MODIFIED Requirements

### Requirement: Buildings and immobile entities exempt
Entities without a `MovementController` sibling (buildings, `speed = 0`) SHALL fire with no body-facing precondition. A weapon on a `yaw_free` socket SHALL still wait until its turret is aimed (see the `turrets` capability).

#### Scenario: Building fires out-of-arc
- **WHEN** a structure with a body-mounted weapon engages an in-range target at any bearing
- **THEN** it fires subject to cooldown with no rotation

#### Scenario: Turreted building aims first
- **WHEN** the deployed Tick Tank engages an in-range target 90 degrees off its turret
- **THEN** it holds fire until the turret is aimed, and the structure itself does not turn
