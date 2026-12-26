## ADDED Requirements

### Requirement: Structure transition
A structure whose art has a `DEPLOY` clip SHALL unfold after a deploy, and SHALL fold up before an undeploy or a sale commits. The transition SHALL last `GlobalRules.buildup_time` minutes, counted in whole `MatchClock` ticks, whatever the length of the clip, the frame rate, or the loading state of the models. A structure without a `DEPLOY` clip SHALL deploy, undeploy and sell without a transition. A structure that is placed or loaded with a map SHALL start complete.

While it unfolds, the structure SHALL be registered, reserve its foundation cells and be destructible, and SHALL NOT count for tech, storage, power, radar or production. These SHALL start once, when it is unfolded.

While it folds up, the structure SHALL keep its registration, tech, power, radar and foundation cells and be destructible. When it is folded up, the sale or undeploy SHALL commit once. If it is destroyed first, there SHALL be no refund and no unit.

In both directions the structure SHALL hold its fire, SHALL release no produced unit, SHALL stay selected, and SHALL refuse a sale, an undeploy and the Stop command. A blackout SHALL NOT stop the transition.

#### Scenario: Deployed structure
- **WHEN** an MCV deploys into a yard with a `DEPLOY` clip and `buildup_time` is 0.06
- **THEN** the yard occupies its cells at once, and gives tech, power, radar and production after 108 ticks

#### Scenario: Undeployed structure
- **WHEN** such a yard is ordered to undeploy
- **THEN** it counts as a building for 108 ticks, and is then replaced by one MCV with the health ratio the yard has at that moment

#### Scenario: Destroyed while it unfolds
- **WHEN** a yard is destroyed while it unfolds and its owner has another yard
- **THEN** the tech and power of the other yard are unchanged

#### Scenario: Destroyed while it folds up
- **WHEN** a yard is destroyed while it folds up
- **THEN** no unit appears, no refund is paid, and tech and trigger counts drop once

#### Scenario: Sold while it turns
- **WHEN** a yard is sold while it turns for an undeploy
- **THEN** the sale commits and no unit appears

#### Scenario: Frame rate
- **WHEN** a structure is sold at 7, 30 or 144 frames per second
- **THEN** the sale commits on the same tick

#### Scenario: The world is removed
- **WHEN** a match world is removed during a transition
- **THEN** no refund, tech or power reaches the next match

#### Scenario: No clip
- **WHEN** a structure without a `DEPLOY` clip is deployed, undeployed or sold
- **THEN** the action takes effect at once
