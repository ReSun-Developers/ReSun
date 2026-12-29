# Production clip of the construction yard

## Decisions

The signal comes from the place where the ready entry of a finished building is used up, not from `BuildingManager.building_placed`. That one is also emitted for the debug ghost, which no yard has made, and not for upgrades and pavement, which come from the same queue.

ProductionManager picks the yard with the search it uses to release units. A yard that is switched off or folds up is passed over, and without a yard nothing plays.

## Trade-offs

A blackout pauses a clip with `requires_power`, and it goes on afterwards, like every clip started by `play_clip()`. A building placed in the dark therefore moves the crane when the power is back.
