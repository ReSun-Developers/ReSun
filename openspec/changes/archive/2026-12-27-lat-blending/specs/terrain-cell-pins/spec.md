# terrain-cell-pins

## MODIFIED Requirements

### Requirement: Pin persistence in map JSON
`TerrainSystem.export_to_json` SHALL write the `_cell_pins` overlay as a `"cell_pins"` object, omitting the key when the overlay is empty. `import_from_json` SHALL restore pins for cells inside the diamond. A map without a `"cell_pins"` key SHALL load with no pins. The corner heights that a stamp gave its pinned cells SHALL be written as a `"pin_corners"` object (cell -> `[nw, ne, se, sw]`), because the vertex grid has one height for both sides of a cliff face. A malformed entry, or one for a cell without a pin, SHALL be skipped.

#### Scenario: Round-trip
- **WHEN** a map with two pinned cells is exported and re-imported
- **THEN** both pins and their vertices are restored

#### Scenario: Stamps that meet, overlap or lost a cell
- **WHEN** a map is saved after stamps were placed side by side or over each other, or after one cell of a stamp was unpinned
- **THEN** it loads with the same vertices and the same corners per stamped cell

#### Scenario: Absent key loads clean
- **WHEN** a map exported with no pins is imported
- **THEN** no cells are pinned

### Requirement: Stamp persistence through cell_pins
Stamped bridge ends SHALL persist through the `cell_pins` map JSON, like every stamp, without a section of their own. `TerrainSystem.export_to_json` SHALL write the `_cell_pins` overlay as `"cell_pins"`, and `import_from_json` SHALL restore the pins. Cells listed in `"pin_corners"` SHALL load as they were saved. For all other pinned cells the stamped object's `land` and `corners` SHALL be resolved again from its id, so a map with nothing but pins still rebuilds the bridge end. A map without a `"cell_pins"` key SHALL load with no stamped ends.

#### Scenario: Stamp round-trips
- **WHEN** a map with a stamped bridge end is exported and re-imported
- **THEN** the end cells and their geometry are restored from the pins

#### Scenario: No new JSON section
- **WHEN** a map with stamped bridge ends is exported
- **THEN** the ends appear under `"cell_pins"` and no new bridge-ends key is written

#### Scenario: Absent key loads clean
- **WHEN** a map exported with no pins is imported
- **THEN** no cells are pinned or stamped
