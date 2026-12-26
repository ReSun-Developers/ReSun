# Design

## Remove the yard, then create the MCV

`FoundationComponent._exit_tree` releases the cells, so removing the yard with `remove_child` is enough. `queue_free` alone takes effect at the end of the frame. `free()` is not possible, because the component that runs the swap is a child of the yard.

Taking the yard out first also runs `_exit_tree` of `DeployComponent` in the middle of its own function. That resets its state to `IDLE`, which is what the end of the swap did by hand. The pending move target is not reset there and is still read afterwards.

Power, radar, fog ghosts, the spatial hash and the building's own components react to leaving the tree. They now do so a moment earlier in the same frame, and once, because freeing a node outside the tree does not remove it again.

Alternatives: giving the order one frame later needs a state that survives the freed yard. `exit_move` ignores all buildings, so the MCV could drive through a neighbour. Releasing only the cells would make them free twice.

## Registry entry

The yard used to leave the building registry before the deferred swap. If it died in between, `BuildingManager` no longer knew it and the trigger engine treated it as already removed, so no destroyed event was offered. With the MCV gone as well, a mission that waits for the destruction would never see it. The entry now goes in the swap, after the check. It is the same frame, so a structure without a clip still packs up at once.

Without a clip, the yard can be sold between the order and the swap. The sale then wins, as it does while the yard turns.

## Sources

- Redot 26.2 documentation, `Node.queue_free`, `Object.is_queued_for_deletion`, `@GlobalScope.is_instance_valid`.
- A headless run with real frames, with and without a clip, before and after the change.
