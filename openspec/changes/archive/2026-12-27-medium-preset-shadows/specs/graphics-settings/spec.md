# graphics-settings Specification Delta

## ADDED Requirements

### Requirement: Stored Medium follows its shadow change
Graphics settings are stored field by field, and the preset Medium used the shadow quality Low before #580. When the stored preset is Medium and every stored value is that of the old Medium, loading SHALL raise the shadow quality to Medium and store it. This SHALL happen once, so that a shadow quality Low chosen later is kept.

#### Scenario: Unchanged old Medium
- **WHEN** the game loads settings that were stored by the old Medium
- **THEN** the shadow quality is Medium and the picker shows Medium

#### Scenario: Own choice
- **WHEN** another stored value differs from Medium, or Low is chosen after the change was carried over
- **THEN** the shadow quality stays Low
