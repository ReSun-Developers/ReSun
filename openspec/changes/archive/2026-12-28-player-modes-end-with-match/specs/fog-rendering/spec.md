## MODIFIED Requirements

### Requirement: Debug menu fog and shroud controls
The debug menu SHALL provide a dedicated section with a shroud checkbox (checked by default), a fog-of-war checkbox (unchecked by default), a reveal-shroud button, and a cover-shroud button. The checkboxes SHALL flip `GlobalRules.shroud_enabled` / `GlobalRules.fog_of_war` at runtime. The reveal button SHALL mark every in-play-area cell explored (`explore_all` for the local player, clamped to `BoundsSystem.is_in_play_area`). The cover button SHALL revert every cell of the local player and its allies to unexplored except cells currently within an active allied/own revealer's radius (`cover_shroud`), which stay explored (and visible).

#### Scenario: Reveal shroud button
- **WHEN** the reveal-shroud button is pressed
- **THEN** all in-play-area cells become explored for the local player

#### Scenario: Cover shroud button
- **WHEN** the cover-shroud button is pressed with an active revealer at cell C
- **THEN** cells in C's radius remain explored, and previously explored cells outside any active revealer revert to unexplored

#### Scenario: Checkbox initial state
- **WHEN** the debug menu opens in the first match and nobody changed the switches
- **THEN** the shroud checkbox is checked and the fog-of-war checkbox is unchecked

#### Scenario: Switches stay in the next match
- **WHEN** a match replaces another one after shroud was switched off or fog of war on
- **THEN** both stay as they are, and the checkboxes of the new debug menu show them so
