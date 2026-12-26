# Release harvesters when their refinery is lost (#561)

## Why

When a refinery was sold or destroyed, `DockHostComponent` told its queued clients but not the docked one. That harvester kept its dock state and ignored orders to another refinery. Queued harvesters went idle in the dock client without the harvest loop noticing, so they did not look for another refinery either.

## What Changes

- A dock host that leaves the world releases its current client as well as the queue, and gives the dock cell reservation back.
- A released client stops, then reports `dock_cancelled` on its next tick. The harvest loop already handles that signal: harvest more, deliver to another refinery, or wait and retry.
- A host that is about to be deleted is no longer offered as the nearest host.
- A docker that asks for the dock while another one vacates it joins the queue. Before, the one that had just left waited forever without being in the queue, and a newcomer lost the slot to the queue without noticing. Both happen when several harvesters move to the remaining refinery.
- A harvester that dies while it waits leaves the queue. Its freed entry stopped the release of everyone behind it.
- A refinery with a `BUILDUP` clip (#438) stays in the world while it folds up. It now releases its harvesters when the folding starts, and accepts no one until it is gone.

## Impact

- Code: `DockHostComponent.gd`, `DockClientComponent.gd`. `HarvestComponent.gd` does not change.
- Only refineries have a dock host today, and only harvesters are dock clients.
- Out of scope: the 20 cell search radius for a dock host.
