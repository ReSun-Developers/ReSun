## REMOVED Requirements

### Requirement: Building type catalog
**Reason**: Nobody read `building_types` in the game. It was filled once at startup and would have kept values that a map changes.
**Migration**: `EntityFactory.get_all_by_type(EntityData.EntityType.BUILDING)`.
