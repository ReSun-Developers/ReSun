# Tasks

- [x] 1.1 `test/unit/test_map_file.gd` and `test_map_editor_keeps_data.gd`: round trip of every kind of ground, wrong `cells`, size limit, wrong types. Confirm that they fail on main.
- [x] 2.1 Export without `cells`.
- [x] 2.2 Size check before anything of the current terrain is dropped; the loader and the editor stop at a refused map.
- [x] 2.3 One reader for all cell layers that skips what does not fit.
- [x] 3.1 Save the maps in the repo with the game's own export, compare the terrain cell by cell and all other keys.
- [x] 4.1 Lint, format and the whole suite.
