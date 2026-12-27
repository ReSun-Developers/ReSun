class_name StorageLevelComponent extends Node

## Shows how full the owner's storage is, as the pose of the structure's FILL clip. The
## stored resources belong to the player, so all silos of one player show the same.
##
## Works only while the level changes: every cause of a change wakes it up.

## Time from empty to full. A change is shown at this speed, not as a jump.
const FILL_SECONDS: float = 1.0

## Resource category on display. Empty = the primary one of the game.
var _category: String = ""
## The share on display, or -1 before the first frame, which shows it without moving.
var _level: float = -1.0
var _stats: StatsComponent = null


func _ready() -> void:
    _stats = get_parent().get_node_or_null("StatsComponent") as StatsComponent
    if _stats:
        _stats.player_id_changed.connect(_wake_up)
    EconomyManager.credits_changed.connect(_on_credits_changed)
    # Silos and refineries that come or go change the capacity.
    PrerequisiteSystem.prerequisites_changed.connect(_on_buildings_changed)


func configure(data: EntityData) -> void:
    for category: String in data.storage_capacity:
        _category = category
        return


func _process(delta: float) -> void:
    var target := EconomyManager.get_storage_ratio(_stats.player_id if _stats else -1, _category)
    _level = target if _level < 0.0 else move_toward(_level, target, delta / FILL_SECONDS)
    var art := get_parent().get_node_or_null("ArtComponent") as ArtComponent
    if art:
        art.pose_clip(AnimClipData.Role.FILL, _level)
    set_process(_level != target)


func _wake_up() -> void:
    set_process(true)


func _on_credits_changed(player_id: int, _balance: int, _reason: String, _changed: String) -> void:
    _on_buildings_changed(player_id)


func _on_buildings_changed(player_id: int) -> void:
    if _stats and player_id == _stats.player_id:
        _wake_up()
