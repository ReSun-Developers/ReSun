# Design

## What the original does

| Question | Original |
|---|---|
| What can be lifted | Every vehicle type, no size limit, one at a time. No infantry, aircraft or structures. |
| Whose | Own and allied. |
| Order | Empty: the tote cursor over the vehicle. Loaded: a click on the ground, or the deploy command. |
| Refused for the moment | The vehicle docks, unloads, deploys, is in a factory or below a bridge. |
| While it waits | The vehicle drops its orders and stands still. An order to it calls the lift off. |
| While carried | Off the map: no blocking, no shots, no orders, no sight. |
| Where it comes down | A cell without units, structures or terrain objects that a tracked vehicle can pass, so slopes are fine and water and cliffs are not. On a bridge cell: the deck. Otherwise the nearest such cell. If it cannot be placed, it stays aboard. |
| Fog | Explored ground is fine. Aircraft have `MoveToShroud=no`: no orders to ground that was never seen. |
| Shot down | The load dies too, credited to the shooter (`Kill_Cargo`). |
| Speed with a load | The same. |

The issue asks that a drop on blocked ground is refused. The original does not put the vehicle there either, but goes on to the nearest free cell. That is what happens here.

## The load stays in the scene tree

Passengers of a transport are taken out of the tree. That does not work for a vehicle: a transport that leaves the tree throws its own passengers out, and a harvester ends its dock. So the vehicle keeps its place. Its components are switched off (`process_mode`), which also takes its areas out of the physics space, and it leaves the groups that the spatial hash, clicks and drag boxes read. `ArtComponent` stays on. The vehicle itself must not be switched off, because `UnitMeshRenderer` shows such units outside the fog. Mission counts depend on neither.

## Flight is a block of its own

Paths, splines, surface levels and avoidance do not apply to aircraft, so the flight code branches off at the start of `_set_target_position`, `_physics_process` and `stop` and shares only the state, the waypoints and the signals. In the air an aircraft has a surface level that no cell has. Everything that asks for the units in a cell asks for a level, so nothing else had to learn about aircraft.

An aircraft that comes to rest checks the cell first. If it is free, the aircraft takes it before it descends. If not, it stays up until it is. `landing_rule` and `rest_height` let the Carryall change both without a special case: it comes down onto the vehicle, or hovers with the load just above the ground.

## Numbers

`cargo_offset` is `(0, -0.8, 0)`. The original hovers 100 leptons (0.78 units) above the ground to lift and drop. The flight level is `FlightLevel=600` (4.69 units).

## Differences

- The cursor already shows that a vehicle is busy. The original shows the tote cursor and gives the order up afterwards.
- Vehicles without an owner cannot be lifted.
- A harvester waits for an order after the drop. The original starts to harvest when it is set down on tiberium.
- Infantry in a lifted transport dies with it. In the original it does too; here a transport on the ground lets its passengers out.

## Sources

- <https://modenc.renegadeprojects.com/Carryall>, <https://modenc.renegadeprojects.com/MoveToShroud>
- <https://github.com/OpenTS-Developers/OpenTS>: `code/aircraft.cpp`, `code/unit.cpp`, `code/techno.cpp`, `manual/content/systems/aircraft-operations.md`
- <https://github.com/Vinifera-Developers/Tiberian-Sun-INIs>: `RULES.INI`, `[TRNSPORT]`, `[General]`
