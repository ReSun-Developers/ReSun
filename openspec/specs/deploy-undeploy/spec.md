# deploy-undeploy

## Purpose

DeployComponent transforms a deployable unit into a building and back, and
exposes the order targeter the order funnel uses for click-self deploy and
terrain undeploy.

## Requirements

### Requirement: DeployComponent order targeter
DeployComponent SHALL implement `get_order_for_target()`. When target is the same entity (self) and `can_deploy()` is true, it SHALL return DEPLOY cursor, priority 15, and execute callback that calls `execute_deploy(parent)`. When target is null and `can_undeploy()` is true, it SHALL return MOVE cursor and execute callback that calls `execute_undeploy(parent, target_pos)`. The undeploy execute callback SHALL compute its own cell offset from the selection center at execution time, not at resolution time. Otherwise returns null.

#### Scenario: Click self to deploy
- **WHEN** an MCV with DeployComponent is selected and cursor is over itself
- **THEN** cursor SHALL be DEPLOY and clicking SHALL deploy the MCV

#### Scenario: Click self without DeployComponent
- **WHEN** a unit without DeployComponent is selected and cursor is over itself
- **THEN** get_order_for_target() SHALL return null (no deploy capability)

#### Scenario: Click ground to undeploy
- **WHEN** a deployed building is selected and cursor is over terrain
- **THEN** cursor SHALL be MOVE and clicking SHALL undeploy the building to that position

#### Scenario: Undeploy offset calculation
- **WHEN** multiple buildings are selected and one clicks terrain to undeploy
- **THEN** each building's execute callback SHALL compute its own offset from the selection center using its own global_position, not a shared target_pos

#### Scenario: Cannot deploy
- **WHEN** an entity has DeployComponent but `can_deploy()` returns false
- **THEN** get_order_for_target() SHALL return null for self-target

#### Scenario: Cannot undeploy
- **WHEN** an entity has DeployComponent but `can_undeploy()` returns false
- **THEN** get_order_for_target() SHALL return null for terrain-target

### Requirement: DeployComponent removes get_cursor_for_target
DeployComponent SHALL remove the existing `get_cursor_for_target()` method. Cursor behavior is now provided by `get_order_for_target()`. During the migration period, both methods may coexist temporarily — the old method is removed in the final cleanup task.

#### Scenario: Old method removed
- **WHEN** `get_cursor_for_target()` is called on DeployComponent after migration
- **THEN** it SHALL not exist (method removed)

### Requirement: Deploy-on-click via order system
MouseHandler SHALL no longer check for DeployComponent directly when an already-selected entity is clicked. Instead, the normal order resolution path via OrderSystem.get_orders() SHALL handle deploy via DeployComponent's get_order_for_target().

#### Scenario: Deploy via order system
- **WHEN** an already-selected MCV is clicked again
- **THEN** OrderSystem.get_orders() SHALL return the deploy OrderResult from DeployComponent

#### Scenario: No hardcoded deploy check
- **WHEN** MouseHandler._handle_left_click_normal() processes a click on a selected entity
- **THEN** it SHALL NOT contain a direct check for DeployComponent

### Requirement: Deploy selects a free foundation cell and centres there
Issuing deploy to a deployable entity SHALL first choose a cell whose entire
building foundation is free. A moving entity SHALL follow its current path
forward and take the first cell ahead that fits, never reversing to the cell it
is leaving; an idle entity SHALL use its own cell when valid, otherwise the
nearest valid cell within a bounded search radius. The entity SHALL move to the
centre of the chosen cell before rotating to the deploy orientation and
transforming. Deploy SHALL cancel the entity's combat engagement, harvesting, and
transport unloading so they do not resume after the transform. When no valid
cell exists, deploy SHALL fail and leave the entity's current orders untouched.
When a structure has appeared on the foundation while the entity turned, the
deploy SHALL end and the entity SHALL stay a vehicle.

#### Scenario: Deploy while moving
- **WHEN** a deploying entity is moving and a cell ahead on its path has a free
  foundation
- **THEN** it SHALL continue forward to that cell's centre and rotate there, and
  SHALL NOT reverse to the cell it is leaving

#### Scenario: Deploy when the current cell is blocked
- **WHEN** a deploying entity's current cell foundation is blocked and a free
  cell exists within the search radius
- **THEN** it SHALL select the nearest free cell and drive to that cell's centre
  before rotating

#### Scenario: Deploy when already stationary
- **WHEN** an idle deployable entity stands on a valid cell but off its centre
- **THEN** it SHALL drive to the centre (not teleport) and rotate

#### Scenario: Deploy while engaging
- **WHEN** a deploying entity is attacking or harvesting and deploy is issued
- **THEN** it SHALL clear the engagement/harvest before the seek

#### Scenario: Deploying unit is not displaced
- **WHEN** a unit is mid-deploy and other units attempt to scatter or nudge it
- **THEN** it SHALL hold its position until the transform completes

#### Scenario: No free cell
- **WHEN** no cell within the search radius has a free foundation
- **THEN** deploy SHALL fail and the entity SHALL keep its current orders and
  position

#### Scenario: Stop cancels an in-flight deploy
- **WHEN** the player issues Stop while a unit is seeking or rotating to deploy
- **THEN** the deploy SHALL be cancelled, the unit SHALL become commandable
  again, and it SHALL NOT resume the deploy

#### Scenario: Laser fence appears on the site
- **WHEN** a run of a laser fence appears on the foundation while the unit turns
- **THEN** the unit does not transform, and the run stays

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

### Requirement: Deploy carries the selection to a selectable result

When a selected entity deploys or undeploys, the resulting entity SHALL be selected if its `is_selectable` is `true`. If it is `false`, the result SHALL NOT be selected.

#### Scenario: Selected unit deploys into a selectable building
- **WHEN** a selected unit deploys into a building with `is_selectable = true`
- **THEN** the building SHALL be selected

#### Scenario: Selected unit deploys into a non-selectable building
- **WHEN** a selected unit deploys into a building with `is_selectable = false`
- **THEN** the building SHALL NOT be selected

### Requirement: Packed-up unit follows its order
When a structure is ordered to a ground position and packs up for it, the resulting unit SHALL drive there without a second order. The structure SHALL leave the world, and release its foundation cells, before the unit gets the order. An undeploy without a target SHALL leave the unit where it appears. A target without a path SHALL leave the unit idle and commandable.

#### Scenario: Order to a distant cell
- **WHEN** a selected Construction Yard is ordered to a free cell 12 cells away
- **THEN** it packs up, and the MCV drives to that cell and stays selected

#### Scenario: Order into the old footprint
- **WHEN** the ordered cell is part of the yard's own foundation
- **THEN** the MCV drives to that cell

#### Scenario: Unreachable target
- **WHEN** the ordered cell is enclosed by buildings
- **THEN** the MCV does not enter it, and follows the next order

#### Scenario: Group order
- **WHEN** two yards and a unit are ordered to one spot
- **THEN** all three end up around it, each on its own cell

### Requirement: The swap needs its source
A deploy or undeploy SHALL replace its source only if the source is still in play when the swap runs. When the source was destroyed, sold or unloaded with its world before that, in the same frame included, no unit or structure SHALL appear. A structure destroyed before its swap SHALL count as a destroyed building.

#### Scenario: MCV destroyed in the frame of the swap
- **WHEN** an MCV is destroyed after it starts to transform and before the yard appears
- **THEN** no yard appears and no cell is reserved

#### Scenario: Yard destroyed in the frame of the swap
- **WHEN** a yard is destroyed after it is folded up and before the MCV appears
- **THEN** no MCV appears, tech and trigger counts drop once, and the destroyed events are offered

#### Scenario: Match change in the frame of the swap
- **WHEN** the match world is removed between the order and the swap
- **THEN** neither a unit nor a structure appears in the next match

### Requirement: Deployed vehicle
A structure with a 1x1 foundation and a non-empty `undeploys_into` SHALL count as a deployed vehicle and not as a base building. It SHALL NOT satisfy the adjacency requirement of a new building, SHALL NOT appear in the placement grid as a source of build radius, and SHALL NOT be sellable. The sell cursor over it SHALL be SELL_BLOCKED.

#### Scenario: Build radius
- **WHEN** the only friendly structure within reach of a footprint is a deployed Tick Tank
- **THEN** a building with `adjacent > 0` cannot be placed there

#### Scenario: Sale
- **WHEN** the player points the sell cursor at their own deployed Tick Tank
- **THEN** the cursor is SELL_BLOCKED, and `sell_building` returns false and refunds nothing

#### Scenario: Construction Yard
- **WHEN** a Construction Yard, which has a 3x3 foundation, undeploys into an MCV
- **THEN** it still gives build radius and can be sold

### Requirement: Vehicles with a deployed form
The Tick Tank, the Nod artillery, the sensor array of each side and the ICBM launcher SHALL deploy into their structure and pack up into the same vehicle. Each side's sensor array SHALL have a deployed form that belongs to that side. The ICBM launcher SHALL NOT be buildable.

Before it unfolds, the vehicle SHALL turn to its `deploy_rotation`: +X for the Tick Tank, the sensor arrays and the ICBM launcher, -Z for the artillery. A unit that has packed up SHALL face its own `deploy_rotation`.

#### Scenario: Turn before unfolding
- **WHEN** a Tick Tank that looks to -X is ordered to deploy
- **THEN** it looks to +X when the structure takes its place

#### Scenario: Facing after packing up
- **WHEN** a deployed Tick Tank packs up
- **THEN** the Tick Tank appears looking to +X

#### Scenario: Deployed weapon
- **WHEN** an enemy is in weapon range of a deployed Tick Tank or a deployed artillery and is ordered as its target
- **THEN** it fires at the enemy without moving

### Requirement: State carried by the swap
A deploy and an undeploy SHALL carry over owner and health ratio. When both forms have the same `strength`, the current health SHALL be the same after the swap, however often it is repeated, and SHALL be at least 1. Between a vehicle and its deployed vehicle form, the experience SHALL carry over in both directions. A Construction Yard SHALL take no rank from its MCV.

#### Scenario: There and back
- **WHEN** a damaged veteran Tick Tank deploys and packs up again
- **THEN** it has the same hit points, experience, rank and owner

### Requirement: No target while a unit deploys
From an accepted deploy order until the swap or a cancel, the unit SHALL NOT take a target, neither from an order nor from its guard scan.

#### Scenario: Enemy next to a deploying tank
- **WHEN** a Tick Tank is ordered to deploy with an enemy in weapon range on its other side
- **THEN** it completes the turn and unfolds

### Requirement: No deployed vehicle below a bridge
A cell with a bridge deck SHALL NOT be a valid deploy cell for a deployed vehicle.

#### Scenario: Deploy on a bridge
- **WHEN** a Tick Tank on a high bridge is ordered to deploy
- **THEN** it does not unfold on the ground below, and uses the nearest valid cell without a deck, if there is one

### Requirement: One unit per deploy cell
A cell SHALL NOT be chosen for a deploy while another unit with an accepted deploy order has chosen a foundation that covers it. The hold SHALL end when that unit unfolds, is stopped or leaves the world. A unit that cannot reach its cell because it was taken on the way SHALL choose again, and SHALL be commandable when there is no other cell.

#### Scenario: Column of tanks
- **WHEN** six Tick Tanks in two rows are ordered to deploy while they drive
- **THEN** all six unfold, each on its own cell

#### Scenario: One free cell for two tanks
- **WHEN** two Tick Tanks are ordered to deploy and only one cell in reach is free
- **THEN** the first one deploys there, and the second one is refused and follows the next order
