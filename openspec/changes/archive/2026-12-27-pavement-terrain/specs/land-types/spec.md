## MODIFIED Requirements

### Requirement: LandType resource class
The system SHALL provide a `LandType.gd` resource class defining a terrain surface type's identity and editor presentation. Properties SHALL include `id: String`, `display_name: String`, `color: Color` (editor/debug), and `group: String` (editor bottom-bar tileset grouping, default empty). All movement behavior for a surface is defined by per-locomotor terrain speeds, not by the LandType itself. `group` is presentation-only and SHALL have no gameplay effect. For the ground look a LandType SHALL also carry `is_lat: bool` (default false: a surface with its own tiles), `lat_priority: int` (default 0) and `joins: PackedStringArray` (land types met without an edge; naming one side is enough). Two rules SHALL belong to the ground itself: `allows_resources: bool` (default true: resources can start to grow, TS `AllowTiberium`) and `allows_burrowing: bool` (default true: subterranean units can dig in and come up, TS `AllowBurrowing`).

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

#### Scenario: Rules of pavement
- **WHEN** the land types of Tiberian Sun are loaded
- **THEN** `pavement` has `allows_resources` and `allows_burrowing` off

### Requirement: New land types ship with locomotor speeds
Every locomotor whose `terrain_speeds` lists `clear` SHALL list `sand`, `green`, `crystal` and `mold` at clear's multiplier, and `pavement` at road's, because the original's pavement tiles are road ground. LAT `crystal` is a ground surface and SHALL NOT be conflated with tiberium resource entities. Painting any of these types SHALL NOT block ground units.

#### Scenario: Passability parity with clear
- **WHEN** a ground locomotor lists `clear` at a multiplier
- **THEN** it lists `sand`, `green`, `crystal` and `mold` at the same multiplier and passes them

#### Scenario: Pavement is as fast as a road
- **WHEN** a ground locomotor lists `road` at a multiplier
- **THEN** it lists `pavement` at the same multiplier
