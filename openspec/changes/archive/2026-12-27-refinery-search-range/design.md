# Design

## Original behaviour

`TechnoClass::Find_Docking_Bay` (OpenTS b016fcf9, `code/techno.cpp` 7951) loops over all buildings of the wanted type, without a distance limit. It keeps those in the same movement zone (`Map.Is_Same_Cell_Zone`) that answer `RADIO_CAN_LOAD`, and takes the nearest. `UnitClass::Do_MISSION_HARVEST` (`code/unit.cpp`, `FINDHOME`) compares the nearest free refinery with the nearest one of any kind plus `Queue_Wait_Distance`: the time the queue needs, as a distance the harvester could drive in that time. So the wait is added to a distance, not to its square. OpenTS added this rule to the original engine.

ReSun keeps its simpler rule of a fixed number of cells per docker, and now adds it to the distance as well.

## Reachability

ReSun has no movement zones. `movement_zone` is only metadata, and `Pathfinder` knows no connected areas. Measured on a 60x60 map (7200 cells), Redot 26.2 headless:

| | ms |
|---|---|
| flood fill of the map with the pathfinder's own rules, once per locomotor | 107 |
| path search that fails at a river | 40 |

A zone map would be the faithful solution. It grows with the map, and it has to be thrown away when the terrain changes, but `set_land_type`, breaking ice and the flattening under a new building report no change today. That is its own piece of work, and more than harvesters would use it.

The smallest sound rule costs nothing while refineries can be reached: the harvester drives to the best-ranked one, and only when its move finds no path does it ask whether the terrain is the reason. The pathfinder stops at a limit and then returns the way to the closest cell, so `has_terrain_path_to` goes on from there until it arrives or gets no closer. That is what the harvester itself does, so the answer fits what it can do. Units and buildings are left out: they move, or can be sold.

The price is one wasted trip per harvester and terrain change. The result is kept per client, because clients can have different locomotors.

The result also depends on where the client stood: it may be on the wrong side, or the search may have hit its limit. So when nothing else is left, a cut off refinery is tried again from another cell. A harvester that gives up stands on the cell it has noted, so it rests there, also between several cut off refineries.

## Cost

100 searches with 20 refineries take 5 ms, with 120 or with 2000 other entities. A search happens once per delivery, and every 2 s while no refinery is found.

## Alternatives

- One path search per refinery: 20 refineries would cost up to 800 ms per harvester.
- Forget the cut off refinery after each delivery: every load would first go to the river.
