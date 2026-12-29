## ADDED Requirements

### Requirement: Placed building is reported to its factory

When a finished building, upgrade or terrain modifier from the queue has been placed and its ready entry is used up, ProductionManager SHALL call `FactoryComponent.on_building_placed()` on one factory of that player for the queue of the building: the primary one, else the first, passing over factories that are switched off or in a structure transition. The factory SHALL then emit `building_delivered`. Without such a factory, the placement SHALL complete all the same. A refused or cancelled placement, and a structure that did not come from the queue, SHALL NOT be reported.

#### Scenario: Several construction yards
- **WHEN** a player with two construction yards places a finished building
- **THEN** only the primary yard emits `building_delivered`, and no yard of another player does

#### Scenario: Yard lost before the placement
- **WHEN** the only construction yard is destroyed while a finished building waits, and the building is placed
- **THEN** the building lands and no factory is told

#### Scenario: Structure from elsewhere
- **WHEN** an MCV deploys, or a structure comes from the map or a trigger
- **THEN** no factory emits `building_delivered`
