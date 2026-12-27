# energy-barrier Specification

## Purpose
A cell that is switched on and off: solid, deadly and closed to low shells while on, no obstacle while off.

## Requirements

### Requirement: Solid while on
A structure with `EntityData.energy_barrier` SHALL take one cell and SHALL have an `EnergyBarrierComponent`, which starts off. While it is on, its cell SHALL block every ground unit like a structure, whoever owns either. While it is off, units SHALL move through its cell and stop in it as if nothing was there. Pathfinding SHALL know a change in the same frame. In both states nothing SHALL be built, produced or grown in the cell. Nothing SHALL run per frame while the state does not change.

#### Scenario: Way through
- **WHEN** a barrier closes the only gap in a line of walls and a unit of its owner is ordered to the other side
- **THEN** the unit stays outside while the barrier is on, and walks through while it is off

#### Scenario: Switched on in front of a unit
- **WHEN** a unit is on its way through a barrier that is off, and the barrier is switched on
- **THEN** the unit stops before it, unharmed

### Requirement: Units in the cell
When a barrier is switched on, it SHALL destroy every ground unit in its cell, also those of its owner. A jumpjet that lands in the cell of a barrier that is on, and a subterranean unit that comes up there, SHALL be destroyed. Aircraft, jumpjets in the air, units below the ground and units on a bridge SHALL NOT be harmed.

#### Scenario: Unit in the way
- **WHEN** an own unit, an enemy unit and a flying jumpjet are in cells of a barrier that is switched on, and a unit stands beside it
- **THEN** the two ground units are destroyed, and the jumpjet and the unit beside it are not

### Requirement: Shots
A barrier that is on SHALL stop a projectile that has no guidance and no high arc (`is_guided`, `is_high_arc`, `is_very_high_arc`) and that is lower than 0.6 cells above the ground, unless the shooter belongs to the owner or an ally. The projectile SHALL explode there. All other shots SHALL pass, among them instant ones.

#### Scenario: Tank shell and missile
- **WHEN** an enemy fires a tank shell, a homing missile and a laser at a target behind the barrier
- **THEN** the shell explodes at the barrier, and the other two hit the target

#### Scenario: Shell of an ally
- **WHEN** an ally of the owner fires the shell
- **THEN** it hits the target
