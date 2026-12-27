# Jumpjets do not land in a gate (#632)

## Why

The search for a landing cell does not know gates. A jumpjet lands in a gate of its owner, or in an open one of an enemy, and stands in the barrier or keeps the gate open.

## What Changes

- A jumpjet that is ordered onto a gate, or whose landing cell became one, lands in the nearest other cell.

## Capabilities

### Modified Capabilities

- `gates`: where a jumpjet may land.

## Impact

- Code: `MovementController._is_destination_unusable` uses the same check as the search for a free cell.
