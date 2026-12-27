# Jumpjet without a landing place ends its order (#577)

## Why

A jumpjet that arrives over a taken cell flies on to the nearest free one. The search covers four cells around the target and returns the target itself when it finds nothing. With a full 9x9 block the jumpjet therefore got a new path to the same taken cell in every tick, never landed and never became idle.

## What Changes

- A jumpjet searches a landing place up to 12 cells around the target. Other units keep the radius of four, because they have to find a way there.
- When there is none, or after five landing places in a row were taken before it arrived, it stays in the air above its destination and the order ends.

## Impact

- Code: `MovementController.gd`.
- Tests: `test_jumpjet_full_area.gd` (new).
- Out of scope: a hovering jumpjet does not land on its own when a cell becomes free. The next move order lands it.
