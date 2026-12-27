## ADDED Requirements

### Requirement: Sockets that take turns
A mount group with `fire_mode = ALTERNATE` SHALL fire one socket per attack and the next one in the order of `socket_ids` with the next attack, beginning again after the last. The group SHALL rearm after every attack. The rails of the Mammoth Mk. II SHALL use it.

#### Scenario: Two rails
- **WHEN** the Mammoth Mk. II attacks three times with its railgun
- **THEN** it fires one rail, the other one, and the first again, with the damage of one shot each time
