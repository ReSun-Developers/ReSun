class_name BeltRuns extends RefCounted

## Finds out from the shape of a track belt where each of its faces runs to while the vehicle
## drives ahead: back on the ground, up at the rear, ahead on top. So a model needs to
## name its belts only.

## A face belongs to the outer tread, and not to a flank, when its normal has at most this
## share to the side.
const _MAX_TREAD_SLANT: float = 0.7

## One per face: the direction, zero for a face that has none.
var directions := PackedVector3Array()
## Faces of the outer tread, where the texture is measured. A set.
var treads: Dictionary[int, bool] = {}

var _vertices := PackedVector3Array()
var _faces := PackedInt32Array()
## Per face: its neighbours, as [face, length of the common edge].
var _neighbours: Array[Array] = []


## `faces` holds three vertex indices per face, clockwise from outside.
func _init(vertices: PackedVector3Array, faces: PackedInt32Array) -> void:
    _vertices = vertices
    _faces = faces
    directions.resize(faces.size() / 3)
    _find_neighbours()
    for piece in _pieces():
        _find_treads(piece)
    _spread()


## Two faces are neighbours when they have the places of two vertices in common. The vertices
## themselves differ along every hard edge and every seam of the UV map.
func _find_neighbours() -> void:
    var places: Dictionary[Vector3, int] = {}
    var faces_at: Dictionary[Vector2i, PackedInt32Array] = {}
    for i in _faces.size():
        var from: int = places.get_or_add(_vertices[_faces[i]], places.size())
        var next := i + 1 if i % 3 < 2 else i - 2
        var to: int = places.get_or_add(_vertices[_faces[next]], places.size())
        var edge := Vector2i(mini(from, to), maxi(from, to))
        var users: PackedInt32Array = faces_at.get(edge, PackedInt32Array())
        users.append(i)
        faces_at[edge] = users
    for face in directions.size():
        _neighbours.append([])
    for users: PackedInt32Array in faces_at.values():
        var i := users[0]
        var next := i + 1 if i % 3 < 2 else i - 2
        var length := _vertices[_faces[i]].distance_to(_vertices[_faces[next]])
        for a in users:
            for b in users:
                if a != b:
                    _neighbours[a / 3].append([b / 3, length])


## The faces of each connected piece. One side of a vehicle can have several belts.
func _pieces() -> Array[PackedInt32Array]:
    var result: Array[PackedInt32Array] = []
    var seen: Dictionary[int, bool] = {}
    for start in directions.size():
        if seen.has(start):
            continue
        seen[start] = true
        var piece := PackedInt32Array([start])
        var next: int = 0
        while next < piece.size():
            for neighbour: Array in _neighbours[piece[next]]:
                if not seen.has(neighbour[0]):
                    seen[neighbour[0]] = true
                    piece.append(neighbour[0])
            next += 1
        result.append(piece)
    return result


func _find_treads(piece: PackedInt32Array) -> void:
    var box := AABB(_vertices[_faces[piece[0] * 3]], Vector3.ZERO)
    for face in piece:
        for k in 3:
            box = box.expand(_vertices[_faces[face * 3 + k]])
    for face in piece:
        var a := _vertices[_faces[face * 3]]
        var normal := (_vertices[_faces[face * 3 + 2]] - a).cross(
            _vertices[_faces[face * 3 + 1]] - a
        )
        if absf(normal.x) > _MAX_TREAD_SLANT * normal.length():
            continue
        # The other ones are the inside of the loop.
        if normal.length() > 1.0e-9 and normal.dot(a - box.get_center()) >= 0.0:
            directions[face] = normal.cross(Vector3.RIGHT).normalized()
            treads[face] = true


## Flanks and the inside run like the tread that they touch. Of several neighbours the one
## with the longest common edge counts: the others belong to the next bend.
func _spread() -> void:
    var changed := not treads.is_empty()
    while changed:
        changed = false
        var known := directions.duplicate()
        for face in directions.size():
            if known[face] != Vector3.ZERO:
                continue
            var longest := 0.0
            for neighbour: Array in _neighbours[face]:
                if known[neighbour[0]] != Vector3.ZERO and neighbour[1] > longest:
                    longest = neighbour[1]
                    directions[face] = known[neighbour[0]]
                    changed = true
    if treads.is_empty():
        return
    for face in directions.size():
        if directions[face] == Vector3.ZERO:
            directions[face] = directions[_nearest_tread(face)]


func _nearest_tread(face: int) -> int:
    var place := _middle(face)
    var result: int = treads.keys()[0]
    for tread in treads:
        if _middle(tread).distance_squared_to(place) < _middle(result).distance_squared_to(place):
            result = tread
    return result


func _middle(face: int) -> Vector3:
    var i := face * 3
    return (_vertices[_faces[i]] + _vertices[_faces[i + 1]] + _vertices[_faces[i + 2]]) / 3.0
