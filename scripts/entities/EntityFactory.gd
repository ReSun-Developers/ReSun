extends Node

## EntityFactory autoload — creates entities from EntityData resources
## and dynamically adds components based on data properties.

## Emitted once per non-detached spawn, after the entity is inserted into the
## world. Consumers use it to register buildings (registry, prerequisites, death
## wiring) uniformly regardless of the placement source.
signal spawned(entity: Node3D, data: EntityData, player_id: int)

## Meta applied by `spawn(..., {detached: true})`. A detached entity renders in
## the scene but is excluded from every world registry and group.
const DETACHED_META: String = "detached"

const ENTITY_SCENE: PackedScene = preload("res://scenes/entities/Entity.tscn")
const STATS_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/StatsComponent.gd")
const HEALTH_COMPONENT_SCENE: PackedScene = preload("res://scenes/components/HealthComponent.tscn")
const HITBOX_COMPONENT_SCENE: PackedScene = preload("res://scenes/components/HitboxComponent.tscn")
const SELECT_COMPONENT_SCENE: PackedScene = preload("res://scenes/components/SelectComponent.tscn")
const COMBAT_COMPONENT_SCENE: PackedScene = preload("res://scenes/components/CombatComponent.tscn")
const MOVEMENT_CONTROLLER_SCENE: PackedScene = preload(
    "res://scenes/components/MovementController.tscn"
)
const ART_COMPONENT_SCENE: PackedScene = preload("res://scenes/components/ArtComponent.tscn")
const FOUNDATION_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/FoundationComponent.gd"
)
const POWER_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/PowerComponent.gd")
const RADAR_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/RadarComponent.gd")
const FACTORY_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/FactoryComponent.gd")
const EXIT_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/ExitComponent.gd")
const RALLY_POINT_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/RallyPointComponent.gd"
)
const TRANSPORT_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/TransportComponent.gd"
)
const PASSENGER_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/PassengerComponent.gd"
)
const CARRYALL_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/CarryallComponent.gd")
const SPECIAL_ABILITY_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/SpecialAbilityComponent.gd"
)
const RESOURCE_TREE_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/ResourceTreeComponent.gd"
)
const RESOURCE_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/ResourceComponent.gd")
const HARVEST_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/HarvestComponent.gd")
const DOCK_HOST_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/DockHostComponent.gd"
)
const DOCK_CLIENT_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/DockClientComponent.gd"
)

const FREE_UNIT_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/FreeUnitComponent.gd"
)
const DOCK_UNLOAD_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/DockUnloadComponent.gd"
)
const STORAGE_LEVEL_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/StorageLevelComponent.gd"
)
const DOCK_REPAIR_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/DockRepairComponent.gd"
)
const REPAIR_CLIENT_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/RepairClientComponent.gd"
)
const DEPLOY_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/DeployComponent.gd")
const STRUCTURE_TRANSITION_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/StructureTransitionComponent.gd"
)
const GATE_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/GateComponent.gd")
const ENERGY_BARRIER_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/EnergyBarrierComponent.gd"
)
const FENCE_POST_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/FencePostComponent.gd"
)
const ICE_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/IceComponent.gd")
const BRIDGE_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/BridgeComponent.gd")
const VOICE_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/VoiceComponent.gd")
const VISION_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/VisionComponent.gd")
const UPGRADE_HOST_COMPONENT_SCRIPT: GDScript = preload(
    "res://scripts/components/UpgradeHostComponent.gd"
)
const TURRET_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/TurretComponent.gd")
const GUARD_COMPONENT_SCRIPT: GDScript = preload("res://scripts/components/GuardComponent.gd")

## Id -> EntityData in effect: that of the game, or that of a match which changes some.
var _entity_cache: Dictionary = {}
## The entities of the game while a match has its own, else empty.
var _game_entities: Dictionary = {}
var _data_sets: Array[String] = []


func _ready() -> void:
    GameContext.game_changed.connect(_on_game_changed)
    _load_from_context()


## Registers entity data from the active game's layer roots. Pulled at _ready
## (boot-time game_changed fires before this autoload exists) and re-run on
## every runtime game switch.
func _load_from_context() -> void:
    reset_content()
    var def := GameContext.current
    if def == null:
        return
    for root in def.data_sets:
        register_data_set(root.trim_suffix("/") + "/entities/")
    RulesPatch.start_game(ModLoader.read_patches(def.id))


func _on_game_changed(_def: GameDefinition) -> void:
    _load_from_context()


## Clears all registered content. Called before every (re)registration.
func reset_content() -> void:
    _entity_cache.clear()
    _game_entities = {}
    _data_sets.clear()


func _on_entity_death(entity: Node3D, data: EntityData = null) -> void:
    if not is_instance_valid(entity):
        return
    var voice := entity.get_node_or_null("VoiceComponent") as VoiceComponent
    if (
        voice
        and voice.voice_data
        and not voice.voice_data.get_event(VoiceData.EVENT_DIE).is_empty()
    ):
        AudioManager.play_voice(voice.voice_data.id, VoiceData.EVENT_DIE)
    elif data and not data.sound_die.is_empty():
        AudioManager.play_random(data.sound_die.split(",", false), entity.global_position)
    TriggerEngine.notify_destroyed(
        TriggerEngine.house_for_entity(entity), String(data.id) if data else "", entity
    )
    GhostDepot.capture_entity(entity)
    entity.queue_free()


func register_data_set(path: String) -> void:
    if _data_sets.has(path):
        return
    _data_sets.append(path)
    _scan_directory(path)


func _scan_directory(path: String) -> void:
    var dir := DirAccess.open(path)
    if not dir:
        push_warning("EntityFactory: Cannot open directory: %s" % path)
        return
    dir.list_dir_begin()
    var file_name := dir.get_next()
    while file_name != "":
        var resource_path := file_name.trim_suffix(".remap")
        if resource_path.ends_with(".tres"):
            var full_path := path + resource_path
            var resource := load(full_path)
            if resource is EntityData:
                var entity_data := resource as EntityData
                _entity_cache[entity_data.id] = entity_data
        elif dir.current_is_dir() and not file_name.begins_with("."):
            _scan_directory(path + file_name + "/")
        file_name = dir.get_next()
    dir.list_dir_end()


func create_entity(entity_id: String, overrides: Dictionary = {}) -> Node3D:
    if not _entity_cache.has(entity_id):
        push_warning(LogText.clean("EntityFactory: Unknown entity id: %s" % entity_id))
        return null
    var data := _entity_cache[entity_id] as EntityData
    var errors := data.validate()
    for error in errors:
        push_warning(LogText.clean("EntityFactory: %s" % error))
    if not overrides.is_empty():
        data = data.duplicate() as EntityData
        for key in overrides:
            data.set(key, overrides[key])
    var entity := ENTITY_SCENE.instantiate() as Node3D
    _add_components(entity, data)
    _configure_components(entity, data)

    # Death cleanup — free entity when health reaches zero. Death audio
    # resolves entity data at play time.
    var health := entity.get_node_or_null("HealthComponent") as HealthComponent
    if health:
        health.health_zero.connect(func() -> void: _on_entity_death(entity, data))

    # Cell occupancy — all except OVERLAY, and TERRAIN without foundation.
    var etype := data.entity_type
    if etype != EntityData.EntityType.OVERLAY:
        if etype != EntityData.EntityType.TERRAIN or data.foundation != Vector2i(1, 1):
            entity.add_to_group("entities")

    # Selection — selectable (single-click) and drag_selectable (box-select).
    var is_unit := StatsComponent.is_unit_type(etype)
    if is_unit:
        if data.is_selectable:
            entity.add_to_group("selectable")
        if data.is_drag_selectable:
            entity.add_to_group("drag_selectable")
    elif etype == EntityData.EntityType.BUILDING:
        if data.is_selectable:
            entity.add_to_group("selectable")

    # Resource groups.
    if data.resource_category != "":
        entity.add_to_group("resources")
        _add_interact_hitbox(entity, data)
    if data.resource_spawner:
        entity.add_to_group("resource_trees")
    return entity


## Single insertion seam: assembles `entity_id` (reusing `create_entity`) and
## brings it into the world. Owns position and player assignment before tree
## entry, parenting, and the spawn event. Placement policy (cost, validation,
## flattening, build-up, map rotation/height, health overrides) stays with the
## caller.
##
## `placement` keys:
##   world_pos : Vector3  — set before `add_child` so occupancy derives the cell
##   player_id : int       — set before `add_child` so components cache it
##   parent    : Node      — defaults to the match world's entity container
##   detached  : bool      — render-only; excluded from registries and events
##   overrides : Dictionary — passed to `create_entity`
##   opening   : bool      — deployed: the structure is usable once it has unfolded
func spawn(entity_id: String, placement: Dictionary = {}) -> Node3D:
    var overrides: Dictionary = placement.get("overrides", {})
    var detached: bool = placement.get("detached", false)
    var entity := create_entity(entity_id, overrides)
    if not entity:
        return null

    if detached:
        entity.set_meta(DETACHED_META, true)
        for group in entity.get_groups():
            entity.remove_from_group(group)

    var player_id: int = placement.get("player_id", -1)
    if not detached and player_id >= 0:
        var stats := entity.get_node_or_null("StatsComponent") as StatsComponent
        if stats:
            stats.player_id = player_id

    if placement.get("opening", false):
        if StructureTransitionComponent.of(entity) == null:
            _attach_structure_transition(entity)
        StructureTransitionComponent.of(entity).begin_opening()

    entity.position = placement.get("world_pos", Vector3.ZERO)

    var parent: Node = placement.get("parent", null)
    if parent != null and not is_instance_valid(parent):
        parent = null
    if parent == null:
        parent = World.spawn_container(World.Bucket.ENTITIES)
    if parent == null:
        push_error(LogText.clean("EntityFactory.spawn: no scene root for %s" % entity_id))
        entity.free()
        return null
    parent.add_child(entity)

    if not detached:
        var data := _resolve_data(entity_id, overrides)
        _track_map_object(entity, data)
        spawned.emit(entity, data, player_id)
    return entity


## Tells the spatial hash of a tree, a rock, a bridge or another object that is neither a
## structure nor a resource. Nothing else knows on which cells they are.
func _track_map_object(entity: Node3D, data: EntityData) -> void:
    if data.entity_type not in [EntityData.EntityType.TERRAIN, EntityData.EntityType.OVERLAY]:
        return
    if not SpatialHash.instance or not entity.is_inside_tree():
        return
    # Tiberium is no obstacle, but a tiberium tree is.
    if data.resource_category != "" and not data.resource_spawner:
        return
    var cell := CellUtil.world_to_cell(entity.global_position)
    SpatialHash.instance.register_map_object(cell)
    entity.tree_exiting.connect(
        SpatialHash.instance.unregister_map_object.bind(cell), CONNECT_ONE_SHOT
    )


## EntityData as the entity was actually built: the cached resource, or — when
## overrides were applied — a duplicate with them set, mirroring `create_entity`.
func _resolve_data(entity_id: String, overrides: Dictionary) -> EntityData:
    var data := get_entity_data(entity_id)
    if data and not overrides.is_empty():
        data = data.duplicate() as EntityData
        for key in overrides:
            data.set(key, overrides[key])
    return data


func _add_components(entity: Node3D, data: EntityData) -> void:
    _add_stats_component(entity, data)
    if data.sensors:
        entity.add_to_group(DigComponent.SENSORS)
    _add_health_component(entity, data)
    if data.resource_category == "" and data.targetable:
        _add_hitbox_component(entity, data)
        _add_select_component(entity, data)
    _add_combat_component(entity, data)
    _add_guard_component(entity, data)
    _add_upgrade_host_component(entity, data)
    _add_turret_component(entity, data)
    _add_movement_controller(entity, data)
    _add_foundation_component(entity, data)
    _add_power_component(entity, data)
    _add_radar_component(entity, data)
    _add_factory_component(entity, data)
    _add_transport_component(entity, data)
    _add_passenger_component(entity, data)
    _add_carryall_component(entity, data)
    _add_special_ability_component(entity, data)
    _add_resource_tree_component(entity, data)
    _add_resource_component(entity, data)
    _add_harvest_component(entity, data)
    _add_dock_host_component(entity, data)
    _add_dock_client_component(entity, data)
    _add_dock_unload_component(entity, data)
    _add_storage_level_component(entity, data)
    _add_repair_components(entity, data)
    _add_free_unit_component(entity, data)
    _add_deploy_component(entity, data)
    _add_structure_transition_component(entity, data)
    _add_gate_component(entity, data)
    _add_fence_components(entity, data)
    _add_exit_component(entity, data)
    _add_voice_component(entity, data)
    _add_vision_component(entity, data)
    _add_rally_point_component(entity, data)
    _add_ice_component(entity, data)
    _add_bridge_component(entity, data)
    if not data.procedural_resource_visual:
        _add_art_component(entity, data)


func _add_stats_component(entity: Node3D, _data: EntityData) -> void:
    var component := Node.new()
    component.name = "StatsComponent"
    component.set_script(STATS_COMPONENT_SCRIPT)
    entity.add_child(component)
    component.owner = entity


func _add_health_component(entity: Node3D, data: EntityData) -> void:
    if data.strength > 0 and data.targetable:
        var component := HEALTH_COMPONENT_SCENE.instantiate()
        component.name = "HealthComponent"
        entity.add_child(component)
        component.owner = entity


func _add_hitbox_component(entity: Node3D, data: EntityData) -> void:
    var component := HITBOX_COMPONENT_SCENE.instantiate()
    component.name = "HitboxComponent"
    var health := entity.get_node_or_null("HealthComponent")
    if health:
        component.health_component = health
    if data.hitbox_size != Vector3.ZERO:
        component.size = data.hitbox_size
    match data.entity_type:
        EntityData.EntityType.INFANTRY, EntityData.EntityType.VEHICLE:
            component.collision_layer = HitboxComponent.LAYER_HITBOX_GROUND
        EntityData.EntityType.AIRCRAFT:
            component.collision_layer = HitboxComponent.LAYER_HITBOX_AIR
        EntityData.EntityType.BUILDING:
            component.collision_layer = HitboxComponent.LAYER_HITBOX_BUILDING
        _:
            component.collision_layer = HitboxComponent.LAYER_HITBOX_GROUND
    component.collision_mask = HitboxComponent.LAYER_PROJECTILE
    entity.add_child(component)
    component.owner = entity


func _add_select_component(entity: Node3D, data: EntityData) -> void:
    var etype := data.entity_type
    if etype != EntityData.EntityType.TERRAIN and etype != EntityData.EntityType.OVERLAY:
        var component := SELECT_COMPONENT_SCENE.instantiate()
        component.name = "SelectComponent"
        match data.entity_type:
            EntityData.EntityType.INFANTRY:
                component.select_box_type = 0
                component.selection_size = Vector3(1.0, 1.0, 1.0)
                component.outline_2d_size = Vector2(1.0, 1.5)
                component.vertical_offset = 0.25
            EntityData.EntityType.VEHICLE, EntityData.EntityType.AIRCRAFT:
                component.select_box_type = 1
            EntityData.EntityType.BUILDING:
                component.select_box_type = 2
                var cell_size := 2.0
                var w := data.foundation.x * cell_size
                var d := data.foundation.y * cell_size
                component.selection_size = Vector3(w, 0.01, d)
                component.outline_size = Vector3(w, data.height, d)
        component.is_selectable = data.is_selectable
        component.is_drag_selectable = data.is_drag_selectable
        var health := entity.get_node_or_null("HealthComponent")
        if health:
            component.health_component = health
        entity.add_child(component)
        component.owner = entity


func _add_combat_component(entity: Node3D, data: EntityData) -> void:
    if not data.weapons.is_empty():
        var component := COMBAT_COMPONENT_SCENE.instantiate()
        component.name = "CombatComponent"
        entity.add_child(component)
        component.owner = entity


func _add_guard_component(entity: Node3D, data: EntityData) -> void:
    if data.weapons.is_empty():
        return
    var component := Node.new()
    component.name = "GuardComponent"
    component.set_script(GUARD_COMPONENT_SCRIPT)
    entity.add_child(component)
    component.owner = entity


func _add_upgrade_host_component(entity: Node3D, data: EntityData) -> void:
    if data.upgrade_slots <= 0:
        return
    var component := Node.new()
    component.name = UpgradeHostComponent.COMPONENT_NAME
    component.set_script(UPGRADE_HOST_COMPONENT_SCRIPT)
    entity.add_child(component)
    component.owner = entity


## Gives `entity` the weapons, sockets and guard stance of `data` in place of those
## it has. Used when a building upgrade arms its host.
func replace_weapons(entity: Node3D, data: EntityData) -> void:
    var names: Array[String] = ["CombatComponent", "GuardComponent", "TurretComponent"]
    for component_name in names:
        var old := entity.get_node_or_null(component_name)
        if old:
            entity.remove_child(old)
            old.queue_free()
    _add_combat_component(entity, data)
    _add_guard_component(entity, data)
    _add_turret_component(entity, data)
    for component_name in names:
        var added := entity.get_node_or_null(component_name)
        if added and added.has_method("configure"):
            added.configure(data)


func _add_turret_component(entity: Node3D, data: EntityData) -> void:
    if data.art_data and not data.art_data.sockets.is_empty():
        var component := Node3D.new()
        component.name = "TurretComponent"
        component.set_script(TURRET_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_movement_controller(entity: Node3D, data: EntityData) -> void:
    if data.speed > 0.0:
        var component := MOVEMENT_CONTROLLER_SCENE.instantiate()
        component.name = "MovementController"
        entity.add_child(component)
        component.owner = entity
        var rules: GlobalRules = GlobalRules.get_current()
        var mover: Locomotor = rules.get_locomotor(data.locomotor) if rules else null
        if mover and mover.is_subterranean:
            var dig: DigComponent = DigComponent.new()
            dig.name = "DigComponent"
            entity.add_child(dig)
            dig.owner = entity


func _add_foundation_component(entity: Node3D, data: EntityData) -> void:
    var solid_building := data.entity_type == EntityData.EntityType.BUILDING and data.blocks_cells
    if solid_building or data.foundation != Vector2i(1, 1):
        var component := Node.new()
        component.name = "FoundationComponent"
        component.set_script(FOUNDATION_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_power_component(entity: Node3D, data: EntityData) -> void:
    if data.power != 0 or data.powered or data.upgrade_slots > 0:
        var component := Node.new()
        component.name = "PowerComponent"
        component.set_script(POWER_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_radar_component(entity: Node3D, data: EntityData) -> void:
    if data.radar:
        var component := Node.new()
        component.name = "RadarComponent"
        component.set_script(RADAR_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_factory_component(entity: Node3D, data: EntityData) -> void:
    if not data.buildable_queue.is_empty():
        var component := Node.new()
        component.name = "FactoryComponent"
        component.set_script(FACTORY_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_exit_component(entity: Node3D, data: EntityData) -> void:
    if data.exit_offset != Vector3.ZERO or data.spawn_offset != Vector3.ZERO:
        var component := Node.new()
        component.name = "ExitComponent"
        component.set_script(EXIT_COMPONENT_SCRIPT)
        component.spawn_offset = data.spawn_offset
        component.exit_offset = data.exit_offset
        component.exit_facing = data.exit_facing
        component.exit_delay = data.exit_delay
        entity.add_child(component)
        component.owner = entity


func _add_rally_point_component(entity: Node3D, data: EntityData) -> void:
    if data.has_rally_point:
        var component := Node.new()
        component.name = "RallyPointComponent"
        component.set_script(RALLY_POINT_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_voice_component(entity: Node3D, data: EntityData) -> void:
    if data.voice_data:
        var component := Node.new()
        component.name = "VoiceComponent"
        component.set_script(VOICE_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_vision_component(entity: Node3D, data: EntityData) -> void:
    var etype := data.entity_type
    var is_player_owned := (
        StatsComponent.is_unit_type(etype) or etype == EntityData.EntityType.BUILDING
    )
    if data.sight > 0 and is_player_owned:
        var component := Node.new()
        component.name = "VisionComponent"
        component.set_script(VISION_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_transport_component(entity: Node3D, data: EntityData) -> void:
    if data.passengers > 0 or data.harvester:
        var component := Node.new()
        component.name = "TransportComponent"
        component.set_script(TRANSPORT_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_passenger_component(entity: Node3D, data: EntityData) -> void:
    if data.entity_type == EntityData.EntityType.INFANTRY:
        var component := Node.new()
        component.name = "PassengerComponent"
        component.set_script(PASSENGER_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_carryall_component(entity: Node3D, data: EntityData) -> void:
    if data.carryall:
        var component := Node.new()
        component.name = "CarryallComponent"
        component.set_script(CARRYALL_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_special_ability_component(entity: Node3D, data: EntityData) -> void:
    if data.has_special_abilities():
        var component := Node.new()
        component.name = "SpecialAbilityComponent"
        component.set_script(SPECIAL_ABILITY_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_art_component(entity: Node3D, _data: EntityData) -> void:
    var component := ART_COMPONENT_SCENE.instantiate()
    component.name = "ArtComponent"
    entity.add_child(component)
    component.owner = entity


func _wire_components(entity: Node3D) -> void:
    var health_component := entity.get_node_or_null("HealthComponent")
    if health_component:
        var hitbox_component := entity.get_node_or_null("HitboxComponent")
        if hitbox_component and hitbox_component.has_method("set"):
            if "health_component" in hitbox_component:
                hitbox_component.health_component = health_component
        var select_component := entity.get_node_or_null("SelectComponent")
        if select_component and select_component.has_method("set"):
            if "health_component" in select_component:
                select_component.health_component = health_component


func _configure_components(entity: Node3D, data: EntityData) -> void:
    # Validate then configure each component independently, so a warning (or bad
    # data) on one component does not stop the others from being configured.
    for child in entity.get_children():
        if child.has_method("validate"):
            for warning in child.validate(data):
                # Messages already self-identify (e.g. "FactoryComponent: ...").
                push_warning(LogText.clean(warning))
        if child.has_method("configure"):
            child.configure(data)


func get_entity_data(entity_id: String) -> EntityData:
    return _entity_cache.get(entity_id)


## Every entity type in effect by its id. Read only.
func get_entities() -> Dictionary:
    return _entity_cache


## Replaces all entity types until the next game is loaded. Used by RulesPatch.
func set_game_entities(entities: Dictionary) -> void:
    _entity_cache = entities


## Replaces all entity types until this is called with an empty dictionary, which puts those of
## the game back. Used by RulesPatch.
func set_match_entities(entities: Dictionary) -> void:
    if not _game_entities.is_empty():
        _entity_cache = _game_entities
        _game_entities = {}
    if not entities.is_empty():
        _game_entities = _entity_cache
        _entity_cache = entities


func get_all_by_type(entity_type: EntityData.EntityType) -> Array[EntityData]:
    var result: Array[EntityData] = []
    for data in _entity_cache.values():
        if data.entity_type == entity_type:
            result.append(data)
    return result


## Primary resource-tree spawner: the first id-ordered spawner whose spawned
## entity is a typed non-spawner in the active game's primary resource category.
func get_primary_resource_tree_entity() -> EntityData:
    var category := _primary_resource_category()
    if category.is_empty():
        return null
    for id in _sorted_entity_ids():
        var data: EntityData = _entity_cache[id]
        if data.id.is_empty() or not data.resource_spawner:
            continue
        var spawned: EntityData = _entity_cache.get(data.spawned_entity_id) as EntityData
        if _is_primary_resource_entity(spawned, category):
            return data
    return null


## Primary harvestable resource entity: the primary tree's spawned entity, else
## the first id-ordered typed non-spawner in the primary resource category.
func get_primary_resource_entity() -> EntityData:
    var tree := get_primary_resource_tree_entity()
    if tree:
        return _entity_cache.get(tree.spawned_entity_id) as EntityData
    var category := _primary_resource_category()
    if category.is_empty():
        return null
    for id in _sorted_entity_ids():
        var data: EntityData = _entity_cache[id]
        if _is_primary_resource_entity(data, category):
            return data
    return null


func _primary_resource_category() -> String:
    var rules := get_global_rules()
    return rules.primary_resource_category if rules else ""


func _is_primary_resource_entity(data: EntityData, category: String) -> bool:
    return (
        data != null
        and not data.id.is_empty()
        and not data.resource_spawner
        and data.resource_category == category
        and not data.resource_type_id.is_empty()
    )


func _sorted_entity_ids() -> Array:
    var ids: Array = _entity_cache.keys()
    ids.sort()
    return ids


func get_global_rules() -> GlobalRules:
    return GameContext.rules


## Replaces the rules in effect for everybody until the game is switched or
## unloaded — used by tests to inject controlled rules.
func set_global_rules(rules: GlobalRules) -> void:
    GameContext.rules = rules


func _add_resource_tree_component(entity: Node3D, data: EntityData) -> void:
    if data.resource_spawner:
        var component := Node.new()
        component.name = "ResourceTreeComponent"
        component.set_script(RESOURCE_TREE_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_resource_component(entity: Node3D, data: EntityData) -> void:
    # Spawners are not harvestable nodes: a ResourceComponent would register the
    # spawner's root cell as a resource and draw crystals on it (#168).
    if data.resource_category != "" and not data.resource_spawner:
        var component := Node.new()
        component.name = "ResourceComponent"
        component.set_script(RESOURCE_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_harvest_component(entity: Node3D, data: EntityData) -> void:
    if data.harvester:
        var component := Node.new()
        component.name = "HarvestComponent"
        component.set_script(HARVEST_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_dock_host_component(entity: Node3D, data: EntityData) -> void:
    if data.dock_position != Vector3.ZERO:
        var component := Node.new()
        component.name = "DockHostComponent"
        component.set_script(DOCK_HOST_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_dock_client_component(entity: Node3D, data: EntityData) -> void:
    if not data.dock.is_empty() or _uses_depot(data):
        var component := Node.new()
        component.name = "DockClientComponent"
        component.set_script(DOCK_CLIENT_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_dock_unload_component(entity: Node3D, data: EntityData) -> void:
    if data.dock_unload:
        var component := Node.new()
        component.name = "DockUnloadComponent"
        component.set_script(DOCK_UNLOAD_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_storage_level_component(entity: Node3D, data: EntityData) -> void:
    if data.art_data and data.art_data.first_clip(AnimClipData.Role.FILL):
        var component := Node.new()
        component.name = "StorageLevelComponent"
        component.set_script(STORAGE_LEVEL_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


## Vehicles and aircraft can go to a service depot; infantry cannot.
func _uses_depot(data: EntityData) -> bool:
    return data.entity_type in [EntityData.EntityType.VEHICLE, EntityData.EntityType.AIRCRAFT]


func _add_repair_components(entity: Node3D, data: EntityData) -> void:
    if data.unit_repair:
        var host := Node.new()
        host.name = "DockRepairComponent"
        host.set_script(DOCK_REPAIR_COMPONENT_SCRIPT)
        entity.add_child(host)
        host.owner = entity
    if _uses_depot(data):
        var client := Node.new()
        client.name = "RepairClientComponent"
        client.set_script(REPAIR_CLIENT_COMPONENT_SCRIPT)
        entity.add_child(client)
        client.owner = entity


func _add_free_unit_component(entity: Node3D, data: EntityData) -> void:
    if not data.free_unit.is_empty():
        var component := Node.new()
        component.name = "FreeUnitComponent"
        component.set_script(FREE_UNIT_COMPONENT_SCRIPT)
        component.free_unit_id = data.free_unit
        entity.add_child(component)
        component.owner = entity


func _add_deploy_component(entity: Node3D, data: EntityData) -> void:
    if not data.deploys_into.is_empty() or not data.undeploys_into.is_empty():
        var component := Node.new()
        component.name = "DeployComponent"
        component.set_script(DEPLOY_COMPONENT_SCRIPT)
        entity.add_child(component)
        component.owner = entity


func _add_structure_transition_component(entity: Node3D, data: EntityData) -> void:
    if data.entity_type != EntityData.EntityType.BUILDING or data.art_data == null:
        return
    if (
        data.art_data.first_clip(AnimClipData.Role.BUILDUP)
        or data.art_data.first_clip(AnimClipData.Role.SELL)
    ):
        _attach_structure_transition(entity)


func _attach_structure_transition(entity: Node3D) -> void:
    var component := Node.new()
    component.name = StructureTransitionComponent.COMPONENT_NAME
    component.set_script(STRUCTURE_TRANSITION_COMPONENT_SCRIPT)
    entity.add_child(component)
    component.owner = entity


func _add_gate_component(entity: Node3D, data: EntityData) -> void:
    if not data.gate or data.entity_type != EntityData.EntityType.BUILDING:
        return
    var component := Node.new()
    component.name = "GateComponent"
    component.set_script(GATE_COMPONENT_SCRIPT)
    entity.add_child(component)
    component.owner = entity


func _add_fence_components(entity: Node3D, data: EntityData) -> void:
    if data.entity_type != EntityData.EntityType.BUILDING:
        return
    if data.energy_barrier:
        var barrier := Node.new()
        barrier.name = EnergyBarrierComponent.COMPONENT_NAME
        barrier.set_script(ENERGY_BARRIER_COMPONENT_SCRIPT)
        entity.add_child(barrier)
        barrier.owner = entity
    if not data.fence_section.is_empty():
        var post := Node.new()
        post.name = FencePostComponent.COMPONENT_NAME
        post.set_script(FENCE_POST_COMPONENT_SCRIPT)
        entity.add_child(post)
        post.owner = entity


## Breakable surface entities (data.breakable_surface), gated by the game's
## `breakable_ice` feature.
func _add_ice_component(entity: Node3D, data: EntityData) -> void:
    if data.entity_type != EntityData.EntityType.TERRAIN:
        return
    if not data.breakable_surface:
        return
    if not GameContext.has_feature("breakable_ice"):
        return
    var component := Node.new()
    component.name = "IceComponent"
    component.set_script(ICE_COMPONENT_SCRIPT)
    entity.add_child(component)
    component.owner = entity
    entity.add_to_group("ice")


## Walkable bridge deck overlays (data.bridge_kind != NONE). Joins "bridge" so
## SpatialHash keys the covered cell; the OVERLAY guard above keeps it out of
## "entities", so a bridge never blocks occupancy.
func _add_bridge_component(entity: Node3D, data: EntityData) -> void:
    if data.bridge_kind == EntityData.BridgeKind.NONE:
        return
    var component := Node.new()
    component.name = "BridgeComponent"
    component.set_script(BRIDGE_COMPONENT_SCRIPT)
    entity.add_child(component)
    component.owner = entity
    entity.add_to_group("bridge")
    # A shared piece id keeps the cells of one span addressed as a unit. Applied
    # after the component is added; `_configure_components` runs later and never
    # touches `piece_id`, so the id survives configuration.
    if data.bridge_piece_id != "":
        component.assign_piece_id(data.bridge_piece_id)


func _add_interact_hitbox(entity: Node3D, data: EntityData) -> void:
    var component := HITBOX_COMPONENT_SCENE.instantiate()
    component.name = "HitboxComponent"
    component.collision_layer = 1 << 16  # layer 17 — interaction (resource, dock)
    component.collision_mask = 0
    # Overlays (tiberium, riparius) sit on the terrain as flat ground patches:
    # a full-cell slab keeps clicks on the cell resolving to it, while a
    # full-height cube steals angled raycasts aimed at neighboring cells.
    # Terrain trees keep the tall cube so their canopy stays clickable.
    var hit_height := (
        CellUtil.CELL_SIZE if data.entity_type == EntityData.EntityType.TERRAIN else 0.01
    )
    component.size = Vector3(CellUtil.CELL_SIZE, hit_height, CellUtil.CELL_SIZE)
    entity.add_child(component)
    component.owner = entity
