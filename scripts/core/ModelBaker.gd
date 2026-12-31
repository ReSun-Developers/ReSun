class_name ModelBaker

## Bakes a model's GLB subnode tree into a single ArrayMesh so a whole unit
## renders as one MultiMesh instance. Subnode local transforms are baked into the
## vertices, source surfaces that share a material and vertex format become one
## surface (one draw call per bucket), and LODs are generated for the result.
##
## Vertex order: a baked surface is the concatenation of its source surfaces in
## depth-first scene order, and each source keeps its own vertex order. LODs only
## add index buffers, so they never reorder vertices.

## The importer's default "lods/normal_merge_angle".
const LOD_NORMAL_MERGE_ANGLE: float = 20.0

## Coarsest LOD error to keep, in mesh units: one pixel at the widest zoom
## (orthographic size 50 at 720p, 50 * 16 / 9 / 1280). The colour pass never needs
## more. The directional shadow pass ignores the orthographic projection, picks by
## distance to the camera and takes the last LOD, which must still cast a shadow.
const LOD_MAX_ERROR: float = 0.07

## A LOD level is kept only when it has at most this share of the previous
## level's indices.
const LOD_MAX_INDEX_RATIO: float = 0.9

## Format bits that tell apart surfaces with the same channels but another number
## of values per vertex: the custom channel types and the 8-weight flag. Redot
## also misreads custom channels when their type is not passed on.
const _FORMAT_FLAGS_MASK: int = (
    (0xFFF << Mesh.ARRAY_FORMAT_CUSTOM_BASE) | Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS
)

static var _bake_cache: Dictionary = {}


## A bake in progress. start_job() and finish_job() use the RenderingServer and the
## shared materials, so they must run on the main thread. merge_job() between them is
## most of the work and touches nothing but the job, so it can run on any thread.
class Job:
    extends RefCounted
    ## Entry in the bake cache, empty for a model that is not cached.
    var key: String = ""
    var is_remappable: bool = false
    ## The model that finish_model() frees, null when the caller owns it.
    var instance: Node3D = null
    var poses: PoseBaker = null
    ## Null when no part of the model moves by itself.
    var parts: MovingParts = null
    ## One per source surface: {primitive, arrays, material, rig, flags, node, xform, marks}.
    var sources: Array[Dictionary] = []
    ## One per baked surface: {primitive, arrays, lods, material, format}.
    var surfaces: Array[Dictionary] = []
    var clip_set: UnitClipSet = null


## Loads, bakes, and caches a model by path. Returns `{}` on failure and the
## same Dictionary on cache hits regardless of the `is_remappable` flag of a
## later call (the mesh itself is identical; the flag only fills
## `remappable_surfaces` on first bake). Body clips are part of the bake, so
## another set of clips is another cache entry, and so is a part of a turret. The mesh of
## a part that the model does not have is empty.
static func bake_model(
    model_path: String,
    is_remappable: bool,
    clips: Array[AnimClipData] = [],
    part: TurretBarrel.Part = TurretBarrel.Part.ALL,
) -> Dictionary:
    var key := bake_key(model_path, clips, part)
    if _bake_cache.has(key):
        return _bake_cache[key]
    var job := start_model(model_path, is_remappable, clips, part)
    if job == null:
        return {}
    merge_job(job)
    return finish_model(job)


static func is_baked(key: String) -> bool:
    return _bake_cache.has(key)


## First step of bake_model(), for whoever runs merge_job() on another thread. Null
## when the model cannot be used.
static func start_model(
    model_path: String,
    is_remappable: bool,
    clips: Array[AnimClipData],
    part: TurretBarrel.Part = TurretBarrel.Part.ALL,
) -> Job:
    if not ResourceLoader.exists(model_path):
        push_warning("ModelBaker: model not found: %s" % model_path)
        return null
    var scene := load(model_path) as PackedScene
    if scene == null:
        push_warning("ModelBaker: cannot load scene: %s" % model_path)
        return null
    var instance := scene.instantiate() as Node3D
    if instance == null:
        push_warning("ModelBaker: scene root is not Node3D: %s" % model_path)
        return null
    TurretBarrel.keep_only(instance, part)
    var job := start_job(instance, is_remappable, clips)
    job.key = bake_key(model_path, clips, part)
    job.instance = instance
    return job


## Last step of bake_model(). A bake that finished earlier wins, because units may
## use its mesh already.
static func finish_model(job: Job) -> Dictionary:
    if not _bake_cache.has(job.key):
        _bake_cache[job.key] = finish_job(job)
    job.instance.free()
    return _bake_cache[job.key]


## Identifies a baked mesh: the model path, plus the body clips and the turret part when
## there are any.
static func bake_key(
    model_path: String,
    clips: Array[AnimClipData] = [],
    part: TurretBarrel.Part = TurretBarrel.Part.ALL,
) -> String:
    var key := model_path
    for clip in clips:
        key += "|%d:%s:%s" % [clip.role, clip.body_animation_name(), clip.speed_scale]
    if part != TurretBarrel.Part.ALL:
        key += "|part:%d" % part
    return key


## Bakes an already-instantiated model root. Returns
## `{"mesh": ArrayMesh, "remappable_surfaces": PackedInt32Array, "clip_set":
## UnitClipSet}`; the clip set is null for a model that does not animate. Vertices
## are relative to `model_root`'s origin (its own transform is NOT baked in — the
## caller composes it as the per-instance model offset). Baking clips poses the
## given nodes.
static func bake_merged_mesh(
    model_root: Node3D, is_remappable: bool, clips: Array[AnimClipData] = []
) -> Dictionary:
    var job := start_job(model_root, is_remappable, clips)
    merge_job(job)
    return finish_job(job)


## Reads the source surfaces back from the RenderingServer.
static func start_job(model_root: Node3D, is_remappable: bool, clips: Array[AnimClipData]) -> Job:
    var job := Job.new()
    job.is_remappable = is_remappable
    job.poses = PoseBaker.create(model_root, clips)
    if model_root is MeshInstance3D:
        _collect_mesh_instance(model_root as MeshInstance3D, Transform3D.IDENTITY, job)
    for child in model_root.get_children():
        _collect_meshes(child, Transform3D.IDENTITY, job)
    return job


## Transforms the sources, samples the clips, generates the LODs and merges.
static func merge_job(job: Job) -> void:
    var poses := job.poses
    var sources := ImporterMesh.new()
    for source in job.sources:
        var arrays: Array = source["arrays"]
        _transform_arrays(arrays, source["xform"], source["primitive"])
        if job.parts:
            source["flags"] = job.parts.bind_surface(arrays, source["flags"], source["marks"])
        if poses:
            poses.bind_surface(arrays, source["node"], source["xform"])
        # The surface name only serves as a merge key.
        sources.add_surface(
            source["primitive"], arrays, [], {}, source["material"], source["rig"], source["flags"]
        )
    # LODs are generated per source surface: every part then drops detail at its
    # own error, which gives a merged surface finer steps than decimating it whole.
    # The split angle is unused by the engine.
    job.clip_set = poses.bake() if poses else null
    sources.generate_lods(
        LOD_NORMAL_MERGE_ANGLE, 0.0, Array(poses.stress_pose()) if job.clip_set else []
    )
    for group: PackedInt32Array in _group_sources(sources):
        job.surfaces.append(_merge_surface(sources, group))


## Creates the mesh, the pose texture and the materials.
static func finish_job(job: Job) -> Dictionary:
    var mesh := ArrayMesh.new()
    if job.clip_set:
        job.clip_set.upload()
    for s in job.surfaces.size():
        var surface := job.surfaces[s]
        mesh.add_surface_from_arrays(
            surface["primitive"], surface["arrays"], [], surface["lods"], surface["format"]
        )
        var material: Material = surface["material"]
        if job.clip_set:
            material = job.clip_set.animate_material(material)
        elif job.parts:
            material = TeamColor.moving_material(material)
        mesh.surface_set_material(s, material)
    if job.parts:
        job.parts.attach(mesh)
    var remappable := PackedInt32Array()
    if job.is_remappable:
        remappable = PackedInt32Array(range(mesh.get_surface_count()))
    return {"mesh": mesh, "remappable_surfaces": remappable, "clip_set": job.clip_set}


static func _collect_meshes(node: Node, parent_xform: Transform3D, job: Job) -> void:
    var xform := parent_xform
    if node is Node3D:
        xform = parent_xform * (node as Node3D).transform
    if node is MeshInstance3D:
        _collect_mesh_instance(node as MeshInstance3D, xform, job)
    for child in node.get_children():
        _collect_meshes(child, xform, job)


static func _collect_mesh_instance(mi: MeshInstance3D, xform: Transform3D, job: Job) -> void:
    var src := mi.mesh
    if src == null:
        return
    var marks := MovingParts.find_marks(mi)
    if job.parts == null and not marks.is_empty():
        job.parts = MovingParts.new()
    for s in src.get_surface_count():
        var arrays := src.surface_get_arrays(s)
        var vertices: Variant = arrays[Mesh.ARRAY_VERTEX]
        if not (vertices is PackedVector3Array and not vertices.is_empty()):
            continue
        # PrimitiveMesh (BoxMesh etc.) surfaces are always plain triangles; only
        # ArrayMesh exposes per-surface primitive type and format getters.
        var primitive := Mesh.PRIMITIVE_TRIANGLES
        var flags: int = 0
        if src is ArrayMesh:
            primitive = (src as ArrayMesh).surface_get_primitive_type(s)
            flags = (src as ArrayMesh).surface_get_format(s) & _FORMAT_FLAGS_MASK
        # Bone indices of different skins or skeletons mean different bones, so such
        # surfaces must not merge. Posed surfaces share one palette.
        var rig := ""
        if job.poses:
            flags &= ~Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS
        elif arrays[Mesh.ARRAY_BONES] != null:
            rig = str([mi.skin, mi.get_node_or_null(mi.skeleton) as Skeleton3D])
        var source: Dictionary = {
            "primitive": primitive,
            "arrays": arrays,
            # Converted before grouping: surfaces merge by the material they end up with.
            "material": TeamColor.shared_material(mi.get_active_material(s)),
            "rig": rig,
            "flags": flags,
            "node": mi,
            "xform": xform,
            "marks": marks,
        }
        job.sources.append(source)


## Bakes `xform` into one surface's arrays, in place.
static func _transform_arrays(
    arrays: Array, xform: Transform3D, primitive: Mesh.PrimitiveType
) -> void:
    var basis := xform.basis
    var mirrored := basis.determinant() < 0.0
    arrays[Mesh.ARRAY_VERTEX] = xform * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)

    if arrays[Mesh.ARRAY_NORMAL] is PackedVector3Array:
        # Normals need the inverse transpose. The cofactor matrix is the same up
        # to length and the determinant's sign, and is safe for a zero scale.
        var cofactor := Basis(
            basis.y.cross(basis.z), basis.z.cross(basis.x), basis.x.cross(basis.y)
        )
        var facing := -1.0 if mirrored else 1.0
        var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
        for i in normals.size():
            normals[i] = (cofactor * normals[i]).normalized() * facing
        arrays[Mesh.ARRAY_NORMAL] = normals

    if arrays[Mesh.ARRAY_TANGENT] is PackedFloat32Array:
        var tangents: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
        for i in range(0, tangents.size(), 4):
            var tangent := Vector3(tangents[i], tangents[i + 1], tangents[i + 2])
            tangent = (basis * tangent).normalized()
            tangents[i] = tangent.x
            tangents[i + 1] = tangent.y
            tangents[i + 2] = tangent.z
            if mirrored:
                tangents[i + 3] = -tangents[i + 3]
        arrays[Mesh.ARRAY_TANGENT] = tangents

    if primitive != Mesh.PRIMITIVE_TRIANGLES:
        return
    # LOD generation and merging both need an index array.
    if arrays[Mesh.ARRAY_INDEX] == null:
        arrays[Mesh.ARRAY_INDEX] = PackedInt32Array(
            range((arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
        )
    if mirrored:
        # A mirroring transform turns front faces into back faces. Reversing the
        # whole list flips the winding of every triangle.
        var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
        indices.reverse()
        arrays[Mesh.ARRAY_INDEX] = indices


## Groups source surfaces that can share one draw call: same material, vertex
## channels, formats and rig. Only triangle lists can be concatenated safely.
static func _group_sources(sources: ImporterMesh) -> Array:
    var groups: Dictionary = {}
    for s in sources.get_surface_count():
        var arrays := sources.get_surface_arrays(s)
        var channels: int = 0
        for channel in Mesh.ARRAY_INDEX:
            if arrays[channel] != null:
                channels |= 1 << channel
        var key: Array = [
            sources.get_surface_material(s),
            channels,
            sources.get_surface_format(s),
            sources.get_surface_name(s),
        ]
        if sources.get_surface_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES:
            key.append(s)
        var group: PackedInt32Array = groups.get(key, PackedInt32Array())
        group.append(s)
        groups[key] = group
    return groups.values()


static func _merge_surface(sources: ImporterMesh, group: PackedInt32Array) -> Dictionary:
    var first := group[0]
    var merged := sources.get_surface_arrays(first)
    # One Array per source: [index buffer, LOD 1 buffer, ...], with matching errors.
    var levels: Array[Array] = []
    var errors: Array[PackedFloat32Array] = []
    if sources.get_surface_primitive_type(first) == Mesh.PRIMITIVE_TRIANGLES:
        var vertex_count: int = 0
        var indices := PackedInt32Array()
        for s in group:
            var arrays := sources.get_surface_arrays(s)
            var source_levels: Array = [_offset_indices(arrays[Mesh.ARRAY_INDEX], vertex_count)]
            var source_errors := PackedFloat32Array([0.0])
            for lod in sources.get_surface_lod_count(s):
                if sources.get_surface_lod_size(s, lod) > LOD_MAX_ERROR:
                    break
                source_levels.append(
                    _offset_indices(sources.get_surface_lod_indices(s, lod), vertex_count)
                )
                source_errors.append(sources.get_surface_lod_size(s, lod))
            levels.append(source_levels)
            errors.append(source_errors)
            indices.append_array(source_levels[0])
            vertex_count += arrays[Mesh.ARRAY_VERTEX].size()
            if s != first:
                for channel in Mesh.ARRAY_INDEX:
                    if arrays[channel] != null:
                        merged[channel].append_array(arrays[channel])
        merged[Mesh.ARRAY_INDEX] = indices
    return {
        "primitive": sources.get_surface_primitive_type(first),
        "arrays": merged,
        "lods": _merge_lods(levels, errors),
        "material": sources.get_surface_material(first),
        "format": sources.get_surface_format(first),
    }


static func _offset_indices(indices: PackedInt32Array, offset: int) -> PackedInt32Array:
    if offset > 0:
        for i in indices.size():
            indices[i] += offset
    return indices


## Combines per-source LODs into `{error: indices}` for the merged surface. At
## each error, every source uses its coarsest level within that error, which is
## what the engine would pick if the sources were still separate surfaces.
static func _merge_lods(levels: Array[Array], errors: Array[PackedFloat32Array]) -> Dictionary:
    var thresholds: Dictionary = {}
    var last_size: int = 0
    for i in levels.size():
        last_size += levels[i][0].size()
        for error in errors[i]:
            thresholds[error] = true
    thresholds.erase(0.0)
    var sorted_thresholds := thresholds.keys()
    sorted_thresholds.sort()
    var lods: Dictionary = {}
    for threshold: float in sorted_thresholds:
        var indices := PackedInt32Array()
        for i in levels.size():
            indices.append_array(levels[i][errors[i].bsearch(threshold, false) - 1])
        if indices.size() <= last_size * LOD_MAX_INDEX_RATIO:
            lods[threshold] = indices
            last_size = indices.size()
    return lods
