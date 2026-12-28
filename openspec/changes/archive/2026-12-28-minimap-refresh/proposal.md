# Minimap refresh that looks only at changed cells (#703)

## Why

- Every 0.5 s the minimap asked `ShroudSystem` for the state of all cells and painted all cells again, both in GDScript. The game stood still for 0.12 s on 120 x 150 cells and for 1.7 s on 512 x 512.
- For each entity it asked the shroud again, which took longer than drawing the dot.

## What Changes

- The minimap keeps the shroud state and the shaded ground of every cell and changes them only where the shroud changed. The dots read the kept state.
- All cells are painted again only with a new terrain, when the shroud or fog toggle is switched, or when the local player's team changes.
- A new map shows its shroud at once. Until now the whole terrain was visible until the first refresh.
- Colours, dots, their order and clicks stay as they are.

## Impact

- Code: `scripts/ui/Minimap.gd`, and a query in `ShroudSystem` for the cells that changed since its last tick.
