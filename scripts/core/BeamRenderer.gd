class_name BeamRenderer extends MultiMeshInstance3D

## Draws the shots of laser weapons, railguns, sonic and flame weapons as beams. All beams
## of a renderer are one draw call. Beams age with MatchClock, so they stop when the game is
## paused. FxSystem owns the two renderers of a match: one for beams that glow, and one for
## waves, which change the picture behind them.

const SHADER: Shader = preload("res://shaders/entities/Beam.gdshader")
const WAVE_SHADER: Shader = preload("res://shaders/entities/SonicWave.gdshader")
const START_CAPACITY: int = 32
## The shader places the strips, so the engine cannot know where they are.
const EVERYWHERE := AABB(Vector3.ONE * -10000.0, Vector3.ONE * 20000.0)

## What the shader draws along a beam.
enum Style {
    ## Thin hot core in a soft glow.
    GLOW,
    ## Line that winds around the beam, gets wider and falls apart.
    SPIRAL,
    ## Flat rectangle with ripples that run along it. Only for a renderer with WAVE_SHADER.
    WAVE,
    ## Fire that gets wider, darker and more ragged on its way.
    FIRE,
}

## How far a spiral has spread when it is gone: 0.35 leptons per tick for 80 ticks.
const SPIRAL_SPREAD: float = 28.0 / 128.0
## World units the ripples of a wave run per tick.
const WAVE_SPEED: float = 0.07
## Logic ticks after which the sway of a fire repeats.
const FIRE_PERIOD: float = TAU / FlameStream.SWAY_TURN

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
    var style: Style
    ## Of a spiral: radius when it is new, radians it turns per world unit, first angle.
    var radius: float
    var turn: float
    var phase: float
    ## Of a wave or fire: the part of the way that it covers, from 0 to 1.
    var tail: float
    var head: float
    ## Of a fire: how far it sways to the side per world unit of its way.
    var sway: float
    ## Stays until its owner clears this, and may be moved by it.
    var lasting: bool = false
    var ticks: int
    var ticks_left: int


func _init(shader: Shader = SHADER) -> void:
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
    material.shader = shader
    if shader == WAVE_SHADER:
        # Below everything else that is transparent: a wave draws the opaque picture again,
        # and would wipe out what was drawn before it.
        material.render_priority = -1
    material_override = material
    cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    gi_mode = GeometryInstance3D.GI_MODE_DISABLED
    custom_aabb = EVERYWHERE
    visible = false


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
    var beam := _new_beam(from, to, ticks)
    if beam == null:
        return
    beam.style = Style.GLOW
    beam.core = core
    beam.glow = glow
    beam.spread = spread
    beam.half_width = half_width
    _show(beam)


## Shows a spiral that turns from `color` to `fade_color` and is gone after `ticks`.
func add_spiral(
    from: Vector3,
    to: Vector3,
    color: Color,
    fade_color: Color,
    radius: float,
    turn: float,
    ticks: int
) -> void:
    var beam := _new_beam(from, to, ticks)
    if beam == null:
        return
    beam.style = Style.SPIRAL
    beam.core = color
    beam.glow = fade_color
    beam.spread = Color.BLACK
    beam.radius = radius
    beam.turn = turn
    beam.phase = _random.randf_range(0.0, TAU)
    beam.half_width = (radius + SPIRAL_SPREAD) * 1.5
    _show(beam)


## Shows a wave or a fire that stays until its `lasting` is cleared. The caller moves it by
## its `from`, `to`, `tail` and `head`.
func add_lasting(style: Style, from: Vector3, to: Vector3, color: Color, half_width: float) -> Beam:
    var beam := _new_beam(from, to, 1)
    if beam == null:
        return null
    beam.style = style
    beam.core = color
    beam.glow = color
    beam.spread = Color.BLACK
    beam.half_width = half_width
    beam.tail = 0.0
    beam.head = 0.0
    beam.sway = 0.0
    # The flames of a fire sway with the logic clock.
    beam.phase = fmod(MatchClock.frame, FIRE_PERIOD) if style == Style.FIRE else 0.0
    beam.lasting = true
    _show(beam)
    return beam


## A record to fill in, or null when there is nothing to draw.
func _new_beam(from: Vector3, to: Vector3, ticks: int) -> Beam:
    if ticks <= 0 or not from.is_finite() or not to.is_finite() or from.is_equal_approx(to):
        return null
    var beam: Beam = Beam.new() if _free.is_empty() else _free.pop_back()
    beam.from = from
    beam.to = to
    beam.ticks = ticks
    beam.ticks_left = ticks
    return beam


func _show(beam: Beam) -> void:
    _live.append(beam)
    if _live.size() > multimesh.instance_count:
        multimesh.instance_count *= 2
        _upload()
    else:
        _upload_next(beam)
        _hide_if_empty()


func live_count() -> int:
    return _live.size()


func _on_tick(_frame: int) -> void:
    if _live.is_empty():
        return
    for i in range(_live.size() - 1, -1, -1):
        var beam := _live[i]
        if beam.lasting:
            beam.phase += WAVE_SPEED if beam.style == Style.WAVE else 1.0
            continue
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
    _hide_if_empty()


## The engine copies the screen in every frame while a renderer of waves is visible.
func _hide_if_empty() -> void:
    visible = multimesh.visible_instance_count > 0


## Writes a beam behind the ones already written, or leaves it out if nobody sees it.
func _upload_next(beam: Beam) -> void:
    if not _is_seen(beam):
        return
    var index := multimesh.visible_instance_count
    multimesh.set_instance_transform(index, strip_pose(beam))
    multimesh.set_instance_color(index, strip_core(beam))
    var is_wave := beam.style == Style.WAVE
    multimesh.set_instance_custom_data(index, wave_part(beam) if is_wave else _strip_glow(beam))
    multimesh.visible_instance_count = index + 1


## Origin at the start, z axis from the start to the end. The strip has no turn of its own,
## so the other two axes carry the style and its numbers to the shader.
## A wave is a real rectangle instead, see `sheet_pose`.
static func strip_pose(beam: Beam) -> Transform3D:
    if beam.style == Style.WAVE:
        return sheet_pose(beam)
    var numbers := Vector3.ZERO
    match beam.style:
        Style.SPIRAL:
            numbers = Vector3(beam.radius, beam.turn, beam.phase)
        Style.FIRE:
            numbers = Vector3(beam.tail, beam.head, beam.phase)
    var sway := beam.sway if beam.style == Style.FIRE else 0.0
    var basis := Basis(Vector3(beam.style, sway, 0), numbers, beam.to - beam.from)
    return Transform3D(basis, beam.from)


## Lays the mesh (2 wide, 1 long) from the start to the end, level from side to side.
static func sheet_pose(beam: Beam) -> Transform3D:
    var way := beam.to - beam.from
    var side := way.cross(Vector3.UP)
    side = Vector3.RIGHT if side.is_zero_approx() else side.normalized()
    var basis := Basis(side * beam.half_width, way, side.cross(way).normalized())
    return Transform3D(basis, beam.from + way * 0.5)


## The part of the way that a wave covers, and how far its ripples have run.
static func wave_part(beam: Beam) -> Color:
    return Color(beam.tail, beam.head, beam.phase)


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
