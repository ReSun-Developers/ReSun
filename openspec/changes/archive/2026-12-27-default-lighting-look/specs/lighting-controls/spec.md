# lighting-controls Specification Delta

## ADDED Requirements

### Requirement: Lighting controls start from the scene
`LightingControls` SHALL read its values from the light and environment nodes during initialization and SHALL NOT change those nodes until a value is set.

#### Scenario: Start of a map
- **WHEN** a map with `LightingControls` is loaded
- **THEN** sun energy, shadow strength, shadow blur and sky energy keep the values of the scene, and the controls report them

## MODIFIED Requirements

### Requirement: Lighting slider changes apply to the scene
Adjusting any lighting slider or the sun-color picker in the Debug panel SHALL propagate through the `LightingControls` node's setters to the live scene light and environment nodes, producing a visible change.

#### Scenario: Sun intensity slider change
- **WHEN** the player adjusts the sun-intensity slider while the panel has a valid lighting controls reference
- **THEN** the scene's `DirectionalLight3D.light_energy` equals the slider's value

#### Scenario: Ambient light slider change
- **WHEN** the player adjusts the ambient-light slider while the panel has a valid lighting controls reference
- **THEN** the energy of the sky material in the scene's `WorldEnvironment` equals the slider's value, and other maps keep theirs

#### Scenario: Fog density slider change
- **WHEN** the player adjusts the fog-density slider while the panel has a valid lighting controls reference
- **THEN** the scene's `WorldEnvironment` fog density equals the slider's value
