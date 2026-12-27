class_name LatShaderRunner

## Runs the includes of the ground shader without a GPU: translates their source to
## GDScript line by line and feeds it the cell texture and the join table that
## LatGround gives the real shader. So the tests check the shader itself and not a
## copy of its formulas. Knows only the constructs which those files use.

const SOURCES: Array[String] = [
    "res://shaders/maps/LatMask.gdshaderinc",
    "res://shaders/maps/SlopeShade.gdshaderinc",
]
const _TYPES := {
    "int": "int",
    "float": "float",
    "bool": "bool",
    "vec2": "Vector2",
    "ivec2": "Vector2i",
    "ivec4": "Vector4i",
}
const _RUNTIME := """extends RefCounted

var lat_cells: Image
var lat_joins: PackedInt32Array


func textureSize(image: Image, _lod: int) -> Vector2i:
\treturn image.get_size()


func texelFetch(image: Image, cell: Vector2i, _lod: int) -> Vector4:
\tvar color := image.get_pixelv(cell)
\treturn Vector4(color.r, color.g, color.b, color.a)


func length(v: Vector2) -> float:
\treturn v.length()


func dot(a: Vector2, b: Vector2) -> float:
\treturn a.dot(b)
"""

static var _script: GDScript = null

var _shader: RefCounted
var _ids: Dictionary[int, String] = {}


func _init(ground: LatGround, land_types: Array) -> void:
    if _script == null:
        _script = GDScript.new()
        var source := ""
        for path in SOURCES:
            source += FileAccess.get_file_as_string(path) + "\n"
        _script.source_code = translate(source)
        _script.reload()
    _shader = _script.new() as RefCounted
    _shader.set("lat_cells", ground.cell_image())
    _shader.set("lat_joins", ground.join_masks())
    for id: String in land_types:
        _ids[ground.land_index(id)] = id


## Share of every land type at a point of the grid (in cells): id -> 0..1.
func shares(point: Vector2) -> Dictionary[String, float]:
    var weights: Array = []
    var keys: Array = []
    weights.resize(4)
    keys.resize(4)
    _shader.call("lat_weights", point, weights, keys)
    var result: Dictionary[String, float] = {}
    for i in 4:
        if weights[i] != 0.0:
            var id := _ids[int(keys[i]) % LatGround.MAX_LAND_TYPES]
            result[id] = result.get(id, 0.0) + float(weights[i])
    return result


func share(point: Vector2, land_type_id: String) -> float:
    return shares(point).get(land_type_id, 0.0)


## Factor for the colour of ground that falls this much per metre to the east and south.
func slope_shade(slope: Vector2, strength: float) -> float:
    return _shader.call("slope_shade", slope, strength)


## GDScript for the shader source.
static func translate(source: String) -> String:
    var out := PackedStringArray([_RUNTIME])
    for raw in source.split("\n"):
        var line := raw.get_slice("//", 0).strip_edges(false, true).trim_suffix(";")
        var code := line.strip_edges()
        if code.is_empty() or code == "}" or code.begins_with("uniform "):
            continue
        var indent := line.substr(0, line.length() - code.length())
        out.append(indent + _statement(code, indent.is_empty()))
    return "\n".join(out)


static func _statement(code: String, top_level: bool) -> String:
    for type: String in _TYPES:
        code = _sub(code, "\\b%s\\(" % type, _TYPES[type] + "(")
    code = _sub(code, "\\bmix\\(", "lerpf(")
    code = _sub(code, "^\\} else if \\((.*)\\) \\{$", "elif $1:")
    code = _sub(code, "^\\} else \\{$", "else:")
    code = _sub(code, "^if \\((.*)\\) \\{$", "if $1:")
    code = _sub(
        code,
        "^for \\(int (\\w+) = (\\w+); \\w+ < (\\w+); \\w+\\+\\+\\) \\{$",
        "for $1 in range($2, $3):"
    )
    code = _sub(code, "^const \\w+ (\\w+) = ", "const $1 = ")
    if top_level and code.ends_with(") {"):
        var head := code.get_slice("(", 0).split(" ")
        var names := PackedStringArray()
        for parameter in code.get_slice("(", 1).trim_suffix(") {").split(", "):
            names.append(parameter.get_slice(" ", parameter.count(" ")).get_slice("[", 0))
        return "func %s(%s):" % [head[1], ", ".join(names)]
    for type: String in _TYPES:
        code = _sub(code, "^%s (\\w+)\\[(\\d+)\\]$" % type, "var $1 := range($2)")
        code = _sub(code, "^%s (\\w+) = " % type, "var $1: %s = " % _TYPES[type])
    return code


static func _sub(text: String, pattern: String, replacement: String) -> String:
    return RegEx.create_from_string(pattern).sub(text, replacement, true)
