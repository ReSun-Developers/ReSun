## ADDED Requirements

### Requirement: Clips hidden while offline
An `ACTIVE` clip with `AnimClipData.hidden_offline = true` SHALL be hidden while its structure is offline, or while its energy barrier is off. An energy barrier that is off SHALL count as offline for the lights, the emissive surfaces and the clips of its model. The pieces of a clip's model SHALL fit the neighbours like those of the body, when the art has `connects_to`.

#### Scenario: Beams of a fence
- **WHEN** a laser fence is switched off
- **THEN** its beam clip is hidden and its body stays, and both have the shape of the run
