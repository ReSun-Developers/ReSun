class_name BeamRenderer extends MultiMeshInstance3D

## Draws straight beams that fade out: the shots of laser weapons, and later of railguns
## and sonic weapons. All beams are one draw call. Beams age with MatchClock, so they stop
## when the game is paused. FxSystem owns the renderer of a match.

const SHADER: Shader = preload("res://shaders/entities/Beam.gdshader")
const START_CAPACITY: int = 32
## The shader places the strips, so the engine cannot know where they are.
const EVERYWHERE := AABB(Vector3.ONE * -10000.0, Vector3.ONE * 20000.0)

var _live: Array[Beam] = []
var _free: Array[Beam] = []
## Look only: must not take numbers from the generator of the simulation.
var _random := RandomNumberGenerator.new()


class Beam:
    var from: Vector3
    var to: Vector3
    var core: Color
    var glow: Color
    ## Largest random change of each part of the glow colour, new in every tick.
    var spread: Color
    var half_width: float
    var ticks: int
    var ticks_left: int


func _init() -> void:
    var quad := QuadMesh.new()
    quad.size = Vector2(2, 1)
    multimesh = MultiMesh.new()
    multimesh.transform_format = MultiMesh.TRANSFORM_3D
    multimesh.use_colors = true
    multimesh.use_custom_data = true
    multimesh.mesh = quad
    multimesh.instance_count = START_CAPACITY
    multimesh.visible_instance_count = 0
    var material := ShaderMaterial.new()
    material.shader = SHADER
    material_override = material
    cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    gi_mode = GeometryInstance3D.GI_MODE_DISABLED
    custom_aabb = EVERYWHERE


func _enter_tree() -> void:
    MatchClock.tick.connect(_on_tick)


func _exit_tree() -> void:
    MatchClock.tick.disconnect(_on_tick)


## Shows a beam for `ticks` logic ticks, at full strength at once.
func add(
    from: Vector3,
    to: Vector3,
    core: Color,
    glow: Color,
    spread: Color,
    half_width: float,
    ticks: int
) -> void:
    if ticks <= 0 or not from.is_finite() or not to.is_finite() or from.is_equal_approx(to):
        return
    var beam: Beam = Beam.new() if _free.is_empty() else _free.pop_back()
    beam.from = from
    beam.to = to
    beam.core = core
    beam.glow = glow
    beam.spread = spread
    beam.half_width = half_width
    beam.ticks = ticks
    beam.ticks_left = ticks
    _live.append(beam)
    if _live.size() > multimesh.instance_count:
        multimesh.instance_count *= 2
        _upload()
    else:
        _upload_next(beam)


func live_count() -> int:
    return _live.size()


func _on_tick(_frame: int) -> void:
    if _live.is_empty():
        return
    for i in range(_live.size() - 1, -1, -1):
        var beam := _live[i]
        beam.ticks_left -= 1
        if beam.ticks_left <= 0:
            _live[i] = _live[-1]
            _live.pop_back()
            _free.append(beam)
    _upload()


## A larger `instance_count` empties the MultiMesh, so everything is written again.
func _upload() -> void:
    multimesh.visible_instance_count = 0
    for beam in _live:
        _upload_next(beam)


## Writes a beam behind the ones already written, or leaves it out if nobody sees it.
func _upload_next(beam: Beam) -> void:
    if not _is_seen(beam):
        return
    var index := multimesh.visible_instance_count
    multimesh.set_instance_transform(index, strip_pose(beam))
    multimesh.set_instance_color(index, strip_core(beam))
    multimesh.set_instance_custom_data(index, _strip_glow(beam))
    multimesh.visible_instance_count = index + 1


## Origin at the start, z axis from the start to the end.
static func strip_pose(beam: Beam) -> Transform3D:
    return Transform3D(Basis(Vector3.RIGHT, Vector3.UP, beam.to - beam.from), beam.from)


## Colour of the core, with the strength of the beam as alpha.
static func strip_core(beam: Beam) -> Color:
    var core := beam.core.srgb_to_linear()
    core.a = float(beam.ticks_left) / beam.ticks
    return core


## Colour of the glow, with half the width of the beam as alpha.
func _strip_glow(beam: Beam) -> Color:
    var glow := _vary(beam.glow, beam.spread).srgb_to_linear()
    glow.a = beam.half_width
    return glow


## Like the original: a beam is hidden only when both its ends are in the fog.
func _is_seen(beam: Beam) -> bool:
    return (
        not ShroudSystem.is_grid_ready()
        or ShroudSystem.is_cell_visible_to_local(CellUtil.world_to_cell(beam.from))
        or ShroudSystem.is_cell_visible_to_local(CellUtil.world_to_cell(beam.to))
    )


func _vary(color: Color, spread: Color) -> Color:
    if spread.r == 0.0 and spread.g == 0.0 and spread.b == 0.0:
        return color
    return Color(
        clampf(color.r + _random.randf_range(-spread.r, spread.r), 0.0, 1.0),
        clampf(color.g + _random.randf_range(-spread.g, spread.g), 0.0, 1.0),
        clampf(color.b + _random.randf_range(-spread.b, spread.b), 0.0, 1.0)
    )
