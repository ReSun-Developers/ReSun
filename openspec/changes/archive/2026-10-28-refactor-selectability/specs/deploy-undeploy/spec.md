# Spec Delta

## ADDED Requirements

### Requirement: Deploy carries the selection to a selectable result

When a selected entity deploys or undeploys, the resulting entity SHALL be selected if its `is_selectable` is `true`. If it is `false`, the result SHALL NOT be selected.

#### Scenario: Selected unit deploys into a selectable building
- **WHEN** a selected unit deploys into a building with `is_selectable = true`
- **THEN** the building SHALL be selected

#### Scenario: Selected unit deploys into a non-selectable building
- **WHEN** a selected unit deploys into a building with `is_selectable = false`
- **THEN** the building SHALL NOT be selected
