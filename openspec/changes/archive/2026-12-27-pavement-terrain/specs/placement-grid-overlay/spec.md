## MODIFIED Requirements

### Requirement: Three-state highlight cells during build mode
While build mode is active, the system SHALL render per-cell highlight planes in three states:
- **White**: the reachable placement region defined by the `adjacent` rule (see below)
- **Green**: cells under the ghost's foundation where placement is allowed
- **Red**: cells where placement is blocked (occupied cell, out of play area, or otherwise rejected by `can_place`). For a terrain modifier each cell is judged by whether it would change, a cell under the shroud counts as free, and all cursor cells are red when the position is out of reach

#### Scenario: Valid ghost position shows green footprint
- **WHEN** the ghost hovers over a position where `can_place` returns `true`
- **THEN** every foundation cell under the ghost renders green

#### Scenario: Blocked cell under ghost shows red
- **WHEN** a foundation cell under the ghost is occupied by an entity, a bib, or lies outside the play area
- **THEN** that cell renders red

#### Scenario: Blocked cell in white region shows red
- **WHEN** a cell in the white region (not under the ghost) is occupied or outside the play area
- **THEN** that cell renders red

#### Scenario: Ghost cells beyond the white region show red
- **WHEN** the ghost has `adjacent > 0` and part of its foundation covers free cells outside the white region
- **THEN** those cells render red instead of green

#### Scenario: Unconstrained ghost colors freely
- **WHEN** the ghost has `adjacent <= 0` and its foundation covers a free cell outside the white region
- **THEN** that cell renders green

#### Scenario: Terrain modifier out of reach
- **WHEN** a terrain modifier is refused because of `adjacent`, with some of its cells inside the white region
- **THEN** all its cells render red
