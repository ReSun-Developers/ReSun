## ADDED Requirements

### Requirement: Attack approach may leave the order area
The player-order area SHALL limit where a jumpjet lands after a move, not where it stands or hovers to fire. When a jumpjet on the ground approaches an attack target, its stop position and every replacement for a taken one SHALL be a free cell of the map, inside or outside the order area.

#### Scenario: Target in the map border
- **WHEN** a grounded jumpjet attacks a target that stands in the hidden border of the map, out of weapon range
- **THEN** it follows the target into range and fires, like other infantry

#### Scenario: Target flees into the border
- **WHEN** the target drives from the order area into the border while a jumpjet attacks it
- **THEN** the jumpjet follows it and fires

#### Scenario: Firing position is taken on the way
- **WHEN** the cell in the border that a jumpjet walks to is taken before it arrives
- **THEN** it stops on the nearest free cell of the map

#### Scenario: Move order after the attack
- **WHEN** the jumpjet is then ordered to a taken cell at the edge of the order area
- **THEN** it lands on a free cell inside the order area
