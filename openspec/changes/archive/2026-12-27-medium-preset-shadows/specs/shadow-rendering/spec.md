# shadow-rendering Specification Delta

## MODIFIED Requirements

### Requirement: Orthogonal shadow mode
The DirectionalLight3D SHALL use orthogonal shadow mode (`directional_shadow_mode = 0`) in every shadow quality. The game camera is orthographic and about 300 units away from the ground, so everything it sees lies in the last PSSM split and further splits only take resolution away.

#### Scenario: Shadow mode configuration
- **WHEN** the DirectionalLight3D is configured with no graphics preset override
- **THEN** `directional_shadow_mode` is set to 0 (Orthogonal)

#### Scenario: Shadow mode in every quality
- **WHEN** the shadow quality is Low, Medium or High
- **THEN** `directional_shadow_mode` is 0 (Orthogonal)

## ADDED Requirements

### Requirement: Shadow quality changes sharpness, not presence
A lower shadow quality MAY make shadows coarser or softer, but SHALL NOT move them away from their caster or hide the shadows of units with the preset Medium. The engine counts the normal bias in shadow map texels, so the applier SHALL lower the bias with the map size: 2.0 at 4096, 1.0 at 2048 and 0.5 at 1024. The preset Medium SHALL use the shadow quality Medium with a map of 2048.

#### Scenario: Medium next to High
- **WHEN** the same scene is shown with the presets Medium and High
- **THEN** structures and units have a shadow in the same place in both

#### Scenario: Bias follows the quality
- **WHEN** the shadow quality changes from High to Medium and back
- **THEN** the normal bias is 1.0 with Medium and 2.0 again with High
