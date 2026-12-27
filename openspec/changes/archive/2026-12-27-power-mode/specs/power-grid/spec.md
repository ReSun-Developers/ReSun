## MODIFIED Requirements

### Requirement: Runtime power state on PowerComponent
`PowerComponent` SHALL expose a runtime `is_online` state (default `true`, independent of the data-level `powered` flag, which only marks that a structure *requires* power) and a `power_state_changed(is_online: bool)` signal emitted when that state changes. A structure SHALL be online when its grid supplies it (`set_online()`) and its owner has not switched it off (`set_switched_off()`). `set_switched_off()` SHALL emit `switched` on every change, and PowerGrid SHALL count a switched-off structure with zero power. PowerGrid SHALL call `set_online()` on every affected registered component exactly when the owning player's grid crosses the low-power boundary, and SHALL NOT re-emit for components whose state does not change. Low power SHALL NOT take components offline whose entity lacks `powered = true`.

#### Scenario: Shutdown transition
- **WHEN** the owning player's grid crosses into low power
- **THEN** each `powered = true` structure's PowerComponent emits `power_state_changed(false)` exactly once

#### Scenario: Recovery transition
- **WHEN** the owning player's grid returns to healthy
- **THEN** each previously offline PowerComponent emits `power_state_changed(true)` exactly once

#### Scenario: Structures not requiring power stay online
- **WHEN** the grid is in low power and a building has `powered = false`
- **THEN** its PowerComponent does not change state and emits nothing

#### Scenario: Registered during an active deficit
- **WHEN** a `powered = true` structure is registered while its owner's grid is already low power
- **THEN** its PowerComponent starts offline via `set_online(false)` exactly once, without waiting for a boundary crossing

#### Scenario: Two reasons at once
- **WHEN** a `powered = true` structure is switched off during low power and the grid recovers
- **THEN** it stays offline until its owner switches it on
