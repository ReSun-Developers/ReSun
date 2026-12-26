# Tasks

## 1. Research

- [x] 1.1 Export point, spot, area and sun lights and an emissive material from Blender 5.2 and record the Redot import
- [x] 1.2 Measure the GPU cost of model lights by count, range and shadows
- [x] 1.3 Check `emission_scale` and the shared dark copy on screen

## 2. Tests

- [x] 2.1 Behaviour tests for damage, buildup, power, lights, emission and fog; confirm that they fail on the old code

## 3. Code

- [x] 3.1 `ArtData.damaged_model_path`
- [x] 3.2 `ArtComponent.refresh_visual()` and the damaged body
- [x] 3.3 `ModelLights`: range cap and power gating
- [x] 3.4 `GhostDepot` applies the live state on release

## 4. Docs and checks

- [x] 4.1 `docs/model-lights.md`, `GLOSSARY.md`
- [x] 4.2 Whole suite, gdlint, gdformat
