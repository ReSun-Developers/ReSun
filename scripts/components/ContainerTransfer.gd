class_name ContainerTransfer extends RefCounted

## Shows a refinery taking the container off the harvester that it unloads, and putting
## it back: the pose of the refinery's PRE_PRODUCTION clip, and the harvester without
## its container (`EntityData.unloading_class`). Both change together or not at all, so
## there is always exactly one container.
##
## Only a picture: the unloading starts at once and never waits for it. The way back
## begins early enough to end with the last bale.

## The clip starts without a container, which appears within its first frame of 30 a
## second. The harvester has none by then, so the pose never goes below this many seconds.
const LIFTED_SECONDS: float = 0.04

## A component of the refinery.
var _dock: Node = null
var _harvester: ArtComponent = null
var _is_active: bool = false
var _clip_seconds: float = 0.0
var _elapsed: float = 0.0


func _init(dock: Node) -> void:
    _dock = dock


## Call while `harvester` unloads and still needs `seconds_left` for the rest, which fills
## `cargo_share` of its hold. Starts as soon as both models can show it, which may be later
## than the unloading.
func advance(harvester: Node3D, delta: float, seconds_left: float, cargo_share: float) -> void:
    if not _is_active and not _begin(harvester):
        return
    _elapsed += delta
    var seconds := maxf(minf(_elapsed, seconds_left), LIFTED_SECONDS)
    var share := minf(seconds / _clip_seconds, 1.0)
    _art().pose_clip(AnimClipData.Role.PRE_PRODUCTION, share, cargo_share)


## The harvester is gone or free to go, at whatever point the clip is.
func end() -> void:
    if not _is_active:
        return
    _is_active = false
    if is_instance_valid(_harvester):
        _harvester.show_unloading_body(false)
    _harvester = null
    _art().pose_clip(AnimClipData.Role.PRE_PRODUCTION, 0.0)


func _begin(harvester: Node3D) -> bool:
    var art := _art()
    _clip_seconds = art.shown_clip_seconds(AnimClipData.Role.PRE_PRODUCTION) if art else 0.0
    if _clip_seconds <= 0.0:
        return false
    _harvester = harvester.get_node_or_null("ArtComponent") as ArtComponent
    if _harvester == null:
        return false
    _is_active = _harvester.show_unloading_body(true)
    if not _is_active:
        _harvester.show_unloading_body(false)
    _elapsed = 0.0
    return _is_active


func _art() -> ArtComponent:
    return _dock.get_parent().get_node_or_null("ArtComponent") as ArtComponent
