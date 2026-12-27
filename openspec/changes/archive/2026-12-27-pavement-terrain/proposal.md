# Proposal

## Why

Pavement was a 1x1 building that could not be built (#585). In the original it is no building: placing it turns the ground into pavement and nothing else remains.

## What Changes

- `EntityData.to_land_type` makes an entity a terrain modifier: placing it changes the land type of its foundation and leaves no entity. A mod adds its own in data.
- Pavement gets the original's values: 75 credits, 4x4, tech level 6, for both sides, needs a barracks, at most three cells away from the base.
- Blocked cells keep their ground, the others change. Unlike the original, slopes take pavement too.
- Pavement does what it does in the original: it is as fast as a road, tiberium does not spread onto it, and subterranean units neither dig in nor come up on it. The last two are flags on `LandType`.
- The map editor and the map loader change the ground as well.

## Capabilities

### New Capabilities
- `terrain-modifiers`: data, cells, payment, preview, and pavement's values.

### Modified Capabilities
- `building-manager`, `placement-grid-overlay`: placing and marking a terrain modifier.
- `land-types`: `allows_resources`, `allows_burrowing`, pavement at road speed.
- `resource-growth-system`, `locomotor`: they respect the two flags.
- `map-loader`, `entity-placement`: a terrain modifier paints instead of spawning.
- `foundation-component`, `entity-factory`: pavement is no example of a building any more.

## Impact

- Code: `BuildingManager`, `PlacementGridOverlay`, `EntityData`, `LandType`, `TerrainSystem`, `SpatialHash`, `MovementController`, `MapLoader`, the editor's `EntityPlacer`.
- Out of scope: craters (there is no crater system yet), removing pavement in the editor (#369), the cameo and a better ground texture.
