class_name UpgradeVisual extends Node3D

## One installed upgrade as it is drawn on its host. ArtComponent puts it under the
## host's body, so it shares that body's visibility, owner colour, power state and
## fog ghost. The upgrade's sockets are drawn like the host's own turrets.

const _LIBRARY: StringName = &"upgrade"

var _player: AnimationPlayer = null


## Draws the model of `art`, or its placeholder box when there is none.
static func create(art: ArtData) -> UpgradeVisual:
    var visual := UpgradeVisual.new()
    visual.name = "Upgrade"
    if art == null:
        return visual
    var path := art.resolve_art_path(art.model_path, TerrainCatalog.get_active_theater_id())
    var scene := ArtComponent._load_clip_scene(path) if not path.is_empty() else null
    if scene:
        var model := scene.instantiate()
        visual.add_child(model)
        visual._play_idle(art, model)
        return visual
    if not path.is_empty():
        push_warning("UpgradeVisual: model not found: %s" % path)
    visual._add_box(art.placeholder_size)
    return visual


## A fog ghost shows the last seen moment, so its animation stands still.
func _enter_tree() -> void:
    if _player == null:
        return
    var ancestor := get_parent()
    while ancestor and not ancestor is GhostDepot:
        ancestor = ancestor.get_parent()
    if ancestor:
        _player.pause()
    else:
        _player.play()


## Loops the IDLE clip inside the model, if the art lists one. The model's own
## animation is shared by every instance, so the loop goes on a copy.
func _play_idle(art: ArtData, model: Node) -> void:
    for clip in art.body_clips():
        if clip.role != AnimClipData.Role.IDLE:
            continue
        var players := model.find_children("*", "AnimationPlayer", true, false)
        var player := players[0] as AnimationPlayer if not players.is_empty() else null
        var clip_name := clip.body_animation_name()
        if player == null or not player.has_animation(clip_name):
            push_warning("UpgradeVisual: %s has no animation '%s'" % [art.id, clip_name])
            return
        var animation := player.get_animation(clip_name).duplicate() as Animation
        animation.loop_mode = Animation.LOOP_LINEAR
        var library := AnimationLibrary.new()
        library.add_animation(&"idle", animation)
        player.add_animation_library(_LIBRARY, library)
        player.speed_scale = clip.speed_scale
        player.assigned_animation = "%s/idle" % _LIBRARY
        _player = player
        return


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
