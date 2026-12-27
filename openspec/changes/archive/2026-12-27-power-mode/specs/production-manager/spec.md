## ADDED Requirements

### Requirement: Production waits for switched-off factories
A switched-off factory SHALL release no unit; another factory of the player that is on SHALL release it instead, also when the switched-off one is primary. While the player has factories for a queue and every one is switched off, the queue SHALL keep its items without progress or cost, `start_production()` SHALL return false for it, and the sidebar SHALL darken its cameos. The queue SHALL go on by itself when a factory is switched on. A switched-off factory SHALL still count for the speed bonus of several factories and as a prerequisite, as in the original. Low power SHALL NOT halt production.

#### Scenario: Only factory switched off
- **WHEN** the only barracks is switched off while it trains a soldier
- **THEN** progress and credits stand still and no further soldier can be ordered, and training goes on when it is switched on

#### Scenario: One of two factories switched off
- **WHEN** the primary barracks is switched off and another one is on
- **THEN** the soldier is finished and leaves the other barracks

#### Scenario: Last working factory destroyed
- **WHEN** one of two barracks is switched off and the other one is destroyed while a soldier is trained
- **THEN** the soldier waits, and the sidebar shows it on hold
