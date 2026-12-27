# land-types

## MODIFIED Requirements

### Requirement: LandType resource class
The system SHALL provide a `LandType.gd` resource class defining a terrain surface type's identity and editor presentation. Properties SHALL include `id: String`, `display_name: String`, `color: Color` (editor/debug), and `group: String` (editor bottom-bar tileset grouping, default empty). Surface identity is the only functional property — all movement behavior for a surface is defined by per-locomotor terrain speeds, not by the LandType itself. `group` is presentation-only and SHALL have no gameplay effect. For the ground look a LandType SHALL also carry `is_lat: bool` (default false: a surface with its own tiles), `lat_priority: int` (default 0) and `joins: PackedStringArray` (land types met without an edge; naming one side is enough).

#### Scenario: Create clear land type
- **WHEN** a LandType resource is created with `id = "clear"`, `display_name = "Clear"`, `color = Color(0.4, 0.7, 0.3)`
- **THEN** the resource holds those values and defines no movement behavior of its own

#### Scenario: Group defaults to empty
- **WHEN** a LandType resource is created without setting `group`
- **THEN** `group` is an empty string

#### Scenario: Grouped browsing
- **WHEN** two LandTypes share the group `"Sand"`
- **THEN** the editor bottom bar lists them together under the Sand group

#### Scenario: The seven LATs
- **WHEN** the land types of Tiberian Sun are loaded
- **THEN** `clear`, `rough`, `sand`, `pavement`, `green`, `crystal` and `mold` have `is_lat` set, and `water`, `cliff`, `road`, `railroad` and `resource` do not

### Requirement: Painted land type overlay persists in map JSON
`TerrainSystem` SHALL persist the sparse painted land-type overlay: assigning a non-default land type SHALL record it, assigning the default (`clear`) or an empty id SHALL clear the override, and `export_to_json` SHALL write only the non-default overrides as a `"land_types"` object. `import_from_json` SHALL restore the overlay, and a map without the key SHALL load with no overrides. Known layers SHALL be written as a `"land_layers"` object (cell -> number), also for cells of the default land type, and restored on import; a malformed entry SHALL be skipped.

#### Scenario: Override round-trip
- **WHEN** a cell is painted `rough` and the map is exported and re-imported
- **THEN** that cell reports `rough` as its painted land type

#### Scenario: Default is not persisted
- **WHEN** a cell is painted `clear`
- **THEN** no `"land_types"` entry is written for it and it reports no painted override

#### Scenario: Absent key loads clean
- **WHEN** a map with no `"land_types"` key is imported
- **THEN** every cell reports no painted override

#### Scenario: Layers round-trip
- **WHEN** clear is placed into a pavement patch and the map is exported and re-imported
- **THEN** the clear cell still lies on top of the pavement

#### Scenario: Older map without layers
- **WHEN** a map has `"land_types"` but no `"land_layers"`
- **THEN** each cell has the `lat_priority` of its land type as its layer
