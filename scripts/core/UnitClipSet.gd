class_name UnitClipSet extends RefCounted

## The body clips of one unit model, as sampled by PoseBaker, and the playback
## state of its instances. An instance's whole state is the yzw of its MultiMesh
## custom data (layout in TeamColor.gdshaderinc), so a playing clip costs nothing
## on the CPU. The maths here mirrors UnitPose.gdshaderinc.

## How long a new clip takes to replace the previous pose.
const BLEND_TICKS: float = 4.0

## Start tick that is never reached: the instance holds its blend-from pose.
const _NEVER: float = 1.0e9

var texture: ImageTexture = null
var _image: Image = null
## Uniform `pose_clips`, indexed by `role - IDLE`.
var _table := PackedVector4Array()
## Uniform `pose_turn_row`.
var _turn_row: int = 0
var _takeoff_rows: Vector2 = Vector2.ZERO
var _authored: Array[AnimClipData.Role] = []


func _init(
    image: Image,
    table: PackedVector4Array,
    authored: Array[AnimClipData.Role],
    turn_row: int,
    takeoff_rows: Vector2 = Vector2.ZERO
) -> void:
    _image = image
    _table = table
    _turn_row = turn_row
    _authored = authored
    _takeoff_rows = takeoff_rows


## Creates `texture`. Apart from the constructor, because clips may be sampled on
## another thread.
func upload() -> void:
    texture = ImageTexture.create_from_image(_image)
    _image = null


func has_clip(role: AnimClipData.Role) -> bool:
    if role == AnimClipData.Role.TAKING_OFF:
        return _takeoff_rows != Vector2.ZERO
    return role in _authored


## Whole ticks until a one-shot clip has played to its end.
func duration_ticks(role: AnimClipData.Role) -> int:
    var clip := _clip(role)
    # The rate is stored as a 32-bit float; do not let its error add a tick.
    return ceili(absf(clip.y) / clip.z - 0.01)


## Custom data for `role` starting at `now`, blending over from the pose that
## `custom` shows then. The move clip goes on where it last stopped, so that wheels do
## too: the shader reads their angle from the phase while another clip plays.
func start(custom: Color, role: AnimClipData.Role, now: float) -> Color:
    return Color(custom.r, now, _state(role, _phase_at(custom, now)), row_at(custom, now))


## State of an instance that just appeared: past the blend, with a looping clip and the
## wheels offset by `phase` (0..1).
func start_settled(custom: Color, role: AnimClipData.Role, phase: float, now: float) -> Color:
    return Color(custom.r, now - BLEND_TICKS, _state(role, phase), 0.0)


## Interpolate neighbouring samples of the rotation. Blending the two end
## matrices directly would shorten a pivoting engine halfway through the turn.
func takeoff_pose(custom: Color, share: float) -> Color:
    var row: float = lerpf(_takeoff_rows.x, _takeoff_rows.y, share)
    return Color(custom.r, _NEVER, custom.b, row)


## Custom data that holds the pose `custom` shows at `now`.
func freeze(custom: Color, now: float) -> Color:
    return Color(custom.r, _NEVER, custom.b, row_at(custom, now))


## The pose texture row an instance shows at `now`. Halfway through a blend that
## is the row of whichever pose weighs more.
func row_at(custom: Color, now: float) -> float:
    var clip := _table[int(custom.b)]
    if now - custom.g < clip.w * 0.5:
        return custom.a
    var span := absf(clip.y)
    var row := (now - custom.g) * clip.z
    if clip.y > 0.0:
        row = fmod(row + fmod(custom.b, 1.0) * span, span)
    return clip.x + minf(row, span)


## `material` made to play these clips.
func animate_material(material: Material) -> Material:
    var animated := TeamColor.animated_material(material)
    if animated == null:
        push_warning("UnitClipSet: '%s' cannot animate" % material.resource_name)
        return material
    animated.set_shader_parameter("pose_texture", texture)
    animated.set_shader_parameter("pose_clips", _table)
    animated.set_shader_parameter("pose_turn_row", _turn_row)
    return animated


## Clip index and phase in one number.
func _state(role: AnimClipData.Role, phase: float) -> float:
    return role - AnimClipData.Role.IDLE + minf(phase, 0.9999)


## Where the move clip is in its loop, or where it stopped. The idle clip counts as the
## move clip of a unit that has none.
func _phase_at(custom: Color, now: float) -> float:
    var phase := fmod(custom.b, 1.0)
    var move := _clip(AnimClipData.Role.MOVE)
    if _table[int(custom.b)] == move and move.y > 0.0:
        phase = fmod(phase + maxf(now - custom.g, 0.0) * move.z / move.y, 1.0)
    return phase


func _clip(role: AnimClipData.Role) -> Vector4:
    return _table[role - AnimClipData.Role.IDLE]
