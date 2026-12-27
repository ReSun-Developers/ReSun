class_name DeadEnds

## Remembers for a short time which path searches found no way, so that the units of a
## group do not all repeat them. A search without a way is the most expensive kind: it
## goes on until its limit. When a building closes a gap, a whole group needs one in the
## same moment, and all of them come to the same result.

const LIFETIME_MSEC: int = 1000
const MAX_ENTRIES: int = 16
## Farthest a unit, and its goal, may be from those of the remembered search, in cells.
const MAX_OFFSET: int = 16

static var _entries: Array[Dictionary] = []
static var _stamp: Vector3i = Vector3i.ZERO


## The cell where a search for the same way ended, as {"cell", "level"}, or an empty
## dictionary. It is the same way when the unit can walk straight to the start of the
## remembered search, and from its goal straight to the other one.
static func find(
    mover: Locomotor,
    start: Vector2i,
    start_level: int,
    goal: Vector2i,
    goal_level: int,
    blocked: Dictionary,
) -> Dictionary:
    _drop_outdated()
    for entry in _entries:
        if (
            entry["mover"] == mover
            and _is_connected(
                mover, start, start_level, entry["start"], entry["start_level"], blocked
            )
            and _is_connected(mover, goal, goal_level, entry["goal"], entry["goal_level"], blocked)
        ):
            return entry["end"]
    return {}


static func add(
    mover: Locomotor,
    start: Vector2i,
    start_level: int,
    goal: Vector2i,
    goal_level: int,
    end: Vector2i,
    end_level: int,
) -> void:
    _drop_outdated()
    if _entries.size() >= MAX_ENTRIES:
        _entries.pop_front()
    (
        _entries
        . append(
            {
                "mover": mover,
                "start": start,
                "start_level": start_level,
                "goal": goal,
                "goal_level": goal_level,
                "end": {"cell": end, "level": end_level},
                "time": Time.get_ticks_msec(),
            }
        )
    )


static func clear() -> void:
    _entries.clear()


## A changed map can have a new way.
static func _drop_outdated() -> void:
    var stamp := Vector3i(
        SpatialHash.instance.building_generation,
        TerrainSystem.height_snapshot_generation,
        Pathfinder._world_generation
    )
    if stamp != _stamp:
        _stamp = stamp
        _entries.clear()
    while not _entries.is_empty():
        if Time.get_ticks_msec() - int(_entries[0]["time"]) < LIFETIME_MSEC:
            return
        _entries.pop_front()


static func _is_connected(
    mover: Locomotor,
    from: Vector2i,
    from_level: int,
    to: Vector2i,
    to_level: int,
    blocked: Dictionary,
) -> bool:
    if maxi(absi(from.x - to.x), absi(from.y - to.y)) > MAX_OFFSET:
        return false
    # The unit of the other search may stand there. That does not cut the cell off.
    var to_key := CellUtil.cell_level_key(to, to_level)
    var was_blocked := blocked.erase(to_key)
    var cell := from
    var level := from_level
    var previous := from
    while cell != to:
        var step: Dictionary = Pathfinder.try_greedy_step_detailed(
            cell, to, blocked, mover, previous, null, null, level, to_level
        )
        if step["cell"] == Pathfinder.GREEDY_STALL:
            break
        previous = cell
        cell = step["cell"]
        level = step["level"]
    if was_blocked:
        blocked[to_key] = true
    return cell == to and level == to_level
