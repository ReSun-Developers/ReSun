extends Node3D

@export var terrain_json_path: String = "res://games/ts/assets/test_map01.json"


func _enter_tree() -> void:
    RulesPatch.start_match([MapLoader.read_rules(terrain_json_path)])


func _exit_tree() -> void:
    RulesPatch.end_match()


func _ready() -> void:
    _load_terrain()


func _load_terrain() -> void:
    if FileAccess.file_exists(terrain_json_path):
        MapLoader.load_map_into(terrain_json_path, self)
        return
    _create_test_terrain()


func _create_test_terrain() -> void:
    # Build a 6x6 plateau centered on the map, raised to height 2
    var half := floori(TerrainSystem.grid_cells.y * 0.5)
    for x in range(half - 3, half + 3):
        for z in range(half - 3, half + 3):
            TerrainSystem.raise_cell(Vector2i(x, z))
            TerrainSystem.raise_cell(Vector2i(x, z))

    # Export the test terrain for reuse
    TerrainSystem.export_to_json(terrain_json_path)
