# Design

## The original

Sources: `rules.ini` (`[General]` with `GDIGateOne/Two`, `NodGateOne/Two`, `WallTower`), the OpenTS reconstruction and its manual page on walls and gates, `CellClass::Wall_Update` in the released Red Alert source, and the Tiberian Sun mod of OpenRA.

- Every wall cell has four bits, one per side. A side counts when the same kind of wall stands there. The owner does not matter: walls of an enemy join too. Diagonals never count.
- A gate is joined at its two ends only.
- The component tower joins GDI walls from all four sides. Nod walls do not join it. The project decided otherwise: here the tower joins every kind of wall. Laser fences are not walls in this sense: they and their posts join only each other.
- A change updates the four cells around it.

## A list of names instead of rules

The original names the gates and the tower in the rules, once for all walls. Here each wall names its neighbours in `connects_to`, so other titles need no code. That a gate is joined at its ends follows from its foundation: a structure that is longer than wide has two ends.

## Own cell table

`WallConnections` keeps its own table of structures by cell. `SpatialHash` has one too, but it is about occupancy: it does not contain wall overlays that come with a map, and nothing from the map editor, where all entities are detached. Both must join. A later owner of a cell also has to survive the removal of the former one, which happens when the editor loads a map over another.

## Cost

A signal to all walls would cost the square of the number of walls when a map loads. The table finds the neighbours directly, so a change costs four lookups for each cell of the structure, and about 40 µs for each wall that is updated. A wall whose model has not loaded yet is skipped and gets its shape when the model arrives.

All pieces are nodes of the model, and those that do not fit are hidden. One mesh per combination would need 16 meshes for each wall and state.

## Fog

A ghost ignores changes and is refreshed on release, like the damaged body. The first shape is the exception. A structure built under fog becomes a ghost while it enters the tree, before it can know its neighbours, and a model that loads late becomes one at once. Without a shape all pieces would show together. So the first ghost gets the neighbours of that moment.

A wall in sight next to a wall under fog still follows the truth, as in the original.
