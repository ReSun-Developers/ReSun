# Mobile repair vehicle repairs (#574)

## Why

`RepairBullet` and `Heal` have negative damage, which is how the original rules describe healing. Validation rejects them, no targeting code picks a damaged friend, and the damage limits of the rules turn a hit into one point of damage. The mobile repair vehicle and the medic attack enemies and heal nobody.

## What Changes

- A weapon with negative damage is a repair weapon. Validation accepts it and now reports a negative value in the other weapon fields.
- A unit with only repair weapons can be ordered onto a damaged friend, with the repair cursor, and refuses everything else, force-fire included.
- A hit adds the full amount up to the maximum. It is not an attack, so nobody gets experience.
- An idle repairer looks for damaged friends in weapon range, as an armed unit looks for enemies.

## Impact

- Code: `RepairTargeting.gd` (new), `CombatComponent.gd`, `GuardComponent.gd`, `WeaponDetonation.gd`, `WeaponData.gd`.
- The medic uses the same rule and heals infantry.
- Out of scope: an own cursor for healing, and structures that count as deployed vehicles (ReSun has none besides the Construction Yard, which the original leaves out).
