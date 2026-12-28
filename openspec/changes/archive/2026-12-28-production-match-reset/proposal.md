# Production ends with its match (#523)

## Why

`ProductionManager` was never reset when a match replaced another one. A structure that waited to be placed came along: the player could place it for free in the next match, or cancel it and get the credits of the last match. It also blocked the building queue of the next match. Build mode stayed on, so a click on the new map built the structure of the last match.

## What Changes

- `ProductionManager.reset_for_match()` drops all production state, ends build mode, announces the end once per queue and refunds nothing.
- `MissionBoot` calls it before the old World root leaves the tree. Afterwards the old factories would cancel their orders one by one, with a refund.

## Impact

- Code: `ProductionManager.gd`, `MissionBoot.gd`.
- Within a match nothing changes: a finished structure still survives the loss of its factory.
