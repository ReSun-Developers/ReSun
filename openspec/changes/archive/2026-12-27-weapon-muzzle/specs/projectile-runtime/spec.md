## ADDED Requirements

### Requirement: Muzzle beyond an energy barrier
A visible projectile SHALL start at the muzzle. When an energy barrier that stops this shot lies between the shooter and the muzzle, the projectile SHALL start at the height of the muzzle above the shooter instead, so that the barrier stops it.

#### Scenario: Barrel reaches over the fence
- **WHEN** a hostile tank beside a laser fence fires a shell and its muzzle is behind the fence
- **THEN** the shell explodes at the fence

#### Scenario: Fence is off
- **WHEN** the same tank fires while the fence is off
- **THEN** the shell starts at the muzzle and hits its target
