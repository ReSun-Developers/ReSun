class_name StructureTransitionComponent extends Node

## The time a structure needs to unfold after a deploy, or to fold up before a
## sale or undeploy. Both last as long as the BUILDUP clip of its art. Without a
## usable clip a deploy takes `GlobalRules.clipless_deploy_time`, and a sale or
## undeploy completes at once. A sale prefers the SELL clip and its length.
##
## Attached to structures whose art lists a BUILDUP or SELL clip, and to any other
## structure only when it is deployed. The length is measured from the resource
## and counted in logic ticks, so it depends on neither the frame rate nor on
## which models have finished loading.

signal phase_changed
## The structure is complete: tech, power, radar and production start now.
signal opened
## The structure is folded up: the sale or undeploy commits now.
signal closed

enum Phase { IDLE, OPENING, CLOSING }

const COMPONENT_NAME: String = "StructureTransitionComponent"

var phase: Phase = Phase.IDLE
## The clip that stands in for the structure while `shows_clip()`: SELL or BUILDUP.
var clip_role: AnimClipData.Role = AnimClipData.Role.BUILDUP

var _art_data: ArtData = null
var _shows_clip: bool = false
var _duration: int = 1
var _elapsed: int = 0


func _exit_tree() -> void:
    _stop_clock()


static func of(entity: Node) -> StructureTransitionComponent:
    if not is_instance_valid(entity):
        return null
    return entity.get_node_or_null(COMPONENT_NAME) as StructureTransitionComponent


## True while `entity` unfolds or folds up.
static func is_active_on(entity: Node) -> bool:
    var transition := of(entity)
    return transition != null and transition.phase != Phase.IDLE


## The transition of `entity` while it unfolds, else null. Systems that count a
## structure only once it is complete wait for its `opened`.
static func opening_of(entity: Node) -> StructureTransitionComponent:
    var transition := of(entity)
    return transition if transition != null and transition.phase == Phase.OPENING else null


## Folds `entity` up, then calls `on_closed`: at once when it has no usable clip,
## else when the clip has played. That is the BUILDUP clip backward or, for a sale
## of a structure that has a usable one, the SELL clip forward. Returns false, and
## never calls `on_closed`, while another transition runs.
static func fold_up(entity: Node, on_closed: Callable, for_sale: bool = false) -> bool:
    if is_active_on(entity):
        return false
    var transition := of(entity)
    var role := AnimClipData.Role.BUILDUP
    var ticks := 0
    if transition and for_sale:
        role = AnimClipData.Role.SELL
        ticks = transition._clip_ticks(role)
    if transition and ticks == 0:
        role = AnimClipData.Role.BUILDUP
        ticks = transition._clip_ticks(role)
    if ticks == 0:
        on_closed.call()
        return true
    transition.clip_role = role
    transition._shows_clip = true
    transition.closed.connect(on_closed, CONNECT_ONE_SHOT)
    transition._begin(Phase.CLOSING, ticks)
    return true


func configure(data: EntityData) -> void:
    _art_data = data.art_data


## Must run before the entity enters the tree, so that no system counts it as
## complete. `EntityFactory.spawn` does this for the `opening` placement key.
func begin_opening() -> void:
    var ticks := _clip_ticks(AnimClipData.Role.BUILDUP)
    _shows_clip = ticks > 0
    _begin(
        Phase.OPENING,
        ticks if _shows_clip else _to_ticks(GlobalRules.get_current().clipless_deploy_time)
    )


## True while a clip stands in for the structure. A deploy without a
## clip shows the structure itself.
func shows_clip() -> bool:
    return phase != Phase.IDLE and _shows_clip


## Only the BUILDUP clip is reversed to fold up; a SELL clip shows the sale as it is.
func plays_backward() -> bool:
    return phase == Phase.CLOSING and clip_role == AnimClipData.Role.BUILDUP


## Share of the transition that has passed, 0 to 1.
func progress() -> float:
    return float(_elapsed) / float(_duration)


## Length of the clip of `role` in whole ticks, or 0 without a usable one.
func _clip_ticks(role: AnimClipData.Role) -> int:
    if _art_data == null:
        return 0
    var clip := _art_data.first_clip(role)
    var seconds := ArtComponent.clip_seconds(_art_data, clip) if clip else 0.0
    return _to_ticks(seconds) if seconds > 0.0 else 0


static func _to_ticks(seconds: float) -> int:
    return maxi(roundi(seconds * MatchClock.TICKS_PER_SECOND), 1)


func _begin(new_phase: Phase, ticks: int) -> void:
    phase = new_phase
    _duration = ticks
    _elapsed = 0
    MatchClock.tick.connect(_on_tick)
    phase_changed.emit()


func _on_tick(_frame: int) -> void:
    # Destroyed in this frame: the death path owns the cleanup.
    if not is_inside_tree() or get_parent().is_queued_for_deletion():
        return
    _elapsed += 1
    if _elapsed < _duration:
        return
    _stop_clock()
    if phase == Phase.CLOSING:
        closed.emit()
        return
    phase = Phase.IDLE
    phase_changed.emit()
    opened.emit()


func _stop_clock() -> void:
    if MatchClock.tick.is_connected(_on_tick):
        MatchClock.tick.disconnect(_on_tick)
