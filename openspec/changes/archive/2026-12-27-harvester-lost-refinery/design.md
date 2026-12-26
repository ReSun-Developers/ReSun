# Design

## The signal waits for the client's next tick

`_exit_tree` also runs when a match is unloaded. Godot removes the last added child first, so a refinery can leave while its harvester is still in the tree. A signal sent at that moment makes the harvester seek a dock and issue moves in a world that is going away. The teardown test fails with that variant.

`on_dock_cancelled()` therefore only resets the client and sets a flag. The next `_process` stops the unit and emits `dock_cancelled`. A client that left the tree as well gets no `_process`, so nobody has to detect a teardown. `call_deferred` would also run for a client that is out of the tree but not freed.

Because the client is `IDLE` from the moment of the loss, an order given before that tick works, and it clears the flag.

## Polling the host instead

The client could check its host every tick. The host would still have to release the dock cell, and an order in the same frame would meet a client that is not `IDLE`. Rejected.

## Where the harvester stops

A harvester on its way stops at the next cell instead of driving to the empty site. One that stood on the dock stays there if it has nowhere to go: the dock cell is ordinary ground once the refinery is gone.

## The dock cell

The host holds the reservation from the moment it accepts a client, and also while a client that gave up its approach vacates and others wait. In that gap `current_docker` is empty, so the release checks both cases.

## Folding up before a sale

Since #438 a building with a `BUILDUP` clip leaves the world only when the clip has played backward. The original tells the harvester to leave in the first step of the sale (`RADIO_RUN_AWAY` in OpenTS `Do_MISSION_DECONSTRUCTION`), so the host closes when `StructureTransitionComponent` enters `CLOSING`. The host listens to `phase_changed` itself, so `BuildingManager` needs to know nothing about docks.

An order to a closed host is refused instead of queued: a client that waits there without being in the queue would never be released. The delivery retry then looks for the nearest open refinery, after `DELIVER_RETRY` (2 s).

No building with a dock host can undeploy today; the same rule would apply.

## Difference from the original

In Tiberian Sun a human player's harvester stops when it loses contact with its refinery (OpenTS source, see #561). Here it goes on by itself, like after any other cancelled dock.
