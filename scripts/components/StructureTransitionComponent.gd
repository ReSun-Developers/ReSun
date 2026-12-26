class_name StructureTransitionComponent extends Node

## The time a structure needs to unfold after a deploy, or to fold up before a
## sale or undeploy. Attached only to structures whose art has a DEPLOY clip;
## without this component those actions complete at once.
##
## The length is a number of logic ticks from `GlobalRules.buildup_time`, never
## the length of the clip, so it depends on neither the frame rate nor on which
## models have finished loading. ArtComponent fits the clip to it.

signal phase_changed
## The structure is complete: tech, power, radar and production start now.
signal opened
## The structure is folded up: the sale or undeploy commits now.
signal closed

enum Phase { IDLE, OPENING, CLOSING }

const COMPONENT_NAME: String = "StructureTransitionComponent"

var phase: Phase = Phase.IDLE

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


## Whole logic ticks for the active game's build-up time (authored in minutes).
static func duration_ticks() -> int:
    var rules := GlobalRules.get_current()
    var minutes: float = rules.buildup_time if rules else 0.06
    return maxi(roundi(minutes * 60.0 * MatchClock.TICKS_PER_SECOND), 1)


## Must run before the entity enters the tree, so that no system counts it as
## complete. `EntityFactory.spawn` does this for the `opening` placement key.
func begin_opening() -> void:
    _begin(Phase.OPENING)


## Returns false when a transition already runs. The phase stays CLOSING after
## `closed`, because the structure is on its way out of the world.
func begin_closing() -> bool:
    if phase != Phase.IDLE:
        return false
    _begin(Phase.CLOSING)
    return true


func duration_seconds() -> float:
    return _duration * MatchClock.SECONDS_PER_TICK


## Share of the transition that has passed, 0 to 1.
func progress() -> float:
    return float(_elapsed) / float(_duration)


func _begin(new_phase: Phase) -> void:
    phase = new_phase
    _duration = duration_ticks()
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
