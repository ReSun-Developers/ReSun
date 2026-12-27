# debug-menu Specification Delta

## MODIFIED Requirements

### Requirement: Lighting controls
The system SHALL provide sliders in the Lighting section of the debug panel for 8 lighting properties plus a color picker. Changes SHALL apply in real-time to the scene's LightPivot and WorldEnvironment nodes. The system SHALL read the scene's initial light pivot rotation to avoid overwriting baked lighting.

#### Scenario: Sun elevation adjustment
- **WHEN** user adjusts the Sun Elevation slider (range: 0-90 degrees)
- **THEN** the LightPivot node's X rotation updates to match the slider value in degrees

#### Scenario: Sun rotation adjustment
- **WHEN** user adjusts the Sun Rotation slider (range: 0-360 degrees)
- **THEN** the LightPivot node's Y rotation updates to match the slider value in degrees

#### Scenario: Sun intensity adjustment
- **WHEN** user adjusts the Sun Intensity slider (range: 0-5)
- **THEN** the DirectionalLight3D's energy property updates to match the slider value

#### Scenario: Sun color adjustment
- **WHEN** user adjusts the Sun Color picker
- **THEN** the DirectionalLight3D's light_color property updates to match the selected color

#### Scenario: Shadow strength adjustment
- **WHEN** user adjusts the Shadow Strength slider (range: 0-1)
- **THEN** the DirectionalLight3D's shadow_opacity updates to match the slider value, and shadow_blur and shadow_enabled stay as they are

#### Scenario: Ambient light adjustment
- **WHEN** user adjusts the Ambient Light slider (range: 0-2)
- **THEN** the energy_multiplier of the WorldEnvironment's sky material updates to match the slider value, and a map that stores the same value looks the same

#### Scenario: Fog density adjustment
- **WHEN** user adjusts the Fog Density slider (range: 0-0.01)
- **THEN** the WorldEnvironment's fog_density property updates to match the slider value

#### Scenario: Sky rotation adjustment
- **WHEN** user adjusts the Sky Rotation slider (range: -1 to 1)
- **THEN** the WorldEnvironment's sky_rotation Y component updates to match the slider value, X and Z components remain at 0

#### Scenario: Glow intensity adjustment
- **WHEN** user adjusts the Glow Intensity slider (range: 0-2)
- **THEN** the WorldEnvironment's glow_intensity property updates to match the slider value

#### Scenario: Lighting default values
- **WHEN** the debug panel opens and no lighting adjustments have been made
- **THEN** sliders show the values of the scene's light and environment, with steps fine enough for them, and the sun rotation as an angle from 0 to 360 degrees
