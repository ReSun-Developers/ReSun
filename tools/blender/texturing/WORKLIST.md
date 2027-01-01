# Texture review list

The December 2026 audit scored an earlier set of 86 Blender renders. Use the current recipes and
installed game assets for new decisions. A previous score does not establish how a model reads on today's terrain.

## Every repaint

- [ ] Keep the editable [source maps](../TEXTURING.md#masters-and-runtime-textures) outside the game tree.
  Compare the installed WebPs with those sources for soft edges, mask bleeding and lost surface detail.
- [ ] Compare the original art, previous model and revision at the same scale, camera angle and lighting.
  Check the main colour, dark gaps, metal, glass and ground contact. Every stain should have a cause.
- [ ] In Redot, inspect the model on the intended terrain in daylight and at night. Where the model has a
  team mask, try light, red and dark owner colours. Check damage and powered states where present.
- [ ] Refresh any [sidebar icon](../GUIDE.md#sidebar-icons). Have a second reviewer check both the in-game
  view and the icon. Record the views actually checked and any outstanding questions.

## Examples

| Surface | Example | What to check |
|---|---|---|
| GDI paint | [Barracks](../assets/gdi_barracks.py) and [Radar](../assets/gdi_radar.py) | Compare ochre, dark yellow and military brown. Keep panels readable without tracing every edge in bright metal. |
| Sloped wall | [Nod War Factory](../assets/nod_war_factory.py) | Paint dark frameless windows on both levels. Fit three small upper side windows to the slope. Interrupt glazing at the red pillars and keep the dashed line separate. |
| Used concrete | [Nod War Factory](../assets/nod_war_factory.py) | Align the warning field with the door. Keep the two track paths close enough for a vehicle, with faded edges. |
| Moving vehicle | [GDI Titan](../assets/gdi_titan.py) | Check that the upper body separates from the ground as the walker turns. |
| Aircraft | [Orca Fighter](../assets/gdi_orca_fighter.py) | Compare the cockpit glass, fuselage and turbine openings in flight and in the fog-topped sidebar view. |
| Emblem | [GDI EMP Cannon](../assets/gdi_emp_cannon.py) | Check the eagle in direct light. A reflection should not obscure the design. |

## Follow-up from the earlier audit

- [ ] Verify the [GDI War Factory](../assets/gdi_war_factory.py) yard and steel against the shared materials.
- [ ] Compare the [GDI MCV](../assets/gdi_mcv.py) hull finishes in game before deciding whether they need adjustment.

Use [Texturing](../TEXTURING.md) for the general rules. Record the asset, revision, owner colour,
lighting, scale and reference for any new finding.
