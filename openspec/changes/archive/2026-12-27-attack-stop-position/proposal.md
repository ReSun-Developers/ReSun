# Where a unit stops to attack (#635, #636)

## Why

A jumpjet on the ground does not follow its target into the hidden map border. The search for its firing position only knows cells of the order area, which was meant for landing places. It finds none in range and tries again without end.

A jumpjet in the air flies to a point exactly at weapon range and may arrive up to 0.001 units beyond it. It is then out of range, and the way to the same point has no length, so it plans it again and again and never fires. A ground unit has the same fault when no other free cell is in range.

## What Changes

- The order area limits where a jumpjet lands, not where it stands to fire. For that it uses every free cell of the map.
- A target up to 0.01 units beyond weapon range counts as in range. This is ten times the arrival tolerance and 0.5% of a cell.

## Capabilities

### Modified Capabilities

- `combat-firing`: tolerance of the range check.
- `jumpjet-vertical-transitions`: firing position outside the order area.

## Impact

- Code: `CombatComponent.gd`, `MovementController.gd`.
- Stop positions of all units stay where they were.
