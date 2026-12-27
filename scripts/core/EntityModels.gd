class_name EntityModels extends RefCounted

## Which model files an entity can show. The one place that knows it, so that
## whoever loads models ahead of time loads all of them.


## Every model of the entities in `list`, of what they deploy or undeploy into and of
## what they look like at a refinery, once each. Entries may be null.
static func of_entities(list: Array) -> Array[String]:
    var paths: Array[String] = []
    for data: EntityData in list:
        if data == null:
            continue
        for shown: EntityData in [
            data,
            EntityFactory.get_entity_data(data.deploys_into),
            EntityFactory.get_entity_data(data.undeploys_into),
            EntityFactory.get_entity_data(data.unloading_class),
        ]:
            if shown and shown.art_data:
                for path in of_art(shown.art_data, shown.entity_type):
                    if path not in paths:
                        paths.append(path)
    return paths


## The body first, then what is shown on or instead of it: damaged body, turrets
## and clips, once each. Resolved for the active theater.
static func of_art(art: ArtData, entity_type: int) -> Array[String]:
    var authored: Array[String] = [art.model_path]
    # Units draw no damaged body.
    if not StatsComponent.is_unit_type(entity_type):
        authored.append(art.damaged_model_path)
    for socket in art.sockets:
        if socket:
            authored.append(socket.model_path)
    for clip in art.animations:
        if clip == null or clip.is_body_clip():
            continue
        authored.append(clip.model_path)
        if clip.has_damaged_model():
            authored.append(clip.damaged_model_path)
    var theater := TerrainCatalog.get_active_theater_id()
    var paths: Array[String] = []
    for path in authored:
        path = art.resolve_art_path(path, theater)
        if not path.is_empty() and path not in paths:
            paths.append(path)
    return paths
