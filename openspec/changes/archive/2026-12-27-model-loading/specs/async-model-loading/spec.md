## MODIFIED Requirements

### Requirement: ArtComponent caches loaded models across instances
`ArtComponent` SHALL draw its entity from the models that `BatchLoader` has in memory. When every model of the entity (see `EntityModels`) is there, or cannot be loaded, it SHALL build the entity synchronously. Otherwise it SHALL ask `BatchLoader` for the missing ones, in front of its queue, and build the entity once `BatchLoader` is done with all of them. The entity SHALL NOT show its body before its turrets and clips. An entity that leaves the scene tree while it waits SHALL ask again when it comes back.

#### Scenario: Cache hit via BatchLoader
- **WHEN** `ArtComponent` is configured and all models of the entity are cached by `BatchLoader`
- **THEN** it SHALL instantiate them synchronously and SHALL NOT start a load

#### Scenario: Models that are still missing
- **WHEN** the body is cached, but the turret and a clip are not
- **THEN** the missing models load in the background, the frame is not blocked, and body, turret and clip appear together

#### Scenario: Cache shared across instances
- **WHEN** two entities reference the same model path
- **THEN** the model is read from disk at most once for the lifetime of the process

#### Scenario: Entity leaves the tree while its model loads
- **WHEN** a unit boards a transport before its model is loaded, and leaves it later
- **THEN** it shows its model

### Requirement: ArtComponent signals model availability
`ArtComponent` SHALL declare a `model_loaded` signal and emit it once the model mesh, or the placeholder in its place, has been added as a child, whether that happened at once or after a background load.

#### Scenario: Signal on BatchLoader cache hit
- **WHEN** the model is instantiated from BatchLoader's cache
- **THEN** `ArtComponent` SHALL emit `model_loaded` after `configure()` has returned

#### Scenario: Signal on BatchLoader signal-wait
- **WHEN** `BatchLoader` finishes the last model that `ArtComponent` waits for
- **THEN** `ArtComponent` SHALL emit `model_loaded`

#### Scenario: Signal for a placeholder
- **WHEN** the model cannot be loaded and the placeholder is added
- **THEN** `ArtComponent` SHALL emit `model_loaded`

## ADDED Requirements

### Requirement: Entity whose model cannot be loaded
When `BatchLoader` cannot load a model, `ArtComponent` SHALL try one direct load. When that fails too, or the file does not exist, the entity SHALL show the placeholder box that entities without a model use, and one error SHALL name the path, however many entities use it. A turret or clip that cannot be loaded SHALL NOT keep the body from being shown.

#### Scenario: Missing file
- **WHEN** two entities are created whose `model_path` does not exist
- **THEN** both show their placeholder, and one error with the path is written

#### Scenario: Load that fails once
- **WHEN** the background load of a model fails and the file can be loaded afterwards
- **THEN** the waiting entity shows the model

#### Scenario: Unit without a usable model
- **WHEN** the model of a unit cannot be loaded
- **THEN** the unit is drawn as its placeholder, not as an instance of the model
