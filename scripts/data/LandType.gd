class_name LandType extends Resource

@export_group("Land Type")
## Unique identifier for this terrain surface (e.g. "clear", "water").
@export var id: String = ""
## Human-readable name shown in UI tooltips.
@export var display_name: String = ""
## Display color for editor/debug visualization.
@export var color: Color = Color.WHITE
## Editor bottom-bar tileset grouping (e.g. "Sand", "Pavement"). Presentation
## only — has no gameplay effect.
@export var group: String = ""

@export_group("LAT")
## Whether this land type is a LAT: ground that can be placed on any other LAT
## and blends with it. Off for surfaces with their own tiles (water, cliff, road).
@export var is_lat: bool = false
## Layer of cells whose placing order is unknown (e.g. older maps). The LAT with
## the higher value lies on top and holds the edge.
@export_range(0, 255) var lat_priority: int = 0
## Land type ids this one meets without an edge (e.g. pavement and paved road).
## Naming the other side once is enough.
@export var joins: PackedStringArray = PackedStringArray()

@export_group("Rules")
## Whether resources (tiberium) can start to grow here (TS `AllowTiberium`).
## Resources that the map puts here stay and grow.
@export var allows_resources: bool = true
## Whether subterranean units can dig in and come up here (TS `AllowBurrowing`).
@export var allows_burrowing: bool = true
