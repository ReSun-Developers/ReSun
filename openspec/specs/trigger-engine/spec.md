# trigger-engine Specification

## Purpose
Runs mission scripting: parses trigger, tag, event and action definitions, routes occurrences to
attached tags, evaluates triggers on the logic clock, and dispatches actions with classic
persistence semantics so missions can be driven by data rather than bespoke code.

## Requirements

### Requirement: Definitions are data-driven and validated at load

`TriggerEngine` SHALL load trigger definitions from the map JSON `triggers` array and SHALL apply the
`triggers` of the mission to them by trigger id: the keys an entry names replace those of the map's
trigger, and an entry with a new id is added. Every trigger SHALL be addressed by a
stable string id, and its events and actions SHALL be addressed by stable numeric ids with fixed
parameter arity. At load the engine SHALL validate every definition and reject the mission's triggers
with a diagnostic when any of the following hold: a duplicate trigger id; an unknown event or action
numeric id; a parameter list whose length does not match the catalog arity; or a reference to an
undeclared waypoint, variable, or trigger id. Loading SHALL be all-or-nothing: if any definition is
invalid, no trigger is armed. All errors SHALL give one diagnostic that names the first ones. Triggers
that cannot be read are no definitions, see "Triggers that cannot be read are skipped".

#### Scenario: Valid definitions load
- **WHEN** a map's `triggers` array contains only catalogued events and actions with correct arity
- **THEN** every trigger is armed and no diagnostic is produced

#### Scenario: Unknown event id rejected
- **WHEN** a trigger names an event id that is not in the catalog
- **THEN** loading is rejected with a diagnostic naming the trigger and event, and no trigger is armed

#### Scenario: Wrong arity rejected
- **WHEN** an event or action supplies fewer or more parameters than the catalog arity
- **THEN** loading is rejected with a diagnostic

#### Scenario: Unresolved reference rejected
- **WHEN** a trigger references a waypoint or variable not declared by the map
- **THEN** loading is rejected with a diagnostic

#### Scenario: Mission changes a trigger of its map
- **WHEN** a mission lists a trigger that exists in the map JSON with other actions
- **THEN** its actions replace that trigger's actions, all other triggers are unchanged, and another mission on the same map does not see the change

### Requirement: Tags attach triggers to locations

A trigger SHALL carry one or more tags. Each tag SHALL declare a persistence mode and an attachment
kind: `general`, `house`, `cell`, or `object`. A `cell` tag SHALL list the cells it rides on. A
`general` tag SHALL be reachable by every occurrence offer; a `house` tag SHALL be attached to the
house that owns its trigger and reachable by that house's offers. A trigger with no tag SHALL be
rejected at load with a diagnostic.

#### Scenario: Cell tag attaches to cells
- **WHEN** a tag with attachment `cell` lists cell `(37, 46)`
- **THEN** occurrences offered for that cell reach the trigger

#### Scenario: General tag is reachable by any offer
- **WHEN** an occurrence is offered and a trigger has a `general` tag
- **THEN** that occurrence can latch its events, so a standing condition is re-checked when the state it watches changes

#### Scenario: Trigger without a tag is rejected
- **WHEN** a trigger definition declares no tags
- **THEN** loading is rejected with a diagnostic and no trigger is armed

### Requirement: Occurrences are offered to tags

`TriggerEngine.offer(event_id, payload)` SHALL route an occurrence to every armed trigger whose tags
make it reachable, latch the matching event on those triggers, and mark them dirty. Offering SHALL NOT
evaluate or execute anything. An occurrence offered to a trigger whose event list does not include
that event id SHALL leave it unchanged. Offers for an object or cell SHALL only reach triggers attached
to that object or cell.

#### Scenario: Subscribed trigger latches
- **WHEN** an occurrence with an event id is offered and a reachable trigger's event list includes it
- **THEN** that trigger becomes dirty and its matching event is latched

#### Scenario: Unsubscribed trigger untouched
- **WHEN** an occurrence is offered and a trigger's event list does not include that event id
- **THEN** that trigger does not become dirty and nothing is latched

#### Scenario: Cell occurrence is scoped
- **WHEN** an occurrence is offered for a cell that carries no tag
- **THEN** no cell-attached trigger is affected

### Requirement: Evaluation runs once per logic tick

On each `MatchClock` tick the engine SHALL evaluate only the triggers currently marked dirty, in a
deterministic order, and SHALL clear the dirty marking for each evaluated trigger. A trigger SHALL
fire when it is enabled, is not marked for destruction, and every one of its events is satisfied. Its
events SHALL be examined in the reverse of their declared order. After the dirty set is processed,
latched events that did not result in a fire SHALL be handled according to the trigger's persistence
(see remembering).

#### Scenario: All events satisfied fires
- **WHEN** every event of an enabled dirty trigger is satisfied in this evaluation
- **THEN** the trigger fires and its actions are queued

#### Scenario: Partial satisfaction does not fire
- **WHEN** only some events of a dirty trigger are satisfied and none are remembered
- **THEN** the trigger does not fire

#### Scenario: Disabled trigger does not fire even when dirty
- **WHEN** a trigger is disabled and its events become satisfied
- **THEN** it does not fire until it is enabled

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

### Requirement: Actions dispatch through a deferred journal

Actions of every trigger that fires during a tick SHALL be appended to a per-tick journal and SHALL
NOT execute while evaluation or occurrence offering is in progress. The journal SHALL be drained once
at the tick boundary, in ascending trigger id then declaration order, with each action's target
resolved at drain time. An action
that causes a further occurrence SHALL be routed back through offering after the current drain
completes or via a bounded same-tick fixed point; a per-tick command budget SHALL cap cascades and
SHALL emit a diagnostic when exceeded. An action targeting the object or cell that sprang its trigger
SHALL apply to that object or cell.

#### Scenario: Firing does not mutate during evaluation
- **WHEN** a trigger fires and one of its actions spawns an entity whose event another trigger watches
- **THEN** the spawn happens at the tick boundary and no trigger is evaluated during the action itself

#### Scenario: Author order preserved
- **WHEN** one trigger fires several actions
- **THEN** they are dispatched in the order declared

#### Scenario: Cascade is bounded
- **WHEN** actions cause occurrences that fire further triggers in a loop
- **THEN** the per-tick command budget stops the cascade and a diagnostic is emitted

### Requirement: Trigger control actions

The engine SHALL implement actions to enable, disable, force, and destroy a trigger by id, and to
destroy a tag by id. `force` SHALL fire every trigger of the named id without evaluating its events
and without changing tag persistence or attachment. A disabled trigger SHALL ignore every offer until
enabled; a trigger already marked for destruction SHALL not be forced.

#### Scenario: Disable stops firing
- **WHEN** an enabled trigger is disabled and its events become satisfied
- **THEN** it does not fire until enabled again

#### Scenario: Force fires without events
- **WHEN** force is applied to a trigger whose events can never be satisfied
- **THEN** the trigger fires and its actions are queued

#### Scenario: Destroy removes permanently
- **WHEN** a trigger is destroyed by id
- **THEN** it can no longer be offered events, enabled, or forced

### Requirement: Scenario variable events and actions

The engine SHALL implement the set/clear actions for global and local (per-house) variables, and the
corresponding set/clear events. Setting or clearing a variable SHALL offer the matching event to the
general list (global) or to the owning house's list (local). A global variable SHALL be observable by
every house; a local variable SHALL be observable only by its own house.

#### Scenario: Setting a global satisfies a global-set event
- **WHEN** an action sets global `"BridgeDown"` and a trigger watches the global-set event for it
- **THEN** that event is satisfied on the next evaluation

#### Scenario: Local events are house-scoped
- **WHEN** a local `"BaseAttacked"` is set for `GDI` and a `Nod`-owned trigger watches that local
- **THEN** the `Nod` trigger does not observe the change

### Requirement: Mission outcome actions

The engine SHALL implement win, lose, and allow-win actions. Win and lose SHALL report the outcome to
the mission layer without directly freeing the world. Allow-win SHALL hold its house's victory; the
hold is released when a trigger of that house is destroyed.

#### Scenario: Win reports the outcome
- **WHEN** a trigger fires the win action
- **THEN** the mission layer is notified that the local player's mission is won

#### Scenario: Allow-win holds until released
- **WHEN** a trigger fires allow-win
- **THEN** the corresponding house's victory is held

#### Scenario: Destroying the holding trigger releases the hold
- **WHEN** a trigger of the held house is destroyed after allow-win
- **THEN** the house's victory hold is released

### Requirement: Cell entry event

The engine SHALL implement a cell-entry event. When an uncloaked infantry or vehicle finishes moving
into a cell, the engine SHALL offer the cell-entry event for that cell, reaching only triggers whose
tag rides on that cell. Flying aircraft SHALL NOT produce cell-entry offers.

#### Scenario: Entering a tagged cell satisfies the event
- **WHEN** a ground unit finishes moving into a cell whose tag watches cell entry
- **THEN** that trigger's cell-entry event is satisfied

#### Scenario: Untagged cell produces no offer
- **WHEN** a ground unit finishes moving into a cell with no tag
- **THEN** no cell-entry trigger is affected

### Requirement: Engine lifecycle

`TriggerEngine` SHALL arm triggers when a mission starts, after the mission's map and scenario state
are loaded, and SHALL be reset when a new match starts so no trigger, tag, latch, mark, or attachment
count survives from the previous match.

#### Scenario: Arms on mission start
- **WHEN** a mission with trigger definitions starts
- **THEN** its triggers are armed and receive offers

#### Scenario: New match clears state
- **WHEN** a new match starts after a previous one
- **THEN** no trigger from the previous match is armed and no latch, mark, or attachment count remains

### Requirement: Credits event reads the house's current balance

The credits event SHALL compare the trigger owner's current balance — free credits plus the stored
value of displayable categories — against its threshold. When triggers are armed after mission start,
that balance SHALL include the starting credits written by mission start, even though mission start
does not offer a credit-change occurrence. A credits trigger SHALL be evaluated on the first logic
tick after arming.

#### Scenario: Threshold at or below starting credits fires immediately
- **WHEN** a mission starts with 5000 credits, a credits trigger with threshold 1000 is armed, and no
  credit is spent or earned
- **THEN** the trigger fires on the first logic tick after arming

#### Scenario: Threshold above starting credits waits for income
- **WHEN** a mission starts with 5000 credits and a credits trigger with threshold 9000 is armed
- **THEN** the trigger does not fire until the house's balance reaches 9000

### Requirement: Counted-structure removals update bookkeeping

The engine SHALL record a structure as counted when it is notified as built. The counted state SHALL
be tracked per structure instance, so a removal or death that does not identify the counted instance
is treated as uncounted. When a counted structure leaves the world for a reason other than
destruction — being sold, or transformed by undeploy — the engine SHALL decrement the house's alive
count and that structure id's built count by one (to zero when it was the only one), and SHALL NOT
satisfy the temporal destroyed events. A counted structure destroyed by damage SHALL decrement the
same counts and SHALL offer the destroyed events. A structure that was never counted SHALL not change
the counts when it leaves the world.

#### Scenario: Sold counted structure stops counting as built and alive
- **WHEN** a structure is counted as built and then sold
- **THEN** the house's alive count and that structure id's built count each drop by one

#### Scenario: Undeployed counted structure stops counting as built and alive
- **WHEN** a structure is counted as built and then transformed into a vehicle by undeploy
- **THEN** the house's alive count and that structure id's built count each drop by one

#### Scenario: Sale does not raise a destroyed event
- **WHEN** a counted structure is sold while a trigger watches the destroyed events
- **THEN** those events are not offered, so the trigger does not fire from the sale

#### Scenario: Destroyed structure still raises destroyed events
- **WHEN** a counted structure is destroyed by damage while a trigger watches the destroyed events
- **THEN** the destroyed events are offered and the structure's counts drop by one

#### Scenario: Removing an uncounted structure leaves counted siblings intact
- **WHEN** an uncounted structure of an id is sold or undeployed while a counted structure of the same
  id still stands
- **THEN** the counted structure's built and alive counts are unchanged

### Requirement: Triggers that cannot be read are skipped

A trigger that is no object, has no text as its id, or has a value of the wrong type anywhere inside
(its fields, difficulty flags, tags, cells, events, actions and their parameters) SHALL be skipped as a
whole. A number SHALL be a whole number from -1e9 to 1e9. This SHALL hold for the triggers of the map and
for those that a mission changes or adds. All skipped triggers SHALL give one diagnostic with their
number, which names the first ones, and the other triggers SHALL be armed. An action on a skipped trigger
or its tag SHALL do nothing. When waypoints, variables or triggers were skipped, a trigger that refers to
an unknown name SHALL be skipped too and SHALL NOT reject the others.

#### Scenario: Text where the events belong
- **WHEN** a map has two triggers and one of them has the `events` `"none"`
- **THEN** the other one is armed, and one diagnostic names the skipped one

#### Scenario: Number that is no number
- **WHEN** a mission gives a trigger of its map the parameter `inf` or `nan`
- **THEN** that trigger is skipped with one diagnostic, and the others are armed

#### Scenario: Waypoint that was skipped
- **WHEN** a trigger reveals the waypoint `"A"`, whose cell is the number 5
- **THEN** that trigger is skipped, and the others are armed

### Requirement: Triggers cannot hang or fill the game

Arming SHALL take time in proportion to the size of the lists. Forced triggers SHALL NOT queue more
actions than the command budget of a tick lets run. The diagnostic about a used-up budget SHALL be given
once per mission. An action on an object that is gone SHALL do nothing.

#### Scenario: Triggers force each other
- **WHEN** two triggers with 2000 actions each force each other with all of them
- **THEN** the tick ends after the command budget, and no more actions wait than a tick can run

#### Scenario: Object is gone
- **WHEN** a trigger destroys the object that sprang it, and the object was freed before the tick
- **THEN** that action does nothing, and the next actions run
