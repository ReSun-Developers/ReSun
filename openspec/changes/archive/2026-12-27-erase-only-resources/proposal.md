# Erase only touches resource crystals (#555)

## Why

The map editor's Erase tool drops every entity under the brush from the saved map when it is not a crystal, but leaves its model on screen. A tree, building or unit still looks placed and is missing after the map is saved and loaded. Erase also runs again on every mouse movement, so one drag removes more than Strength per cell.

## What Changes

- Erase leaves entities that are not harvestable resources alone, on the map and in the saved data.
- Erase applies Strength once per cell per stroke, like painting.
- A tree from the Place Tree tool can be selected and deleted at once. So far that worked only after the map was loaded again, and Erase was the only way to get it out of the map.

## Impact

- Code: `ResourcePainter.gd`, the editor's `EntityPlacer.gd`.
- Tests: `test_editor_resource_data.gd`.
- Out of scope: painted crystals still cannot be selected before the map is loaded again; Erase removes them.
