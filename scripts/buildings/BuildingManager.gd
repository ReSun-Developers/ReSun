extends Node

signal build_mode_changed(is_active: bool, player_id: int)
signal building_placed(building: Node3D, entity_data: EntityData)
signal building_sold(building: Node3D, entity_data: EntityData)
signal building_repaired(building: Node3D, entity_data: EntityData)
signal building_destroyed(building: Node3D, entity_data: EntityData)
signal building_switched(building: Node3D, is_on: bool)

var is_build_mode: bool = false
var current_building_type: EntityData = null
var _buildings: Array[Dictionary] = []
var exiting_build_mode: bool = false

var building_types: Array[EntityData] = []

var _preview: Node3D = null
var _building_preview: Node3D = null
var _grid_overlay: PlacementGridOverlay = null
## Cell -> the preview of a fence section that the previewed post would get there.
var _section_previews: Dictionary[Vector2i, Node3D] = {}


func _ready() -> void:
    _load_building_types()
    _create_preview()
    EntityFactory.spawned.connect(_on_entity_spawned)


## Single registration path for every building that enters the world, regardless
## of source (build mode, map load, deploy). Driven by the spawn seam so
## map-loaded and deployed buildings register identically to runtime placements.
func _on_entity_spawned(entity: Node3D, data: EntityData, player_id: int) -> void:
    if data == null or data.entity_type != EntityData.EntityType.BUILDING:
        return
    if data.is_fence_section():
        return
    _register_building_entity(entity, data, player_id)


func _register_building_entity(entity: Node3D, data: EntityData, player_id: int) -> void:
    var fc := entity.get_node_or_null("FoundationComponent") as FoundationComponent
    var foundation: Vector2i = fc.foundation if fc else data.foundation
    var bib: Array[Vector2i] = fc.bib_cells if fc else data.bib_cells
    var origin := CellUtil.world_to_cell_origin(entity.global_position, foundation)
    var cells := FoundationComponent.occupied_cells(foundation, bib, origin)
    (
        _buildings
        . append(
            {
                "node": entity,
                "type": data,
                "origin": origin,
                "cells": cells,
                "player_id": player_id,
            }
        )
    )
    if player_id >= 0:
        var opening := StructureTransitionComponent.opening_of(entity)
        if opening:
            opening.opened.connect(_on_structure_opened.bind(entity), CONNECT_ONE_SHOT)
        else:
            PrerequisiteSystem.register_building(player_id, data)
    var health := entity.get_node_or_null("HealthComponent") as HealthComponent
    if health:
        var on_death := _on_building_destroyed.bind(entity)
        if not health.health_zero.is_connected(on_death):
            health.health_zero.connect(on_death)


func _on_structure_opened(building_node: Node3D) -> void:
    var idx := _find_building_index(building_node)
    if idx < 0:
        return
    var entry: Dictionary = _buildings[idx]
    PrerequisiteSystem.register_building(_building_owner(building_node, entry), entry["type"])


## Clears the per-match building registry. Called before a new match's map loads
## so a previous match's buildings do not accumulate on top of the new set.
func clear_registry() -> void:
    _buildings.clear()


func _load_building_types() -> void:
    var all_buildings := EntityFactory.get_all_by_type(EntityData.EntityType.BUILDING)
    for data in all_buildings:
        if data.buildable:
            building_types.append(data)


func _process(_delta: float) -> void:
    if Engine.is_editor_hint():
        return

    if not is_build_mode:
        return

    _update_preview_position()


## Commit and cancel are event-driven. The click that armed build mode was a cameo
## Button press consumed as GUI input, so it never reaches this handler — no
## skip-frame counter is needed. Repositioning stays in `_process` (camera pans
## emit no motion events).
func _unhandled_input(event: InputEvent) -> void:
    if not is_build_mode:
        return

    if event.is_action_pressed("select_entity"):
        # The gameplay minimap owns its own clicks; do not place through it.
        if not UIUtil.is_mouse_over_minimap():
            _try_place_building(get_viewport().get_mouse_position())
        get_viewport().set_input_as_handled()
    elif event.is_action_pressed("deselect_entity") or event.is_action_pressed("ui_cancel"):
        exit_build_mode()
        get_viewport().set_input_as_handled()


func enter_build_mode(building_type: EntityData) -> void:
    if is_build_mode and current_building_type == building_type:
        exit_build_mode()
        return

    current_building_type = building_type
    is_build_mode = true
    exiting_build_mode = false
    # Re-set white even when the overlay survives a type switch mid-session —
    # _ensure_grid_overlay only populates it on creation.
    _ensure_grid_overlay()
    _grid_overlay.set_extra_cells([])
    _grid_overlay.set_white_cells(_white_cells_in_bounds(building_type))
    _create_building_preview()
    _show_preview(true)
    build_mode_changed.emit(true, PlayerManager.get_local_player_id())


func exit_build_mode() -> void:
    is_build_mode = false
    current_building_type = null
    _show_preview(false)
    # Free preview building so its collision shapes leave the physics space
    for child in _preview.get_children():
        child.queue_free()
    _building_preview = null
    _section_previews.clear()
    _grid_overlay = null
    build_mode_changed.emit(false, PlayerManager.get_local_player_id())


## The place-anywhere cheat bypasses placement validity only (bounds-only in
## can_place); the charge still applies unless the item was production-paid.
func _place_anywhere_active() -> bool:
    return Cheats.place_anywhere


func can_place(building_type: EntityData, origin_cell: Vector2i) -> bool:
    # An upgrade cannot stand on its own, so no cheat places it without a host.
    if building_type.is_upgrade():
        return not _upgrade_host_entry(building_type, origin_cell).is_empty()

    if building_type.is_terrain_modifier():
        return not _changeable_cells(building_type, origin_cell).is_empty()

    # Cheat mode: place anywhere (skip cell checks, keep bounds check)
    if _place_anywhere_active():
        return _is_in_bounds(origin_cell)

    # Bounds and play area — BuildingManager-only knowledge
    for cell in FoundationComponent.footprint_cells(building_type.foundation, origin_cell):
        if not _is_in_bounds(cell) or not _is_in_play_area(cell):
            return false

    # Cell availability + terrain height variation — canonical footprint check
    var is_free := _is_cell_free.bind(building_type)
    if not FoundationComponent.footprint_buildable(building_type.foundation, origin_cell, is_free):
        return false

    # Adjacency requirement (EntityData.adjacent) — needs the building registry
    return _is_adjacency_satisfied(building_type, origin_cell)


## Buildings with `adjacent > 0` must be placed within `adjacent` empty cells
## (Chebyshev gap) of an existing friendly building footprint, i.e. some
## footprint cell within Chebyshev `adjacent + 1` of a friendly cell. Touching
## always qualifies. `adjacent <= 0` = no requirement. Expressed as a set
## dilation so the white overlay shares the same primitive (#352).
func _is_adjacency_satisfied(building_type: EntityData, origin_cell: Vector2i) -> bool:
    var max_gap := building_type.adjacent
    if max_gap <= 0:
        return true
    var reach_radius := max_gap + 1
    var reach := _dilate_cells(_friendly_building_cells(), reach_radius, reach_radius)
    for fc in FoundationComponent.footprint_cells(building_type.foundation, origin_cell):
        if reach.has(fc):
            return true
    return false


## Foundation cells of every friendly (local-player) building in the registry.
## Deployed vehicles are left out: they give no build radius.
## Uses the full foundation rect (origin + EntityData.foundation), not the
## stored non-bib cells: bib cells are part of the footprint and must dilate
## adjacency/white exactly like regular foundation cells (#352 follow-up).
func _friendly_building_cells() -> Array[Vector2i]:
    var pid := PlayerManager.get_local_player_id()
    var cells: Array[Vector2i] = []
    for entry in _buildings:
        var node := entry.get("node") as Node3D
        if not is_instance_valid(node):
            continue
        var stats := node.get_node_or_null("StatsComponent") as StatsComponent
        if not stats or stats.player_id != pid:
            continue
        var data := entry.get("type") as EntityData
        if data and data.is_deployed_vehicle():
            continue
        var origin: Vector2i = entry.get("origin", Vector2i.ZERO)
        if data:
            for cell in FoundationComponent.footprint_cells(data.foundation, origin):
                cells.append(cell)
        else:
            for cell in entry.get("cells", []) as Array:
                cells.append(cell)
    return cells


## Exact per-cell dilation of a cell set by per-axis radii (equal radii give
## the Chebyshev disk). Per-cell rather than bounding-box so concave cell sets
## (bibs) dilate exactly like the per-pair adjacency rule.
func _dilate_cells(cells: Array[Vector2i], radius_x: int, radius_z: int) -> Dictionary:
    var result := {}
    for cell in cells:
        for dx in range(-radius_x, radius_x + 1):
            for dz in range(-radius_z, radius_z + 1):
                result[Vector2i(cell.x + dx, cell.y + dz)] = true
    return result


## White-region rule (#352): friendly building footprints dilated by the
## ghost's clamped `adjacent` value, then by the ghost's full foundation size
## per XZ axis. The two box dilations compose additively per axis, so a single
## pass with radii (adjacent + foundation.x, adjacent + foundation.y) is exact.
func _adjacent_reachable_cells(building_type: EntityData) -> Dictionary:
    var adjacent := maxi(building_type.adjacent, 0)
    return _dilate_cells(
        _friendly_building_cells(),
        adjacent + building_type.foundation.x,
        adjacent + building_type.foundation.y,
    )


## White region clamped to the map — out-of-bounds cells never render. An upgrade
## can only go on the structures that take it.
func _white_cells_in_bounds(building_type: EntityData) -> Array[Vector2i]:
    var cells: Array[Vector2i] = []
    if building_type.is_upgrade():
        for entry in _buildings:
            if _takes_upgrade(entry, building_type):
                var foundation: Vector2i = entry["type"].foundation
                cells.append_array(FoundationComponent.footprint_cells(foundation, entry["origin"]))
        return cells
    for cell in _adjacent_reachable_cells(building_type):
        if _is_in_bounds(cell):
            cells.append(cell)
    return cells


func _takes_upgrade(entry: Dictionary, upgrade: EntityData) -> bool:
    if not is_instance_valid(entry.get("node")):
        return false
    var host := UpgradeHostComponent.of(entry["node"])
    return host != null and host.accepts(upgrade, PlayerManager.get_local_player_id())


## Registry entry of the local player's structure over `cell` that takes `upgrade`,
## or {}.
func _upgrade_host_entry(upgrade: EntityData, cell: Vector2i) -> Dictionary:
    for entry in _buildings:
        if not _takes_upgrade(entry, upgrade):
            continue
        if Rect2i(entry["origin"], entry["type"].foundation).has_point(cell):
            return entry
    return {}


## Plugs an upgrade into the structure over `cell`: charged like a building, but it
## never becomes an entity of its own.
func _place_upgrade(upgrade: EntityData, cell: Vector2i) -> bool:
    var entry := _upgrade_host_entry(upgrade, cell)
    if entry.is_empty():
        return false
    var pid := PlayerManager.get_local_player_id()
    var was_ready: bool = ProductionManager.is_ready_to_place(pid, upgrade.id)
    if not was_ready and not _charge(pid, upgrade):
        return false
    UpgradeHostComponent.of(entry["node"]).install(upgrade)
    TriggerEngine.notify_built(TriggerEngine.house_for_player(pid), upgrade.id)
    _finish_placement(pid, upgrade, was_ready)
    return true


## Whether a terrain modifier can change the ground of this cell: any other LAT, also on
## a slope, without a structure, resource or bridge on it. Units do not matter. The rules
## of the original, apart from slopes.
func _can_change_land(modifier: EntityData, cell: Vector2i) -> bool:
    if not _is_in_bounds(cell) or not (_place_anywhere_active() or _is_in_play_area(cell)):
        return false
    if not TerrainSystem.can_paint_land_type(cell):
        return false
    var present := TerrainSystem.get_painted_land_type(cell)
    if present.is_empty():
        present = TerrainSystem.DEFAULT_LAND_TYPE
    if present == modifier.to_land_type:
        return false
    var sh := SpatialHash.instance
    if sh == null:
        return true
    var occ := sh.get_cell_occupancy(cell)
    return not (occ.building or occ.bib or occ.resource or sh.has_bridge_on_cell(cell))


## Whether a terrain modifier cannot go here at all, whatever is on the cells.
func _is_out_of_reach(modifier: EntityData, origin_cell: Vector2i) -> bool:
    var rules := GlobalRules.get_current()
    var land_type := rules.get_land_type(modifier.to_land_type) if rules else null
    if land_type == null or not land_type.is_lat:
        return true
    return not _place_anywhere_active() and not _is_adjacency_satisfied(modifier, origin_cell)


## What the preview tells about a cell. As in the original, it shows a cell under the
## shroud as free, so it gives away no structure, resource or water there.
func _seems_changeable(modifier: EntityData, cell: Vector2i) -> bool:
    if ShroudSystem.is_grid_ready():
        if ShroudSystem.cell_state_to_local(cell) == ShroudSystem.STATE_SHROUD:
            return _place_anywhere_active() or _is_in_play_area(cell)
    return _can_change_land(modifier, cell)


## Foundation cells that a terrain modifier would change here. Empty = refused.
func _changeable_cells(modifier: EntityData, origin_cell: Vector2i) -> Array[Vector2i]:
    if _is_out_of_reach(modifier, origin_cell):
        return []
    return FoundationComponent.footprint_cells(modifier.foundation, origin_cell).filter(
        func(cell: Vector2i) -> bool: return _can_change_land(modifier, cell)
    )


## Changes the land type of the foundation: charged like a building, but nothing is
## spawned, so there is nothing to select, sell, destroy or build next to.
func _place_terrain_modifier(modifier: EntityData, origin_cell: Vector2i) -> bool:
    var cells := _changeable_cells(modifier, origin_cell)
    if cells.is_empty():
        return false
    var pid := PlayerManager.get_local_player_id()
    var was_ready: bool = ProductionManager.is_ready_to_place(pid, modifier.id)
    if not was_ready and not _charge(pid, modifier):
        return false
    TerrainSystem.paint_land_type(cells, modifier.to_land_type)
    TriggerEngine.notify_built(TriggerEngine.house_for_player(pid), modifier.id)
    _finish_placement(pid, modifier, was_ready)
    return true


func _charge(pid: int, building_type: EntityData) -> bool:
    if EconomyManager.deduct(pid, building_type.cost, "build:%s" % building_type.id):
        return true
    push_warning("[BuildingManager] Insufficient funds for %s" % building_type.id)
    return false


## Resumes the production queue and uses up the ready entry of a paid building.
func _finish_placement(pid: int, building_type: EntityData, was_ready: bool) -> void:
    ProductionManager.clear_waiting_for_placement(pid)
    if was_ready:
        ProductionManager.consume_ready_building(pid, building_type.id)


func place_building(building_type: EntityData, origin_cell: Vector2i) -> bool:
    if building_type.is_upgrade():
        return _place_upgrade(building_type, origin_cell)
    if building_type.is_terrain_modifier():
        return _place_terrain_modifier(building_type, origin_cell)
    return _place_structure(building_type, origin_cell)


func _place_structure(building_type: EntityData, origin_cell: Vector2i) -> bool:
    var pid := PlayerManager.get_local_player_id()
    # A production-paid building committing through any placement path (build
    # mode or the cheat ghost) must not charge twice; its ready entry is
    # consumed only once the building actually lands (#339).
    var was_ready: bool = ProductionManager.is_ready_to_place(pid, building_type.id)

    if not can_place(building_type, origin_cell):
        return false

    var parent := _get_buildings_parent()
    if parent == null:
        push_error("[BuildingManager] no scene root for %s" % building_type.id)
        return false

    # Deduct cost unless already paid via the production queue
    if not was_ready and not _charge(pid, building_type):
        return false

    var world_pos := _cell_origin_to_world(origin_cell, building_type.foundation)
    var max_height := _get_max_height(origin_cell, building_type.foundation)
    world_pos.y = max_height

    FenceRun.clear_way(FoundationComponent.footprint_cells(building_type.foundation, origin_cell))

    # Entry through the seam: position and player before insertion, registration
    # (occupancy via FoundationComponent, registry/prereq/death via the spawn
    # event) owned by the seam and the registrar.
    var building := (
        (
            EntityFactory
            . spawn(
                building_type.id,
                {
                    "world_pos": world_pos,
                    "player_id": pid,
                    "parent": parent,
                    # Its fence stays off until the post is finished.
                    "opening": not building_type.fence_section.is_empty(),
                }
            )
        )
        as Node3D
    )
    if not building:
        push_error("[BuildingManager] Failed to create building entity")
        return false

    # Level the terrain under the footprint after placement
    TerrainSystem.flatten_footprint(origin_cell, building_type.foundation)

    var post := FencePostComponent.of(building)
    if post:
        post.connect_runs()

    building_placed.emit(building, building_type)

    # Play the placement buildup, if authored. It is only a visual: the building
    # is paid for and usable already.
    var art := building.get_node_or_null("ArtComponent") as ArtComponent
    if art and not StructureTransitionComponent.is_active_on(building):
        art.play_buildup()

    _finish_placement(pid, building_type, was_ready)
    return true


func get_all_buildings() -> Array[Dictionary]:
    return _buildings


func _cell_origin_to_world(origin: Vector2i, footprint: Vector2i) -> Vector3:
    return CellUtil.cell_origin_to_world(origin, footprint)


func _get_max_height(origin: Vector2i, footprint: Vector2i) -> float:
    return CellUtil.get_max_height(
        origin, footprint, func(c: Vector2i) -> float: return TerrainSystem.get_cell_max_height(c)
    )


func _is_cell_free(cell: Vector2i, building_type: EntityData = null) -> bool:
    if FoundationComponent.is_cell_buildable(cell):
        return true
    var pid := PlayerManager.get_local_player_id()
    return building_type != null and FenceRun.gives_way_to(building_type, cell, pid)


func _is_in_bounds(cell: Vector2i) -> bool:
    return BoundsSystem.is_in_map_bounds(cell)


func _is_in_play_area(cell: Vector2i) -> bool:
    return BoundsSystem.is_in_play_area_with_margin(cell)


## Player-built structures parent to the match World root's Entities container,
## resolved per call so nothing is cached across a match swap. With no World
## (map editor, headless tests) the seam falls back to the current scene root,
## which may not be a Node3D, so callers treat the result as a plain Node.
func _get_buildings_parent() -> Node:
    return World.spawn_container(World.Bucket.ENTITIES)


func _create_preview() -> void:
    _preview = Node3D.new()
    _preview.name = "PlacementPreview"
    _preview.visible = false
    add_child(_preview)


func _ensure_grid_overlay() -> void:
    if _grid_overlay and is_instance_valid(_grid_overlay):
        return
    _grid_overlay = PlacementGridOverlay.new()
    _grid_overlay.name = "PlacementGridOverlay"
    _grid_overlay.cell_state_resolver = _resolve_highlight_cell_state
    _preview.add_child(_grid_overlay)
    if current_building_type:
        _grid_overlay.set_white_cells(_white_cells_in_bounds(current_building_type))


## HIDDEN = outside map (never drawn); FREE = the thing being placed can go on the
## cell; BLOCKED = everything else (#352).
func _resolve_highlight_cell_state(cell: Vector2i) -> int:
    if not _is_in_bounds(cell):
        return PlacementGridOverlay.CellState.HIDDEN
    if _can_take_current(cell):
        return PlacementGridOverlay.CellState.FREE
    return PlacementGridOverlay.CellState.BLOCKED


func _can_take_current(cell: Vector2i) -> bool:
    if current_building_type and current_building_type.is_upgrade():
        return not _upgrade_host_entry(current_building_type, cell).is_empty()
    if current_building_type and current_building_type.is_terrain_modifier():
        return _seems_changeable(current_building_type, cell)
    return _is_in_play_area(cell) and _is_cell_free(cell, current_building_type)


func _show_preview(show: bool) -> void:
    if _preview:
        _preview.visible = show


func _update_preview_position() -> void:
    if not _preview or not current_building_type:
        return

    var mouse_pos := get_viewport().get_mouse_position()
    var camera := _get_camera_3d()
    if not camera:
        return

    var pointed: Variant = pointed_origin(current_building_type, camera, mouse_pos)
    if pointed == null:
        _preview.visible = false
        return
    var origin_cell := pointed as Vector2i

    var valid := can_place(current_building_type, origin_cell)
    _update_preview_mesh(valid, origin_cell)
    _preview.visible = true


## Origin cell for `building_type` at a screen position, or null off the terrain. An
## upgrade goes on the structure the pointer is on, whose walls hide the ground
## behind them.
func pointed_origin(building_type: EntityData, camera: Camera3D, screen_pos: Vector2) -> Variant:
    if building_type.is_upgrade():
        var entry := _building_under_pointer(camera, screen_pos)
        if not entry.is_empty():
            return entry["origin"]
    var hit: Variant = TerrainSystem.mouse_ray_to_terrain(camera, screen_pos)
    if hit == null:
        return null
    return EntityPlacer.building_origin_for(building_type, hit as Vector3)


## Where `upgrade` would sit on the structure over `cell`, or null when none takes it.
func upgrade_position_at(upgrade: EntityData, cell: Vector2i) -> Variant:
    var entry := _upgrade_host_entry(upgrade, cell)
    if entry.is_empty():
        return null
    var art: ArtData = entry["type"].art_data
    var slot := UpgradeHostComponent.of(entry["node"]).get_upgrades().size()
    var offset := art.upgrade_position(slot) if art else Vector3.ZERO
    return (entry["node"] as Node3D).global_transform * offset


## Registry entry of the local player's nearest structure whose box the pointer ray
## enters, or {}. Only an own one can be a host, and others may be hidden by fog.
func _building_under_pointer(camera: Camera3D, screen_pos: Vector2) -> Dictionary:
    var from := camera.project_ray_origin(screen_pos)
    var direction := camera.project_ray_normal(screen_pos)
    var nearest := {}
    var nearest_distance := INF
    for entry in _buildings:
        var node := entry.get("node") as Node3D
        var data := entry.get("type") as EntityData
        if not is_instance_valid(node) or data == null:
            continue
        if _building_owner(node, entry) != PlayerManager.get_local_player_id():
            continue
        var size := Vector3(
            data.foundation.x * CellUtil.CELL_SIZE,
            data.height,
            data.foundation.y * CellUtil.CELL_SIZE
        )
        var corner := node.global_position - Vector3(size.x, 0.0, size.z) * 0.5
        var hit: Variant = AABB(corner, size).intersects_ray(from, direction)
        if hit != null and from.distance_to(hit) < nearest_distance:
            nearest = entry
            nearest_distance = from.distance_to(hit)
    return nearest


func _update_preview_mesh(valid: bool, origin_cell: Vector2i) -> void:
    if not _preview or not current_building_type:
        return

    _ensure_grid_overlay()
    if current_building_type.is_upgrade():
        var entry := _upgrade_host_entry(current_building_type, origin_cell)
        if not entry.is_empty():
            _grid_overlay.set_cursor(entry["origin"], entry["type"].foundation)
            if _building_preview:
                _building_preview.position = upgrade_position_at(current_building_type, origin_cell)
                _building_preview.visible = true
            return
    (
        _grid_overlay
        . set_cursor(
            origin_cell,
            current_building_type.foundation,
            current_building_type.adjacent > 0,
            # Its free cells are placed even if others are blocked, so green must
            # mean that a click changes the cell.
            (
                current_building_type.is_terrain_modifier()
                and _is_out_of_reach(current_building_type, origin_cell)
            ),
        )
    )

    var any_out_of_bounds := false
    for dx in current_building_type.foundation.x:
        for dz in current_building_type.foundation.y:
            var cell := origin_cell + Vector2i(dx, dz)
            if not _is_in_bounds(cell):
                any_out_of_bounds = true
                break
        if any_out_of_bounds:
            break

    if _building_preview:
        if any_out_of_bounds:
            _building_preview.visible = false
        else:
            var world_pos := _cell_origin_to_world(origin_cell, current_building_type.foundation)
            var max_height := _get_max_height(origin_cell, current_building_type.foundation)
            world_pos.y = max_height
            _building_preview.position = world_pos
            WallConnections.refresh(_building_preview)
            _building_preview.visible = true
    if not current_building_type.fence_section.is_empty():
        _update_section_previews(valid, origin_cell)


## Shows the runs a laser fence post would get at the cell: ghosts and green cells.
func _update_section_previews(valid: bool, cell: Vector2i) -> void:
    var found: Array[FenceRun] = []
    if valid:
        found = FenceRun.find(current_building_type, cell, PlayerManager.get_local_player_id())
    var masks: Dictionary[Vector2i, int] = {}
    var sides: Array[Vector2i] = []
    var section_cells: Array[Vector2i] = []
    for run in found:
        sides.append(run.side)
        section_cells.append_array(run.cells)
        for section_cell in run.cells:
            masks[section_cell] = run.section_mask()
    _grid_overlay.set_extra_cells(section_cells)
    if _building_preview:
        (_building_preview.get_node("ArtComponent") as ArtComponent).join_sides(
            FenceRun.mask_of(sides)
        )
    for shown: Vector2i in _section_previews.keys():
        if not masks.has(shown):
            _section_previews[shown].queue_free()
            _section_previews.erase(shown)
    for section_cell in masks:
        if not _section_previews.has(section_cell):
            var section := (
                _spawn_preview(
                    current_building_type.fence_section, FenceRun.section_position(section_cell)
                )
                as Node3D
            )
            if section == null:
                continue
            _section_previews[section_cell] = section
        var art := _section_previews[section_cell].get_node("ArtComponent") as ArtComponent
        art.join_sides(masks[section_cell])


func _create_building_preview() -> void:
    for section: Node3D in _section_previews.values():
        section.queue_free()
    _section_previews.clear()
    if _building_preview:
        _building_preview.queue_free()
        _building_preview = null
    # The marked cells are the whole preview of a terrain modifier.
    if current_building_type.is_terrain_modifier():
        return
    _building_preview = _spawn_preview(current_building_type.id)


func _spawn_preview(id: String, world_pos: Vector3 = Vector3.ZERO) -> Node3D:
    var preview := (
        EntityFactory.spawn(id, {"detached": true, "parent": _preview, "world_pos": world_pos})
        as Node3D
    )
    if preview:
        _set_node_transparency(preview, 0.75)
        # The model may load asynchronously; re-apply transparency once it arrives.
        var art := preview.get_node_or_null("ArtComponent") as ArtComponent
        if art:
            art.model_loaded.connect(_set_node_transparency.bind(preview, 0.75))
    return preview


func _set_node_transparency(node: Node, alpha: float) -> void:
    var mat := StandardMaterial3D.new()
    mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    mat.albedo_color = Color(0.75, 0.75, 0.75, alpha)
    _apply_transparency(node, mat)


func _apply_transparency(node: Node, mat: StandardMaterial3D) -> void:
    if node is MeshInstance3D:
        (node as MeshInstance3D).material_override = mat
    for child in node.get_children():
        _apply_transparency(child, mat)


## Attempts placement at the footprint under `screen_pos`. The screen position
## is passed in (rather than read from the viewport here) so the place/latch path
## is testable without a live pointer.
func _try_place_building(screen_pos: Vector2) -> void:
    if not current_building_type:
        return

    var camera := _get_camera_3d()
    if not camera:
        return

    var origin_cell: Variant = pointed_origin(current_building_type, camera, screen_pos)
    if origin_cell == null:
        return
    if not place_building(current_building_type, origin_cell):
        # TODO: play invalid placement SFX
        push_warning("[BuildingManager] Cannot place here")
        return
    exiting_build_mode = true
    exit_build_mode()


func _get_camera_3d() -> Camera3D:
    # The gameplay camera is the root viewport's current camera. Prefer that —
    # the map is nested under MainScene/Gameplay/World, so it is not
    # `current_scene` and a current_scene/Camera path would miss it.
    var camera := get_viewport().get_camera_3d()
    if camera:
        return camera
    # Fallback for when no camera is current (e.g. a standalone map scene):
    # search the scene recursively rather than assuming a fixed child path.
    var tree := get_tree()
    if not tree:
        return null
    var root := tree.current_scene
    if not root:
        return null
    return root.find_child("Camera3D", true, false) as Camera3D


## Sells a building. One with a BUILDUP clip folds up first and stays a normal,
## destructible structure until then; the sale commits when it is folded up. As long
## as it has upgrades, each sale takes out and refunds the newest one instead.
## Returns false when the sale is refused.
func sell_building(building_node: Node3D) -> bool:
    var idx := _find_building_index(building_node)
    if idx < 0:
        return false
    var entry: Dictionary = _buildings[idx]
    var entity_data: EntityData = entry.get("type") as EntityData
    if not entity_data or entity_data.is_deployed_vehicle():
        return false
    var owner_id := _building_owner(building_node, entry)
    # Selling is only allowed by the acting (local) player against their own
    # building. Refusing here keeps the rule true for any caller, not just the
    # sell order generator.
    if owner_id < 0 or owner_id != PlayerManager.get_local_player_id():
        return false
    var host := UpgradeHostComponent.of(building_node)
    if host and not host.get_upgrades().is_empty():
        if StructureTransitionComponent.is_active_on(building_node):
            return false
        _refund(owner_id, host.remove_last())
        return true
    return StructureTransitionComponent.fold_up(building_node, _commit_sale.bind(building_node))


## Pays the rules-configurable share of the cost back to `owner_id`.
func _refund(owner_id: int, entity_data: EntityData) -> void:
    var rules := GlobalRules.get_current()
    var refund_pct: float = rules.refund_percent if rules else 0.5
    var refund: int = int(entity_data.cost * refund_pct)
    EconomyManager.add(
        owner_id, refund, "sell:%s" % entity_data.id, EconomyManager.get_default_category(), true
    )


func _commit_sale(building_node: Node3D) -> void:
    var idx := _find_building_index(building_node)
    if idx < 0:
        return
    var entry: Dictionary = _buildings[idx]
    var entity_data: EntityData = entry.get("type") as EntityData
    var owner_id := _building_owner(building_node, entry)
    _refund(owner_id, entity_data)
    # Unregister from prerequisite system for the owner.
    PrerequisiteSystem.unregister_building(owner_id, entity_data)
    TriggerEngine.notify_removed(
        TriggerEngine.house_for_player(owner_id), String(entity_data.id), building_node
    )
    # Occupancy cells are unregistered by FoundationComponent on world exit.
    # Remove from list
    _buildings.remove_at(idx)
    # Deselect before freeing so rally line clears
    var select_comp := building_node.get_node_or_null("SelectComponent") as SelectComponent
    if select_comp:
        SelectionManager.deselect_entity(select_comp)
    # Emit signal before freeing
    building_sold.emit(building_node, entity_data)
    GhostDepot.capture_entity(building_node)
    # Free the node
    building_node.queue_free()


## Owning player for a building: the live StatsComponent when present, the
## player id recorded at registration next, and the local player as a last
## resort for legacy registry entries built without either.
func _building_owner(building_node: Node3D, entry: Dictionary) -> int:
    var stats := building_node.get_node_or_null("StatsComponent") as StatsComponent
    if stats and stats.player_id >= 0:
        return stats.player_id
    if entry.has("player_id"):
        return int(entry["player_id"])
    return PlayerManager.get_local_player_id()


func _on_building_destroyed(building_node: Node3D) -> void:
    var idx := _find_building_index(building_node)
    if idx < 0:
        return
    var entry: Dictionary = _buildings[idx]
    var entity_data: EntityData = entry.get("type") as EntityData
    var owner_id := _building_owner(building_node, entry)
    # Unregister from prerequisite system for the owner. A structure that never
    # finished unfolding was never registered there.
    if StructureTransitionComponent.opening_of(building_node) == null:
        PrerequisiteSystem.unregister_building(owner_id, entity_data)
    # Occupancy cells are unregistered by FoundationComponent on world exit.
    # Remove from list
    _buildings.remove_at(idx)
    # Deselect before freeing
    var select_comp := building_node.get_node_or_null("SelectComponent") as SelectComponent
    if select_comp:
        SelectionManager.deselect_entity(select_comp)
    # Emit signal before freeing
    building_destroyed.emit(building_node, entity_data)
    # Free the node
    building_node.queue_free()


## Removes a building from the registry and its owner's prerequisites without
## firing death cleanup. Used when a building is transformed away (undeploy).
## Occupancy cells are unregistered by FoundationComponent on world exit.
func unregister_building_entity(building_node: Node3D) -> void:
    var idx := _find_building_index(building_node)
    if idx < 0:
        return
    var entry: Dictionary = _buildings[idx]
    var entity_data: EntityData = entry.get("type") as EntityData
    var owner_id := _building_owner(building_node, entry)
    if entity_data:
        PrerequisiteSystem.unregister_building(owner_id, entity_data)
        TriggerEngine.notify_removed(
            TriggerEngine.house_for_player(owner_id), String(entity_data.id), building_node
        )
    _buildings.remove_at(idx)


func repair_building(building_node: Node3D) -> bool:
    var idx := _find_building_index(building_node)
    if idx < 0:
        return false
    var entry: Dictionary = _buildings[idx]
    var entity_data: EntityData = entry.get("type") as EntityData
    if not entity_data:
        return false
    # Check if already at full health
    var health := building_node.get_node_or_null("HealthComponent")
    if health and health is HealthComponent:
        if health.current_health >= entity_data.strength:
            return false
        # Heal by repair_step from GlobalRules
        var rules := GlobalRules.get_current()
        var repair_step: int = rules.repair_step if rules else 8
        var heal_amount: int = mini(repair_step, entity_data.strength - health.current_health)
        health.heal(heal_amount)
    building_repaired.emit(building_node, entity_data)
    return true


## Whether the acting (local) player may switch `building_node` off or on now: an own,
## complete structure whose data allows it.
func can_switch_power(building_node: Node3D) -> bool:
    if not is_instance_valid(building_node) or building_node.is_queued_for_deletion():
        return false
    var stats := building_node.get_node_or_null("StatsComponent") as StatsComponent
    if stats == null or stats.player_id != PlayerManager.get_local_player_id():
        return false
    var health := building_node.get_node_or_null("HealthComponent") as HealthComponent
    if health and health.current_health <= 0:
        return false
    var data := EntityFactory.get_entity_data(stats.id)
    return (
        data != null
        and data.can_switch_power()
        and not StructureTransitionComponent.is_active_on(building_node)
    )


## Switches a structure off or on for its owner. The caller names the state it wants, so
## that an order carried out twice does not undo itself. Returns false when nothing changed.
func switch_power(building_node: Node3D, on: bool) -> bool:
    if not can_switch_power(building_node):
        return false
    var power := building_node.get_node_or_null("PowerComponent") as PowerComponent
    if power == null or power.is_switched_off != on:
        return false
    power.set_switched_off(not on)
    building_switched.emit(building_node, on)
    return true


func _find_building_index(building_node: Node3D) -> int:
    for i in range(_buildings.size()):
        var entry: Dictionary = _buildings[i]
        if entry.get("node") == building_node:
            return i
    return -1


func get_building_at_cell(cell: Vector2i) -> Node3D:
    for entry in _buildings:
        var cells: Array = entry.get("cells", []) as Array
        if cell in cells:
            return entry.get("node") as Node3D
    return null
