# Design

## What the original does

Read for behaviour in OpenTS b016fcf9 and in the Red Alert source that EA has published.

- `BuildingClass::Exit_From_Weapons_Factory` refuses a unit while the building is in `MISSION_UNLOAD`. `Do_MISSION_UNLOAD` opens the door, sends the unit out, waits until it is no longer tethered, closes the door, and ends when the door is closed.
- `UnitClass::Per_Cell_Process` breaks the tether when the unit is on a cell without a building, or has arrived. A unit that is destroyed or loaded breaks the contact in `RadioClass::Limbo`. The rally point plays no part.
- Other factories let one unit out at a time as well (`BuildingClass::Exit_Object`: not while in radio contact).
- `HouseClass::Place_Finished_Objects` tries again in every frame, without a click. Red Alert sends the order once when the unit is finished (`SIDEBAR.CPP`).
- When the first factory is blocked, the unit tries the others of its house (`Exit_Through_Other_Factory`, in Red Alert `BUILDING.CPP`, `case STRUCT_WEAP`). The primary factory stays primary.
- The cameo shows "Ready" while the unit waits. A right click cancels and refunds it.

One difference is on purpose: the original closes the door behind every unit. Here it stays open when the next one follows at once (#661).

## When a unit has left

Its origin is outside the footprint, bib included. The next unit then appears more than two cells behind it. A unit at rest on the bib counts as out, as in the original. One at rest in the solid part does not, and it is sent out again after a second.

`ExitComponent` looks at its one unit in each frame. Signals of the unit would not do: there are many ways to disappear, and none of them for "crossed the edge".

## Who waits for what

`FactoryComponent.became_free` and `factories_changed` set a flag in `ProductionManager`, which looks for factories once in the next frame. It does not act in the signal itself, because a factory that enters the tree cannot place a unit yet, and because the door has to get its order to close before the one to open.
