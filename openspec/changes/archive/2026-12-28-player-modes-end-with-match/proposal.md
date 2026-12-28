# Player modes end with their match (#686)

## Why

Sell, repair and power mode stayed on when a match replaced another one, while the new sidebar showed them as off: the first click on an own structure sold it. A free-placement session also went on, but without its preview: it swallowed every click on the map and could not be cancelled. The selection kept the units of the old match.

The debug panel was meant to switch everything off for a new map. It did so for any node whose name starts with "Map". In a match that is only the `MapConfig` node, which exists only for a map with players. For every other map the cheats and overlays stayed on, and the new panel showed them as off.

## What Changes

- `MissionBoot` ends the order mode, the placing session and the selection before it swaps the World root.
- Cheats and overlays stay on in the next match, which is handy for testing. The debug panel reads its checkboxes from the actual state when it opens with a new match. The reset by node name is gone.

## Impact

- Code: `MissionBoot.gd`, `DebugMenu.gd`, `DebugVisualizer.gd` (unused `reset_overlays()` removed).
- The panel now shows "Health bars" as checked from the start: they have always been on.
- "Pathfinding lines" starts unchecked, because no lines are drawn until somebody switches them on. Switched on, it holds for units that appear later and for the next match, and a line goes with its unit (`MovementController.gd`).
