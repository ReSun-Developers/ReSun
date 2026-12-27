# Design

## What the original does

Read for behaviour in the published Red Alert source (`FOOT.CPP`, `DRIVE.CPP`) and in OpenTS (`foot.cpp`, `drive.cpp`).

- A unit checks each cell before it enters it. A blocked cell stops it there, and it plans again.
- In Tiberian Sun the map is divided into zones. A goal in another zone, which is what a closed wall leads to, ends the order at once.
- A goal in the same zone without a path means that units are in the way. The unit then tries again after `PathDelay` (0.01 minutes in Tiberian Sun, so 0.6 seconds), up to ten times, and gives up.

ReSun has no zones. What stands on the next cell decides instead: a building ends the order, a unit starts the wait.

## Waiting

The wait uses the state `WAIT` and a counter. During the wait the unit only looks whether the obstacle has gone, and searches when it has. The original searches each time, but a search costs far more here.

If another unit is on the same cell, the unit does not wait. A column would otherwise pile up in one cell.

A unit that is inside a building keeps its old path. A produced vehicle leaves the factory on a path that ignores buildings, and a new plan from there finds nothing.

## Cost

A search without a way takes 20 to 60 ms on a busy machine. `DeadEnds` keeps the last results for one second. A result counts for another unit when it can walk straight to the start of that search, and from its own goal straight to the other goal. The greedy step of the pathfinder checks this, so terrain, height and buildings are respected. A change to buildings, terrain or bridges drops all results. Every cell that was closed for that search must be closed for this unit too. Otherwise a gate, infantry in front of a crusher, or a unit that stands in the gap itself would pass the failure on to a unit that has a way. The price is that a group that stands still searches for each vehicle, as before: every parked vehicle is an obstacle for the others, but not for itself.

A search also gives up at its limit. A unit that starts nearer to a way out can find it, so its start may be at most six cells away.

300 units, ordered eight per frame, gap closed after one second, 20 seconds measured, four cells wide gap. Times are for all movement ticks of one frame, on a shared machine:

| | Searches | Worst frame | Mean | Units in or through the wall |
|---|---|---|---|---|
| Vehicles before | 637 | 922 ms | 21.2 ms | 6 |
| Vehicles after | 241 | 103 ms | 12.0 ms | 0 |
| Hover units before | 379 | 690 ms | 23.7 ms | 6 |
| Hover units after | 39 | 61 ms | 12.9 ms | 0 |
| Infantry before | 240 | 914 ms | 17.1 ms | 300 |
| Infantry after | 11 | 66 ms | 6.5 ms | 0 |

In a separate run with `DeadEnds` switched off, the worst frame stayed between 977 and 1320 ms.

Alternatives: zones like the original would answer the question exactly, but need a map of their own that follows every building and bridge. A limit of searches per frame spreads the cost but does not reduce it.
