# A shot does not follow a target aboard a transport (#677)

## Why

A target that has boarded a transport is still a valid node, but it is outside the scene tree and has no place. `ProjectileController` read its position all the same, which gives an error and the middle of the map. A guided shot turned there and hurt whoever stood there. Any other shot went off in the air at once and took the health from the passenger.

## What Changes

- A shot loses a target that boards a transport or is lifted by a Carryall, with the same check that `CombatComponent` uses, and for good: it does not turn round when the target gets out before the impact.
- After boarding, the shot goes on to the last place of the target and explodes there like a shot at the ground. After a lift it ends there without an explosion, as before, because the Carryall still hovers over the place.
- The unit grid forgets a unit in the moment it leaves the tree, so a beam or an impact in the same tick does not find it either.
- The line to the target does not jump to the middle of the map for a frame.

## Impact

- Code: `ProjectileController.gd`, `CombatComponent.gd`, `SpatialHash.gd` (the same lines as in #710).
