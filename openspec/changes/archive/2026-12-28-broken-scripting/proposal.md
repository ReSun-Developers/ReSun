# Broken triggers, waypoints and variables do no harm (#702)

## Why

`triggers`, `waypoints` and `variables` of a map or a mission were read without a look at their types. A trigger that is no object, a number as an id or a text as a list raised script errors when the mission started, and no trigger worked. 30,000 triggers took 23 seconds, and triggers that force each other could fill the memory. Maps and missions can come from anybody.

## What Changes

- What has the wrong type is skipped, with one message for its list that names it. The rest is used and the mission starts. A trigger is used as a whole or not at all, because one without one of its events would fire too early.
- A number must be a whole number up to 1e9, as everywhere in `DataFields`.
- A trigger that refers to a waypoint or variable that was skipped is skipped as well. An action on a skipped trigger does nothing.
- Triggers that can be read and are wrong (unknown event or action, wrong number of parameters, a name that nobody declared) still reject all triggers of the mission, now with one message.
- Triggers that force each other queue no more actions than a tick can run. The messages about a used-up budget come once per mission.
- Actions on an object that is already gone do nothing.

Valid missions behave as before. The map editor keeps saving what it cannot read.

## Impact

- Code: `TriggerParser.gd`, `TriggerEngine.gd`, `ScenarioState.gd`, `MapLoader.gd`, `MissionBoot.gd`, `DataFields.gd`.
