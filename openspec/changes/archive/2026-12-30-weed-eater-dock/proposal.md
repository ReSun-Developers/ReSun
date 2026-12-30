# The weed eater harvests veins and unloads them (#732)

## Why

The weed eater looks for tiberium, has no room for a load, and its dock, the Tiberium Waste Facility, has no way in. The `VEINS` overlay is not a resource, and unloading books every load as credits.

## What Changes

The weed eater collects only the category `weed` and unloads at the waste facility, on a pad in the eastern column of its foundation. A load goes to the owner's storage of its own category, so weeds are no money. A harvester takes orders only to resources that it collects and to docks that accept them. Veins can be harvested, one bale per cell, and do not spread.

## Impact

`HarvestComponent`, `DockUnloadComponent`, and the data of the weed eater, the waste facility, the `VEINS` overlay and the `vein` resource type. The chemical missile, which is what the weeds are for, needs the superweapon code first.
