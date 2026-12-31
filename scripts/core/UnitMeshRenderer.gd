extends Node

## Renders data-driven unit entities through per-region MultiMesh buckets.
## Mirrors TerrainRenderer: bake-merged per-model meshes (ModelBaker), one
## instance per unit, swap-remove slot lifecycle, visible_instance_count, and a
## custom_aabb per region so frustum culling still works. Instance transforms
## are synced every physics frame from the entity's world transform.
##
## Units with body clips are animated by the vertex shader. This node only writes
## an instance's custom data on clip changes and height-driven poses. See UnitClipSet.

const REGION_SIZE: float = 32.0
const MAX_INSTANCES_PER_REGION: int = 512
const HIDDEN_POSITION := Vector3(-9999.0, -9999.0, -9999.0)

## Collapse the parked geometry as well, so it cannot cast a shadow.
const _PARKED: Transform3D = Transform3D(
    Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO), HIDDEN_POSITION
)

## A unit with a DIE clip leaves its instance behind: it plays the clip, then lies
## there for this many ticks. Purely visual; the entity itself is gone at once.
const CORPSE_LINGER_TICKS: int = 90
## Beyond this many corpses the oldest one disappears.
const MAX_CORPSES: int = 128

const _FOG_VISIBLE: int = 0
const _FOG_GHOST: int = 1
const _FOG_HIDDEN: int = 2

## entity_root(Node3D) -> entry
## entry: {model_path, mesh, model_root, region, slot, offset, ...}; `model_path`
## is the bake key. `custom` is the live custom data. While the unit is in fog its
## slot holds a frozen copy, and `custom_stale` marks that the two differ.
## `next_body` is what set_body() asked for in the meantime. Units with body clips also
## have {clips, clip, clip_end}. `parts` are the MovingParts of the body, null without any,
## `part_state` how far they have moved, `parts_from` the unit's place at that time. The
## state holds the load of every unit, whether its body has a part for it or not.
var _registry: Dictionary = {}
## region_key(Vector2i) -> {model_path -> bucket}
## bucket: {mmi, multimesh, active_count, custom, owners}. `custom` is the per-slot
## instance custom data as last written; the layout is in TeamColor.gdshaderinc. A bucket
## of a model with moving parts also has `part_states`, the instance colours in the same way.
## `owners` has one element per active slot: the registry entry, socket or tombstone
## whose `slot` it is, so that moving an instance finds its owner without a search.
var _buckets: Dictionary = {}
var _active_count: int = 0
## instance_id -> {model_path, region, slot, cell} — frozen MultiMesh ghosts of
## units destroyed in fog, released when their cell leaves fog. Corpses are kept
## here too; they have an `expires` tick instead and ignore fog.
var _tombstones: Dictionary = {}
## Logic ticks seen so far: the time base of all body clips. Unlike
## MatchClock.frame it never jumps back when a match starts.
var _ticks: int = 0
## Tick -> instance ids of units whose one-shot clip ends, or corpses that expire.
var _due: Dictionary[int, PackedInt64Array] = {}
var ghost_depot: GhostDepot = null


func _ready() -> void:
    # Sync after gameplay nodes move (higher priority runs later), so instance
    # transforms reflect the current physics step rather than the previous one.
    process_physics_priority = 100
    set_physics_process(false)
    # After MatchClock, and only once there is a unit that animates.
    process_priority = 100
    set_process(false)
    if Engine.is_editor_hint():
        return
    MatchClock.tick.connect(_on_tick)
    ghost_depot = GhostDepot.new()
    ghost_depot.name = "GhostDepot"
    add_child(ghost_depot)
    var bake_queue := UnitBakeQueue.new()
    bake_queue.name = "UnitBakeQueue"
    add_child(bake_queue)
    ShroudSystem.state_changed.connect(_reconcile)
    TerrainSystem.grid_initialized.connect(_on_grid_reinit)


func _process(_delta: float) -> void:
    RenderingServer.global_shader_parameter_set(
        &"unit_anim_ticks", _ticks + MatchClock.get_tick_fraction()
    )


## Registers a unit whose model_root (GLB instance) is a child of the entity's
## ArtComponent. The GLB node tree is hidden on success — gameplay never reads
## mesh-child transforms (hitboxes are Area3D, movement rotates the entity
## root). Returns false when ineligible, unknown model, or no free slot.
## Empty model_path registers a node-tree entity (placeholder art, no baked
## mesh): it gets slot -1 and the fog/ghost logic drives the GLB tree directly.
## `team_color` is the encoded owner colour (see TeamColor) for body and sockets.
## `clips` are the unit's body clips; without any the unit is static.
func register(
    entity_root: Node3D,
    model_path: String,
    model_root: Node3D,
    model_offset: Transform3D,
    is_remappable: bool,
    sockets: Array = [],
    team_color: float = TeamColor.NONE,
    clips: Array[AnimClipData] = [],
) -> bool:
    if Engine.is_editor_hint():
        return false
    if (
        not is_instance_valid(entity_root)
        or not is_instance_valid(model_root)
        or _registry.has(entity_root)
    ):
        return false
    if not _can_register(entity_root):
        return false
    var region := _region_key(entity_root.global_position)
    var custom := Color(team_color, 0.0, 0.0, 0.0)
    var mesh: ArrayMesh = null
    var clip_set: UnitClipSet = null
    # Units ordered at the same moment must not move in lockstep.
    var phase := float(hash(entity_root.get_instance_id()) % 100) / 100.0
    if not model_path.is_empty():
        # ModelBaker caches the bake internally.
        var bake := ModelBaker.bake_model(model_path, is_remappable, clips)
        if bake.is_empty():
            return false
        mesh = bake["mesh"]
        clip_set = bake["clip_set"]
        model_path = ModelBaker.bake_key(model_path, clips)
        if clip_set:
            custom = clip_set.start_settled(custom, AnimClipData.Role.IDLE, phase, _ticks)
    var digger: MovementController = null
    if entity_root.has_node("DigComponent"):
        digger = entity_root.get_node_or_null("MovementController") as MovementController
    var entry: Dictionary = {
        "digger": digger,
        "model_path": model_path,
        "mesh": mesh,
        "model_root": model_root,
        "region": region,
        "slot": -1,
        "offset": model_offset,
        "hidden": false,
        "fogged": false,
        "ghost_invalid": false,
        "custom": custom,
        "custom_stale": false,
        "cell": CellUtil.world_to_cell(entity_root.global_position),
        "phase": phase,
        "base_clip": AnimClipData.Role.IDLE,
        "stats": entity_root.get_node_or_null("StatsComponent") as StatsComponent,
        "turret": entity_root.get_node_or_null("TurretComponent") as TurretComponent,
        "parts": MovingParts.of(mesh) if mesh else null,
        "part_state": MovingParts.AT_REST,
        "parts_from": entity_root.global_transform,
    }
    if not model_path.is_empty():
        if not _alloc_slot(entry, model_path, region, mesh, custom):
            push_warning("UnitMeshRenderer: region %s full for %s" % [region, model_path])
            if not digger:
                return false
            # Keep driving the node tree so it too disappears underground.
            _tint_model_tree(entry)
    entry["sockets"] = _alloc_sockets(sockets, region, custom)
    _registry[entity_root] = entry
    if clip_set:
        entry.merge({"clips": clip_set, "clip": AnimClipData.Role.IDLE, "clip_end": 0})
        set_process(true)
    model_root.visible = entry["slot"] < 0
    _active_count += 1
    set_physics_process(true)
    return true


## Allocates one instance slot per socket in the entity's region, two for a socket whose
## barrel tilts: `tilting` is its SocketData for the instance that does. Each socket
## is a bucket keyed by a real turret model path or a synthetic placeholder key.
func _alloc_sockets(sockets: Array, region: Vector2i, custom: Color) -> Array:
    var entries: Array = []
    for socket in sockets:
        var key: String = socket.get("key", "")
        var mesh: ArrayMesh = socket.get("mesh")
        if key.is_empty() or mesh == null:
            continue
        var entry: Dictionary = {
            "id": socket.get("id", ""),
            "key": key,
            "region": region,
            "slot": -1,
            "pivot": socket.get("pivot", Transform3D.IDENTITY),
            "mesh": mesh,
            "tilting": socket.get("tilting"),
        }
        if not _alloc_slot(entry, key, region, mesh, custom):
            push_warning("UnitMeshRenderer: no slot for socket %s in region %s" % [key, region])
            continue
        entries.append(entry)
    return entries


## Draws a registered unit with another baked model from now on. A unit in fog keeps the
## one it was last seen with until it is visible again. False when the unit has no
## instance to draw it with, now or afterwards; its GLB tree is on display then.
func set_body(
    entity_root: Node3D,
    model_path: String,
    model_offset: Transform3D,
    is_remappable: bool,
    clips: Array[AnimClipData] = [],
) -> bool:
    var entry: Dictionary = _registry.get(entity_root, {})
    if entry.is_empty() or entry.get("clip", -1) == AnimClipData.Role.DIE:
        return false
    var bake := ModelBaker.bake_model(model_path, is_remappable, clips)
    if bake.is_empty():
        return false
    entry["next_body"] = {
        "key": ModelBaker.bake_key(model_path, clips),
        "mesh": bake["mesh"],
        "clip_set": bake["clip_set"],
        "offset": model_offset,
    }
    if not entry["fogged"]:
        _apply_next_body(entry)
    return entry["slot"] >= 0


func _apply_next_body(entry: Dictionary) -> void:
    var body: Dictionary = entry["next_body"]
    entry.erase("next_body")
    if body["key"] == entry["model_path"]:
        return
    var region: Vector2i = entry["region"]
    var old_key: String = entry["model_path"]
    var old_slot: int = entry["slot"]
    var custom := Color(entry["custom"].r, 0.0, 0.0, 0.0)
    var clip_set: UnitClipSet = body["clip_set"]
    for key: String in ["clips", "clip", "clip_end"]:
        entry.erase(key)
    if clip_set:
        var base_clip: AnimClipData.Role = entry["base_clip"]
        custom = clip_set.start_settled(custom, base_clip, entry["phase"], _ticks)
        entry.merge({"clips": clip_set, "clip": base_clip, "clip_end": 0})
        set_process(true)
    entry["custom"] = custom
    if old_slot >= 0:
        var pose := _get_multimesh(old_key, region).get_instance_transform(old_slot)
        if _alloc_slot(entry, body["key"], region, body["mesh"], custom):
            # Drawn this frame already, not only after the next physics step.
            _get_multimesh(body["key"], region).set_instance_transform(
                entry["slot"], pose * entry["offset"].affine_inverse() * body["offset"]
            )
        else:
            push_warning("UnitMeshRenderer: region %s full for %s" % [region, body["key"]])
            _show_model_tree(entry)
    entry["model_path"] = body["key"]
    entry["mesh"] = body["mesh"]
    entry["parts"] = MovingParts.of(body["mesh"])
    entry["offset"] = body["offset"]
    _release_slot(old_key, region, old_slot)


func unregister(entity_root: Node3D, force: bool = false) -> void:
    if not _registry.has(entity_root):
        return
    _give_up_slots(entity_root, _registry[entity_root], force)
    _registry.erase(entity_root)
    if _active_count <= 0:
        set_physics_process(false)


func _give_up_slots(entity_root: Node3D, entry: Dictionary, force: bool) -> void:
    var fogged: bool = entry["fogged"]
    var socket_entries: Array = entry.get("sockets", [])
    if not force and fogged and not _tombstone_still_fogged(entry):
        # The cell left fog while frozen: release the slot normally, no ghost.
        fogged = false
    if not force and _leaves_corpse(entry):
        _add_corpse(entity_root.get_instance_id(), entry)
        _release_sockets(socket_entries)
        return
    if not force and fogged:
        if entry["slot"] >= 0:
            # A unit destroyed in fog keeps its frozen instance as a tombstone. It
            # already has one if it boarded a transport in fog earlier.
            _release_tombstone(entity_root.get_instance_id())
            var ghost: Dictionary = {
                "model_path": entry["model_path"],
                "region": entry["region"],
                "slot": entry["slot"],
                "cell": entry["cell"],
                "sockets": socket_entries,
            }
            _add_tombstone(entity_root.get_instance_id(), ghost)
            return
        # Node-tree fallback: its frozen visual is already a depot ghost.
        if ghost_depot:
            ghost_depot.mark_dead(entity_root)
    _active_count -= 1
    _release_sockets(socket_entries)
    _release_slot(entry["model_path"], entry["region"], entry["slot"])


## Recolours a registered unit after an owner change. A unit in fog keeps its
## last-known colour until it is visible again.
func set_team_color(entity_root: Node3D, team_color: float) -> void:
    var entry: Dictionary = _registry.get(entity_root, {})
    if entry.is_empty():
        return
    entry["custom"].r = team_color
    if entry["fogged"]:
        entry["custom_stale"] = true
    else:
        _write_entry_custom(entry)


## Sets how full the load of a unit looks, from 0 to 1. A model without such a part
## shows nothing, but the next one of the unit may have one. A unit in fog keeps the load
## that it was last seen with.
func set_load(entity_root: Node3D, level: float) -> void:
    var entry: Dictionary = _registry.get(entity_root, {})
    if entry.is_empty() or entry["part_state"].b == level:
        return
    entry["part_state"].b = level
    if entry["fogged"]:
        entry["custom_stale"] = true
    elif entry["slot"] >= 0:
        _write_part_state(
            _buckets[entry["region"]][entry["model_path"]], entry["slot"], entry["part_state"]
        )


## A missing transition falls back to the usual motion signal.
func has_takeoff_clip(entity_root: Node3D) -> bool:
    var entry: Dictionary = _registry.get(entity_root, {})
    var clips: UnitClipSet = entry.get("clips")
    return clips != null and clips.has_clip(AnimClipData.Role.TAKING_OFF)


## Follow an aircraft up or down. Resume the loops only at the two endpoints.
func pose_flight(entity_root: Node3D, share: float) -> void:
    var entry: Dictionary = _registry.get(entity_root, {})
    if not entry.has("clips") or entry["clip"] == AnimClipData.Role.DIE:
        return
    var clips: UnitClipSet = entry["clips"]
    var role: AnimClipData.Role = AnimClipData.Role.MOVE if share > 0 else AnimClipData.Role.IDLE
    entry["base_clip"] = role
    if share > 0.0 and share < 1.0:
        entry["clip"] = AnimClipData.Role.TAKING_OFF
        entry["custom"] = clips.takeoff_pose(entry["custom"], share)
        _publish_pose(entry)
    elif entry["clip"] != role:
        _start_clip(entity_root.get_instance_id(), entry, role)


## Tells a unit's body which clip its gameplay state calls for. IDLE and MOVE
## last until the next call. FIRE plays once from the start and returns to IDLE;
## a unit on the move ignores it, because its legs would freeze. DIE is final. Does
## nothing for a unit without body clips.
func play_clip(entity_root: Node3D, role: AnimClipData.Role) -> void:
    var entry: Dictionary = _registry.get(entity_root, {})
    if entry.is_empty():
        return
    var last_base: AnimClipData.Role = entry["base_clip"]
    # Remembered without clips as well, for the next body that has some.
    if role == AnimClipData.Role.IDLE or role == AnimClipData.Role.MOVE:
        entry["base_clip"] = role
    if not entry.has("clips") or entry["clip"] == AnimClipData.Role.DIE:
        return
    var clips: UnitClipSet = entry["clips"]
    match role:
        AnimClipData.Role.IDLE, AnimClipData.Role.MOVE:
            if last_base == role:
                return
        AnimClipData.Role.FIRE:
            if entry["base_clip"] == AnimClipData.Role.MOVE or not clips.has_clip(role):
                return
        AnimClipData.Role.DIE:
            if not clips.has_clip(role):
                return
    _start_clip(entity_root.get_instance_id(), entry, role)


func _start_clip(id: int, entry: Dictionary, role: AnimClipData.Role) -> void:
    var clips: UnitClipSet = entry["clips"]
    entry["clip"] = role
    entry["custom"] = clips.start(entry["custom"], role, _ticks)
    if role == AnimClipData.Role.FIRE:
        entry["clip_end"] = _ticks + clips.duration_ticks(role)
        _call_at(entry["clip_end"], id)
    _publish_pose(entry)


func _publish_pose(entry: Dictionary) -> void:
    if entry["fogged"]:
        entry["custom_stale"] = true
    elif entry["slot"] >= 0:
        _write_custom(
            _buckets[entry["region"]][entry["model_path"]], entry["slot"], entry["custom"]
        )


func _call_at(tick: int, id: int) -> void:
    var ids: PackedInt64Array = _due.get(tick, PackedInt64Array())
    ids.append(id)
    _due[tick] = ids


func _on_tick(_frame: int) -> void:
    _ticks += 1
    if not _due.has(_ticks):
        return
    var ids := _due[_ticks]
    _due.erase(_ticks)
    for id in ids:
        if _tombstones.get(id, {}).get("expires", 0) == _ticks:
            _release_tombstone(id)
            continue
        var entry: Dictionary = _registry.get(instance_from_id(id), {})
        if entry.get("clip_end", 0) == _ticks and entry["clip"] == AnimClipData.Role.FIRE:
            _start_clip(id, entry, entry["base_clip"])


## Only a death the local player can see leaves a corpse.
func _leaves_corpse(entry: Dictionary) -> bool:
    return (
        entry.get("clip", -1) == AnimClipData.Role.DIE
        and entry["slot"] >= 0
        and not entry["fogged"]
        and not entry["hidden"]
        and not entry["ghost_invalid"]
    )


func _add_corpse(id: int, entry: Dictionary) -> void:
    _release_tombstone(id)
    var corpses := _tombstones.keys().filter(
        func(key: int) -> bool: return _tombstones[key].has("expires")
    )
    if corpses.size() >= MAX_CORPSES:
        _release_tombstone(corpses[0])
    var clips: UnitClipSet = entry["clips"]
    var expires := _ticks + clips.duration_ticks(AnimClipData.Role.DIE) + CORPSE_LINGER_TICKS
    var corpse: Dictionary = {
        "model_path": entry["model_path"],
        "region": entry["region"],
        "slot": entry["slot"],
        "expires": expires,
    }
    _add_tombstone(id, corpse)
    _call_at(expires, id)


## Hands the body slot of a unit that is gone over to its tombstone. Socket slots
## keep their owner, because a tombstone takes over the socket entries themselves.
func _add_tombstone(id: int, tombstone: Dictionary) -> void:
    _tombstones[id] = tombstone
    var bucket: Dictionary = _buckets[tombstone["region"]][tombstone["model_path"]]
    bucket["owners"][tombstone["slot"]] = tombstone


## Frees the slot of the oldest corpse in a bucket, so that corpses never keep a
## living unit from getting one.
func _evict_corpse(model_path: String, region: Vector2i) -> bool:
    for key: int in _tombstones:
        var t: Dictionary = _tombstones[key]
        if t.has("expires") and t["model_path"] == model_path and t["region"] == region:
            _release_tombstone(key)
            return true
    return false


func _release_sockets(socket_entries: Array) -> void:
    for socket in socket_entries:
        _release_slot(socket["key"], socket["region"], socket["slot"])


## Draws a unit that is leaving a factory cut off as `edge` and `heights` say (see
## ExitClip.gdshaderinc). Its body and sockets move to buckets of their own, so all
## other units keep the plain shader. A unit in fog keeps the cut it was last seen with.
func set_exit_clip(entity_root: Node3D, edge: Vector3, heights: Vector3) -> void:
    var entry: Dictionary = _registry.get(entity_root, {})
    for part in _clippable_parts(entry):
        var is_new := not _is_cut(part)
        if is_new:
            var whole: Dictionary = {"key": part[_key_name(part)], "mesh": part["mesh"]}
            var key := "%s|exit:%d" % [whole["key"], entity_root.get_instance_id()]
            if not _move_to_bucket(part, key, ExitClipMesh.of(part["mesh"])):
                continue
            part.merge({"whole": whole, "exit_key": key}, true)
        if is_new or not entry["fogged"]:
            var mmi: MultiMeshInstance3D = _buckets[part["region"]][part[_key_name(part)]]["mmi"]
            mmi.material_override = ExitClipMesh.override_for(part["mesh"])
            ExitClipMesh.set_cut(mmi, edge, heights)


## True while a unit in fog is drawn as it was last seen.
func is_ghost(entity_root: Node3D) -> bool:
    return _registry.get(entity_root, {}).get("fogged", false)


## Draws the unit as a whole again, together with the others of its kind. False when
## that has to wait: the unit is in fog, or its region has no free instance.
func clear_exit_clip(entity_root: Node3D) -> bool:
    if is_ghost(entity_root):
        return false
    var entry: Dictionary = _registry.get(entity_root, {})
    var done := true
    for part in _clippable_parts(entry):
        if _is_cut(part):
            var whole: Dictionary = part["whole"]
            done = _move_to_bucket(part, whole["key"], whole["mesh"]) and done
    return done


## Whether an instance is in the bucket that set_exit_clip() made for it. A unit that got
## another model since then is not.
func _is_cut(part: Dictionary) -> bool:
    return part.get("exit_key", "") == part[_key_name(part)]


## The body and the sockets of a unit that are drawn as instances.
func _clippable_parts(entry: Dictionary) -> Array:
    return ([entry] + entry.get("sockets", [])).filter(
        func(part: Dictionary) -> bool: return part.get("slot", -1) >= 0
    )


func _key_name(slot_owner: Dictionary) -> String:
    return "model_path" if slot_owner.has("model_path") else "key"


## Gives an instance another mesh in its region, with its pose, custom data and moving parts
## as they are on display. False, and nothing changes, when the region is full.
func _move_to_bucket(slot_owner: Dictionary, key: String, mesh: ArrayMesh) -> bool:
    var region: Vector2i = slot_owner["region"]
    var old_key: String = slot_owner[_key_name(slot_owner)]
    var old_slot: int = slot_owner["slot"]
    var old: Dictionary = _buckets[region][old_key]
    if not _alloc_slot(slot_owner, key, region, mesh, old["custom"][old_slot]):
        slot_owner["slot"] = old_slot
        return false
    _get_multimesh(key, region).set_instance_transform(
        slot_owner["slot"], (old["multimesh"] as MultiMesh).get_instance_transform(old_slot)
    )
    if old.has("part_states"):
        _write_part_state(_buckets[region][key], slot_owner["slot"], old["part_states"][old_slot])
    slot_owner[_key_name(slot_owner)] = key
    slot_owner["mesh"] = mesh
    _release_slot(old_key, region, old_slot)
    return true


func _can_register(entity_root: Node3D) -> bool:
    if entity_root.process_mode == Node.PROCESS_MODE_DISABLED:
        return false
    var node: Node = entity_root
    while node:
        if node.has_meta("detached") or node.has_meta("is_map_editor"):
            return false
        node = node.get_parent()
    return true


func _region_key(pos: Vector3) -> Vector2i:
    return Vector2i(floori(pos.x / REGION_SIZE), floori(pos.z / REGION_SIZE))


func _region_aabb(region: Vector2i) -> AABB:
    var origin := Vector3(region.x * REGION_SIZE, -50.0, region.y * REGION_SIZE)
    return AABB(origin, Vector3(REGION_SIZE, 500.0, REGION_SIZE))


func _ensure_bucket(model_path: String, region: Vector2i, mesh: ArrayMesh) -> Dictionary:
    var region_map: Dictionary = _buckets.get(region, {})
    if not region_map.has(model_path):
        var multimesh := MultiMesh.new()
        multimesh.mesh = mesh
        multimesh.transform_format = MultiMesh.TRANSFORM_3D
        multimesh.use_custom_data = true
        multimesh.use_colors = MovingParts.of(mesh) != null
        multimesh.instance_count = MAX_INSTANCES_PER_REGION
        multimesh.visible_instance_count = 0
        multimesh.custom_aabb = _region_aabb(region)
        var mmi := MultiMeshInstance3D.new()
        mmi.multimesh = multimesh
        # bug #108058: physics interpolation corrupts per-instance transforms.
        mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
        add_child(mmi)
        var custom := PackedColorArray()
        custom.resize(MAX_INSTANCES_PER_REGION)
        var owners: Array[Dictionary] = []
        region_map[model_path] = {
            "mmi": mmi,
            "multimesh": multimesh,
            "active_count": 0,
            "custom": custom,
            "owners": owners,
        }
        if multimesh.use_colors:
            var part_states := PackedColorArray()
            part_states.resize(MAX_INSTANCES_PER_REGION)
            region_map[model_path]["part_states"] = part_states
        _buckets[region] = region_map
    return region_map[model_path]


func _get_multimesh(model_path: String, region: Vector2i) -> MultiMesh:
    var region_map: Dictionary = _buckets.get(region, {})
    var bucket: Dictionary = region_map.get(model_path, {})
    return bucket.get("multimesh", null)


## Gives `slot_owner` (see `owners` in `_buckets`) a slot and writes it to its
## "slot", which is -1 when the region is full.
func _alloc_slot(
    slot_owner: Dictionary, model_path: String, region: Vector2i, mesh: ArrayMesh, custom: Color
) -> bool:
    slot_owner["slot"] = -1
    var bucket := _ensure_bucket(model_path, region, mesh)
    if bucket["active_count"] >= MAX_INSTANCES_PER_REGION:
        if not _evict_corpse(model_path, region):
            return false
    var multimesh: MultiMesh = bucket["multimesh"]
    var count: int = bucket["active_count"]
    bucket["active_count"] = count + 1
    multimesh.visible_instance_count = count + 1
    _write_custom(bucket, count, custom)
    _write_part_state(bucket, count, slot_owner.get("part_state", MovingParts.AT_REST))
    bucket["owners"].append(slot_owner)
    slot_owner["slot"] = count
    return true


func _write_custom(bucket: Dictionary, slot: int, custom: Color) -> void:
    bucket["custom"][slot] = custom
    (bucket["multimesh"] as MultiMesh).set_instance_custom_data(slot, custom)


func _write_part_state(bucket: Dictionary, slot: int, state: Color) -> void:
    var multimesh: MultiMesh = bucket["multimesh"]
    if multimesh.use_colors:
        bucket["part_states"][slot] = state
        multimesh.set_instance_color(slot, state)


## Writes an entry's custom data to its body and socket slots, and the state of its moving
## parts. A body without a slot is drawn by its GLB tree.
func _write_entry_custom(entry: Dictionary) -> void:
    entry["custom_stale"] = false
    if entry["slot"] >= 0:
        var bucket: Dictionary = _buckets[entry["region"]][entry["model_path"]]
        _write_custom(bucket, entry["slot"], entry["custom"])
        _write_part_state(bucket, entry["slot"], entry["part_state"])
    else:
        _tint_model_tree(entry)
    for socket in entry["sockets"]:
        if socket["slot"] >= 0:
            _write_custom(
                _buckets[socket["region"]][socket["key"]], socket["slot"], entry["custom"]
            )


func _release_slot(model_path: String, region: Vector2i, slot: int) -> void:
    var region_map: Dictionary = _buckets.get(region, {})
    var bucket: Dictionary = region_map.get(model_path, {})
    # A socket that found its new region full has no slot to give back.
    if bucket.is_empty() or slot < 0:
        return
    var multimesh: MultiMesh = bucket["multimesh"]
    var last: int = bucket["active_count"] - 1
    var last_owner: Dictionary = bucket["owners"].pop_back()
    if slot != last:
        var last_transform: Transform3D = multimesh.get_instance_transform(last)
        multimesh.set_instance_transform(slot, last_transform)
        _write_custom(bucket, slot, bucket["custom"][last])
        if bucket.has("part_states"):
            _write_part_state(bucket, slot, bucket["part_states"][last])
        bucket["owners"][slot] = last_owner
        last_owner["slot"] = slot
    bucket["active_count"] = last
    multimesh.visible_instance_count = last
    multimesh.set_instance_transform(last, _PARKED)
    if last == 0:
        var mmi: MultiMeshInstance3D = bucket["mmi"]
        if is_instance_valid(mmi):
            remove_child(mmi)
            mmi.queue_free()
        region_map.erase(model_path)
        if region_map.is_empty():
            _buckets.erase(region)


func _physics_process(_delta: float) -> void:
    if Engine.is_editor_hint() or _registry.is_empty():
        return
    var in_map_editor := _current_scene_is_map_editor()
    for entity in _registry.keys():
        var entity_node: Node3D = entity
        if not is_instance_valid(entity_node):
            unregister(entity)
            continue
        var entry: Dictionary = _registry[entity_node]
        var model_root: Node3D = entry["model_root"]
        var preview := (
            in_map_editor
            or entity_node.process_mode == Node.PROCESS_MODE_DISABLED
            or entity_node.has_meta("detached")
        )
        if preview:
            _show_model_tree(entry)
            # ponytail: a parked preview keeps its slot counted toward region
            # capacity (one transient preview at a time, negligible under 512);
            # eject the slot too if previews ever outnumber region headroom.
            var parked: MultiMesh = _get_multimesh(entry["model_path"], entry["region"])
            if parked and entry["slot"] >= 0:
                parked.set_instance_transform(entry["slot"], _PARKED)
            _park_sockets(entry)
            continue
        # Fog handling is visual-only (simulation keeps running). Enemy units
        # in unexplored shroud are parked off-world; enemy units in explored
        # fog are frozen at their last-known position so the player sees a
        # ghost where they last were. Friendly units and fog-off maps are
        # never hidden. GLB tree stays hidden throughout.
        var state := _fog_state(entity_node, entry)
        var digger: MovementController = entry["digger"]
        if digger and digger.is_submerged():
            # A last sighting may remain in fog, but never start a ghost on the route.
            if state != _FOG_GHOST or not entry["fogged"]:
                state = _FOG_HIDDEN
                entry["ghost_invalid"] = true
        var multimesh: MultiMesh = _get_multimesh(entry["model_path"], entry["region"])
        if state == _FOG_HIDDEN:
            entry["fogged"] = false
            entry["hidden"] = true
            _hide_ghost_visual(entry, model_root, multimesh)
            if ghost_depot:
                ghost_depot.release_entry(entity_node)
            continue
        if state == _FOG_GHOST:
            entry["hidden"] = false
            if entry["ghost_invalid"]:
                # The ghost's anchor cell was revealed while the entity was
                # elsewhere: keep it gone until the entity is visible again.
                _hide_ghost_visual(entry, model_root, multimesh)
                if ghost_depot:
                    ghost_depot.release_entry(entity_node)
                continue
            if entry["fogged"] and not _tombstone_still_fogged(entry):
                # The frozen anchor cell left fog (revealed or shroud-revert)
                # while the entity is still not visible: the ghost must vanish,
                # not slide to the entity's current position.
                _invalidate_ghost(entity_node, entry, model_root, multimesh)
                continue
            if not entry["fogged"]:
                # Freeze at the current (last-known) transform once on fog entry.
                entry["fogged"] = true
                entry["cell"] = CellUtil.world_to_cell(entity_node.global_position)
                _place_body(entity_node, entry, multimesh)
                if entry["slot"] < 0:
                    _freeze_fallback(entity_node, model_root)
                _freeze_pose(entry)
                _sync_sockets(entry, entity_node)
                # ponytail: a ghost frozen in a region bucket whose key differs
                # from its frozen position may frustum-cull late; negligible, and
                # the slot re-migrates to the true position on reveal.
            continue
        entry["fogged"] = false
        entry["hidden"] = false
        entry["ghost_invalid"] = false
        if entry.has("next_body"):
            _apply_next_body(entry)
        if entry["custom_stale"]:
            _write_entry_custom(entry)
        if entry["slot"] >= 0:
            _set_model_visible(model_root, false)
        else:
            _set_model_visible(model_root, true)
            if ghost_depot:
                ghost_depot.release_entry(entity_node)
        var region := _region_key(entity_node.global_position)
        if region != entry["region"]:
            if entry["slot"] >= 0:
                _release_slot(entry["model_path"], entry["region"], entry["slot"])
            _migrate_sockets(entry, region)
            entry["region"] = region
            if entry["slot"] >= 0:
                if not _alloc_slot(
                    entry, entry["model_path"], region, entry["mesh"], entry["custom"]
                ):
                    push_warning(
                        (
                            "UnitMeshRenderer: region %s full for %s; falling back to node-tree"
                            % [region, entry["model_path"]]
                        )
                    )
                    _show_model_tree(entry)
                    if ghost_depot:
                        ghost_depot.release_entry(entity_node)
        if entry["slot"] >= 0:
            multimesh = _get_multimesh(entry["model_path"], entry["region"])
        _place_body(entity_node, entry, multimesh)
        if (
            entry["slot"] >= 0
            and entry["parts"]
            and entry["parts_from"] != entity_node.global_transform
        ):
            _move_parts(entry, entity_node, entity_node.global_transform)
        _sync_sockets(entry, entity_node)


func _visual_transform(entity: Node3D, entry: Dictionary) -> Transform3D:
    var digger: MovementController = entry["digger"]
    var place: Transform3D = entity.global_transform
    return place * digger.dig_transform() if digger else place


func _place_body(entity: Node3D, entry: Dictionary, multimesh: MultiMesh) -> void:
    if entry["slot"] >= 0 and multimesh:
        multimesh.set_instance_transform(
            entry["slot"], _visual_transform(entity, entry) * entry["offset"]
        )
    elif entry["digger"] and is_instance_valid(entry["model_root"]):
        var model: Node3D = entry["model_root"]
        model.global_transform = _visual_transform(entity, entry) * entry["offset"]


## Lets the belts of a unit run as far as it has moved. A load that hangs below a Carryall
## moves without them.
func _move_parts(entry: Dictionary, entity_node: Node3D, place: Transform3D) -> void:
    var from: Transform3D = entry["parts_from"]
    entry["parts_from"] = place
    var parts: MovingParts = entry["parts"]
    if parts.belt_repeat <= 0.0 or entity_node.has_meta(CarryallComponent.CARRIED_META):
        return
    var state := parts.advance(entry["part_state"], from, place)
    entry["part_state"] = state
    _write_part_state(_buckets[entry["region"]][entry["model_path"]], entry["slot"], state)


## Parks every socket instance off-world (preview / hidden fog).
func _park_sockets(entry: Dictionary) -> void:
    for socket in entry.get("sockets", []):
        var mm: MultiMesh = _get_multimesh(socket["key"], socket["region"])
        if mm and socket["slot"] >= 0:
            mm.set_instance_transform(socket["slot"], _PARKED)


## Stops an animated body in its current pose. Its live state keeps running in
## `custom` and is written back when the unit is visible again.
func _freeze_pose(entry: Dictionary) -> void:
    if not entry.has("clips") or entry["slot"] < 0:
        return
    var clips: UnitClipSet = entry["clips"]
    entry["custom_stale"] = true
    _write_custom(
        _buckets[entry["region"]][entry["model_path"]],
        entry["slot"],
        clips.freeze(entry["custom"], _ticks)
    )


## Moves every socket instance from its old region into the new one.
func _migrate_sockets(entry: Dictionary, new_region: Vector2i) -> void:
    for socket in entry.get("sockets", []):
        if socket["region"] == new_region:
            continue
        _release_slot(socket["key"], socket["region"], socket["slot"])
        socket["region"] = new_region
        if not _alloc_slot(socket, socket["key"], new_region, socket["mesh"], entry["custom"]):
            push_warning(
                (
                    "UnitMeshRenderer: region %s full for socket %s; dropped until next migrate"
                    % [new_region, socket["key"]]
                )
            )


## Syncs every socket instance transform from the entity and its turret aim.
func _sync_sockets(entry: Dictionary, entity_node: Node3D) -> void:
    var sockets: Array = entry.get("sockets", [])
    if sockets.is_empty():
        return
    var turret: TurretComponent = entry.get("turret")
    for socket in sockets:
        var mm: MultiMesh = _get_multimesh(socket["key"], socket["region"])
        if mm == null or socket["slot"] < 0:
            continue
        mm.set_instance_transform(socket["slot"], _socket_world(entity_node, socket, turret))


## World transform of a socket: entity transform composed with the pivot, yawed
## by the socket's current turret angle (0 for fixed or unconfigured sockets), and tilted
## by its pitch if it is a barrel.
func _socket_world(entity_node: Node3D, socket: Dictionary, turret: TurretComponent) -> Transform3D:
    var pivot: Transform3D = socket["pivot"]
    var yaw := 0.0
    if turret and is_instance_valid(turret) and not socket["id"].is_empty():
        yaw = turret.get_yaw(socket["id"])
    var local := Transform3D(Basis(Vector3.UP, yaw) * pivot.basis, pivot.origin)
    var tilting: SocketData = socket["tilting"]
    if tilting and is_instance_valid(turret):
        local *= tilting.tilt(turret.get_pitch(socket["id"]))
    return _visual_transform(entity_node, _registry[entity_node]) * local


func _set_model_visible(model_root: Node3D, visible: bool) -> void:
    if is_instance_valid(model_root) and model_root.visible != visible:
        model_root.visible = visible


## Shows the GLB tree of a unit that had an instance. Hidden trees are not tinted
## (see ArtComponent), so it gets the owner colour here.
func _show_model_tree(entry: Dictionary) -> void:
    var model_root: Node3D = entry["model_root"]
    if not is_instance_valid(model_root) or model_root.visible:
        return
    _tint_model_tree(entry)
    model_root.visible = true


func _tint_model_tree(entry: Dictionary) -> void:
    var team_color: float = entry["custom"].r
    if team_color != TeamColor.NONE and is_instance_valid(entry["model_root"]):
        TeamColor.apply(entry["model_root"], team_color)


func _fog_state(entity_node: Node3D, entry: Dictionary) -> int:
    var stats: StatsComponent = entry.get("stats")
    if not is_instance_valid(stats) or stats.player_id < 0:
        return _FOG_VISIBLE
    if not PlayerManager.is_enemy(PlayerManager.get_local_player_id(), stats.player_id):
        return _FOG_VISIBLE
    var cell_state: int = ShroudSystem.cell_state_to_local(
        CellUtil.world_to_cell(entity_node.global_position)
    )
    if cell_state == ShroudSystem.STATE_VISIBLE:
        return _FOG_VISIBLE
    if cell_state == ShroudSystem.STATE_FOG:
        return _FOG_GHOST
    return _FOG_HIDDEN


## Node-tree fallback freeze: the unit renders through its GLB tree (no
## MultiMesh slot), so freezing means reparenting the model into the depot.
func _freeze_fallback(entity_node: Node3D, model_root: Node3D) -> void:
    var depot := ghost_depot
    if depot == null or not is_instance_valid(model_root):
        return
    var original_parent := model_root.get_parent()
    if original_parent == null or original_parent == depot:
        return
    # The GLB tree was hidden at registration; the ghost must render.
    _set_model_visible(model_root, true)
    (
        depot
        . reparent_in(
            entity_node,
            model_root,
            original_parent,
            CellUtil.world_to_cell(entity_node.global_position),
            false,
        )
    )


## Hides a unit and its sockets without changing its ghost membership.
func _hide_ghost_visual(entry: Dictionary, model_root: Node3D, multimesh: MultiMesh) -> void:
    if entry["slot"] >= 0 and multimesh:
        multimesh.set_instance_transform(entry["slot"], _PARKED)
    _set_model_visible(model_root, false)
    _park_sockets(entry)


## A frozen ghost whose anchor cell left fog while the entity is still not
## visible must vanish entirely (never slide to the entity's current position).
## `ghost_invalid` suppresses re-freeze/re-render until the entity is visible.
func _invalidate_ghost(
    entity_node: Node3D, entry: Dictionary, model_root: Node3D, multimesh: MultiMesh
) -> void:
    entry["fogged"] = false
    entry["ghost_invalid"] = true
    _hide_ghost_visual(entry, model_root, multimesh)
    if ghost_depot:
        ghost_depot.release_entry(entity_node)


## Grid-derived ghost truth: on every shroud state change, release ghosts whose
## anchor cell is no longer fog and tombstone instances whose cell left fog.
func _reconcile(_dirty: PackedInt32Array) -> void:
    if Engine.is_editor_hint():
        return
    if ghost_depot:
        ghost_depot.release_unfogged()
    var local := PlayerManager.get_local_player_id()
    for entity in _registry.keys():
        var entry: Dictionary = _registry[entity]
        if not entry["fogged"] or entry["ghost_invalid"]:
            continue
        if _tombstone_still_fogged(entry):
            continue
        if _fog_state(entity, entry) == _FOG_VISIBLE:
            continue
        var model_root: Node3D = entry["model_root"]
        var multimesh: MultiMesh = _get_multimesh(entry["model_path"], entry["region"])
        _invalidate_ghost(entity, entry, model_root, multimesh)
    for key in _tombstones.keys():
        var t: Dictionary = _tombstones[key]
        if t.has("expires"):
            continue
        var cell: Vector2i = t["cell"]
        if ShroudSystem.is_cell_visible_to_local(cell):
            _release_tombstone(key)
        elif not ShroudSystem.is_explored(local, cell):
            _release_tombstone(key)


func _release_tombstone(key: int) -> void:
    if not _tombstones.has(key):
        return
    var t: Dictionary = _tombstones[key]
    _active_count -= 1
    _release_slot(t["model_path"], t["region"], t["slot"])
    _release_sockets(t.get("sockets", []))
    _tombstones.erase(key)
    if _active_count <= 0:
        set_physics_process(false)


func _tombstone_still_fogged(entry: Dictionary) -> bool:
    if not ShroudSystem.is_fog_enabled():
        return false
    return ShroudSystem.cell_state_to_local(entry["cell"] as Vector2i) == ShroudSystem.STATE_FOG


## Releases every tombstone and depot ghost — runtime fog toggle-off, grid
## reinit, and map teardown all funnel here.
func sweep_ghosts() -> void:
    if Engine.is_editor_hint():
        return
    for key in _tombstones.keys():
        _release_tombstone(key)
    if ghost_depot:
        ghost_depot.release_all()


func _on_grid_reinit() -> void:
    sweep_ghosts()


func _current_scene_is_map_editor() -> bool:
    var scene := get_tree().current_scene
    return scene != null and scene.has_meta("is_map_editor")


func clear_all() -> void:
    for key in _tombstones.keys():
        _release_tombstone(key)
    for entity in _registry.keys():
        unregister(entity, true)
    if ghost_depot:
        ghost_depot.release_all()
