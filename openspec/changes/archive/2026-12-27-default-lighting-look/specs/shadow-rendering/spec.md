# shadow-rendering Specification Delta

## MODIFIED Requirements

### Requirement: Shadow blur preserved
The DirectionalLight3D SHALL retain `shadow_blur = 0.9` to maintain soft shadow edges appropriate for the game's visual style. The blur SHALL NOT depend on the shadow strength.

#### Scenario: Shadow blur configuration
- **WHEN** the DirectionalLight3D is configured
- **THEN** `shadow_blur` is set to 0.9
