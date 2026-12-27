# Find a refinery at any distance (#564)

## Why

A harvester found a refinery only within 20 cells. The queue penalty was added before the comparison with that limit, so a busy refinery was found only from about 17 cells, and one with three waiting harvesters not at all. A full harvester then waited forever.

## What Changes

- No distance limit. Every own, compatible refinery is a candidate.
- The queue penalty only ranks, and it counts in cells: ten cells per harvester ahead. It was added to the squared distance before, where it means less and less the farther away the refinery is.
- A refinery that the terrain cuts off is skipped after the harvester has found that out by driving there.
- Dock hosts are in their own group, so a search looks at 20 refineries instead of all entities.

## Impact

- Code: `DockClientComponent.gd`, `DockHostComponent.gd`, `MovementController.gd` (`has_terrain_path_to`).
- `DockClientComponent.search_radius_cells` is gone. Nothing set it.
- Out of scope: a zone map for reachability, see design.
