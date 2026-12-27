class_name GateComponent extends Node

## A gate in a wall line. A unit of its owner or an ally that wants to pass calls
## `open()` and waits until the barrier is fully open. The gate closes again when
## nothing has stood in it for a while. For everybody else it is a wall while it is
## not open.
##
## Its cells stay registered as building cells, so nothing is built or spawned there.

signal state_changed

enum State { CLOSED, OPENING, OPEN, CLOSING }

var state: State = State.CLOSED

var _travel_ticks: int = 1
var _close_delay_ticks: int = 0
## Ticks the barrier is away from its closed position.
var _travelled: int = 0
var _closes_in: int = 0
var _cells: Array[Vector2i] = []
## The same cells as a blocked set for the pathfinder.
var _cell_set: Dictionary = {}


func configure(data: EntityData) -> void:
    _travel_ticks = maxi(data.gate_travel_ticks, 1)
    _close_delay_ticks = data.gate_close_delay_ticks


func _ready() -> void:
    if Engine.is_editor_hint():
        return
    var entity := get_parent() as Node3D
    if entity == null or entity.has_meta(EntityFactory.DETACHED_META):
        return
    var foundation := entity.get_node_or_null("FoundationComponent") as FoundationComponent
    if foundation == null or not foundation.blocks_cells or not SpatialHash.instance:
        return
    _cells = foundation.get_occupied_cells(
        CellUtil.world_to_cell_origin(entity.global_position, foundation.foundation)
    )
    for cell in _cells:
        _cell_set[CellUtil.cell_key(cell)] = true
    SpatialHash.instance.register_gate_cells(_cells, self)


func _exit_tree() -> void:
    _stop_clock()
    if SpatialHash.instance:
        SpatialHash.instance.unregister_gate_cells(_cells)


func is_open() -> bool:
    return state == State.OPEN


func is_travelling() -> bool:
    return state == State.OPENING or state == State.CLOSING


## Whether units of the player can plan a way through: it is open, or opens for them.
func lets_through(player_id: int) -> bool:
    if is_open():
        return true
    var stats := get_parent().get_node_or_null("StatsComponent") as StatsComponent
    var owner_id := stats.player_id if stats else -1
    if owner_id == player_id:
        return true
    return owner_id >= 0 and player_id >= 0 and not PlayerManager.is_enemy(owner_id, player_id)


## Whether a straight leg between two cells leads through the gate, by the rule the
## path was planned with. A leg that only touches a corner does not.
func is_on_line(from: Vector2i, to: Vector2i) -> bool:
    return not Pathfinder.has_line_of_sight(from, to, _cell_set)


## Asks the gate to open. A closing one turns back from where it is.
func open() -> void:
    if state == State.OPEN or state == State.OPENING:
        return
    _closes_in = _close_delay_ticks
    if not MatchClock.tick.is_connected(_on_tick):
        MatchClock.tick.connect(_on_tick)
    _set_state(State.OPENING)


## How far the barrier is open, 0 to 1.
func progress() -> float:
    return float(_travelled) / float(_travel_ticks)


## Time the barrier takes from one end to the other.
func travel_seconds() -> float:
    return _travel_ticks * MatchClock.SECONDS_PER_TICK


func _on_tick(_frame: int) -> void:
    match state:
        State.OPENING:
            _closes_in -= 1
            _travelled += 1
            if _travelled >= _travel_ticks:
                _set_state(State.OPEN)
        State.OPEN:
            if _is_occupied():
                _closes_in = _close_delay_ticks
                return
            _closes_in -= 1
            if _closes_in <= 0:
                _set_state(State.CLOSING)
        State.CLOSING:
            # The spatial hash is one step behind, so a unit can enter as it closes.
            if _is_occupied():
                open()
                return
            _travelled -= 1
            if _travelled <= 0:
                _stop_clock()
                _set_state(State.CLOSED)


func _is_occupied() -> bool:
    for cell in _cells:
        for entry in SpatialHash.instance.get_entries(cell, 0):
            var mover: Variant = entry["mc"]
            if is_instance_valid(mover) and not (mover as MovementController).is_flying_mover():
                return true
    return false


func _set_state(new_state: State) -> void:
    state = new_state
    state_changed.emit()


func _stop_clock() -> void:
    if MatchClock.tick.is_connected(_on_tick):
        MatchClock.tick.disconnect(_on_tick)
