class_name TurretComponent extends Node3D

## Owns the yaw and the barrel pitch of each socket declared by the entity's
## ArtData. This is the single source of truth for turret aim: combat reads
## alignment and the renderer reads the world transform from here, so simulation
## and visuals cannot drift. It never touches the entity body transform or MovementController.
## Instanced units draw their sockets through UnitMeshRenderer, structures through
## ArtComponent.

## Emitted when a socket of a structure has turned or tilted. UnitMeshRenderer polls units.
signal aim_changed(socket_id: String)

## Angle tolerance in degrees at which a socket counts as aimed.
const DEFAULT_ANGLE_THRESHOLD: float = 5.0

var _entity: Node3D = null
var _art_data: ArtData = null
var _rotation_speed: float = 180.0
var _angle_threshold: float = DEFAULT_ANGLE_THRESHOLD
## socket id (String) -> yaw in radians, relative to the socket's rest orientation.
var _yaws: Dictionary = {}
## socket id -> pitch of the barrel in radians, only for sockets with `pitch_free`.
var _pitches: Dictionary[String, float] = {}
var _is_unit: bool = true
## Sibling MovementController, resolved lazily. Null for buildings/immobile.
var _mc: MovementController = null
## Sibling PowerComponent, null when the entity needs no power.
var _power: PowerComponent = null
var _siblings_resolved: bool = false
## socket id -> physics frame combat last aimed it, so the default move/idle
## pass does not step the same socket twice in one tick.
var _aimed_frame: Dictionary = {}


func configure(data: EntityData) -> void:
    _entity = get_parent() as Node3D
    _art_data = data.art_data
    _rotation_speed = data.rotation_speed
    _yaws.clear()
    _pitches.clear()
    if _art_data:
        for socket in _art_data.sockets:
            if socket and not socket.id.is_empty():
                _yaws[socket.id] = 0.0
                if socket.pitch_free:
                    _pitches[socket.id] = deg_to_rad(socket.rest_pitch)
    _is_unit = StatsComponent.is_unit_type(data.entity_type)
    # CombatComponent (priority 0) aims first, then the default move/idle pass
    # here, then UnitMeshRenderer (100) syncs instances.
    process_physics_priority = 50
    set_physics_process(true)


func _physics_process(delta: float) -> void:
    _advance_default_aim(delta)
    if not _is_unit and _is_at_rest():
        set_physics_process(false)


## True when no tick can turn or tilt a socket until combat aims again, which wakes this
## component. Only for a structure: a unit also turns to where it drives.
func _is_at_rest() -> bool:
    var frame := Engine.get_physics_frames()
    for socket_id: String in _yaws:
        if _yaws[socket_id] != 0.0 or _aimed_frame.get(socket_id, -1) == frame:
            return false
    for socket_id in _pitches:
        if _pitches[socket_id] != deg_to_rad(get_socket(socket_id).rest_pitch):
            return false
    return true


## Continuously faces the current order target: the movement destination while
## moving, else the rest orientation (chassis forward). A barrel only tilts for
## combat and goes back to its rest pitch otherwise. Sockets combat aimed this tick
## are skipped, so attack aim always wins. Powered down, combat keeps its target
## without aiming at it, so the sockets hold still until power returns.
func _advance_default_aim(delta: float) -> void:
    _resolve_siblings()
    if _power and not _power.is_online:
        return
    var frame := Engine.get_physics_frames()
    for socket in get_sockets():
        if socket == null or socket.id.is_empty():
            continue
        if _aimed_frame.get(socket.id, -1) == frame:
            continue
        if socket.pitch_free:
            _slew_pitch_to(socket.id, deg_to_rad(socket.rest_pitch), delta)
        if not socket.yaw_free:
            continue
        if _mc and _mc.is_moving():
            slew(socket.id, _mc.get_target_position(), delta)
        else:
            realign(socket.id, delta)


func _resolve_siblings() -> void:
    if _siblings_resolved:
        return
    _siblings_resolved = true
    var parent := get_parent()
    if parent:
        _mc = parent.get_node_or_null("MovementController") as MovementController
        _power = parent.get_node_or_null("PowerComponent") as PowerComponent


func has_sockets() -> bool:
    return _art_data != null and not _art_data.sockets.is_empty()


func get_sockets() -> Array[SocketData]:
    return _art_data.sockets if _art_data else []


func get_socket(socket_id: String) -> SocketData:
    return _art_data.get_socket(socket_id) if _art_data else null


func get_yaw(socket_id: String) -> float:
    return _yaws.get(socket_id, 0.0)


## Pitch of the barrel in radians, up is positive. 0 for a socket that does not tilt.
func get_pitch(socket_id: String) -> float:
    return _pitches.get(socket_id, 0.0)


## Slews the socket toward a world position and reports whether it is aimed.
## Fixed sockets never yaw and always report aimed. Returns true once the
## socket yaw is within the angle threshold. A zero rotation speed holds the
## socket at its rest orientation unless the target is already within tolerance.
func slew(socket_id: String, target_pos: Vector3, delta: float) -> bool:
    var socket := get_socket(socket_id)
    if socket == null or not is_instance_valid(_entity):
        return true
    if not socket.yaw_free:
        return true
    _mark_aimed(socket_id)
    var desired := _desired_yaw(socket, target_pos)
    if is_nan(desired):
        return true
    return _slew_yaw_to(socket_id, desired, delta)


## Tilts the barrel toward a world position and reports whether it is aimed. A target
## outside the limits counts as aimed once the barrel is at the limit, so it never keeps a
## weapon from firing. Always true for a socket that does not tilt.
func elevate(socket_id: String, target_pos: Vector3, delta: float) -> bool:
    if not _pitches.has(socket_id) or not is_instance_valid(_entity):
        return true
    _mark_aimed(socket_id)
    var target := _entity.global_transform.affine_inverse() * target_pos
    return _slew_pitch_to(socket_id, get_socket(socket_id).pitch_toward(target), delta)


func _mark_aimed(socket_id: String) -> void:
    _aimed_frame[socket_id] = Engine.get_physics_frames()
    if not _is_unit:
        set_physics_process(true)


## Slews the socket back to its rest orientation (chassis forward) and reports
## whether it is aligned. Used when the entity has no order target.
func realign(socket_id: String, delta: float) -> bool:
    var socket := get_socket(socket_id)
    if socket == null or not is_instance_valid(_entity):
        return true
    if not socket.yaw_free:
        return true
    return _slew_yaw_to(socket_id, 0.0, delta)


func _slew_yaw_to(socket_id: String, desired: float, delta: float) -> bool:
    var current: float = _yaws.get(socket_id, 0.0)
    var step := deg_to_rad(_rotation_speed) * delta
    var tolerance := maxf(step, deg_to_rad(_angle_threshold))
    var aligned := absf(angle_difference(current, desired)) <= tolerance
    var yaw := desired if aligned else current + signf(angle_difference(current, desired)) * step
    if yaw != current:
        _yaws[socket_id] = yaw
        if not _is_unit:
            aim_changed.emit(socket_id)
    return aligned


## Never jumps to the desired pitch, unlike the yaw: a small bob of the target would show.
func _slew_pitch_to(socket_id: String, desired: float, delta: float) -> bool:
    var current := _pitches[socket_id]
    var pitch := move_toward(current, desired, deg_to_rad(_rotation_speed) * delta)
    if pitch != current:
        _pitches[socket_id] = pitch
        if not _is_unit:
            aim_changed.emit(socket_id)
    return absf(desired - pitch) <= deg_to_rad(_angle_threshold)


## World transform of the socket with its current yaw applied. The pivot
## position is fixed; only orientation rotates.
func get_socket_world_transform(socket_id: String) -> Transform3D:
    var socket := get_socket(socket_id)
    if socket == null or not is_instance_valid(_entity):
        return Transform3D.IDENTITY
    return _entity.global_transform * socket.local_transform(get_yaw(socket_id))


## World transform of the socket's barrel: the socket with its current yaw and pitch. The
## same as get_socket_world_transform() for a socket that does not tilt.
func get_barrel_world_transform(socket_id: String) -> Transform3D:
    var pose := get_socket_world_transform(socket_id)
    if not _pitches.has(socket_id):
        return pose
    return pose * get_socket(socket_id).tilt(_pitches[socket_id])


## Desired socket yaw (entity-local radians) that points the socket forward at
## the target, or NAN when the target is vertically above/below the socket.
func _desired_yaw(socket: SocketData, target_pos: Vector3) -> float:
    var socket_world_origin := _entity.global_transform * socket.pivot.origin
    var inverse_basis := _entity.global_transform.basis.inverse()
    var to_target := inverse_basis * (target_pos - socket_world_origin)
    to_target.y = 0.0
    if to_target.length_squared() < 0.001:
        return NAN
    var rest_forward := -socket.pivot.basis.z
    rest_forward.y = 0.0
    if rest_forward.length_squared() < 0.001:
        return NAN
    return rest_forward.normalized().signed_angle_to(to_target.normalized(), Vector3.UP)
