class_name DrawnTiles

## What a TerrainRenderer shows: reads its MultiMeshes.


static func multimeshes(renderer: Node) -> Array[MultiMesh]:
    var result: Array[MultiMesh] = []
    for drawn: Dictionary in renderer._chunks.values():
        result.append_array(drawn.values())
    return result


static func count(renderer: Node) -> int:
    var total := 0
    for multimesh in multimeshes(renderer):
        total += multimesh.instance_count
    return total


## Cell -> `{"kind": name of the tile, "center": Vector3, "rotation": degrees}`. A cell
## with two tiles is an error.
static func by_cell(renderer: Node) -> Dictionary[Vector2i, Dictionary]:
    var result: Dictionary[Vector2i, Dictionary] = {}
    for multimesh in multimeshes(renderer):
        var mesh := multimesh.mesh
        var middle := mesh.get_aabb().get_center()
        middle.y = 0.0
        var floats := multimesh.buffer
        for i in range(0, floats.size(), 12):
            var f := floats.slice(i, i + 12)
            var turn := Basis(
                Vector3(f[0], f[4], f[8]), Vector3(f[1], f[5], f[9]), Vector3(f[2], f[6], f[10])
            )
            var center := Transform3D(turn, Vector3(f[3], f[7], f[11])) * middle
            var cell := CellUtil.world_to_cell(center)
            if result.has(cell):
                TestHelper.fail("two tiles on %s" % cell)
            result[cell] = {
                "kind": _kind_of(renderer, mesh),
                "center": center,
                "rotation": roundi(rad_to_deg(turn.get_euler().y)) % 360,
            }
    return result


static func _kind_of(renderer: Node, mesh: Mesh) -> String:
    for kind: String in renderer._mesh_cache:
        if renderer._mesh_cache[kind]["mesh"] == mesh:
            return kind
    return ""
