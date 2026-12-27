class_name DeadEnds

## Remembers for a short time which path searches found no way, so that the units of a
## group do not all repeat them. A search without a way is the most expensive kind: it
## goes on until its limit. When a building closes a gap, a whole group needs one in the
## same moment, and all of them come to the same result.

## In logic frames, so that a result does not outlive its second when the game runs faster.
const LIFETIME: int = MatchClock.TICKS_PER_SECOND
const MAX_ENTRIES: int = 16
## Farthest a unit, and its goal, may be from those of the remembered search, in cells. A
## search also ends at its limit. A unit that starts nearer to a way out can find it, so its
## start has to be close.
const MAX_START_OFFSET: int = 6
const MAX_GOAL_OFFSET: int = 16

static var _entries: Array[Dictionary] = []
## What `is_same_side` found: by goal, then by cell. Every unit of a group asks the same.
static var _sides: Dictionary = {}
static var _sides_frame: int = 0
static var _stamp: Vector3i = Vector3i.ZERO


## The cell where a search for the same way ended, as {"cell", "level"}, or an empty
## dictionary. It is the same way when the unit can walk straight to the start of the
## remembered search, and from its goal straight to the other one. A cell that was closed
## for that search and is open for this unit can be a way out, so then it does not count:
## units may have left, and gates and infantry do not stop everybody. `goal_offset` 0 only
## takes a search for this very goal.
static func find(
    mover: Locomotor,
    start: Vector2i,
    start_level: int,
    goal: Vector2i,
    goal_level: int,
    blocked: Dictionary,
    goal_offset: int = MAX_GOAL_OFFSET,
) -> Dictionary:
    _drop_outdated()
    for entry in _entries:
        if (
            entry["mover"] == mover
            and _is_near(start, entry["start"], MAX_START_OFFSET)
            and _is_near(goal, entry["goal"], goal_offset)
            and has_straight_way(
                mover, start, start_level, entry["start"], entry["start_level"], blocked
            )
            and has_straight_way(
                mover, goal, goal_level, entry["goal"], entry["goal_level"], blocked
            )
            and blocked.has_all(entry["blocked"])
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
    blocked: Dictionary,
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
                "blocked": blocked.keys(),
                "frame": MatchClock.frame,
            }
        )
    )


static func clear() -> void:
    _entries.clear()
    _sides.clear()


## A changed map can have a new way.
static func _drop_outdated() -> void:
    var stamp := Vector3i(
        SpatialHash.instance.building_generation,
        TerrainSystem.height_snapshot_generation,
        Pathfinder._world_generation
    )
    if stamp != _stamp:
        _stamp = stamp
        clear()
    if absi(MatchClock.frame - _sides_frame) >= LIFETIME:
        _sides.clear()
        _sides_frame = MatchClock.frame
    while not _entries.is_empty():
        # A new match starts the clock again at 0.
        if absi(MatchClock.frame - int(_entries[0]["frame"])) < LIFETIME:
            return
        _entries.pop_front()


static func _is_near(a: Vector2i, b: Vector2i, offset: int) -> bool:
    return maxi(absi(a.x - b.x), absi(a.y - b.y)) <= offset


## True when no building, cliff or water lies straight between a goal and another cell.
static func is_same_side(
    mover: Locomotor, goal: Vector2i, goal_level: int, cell: Vector2i, level: int
) -> bool:
    _drop_outdated()
    var goal_key := [mover, goal, goal_level]
    if not _sides.has(goal_key):
        if _sides.size() >= MAX_ENTRIES:
            _sides.clear()
        _sides[goal_key] = {}
    var known: Dictionary = _sides[goal_key]
    var key := CellUtil.cell_level_key(cell, level)
    if not known.has(key):
        # Buildings stand on the ground, below a deck.
        var buildings: Dictionary = (
            SpatialHash.instance.get_building_cells() if goal_level <= 0 else {}
        )
        known[key] = has_straight_way(mover, goal, goal_level, cell, level, buildings)
    return known[key]


## True when the unit can walk straight from one cell to the other.
static func has_straight_way(
    mover: Locomotor,
    from: Vector2i,
    from_level: int,
    to: Vector2i,
    to_level: int,
    blocked: Dictionary,
) -> bool:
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
