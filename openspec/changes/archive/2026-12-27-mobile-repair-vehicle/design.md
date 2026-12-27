# Design

## The kind decides, not the armour

The original asks `Can_Heal` for the kind of the target: infantry heals infantry, any other healer repairs vehicles, and an aircraft counts as a vehicle while it is on the ground. The warhead is not asked, because `Modify_Damage` returns negative damage unchanged before it reads the armour values. With armour, a vehicle would repair a cyborg in light armour.

`RepairTargeting.can_repair` is the one place for this rule. The order, the running engagement, the idle scan and the hit all ask it, so an engagement ends by itself when the target is whole, changes sides or takes off.

## Rank

`Fire_At` scales only positive damage with rank. A repair therefore uses the plain weapon damage.

## Sources

OpenTS: `techno.cpp` (`Heal_Threats`, `Can_Heal`, `Greatest_Threat`, `Fire_At`), `unit.cpp` (`What_Action`, `Can_Fire`), `combat.cpp` (`Modify_Damage`), `aircraft.cpp` and `building.cpp` (`Considered_Vehicle`).
