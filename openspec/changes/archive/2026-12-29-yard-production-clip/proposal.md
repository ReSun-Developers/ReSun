# Production clip of the construction yard (#729)

## Why

In the original, the crane of the construction yard works when a finished building is placed. A `PRODUCTION` clip plays only while a unit leaves a factory or a service depot repairs, so a yard never played one, and its crane would have been hidden at rest.

## What Changes

- ProductionManager tells the factory a placed building comes from. That is the one it would pick for the queue.
- The `PRODUCTION` clip of a construction yard rests in view on its first frame and plays once for that.

## Impact

`ProductionManager`, `FactoryComponent`, `ArtComponent`. No new art field: `EntityData.factory` already tells a yard from other factories. Game rules stay unchanged.
