## MODIFIED Requirements

### Requirement: Production and the build list share the decision

Production order checks and the sidebar build list SHALL both resolve buildability through
the same per-player query, so a type hidden from the build list cannot be queued by another
path, and a type shown in the build list is accepted by the production gate. A type the
player has in production or ready to place or spawn SHALL stay in the build list when it
fails the gate, so that it can still be placed or cancelled; a new order for it is refused.

#### Scenario: Hidden type cannot be queued
- **WHEN** a type fails the gate for a player who has none in production
- **THEN** it is absent from that player's build list and a direct production order for it is refused

#### Scenario: Shown type is accepted
- **WHEN** a type passes the gate for a player
- **THEN** it appears in the build list and a production order for it is accepted

#### Scenario: Ordered type loses its prerequisite
- **WHEN** a finished upgrade waits to be placed and the player's last fitting host is destroyed
- **THEN** its cameo stays, and a right click cancels it with a full refund
