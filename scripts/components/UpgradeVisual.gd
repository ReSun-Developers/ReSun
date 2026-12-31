class_name UpgradeVisual extends Node3D

## One installed upgrade as it is drawn on its host. ArtComponent puts it under the
## host's body, so it shares that body's visibility, owner colour, power state and
## fog ghost. The upgrade's sockets are drawn like the host's own turrets.

const _LIBRARY: StringName = &"upgrade"

var _intact: Node3D
var _damaged: Node3D
var _intact_player: AnimationPlayer
var _damaged_player: AnimationPlayer
var _online: bool = true


## Draws the model of `art`, or its placeholder box when there is none.
static func create(art: ArtData) -> UpgradeVisual:
    var visual := UpgradeVisual.new()
    visual.name = "Upgrade"
    if art == null:
        return visual
    visual._intact = visual._add_model(art, art.model_path)
    if visual._intact == null:
        visual._add_box(art.placeholder_size)
        return visual
    visual._intact_player = _idle_player(art, visual._intact)
    visual._damaged = visual._add_model(art, art.damaged_model_path)
    if visual._damaged:
        visual._damaged.hide()
        visual._damaged_player = _idle_player(art, visual._damaged)
    return visual


## A fog ghost keeps the last seen pose even while the host changes out of sight.
func _enter_tree() -> void:
    var ancestor := get_parent()
    while ancestor and not ancestor is GhostDepot:
        ancestor = ancestor.get_parent()
    _sync_idle(_online and ancestor == null)


func set_host_state(damaged: bool, online: bool) -> void:
    _online = online
    if _damaged:
        _intact.visible = not damaged
        _damaged.visible = damaged
    _sync_idle(online)


func _sync_idle(running: bool) -> void:
    _set_playing(_intact_player, running and _intact != null and _intact.visible)
    _set_playing(_damaged_player, running and _damaged != null and _damaged.visible)


static func _set_playing(player: AnimationPlayer, running: bool) -> void:
    if player == null or running == player.is_playing():
        return
    if running:
        player.play()
    else:
        player.pause()


func _add_model(art: ArtData, path: String) -> Node3D:
    if path.is_empty():
        return null
    path = art.resolve_art_path(path, TerrainCatalog.get_active_theater_id())
    var scene := ArtComponent._load_clip_scene(path)
    if not scene:
        push_warning("UpgradeVisual: model not found: %s" % path)
        return null
    var model := scene.instantiate() as Node3D
    add_child(model)
    return model


## Loops the IDLE clip inside the model, if the art lists one. The model's own
## animation is shared by every instance, so the loop goes on a copy.
static func _idle_player(art: ArtData, model: Node) -> AnimationPlayer:
    for clip in art.body_clips():
        if clip.role != AnimClipData.Role.IDLE:
            continue
        var players := model.find_children("*", "AnimationPlayer", true, false)
        var player := players[0] as AnimationPlayer if not players.is_empty() else null
        var clip_name := clip.body_animation_name()
        if player == null or not player.has_animation(clip_name):
            push_warning("UpgradeVisual: %s has no animation '%s'" % [art.id, clip_name])
            return null
        var animation := player.get_animation(clip_name).duplicate() as Animation
        animation.loop_mode = Animation.LOOP_LINEAR
        var library := AnimationLibrary.new()
        library.add_animation(&"idle", animation)
        player.add_animation_library(_LIBRARY, library)
        player.speed_scale = clip.speed_scale
        player.assigned_animation = "%s/idle" % _LIBRARY
        return player
    return null


func _add_box(size: Vector3) -> void:
    if size == Vector3.ZERO:
        return
    var mesh := BoxMesh.new()
    mesh.size = size
    mesh.material = TeamColor.placeholder_material()
    var box := MeshInstance3D.new()
    box.mesh = mesh
    box.position.y = size.y * 0.5
    add_child(box)
