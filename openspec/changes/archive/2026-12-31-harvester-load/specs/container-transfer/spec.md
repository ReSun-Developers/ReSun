## ADDED Requirements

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
