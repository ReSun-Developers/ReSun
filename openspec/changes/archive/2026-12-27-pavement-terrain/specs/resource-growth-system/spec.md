## MODIFIED Requirements

### Requirement: Tiberium target cells ignore units and respect terrain

When tiberium germinates or spreads onto a cell, the target-cell test SHALL refuse the cell only
for permanent obstructions and terrain: a building, a bib cell, non-buildable terrain, or a land
type with `allows_resources` off. Resources that the map puts on such ground stay and grow. It
SHALL NOT refuse a cell because a unit is standing on it. This matches the original TS engine,
whose target test (`CellClass::Can_Tiberium_Germinate`) consults buildings, terrain objects, and
`Ground[Land_Type()].Build`, but has no occupant check — tiberium spreads and thickens under
units. The test SHALL route through the shared resource-intent occupancy query
(`SpatialHash.is_cell_free_for_resource`). The existing separate rule that a cell already
containing a resource grows that resource instead of spawning a new one is unchanged and is
evaluated by the caller, not by the occupancy intent.

#### Scenario: Tiberium spreads under an idle unit
- **WHEN** a spread or tree-seed target cell has buildable terrain, no building or bib, and an idle unit standing on it
- **THEN** the cell is accepted and tiberium appears there

#### Scenario: Tiberium grows under a unit
- **WHEN** an existing resource cell with a unit standing on it receives growth
- **THEN** its amount increases as normal

#### Scenario: Water and slope cells reject tiberium
- **WHEN** a candidate target cell's terrain type is neither `""` nor `"clear"`
- **THEN** the cell is refused

#### Scenario: Building and bib cells reject tiberium
- **WHEN** a candidate target cell is a building footprint or a bib cell
- **THEN** the cell is refused

#### Scenario: Pavement rejects tiberium
- **WHEN** a candidate target cell is pavement
- **THEN** the cell is refused, while a clear or sand cell beside it is accepted
