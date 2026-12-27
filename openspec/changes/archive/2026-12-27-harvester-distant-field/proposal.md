# Harvester keeps going to a distant field (#576)

## Why

A harvester gave up a field five seconds after the order, wherever it was by then. A field more than about seven cells away was never reached unless it happened to be the nearest one. The harvester also started to collect wherever its path ended, for example across a river.

## What Changes

- The time limit counts from the last cell the harvester entered, not from the order, and is ten seconds.
- A harvester that stops short of its field tries again every two seconds until that limit.
- It collects only on the field's cell or next to it.
- A field it gave up on is skipped, five cells around included, until there is no other field or the player orders one.
- A field that disappears on the way is replaced at once.

## Impact

- Code: `HarvestComponent.gd`.
- Tests: `test_harvester_distant_order.gd` (new).
- Out of scope: checking before the drive whether a field can be reached.
