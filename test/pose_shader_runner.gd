class_name PoseShaderRunner

## Runs UnitPose.gdshaderinc without a GPU: translates its source to GDScript line by line
## and feeds it the uniforms of an animated unit material. So the tests check the shader
## itself and not a copy of its formulas. Knows only the constructs which that file uses.

const SOURCE: String = "res://shaders/entities/UnitPose.gdshaderinc"
## A mat4 is an array of its four columns, which also makes it `inout`.
const _RUNTIME := """extends RefCounted

var pose_texture: Image
var pose_clips: PackedVector4Array
var pose_turn_row: int = 0
var unit_anim_ticks: float = 0.0


func textureSize(image: Image, _lod: int) -> Vector2:
    return image.get_size()


func texelFetch(image: Image, cell: Vector2, _lod: int) -> Vector4:
    var color := image.get_pixelv(cell)
    return Vector4(color.r, color.g, color.b, color.a)


# Filters between rows only: the shader reads the middle of a column.
func textureLod(image: Image, uv: Vector2, _lod: float) -> Vector4:
    var x := int(uv.x * image.get_width())
    var y := clampf(uv.y * image.get_height() - 0.5, 0.0, image.get_height() - 1.0)
    var low := texelFetch(image, Vector2(x, floorf(y)), 0)
    return low.lerp(texelFetch(image, Vector2(x, ceilf(y)), 0), fmod(y, 1.0))


func vec2(x: Variant, y: float = 0.0) -> Vector2:
    return x if x is Vector2 else Vector2(x, y)


func ivec2(x: int, y: int) -> Vector2:
    return Vector2(x, y)


func vec3(x: float, y: float = x, z: float = x) -> Vector3:
    return Vector3(x, y, z)


func vec4(x: Variant, y: float = 0.0, z: float = 0.0, w: float = 0.0) -> Vector4:
    return Vector4(x.x, x.y, x.z, y) if x is Vector3 else Vector4(x, y, z, w)


func mat4(x: Vector4, y: Vector4, z: Vector4, w: Vector4) -> Array:
    return [x, y, z, w]


func xyz(v: Vector4) -> Vector3:
    return Vector3(v.x, v.y, v.z)


func transpose(m: Array) -> Array:
    return range(4).map(func(i): return Vector4(m[0][i], m[1][i], m[2][i], m[3][i]))


func times(a: Array, b: Array) -> Array:
    return b.map(func(c): return a[0] * c.x + a[1] * c.y + a[2] * c.z + a[3] * c.w)


func fract(x: float) -> float:
    return x - floorf(x)


func mod(x: float, y: float) -> float:
    return x - y * floorf(x / y)


func normalize(v: Vector3) -> Vector3:
    return v.normalized()


func cross(a: Vector3, b: Vector3) -> Vector3:
    return a.cross(b)


func dot(a: Vector3, b: Vector3) -> float:
    return a.dot(b)
"""
## Pattern -> replacement, in this order, for a line without its comment and semicolon.
const _RULES: Dictionary[String, String] = {
    "1\\.0 / vec2\\((textureSize\\(.*\\))\\)": "Vector2.ONE / $1",
    "(\\w+\\(.*\\))\\.xyz$": "xyz($1)",
    "^(\\s*)return (.*) \\? (.*) : (.*)$": "$1return $3 if $2 else $4",
    "\\(([^()?]*) \\? ([^()?:]*) : ([^()?:]*)\\)": "($2 if $1 else $3)",
    "(transpose\\(\\w+\\)) \\* (unit_turn\\(.*\\))": "times($1, $2)",
    "^(\\s*)if \\((.*)\\) \\{$": "$1if $2:",
    "^(\\s*)for \\(int i = 0; i < 4; i\\+\\+\\) \\{$": "$1for i in 4:",
    "^(\\s*)for \\(int i = 0; i < 4 && (.*); i\\+\\+\\) \\{$":
    "$1for i in 4:\n$1    if not $2: break",
    "^(\\s+)(?:float|int|vec\\d|mat4) (\\w+) = ": "$1var $2 = ",
}

static var _script: GDScript = null

var _shader: RefCounted


func _init(material: ShaderMaterial) -> void:
    if _script == null:
        _script = GDScript.new()
        _script.source_code = translate(FileAccess.get_file_as_string(SOURCE))
        _script.reload()
    _shader = _script.new() as RefCounted
    var texture := material.get_shader_parameter("pose_texture") as Texture2D
    _shader.set("pose_texture", texture.get_image())
    for uniform: String in ["pose_clips", "pose_turn_row"]:
        var value: Variant = material.get_shader_parameter(uniform)
        if value != null:
            _shader.set(uniform, value)


## Every vertex of a surface where the shader puts it for an instance with this custom data.
func vertices(arrays: Array, custom: Color, ticks: float) -> PackedVector3Array:
    _shader.set("unit_anim_ticks", ticks)
    var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
    var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
    var state := Vector4(custom.r, custom.g, custom.b, custom.a)
    var poses: Dictionary[Array, Array] = {}
    var result := PackedVector3Array()
    for i in weights.size() / 4:
        var at := i * 4
        var key: Array = [bones.slice(at, at + 4), weights.slice(at, at + 4)]
        if not poses.has(key):
            poses[key] = _shader.call(
                "unit_pose",
                state,
                Vector4i(bones[at], bones[at + 1], bones[at + 2], bones[at + 3]),
                Vector4(weights[at], weights[at + 1], weights[at + 2], weights[at + 3])
            )
        var pose := poses[key]
        var v: Vector3 = arrays[Mesh.ARRAY_VERTEX][i]
        var moved: Vector4 = pose[0] * v.x + pose[1] * v.y + pose[2] * v.z + pose[3]
        result.append(Vector3(moved.x, moved.y, moved.z))
    return result


## GDScript for the shader source.
static func translate(source: String) -> String:
    var out := PackedStringArray([_RUNTIME])
    for raw in source.split("\n"):
        var line := raw.get_slice("//", 0).strip_edges(false, true).trim_suffix(";")
        if line.strip_edges() in ["", "}"] or "uniform " in line:
            continue
        if line.ends_with(") {") and not line.begins_with(" "):
            out.append(_function(line))
            continue
        for pattern in _RULES:
            line = RegEx.create_from_string(pattern).sub(line, _RULES[pattern], true)
        out.append(line)
    return "\n".join(out)


static func _function(line: String) -> String:
    var names := PackedStringArray()
    for parameter in line.get_slice("(", 1).trim_suffix(") {").split(", "):
        names.append(parameter.get_slice(" ", parameter.count(" ")))
    return "func %s(%s):" % [line.get_slice("(", 0).get_slice(" ", 1), ", ".join(names)]
