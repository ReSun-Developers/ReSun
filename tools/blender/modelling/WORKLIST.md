# Model review list

Use this list when a model changes. The December 2026 audit measured an earlier set of 86 models in
Blender. Its counts describe that snapshot. Check the current export in Redot before assigning a verdict.

## Every model

- [ ] Gather the original sprite or voxel views and supporting renders. Mark the major volumes.
- [ ] Compare the clay silhouette in Redot at matching scale. Check the footprint or unit dimensions,
  pivot, facing and clearance. Fix the large shapes before adding surface detail.
- [ ] Check the exported triangles against the [contract](../../../docs/model-authoring-contract.md#triangle-counts).
  Give a reason for geometry that could otherwise be painted.
- [ ] Ask a second reviewer to compare the reference, previous version and revision at game zoom.

## Examples

These examples apply when a model has the indicated feature. Use its own reference to decide the shape.

| Feature | Example | What to check |
|---|---|---|
| Protruding detail | [Nod War Factory](../assets/nod_war_factory.py) | Two thin cables rise from the ground and one descends from the roof. Their bends stand off the wall. Paint the dashed marking behind them. |
| Separate weapon | [Nod SAM](../assets/nod_sam.py) | Watch the launcher rise during buildup. Compare the final frame with the mounted turret. |
| Active equipment | [GDI Radar](../GUIDE.md#repainting-the-accepted-gdi-radar) | The floor is closed before the housing rises. The dish is present during buildup and lines up with its active pose. Preserve the accepted mesh for repaints. |
| Moving aircraft parts | [GDI Dropship](../assets/gdi_dropship.py) | Check parked, climbing, cruising and landing poses. Turbines follow height in both directions. |
| Faction variants | [GDI EMP Cannon](../assets/gdi_emp_cannon.py) | Reuse the common shape and socket positions. Confirm the correct badge, damaged body, turret and buildup for each faction. |

## Follow-up from the earlier audit

- [ ] Recheck the [GDI MCV](../assets/gdi_mcv.py) for flicker along the hull at X = ±0.6 m.
  The earlier audit flagged coplanar faces. Inspect the present model while turning before changing it.

Record new findings with the asset, commit, reference view, failing pose or angle, and a comparison
that shows the fix. See [Modelling](../MODELLING.md) for the full procedure.
