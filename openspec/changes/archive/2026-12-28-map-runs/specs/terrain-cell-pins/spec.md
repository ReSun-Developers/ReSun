# terrain-cell-pins Specification Delta

## MODIFIED Requirements

### Requirement: Pin persistence in map JSON
`TerrainSystem.export_to_json` SHALL write the `_cell_pins` overlay as a `"cell_pins"` object, omitting the key when the overlay is empty. `import_from_json` SHALL restore pins for cells inside the diamond. A map without a `"cell_pins"` key SHALL load with no pins. The corner heights that a stamp gave its pinned cells SHALL be written as a `"pin_corners"` object (cell -> nw, ne, se, sw), because the vertex grid has one height for both sides of a cliff face. A malformed entry, or one for a cell without a pin, SHALL be skipped.

#### Scenario: Round-trip
- **WHEN** a map with two pinned cells is exported and re-imported
- **THEN** both pins and their vertices are restored

#### Scenario: Stamps that meet, overlap or lost a cell
- **WHEN** a map is saved after stamps were placed side by side or over each other, or after one cell of a stamp was unpinned
- **THEN** it loads with the same vertices and the same corners per stamped cell

#### Scenario: Absent key loads clean
- **WHEN** a map exported with no pins is imported
- **THEN** no cells are pinned
