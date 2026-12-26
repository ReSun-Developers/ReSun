## ADDED Requirements

### Requirement: Component scripts match their node type
Every component script that `EntityFactory` attaches SHALL sit on a node whose class is, or inherits from, the native type the script extends. The factory SHALL attach a configured `TurretComponent` when the entity's `ArtData` declares at least one socket.

#### Scenario: Whole catalogue
- **WHEN** each registered entity is created
- **THEN** every scripted component node inherits from its script's native base type

#### Scenario: Unit with sockets
- **WHEN** `EntityFactory.spawn("GDI_MAMMOTH_MK2")` is called
- **THEN** the entity's `TurretComponent` reports a yaw for each of its five sockets
