class_name ArtData extends Resource

## Art configuration for an entity — defines model, textures, animations,
## and rendering properties. Referenced by EntityData.art_data.

## Model
@export_group("Model")
@export var id: String = ""
## Whether this entity uses a voxel model (true) or a polygonal mesh (false).
# ponytail: schema-first, no consumer yet
@export var is_voxel: bool = false
## Whether the model supports player-color remapping (e.g., unit tinting).
@export var is_remappable: bool = false
## Path to the 3D model scene (e.g., "res://games/ts/assets/models/infantry/e1.glb").
@export var model_path: String = ""
## Structures only: model shown in place of model_path at or below half health
## (empty = the body does not change).
@export var damaged_model_path: String = ""
## Walls only (one cell): art ids of the structures this one joins on its four sides.
## The pieces of its models end in "__" and four hex digits: bit m says whether the
## piece shows with the neighbours m, where 1 = north (-Z), 2 = east (+X), 4 = south
## and 8 = west. South and west together are m = 12, and so on.
@export var connects_to: PackedStringArray = []
## Path to the diffuse/albedo texture override (empty = use model's default).
@export var texture_path: String = ""
## Path to the sidebar cameo (build icon) image (e.g., "res://games/ts/assets/ui/cameos/e1.png").
# ponytail: schema-first, no consumer yet
@export var cameo_path: String = ""

## Dimensions
@export_group("Dimensions")
## Footprint in cells (width × depth) — must match EntityData.foundation.
@export var foundation: Vector2i = Vector2i(1, 1)
## Visual height in world units — affects bounding box and selection overlay.
@export var height: float = 1.0

## Sockets / hardpoints
@export_group("Sockets")
## Named attachment points on this art (turret hardpoints). Behavior data
## references them by id through EntityData weapon mount groups.
@export var sockets: Array[SocketData] = []
## Length of the gun barrel in voxels — affects muzzle flash position.
# ponytail: schema-first, no consumer yet
@export var barrel_length: float = 0.0

## Fire offsets — muzzle positions in voxels (Front-Length-Height) relative to entity origin.
## Front = forward distance, Length = lateral offset, Height = vertical offset.
@export_group("Fire Offsets")
# ponytail: schema-first, no consumer yet
@export var primary_fire_offset: Vector3 = Vector3.ZERO
# ponytail: schema-first, no consumer yet
@export var secondary_fire_offset: Vector3 = Vector3.ZERO
## Barrel length for primary weapon (overrides global barrel_length for this weapon).
# ponytail: schema-first, no consumer yet
@export var primary_barrel_length: float = 0.0
## Barrel length for secondary weapon.
# ponytail: schema-first, no consumer yet
@export var secondary_barrel_length: float = 0.0

## Animations
@export_group("Animations")
## Timed/animated clips attached to this entity: looping ACTIVE entries plus
## one-shot lifecycle roles (door, production, buildup, ...). Units use the body
## roles (idle, move, fire, die) for animations inside their own model.
@export var animations: Array[AnimClipData] = []
## Infantry sequence name (e.g., "E1Sequence") — references [SequenceName] in art.ini
## which defines frame ranges for Ready, Walk, FireUp, Die, etc.
# ponytail: schema-first, no consumer yet
@export var sequence: String = ""
## Whether infantry has crawl (prone) animation frames.
# ponytail: schema-first, no consumer yet
@export var crawls: bool = false
## Number of frames in the fire-up animation (transition from idle to firing pose).
# ponytail: schema-first, no consumer yet
@export var fire_up: int = 0

## Infantry/vehicle walk/firing frames
@export_group("Walk/Fire Frames")
## Number of walk animation frames (used for voxel frame interpolation).
# ponytail: schema-first, no consumer yet
@export var walk_frames: int = 0
## Number of firing animation frames.
# ponytail: schema-first, no consumer yet
@export var firing_frames: int = 0
## Whether the loading/boarding animation is visible to other players.
# ponytail: schema-first, no consumer yet
@export var visible_load: bool = false

## Additional active animation tracks (beyond the first).
@export_group("Additional Animations")
# ponytail: schema-first, no consumer yet
@export var active_anim_two: String = ""
# ponytail: schema-first, no consumer yet
@export var active_anim_three: String = ""
# ponytail: schema-first, no consumer yet
@export var active_anim_four: String = ""

## Building upgrades on this host. The visual is the upgrade's own art.
@export_group("Power-Up Animations")
# ponytail: schema-first, no consumer yet
@export var power_up1_anim: String = ""
# ponytail: schema-first, no consumer yet
@export var power_up2_anim: String = ""
# ponytail: schema-first, no consumer yet
@export var power_up3_anim: String = ""
## Where the origin of the first, second and third installed upgrade goes, in world
## units from this entity's origin (TS `PowerUp1LocXX`/`YY`/`ZZ`).
@export var power_up1_loc: Vector3 = Vector3.ZERO
@export var power_up2_loc: Vector3 = Vector3.ZERO
@export var power_up3_loc: Vector3 = Vector3.ZERO
## Power-up Y-sort flags.
# ponytail: schema-first, no consumer yet
@export var power_up1_sort: bool = false
# ponytail: schema-first, no consumer yet
@export var power_up2_sort: bool = false
# ponytail: schema-first, no consumer yet
@export var power_up3_sort: bool = false

## SAM site
@export_group("SAM Site")
## Midpoint offset for projectile launch tracking.
# ponytail: schema-first, no consumer yet
@export var mid_point: Vector3 = Vector3.ZERO

## Gate
@export_group("Gate")
## Number of gate open/close stages.
# ponytail: schema-first, no consumer yet
@export var gate_stages: int = 0

## Factories
@export_group("Factory Exit")
## The edge of the hall's ceiling above the door: x = distance from the origin in the
## direction the units leave, y = height. What a new unit has above the ceiling or in
## front of a closed door is not drawn (see ExitClip). (0, 0) = measured on the closed
## model of the DOOR clip or, without one, on the solid cells and the entity's height.
@export var exit_edge: Vector2 = Vector2.ZERO

## Building damage visuals
@export_group("Building Damage Visuals")
## Whether silo shows damage stages (visual change at low health).
# ponytail: schema-first, no consumer yet
@export var silo_damage: bool = false
## Whether the turret has no recoil animation when firing.
# ponytail: schema-first, no consumer yet
@export var recoilless: bool = false
## Number of damage visual levels (0 = no damage stages).
# ponytail: schema-first, no consumer yet
@export var damage_levels: int = 0

## Overlay
@export_group("Overlay")
## Path to the overlay texture (e.g., rubble, sandbags).
# ponytail: schema-first, no consumer yet
@export var overlay_texture_path: String = ""

## Rendering
@export_group("Rendering")
## Minimap dot color. Only meaningful for entities that are NOT remappable:
## remappable entities always take the owner player's side color, so authoring
## this for them is redundant. TRANSPARENT (default) = not drawn on the minimap.
@export var color: Color = Color.TRANSPARENT
## Whether UV coordinates are normalized (0–1 range instead of pixel coords).
# ponytail: schema-first, no consumer yet
@export var normalized: bool = false
## Whether to use the turret's own shadow instead of the body shadow.
# ponytail: schema-first, no consumer yet
@export var use_turret_shadow: bool = false
## Which shadow sprite index to use (for multi-shadow models).
# ponytail: schema-first, no consumer yet
@export var shadow_index: int = 0

## Theater
@export_group("Theater")
## Whether this entity uses theater-specific art (e.g., snow/sand terrain variants).
# ponytail: schema-first, no consumer yet
@export var new_theater: bool = false
## Whether the model renders as a flat billboard (always faces camera).
# ponytail: schema-first, no consumer yet
@export var flat: bool = false
## Whether the entity has an extra damage stage (visual change at low health).
# ponytail: schema-first, no consumer yet
@export var extra_damage_stage: bool = false
## Whether the entity uses a theater-specific palette for coloring.
# ponytail: schema-first, no consumer yet
@export var terrain_palette: bool = false

## Placeholder — colored box shown when no model is loaded.
@export_group("Placeholder")
## Size in world units (Vector3.ZERO = no placeholder rendered).
@export var placeholder_size: Vector3 = Vector3.ZERO
## 2D outline size for the selection overlay (Vector2.ZERO = use default).
@export var outline_2d_size: Vector2 = Vector2.ZERO
## Number of cargo/passenger pips to display on the selection overlay (0 = use default).
@export var pip_count: int = 0
## Whether this entity demands loading (affects LOD and streaming priority).
# ponytail: schema-first, no consumer yet
@export var demand_load: bool = false


func validate() -> PackedStringArray:
    var errors: PackedStringArray = []
    if id.is_empty():
        errors.append("ArtData: id is empty")
    for anim in animations:
        if anim == null:
            continue
        if anim.is_body_clip():
            if not anim.model_path.is_empty():
                errors.append("%s: body clip must not set model_path" % id)
            if anim.speed_scale <= 0.0:
                errors.append("%s: body clip needs a positive speed_scale" % id)
        elif anim.model_path.is_empty():
            errors.append("%s: animation entry has empty model_path" % id)
    var seen_sockets: Dictionary = {}
    for socket in sockets:
        if socket == null or socket.id.is_empty():
            errors.append("%s: socket has empty id" % id)
            continue
        if seen_sockets.has(socket.id):
            errors.append("%s: duplicate socket id %s" % [id, socket.id])
        seen_sockets[socket.id] = true
    return errors


## Returns the first clip with a model for `role`, or null.
func first_clip(role: AnimClipData.Role) -> AnimClipData:
    for anim in animations:
        if anim and anim.role == role and not anim.model_path.is_empty():
            return anim
    return null


## The idle, move, fire and die clips inside the unit's own model.
func body_clips() -> Array[AnimClipData]:
    return animations.filter(
        func(clip: AnimClipData) -> bool: return clip != null and clip.is_body_clip()
    )


## Position of the upgrade in `slot`. As in TS, a fourth and later one is at the origin.
func upgrade_position(slot: int) -> Vector3:
    var positions: Array[Vector3] = [power_up1_loc, power_up2_loc, power_up3_loc]
    return positions[slot] if slot < positions.size() else Vector3.ZERO


## Returns the socket with the given id, or null.
func get_socket(socket_id: String) -> SocketData:
    for socket in sockets:
        if socket and socket.id == socket_id:
            return socket
    return null


## Resolves an art path for the active theater. With `new_theater` set and a
## non-empty theater id, tries the theater-suffixed file
## (`<name>_<theater>.<ext>`, e.g. `gdi_conyard01_snow.glb`) and falls back to
## the authored generic path when it does not exist. The suffix is the full
## theater id, not the TS single-letter form.
func resolve_art_path(path: String, theater_id: String) -> String:
    if not new_theater or theater_id.is_empty() or path.is_empty():
        return path
    var candidate := "%s_%s.%s" % [path.get_basename(), theater_id, path.get_extension()]
    if ResourceLoader.exists(candidate):
        return candidate
    return path


## Minimap color resolution (issue #178):
## - no ArtData → null: nothing to draw.
## - is_remappable and a known owner color → the owner player's side color wins;
##   remappable entities need no authored color (it would be redundant).
## - is_remappable but unknown owner (null) → authored color fallback, if any.
## - otherwise → authored color (alpha 0, e.g. the TRANSPARENT default, → null).
static func minimap_color(art_data: ArtData, owner_color: Variant = null) -> Variant:
    if art_data == null:
        return null
    if art_data.is_remappable and owner_color != null:
        return owner_color
    if art_data.color.a <= 0.0:
        return null
    return art_data.color
