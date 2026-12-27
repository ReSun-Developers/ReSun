# Design

## The original

Sources: `rules.ini` (`NAPOST`, `NAFNCE`), the OpenTS manual page on laser fences, and issue #633, which lists the checked behaviour. A map lists only its posts; they connect when the map is read. A run is off until both posts have finished their buildup.

Differences, all on purpose:

- Pathfinding knows a fence that is on. In the original units walk up to it and stop.
- A lost middle post leaves the outer posts unconnected, as in the original.
- Shells with a high arc fly straight here, because the flight has no arcs yet. They pass the fence by their data (`is_high_arc`), not by their height.

## Barrier and fence

`EnergyBarrierComponent` knows nothing about posts. It has a state, and in it the rules for units and shots. `FenceRun` holds the sections of one run and decides the state from the two posts. The posts call it when their power, their buildup or their owner changes, so nothing runs per frame.

## Solid only while on

A gate keeps its cells in the set of building cells and lets some units pass. A fence that is off is no obstacle for anybody: units also stop, wait and settle in it. So its cell is in that set only while it is on, and all code that asks for buildings is right without a change. A second table holds the barriers in both states. It keeps structures, produced units and tiberium off the cell.

## No health instead of an exception

A section with `targetable = false` gets no health, hitbox or selection area. All code that looks for targets skips what has no health, so no list of exceptions is needed. `BuildingManager` does not register sections either: they give no build radius, count for no prerequisite and cannot be sold.

## Order of events

`PowerGrid` counts a post when its buildup is over. The post asks for its power after that, or a post that takes the last power would switch the fence on for a moment, and kill. The same holds for a change of owner. The connections are made in this order, and tests cover both cases.

## What is in the way

Trees, rocks and bridges were in no table by cell. `SpatialHash` now counts such map objects per cell. Only the laser fence asks it. Structures can still be placed on trees, as before.

## Placing on a section

The run is removed before the new structure appears, and a post then connects like any other. The two halves are new runs, so no code splits one.
