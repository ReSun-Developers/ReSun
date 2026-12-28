# The map editor saves what it lets you edit (#623, #685)

## Why

The properties panel wrote facing and player next to the entity's map data and not into it, so both were lost on saving, and it showed "Player 0" and "N" for every loaded entity. The R key looked for the entity id in the same wrong place and did nothing. Maximum health, power, cost and tech level could be edited too, but a map has no place for them. The minimap called a function that does not exist, once per entity and frame.

## What Changes

- Facing (panel and R key), player and current health go into the map data and survive saving and loading. The panel shows the values of the loaded map.
- A new player also sets the house of an entity that has one, because the house wins when the map is loaded.
- Maximum health, power, cost and tech level are shown, but not editable. Changing a type per map is #642.
- R and Backspace no longer act on the selection while somebody types into a text field.
- Structures and overlay do not turn, neither with R nor in the panel.
- The minimap shows a dot per entity in the color of its owner.

## Impact

- Code: `EntityProperties.gd`, `EntitySelector.gd`, `Minimap.gd` in `scripts/editor/`.
- The map format does not change.
