# Spec Delta

## ADDED Requirements

### Requirement: Non-selectable entities stay order targets

`EntityData.is_selectable = false` SHALL only prevent selection. `MouseHandler` SHALL keep a revealed non-selectable entity under the cursor as the order target for both the cursor and the click, so attack and dock orders and their cursors work as they do for a selectable entity. The entity SHALL show no hover highlight and no tooltip. When the selection produces no order for it, a click SHALL act on the ground under it instead of being swallowed, matching the MOVE cursor. This holds with the select modifier too, because there is nothing to select.

#### Scenario: Armed selection over a non-selectable enemy
- **WHEN** an armed local unit is selected and the cursor hovers, then clicks, a revealed enemy with `is_selectable = false`
- **THEN** the cursor SHALL be ATTACK and the click SHALL issue the attack
- **AND** the enemy SHALL be neither highlighted nor selected

#### Scenario: Movable selection over a non-selectable friendly
- **WHEN** a movable local unit is selected and the player clicks a friendly entity with `is_selectable = false` that produces no order
- **THEN** the cursor SHALL be MOVE and the click SHALL issue a move to the ground under the cursor
