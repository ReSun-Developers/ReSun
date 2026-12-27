# Tick Tank, artillery, sensor array and ICBM launcher deploy (#573)

## Why

The deployed forms of these vehicles exist as structures, but only the MCVs name what they deploy into. The four vehicles cannot deploy in a match and the deployed forms cannot pack up. The Nod sensor array has no deployed form.

`DeployComponent` was written for the MCV. It drops the veterancy of its source, can lose a hit point to rounding, and lets a vehicle on a bridge unfold on the ground below. A deploying unit with a weapon also turns towards the next enemy in range while it should turn to its deploy side. The building code treats every structure as a base building, so a Tick Tank would extend the build radius and could be sold.

## What Changes

- The entity data links the vehicles and their deployed forms in both directions, with the side the original turns them to. New: `NOD_DEPLOYED_SENSOR_ARRAY`, which uses the art of the GDI one.
- **Deployed vehicle**: a structure with a 1x1 foundation that packs up again. It gives no build radius, cannot be sold, and exchanges experience with its vehicle in both directions.
- A packed-up unit faces the side it deployed towards.
- A unit takes no target from the deploy order until the swap.
- A deployed vehicle does not unfold on a cell with a bridge deck.
- Deployed forms cost as much as their vehicle, and the armed ones are trainable, so that kills by and of them count for veterancy.
- The Nod artillery is marked `deploy_to_fire`. Nothing reads the flag before #359.

## Impact

- Code: `DeployComponent`, `CombatComponent`, `StatsComponent`, `EntityData`, `BuildingManager`, `SellOrderGenerator`.
- Data: five vehicles, their four deployed forms and one new one.
- Tests: `test_deployable_vehicles.gd` (new).
- Out of scope: the fire gate (#359), what the sensor array detects and what the launcher launches, the end of a match, which does not exist yet.
