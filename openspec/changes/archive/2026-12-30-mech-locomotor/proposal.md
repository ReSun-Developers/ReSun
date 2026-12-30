# Mech locomotor for walkers (#744)

## Why

The Titan, the Wolverine and the Mammoth Mk. II moved with the `Track` locomotor: they sped up, braked, and swung through corners like tanks, and their legs stood still while the body turned to a target. In Tiberian Sun they have a locomotor of their own. It walks at one speed, stops to turn at every corner, and its animation runs during every turn. Terrain and slopes do not change its speed.

## What Changes

- A new property `Locomotor.steps_to_turn` selects this way of moving.
- A new locomotor `Mech` uses it. The three walkers use `Mech`.
- Turning on the spot to aim counts as motion for these units, so their `MOVE` clip plays.
- Tracked, wheeled and all other units do not change.

## Impact

`Locomotor`, `MovementController`, `global_rules.tres` and the data of the three walkers. They are now slower on roads and faster on tiberium, on rough ground and uphill.
