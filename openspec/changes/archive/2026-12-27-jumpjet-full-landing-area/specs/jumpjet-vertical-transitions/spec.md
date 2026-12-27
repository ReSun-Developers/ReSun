## ADDED Requirements

### Requirement: Landing move without a free place ends in the air
A jumpjet whose landing cell is taken SHALL land on the nearest free cell within 12 cells of it. When there is none, or when the landing cells it chose were taken again five times in a row, the move SHALL end: the jumpjet hovers at its flight altitude, is idle and reports its arrival once. The number of new paths for one order SHALL stay bounded.

#### Scenario: Area around the target is full
- **WHEN** a jumpjet is ordered into the middle of a full block of 9x9 cells
- **THEN** it lands next to the block

#### Scenario: One cell in the block is free
- **WHEN** one cell of that block is free
- **THEN** the jumpjet lands on that cell

#### Scenario: No free place in reach
- **WHEN** every cell within 12 cells of the target is taken
- **THEN** the jumpjet hovers there, its order ends, and the next move order to a free cell lands it
