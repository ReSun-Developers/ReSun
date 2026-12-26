## ADDED Requirements

### Requirement: Clipless deploy time constant
GlobalRules SHALL contain `clipless_deploy_time: float`, the seconds until a deployed structure without a usable `BUILDUP` clip is usable. The default SHALL be 0.5.

#### Scenario: Default clipless deploy time
- **WHEN** GlobalRules is loaded with `clipless_deploy_time = 0.5`
- **THEN** a deployed structure without a clip is usable after 15 logic ticks
