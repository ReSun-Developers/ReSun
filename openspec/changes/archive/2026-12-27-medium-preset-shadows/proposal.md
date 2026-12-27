# Shadows of the preset Medium (#580)

## Why

With the preset Medium, structures have a faint shadow in the wrong place and most units have none, so things seem to float. The shadow quality Low that Medium used has a map of 1024 and two PSSM splits. The game camera is orthographic and 300 units away, so the first split covers nothing on screen and the visible one gets half of an already small map. The engine counts the normal bias in map texels. With texels that large it pushes the shadow lookup so far that small shadows disappear.

## What Changes

- Every shadow quality uses the orthogonal mode, as High already did.
- The normal bias follows the map size, so that shadows stay where High shows them.
- The preset Medium uses the shadow quality Medium (map of 2048).
- High, Ultra and Low are unchanged.

## Impact

- Code: `GraphicsSettings.gd`.
- Tests: `test_graphics_settings.gd`.
- A saved Medium keeps its stored shadow quality Low. The picker then shows Custom until Medium is chosen again.
