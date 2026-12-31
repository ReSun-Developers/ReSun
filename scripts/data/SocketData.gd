class_name SocketData extends Resource

## A named attachment point on an entity, owned by ArtData. A socket is most
## often a turret hardpoint, but the concept is general: exit points, VFX
## anchors, etc. Behavior data (EntityData) references sockets only by id, so
## geometry stays in art and per-unit binding stays in behavior data.

@export_group("Identity")
## Stable id referenced by EntityData weapon mount groups (e.g. "main").
@export var id: String = ""

@export_group("Placement")
## 3D pivot local to the entity origin: position and rest orientation of the
## socket. The socket forward axis is -Z of this basis (Godot convention).
@export var pivot: Transform3D = Transform3D.IDENTITY
## Whether the socket yaws to aim. false = fixed; a weapon on it forces the
## whole body to face the target.
@export var yaw_free: bool = true
## Barrel length in world units from the pivot along its forward axis, used to
## place the muzzle.
@export var barrel_length: float = 0.0
## Where the barrel starts, in world units from the pivot in the axes of the socket (x =
## right, y = up). It turns with the socket. For a barrel beside or above the pivot; a
## weapon with `burst` > 1 fires every second shot from the other side (-x).
@export var muzzle_offset: Vector3 = Vector3.ZERO

@export_group("Pitch")
## Whether the barrel also tilts up and down to aim. false = it only turns with the socket.
@export var pitch_free: bool = false
## Joint that the barrel tilts about, in world units from the pivot in the axes of the
## socket. The tilt axis runs through it from side to side (x). In the turret model it is
## the origin of the `barrel__` object.
@export var pitch_pivot: Vector3 = Vector3.ZERO
## Lowest and highest pitch in degrees. 0 is level, as the barrel is modelled; up is positive.
@export_range(-90.0, 90.0) var min_pitch: float = -10.0
@export_range(-90.0, 90.0) var max_pitch: float = 45.0
## Pitch in degrees without a target.
@export_range(-90.0, 90.0) var rest_pitch: float = 0.0

@export_group("Visual")
## Size of the box drawn when there is no turret model or it cannot be loaded
## (Vector3.ZERO = no box).
@export var placeholder_size: Vector3 = Vector3.ZERO
## Turret model path (e.g. "res://.../<unit>tur.glb"). Empty = placeholder box.
@export var model_path: String = ""


## Pose of the socket relative to its entity. Only the orientation yaws, so the
## pivot does not orbit the entity origin.
func local_transform(yaw: float) -> Transform3D:
    return Transform3D(Basis(Vector3.UP, yaw) * pivot.basis, pivot.origin)


## Pose of the tilting part relative to the socket, for a pitch in radians.
func tilt(pitch: float) -> Transform3D:
    var basis := Basis(Vector3.RIGHT, pitch)
    return Transform3D(basis, pitch_pivot - basis * pitch_pivot)


## Pitch in radians that puts the line of the barrel through `target`, a point relative to
## the entity, or the nearest one within the limits. It takes for granted that the socket
## faces the target.
func pitch_toward(target: Vector3) -> float:
    var from_pivot := target - pivot.origin
    # In the plane through the target and the yaw axis: x = ahead, y = up.
    var point := Vector2(Vector2(from_pivot.x, from_pivot.z).length(), from_pivot.y)
    var rest_slope := asin(clampf(-pivot.basis.z.normalized().y, -1.0, 1.0))
    point = point.rotated(-rest_slope) - Vector2(-pitch_pivot.z, pitch_pivot.y)
    # A target closer than the joint is above or below it, not behind it.
    point.x = maxf(point.x, 0.0)
    var distance := point.length()
    if is_zero_approx(distance):
        return deg_to_rad(rest_pitch)
    # The line of the barrel passes the joint at this height, so it needs less pitch.
    var height := muzzle_offset.y - pitch_pivot.y
    var pitch := point.angle() - asin(clampf(height / distance, -1.0, 1.0))
    return clampf(pitch, deg_to_rad(min_pitch), deg_to_rad(max_pitch))


func validate() -> PackedStringArray:
    var errors := PackedStringArray()
    if not pitch_free:
        return errors
    if min_pitch < -90.0 or max_pitch > 90.0 or min_pitch > max_pitch:
        errors.append("socket %s: pitch limits must be in order and within 90 degrees" % id)
    elif rest_pitch < min_pitch or rest_pitch > max_pitch:
        errors.append("socket %s: rest_pitch is outside the pitch limits" % id)
    return errors
