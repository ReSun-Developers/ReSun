## MODIFIED Requirements

### Requirement: Persistence governs repeated firing

Tag persistence SHALL control what happens after a trigger fires. `volatile` SHALL fire on the first
satisfying evaluation and then destroy the tag together with its trigger. `persistent` SHALL fire on
every satisfying evaluation and stay armed. When all events of a persistent trigger are standing events,
it SHALL fire only when they become satisfied together, and not again while they stay satisfied. A
countdown that restarts is not satisfied until it has ended, so a persistent trigger with an elapsed-time
event SHALL fire again after each countdown for as long as its other events are satisfied.
`semi-persistent` SHALL decrement the tag's attachment
count on each satisfying evaluation for an object or cell that holds it and SHALL fire only when the
count reaches one remaining attachment; a semi-persistent tag attached to no object or cell SHALL
never fire.

#### Scenario: Volatile fires once
- **WHEN** a volatile trigger's events are satisfied and it fires
- **THEN** its tag and trigger are destroyed and it never fires again

#### Scenario: Persistent repeats
- **WHEN** a persistent trigger's events are satisfied on two separate evaluations
- **THEN** it fires once per satisfying evaluation

#### Scenario: Elapsed time repeats
- **WHEN** the only event of a persistent trigger is an elapsed time of one second
- **THEN** it fires every 30 logic ticks

#### Scenario: Elapsed time with an event that becomes satisfied later
- **WHEN** a persistent trigger waits for one second and for 500 credits, and the credits arrive after two seconds
- **THEN** it fires when they arrive, and then every second while the house has them

#### Scenario: Standing event stays satisfied
- **WHEN** the only event of a persistent trigger is a credits threshold and the house stays above it
- **THEN** the trigger fires once, and again only after the balance was below the threshold

#### Scenario: Semi-persistent fires on the last holder
- **WHEN** a semi-persistent tag rides on three cells and each satisfies the trigger in turn
- **THEN** the first two evaluations detach and do not fire, and the third fires
