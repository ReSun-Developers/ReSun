## MODIFIED Requirements

### Requirement: Weapon dispatch and damage
When firing, CombatComponent SHALL first resolve `weapon.projectile` through the GlobalRules projectile registry. If the id resolves to a `ProjectileData`, CombatComponent SHALL instantiate `Projectile.tscn`, configure it with the projectile data, weapon, shooter, target, the ordered ground point, and the shooter's veteran-boosted effective damage, spawn it at the firing mount's muzzle transform, parent it to the match World root, and SHALL NOT apply direct damage. The muzzle transform SHALL be the one of the `Weapon muzzle` requirement. If the id is empty or unresolvable, CombatComponent SHALL apply the shot through the shared `WeaponDetonation` module with the weapon, shooter, the shooter's veteran-boosted effective damage, the entity target (or null), and the ordered ground point; it SHALL NOT call `HealthComponent.take_damage` itself. The module owns victim resolution, the impact point, warhead armor math and clamping, the cell-overlay pass, and the single impact report (see the `weapon-detonation` capability).

#### Scenario: Resolvable projectile spawns instead of direct damage
- **WHEN** a weapon with `projectile = "Invisible"` fires at an enemy in range
- **THEN** a projectile node is spawned and configured, and the target's HealthComponent is not modified by CombatComponent directly

#### Scenario: Spawn at socket muzzle
- **WHEN** a turret-mounted weapon fires
- **THEN** the projectile's initial position is the firing socket's world transform moved by its `muzzle_offset` and `barrel_length`, rotated by the current socket yaw

#### Scenario: Spawn at body muzzle
- **WHEN** a body-mounted weapon fires
- **THEN** the projectile's initial position is the entity transform offset by the fire offset and barrel length of the weapon's slot

#### Scenario: Unresolvable projectile falls back to hitscan
- **WHEN** a weapon's projectile id does not resolve in the registry (or is empty)
- **THEN** the shot is applied through `WeaponDetonation` with the same damage math as projectile arrival

#### Scenario: Fallback damage applied with armor
- **WHEN** a weapon with `damage = 100` and warhead "SA" fires via the fallback at a target with `armor = "heavy"` (SA multiplier 0.25)
- **THEN** the target takes 25 damage of warhead type "SA"

#### Scenario: Armor-piercing vs heavy
- **WHEN** a weapon with `damage = 100` and warhead "AP" fires at a target with `armor = "heavy"` (AP multiplier 1.00)
- **THEN** the target takes 100 damage of warhead type "AP"

#### Scenario: Fallback minimum damage floor
- **WHEN** the fallback-computed damage would be below `min_damage` (1)
- **THEN** the applied damage is clamped to 1

#### Scenario: Fallback maximum damage cap
- **WHEN** the fallback-computed damage would exceed `max_damage` (1000)
- **THEN** the applied damage is clamped to 1000

#### Scenario: Fallback zero-damage armor pairing
- **WHEN** a warhead's multiplier for the target's armor is 0.0
- **THEN** the target takes no damage

#### Scenario: Fallback unknown warhead or armor
- **WHEN** the weapon's warhead id or the target's armor id is not in the GlobalRules registries
- **THEN** fallback damage is applied with full multiplier 1.0

#### Scenario: Fallback target has no HealthComponent
- **WHEN** the target entity has no HealthComponent child
- **THEN** the detonation applies no entity damage without error and still resolves the cell overlays

#### Scenario: Veteran boost is passed as typed damage
- **WHEN** a veteran shooter fires a fallback shot
- **THEN** the detonation uses the shooter's `get_effective_damage(weapon)` value, not the weapon's base damage

### Requirement: Weapon muzzle FX
On each successful weapon dispatch, `CombatComponent` SHALL play `WeaponData.muzzle_fx` through `FxSystem.play` at the weapon's world muzzle transform. The muzzle transform SHALL be the same one used for projectile spawn, with its forward axis along the barrel. A `null` `muzzle_fx` SHALL play nothing. The effect SHALL play exactly once per shot, whether the weapon spawned a projectile or applied fallback hitscan damage. Fog gating is delegated to `FxSystem` (see the `fx-system` capability).

#### Scenario: Turret-mounted muzzle FX at the socket
- **WHEN** a turret-mounted weapon with a non-null `muzzle_fx` fires
- **THEN** the effect is played at the firing socket's muzzle world transform

#### Scenario: Body-mounted muzzle FX at the body muzzle
- **WHEN** a body-mounted weapon with a non-null `muzzle_fx` fires
- **THEN** the effect is played at the body's muzzle for the weapon's slot

#### Scenario: Body muzzle follows the body orientation
- **WHEN** a body-mounted weapon with a fire offset fires from a rotated body
- **THEN** the offset and the direction of the effect follow the body's facing rather than a fixed world axis

#### Scenario: No muzzle FX is silent
- **WHEN** a weapon whose `muzzle_fx` is `null` fires
- **THEN** no effect node is spawned

#### Scenario: Muzzle FX plays once per shot
- **WHEN** a weapon with a non-null `muzzle_fx` fires
- **THEN** exactly one effect is played for that shot

#### Scenario: Muzzle FX on both dispatch paths
- **WHEN** a weapon with a non-null `muzzle_fx` fires via projectile spawn, and another fires via fallback hitscan damage
- **THEN** both shots play the muzzle effect exactly once

## ADDED Requirements

### Requirement: Weapon muzzle
Every shot SHALL start at the muzzle of its weapon. One resolver SHALL compute the muzzle for projectiles, muzzle effects and beams. For a weapon on a socket it is the socket's muzzle (see the `turrets` capability). For any other weapon it SHALL be the entity's world transform, slope and height included, applied to `ArtData.primary_fire_offset` for the first weapon and `secondary_fire_offset` for all others, moved forward by `primary_barrel_length` or `secondary_barrel_length`.

Offsets SHALL be in world units in engine axes: x right, y up, -z forward. A TS value `F,L,H` in leptons corresponds to `(-L, H, -F) / 128`.

A weapon with `burst` > 1 SHALL negate the x of the offset for every second shot of the burst. While an attack is a single shot, consecutive attacks SHALL count as the shots of the burst. All sockets of a volley SHALL use the same side.

The muzzle SHALL NOT change damage, the range check or the rearm time.

#### Scenario: Body faces west
- **WHEN** a unit with `primary_fire_offset = (0.5, 0.75, -1)` and `primary_barrel_length = 2` faces -x and fires its first weapon
- **THEN** the shot starts at `(-3, 0.75, -0.5)` from the unit's origin

#### Scenario: Second weapon
- **WHEN** a unit without sockets fires its second weapon
- **THEN** the shot starts at `secondary_fire_offset`

#### Scenario: Unit on a slope
- **WHEN** a unit whose body leans with the slope fires
- **THEN** the offset leans with it

#### Scenario: Twin barrels
- **WHEN** a weapon with `burst = 2` and an offset x of -0.25 attacks four times
- **THEN** the shots start at x = -0.25, 0.25, -0.25 and 0.25

#### Scenario: Target closer than the muzzle
- **WHEN** a target stands between the shooter and the muzzle
- **THEN** a visible projectile flies back to it and hits
