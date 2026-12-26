# Tasks

## 1. Research

- [x] 1.1 Record what plays, how long, and when power, tech and refund apply in TS, RA and OpenRA

## 2. Tests

- [x] 2.1 Behaviour tests for deploy, undeploy, sale, destruction, clock, fog and visuals; confirm that they fail on the old code

## 3. Code

- [x] 3.1 `StructureTransitionComponent` and the `opening` spawn key
- [x] 3.2 Sale and undeploy commit at the end of the transition
- [x] 3.3 Tech, power, radar and production wait for `opened`; no fire and no unit release in between
- [x] 3.4 `ArtComponent` plays the BUILDUP clip in both directions
- [x] 3.5 Clip length from the resource, and `GlobalRules.clipless_deploy_time` for a deploy without a clip

## 4. Checks

- [x] 4.1 Real-frame run and rendered check with a clip from Blender
- [x] 4.2 Whole suite, gdlint, gdformat
