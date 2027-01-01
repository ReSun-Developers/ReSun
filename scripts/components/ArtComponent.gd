@tool
class_name ArtComponent extends Node3D

## Emitted once the model mesh, or the placeholder for one that cannot be loaded,
## has been added as a child — for both the cache-hit path and a completed
## background load.
signal model_loaded
## Emitted when a BUILDUP clip finishes and the normal art is revealed.
signal buildup_finished
## Emitted when a clip that play_clip() started without a loop reaches its end.
## `clip_name` is the name given to play_clip().
signal clip_finished(role: AnimClipData.Role, clip_name: String)

@export var art_data: ArtData = null

## Health ratio at or below which the body and the ACTIVE clips swap to their
## damaged variants.
const DAMAGED_HEALTH_THRESHOLD: float = 0.5

var _foundation: Vector2i = Vector2i(1, 1)
var _configured: bool = false
## Models that are still loading; the entity is drawn when all of them are done.
var _waiting_for: Array[String] = []
## Resolved (theater-applied) path of the base model currently loading/loaded.
var _resolved_model_path: String = ""
var _entity_type: int = -1
var _is_remappable: bool = false
## True for a construction yard: its PRODUCTION clip is a part that is always there.
var _makes_buildings: bool = false
## Harvesters only: the art shown while a refinery has the container, or null.
var _unloading_art: ArtData = null
var _registered: bool = false
## True while the body is drawn by UnitMeshRenderer (or about to be) and the GLB
## tree is hidden. The tree then stays untinted: every tinted mesh takes space in
## the engine's instance uniform buffer, hidden or not.
var _instanced: bool = false
var _entity_root: Node3D = null
var _model_root: Node3D = null
## Instance of ArtData.damaged_model_path, created on the first swap.
var _damaged_root: Node3D = null
## Whether the damaged body is the one on display (lags _is_damaged under fog).
var _shows_damaged: bool = false

## Structures only: socket id -> node of its turret. The nodes are children of the
## body on display, so a turret shares its visibility, owner colour, power state
## and fog ghost.
var _turrets: Dictionary[String, Node3D] = {}
## socket id -> node of the barrel inside its turret, for sockets with `pitch_free`.
var _barrels: Dictionary[String, Node3D] = {}
var _turret_aim: TurretComponent = null
var _upgrade_host: UpgradeHostComponent = null
## Nodes of the installed upgrades, by slot. Children of the body, like the turrets.
var _upgrade_nodes: Array[UpgradeVisual] = []
var _upgrades_outdated: bool = false

## Instantiated animation clips. Each record:
## {entry: AnimClipData, node, player, anim_name, damaged_node, damaged_player,
##  damaged_anim_name}
var _clips: Array[Dictionary] = []
var _clips_built: bool = false
## Role -> share of its clip that is on display, see pose_clip(). 0 when not set.
var _poses: Dictionary[AnimClipData.Role, float] = {}
## Role -> how full the loads in its clips are, see pose_clip(). 1 when not set.
var _pose_loads: Dictionary[AnimClipData.Role, float] = {}
## Clip lengths in seconds by "path::clip name", for the whole session.
static var _clip_lengths: Dictionary = {}
var _health: HealthComponent = null
var _stats: StatsComponent = null
var _is_damaged: bool = false
var _power_online: bool = true
var _buildup_requested: bool = false
## Record of the BUILDUP or SELL clip while it is shown in place of the whole structure,
## or {} while the structure shows itself.
var _cover: Dictionary = {}
var _transition: StructureTransitionComponent = null
var _gate: GateComponent = null
## Sides a fence joins, as bits like in WallConnections, or -1 to look at the neighbours.
var _joined_sides: int = -1


## A unit that comes back into the tree, such as a passenger that leaves its
## transport, needs a new instance: _exit_tree() gave up the old one. A model that
## stayed behind as a fog ghost is not a child anymore. One that left while its
## model was still loading starts over.
func _enter_tree() -> void:
    if not is_node_ready():
        return
    if _configured and _model_root == null:
        _load_models()
        return
    if not is_instance_valid(_model_root):
        return
    if _eligible_for_instancing() and _model_root.get_parent() == self:
        _instanced = not _resolved_model_path.is_empty()
        _register_with_renderer(_model_root)


func _ready() -> void:
    if Engine.is_editor_hint():
        return
    if _configured:
        return
    _load_models()


func _exit_tree() -> void:
    _unregister_with_renderer()
    _stop_waiting()


func configure(data: EntityData) -> void:
    art_data = data.art_data
    _foundation = data.foundation
    _entity_type = data.entity_type
    _entity_root = get_parent() as Node3D
    _is_remappable = data.art_data.is_remappable if data.art_data else false
    _makes_buildings = data.factory == FactoryComponent.BUILDING_QUEUE
    var unloading := EntityFactory.get_entity_data(data.unloading_class)
    _unloading_art = unloading.art_data if unloading else null
    _configured = true
    WallConnections.track(self, data)
    # Connect first: _build_clips runs on the synchronous (cache-hit/placeholder)
    # path and must see the real power/damaged state, not the defaults.
    _connect_siblings()
    _load_models()


## Wires the sibling components that drive gated and one-shot clips. Signal up:
## children emit, this component reacts — no sibling method calls.
func _connect_siblings() -> void:
    var parent := get_parent()
    if parent == null:
        return
    var exit := parent.get_node_or_null("ExitComponent")
    if exit:
        if (
            exit.has_signal("unit_spawned")
            and not exit.unit_spawned.is_connected(_on_exit_unit_spawned)
        ):
            exit.unit_spawned.connect(_on_exit_unit_spawned)
        if (
            exit.has_signal("exit_completed")
            and not exit.exit_completed.is_connected(_on_exit_completed)
        ):
            exit.exit_completed.connect(_on_exit_completed)
    var factory := parent.get_node_or_null("FactoryComponent") as FactoryComponent
    if factory and not factory.exit_in_progress.is_connected(_on_exit_in_progress):
        factory.exit_in_progress.connect(_on_exit_in_progress)
        factory.building_delivered.connect(_on_building_delivered)
    var power := parent.get_node_or_null("PowerComponent") as PowerComponent
    if power:
        if not power.power_state_changed.is_connected(_on_power_state_changed):
            power.power_state_changed.connect(_on_power_state_changed)
        _power_online = power.is_online
    _health = parent.get_node_or_null("HealthComponent") as HealthComponent
    if _health:
        if not _health.health_changed.is_connected(_on_health_changed):
            _health.health_changed.connect(_on_health_changed)
        _is_damaged = _health.get_health_ratio() <= DAMAGED_HEALTH_THRESHOLD
    _transition = StructureTransitionComponent.of(parent)
    if _transition and not _transition.phase_changed.is_connected(_sync_transition):
        _transition.phase_changed.connect(_sync_transition)
    var barrier := EnergyBarrierComponent.of(parent)
    if barrier:
        if not barrier.state_changed.is_connected(_on_power_state_changed):
            barrier.state_changed.connect(_on_power_state_changed)
        _power_online = barrier.is_on
    _gate = parent.get_node_or_null("GateComponent") as GateComponent
    if _gate and not _gate.state_changed.is_connected(_sync_gate):
        _gate.state_changed.connect(_sync_gate)
    _turret_aim = parent.get_node_or_null("TurretComponent") as TurretComponent
    if _turret_aim and not _turret_aim.aim_changed.is_connected(_on_turret_aim_changed):
        _turret_aim.aim_changed.connect(_on_turret_aim_changed)
    _upgrade_host = UpgradeHostComponent.of(parent)
    if _upgrade_host and not _upgrade_host.upgrades_changed.is_connected(_on_upgrades_changed):
        _upgrade_host.upgrades_changed.connect(_on_upgrades_changed)
    _connect_charge()
    _stats = parent.get_node_or_null("StatsComponent") as StatsComponent
    if _is_remappable and not Engine.is_editor_hint():
        if _stats and not _stats.player_id_changed.is_connected(refresh_team_color):
            _stats.player_id_changed.connect(refresh_team_color)
        if not PlayerManager.players_changed.is_connected(refresh_team_color):
            PlayerManager.players_changed.connect(refresh_team_color)


## Re-reads the owner's colour and applies it to every visual of this entity.
## The single refresh path: owner change, roster rebuild, model load, and fog
## ghost release. A model frozen in the ghost depot is not a child here, so it
## keeps its last-known colour until the depot returns it.
func refresh_team_color() -> void:
    if not _instanced:
        _apply_team_color(self)
    if _registered:
        UnitMeshRenderer.set_team_color(_entity_root, _team_color())


func _apply_team_color(node: Node) -> void:
    if _is_remappable and not Engine.is_editor_hint():
        TeamColor.apply(node, _team_color())


func _team_color() -> float:
    if not _is_remappable:
        return TeamColor.NONE
    return TeamColor.for_player(_stats.player_id if _stats else -1)


## Draws the entity at once when its models are in memory. Otherwise BatchLoader
## gets the missing ones first: a body without its turret or clips would need a
## blocking load, or show them late.
func _load_models() -> void:
    _stop_waiting()
    if art_data:
        _resolved_model_path = _resolve_path(art_data.model_path)
        var paths := EntityModels.of_art(art_data, _entity_type)
        if _unloading_art:
            paths.append_array(EntityModels.of_art(_unloading_art, _entity_type))
        BatchLoader.preload_batch(paths, true)
        _waiting_for = paths.filter(BatchLoader.is_pending)
    if _waiting_for.is_empty():
        _finish_loading()
        return
    BatchLoader.model_loaded.connect(_on_batch_model_loaded)
    BatchLoader.model_failed.connect(_on_batch_model_loaded)


func _stop_waiting() -> void:
    _waiting_for.clear()
    if BatchLoader.model_loaded.is_connected(_on_batch_model_loaded):
        BatchLoader.model_loaded.disconnect(_on_batch_model_loaded)
        BatchLoader.model_failed.disconnect(_on_batch_model_loaded)


## BatchLoader is done with `path`, successfully or not.
func _on_batch_model_loaded(path: String) -> void:
    if path not in _waiting_for:
        return
    _waiting_for.erase(path)
    if _waiting_for.is_empty():
        _stop_waiting()
        _finish_loading()


## Shows the model, or the placeholder if a last, direct load does not get it either.
func _finish_loading() -> void:
    if not _resolved_model_path.is_empty():
        var scene := BatchLoader.get_scene(_resolved_model_path)
        # Many entities can wait for one broken file: only the first tries it.
        if scene == null and not BatchLoader.is_unavailable(_resolved_model_path):
            scene = _load_clip_scene(_resolved_model_path)
        if scene != null:
            _finalize_model(scene)
            return
        BatchLoader.report_unavailable(_resolved_model_path)
    # From here on like an entity without a model: UnitMeshRenderer bakes by path.
    _resolved_model_path = ""
    _add_placeholder()
    model_loaded.emit.call_deferred()


func _finalize_model(scene: PackedScene) -> void:
    var instance := _add_body(scene)
    _model_root = instance
    _add_turrets()
    # Deferred so a consumer connecting right after configure() (cache-hit path) still
    # receives it; the async path is already post-connection but stays uniform this way.
    model_loaded.emit.call_deferred()
    _request_registration(instance)
    _maybe_freeze_into_depot(instance)
    _build_clips()
    refresh_visual()
    _maybe_start_buildup()
    _sync_transition()


## Instantiates an intact or damaged base model as a child of this component.
func _add_body(scene: PackedScene) -> Node3D:
    var instance := scene.instantiate()
    add_child(instance)
    instance.owner = get_tree().edited_scene_root if Engine.is_editor_hint() else owner
    if not art_data.texture_path.is_empty() and ResourceLoader.exists(art_data.texture_path):
        var tex := load(art_data.texture_path) as Texture2D
        if tex:
            var mat := StandardMaterial3D.new()
            mat.albedo_texture = tex
            _apply_material(instance, mat)
    # An instanced unit draws its baked mesh; its own tree stays untinted.
    if not _eligible_for_instancing():
        _apply_team_color(instance)
    ModelLights.cap_ranges(instance)
    _show_connections(instance)
    return instance


## Fits a wall to its neighbours, see WallConnections. A fog ghost keeps the shape it
## was last seen with, except for its very first one.
func refresh_connections(ghost_too: bool = false) -> void:
    var body := get_model_root()
    if is_instance_valid(body) and (ghost_too or body.get_parent() == self):
        _show_connections(body)
    for record in _clips:
        for key: String in ["node", "damaged_node"]:
            if is_instance_valid(record.get(key)):
                _show_connections(record[key])


## Joins a fence on the given sides, whatever stands beside it.
func join_sides(mask: int) -> void:
    if mask == _joined_sides:
        return
    # One that appears in fog is a ghost already, and has the shape of its neighbours.
    var is_first := _joined_sides < 0
    _joined_sides = mask
    refresh_connections(is_first)


func _show_connections(body: Node3D) -> void:
    if art_data and not art_data.connects_to.is_empty() and is_inside_tree():
        var cell := CellUtil.world_to_cell(global_position)
        WallConnections.show_pieces(body, art_data, cell, _joined_sides)


## The body on display (intact or damaged), used by fog-ghost freeze to reparent
## it into the depot. Non-GLB entities (e.g. tiberium cubes) return null.
func get_model_root() -> Node3D:
    return _damaged_root if _shows_damaged else _model_root


## Applies the damaged, buildup and power state to the body. While the body is a
## fog ghost it keeps its last seen look; GhostDepot calls this again on release.
func refresh_visual() -> void:
    var body := get_model_root()
    # The renderer hides a unit's tree and draws the baked mesh instead.
    if not is_instance_valid(body) or _eligible_for_instancing():
        return
    if body.get_parent() != self:
        # A ghost must not give away that its structure folds up unseen.
        if not _is_closing():
            body.visible = _cover.is_empty()
        return
    _shows_damaged = _is_damaged and _ensure_damaged_body()
    _redraw_upgrades()
    _mount_turrets()
    _model_root.visible = _cover.is_empty() and not _shows_damaged
    if is_instance_valid(_damaged_root):
        _damaged_root.visible = _cover.is_empty() and _shows_damaged
    refresh_connections()
    ModelLights.set_powered(get_model_root(), _power_online)


func _ensure_damaged_body() -> bool:
    if is_instance_valid(_damaged_root):
        return true
    if art_data == null or art_data.damaged_model_path.is_empty():
        return false
    var path := _resolve_path(art_data.damaged_model_path)
    var scene := _load_clip_scene(path)
    if scene == null:
        push_warning("ArtComponent: damaged model not found: %s" % path)
        return false
    _damaged_root = _add_body(scene)
    return true


## Draws every socket on the base body, at rest: a body that lands under fog is
## frozen like this and must not tell where the turret aims. _mount_turrets()
## applies the real aim. Units draw their sockets as instances instead.
func _add_turrets() -> void:
    if _turret_aim == null or _eligible_for_instancing():
        return
    for socket in _turret_aim.get_sockets():
        if socket == null or socket.id.is_empty():
            continue
        var node := _instantiate_turret(socket)
        if node == null:
            continue
        node.name = "Socket_%s" % socket.id
        _model_root.add_child(node)
        _turrets[socket.id] = node
        if socket.pitch_free:
            _barrels[socket.id] = TurretBarrel.separate(node)
        _pose_turret(socket.id, 0.0, deg_to_rad(socket.rest_pitch))
        _apply_team_color(node)
        ModelLights.cap_ranges(node)


## The socket's model under a node that yaws, or its placeholder box when the model
## cannot be loaded. Null when there is neither.
func _instantiate_turret(socket: SocketData) -> Node3D:
    if not socket.model_path.is_empty():
        var path := _resolve_path(socket.model_path)
        var scene := _load_clip_scene(path)
        var model := scene.instantiate() if scene else null
        if model is Node3D:
            var node := Node3D.new()
            node.add_child(model)
            return node
        if model:
            model.free()
        push_warning("ArtComponent: turret model cannot be used: %s" % path)
    if socket.placeholder_size == Vector3.ZERO:
        return null
    var box := MeshInstance3D.new()
    box.mesh = _placeholder_socket_mesh(socket.placeholder_size)
    if socket.pitch_free:
        var holder := Node3D.new()
        holder.add_child(box)
        return holder
    return box


## Puts the turrets on the body on display, as they aim now.
func _mount_turrets() -> void:
    var body := get_model_root()
    for socket_id in _turrets:
        if _turrets[socket_id].get_parent() != body:
            _turrets[socket_id].reparent(body, false)
        _pose_turret(socket_id, _turret_aim.get_yaw(socket_id), _turret_aim.get_pitch(socket_id))
    for slot in _upgrade_nodes.size():
        if _upgrade_nodes[slot].get_parent() != body:
            _upgrade_nodes[slot].reparent(body, false)
        _upgrade_nodes[slot].set_host_state(_is_damaged, _power_online)
        _upgrade_nodes[slot].transform = (
            _entity_to_body() * Transform3D(Basis(), art_data.upgrade_position(slot))
        )


func _on_turret_aim_changed(socket_id: String) -> void:
    var body := get_model_root()
    # A fog ghost keeps the aim it was last seen with.
    if _turrets.has(socket_id) and is_instance_valid(body) and body.get_parent() == self:
        _pose_turret(socket_id, _turret_aim.get_yaw(socket_id), _turret_aim.get_pitch(socket_id))


## Sockets are relative to the entity, and a body may have an offset of its own.
func _pose_turret(socket_id: String, yaw: float, pitch: float) -> void:
    var socket := _turret_aim.get_socket(socket_id)
    _turrets[socket_id].transform = _entity_to_body() * socket.local_transform(yaw)
    if _barrels.has(socket_id):
        _barrels[socket_id].transform = socket.tilt(pitch)


func _entity_to_body() -> Transform3D:
    return (transform * get_model_root().transform).affine_inverse()


## An upgrade can bring the host other weapons, and with them another turret.
func _on_upgrades_changed() -> void:
    _turret_aim = get_parent().get_node_or_null("TurretComponent") as TurretComponent
    if _turret_aim and not _turret_aim.aim_changed.is_connected(_on_turret_aim_changed):
        _turret_aim.aim_changed.connect(_on_turret_aim_changed)
    _connect_charge()
    _upgrades_outdated = true
    refresh_visual()


## Called only while the body is no fog ghost, which must not show a new upgrade.
func _redraw_upgrades() -> void:
    if not _upgrades_outdated:
        return
    _upgrades_outdated = false
    for node: Node3D in _upgrade_nodes + _turrets.values():
        node.free()
    _upgrade_nodes.clear()
    _turrets.clear()
    _barrels.clear()
    for upgrade in _upgrade_host.get_upgrades():
        var node := UpgradeVisual.create(upgrade.art_data)
        _upgrade_nodes.append(node)
        get_model_root().add_child(node)
        _apply_team_color(node)
        ModelLights.cap_ranges(node)
    _add_turrets()


## A model that finishes loading while its entity is already fogged parents
## straight into the ghost depot so it never flashes live under fog. Units are
## exempt: their GLB tree stays hidden and the MultiMesh handles the freeze.
func _maybe_freeze_into_depot(instance: Node3D) -> void:
    if Engine.is_editor_hint():
        return
    if _eligible_for_instancing():
        return
    if not is_instance_valid(_entity_root):
        return
    var depot := GhostDepot.get_instance()
    if depot == null or depot.has_ghost(_entity_root):
        return
    if not GhostDepot.is_frozen_candidate(_entity_root):
        return
    (
        depot
        . reparent_in(
            _entity_root,
            instance,
            self,
            FogRenderer.ghost_anchor(_entity_root),
            false,
        )
    )
    # The clips are not part of the ghost. FogRenderer hides them with the entity, as
    # it does when the models were there from the start.
    if _entity_type == EntityData.EntityType.BUILDING:
        FogRenderer._sync_building(_entity_root)


## Unit-type entities render through the UnitMeshRenderer MultiMesh buckets
## instead of their GLB node tree. Registration is deferred so the entity is in
## the scene tree (register needs global_position and the autoload).
func _request_registration(instance: Node3D) -> void:
    if Engine.is_editor_hint():
        return
    if not _eligible_for_instancing():
        return
    # A placeholder has no model path and keeps rendering through its node tree.
    _instanced = not _resolved_model_path.is_empty()
    call_deferred("_register_with_renderer", instance)


func _eligible_for_instancing() -> bool:
    return StatsComponent.is_unit_type(_entity_type)


func _register_with_renderer(instance: Node3D) -> void:
    if not is_instance_valid(self) or _registered:
        return
    if not is_instance_valid(instance) or not is_instance_valid(_entity_root):
        return
    _registered = _register(instance)
    if not _registered:
        # The GLB tree stays visible: detached preview, map editor, full region.
        _instanced = false
        _apply_team_color(instance)
        return
    _connect_body_clips()
    var transport := _entity_root.get_node_or_null("TransportComponent") as TransportComponent
    if transport and transport.is_harvester():
        if not transport.cargo_changed.is_connected(_on_cargo_changed):
            transport.cargo_changed.connect(_on_cargo_changed.bind(transport))
        UnitMeshRenderer.set_load(_entity_root, transport.get_cargo_share())


func _on_cargo_changed(_total: float, _size: int, _type: String, hold: TransportComponent) -> void:
    UnitMeshRenderer.set_load(_entity_root, hold.get_cargo_share())


func _register(instance: Node3D) -> bool:
    var tree := get_tree()
    if tree == null:
        return false
    var renderer := tree.root.get_node_or_null("UnitMeshRenderer")
    if renderer == null:
        return false
    var model_offset := transform * instance.transform
    return (
        renderer
        . register(
            _entity_root,
            _resolved_model_path,
            instance,
            model_offset,
            _is_remappable,
            _collect_sockets(),
            _team_color(),
            art_data.body_clips() if art_data else ([] as Array[AnimClipData]),
        )
    )


## Draws a harvester with the model of its `EntityData.unloading_class`, or with its own
## again. False when it has no such model to show; it then keeps its own.
func show_unloading_body(on: bool) -> bool:
    var art := _unloading_art if on else art_data
    if art == null or not _registered:
        return false
    var path := _resolve_path(art.model_path)
    if not BatchLoader.is_loaded(path):
        return false
    var offset := transform * _model_root.transform
    return UnitMeshRenderer.set_body(
        _entity_root, path, offset, art.is_remappable, art.body_clips()
    )


## Drives the body clips from gameplay state. Connected after registration because
## the model may load late, while the unit is already on its way.
func _connect_body_clips() -> void:
    if art_data == null or art_data.body_clips().is_empty():
        return
    var movement := _entity_root.get_node_or_null("MovementController") as MovementController
    if movement and movement.is_flying_mover() and UnitMeshRenderer.has_takeoff_clip(_entity_root):
        if not movement.flight_progress_changed.is_connected(_on_flight_progress_changed):
            movement.flight_progress_changed.connect(_on_flight_progress_changed)
        _on_flight_progress_changed(movement.flight_progress)
    elif movement:
        if not movement.motion_changed.is_connected(_on_motion_changed):
            movement.motion_changed.connect(_on_motion_changed)
        _on_motion_changed(movement.is_in_motion())
    var combat := _entity_root.get_node_or_null("CombatComponent") as CombatComponent
    if combat and not combat.weapon_fired.is_connected(_on_weapon_fired):
        combat.weapon_fired.connect(_on_weapon_fired)
    if _health and not _health.health_zero.is_connected(_on_health_zero):
        _health.health_zero.connect(_on_health_zero)


func _on_flight_progress_changed(share: float) -> void:
    UnitMeshRenderer.pose_flight(_entity_root, share)


func _on_motion_changed(in_motion: bool) -> void:
    UnitMeshRenderer.play_clip(
        _entity_root, AnimClipData.Role.MOVE if in_motion else AnimClipData.Role.IDLE
    )


func _on_weapon_fired(_weapon: WeaponData, _target: Node3D) -> void:
    UnitMeshRenderer.play_clip(_entity_root, AnimClipData.Role.FIRE)


func _on_health_zero() -> void:
    # The corpse stays where the unit dies, and a flyer has no ground under it.
    var movement := _entity_root.get_node_or_null("MovementController") as MovementController
    if movement == null or not movement.is_flying_mover():
        UnitMeshRenderer.play_clip(_entity_root, AnimClipData.Role.DIE)


## Builds the renderer's socket descriptors: id, bucket key, mesh, pivot, and for a barrel
## that tilts its socket. A turret with such a barrel is two descriptors.
## A socket with a model_path bakes that model once per path; otherwise
## it uses a generated placeholder box keyed by size.
func _collect_sockets() -> Array:
    if art_data == null or art_data.sockets.is_empty():
        return []
    var result: Array = []
    for socket in art_data.sockets:
        if socket == null or socket.id.is_empty():
            continue
        var drawn := false
        if not socket.model_path.is_empty() and ResourceLoader.exists(socket.model_path):
            for part in TurretBarrel.parts_of(socket):
                var bake := ModelBaker.bake_model(socket.model_path, _is_remappable, [], part)
                var mesh := bake.get("mesh") as ArrayMesh
                if mesh == null:
                    continue
                drawn = true
                if mesh.get_surface_count() > 0 or part == TurretBarrel.Part.ALL:
                    var key := ModelBaker.bake_key(socket.model_path, [], part)
                    var tilts := part == TurretBarrel.Part.BARREL
                    result.append(_describe_socket(socket, key, mesh, tilts))
        if not drawn and socket.placeholder_size != Vector3.ZERO:
            var key := _placeholder_socket_key(socket.placeholder_size)
            var box := _placeholder_socket_mesh(socket.placeholder_size)
            result.append(_describe_socket(socket, key, box, socket.pitch_free))
    return result


func _describe_socket(socket: SocketData, key: String, mesh: ArrayMesh, tilts: bool) -> Dictionary:
    return {
        "id": socket.id,
        "key": key,
        "mesh": mesh,
        "pivot": socket.pivot,
        "tilting": socket if tilts else null,
    }


static func _placeholder_socket_key(size: Vector3) -> String:
    return "__socket:%.3f,%.3f,%.3f" % [size.x, size.y, size.z]


## Placeholder meshes are shared across every entity: the renderer buckets them
## by key and only keeps the first, so re-baking one per registration is waste.
static var _placeholder_meshes: Dictionary = {}


static func _placeholder_socket_mesh(size: Vector3) -> ArrayMesh:
    var cache_key := _placeholder_socket_key(size)
    if _placeholder_meshes.has(cache_key):
        return _placeholder_meshes[cache_key]
    var box := BoxMesh.new()
    box.size = size
    var arrays := box.surface_get_arrays(0)
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
    mesh.surface_set_material(0, TeamColor.placeholder_material())
    _placeholder_meshes[cache_key] = mesh
    return mesh


func _unregister_with_renderer() -> void:
    if not _registered:
        return
    _registered = false
    var tree := get_tree()
    if tree == null or not is_instance_valid(_entity_root):
        return
    var renderer := tree.root.get_node_or_null("UnitMeshRenderer")
    if renderer != null:
        renderer.unregister(_entity_root)


func _apply_material(node: Node, mat: StandardMaterial3D) -> void:
    if node is MeshInstance3D:
        node.set_surface_override_material(0, mat)
    for child in node.get_children():
        _apply_material(child, mat)


func _add_placeholder() -> void:
    var cell_size := 2.0
    var mesh := BoxMesh.new()
    if art_data and art_data.placeholder_size != Vector3.ZERO:
        mesh.size = art_data.placeholder_size
    else:
        mesh.size = Vector3(_foundation.x * cell_size, cell_size, _foundation.y * cell_size)
    var instance := MeshInstance3D.new()
    instance.mesh = mesh
    var half_y: float = mesh.size.y * 0.5
    instance.position = Vector3(0, half_y, 0)
    if _is_remappable:
        mesh.material = TeamColor.placeholder_material()
    else:
        var mat := StandardMaterial3D.new()
        mat.albedo_color = Color(0.4, 0.4, 0.4)
        instance.material_override = mat
    add_child(instance)
    instance.owner = get_tree().edited_scene_root if Engine.is_editor_hint() else owner
    _model_root = instance
    _apply_team_color(instance)
    _add_turrets()
    if Engine.is_editor_hint():
        return
    # Placeholders render through the node tree, not a baked MultiMesh: units
    # register with the renderer (fog freeze via slot -1), non-units freeze
    # into the ghost depot like their GLB counterparts.
    if _eligible_for_instancing():
        _request_registration(instance)
    else:
        _maybe_freeze_into_depot(instance)
    _build_clips()
    refresh_visual()
    _maybe_start_buildup()
    _sync_transition()


# --- Animation clips ---------------------------------------------------------


## Resolves an art path for the active theater id (see ArtData.resolve_art_path).
func _resolve_path(path: String) -> String:
    if art_data == null:
        return path
    return art_data.resolve_art_path(path, TerrainCatalog.get_active_theater_id())


## Instantiates and wires every authored clip once. Idempotent: clips are built
## after the base model (or placeholder) lands, whichever path runs first.
## Body clips are not built here: UnitMeshRenderer plays those. A clip with its own
## model on an instanced unit would render as a separate, un-instanced node.
func _build_clips() -> void:
    if _clips_built or art_data == null:
        return
    _clips_built = true
    for entry in art_data.animations:
        if entry == null or entry.is_body_clip() or entry.model_path.is_empty():
            continue
        var record := _instantiate_clip(entry, entry.model_path)
        if record.is_empty():
            continue
        record["anim_name"] = _configure_player(record.get("player"), entry)
        if (
            entry.role in AnimClipData.SHADED_ROLES
            and entry.buildup_shading != null
            and not record["anim_name"].is_empty()
        ):
            var is_sale := entry.role == AnimClipData.Role.SELL
            entry.buildup_shading.apply(record["node"], record["player"], is_sale)
        if entry.has_damaged_model():
            var damaged := _instantiate_clip(entry, entry.damaged_model_path)
            if not damaged.is_empty():
                record["damaged_node"] = damaged.get("node")
                (record["damaged_node"] as Node3D).visible = false
                # Its player has its turn first. When the intact clip ends and the next one
                # starts at once, the damaged one would get a frame more after it.
                move_child(record["damaged_node"], (record["node"] as Node).get_index())
                record["damaged_player"] = damaged.get("player")
                record["damaged_loads"] = damaged.get("loads")
                record["damaged_anim_name"] = _configure_player(damaged.get("player"), entry, true)
        var node: Node3D = record.get("node")
        if is_instance_valid(node):
            node.visible = _role_starts_visible(entry.role)
        _clips.append(record)
        _apply_clip_state(record)
        if _is_fixed_part(entry.role):
            _rest_at_first_frame(record.get("player"), record.get("anim_name", ""))
            _sync_damaged_clip(record)
        elif entry.role in [AnimClipData.Role.PRE_PRODUCTION, AnimClipData.Role.FILL]:
            _apply_pose(record)
    _sync_gate()


## Instantiates one clip scene as a child at its offset and finds its player.
## Returns {} when the scene cannot be loaded or instantiated.
func _instantiate_clip(entry: AnimClipData, raw_path: String) -> Dictionary:
    var path := _resolve_path(raw_path)
    var scene := _load_clip_scene(path)
    if scene == null:
        push_warning("ArtComponent: animation clip not found: %s" % path)
        return {}
    var node := scene.instantiate() as Node3D
    if node == null:
        push_warning("ArtComponent: animation clip is not a Node3D: %s" % path)
        return {}
    add_child(node)
    node.owner = get_tree().edited_scene_root if Engine.is_editor_hint() else owner
    node.position = entry.offset
    _apply_team_color(node)
    ModelLights.cap_ranges(node)
    var player := _find_animation_player(node)
    var loads: Array[LoadPart] = []
    if entry.role == AnimClipData.Role.PRE_PRODUCTION:
        loads = LoadPart.find_all(node)
    return {"entry": entry, "node": node, "player": player, "loads": loads}


## Playing time of a clip in seconds, or 0.0 when it cannot play (no such model or
## animation). Read from the resource, so it is the same on every machine,
## whether or not the clip is shown there.
static func clip_seconds(art: ArtData, entry: AnimClipData) -> float:
    if entry.speed_scale <= 0.0:
        return 0.0
    var path := art.resolve_art_path(entry.model_path, TerrainCatalog.get_active_theater_id())
    var key := "%s::%s" % [path, entry.clip_name]
    if not _clip_lengths.has(key):
        _clip_lengths[key] = _measure_clip(path, entry.clip_name)
    return _clip_lengths[key] / entry.speed_scale


static func _measure_clip(path: String, clip_name: String) -> float:
    var scene := _load_clip_scene(path)
    if scene == null:
        return 0.0
    var node := scene.instantiate()
    var player := _find_animation_player(node) if node is Node3D else null
    var anim_name := _resolve_clip_name(player, clip_name) if player else ""
    var length := player.get_animation(anim_name).length if not anim_name.is_empty() else 0.0
    node.free()
    return length


## Cached first. The synchronous load is the last resort: for a model that failed in
## the background, and for the length of a clip that nobody loaded ahead of time.
static func _load_clip_scene(path: String) -> PackedScene:
    var cached := BatchLoader.get_scene(path)
    if cached != null:
        return cached
    if not ResourceLoader.exists(path):
        return null
    return load(path) as PackedScene


static func _find_animation_player(node: Node) -> AnimationPlayer:
    if node is AnimationPlayer:
        return node as AnimationPlayer
    for child in node.get_children():
        var found := _find_animation_player(child)
        if found != null:
            return found
    return null


## Applies speed and loop to a clip player and returns the resolved animation
## name ("" when the player or the named animation is missing). With
## `fallback_first`, a missing named animation falls back to the player's first
## animation — the damaged variant is a separate GLB and may name its clip
## differently.
func _configure_player(
    player: AnimationPlayer, entry: AnimClipData, fallback_first := false
) -> String:
    if player == null:
        return ""
    _isolate_player_library(player)
    var anim_name := _resolve_clip_name(player, entry.clip_name)
    if anim_name.is_empty() and fallback_first:
        anim_name = _resolve_clip_name(player, "")
    player.speed_scale = entry.speed_scale
    if not anim_name.is_empty():
        var animation := player.get_animation(anim_name)
        if animation:
            var loop_mode := Animation.LOOP_LINEAR if _clip_loops(entry) else Animation.LOOP_NONE
            animation.loop_mode = loop_mode
    return anim_name


## Only ACTIVE clips loop; every other role is a one-shot lifecycle clip and
## must stop (BUILDUP needs animation_finished; DOOR must not cycle). The
## per-entry `loop` flag is honored for ACTIVE only.
func _clip_loops(entry: AnimClipData) -> bool:
    return entry.role == AnimClipData.Role.ACTIVE and entry.loop


## Duplicates every animation library on a clip player so per-instance loop
## edits never mutate the shared PackedScene handed out by the BatchLoader
## cache (all entities using a clip would otherwise share one Animation).
# ponytail: duplicates per clip instance; clips are small and few per entity.
func _isolate_player_library(player: AnimationPlayer) -> void:
    for lib_name in player.get_animation_library_list():
        var library := player.get_animation_library(lib_name)
        if library == null:
            continue
        player.remove_animation_library(lib_name)
        player.add_animation_library(lib_name, library.duplicate(true) as AnimationLibrary)


static func _resolve_clip_name(player: AnimationPlayer, clip_name: String) -> String:
    if not clip_name.is_empty():
        return clip_name if player.has_animation(clip_name) else ""
    var list := player.get_animation_list()
    return String(list[0]) if not list.is_empty() else ""


## Whether a clip is a part that is always there and rests on its first frame between two
## runs: a door, an arm, or the crane of a construction yard.
func _is_fixed_part(role: AnimClipData.Role) -> bool:
    if role == AnimClipData.Role.PRODUCTION:
        return _makes_buildings
    return role == AnimClipData.Role.DOOR or role == AnimClipData.Role.SPECIAL


## Fixed parts, ACTIVE, GATE, PRE_PRODUCTION and FILL clips are visible from the start (all
## but ACTIVE rest on their first frame); other one-shots stay hidden until triggered.
func _role_starts_visible(role: AnimClipData.Role) -> bool:
    return (
        _is_fixed_part(role)
        or (
            role
            in [
                AnimClipData.Role.ACTIVE,
                AnimClipData.Role.GATE,
                AnimClipData.Role.PRE_PRODUCTION,
                AnimClipData.Role.FILL,
            ]
        )
    )


## Applies the current power and damaged state to one clip record. ACTIVE clips
## swap to their damaged variant and play/pause, and stay hidden while a cover
## clip plays; one-shot clips only pause on a blackout (they are event-driven and
## never auto-resume). The cover clip keeps playing: pausing BUILDUP would leave
## the structure hidden for good.
## A factory goes on working during a blackout, so its door can start then. Only with
## `stops_offline`, for the blackout itself, does a one-shot clip pause.
func _apply_clip_state(record: Dictionary, stops_offline: bool = false) -> void:
    var entry: AnimClipData = record.get("entry")
    if entry == null:
        return
    var powered := _power_online or not entry.requires_power
    for key: String in ["node", "damaged_node"]:
        if is_instance_valid(record.get(key)):
            ModelLights.set_powered(record[key], powered)
    var is_shown := _cover.is_empty() and (_power_online or not entry.hidden_offline)
    if entry.is_state_clip():
        _show_variant(record, is_shown)
        if entry.role == AnimClipData.Role.CHARGE and not record.get("shown", false):
            _hide_clip(record)
        return
    if entry.role != AnimClipData.Role.ACTIVE:
        var one_shot: AnimationPlayer = record.get("player")
        if not _cover.is_empty() and not is_same(record, _cover):
            _hide_clip(record)
        elif _role_starts_visible(entry.role) or record.get("shown", false):
            _show_variant(record, true)
        if not powered and not is_same(record, _cover):
            if stops_offline and one_shot != null and one_shot.is_playing():
                # One that has just started shows its first frame, not the pose before it.
                one_shot.advance(0.0)
                one_shot.pause()
        elif powered and record.has("playing"):
            _set_player_running(one_shot, record["playing"], true)
        _sync_damaged_clip(record)
        return
    var use_damaged := _show_variant(record, is_shown)
    if (
        entry.start_after_buildup
        and not _cover.is_empty()
        and _cover["entry"].role == AnimClipData.Role.BUILDUP
    ):
        _rest_at_first_frame(record.get("player"), record.get("anim_name", ""))
        _rest_at_first_frame(record.get("damaged_player"), record.get("damaged_anim_name", ""))
        return
    _set_player_running(
        record.get("player"), record.get("anim_name", ""), powered and not use_damaged
    )
    _set_player_running(
        record.get("damaged_player"),
        record.get("damaged_anim_name", ""),
        powered and use_damaged,
    )


## Shows the intact or the damaged model of a clip, or hides both, and returns whether it
## is the damaged one.
func _show_variant(record: Dictionary, is_shown: bool) -> bool:
    var damaged_node: Node3D = record.get("damaged_node")
    var use_damaged := _is_damaged and is_instance_valid(damaged_node)
    var node: Node3D = record.get("node")
    if is_instance_valid(node):
        node.visible = is_shown and not use_damaged
    if is_instance_valid(damaged_node):
        damaged_node.visible = is_shown and use_damaged
    return use_damaged


## Holds a clip at its first frame. A never-played player shows
## the bind pose, which is not necessarily keyframe 0.
func _rest_at_first_frame(player: AnimationPlayer, anim_name: String) -> void:
    if player == null or anim_name.is_empty():
        return
    player.play(anim_name)
    player.seek(0.0, true)
    player.pause()


## Plays/pauses a clip player, resuming from the paused playhead on resume.
## (AnimationPlayer.pause() clears current_animation but keeps the position.)
func _set_player_running(player: AnimationPlayer, anim_name: String, running: bool) -> void:
    if player == null or anim_name.is_empty():
        return
    if running:
        if player.is_playing():
            return
        var position: float = 0.0
        if not player.assigned_animation.is_empty():
            position = player.current_animation_position
        player.play(anim_name)
        if position > 0.0:
            player.seek(position, true)
    elif player.is_playing():
        player.pause()


func _on_power_state_changed(is_online: bool) -> void:
    _power_online = is_online
    refresh_visual()
    for record in _clips:
        _apply_clip_state(record, true)


func _on_health_changed(_new_health: int, _old_health: int) -> void:
    if _health == null:
        return
    var damaged := _health.get_health_ratio() <= DAMAGED_HEALTH_THRESHOLD
    if damaged == _is_damaged:
        return
    _is_damaged = damaged
    refresh_visual()
    for record in _clips:
        _apply_clip_state(record)


# --- One-shot lifecycle clips ------------------------------------------------


func _on_exit_in_progress() -> void:
    _set_door_open(true)
    _play_role_once(AnimClipData.Role.PRODUCTION)


func _on_exit_completed() -> void:
    _set_door_open(false)
    rest_clip(AnimClipData.Role.PRODUCTION)


## The crane of a construction yard works once. It finishes that first when the next building
## is placed meanwhile. A yard that still unfolds leaves it at rest, or it would appear in
## the middle of its work.
func _on_building_delivered() -> void:
    if is_building_up():
        return
    for record in _clips:
        if record["entry"].role == AnimClipData.Role.PRODUCTION and record.has("playing"):
            return
    play_clip(AnimClipData.Role.PRODUCTION)


func _on_exit_unit_spawned(unit: Node3D) -> void:
    var door := _first_role(AnimClipData.Role.DOOR)
    # Under a door that is not closed yet, the clip goes on as well.
    var goes_on := clip_position(door.get("player"), door.get("anim_name", "")) > 0.0
    _play_role_once(AnimClipData.Role.UNDER_DOOR, goes_on)
    ExitClip.begin(unit, _entity_root, door)


## Where a player stands in its clip `anim_name`, playing or not. 0 before its first use.
static func clip_position(player: AnimationPlayer, anim_name: String) -> float:
    if player == null or anim_name.is_empty() or player.assigned_animation != anim_name:
        return 0.0
    return player.current_animation_position


## Plays a clip on from where it stands. At the end of a clip, play() starts it again, and
## play_backwards() does the same at its beginning; the matching `from_end` prevents both.
static func _play_on(player: AnimationPlayer, anim_name: String, forward: bool) -> void:
    var from_end := not forward
    if player.assigned_animation == anim_name:
        var length := player.get_animation(anim_name).length
        from_end = clip_position(player, anim_name) >= length
    player.play(anim_name, -1.0, 1.0 if forward else -1.0, from_end)


## DOOR clips are one mesh: forward opens, backward closes to the holding frame.
func _set_door_open(open: bool) -> void:
    for record in _clips:
        var entry: AnimClipData = record.get("entry")
        if entry == null or entry.role != AnimClipData.Role.DOOR:
            continue
        _show_variant(record, _cover.is_empty())
        var player: AnimationPlayer = record.get("player")
        var anim_name: String = record.get("anim_name", "")
        if player == null or anim_name.is_empty():
            continue
        player.speed_scale = entry.speed_scale
        _play_on(player, anim_name, open)
        _sync_damaged_clip(record)


## Puts the damaged model of a clip in PAIRED_ROLES where the intact one is and lets it run
## on in the same time, whatever the length of its own animation is. The intact one leads,
## also while it is hidden, so ExitClip and `clip_finished` do not depend on the damage.
## Without the animation of the intact one it holds its pose.
func _sync_damaged_clip(record: Dictionary) -> void:
    var player: AnimationPlayer = record.get("player")
    var damaged: AnimationPlayer = record.get("damaged_player")
    if player == null or damaged == null or player.assigned_animation.is_empty():
        return
    var role := (record["entry"] as AnimClipData).role
    if role not in AnimClipData.PAIRED_ROLES:
        return
    if not _is_fixed_part(role) and not record.get("shown", false):
        # At rest it is hidden and stopped, and a stopped player has no position.
        damaged.stop()
        return
    var animation := player.get_animation(player.assigned_animation)
    var damaged_name := String(player.assigned_animation)
    # A SPECIAL clip has several animations, so another name is another movement.
    if role != AnimClipData.Role.SPECIAL and damaged_name == record["anim_name"]:
        damaged_name = record["damaged_anim_name"]
    if not damaged.has_animation(damaged_name) or animation.length <= 0.0:
        damaged.pause()
        return
    # The first frame after play() does not move a clip. seek() below uses that frame up for
    # the damaged one, which would then run one frame ahead.
    if player.is_playing():
        player.advance(0.0)
    var damaged_animation := damaged.get_animation(damaged_name)
    damaged_animation.loop_mode = animation.loop_mode
    var stretch := damaged_animation.length / animation.length
    damaged.speed_scale = stretch
    var speed := player.get_playing_speed()
    # Without `from_end`, one that starts backward at its end would stop at once.
    damaged.play(damaged_name, -1.0, speed, speed < 0.0)
    damaged.seek(player.current_animation_position * stretch, true)
    if not player.is_playing():
        damaged.pause()


func _play_role_once(role: AnimClipData.Role, goes_on: bool = false) -> void:
    for record in _clips:
        var entry: AnimClipData = record.get("entry")
        if entry == null or entry.role != role:
            continue
        record["shown"] = true
        _show_variant(record, _cover.is_empty())
        var player: AnimationPlayer = record.get("player")
        var anim_name: String = record.get("anim_name", "")
        if player == null or anim_name.is_empty():
            continue
        if goes_on:
            _play_on(player, anim_name, true)
        else:
            player.play(anim_name)
        _sync_damaged_clip(record)


## Plays the BUILDUP clip once, hiding the base model and ACTIVE clips until it
## finishes. Called by BuildingManager on placement, where the structure is usable
## at once and the clip is only a visual. Map-loaded structures never call it, and
## a deploy plays the clip through its StructureTransitionComponent.
func play_buildup() -> void:
    _buildup_requested = true
    _maybe_start_buildup()


func _maybe_start_buildup() -> void:
    if not _buildup_requested or not _cover.is_empty() or not _clips_built:
        return
    var record := _first_role(AnimClipData.Role.BUILDUP)
    if record.is_empty():
        return
    _cover_with(record)
    var player: AnimationPlayer = record.get("player")
    var anim_name: String = record.get("anim_name", "")
    # Without forward speed the clip never finishes and would hide the structure.
    if player != null and not anim_name.is_empty() and player.speed_scale > 0.0:
        if not player.animation_finished.is_connected(_on_buildup_finished):
            player.animation_finished.connect(_on_buildup_finished, CONNECT_ONE_SHOT)
        player.play(anim_name)
    else:
        _finish_buildup()


func _on_buildup_finished(_anim_name: StringName) -> void:
    _finish_buildup()


func _finish_buildup() -> void:
    _buildup_requested = false
    _cover_with({})
    buildup_finished.emit()


## True while the BUILDUP or SELL clip stands in for the structure.
func is_building_up() -> bool:
    return not _cover.is_empty()


## Shows a clip in place of the body and every other clip; {} shows the structure
## again.
func _cover_with(record: Dictionary) -> void:
    if is_instance_valid(_cover.get("node")):
        _cover["node"].visible = false
    _cover = record
    if is_instance_valid(record.get("node")):
        record["node"].visible = true
    refresh_visual()
    for clip in _clips:
        _apply_clip_state(clip)


# --- Clips played by name ----------------------------------------------------


## Shows the clips of `role` and plays their animation `clip_name` from its start,
## once or in a loop. An empty name plays the animation the art names. Played once,
## it holds its last frame until the next play_clip() or rest_clip(), and
## `clip_finished` is emitted. False when the art has no such animation or has not
## loaded yet; nothing changes then and no signal follows, so do not wait for it.
## Gameplay must not wait for it in any case: a clip is only visual.
## Clips that gameplay state sets (AnimClipData.STATE_ROLES) are refused.
func play_clip(role: AnimClipData.Role, clip_name: String = "", loop: bool = false) -> bool:
    var plays := false
    if role in AnimClipData.STATE_ROLES:
        return plays
    for record in _clips:
        if record["entry"].role != role:
            continue
        var player: AnimationPlayer = record["player"]
        var anim_name: String = clip_name if not clip_name.is_empty() else record["anim_name"]
        if player == null or not player.has_animation(anim_name) or player.speed_scale <= 0.0:
            continue
        plays = true
        if not record.has("wired"):
            record["wired"] = true
            player.animation_finished.connect(_on_named_clip_finished.bind(record))
        player.get_animation(anim_name).loop_mode = (
            Animation.LOOP_LINEAR if loop else Animation.LOOP_NONE
        )
        # Keeping the pose avoids one frame of the bind pose in between.
        player.stop(true)
        player.play(anim_name)
        record["playing"] = anim_name
        record["requested"] = clip_name
        record["shown"] = true
        _apply_clip_state(record, true)
    return plays


## Ends what play_clip() started: a fixed part goes back to its first frame, any other
## clip is hidden.
func rest_clip(role: AnimClipData.Role) -> void:
    if role in AnimClipData.STATE_ROLES:
        return
    for record in _clips:
        if record["entry"].role == role:
            _rest(record)


func _rest(record: Dictionary) -> void:
    record.erase("playing")
    record["shown"] = false
    if record["player"]:
        record["player"].stop()
    if _role_starts_visible(record["entry"].role):
        _rest_at_first_frame(record["player"], record["anim_name"])
    else:
        _hide_clip(record)
    _sync_damaged_clip(record)


func _on_named_clip_finished(anim_name: StringName, record: Dictionary) -> void:
    # The player may also run for a door or a production exit.
    if record.get("playing", "") != String(anim_name):
        return
    record.erase("playing")
    if _makes_buildings and record["entry"].role == AnimClipData.Role.PRODUCTION:
        _rest(record)
    clip_finished.emit(record["entry"].role, record["requested"])


# --- Clips set by gameplay state ---------------------------------------------


## Holds every clip of `role` at a share of its length, from 0 (first frame) to 1 (last
## frame). Damaged models are posed along unseen, so a swap keeps the pose. `load_level`
## is how full a load in the clip is, from 0 to 1. Costs nothing while both stay the same.
func pose_clip(role: AnimClipData.Role, share: float, load_level: float = 1.0) -> void:
    var is_posed: bool = _poses.get(role, 0.0) == share
    if is_posed and _pose_loads.get(role, 1.0) == load_level:
        return
    _poses[role] = share
    _pose_loads[role] = load_level
    for record in _clips:
        if (record["entry"] as AnimClipData).role == role:
            _apply_pose(record, is_posed)


func _apply_pose(record: Dictionary, loads_only: bool = false) -> void:
    var role := (record["entry"] as AnimClipData).role
    var share: float = _poses.get(role, 0.0)
    var load_level: float = _pose_loads.get(role, 1.0)
    for prefix: String in ["", "damaged_"]:
        var player: AnimationPlayer = record.get(prefix + "player")
        var anim_name: String = record.get(prefix + "anim_name", "")
        if player == null or anim_name.is_empty():
            continue
        var loads: Array[LoadPart] = record.get(prefix + "loads", [] as Array[LoadPart])
        for part in loads:
            part.raise()
        if not loads_only:
            player.play(anim_name)
            player.seek(share * player.get_animation(anim_name).length, true)
            player.pause()
        for part in loads:
            part.sink(load_level)


## Seconds that the clip of `role` takes, or 0 when there is none on display: no such
## clip or animation, not loaded yet, or the structure unfolds or folds up.
func shown_clip_seconds(role: AnimClipData.Role) -> float:
    var record := _first_role(role)
    if record.is_empty() or not _cover.is_empty() or record["anim_name"].is_empty():
        return 0.0
    return clip_seconds(art_data, record["entry"])


## An upgrade can bring its host the CombatComponent.
func _connect_charge() -> void:
    var combat := get_parent().get_node_or_null("CombatComponent") as CombatComponent
    if combat and not combat.charge_started.is_connected(_on_charge_started):
        combat.charge_started.connect(_on_charge_started)
        combat.charge_ended.connect(_on_charge_ended)


## Fits the CHARGE clip to the time the weapon needs. The damaged model runs along unseen.
func _on_charge_started(_weapon: WeaponData, seconds: float) -> void:
    for record in _clips:
        if (record["entry"] as AnimClipData).role != AnimClipData.Role.CHARGE:
            continue
        for prefix: String in ["", "damaged_"]:
            var player: AnimationPlayer = record.get(prefix + "player")
            var anim_name: String = record.get(prefix + "anim_name", "")
            if player and not anim_name.is_empty() and seconds > 0.0:
                player.speed_scale = player.get_animation(anim_name).length / seconds
                player.stop()
                player.play(anim_name)
                player.seek(0.0, true)
        record["shown"] = true
        _apply_clip_state(record)


func _on_charge_ended(_weapon: WeaponData) -> void:
    for record in _clips:
        if (record["entry"] as AnimClipData).role == AnimClipData.Role.CHARGE:
            record["shown"] = false
            _hide_clip(record)


func _hide_clip(record: Dictionary) -> void:
    for key: String in ["node", "damaged_node"]:
        if is_instance_valid(record.get(key)):
            (record[key] as Node3D).visible = false


# --- Gate --------------------------------------------------------------------


## Moves the barrier with the gate, forward to open and backward to close. The
## damaged barrier moves along unseen, so a swap keeps the pose.
func _sync_gate() -> void:
    if _gate == null:
        return
    for record in _clips:
        if (record["entry"] as AnimClipData).role == AnimClipData.Role.GATE:
            _pose_gate(record.get("player"), record.get("anim_name", ""))
            _pose_gate(record.get("damaged_player"), record.get("damaged_anim_name", ""))


## Starts at the travelled share, because the models may finish loading late.
func _pose_gate(player: AnimationPlayer, anim_name: String) -> void:
    if player == null or anim_name.is_empty():
        return
    var length := player.get_animation(anim_name).length
    player.speed_scale = length / _gate.travel_seconds()
    if _gate.state == GateComponent.State.CLOSING:
        player.play_backwards(anim_name)
    else:
        player.play(anim_name)
    player.seek(_gate.progress() * length, true)
    if not _gate.is_travelling():
        player.pause()


# --- Structure transition ----------------------------------------------------


func _is_closing() -> bool:
    return _transition != null and _transition.phase == StructureTransitionComponent.Phase.CLOSING


## Shows the clip of the transition while the structure unfolds or folds up: BUILDUP,
## or SELL for a sale. Starts at the elapsed share of the transition, because the
## models may finish loading late.
func _sync_transition() -> void:
    if _transition == null or not _clips_built:
        return
    if not _transition.shows_clip():
        # The placement buildup is no transition and ends by itself.
        if not _buildup_requested and not _cover.is_empty():
            _cover_with({})
        return
    var record := _first_role(_transition.clip_role)
    var player: AnimationPlayer = record.get("player")
    if player == null:
        return
    # A sale can interrupt the placement buildup. Its end must not show the
    # structure again.
    _buildup_requested = false
    var buildup: AnimationPlayer = _first_role(AnimClipData.Role.BUILDUP).get("player")
    if buildup and buildup.animation_finished.is_connected(_on_buildup_finished):
        buildup.animation_finished.disconnect(_on_buildup_finished)
        buildup.stop()
    player.stop()
    _cover_with(record)
    var anim_name: String = record.get("anim_name", "")
    var length := player.get_animation(anim_name).length
    var position := _transition.progress() * length
    if _transition.plays_backward():
        player.play_backwards(anim_name)
        position = length - position
    else:
        player.play(anim_name)
    player.seek(position, true)


func _first_role(role: AnimClipData.Role) -> Dictionary:
    for record in _clips:
        var entry: AnimClipData = record.get("entry")
        if entry != null and entry.role == role:
            return record
    return {}
