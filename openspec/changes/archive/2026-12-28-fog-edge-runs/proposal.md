# The soft fog edge costs only what changed (#712)

## Why

`FogRenderer` computed the soft edge of shroud and fog again for the whole rectangle around all changed cells. Two units at opposite ends of a 120 x 150 map cost 19 ms in one tick, 50 units 73 ms, a reveal of the map 440 ms. Nearly all of it is the distance transform, which visits every cell of the rectangle in script, and the reset of the cells around every changed cell.

## What Changes

- The edge is painted from the runs of equal cells in the rows near a change: every run grown by 3, 2, 1 and 0 rings, one native call each. The cost follows the rows with changes and the runs in them.
- The two distances lie in one L8 texture each and no longer in the channels of one RG8 texture, because the engine paints whole pixels. The values and the picture stay the same.
- The states of the changed cells are read in one call that looks up the team once.

## Impact

- Code: `FogRenderer.gd`, `ShroudSystem.gd` (new `get_cell_effective_states`), `FogOfWarPlane.gdshader`.
- The refresh of all buildings and Tiberium fields in the same tick (#355) stays as it is.
