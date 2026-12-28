## ADDED Requirements

### Requirement: Effects end with their match
When a match replaces another one, `FxSystem` SHALL end all effects of the old match before that match's World root leaves the scene tree. An effect whose node was freed by somebody else SHALL be dropped without an error and SHALL NOT affect other effects.

#### Scenario: Match starts while effects are visible
- **WHEN** a match starts while effects of the old match are playing
- **THEN** none of them is live any more, and the effects of the new match play and end as usual

#### Scenario: Somebody else frees an effect
- **WHEN** the parent of a live effect is freed
- **THEN** the effect is dropped, and the others play on and end at their own time
