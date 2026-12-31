# container-transfer Specification

## Purpose
How a refinery shows that it takes the container off a harvester and gives it back.

## Requirements

### Requirement: The refinery takes the container and gives it back
While a harvester unloads at a structure whose art has a `PRE_PRODUCTION` clip, the clip SHALL carry the container inside, hold its last frame, and carry it back so that it ends together with the last bale. In the same frame in which the clip starts, the harvester SHALL change to the model of its `EntityData.unloading_class`, and in the same frame in which the unloading ends, whatever the reason, the harvester SHALL have its own model again and the clip SHALL be at its first frame. The clip SHALL NOT change when the unloading starts, how fast it is, or when the harvester leaves. A load that takes less than twice the clip's length SHALL turn the clip back half way through.

#### Scenario: Full load
- **WHEN** a harvester with a full load unloads
- **THEN** the container goes in, stays inside, comes back with the last bale, and the harvester leaves as early as without the clip

#### Scenario: Small load
- **WHEN** a harvester unloads for 2 seconds and the clip takes 2.4 seconds
- **THEN** the clip runs forward for 1 second and backward for 1 second

#### Scenario: Interrupted
- **WHEN** the harvester gets another order or is destroyed, or the refinery is destroyed or starts to fold up
- **THEN** the clip is at its first frame at once and a surviving harvester has its container

#### Scenario: Blackout
- **WHEN** the refinery loses its power while a harvester unloads
- **THEN** the unloading and the clip go on

### Requirement: One container at any time
The clip SHALL NOT start, and the harvester SHALL keep its own model, unless both can be shown: the clip exists, is loaded and is not hidden by a `BUILDUP` clip, and the harvester has a loaded model without container. When both become possible while a harvester unloads, the clip SHALL start then. Other units SHALL NOT push a harvester off the dock while it turns or unloads there.

#### Scenario: Missing model
- **WHEN** the refinery has no such clip, or the harvester has no `unloading_class`
- **THEN** the harvester unloads with its container on

#### Scenario: Buildup
- **WHEN** a harvester unloads while the refinery's buildup still plays
- **THEN** it keeps its container until the buildup ends, and the clip starts then

#### Scenario: Boxed-in neighbour
- **WHEN** a unit beside the dock is boxed in and makes its idle neighbours step aside
- **THEN** the unloading harvester stays where it is

### Requirement: The container shows what is left in it
A part of the `PRE_PRODUCTION` clip's model that is marked as a load, as on a harvester, SHALL sink with the cargo of the harvester that unloads, in every pose of the clip and in the damaged model too. It SHALL sink in the axes of the container, however the clip turns that. The same names SHALL mark the same parts as on a harvester, whether the part is a bone, an object, or an object that is skinned to the bones of the container.

#### Scenario: Take-over
- **WHEN** the clip starts, or the harvester has its container back
- **THEN** the load is as high in the one model as in the other

#### Scenario: Inside
- **WHEN** the clip holds its last frame while the harvester unloads
- **THEN** the load still sinks

#### Scenario: Part without keys
- **WHEN** the clip moves the container but has no keys for the load itself
- **THEN** the load is as low as the cargo says, and does not sink again with every frame
