## MODIFIED Requirements

### Requirement: PowerGrid autoload aggregates per-player power
The system SHALL provide a `PowerGrid` autoload singleton that maintains a registry of all `PowerComponent` nodes present in the scene tree. For each registered component, PowerGrid SHALL resolve the owning player via the entity's `StatsComponent.player_id` and maintain per-player sums: `output` (sum of positive `power` values) and `drain` (sum of the absolute values of negative `power` values). Registration SHALL be driven by scene-tree `node_added`/`node_removed` signals so that buildings reach the grid through every spawn path (player placement, map-load starting bases, MCV deploy, editor placement) and leave it on free. A structure that unfolds after a deploy SHALL be registered when it is unfolded. When the `power` or the owner of a registered structure changes, PowerGrid SHALL update the sums of the players concerned, and the structure SHALL follow the power state of its new owner.

#### Scenario: Register on placement
- **WHEN** BuildingManager places a building with a `PowerComponent` (e.g. a power plant, `power = 100`)
- **THEN** PowerGrid registers the component and the owner's `output` increases by 100

#### Scenario: Register map-load starting base
- **WHEN** MapLoader creates a starting-base building via `EntityFactory.create_entity()` (not BuildingManager)
- **THEN** PowerGrid registers its `PowerComponent` and includes it in the owner's sums

#### Scenario: Register deployed structure
- **WHEN** an MCV deploys into a structure with a `PowerComponent`
- **THEN** PowerGrid registers the deployed structure's `PowerComponent`

#### Scenario: Unregister on destruction or sale
- **WHEN** a registered building is destroyed (health reaches zero) or sold (queue_free)
- **THEN** PowerGrid unregisters its `PowerComponent` and recomputes the owner's sums

#### Scenario: Per-player isolation
- **WHEN** player 0 is in power deficit and player 1 has surplus
- **THEN** only player 0's structures are affected; player 1's sums and structure states are unchanged

#### Scenario: Entity without PowerComponent is ignored
- **WHEN** an entity without a `PowerComponent` (e.g. a wall) is added or removed
- **THEN** PowerGrid's sums are unchanged

#### Scenario: Unfolding structure
- **WHEN** a unit deploys into a structure with `power = 100`
- **THEN** the owner's `output` increases by 100 when the structure is unfolded

#### Scenario: Owner change
- **WHEN** a registered plant with `power = 100` changes from player 0 to player 1
- **THEN** player 0's `output` falls by 100 and player 1's rises by 100
