## MODIFIED Requirements

### Requirement: Temporal events are remembered on persistent tags

An offer SHALL be a remembering offer when its tag is persistent. During a remembering offer, a
satisfied temporal event SHALL be marked satisfied and SHALL count as satisfied on every later
evaluation without being tested again. A volatile or semi-persistent tag SHALL NOT remember, so every
event must be satisfied during a single evaluation for such a tag to fire. A mark SHALL persist until
the trigger fires (a persistent fire clears marks so it can re-arm) or the tag is destroyed.

Elapsed-time countdowns SHALL restart on trigger enable, on a linked variable change, and on
every remembering evaluation that satisfies all of the trigger's events. A linked variable change is a
change of the value of a global variable, or of a local variable of the trigger's owner, that a set or a
clear event of the trigger names. Both directions SHALL count for both events and for every persistence.
Setting a variable to the value it already has, and the values with which a mission starts, SHALL NOT
count. A restart in the tick in which the countdown ends SHALL count as well. Marks SHALL stay. The
countdown of a disabled trigger SHALL NOT run before the trigger is enabled.

#### Scenario: Cross-offer combination on a persistent tag
- **WHEN** two distinct temporal events occur in separate offers on a persistent tag
- **THEN** the first is remembered and the trigger fires on the offer that delivers the second

#### Scenario: Volatile tag requires one offer
- **WHEN** two distinct temporal events occur in separate offers on a volatile tag
- **THEN** the trigger never fires from those offers

#### Scenario: Variable is set after the time is over
- **WHEN** a trigger waits for one second and for a global that is set, and the global is set after ten seconds
- **THEN** it fires one second after the global was set

#### Scenario: Variable keeps its value
- **WHEN** a global that is set is set again in the middle of that second
- **THEN** the countdown runs on

#### Scenario: Variable of somebody else
- **WHEN** a variable changes that no event of the trigger names, or the local of that name of another house
- **THEN** the countdown runs on
