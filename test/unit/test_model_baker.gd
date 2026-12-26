extends Node

# ModelBaker must collapse a GLB's subnode tree into one ArrayMesh with one
# surface per material, without losing materials, vertices, orientation or
# bounds, give it LODs, and cache the bake per model path.

const MODEL_PATH := "res://games/ts/assets/models/nod_buggy01.glb"


func _tree() -> SceneTree:
    return Engine.get_main_loop() as SceneTree


## Records every material used below `node` and returns its triangle count.
func _scan_model(node: Node, materials: Dictionary) -> int:
    var triangles := 0
    if node is MeshInstance3D:
        var mi := node as MeshInstance3D
        for s in mi.mesh.get_surface_count():
            materials[mi.get_active_material(s)] = true
            triangles += mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX].size() / 3
    for child in node.get_children():
        triangles += _scan_model(child, materials)
    return triangles


func _instance(mesh: Mesh, material: Material, xform := Transform3D.IDENTITY) -> MeshInstance3D:
    var mi := MeshInstance3D.new()
    mi.mesh = mesh
    mi.material_override = material
    mi.transform = xform
    return mi


func _bake(children: Array[MeshInstance3D], parent_xform := Transform3D.IDENTITY) -> ArrayMesh:
    var root := Node3D.new()
    var pivot := Node3D.new()
    pivot.transform = parent_xform
    root.add_child(pivot)
    for child in children:
        pivot.add_child(child)
    var mesh: ArrayMesh = ModelBaker.bake_merged_mesh(root, false).get("mesh")
    root.free()
    return mesh


## `[[error, indices], ...]` as the renderer stores them, finest first.
func _lods(mesh: ArrayMesh, surface: int) -> Array:
    var data := RenderingServer.mesh_get_surface(mesh.get_rid(), surface)
    var lods: Array = []
    for lod: Dictionary in data.get("lods", []):
        var bytes: PackedByteArray = lod["index_data"]
        var indices := PackedInt32Array()
        for i in range(0, bytes.size(), 2):
            indices.append(bytes.decode_u16(i))
        lods.append([lod["edge_length"], indices])
    return lods


## Triangles whose winding (clockwise is front-facing) disagrees with the normal
## of their first vertex.
func _inside_out_triangles(arrays: Array, indices: PackedInt32Array) -> int:
    var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
    var wrong := 0
    for i in range(0, indices.size(), 3):
        var a := verts[indices[i]]
        var face := (verts[indices[i + 2]] - a).cross(verts[indices[i + 1]] - a)
        if face.length() > 1e-6 and face.dot(normals[indices[i]]) <= 0.0:
            wrong += 1
    return wrong


## One triangle with the given extra channels.
func _triangle(channels: Dictionary, flags: int = 0) -> ArrayMesh:
    var arrays: Array = []
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.UP])
    for channel: int in channels:
        arrays[channel] = channels[channel]
    var mesh := ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, flags)
    return mesh


func test_bake_keeps_one_surface_per_material():
    var result := ModelBaker.bake_model(MODEL_PATH, false)
    var mesh: ArrayMesh = result.get("mesh")
    TestHelper.assert_true(mesh != null, "baked mesh exists")
    TestHelper.assert_true(mesh.get_surface_count() > 0, "baked mesh has surfaces")
    var scene := load(MODEL_PATH) as PackedScene
    var instance := scene.instantiate()
    var materials: Dictionary = {}
    var expected_triangles := _scan_model(instance, materials)
    instance.free()
    TestHelper.assert_eq(mesh.get_surface_count(), materials.size(), "one surface per material")
    var triangles := 0
    for s in mesh.get_surface_count():
        triangles += mesh.surface_get_array_index_len(s) / 3
    TestHelper.assert_eq(triangles, expected_triangles, "no triangle lost")
    _finish()


func test_bake_preserves_materials():
    var result := ModelBaker.bake_model(MODEL_PATH, false)
    var mesh: ArrayMesh = result.get("mesh")
    var missing := 0
    for s in mesh.get_surface_count():
        if mesh.surface_get_material(s) == null:
            missing += 1
    TestHelper.assert_true(missing == 0, "all surfaces keep a material (missing=%d)" % missing)
    _finish()


func test_bake_has_nonempty_vertices_and_aabb():
    var result := ModelBaker.bake_model(MODEL_PATH, false)
    var mesh: ArrayMesh = result.get("mesh")
    var aabb := mesh.get_aabb()
    TestHelper.assert_true(
        aabb.size.x > 0.0 and aabb.size.y > 0.0 and aabb.size.z > 0.0, "non-zero AABB"
    )
    TestHelper.assert_true(mesh.surface_get_array_len(0) > 0, "vertex array non-empty")
    _finish()


func test_bake_cache_reuse():
    var first := ModelBaker.bake_model(MODEL_PATH, false)
    var second := ModelBaker.bake_model(MODEL_PATH, false)
    TestHelper.assert_true(
        first.get("mesh") == second.get("mesh"), "second bake reuses cached mesh"
    )
    _finish()


func test_bake_records_remappable_surfaces():
    var scene := load(MODEL_PATH) as PackedScene
    var instance := scene.instantiate() as Node3D
    var result := ModelBaker.bake_merged_mesh(instance, true)
    var surfaces: PackedInt32Array = result.get("remappable_surfaces")
    var mesh: ArrayMesh = result.get("mesh")
    instance.free()
    TestHelper.assert_eq(
        surfaces.size(), mesh.get_surface_count(), "remappable flag records every surface"
    )
    _finish()


func test_bake_transforms_subnode_offsets():
    # A subnode offset by (2,0,0) must bake its vertices to +2 on x.
    var root := Node3D.new()
    var mi := MeshInstance3D.new()
    mi.mesh = BoxMesh.new()
    mi.position = Vector3(2.0, 0.0, 0.0)
    root.add_child(mi)
    var result := ModelBaker.bake_merged_mesh(root, false)
    var mesh: ArrayMesh = result.get("mesh")
    var verts: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    var min_x := INF
    var max_x := -INF
    for v in verts:
        min_x = minf(min_x, v.x)
        max_x = maxf(max_x, v.x)
    TestHelper.assert_true(
        absf((min_x + max_x) / 2.0 - 2.0) < 0.01, "vertices shifted by subnode offset"
    )
    mi.free()
    root.free()
    _finish()


func test_bake_rotates_subnode_normals():
    # A 90-degree Z rotation maps the +X face normal to +Y.
    var root := Node3D.new()
    var mi := MeshInstance3D.new()
    mi.mesh = BoxMesh.new()
    mi.rotation_degrees = Vector3(0.0, 0.0, 90.0)
    root.add_child(mi)
    var result := ModelBaker.bake_merged_mesh(root, false)
    var mesh: ArrayMesh = result.get("mesh")
    var normals: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
    var found := false
    for n in normals:
        if n.distance_to(Vector3(0.0, 1.0, 0.0)) < 0.01:
            found = true
            break
    TestHelper.assert_true(found, "subnode rotation transforms normals")
    mi.free()
    root.free()
    _finish()


func test_bake_surface_without_normals_or_tangents():
    # A surface with only vertices+indices must bake without crashing.
    var src := ArrayMesh.new()
    var arr: Array = []
    arr.resize(Mesh.ARRAY_MAX)
    arr[Mesh.ARRAY_VERTEX] = PackedVector3Array(
        [Vector3.ZERO, Vector3(1.0, 0.0, 0.0), Vector3(0.0, 1.0, 0.0)]
    )
    arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2])
    src.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
    var root := Node3D.new()
    var mi := MeshInstance3D.new()
    mi.mesh = src
    mi.position = Vector3(1.0, 2.0, 3.0)
    root.add_child(mi)
    var result := ModelBaker.bake_merged_mesh(root, false)
    var mesh: ArrayMesh = result.get("mesh")
    TestHelper.assert_eq(mesh.get_surface_count(), 1, "surface baked without normals/tangents")
    var verts: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    TestHelper.assert_true(
        verts[0].is_equal_approx(Vector3(1.0, 2.0, 3.0)), "vertex transformed with no normals"
    )
    mi.free()
    root.free()
    _finish()


func test_shared_material_surfaces_merge_without_loss():
    var material := StandardMaterial3D.new()
    var box := BoxMesh.new()
    var left := Transform3D(Basis(), Vector3(-5.0, 0.0, 0.0))
    var right := Transform3D(Basis(), Vector3(5.0, 0.0, 0.0))
    var mesh := _bake([_instance(box, material, left), _instance(box, material, right)])
    TestHelper.assert_eq(mesh.get_surface_count(), 1, "shared material gives one surface")
    TestHelper.assert_eq(mesh.surface_get_material(0), material, "merged surface keeps material")
    var source := box.surface_get_arrays(0)
    var merged := mesh.surface_get_arrays(0)
    var count: int = source[Mesh.ARRAY_VERTEX].size()
    TestHelper.assert_eq(merged[Mesh.ARRAY_VERTEX].size(), count * 2, "all vertices kept")
    var mismatches := 0
    for i in count * 2:
        var offset := Vector3(-5.0 if i < count else 5.0, 0.0, 0.0)
        var vertex: Vector3 = source[Mesh.ARRAY_VERTEX][i % count] + offset
        if (
            not merged[Mesh.ARRAY_VERTEX][i].is_equal_approx(vertex)
            or merged[Mesh.ARRAY_NORMAL][i].distance_to(source[Mesh.ARRAY_NORMAL][i % count]) > 0.01
            or not merged[Mesh.ARRAY_TEX_UV][i].is_equal_approx(
                source[Mesh.ARRAY_TEX_UV][i % count]
            )
        ):
            mismatches += 1
    TestHelper.assert_eq(mismatches, 0, "vertices, normals and UVs kept in source order")
    var indices: PackedInt32Array = merged[Mesh.ARRAY_INDEX]
    TestHelper.assert_eq(indices.size(), 72, "two boxes are 24 triangles")
    var bridging := 0
    for i in range(0, indices.size(), 3):
        var x: float = merged[Mesh.ARRAY_VERTEX][indices[i]].x
        for k in [1, 2]:
            if signf(merged[Mesh.ARRAY_VERTEX][indices[i + k]].x) != signf(x):
                bridging += 1
    TestHelper.assert_eq(bridging, 0, "no triangle connects the two boxes")


func test_different_materials_stay_separate():
    var red := StandardMaterial3D.new()
    var blue := StandardMaterial3D.new()
    var box := BoxMesh.new()
    var mesh := _bake([_instance(box, red), _instance(box, blue), _instance(box, red)])
    TestHelper.assert_eq(mesh.get_surface_count(), 2, "one surface per material")
    TestHelper.assert_eq(mesh.surface_get_material(0), red, "first surface keeps its material")
    TestHelper.assert_eq(mesh.surface_get_array_len(0), 48, "the red surface holds both red boxes")
    TestHelper.assert_eq(mesh.surface_get_material(1), blue, "second surface keeps its material")


func test_skinned_surfaces_keep_bones_and_do_not_merge_with_rigid_ones():
    var material := StandardMaterial3D.new()
    var bones := {
        Mesh.ARRAY_BONES: PackedInt32Array([3, 0, 0, 0, 3, 0, 0, 0, 5, 0, 0, 0]),
        Mesh.ARRAY_WEIGHTS: PackedFloat32Array([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]),
    }
    var skinned := _triangle(bones)
    var mesh := _bake(
        [
            _instance(skinned, material),
            _instance(_triangle({}), material),
            _instance(skinned, material),
        ]
    )
    TestHelper.assert_eq(mesh.get_surface_count(), 2, "skinned and rigid surfaces stay apart")
    var arrays := mesh.surface_get_arrays(0)
    TestHelper.assert_eq(arrays[Mesh.ARRAY_VERTEX].size(), 6, "skinned surfaces merge together")
    var expected: PackedInt32Array = bones[Mesh.ARRAY_BONES] + bones[Mesh.ARRAY_BONES]
    TestHelper.assert_eq(arrays[Mesh.ARRAY_BONES], expected, "bone indices pass through")
    TestHelper.assert_eq(arrays[Mesh.ARRAY_WEIGHTS].size(), 24, "bone weights pass through")
    TestHelper.assert_eq(
        mesh.surface_get_arrays(1)[Mesh.ARRAY_BONES], null, "the rigid surface gets no bones"
    )


func test_surfaces_of_different_skins_stay_separate():
    # A bone index only has a meaning together with its skin and skeleton.
    var material := StandardMaterial3D.new()
    var skinned := _triangle(
        {
            Mesh.ARRAY_BONES: PackedInt32Array([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]),
            Mesh.ARRAY_WEIGHTS: PackedFloat32Array([1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]),
        }
    )
    var skins: Array[Skin] = [Skin.new(), Skin.new()]
    for case: Array in [
        # [skin and skeleton of the first mesh, of the second mesh, surfaces, label]
        [Vector2i(0, 0), Vector2i(0, 0), 1, "one skin and skeleton merges"],
        [Vector2i(0, 0), Vector2i(1, 0), 2, "two skins stay apart"],
        [Vector2i(0, 0), Vector2i(0, 1), 2, "one skin on two skeletons stays apart"],
    ]:
        var root := Node3D.new()
        var skeletons: Array[Skeleton3D] = [Skeleton3D.new(), Skeleton3D.new()]
        for skeleton in skeletons:
            root.add_child(skeleton)
        for rig: Vector2i in [case[0], case[1]]:
            var mi := _instance(skinned, material)
            mi.skin = skins[rig.x]
            skeletons[rig.y].add_child(mi)
        var mesh: ArrayMesh = ModelBaker.bake_merged_mesh(root, false).get("mesh")
        root.free()
        TestHelper.assert_eq(mesh.get_surface_count(), case[2], case[3])


func test_surfaces_with_different_vertex_formats_stay_separate():
    var coloured := _triangle(
        {Mesh.ARRAY_COLOR: PackedColorArray([Color.RED, Color.GREEN, Color.BLUE])}
    )
    _assert_kept_apart(coloured, _triangle({}), Mesh.ARRAY_COLOR, "vertex colours")
    var two := _triangle(
        {Mesh.ARRAY_CUSTOM0: PackedFloat32Array([1, 2, 3, 4, 5, 6])},
        Mesh.ARRAY_CUSTOM_RG_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
    )
    var three := _triangle(
        {Mesh.ARRAY_CUSTOM0: PackedFloat32Array([1, 2, 3, 4, 5, 6, 7, 8, 9])},
        Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
    )
    _assert_kept_apart(two, three, Mesh.ARRAY_CUSTOM0, "custom channel")
    var weights: Array[ArrayMesh] = []
    for per_vertex: int in [4, 8]:
        var bones := PackedInt32Array()
        var influence := PackedFloat32Array()
        for i in 3 * per_vertex:
            bones.append(i)
            influence.append(1.0 if i % per_vertex == 0 else 0.0)
        var flags := Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if per_vertex == 8 else 0
        weights.append(_triangle({Mesh.ARRAY_BONES: bones, Mesh.ARRAY_WEIGHTS: influence}, flags))
    _assert_kept_apart(weights[0], weights[1], Mesh.ARRAY_BONES, "bone weights")


func _assert_kept_apart(first: ArrayMesh, second: ArrayMesh, channel: int, label: String) -> void:
    var mesh := _bake([_instance(first, null), _instance(second, null)])
    TestHelper.assert_eq(mesh.get_surface_count(), 2, "%s: two surfaces" % label)
    if mesh.get_surface_count() != 2:
        return
    for s: int in 2:
        TestHelper.assert_eq(
            mesh.surface_get_arrays(s)[channel],
            [first, second][s].surface_get_arrays(0)[channel],
            "%s: values of surface %d kept" % [label, s]
        )


func test_line_surfaces_keep_their_primitive_and_stay_separate():
    var arrays: Array = []
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.UP])
    var strip := ArrayMesh.new()
    strip.add_surface_from_arrays(Mesh.PRIMITIVE_LINE_STRIP, arrays)
    var mesh := _bake([_instance(strip, null), _instance(strip, null)])
    TestHelper.assert_eq(mesh.get_surface_count(), 2, "line strips are not joined")
    for s in mesh.get_surface_count():
        TestHelper.assert_eq(
            mesh.surface_get_primitive_type(s), Mesh.PRIMITIVE_LINE_STRIP, "still a line strip"
        )
        TestHelper.assert_eq(mesh.surface_get_array_len(s), 3, "all points kept")


func test_custom_channel_format_survives():
    # The glTF importer stores a third UV set as a float CUSTOM0 channel.
    var uv3 := PackedFloat32Array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    var flags := Mesh.ARRAY_CUSTOM_RG_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT
    var mesh := _bake([_instance(_triangle({Mesh.ARRAY_CUSTOM0: uv3}, flags), null)])
    TestHelper.assert_eq(mesh.get_surface_count(), 1, "surface with a custom channel is baked")
    if mesh.get_surface_count() == 1:
        TestHelper.assert_eq(
            mesh.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM0], uv3, "custom channel values kept"
        )


func test_dense_mesh_gets_lods_under_transformed_subnode():
    var sphere := SphereMesh.new()
    sphere.radius = 0.5
    sphere.height = 1.0
    var offset := Transform3D(Basis(), Vector3(10.0, 0.0, 0.0))
    var plain := _bake([_instance(sphere, null, offset)])
    # The parent turns +X into +Y and halves the size: centre (0, 5, 0), radius 0.25.
    var turned := Transform3D(Basis(Vector3.BACK, PI / 2.0).scaled(Vector3.ONE * 0.5), Vector3.ZERO)
    var mesh := _bake([_instance(sphere, null, offset)], turned)
    var lods := _lods(mesh, 0)
    TestHelper.assert_true(lods.size() > 0, "dense surface has LODs")
    var verts: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    var previous := mesh.surface_get_array_index_len(0)
    for lod: Array in lods:
        var indices: PackedInt32Array = lod[1]
        TestHelper.assert_true(
            indices.size() > 0 and indices.size() < previous, "each LOD has fewer triangles"
        )
        previous = indices.size()
        var bounds := AABB(verts[indices[0]], Vector3.ZERO)
        for index in indices:
            bounds = bounds.expand(verts[index])
        TestHelper.assert_true(
            bounds.get_center().distance_to(Vector3(0.0, 5.0, 0.0)) < 0.1, "LOD is in place"
        )
        TestHelper.assert_true(
            absf(bounds.get_longest_axis_size() - 0.5) < 0.1, "LOD keeps the baked size"
        )
    var plain_lods := _lods(plain, 0)
    TestHelper.assert_true(plain_lods.size() > 0, "unscaled sphere has LODs")
    if lods.size() > 0 and plain_lods.size() > 0:
        TestHelper.assert_true(
            absf(lods[0][0] / plain_lods[0][0] - 0.5) < 0.05, "LOD error follows the baked scale"
        )


func test_merged_surface_lods_cover_every_source():
    var material := StandardMaterial3D.new()
    var sphere := SphereMesh.new()
    var left := Transform3D(Basis(), Vector3(-5.0, 0.0, 0.0))
    var right := Transform3D(Basis().scaled(Vector3.ONE * 0.2), Vector3(5.0, 0.0, 0.0))
    var mesh := _bake([_instance(sphere, material, left), _instance(sphere, material, right)])
    TestHelper.assert_eq(mesh.get_surface_count(), 1, "spheres merge")
    var verts: PackedVector3Array = mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
    var lods := _lods(mesh, 0)
    TestHelper.assert_true(lods.size() > 0, "merged surface has LODs")
    for lod: Array in lods:
        var sides := {}
        for index: int in lod[1]:
            sides[signf(verts[index].x)] = true
        TestHelper.assert_eq(sides.size(), 2, "both spheres are present in every LOD")


func test_merged_lods_match_the_lods_of_separate_parts():
    # Two equal parts must step down together, at the errors the engine gives one
    # part. Coarser levels than a pixel at the widest zoom are cut off.
    var material := StandardMaterial3D.new()
    var sphere := SphereMesh.new()
    var part := ImporterMesh.new()
    part.add_surface(Mesh.PRIMITIVE_TRIANGLES, sphere.surface_get_arrays(0))
    part.generate_lods(20.0, 0.0, [])
    var expected := PackedInt32Array()
    var errors := PackedFloat32Array()
    for lod in part.get_surface_lod_count(0):
        if part.get_surface_lod_size(0, lod) < 50.0 / 720.0:
            expected.append(part.get_surface_lod_indices(0, lod).size() * 2)
            errors.append(part.get_surface_lod_size(0, lod))
    var lods := _lods(_bake([_instance(sphere, material), _instance(sphere, material)]), 0)
    var got := PackedInt32Array()
    for lod: Array in lods:
        got.append(lod[1].size())
    TestHelper.assert_true(expected.size() > 1, "one sphere has several LODs")
    TestHelper.assert_eq(got, expected, "each merged LOD is that LOD of both parts")
    if got.size() == expected.size():
        for i in lods.size():
            # Rounding in the baked normals shifts the engine's error a little.
            TestHelper.assert_true(
                absf(lods[i][0] / errors[i] - 1.0) < 0.15, "LOD %d keeps its error" % i
            )


func test_coarsest_lod_stays_within_a_pixel_at_the_widest_zoom():
    # The shadow pass always takes the coarsest LOD, so it must stay close to the
    # real shape. Widest zoom: orthographic height 50 on a 1280x720 viewport.
    var pixel := 50.0 / 720.0
    var sphere := SphereMesh.new()
    sphere.radius = 1.0
    sphere.height = 2.0
    var unlimited := ImporterMesh.new()
    unlimited.add_surface(Mesh.PRIMITIVE_TRIANGLES, sphere.surface_get_arrays(0))
    unlimited.generate_lods(20.0, 0.0, [])
    var last := unlimited.get_surface_lod_count(0) - 1
    TestHelper.assert_true(
        unlimited.get_surface_lod_size(0, last) > pixel * 2.0, "the engine would go coarser"
    )
    var lods := _lods(_bake([_instance(sphere, null)]), 0)
    TestHelper.assert_true(lods.size() > 0, "sphere has LODs")
    for lod: Array in lods:
        TestHelper.assert_true(lod[0] <= pixel * 1.05, "LOD error %f within a pixel" % lod[0])


func test_mirrored_subnode_keeps_faces_outward():
    var sphere := SphereMesh.new()
    var mirror := Transform3D(Basis.from_scale(Vector3(-1.0, 1.0, 1.0)), Vector3.ZERO)
    for xform: Transform3D in [Transform3D.IDENTITY, mirror]:
        var mesh := _bake([_instance(sphere, null)], xform)
        var arrays := mesh.surface_get_arrays(0)
        var label := "mirrored" if xform == mirror else "plain"
        TestHelper.assert_eq(
            _inside_out_triangles(arrays, arrays[Mesh.ARRAY_INDEX]), 0, "%s faces outward" % label
        )
        for i: int in [0, 500, 1500]:
            var outward: Vector3 = arrays[Mesh.ARRAY_VERTEX][i].normalized()
            TestHelper.assert_true(
                outward.dot(arrays[Mesh.ARRAY_NORMAL][i]) > 0.99, "%s normal outward" % label
            )
        for lod: Array in _lods(mesh, 0):
            TestHelper.assert_eq(
                _inside_out_triangles(arrays, lod[1]), 0, "%s LOD faces outward" % label
            )


func test_mirrored_subnode_flips_bitangent():
    # Mirroring X must mirror the bitangent, cross(normal, tangent) * w, as well.
    var box := BoxMesh.new()
    var source := box.surface_get_arrays(0)
    var mirror := Transform3D(Basis.from_scale(Vector3(-1.0, 1.0, 1.0)), Vector3.ZERO)
    var baked := _bake([_instance(box, null, mirror)]).surface_get_arrays(0)
    var wrong := 0
    for i in source[Mesh.ARRAY_VERTEX].size():
        var expected := _bitangent(source, i) * Vector3(-1.0, 1.0, 1.0)
        if _bitangent(baked, i).distance_to(expected) > 0.01:
            wrong += 1
    TestHelper.assert_eq(wrong, 0, "bitangents follow the mirror")


func _bitangent(arrays: Array, i: int) -> Vector3:
    var t: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
    var tangent := Vector3(t[i * 4], t[i * 4 + 1], t[i * 4 + 2])
    return arrays[Mesh.ARRAY_NORMAL][i].cross(tangent) * t[i * 4 + 3]


func test_non_uniform_scale_keeps_normals_perpendicular():
    # A box turned 45 degrees and then stretched along X: its slanted faces must
    # still have normals perpendicular to the stretched face.
    var turned := Transform3D(Basis(Vector3.UP, PI / 4.0), Vector3.ZERO)
    var stretch := Transform3D(Basis.from_scale(Vector3(4.0, 1.0, 1.0)), Vector3.ZERO)
    var arrays := _bake([_instance(BoxMesh.new(), null, turned)], stretch).surface_get_arrays(0)
    var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
    var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
    var wrong := 0
    for i in range(0, indices.size(), 3):
        var a := verts[indices[i]]
        var face := (verts[indices[i + 2]] - a).cross(verts[indices[i + 1]] - a).normalized()
        if face.dot(normals[indices[i]]) < 0.999:
            wrong += 1
    TestHelper.assert_eq(wrong, 0, "normals match the stretched faces")


func test_unindexed_triangles_merge_with_indexed_ones():
    var indexed := _triangle({Mesh.ARRAY_INDEX: PackedInt32Array([0, 1, 2])})
    var mesh := _bake([_instance(_triangle({}), null), _instance(indexed, null)])
    TestHelper.assert_eq(mesh.get_surface_count(), 1, "indexing does not block merging")
    TestHelper.assert_eq(
        mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX],
        PackedInt32Array([0, 1, 2, 3, 4, 5]),
        "missing indices are filled in"
    )


func test_root_transform_is_left_to_the_caller():
    var root := MeshInstance3D.new()
    root.mesh = _triangle({})
    root.position = Vector3(7.0, 0.0, 0.0)
    var mesh: ArrayMesh = ModelBaker.bake_merged_mesh(root, false).get("mesh")
    root.free()
    TestHelper.assert_eq(
        mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX],
        PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.UP]),
        "vertices stay relative to the root"
    )


func test_empty_model_bakes_to_an_empty_mesh():
    var mesh := _bake([])
    TestHelper.assert_true(mesh != null, "a model without meshes still gives a mesh")
    TestHelper.assert_eq(mesh.get_surface_count(), 0, "and it has no surfaces")


func _finish() -> void:
    pass
