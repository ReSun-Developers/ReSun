# batch-model-loading Specification

## MODIFIED Requirements

### Requirement: One list of the models of an entity
`EntityModels` SHALL be the only place that decides which model files an entity can show: its body, its damaged body (structures only), the model of each socket, each clip with a model of its own, the damaged variant of each clip whose role can show one, and the same for what it deploys or undeploys into. Each path SHALL be resolved for the active theater and listed once. Everything that loads models ahead of time SHALL use this list.

#### Scenario: Structure with every kind of model
- **WHEN** a structure has a damaged body, a clip with a damaged variant, and two sockets with the same turret model
- **THEN** the list SHALL hold all five files once each

#### Scenario: Building placed after the batch
- **WHEN** the listed models have loaded and the structure is placed and then damaged
- **THEN** its body, turrets, clips and damaged body SHALL be shown without another load
