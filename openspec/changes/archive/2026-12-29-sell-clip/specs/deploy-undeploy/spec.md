## MODIFIED Requirements

### Requirement: Structure transition
A structure SHALL unfold after a deploy, and a structure with a usable `BUILDUP` clip SHALL fold up before an undeploy or a sale commits. A sale SHALL use the `SELL` clip instead when the structure has a usable one, also without a `BUILDUP` clip; an undeploy and a deploy SHALL never use it. The transition SHALL last as long as the clip it uses: the length of its animation divided by its `speed_scale`. A deploy of a structure without a usable clip SHALL take `GlobalRules.clipless_deploy_time` seconds (default 0.5), and its undeploy and sale SHALL commit at once. A structure that is placed or loaded with a map SHALL start complete, except a placed fence post, which unfolds first (see `laser-fence`).

The length SHALL be read from the clip resource before the transition starts and rounded to whole `MatchClock` ticks, at least one. It SHALL depend on neither the frame rate nor the loading state of the models. A listed clip that cannot play (missing file, no such animation, `speed_scale` of 0 or less) SHALL count as no clip.

While it unfolds, the structure SHALL be registered, reserve its foundation cells and be destructible, and SHALL NOT count for tech, storage, power, radar or production. These SHALL start once, when it is unfolded.

While it folds up, the structure SHALL keep its registration, tech, power, radar and foundation cells and be destructible. When it is folded up, the sale or undeploy SHALL commit once. If it is destroyed first, there SHALL be no refund and no unit.

In both directions the structure SHALL hold its fire, SHALL release no produced unit, SHALL stay selected, and SHALL refuse a sale, an undeploy and the Stop command. A blackout SHALL NOT stop the transition.

#### Scenario: Deployed structure
- **WHEN** an MCV deploys into a yard with a 2 s `BUILDUP` clip
- **THEN** the yard occupies its cells at once, and gives tech, power, radar and production after 60 ticks

#### Scenario: Undeployed structure
- **WHEN** such a yard is ordered to undeploy
- **THEN** it counts as a building for 60 ticks, and is then replaced by one MCV with the health ratio the yard has at that moment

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

#### Scenario: Playback speed
- **WHEN** the 2 s clip has a `speed_scale` of 2
- **THEN** a deploy, an undeploy and a sale each take 30 ticks

#### Scenario: Deploy without a clip
- **WHEN** an MCV deploys into a yard without a `BUILDUP` clip
- **THEN** the yard stands there in its normal look, and gives tech, power, radar and production after 15 ticks

#### Scenario: Undeploy and sale without a clip
- **WHEN** a structure without a `BUILDUP` clip is undeployed, or one that has no `SELL` clip either is sold
- **THEN** the action takes effect at once

#### Scenario: Clip that cannot play
- **WHEN** the file of a listed `BUILDUP` clip is missing
- **THEN** the structure deploys, undeploys and sells like one without a clip

#### Scenario: Sale with its own clip
- **WHEN** a structure with a 2 s `BUILDUP` clip and a 3 s `SELL` clip is sold
- **THEN** the sale commits after 90 ticks
- **AND** an undeploy of the same structure takes 60 ticks

#### Scenario: Only a SELL clip
- **WHEN** a structure with a `SELL` clip and no `BUILDUP` clip is undeployed or deployed
- **THEN** the undeploy takes effect at once, and the deploy takes `GlobalRules.clipless_deploy_time`

#### Scenario: SELL clip that cannot play
- **WHEN** the animation of a listed `SELL` clip is missing
- **THEN** the sale uses the `BUILDUP` clip, or commits at once without one
