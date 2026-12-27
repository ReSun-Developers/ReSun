# weapon-charge Specification

## Purpose
Weapons that charge before every shot, such as the Obelisk of Light.

## Requirements

### Requirement: Charge before every shot
A weapon with `WeaponData.requires_charge` SHALL charge for `charge_ticks` logic ticks before every shot. The charge SHALL start when the weapon has rearmed, is aimed and has its target in range, and the shot SHALL follow when it ends. This SHALL hold for a ground target as well, and SHALL NOT depend on any clip or model. `charge_sound` SHALL play once at the start of each charge.

#### Scenario: First shot
- **WHEN** an Obelisk of Light gets a target in range
- **THEN** it fires 36 ticks later

#### Scenario: Next shot
- **WHEN** the target stays in range
- **THEN** the next shot follows after the rearm time and another charge

### Requirement: Losing the charge
The charge SHALL be lost when the target dies, leaves the range or is given up, and when the structure loses its power or starts to fold up. A direct change to another target in range SHALL keep it.

#### Scenario: Target leaves
- **WHEN** the target leaves the range during the charge
- **THEN** no shot is fired, and the next target needs a whole charge

#### Scenario: Blackout
- **WHEN** the structure goes offline during the charge
- **THEN** no shot is fired, and with power again the charge starts from nothing

#### Scenario: Another target
- **WHEN** the weapon is ordered to another target in range during the charge
- **THEN** the shot at the new target follows without a second charge
