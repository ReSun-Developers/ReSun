class_name GroundArtData extends Resource

## Ground texture of one LAT, per theater. Registered by TerrainCatalog from
## `art/terrain/` under the LandType id it serves. The texture and import format
## is described in games/ts/assets/textures/ground/README.md.

@export_group("Ground Art")
## LandType id this ground texture serves (e.g. "sand").
@export var id: String = ""
## Path of the texture set without the map suffix: "<base>_albedo.png",
## "<base>_normal.png" and "<base>_roughness.png". Normal and roughness are optional.
@export_file var texture_base: String = ""
## Per-theater replacement: theater id -> other texture base path. Theaters not
## listed use `texture_base`.
@export var theater_overrides: Dictionary = {}
## Size of one repeat of the texture on the ground, in metres. A cell is 2 m.
@export_range(0.5, 64.0) var tile_size: float = 8.0


## File of one map ("albedo", "normal" or "roughness") in a theater, or "" when
## there is none.
func texture_path(map: String, theater_id: String) -> String:
    var base := String(theater_overrides.get(theater_id, texture_base))
    if base.is_empty():
        return ""
    var path := "%s_%s.png" % [base, map]
    return path if ResourceLoader.exists(path) else ""
