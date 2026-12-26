## MODIFIED Requirements

### Requirement: FactoryComponent registers in factories group
FactoryComponent SHALL add itself to the `"factories"` group on `_ready()`. A factory that unfolds after a deploy SHALL join when it is unfolded. ProductionManager SHALL query this group to find factories. A factory that folds up SHALL still be counted, so its queue stays, but SHALL NOT be chosen to release a unit.

#### Scenario: Factory registered in group
- **WHEN** a building with FactoryComponent enters the scene tree
- **THEN** FactoryComponent SHALL be in the `"factories"` group

#### Scenario: ProductionManager queries factories group
- **WHEN** ProductionManager needs to find a factory for queue type "infantry" and player_id 1
- **THEN** ProductionManager SHALL query `"factories"` group
- **THEN** ProductionManager SHALL filter by `produces` containing "infantry" and matching `player_id`

#### Scenario: Factory folds up
- **WHEN** a player has two matching factories and sells one that has a `BUILDUP` clip
- **THEN** a completed unit leaves from the other factory
