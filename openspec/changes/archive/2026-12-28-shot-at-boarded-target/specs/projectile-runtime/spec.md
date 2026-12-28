## ADDED Requirements

### Requirement: Target leaves play in flight
A projectile SHALL lose its target when that boards a transport or is lifted by a Carryall, and SHALL NOT follow it again when it is back before the impact. The projectile SHALL go on to the place where the target was last. After boarding it SHALL detonate there like a shot at the ground; after a lift it SHALL end there without an impact. A passenger SHALL take no damage from it.

#### Scenario: Target boards a transport
- **WHEN** the target of a guided or an unguided projectile boards a transport while the projectile is in the air
- **THEN** the projectile detonates at the last place of the target, and who stands in that cell, often the transport, takes the damage

#### Scenario: Target gets out again
- **WHEN** the target leaves the transport before the impact, because it is unloaded or the transport is destroyed
- **THEN** the projectile still detonates where the target boarded

#### Scenario: Target dies aboard
- **WHEN** the target is freed while it is aboard
- **THEN** the projectile detonates where the target boarded

#### Scenario: Target is lifted
- **WHEN** a Carryall lifts the target while the projectile is in the air
- **THEN** neither the vehicle nor the Carryall takes damage, also when the vehicle is set down again before the projectile ends
