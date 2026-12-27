# Design

Original engine: OpenTS b016fcf9, `code/`.

## Orders

The original has both rules where it executes a player's order (`event.cpp` 1254 to 1275): an order to enter the building that the unit already has contact with returns at once, and any other order breaks the contact with a refinery, even in the middle of docking. `seek_dock` with a specific host is that order here, so both rules sit there, and `HarvestComponent` does not change for them.

## Progress instead of travel time

The original has no timeout: the refinery keeps its contact (`RADIO_DOCKING`, `building.cpp` 493) until the harvester breaks it. ReSun keeps the 5 s because a client that hangs would block the dock for everybody.

What counts as progress:

- *Closer to the dock than ever before* fails on a detour around a cliff or a wall.
- *Has moved* fails for a harvester that is pushed to and fro in a crowd.
- *Is on a cell it has not been on during this approach* handles both, and can happen only a limited number of times. The host already has the docker, so it needs nothing from the client.

## Where to wait

The original does not send waiting harvesters to fixed places: one that is more than 3 cells away drives to a free cell near the refinery, the others stay where they are (`Do_MISSION_HARVEST`, `FINDHOME`). An empty one on the building drives off (`GOINGTOIDLE`), and units that stand in the way of a friendly one scatter (`MOVE_TEMP`, `drive.cpp` 1138). ReSun has no general rule for making room, so waiting units must not close the way in the first place.

Before, the wait cells were the free cells nearest to the dock, which are its exits. Two harvesters could pick the same cell; the second one was then moved to the nearest free cell, often the pad or the dock cell. The step off the dock was tried once, and used `find_nearest_host`, which did not return a busy refinery.

Now the search spreads out from the dock over passable ground. A wait cell touches neither the dock, a pad nor anything impassable, so a passage is not plugged. Of the rest every second cell is used, like one colour of a checkerboard: units move diagonally, so the other colour stays connected however many wait. Reserving the cell keeps two units from choosing the same one.

A tight place may have no such cell. Then any free cell off the pads is taken, because staying on the dock would be worse.

One search takes 1.5 to 5 ms. It runs when a harvester joins a queue, leaves the dock with nothing to do, or was pushed off its cell.

## Unit on the dock cell

The one who needs the cell sends the idler away, at most once a second. That covers every way to get there, for example a tank that the player parked. An enemy unit has to be destroyed, as with a factory exit (#164).

## Not covered

Own units that the player parks in a closed ring around the dock are not moved. The harvester waits, as it does today.
