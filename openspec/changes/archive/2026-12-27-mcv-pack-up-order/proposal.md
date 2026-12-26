# MCV follows the order that packed it up (#562)

## Why

A Construction Yard that is ordered to a spot packs up, but the MCV stands still until it gets a second order. `DeployComponent` gives the move order while the yard is still in the scene tree. The yard holds its foundation cells until it leaves the tree, so the MCV finds no path out of them and the order is lost.

The same swap also ignores that its source died in the meantime. It runs at the end of the frame and only checks `is_instance_valid`, which stays true for a node that is queued for deletion. A destroyed MCV left a yard, and a destroyed yard left an MCV.

## What Changes

- The yard leaves the tree before its MCV is created and gets the order.
- A deploy or undeploy does nothing when its source was destroyed, sold or unloaded with its world before the swap.
- The yard leaves the building registry with the swap instead of just before it. A yard destroyed in that frame therefore still counts as a destroyed building: `building_destroyed` is emitted and the destroyed trigger events are offered.

## Impact

- Code: `DeployComponent.gd`.
- Tests: `test_undeploy_move_order.gd` (new), `test_structure_transition.gd`.
- Out of scope: how a group order spreads its targets, and retrying an order without a path.
