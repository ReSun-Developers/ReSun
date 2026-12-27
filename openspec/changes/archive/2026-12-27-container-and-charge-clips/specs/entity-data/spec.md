# entity-data Specification

## ADDED Requirements

### Requirement: EntityData unloading class
`EntityData` SHALL expose `unloading_class: String` (default `""`), the id of the entity whose model a harvester shows while a refinery has its container. The models of that entity SHALL be loaded together with those of the harvester.

#### Scenario: Shipped harvesters
- **WHEN** the GDI or Nod harvester is loaded
- **THEN** its `unloading_class` names an entity with art that is not buildable
