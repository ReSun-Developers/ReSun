# gates Specification

## Purpose
Structures in a wall line that open for units of their owner and allies and close behind them.

## Requirements

### Requirement: Gate data
`EntityData` SHALL have `gate: bool` (default `false`), `gate_travel_ticks: int` (default 40) and `gate_close_delay_ticks: int` (default 180), both in logic ticks. `EntityFactory` SHALL attach a `GateComponent` to a structure with `gate = true` and to nothing else.

#### Scenario: Shipped gates
- **WHEN** a GDI or Nod gate of the TS content is spawned
- **THEN** it has a `GateComponent` with the default times

#### Scenario: Other structures
- **WHEN** a wall is spawned
- **THEN** it has no `GateComponent` and blocks every unit

### Requirement: Passing a gate
A gate SHALL let units of its owner and of the owner's allies through, whether it is open or not, and every unit while it is open. Path requests of a unit that may pass SHALL treat the gate's cells as free, without extra cost, except a cell with an idle unit in it. For any other unit the cells SHALL block like those of any structure. Units and gates without an owner SHALL NOT count as allied to anyone. The cells of a gate SHALL stay closed to building, unit exits and resource growth, open or not.

#### Scenario: Own unit in front of a closed wall line
- **WHEN** a unit is ordered to a place that is closed off by walls and a closed gate of its owner
- **THEN** it goes there through the gate

#### Scenario: Enemy unit
- **WHEN** an enemy unit gets the same order
- **THEN** it stays outside and the gate stays closed

#### Scenario: Enemy at an open gate
- **WHEN** the gate stands open and the enemy unit reaches it
- **THEN** the unit passes

### Requirement: Waiting at a gate
A ground unit SHALL stop before it enters a gate cell while the gate is not fully open. If the gate lets it through, it SHALL ask the gate to open and go on when it is open or gone. Otherwise it SHALL plan a new path, and stop if there is none. A path that only touches the corner of a gate cell SHALL NOT hold a unit up. A stop order SHALL end the wait at once, and SHALL NOT lead a unit into a gate that is not open. Flying units and units that dig SHALL ignore gates. A unit that moves off a taken destination cell, infantry that is sent to a full cell and an attacker that looks for a place to fire from SHALL NOT choose a gate cell. A jumpjet SHALL NOT land in a gate cell, whoever owns the gate and whether it is open or not; an order to do so SHALL end at the nearest cell where it can land. A bridge above a gate is no gate cell.

#### Scenario: Barrier still moving
- **WHEN** an own unit reaches a gate that is opening
- **THEN** it is in no gate cell before the gate is open

#### Scenario: Gate closes after the path was planned
- **WHEN** an enemy unit has planned its path through an open gate that closes before it arrives
- **THEN** the unit stops outside

#### Scenario: Gate removed while a unit waits
- **WHEN** the gate is sold or destroyed
- **THEN** the unit goes on, and the cells are free, with no gate and no reservation left

#### Scenario: Jumpjet ordered onto a gate
- **WHEN** a jumpjet is ordered onto a gate cell, or a gate is built below it before it lands
- **THEN** it lands beside the gate

#### Scenario: Jumpjet ordered onto a bridge above a gate
- **WHEN** a jumpjet is ordered onto a bridge cell with a gate below it
- **THEN** it lands on that cell of the bridge

### Requirement: Opening and closing
A gate that is asked to open SHALL take `gate_travel_ticks` to open. The close delay SHALL count from the start of the opening and SHALL start again while any ground unit, own or enemy, stands in its cells and it is open. When the delay has passed the gate SHALL close in `gate_travel_ticks`. A gate that is asked while it closes, or that a ground unit is in while it closes, SHALL open again from where it is.

#### Scenario: Unit in the gate
- **WHEN** a unit stands in any cell of an open gate for longer than the close delay
- **THEN** the gate stays open, and closes one close delay after the unit has left

#### Scenario: Asked while closing
- **WHEN** a gate has closed for 5 ticks and is asked to open
- **THEN** it is open 5 ticks later
