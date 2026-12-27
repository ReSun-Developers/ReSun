# unit-multimesh-rendering Specification

## ADDED Requirements

### Requirement: Change of a unit's model
`UnitMeshRenderer.set_body()` SHALL draw a registered unit with another baked model from the same frame on, at the same place, with the same team colour, and with the clip that fits its movement. An enemy in fog SHALL keep the model it was last seen with until it is visible again; only the last model asked for counts then. The call SHALL return `false` for a unit that has no instance.

#### Scenario: Visible unit
- **WHEN** the model of a visible unit is changed
- **THEN** the unit has one instance, of the new model

#### Scenario: Enemy in fog
- **WHEN** the model of an enemy changes while it is in fog
- **THEN** its ghost keeps the old model, and the unit has the new one when it is seen again
