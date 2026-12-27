# Power mode: switch single structures off and on (#655)

## Why

In the original a player can switch off single structures to save their power. Here `EntityData.toggle_power` exists, but nothing reads it, and every structure carries `false`. Laser fences need the switch most: one post switched off opens the fence for own units.

## What Changes

- A power mode beside sell and repair, with a button, the P key and its own cursors. A click switches one of the player's own structures off or on, until the player leaves the mode.
- A switched-off structure drains nothing and is offline, whatever the grid says. Low power stays a second, separate reason to be offline.
- Factories and docks follow the switch too. They ignore low power as before.
- The owner sees a blinking icon above it.
- `toggle_power` is true by default, as in the original, and false for the structures that say so in `RULES.INI`.

## Impact

- Code: `PowerOrderGenerator.gd`, `SwitchedOffIcons.gd` (new), `PowerComponent.gd`, `PowerGrid.gd`, `BuildingManager.gd`, `ProductionManager.gd`, `FactoryComponent.gd`, `DockHostComponent.gd`, `OrderSystem.gd`, `Sidebar.gd`, `CursorState.gd`, `AudioManager.gd`, `EntityData.gd`, one getter in `ArtComponent.gd`.
- Data: 148 structures lose their `toggle_power = false`. The laser fence post follows with #646.
- Out of scope: recordings of the two EVA lines, art for button, cursors and icon, wrong or missing `power` and `powered` values of structures, a computer player that uses the switch, map triggers that switch structures.
