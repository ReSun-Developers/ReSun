# team-colour Specification

## Purpose
Shows an entity's owner by colouring the masked areas of its model: the mask format, the shared material, and when the colour is refreshed.

## Requirements

### Requirement: Team mask format
A model's team mask SHALL be the alpha channel of its base colour texture, stored as `1 - 0.5 * mask`. An opaque alpha, or a texture without alpha, SHALL mean no team colour. The format SHALL survive a glTF export and a texture import with default settings and VRAM compression.

#### Scenario: Model without a mask
- **WHEN** a model's base colour texture has no alpha channel or only opaque alpha, or its material is transparent
- **THEN** it renders with its imported material

#### Scenario: Masked model
- **WHEN** a model has an opaque material whose base colour texture has alpha below opaque
- **THEN** masked areas show the base colour multiplied by the owner's colour, and base colour, normal, ORM and emission are kept

### Requirement: Owner colour without per-entity materials
Every visual of an entity with `ArtData.is_remappable` SHALL show the colour of the player who owns it, including units, structures, animation clips, sockets, placeholders and node-tree fallbacks. All owners of a model SHALL share one material.

#### Scenario: Two owners of one model
- **WHEN** two players each own a structure of the same masked model
- **THEN** each shows its owner's colour and both use the same material resource

#### Scenario: Large armies
- **WHEN** a unit is drawn as a MultiMesh instance
- **THEN** its hidden node tree takes no space in the engine's instance uniform buffer

#### Scenario: Entity that is not remappable
- **WHEN** an entity's art is not remappable
- **THEN** its model renders with its base colour, whoever owns it

#### Scenario: Unowned entity
- **WHEN** a remappable entity has no owner
- **THEN** its masked areas show a neutral grey

#### Scenario: Structure without power
- **WHEN** a masked model's `emission_scale` instance uniform is 0
- **THEN** its emission is dark and its owner colour is unchanged

### Requirement: Owner colour refresh
An entity SHALL update its colour when its `player_id` changes and when the player roster is rebuilt. A visual frozen as a fog ghost SHALL keep its last-known colour until the ghost is released.

#### Scenario: Owner change
- **WHEN** an entity's `player_id` changes while it is visible
- **THEN** its visuals show the new owner's colour

#### Scenario: Owner change in fog
- **WHEN** an entity's `player_id` changes while its visual is a fog ghost
- **THEN** the ghost keeps the old colour, and the entity shows the new one once revealed
