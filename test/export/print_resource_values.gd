extends SceneTree

# Writes every stored value of every .tres file and the text of every .toml file of the project
# to a text file, one per line.
# CI runs it on the project and on an exported pack and compares the two files (#706):
#   redot --headless -s test/export/print_resource_values.gd -- <output file>

var _lines: PackedStringArray = PackedStringArray()


func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var paths: Array[String] = []
    _collect("res://", paths)
    paths.sort()
    if args.size() != 1 or paths.is_empty():
        push_error("needs one output file and a project with resources")
        quit(1)
        return
    var exit_code := 0
    for path in paths:
        if path.ends_with(".toml"):
            _lines.append("%s = %s" % [path, FileAccess.get_file_as_string(path).c_escape()])
            continue
        var resource := load(path)
        if resource == null:
            # The comparison would not notice it: the pack cannot load it either.
            push_error(path + " cannot be loaded")
            exit_code = 1
        else:
            _add_resource(path, resource)
    var file := FileAccess.open(args[0], FileAccess.WRITE)
    if file == null:
        push_error("cannot write " + args[0])
        quit(1)
        return
    file.store_string("\n".join(_lines) + "\n")
    file.close()
    print("%d resources, %d values" % [paths.size(), _lines.size()])
    quit(exit_code)


func _collect(dir: String, paths: Array[String]) -> void:
    for sub_dir in DirAccess.get_directories_at(dir):
        if not sub_dir.begins_with("."):
            _collect(dir.path_join(sub_dir), paths)
    for file_name in DirAccess.get_files_at(dir):
        var resource_name := file_name.trim_suffix(".remap")
        if resource_name.get_extension() in ["tres", "toml"]:
            paths.append(dir.path_join(resource_name))


func _add_resource(label: String, resource: Resource) -> void:
    _lines.append("%s = %s" % [label, resource.get_class()])
    for property in resource.get_property_list():
        if property["usage"] & PROPERTY_USAGE_STORAGE:
            _add_value("%s.%s" % [label, property["name"]], resource.get(property["name"]))


func _add_value(label: String, value: Variant) -> void:
    if value == null:
        _lines.append(label + " = null")
    elif value is Resource:
        # A resource with a file of its own has its own lines.
        if value.resource_path.is_empty() or value.resource_path.contains("::"):
            _add_resource(label, value)
        else:
            _lines.append("%s = %s" % [label, value.resource_path])
    elif value is Array:
        _lines.append("%s = %d entries" % [label, value.size()])
        for i: int in value.size():
            _add_value("%s[%d]" % [label, i], value[i])
    elif value is Dictionary:
        _lines.append("%s = %d entries" % [label, value.size()])
        for key: Variant in value:
            _add_value("%s[%s]" % [label, key], value[key])
    else:
        _lines.append("%s = %s" % [label, var_to_str(value).c_escape()])
