# Design

## What a deployed vehicle is

The original does not have a flag for it. According to ModEnc it treats a building with `UndeploysInto` and `Foundation=1x1` as a vehicle, which among other things forbids the sale. `EntityData.is_deployed_vehicle()` follows this rule, so no data can disagree with it. A Construction Yard has a 3x3 foundation and stays a base building.

`BaseNormal=no`, which takes the build radius away, is set on all four buildings in rules.ini. Defences have it too, but ReSun has no such field yet. That is a separate gap and not touched here.

## Facing

ModEnc lists the side per building flag: `TickTank`, `SensorArray` and `ICBMLauncher` face east, the lower right of the screen, and `Artillary` faces north, the upper right. In the game's axes these are +X and -Z. A vehicle looks along its local -Z, so east is a yaw of -90 degrees. The structure itself is never turned: its model already looks to that side. The unit that packs up gets the `deploy_rotation` of its own data. It is 0 for the MCVs, so they come out as before.

## Veterancy

The experience goes along and not the rank, which is derived from it. A yard is not a deployed vehicle and has no rank, so an MCV still loses its rank when it deploys, as before.

## Turning with an enemy in range

A guarding unit looks for targets several times a second, and its body-mounted weapon turns the body. That works against the deploy turn at the same speed, so a Tick Tank next to an enemy would never finish it. The unit therefore refuses targets between the order and the swap, like it already refuses move orders. Its structure looks for a target of its own afterwards.

## Sources

- Original rules.ini and art.ini: `TTNK`/`GATICK`, `ART2`/`GAARTY`, `LPST`/`GADPSA`, `ICBM`/`GAICBM`.
- ModEnc: [UndeploysInto](https://modenc.renegadeprojects.com/UndeploysInto), [Unsellable](https://modenc.renegadeprojects.com/Unsellable), [BaseNormal](https://modenc.renegadeprojects.com/BaseNormal), [TickTank](https://modenc.renegadeprojects.com/TickTank), [Artillary](https://modenc.renegadeprojects.com/Artillary), [DeploysInto](https://modenc.renegadeprojects.com/DeploysInto).
