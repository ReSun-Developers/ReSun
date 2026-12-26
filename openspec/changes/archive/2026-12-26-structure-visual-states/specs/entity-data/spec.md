## ADDED Requirements

### Requirement: ArtData damaged base model path

`ArtData` SHALL expose `damaged_model_path: String` (default `""`), the model that replaces `model_path` at low health. It applies to structures only.

#### Scenario: Default
- **WHEN** an `ArtData` is created with no fields set
- **THEN** `damaged_model_path` is empty and the body never changes with health
