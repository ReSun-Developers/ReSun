# Cancelling a ready structure ends its placement (#611)

## Why

A finished structure can be cancelled by its cameo while the player is placing it. The price comes back and the ready entry is gone, but build mode stays on. The next click on the map places the structure all the same and charges the full price.

## What Changes

- `cancel_ready_building` ends build mode when the local player is placing that structure and no other ready entry of it is left.
- Losing the construction yard changes nothing: the ready entry outlives the yard by an existing requirement, so its placement does too and stays paid.

## Impact

- Code: `ProductionManager.gd`.
- Tests: `test_cancel_ready_placement.gd` (new).
