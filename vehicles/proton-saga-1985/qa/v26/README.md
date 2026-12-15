# 1985 Proton Saga · MDL-0815 · v26

[Open the Gallery](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Evidence manifest](manifest.json) · [Rebuild commands](../v25/README.md#verification)

The comparison sheets show v25 at `ae29eb4` on the left and v26 on the right. Independent visual review by `exterior_audit` and technical checks passed for build `lock`. The owner authorized publication after checks. Personal feedback on this export is unrecorded.

## Body and full orbit

**A · PASS.** The [first-generation side reference](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) guided the 1.5 S wing badges, narrower raised moulding over the rear arches and flatter crowns. Each door carries its part of the strip. The fuel door remains clear above it. The arches still have softer corners than the photographed car. The sport wheels, wide tyres and auxiliary lights are custom choices. The [red display car](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg) and [1985 front view](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg) guided preservation of the narrow grille, shield and front lighting. The [1989 rear view](https://commons.wikimedia.org/wiki/File:1989_Proton_Saga_(Magma)_1.3S_4-door_saloon_(19203962874).jpg) shows a later variant. The bumper contour and rear lettering remain approximate.

![Side strip, badge, lock and open panels](exterior.jpg)

**B · PASS.** The two [lower](macro.jpg) and [upper](roof.jpg) close orbits each cover 36 azimuths in 10° increments. The 24 whole-car views below use 15° increments. No obvious new breaks at the mirror, glazing, pillars or arch joints. Both front locks remain clear in doorLock, doorLockOpp, frontHandle1 and frontHandle-1. The reviewer checked both locks with the doors half and fully open as well. Fine angular changes in the rubber corners and simplified inner pillar surfaces remain visible at high magnification.

![Complete orbit](spin.jpg)

## Cabin and test drive

**C · PASS.** The [1990–92 Saga interior](https://commons.wikimedia.org/wiki/File%3A1990%E2%80%931992_Proton_Saga_1.5L_saloon_in_Cyberjaya%2C_Malaysia_%2808%2C_Interior%29.jpg) provides same-generation guidance for the twin dials, low two-spoke steering wheel, padded hub, vents and console. Exact 1985 trim is uncertain. The 180 km/h speedometer and 8,000 rpm tachometer move in the Gallery. Fuel, temperature, odometer, clock and radio are decorative. The small dial labels are easier to read in the showroom close-up than on a phone.

![Dashboard, wheel, markings and centre stack](interior.jpg)

**D · PASS.** Headlamps light the instruments. The arrows follow the turn signals and hazards. Fog and headlamps use different beam widths. Reverse and signal lamps illuminate the nearby ground. The drive model follows the rear axle, differentiates inside and outside wheel travel and shares tyre grip between braking and cornering. Rain reduces grip. The tachometer uses five simulated ratios. These are game parameters, with no claim of measured factory performance.

![Lamp comparison](lights.jpg)
![Desktop Chromium and touch-emulated WebKit](controls.jpg)

Both browsers loaded the exact GLB. Tests covered the six-panel controls, seven light switches, chase, cabin and side cameras, acceleration, steering, rain, both wipe speeds, washer and parking, braking, reverse and return to the showroom. The mobile session used tap controls and keyboard driving inputs on an emulated viewport. No physical phone was tested.

## Verification and repair history

- The 8,409,104 byte export contains 221,666 triangles including instances. Two single-thread Blender 5.1.2 exports matched SHA-256 `4342ab0787b70522af661ee8024170840912531949b09ef5294b4149a08ff287`. Khronos glTF Validator reported zero errors and warnings.
- Blender checked 49 opening poses, 36,015 panel pairs, 72 wheel poses, 21,222 quarter panel probes, 4,192 lip probes and 870 quarter trim probes. The new lock and trim probes failed on the obscured lock and passed on both sides of the final build. Discrete samples cannot prove every possible angle.
- All 119 tests passed. The production build completed. New tests cover wet and dry cornering under braking, simulated shifts and reset, the two exported gauge pivots, lighting and steering hierarchy.
- Build `trim` changed the silhouette and mouldings. Build `cabin` exposed four zero-area faces on the horn insert. A smaller bevel cleared them. Build `crest` passed geometry checks but independent review found both front lock barrels obscured by the raised trim. Build `lock` moved the centres up 22 mm and reduced the outer radius to 11 mm, leaving paint visible above and below. A slow preliminary software-rendered Chromium run was stopped. A fresh Chromium session with Metal requested completed the final checks.
- Each version has one default Gallery screenshot and 421 matched views. All capture hashes were checked. The manifest records the published sheets, selected raw image hashes, source identities and reference screenshot hashes. Third-party photographs are linked only. Camera arrays use eye XYZ, target XYZ and vertical field of view in degrees, followed by optional negated view offsets relative to 580 pixels of height. Pose is the opening time in seconds after closing all panels. Crop coordinates are centre X, centre Y, width and height.
