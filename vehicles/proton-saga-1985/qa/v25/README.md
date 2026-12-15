# 1985 Proton Saga · MDL-0815 · v25

[Gallery](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Evidence manifest](manifest.json) · [Previous review](../v24/README.md)

Independent visual review by `exterior_audit` passed the six exterior checks below. Technical checks passed. The owner authorized release after checks. Personal feedback on this export is unrecorded.

![Default viewer, body, moving panels and lamps](whole.jpg)

## Same-camera comparisons

The left column shows v24 at `523c272`. The right column shows the v25 release candidate, build `twelve`. All four sheets use the same camera and lamp settings on both sides.

| Check | Result | Observation |
| --- | --- | --- |
| Front door cuts | PASS | Both cuts continue through the bend below the mirrors in wingTip, browOpp and screenFoot. |
| Open A pillars | PASS | The jagged edge and opening into the engine bay are closed in frontOpen and cardFront on both sides. The grey dash end and painted inner fold remain visible. |
| Fixed glass | PASS | The red notch at aBaseOpp and the tabs at joint and cPostR are gone. The dark dot from the intermediate build is absent in brow and owner1Opp. |
| Lamp flares | PASS | Headlamps, fog lamps and rear lights fade across the bumper without a straight cutoff. Check litBumper, fogLights, rearLights and signalLeft. |
| Side frames and mirror pads | PASS | The roof seam turns without the earlier bump in jointOpp. The stray diagonal streak is gone in mirror-1 and mirrorCloseOpp. |
| Rear arches | PASS | The diagonal crease in rearCut and red slivers inside the lips in rearL and rearR have cleared. |

![Door cuts and open A pillars](posts.jpg)
![Glass corners and mirror mounts](glass.jpg)
![Rear arch details](arches.jpg)
![Headlights, fog lamps, rear lamps and indicator](lighting.jpg)

The pillar foot still has simplified inner facets. Extreme close-ups show slight segmentation at the lower seal and some variation in apparent seam width at oblique angles. Normal orbit views showed no obvious new breaks.

## Comparison with photographed cars

- The [red 1985 car](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg) and [Kuala Lumpur 1985 example](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg) show the narrow two-level grille, centre shield, rectangular lamps, black bumper strip and low paired wipers. The model retains these features.
- The [first-generation side view](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) shows a flatter wheel opening, longer side moulding across the rear arch and a small front wing badge. The model has rounder openings, an interrupted strip and no small wing badge.
- The [1989 Magma rear view](https://commons.wikimedia.org/wiki/File:1989_Proton_Saga_(Magma)_1.3S_4-door_saloon_(19203962874).jpg) is a later variant. The model's bumper is rounder and its PROTON lettering differs. This view cannot establish 1985 trim specifications.

Six-spoke sports wheels, wide treaded tyres, fog lamps and welcome projections are intentional custom features. The photographs support qualitative comparisons only. Camera calibration, hidden surfaces and exact factory dimensions remain unknown.

## Repair history

The first two builds exposed a split roof channel and a hinge collision. A revised frame profile cleared both. Independent review of build six passed the lamps and arches but found breaks near the mirror, a gap inside the jamb and remaining seal artefacts. Builds six and seven also failed hinge clearance. Build eight exposed the wing top beside the scuttle. Later builds reshaped the wing, rolled the fixed pillar edge and removed overlapping scan faces. An oblique ray from cardFront still reached the inner wing in build eleven. Extending the painted return behind the hinge cut in twelve closed that path. No viewer camera change was required.

## Verification

The release GLB has SHA-256 `a7a33e2c493601509f90843c46d60fae7ce657addae8e993ae0bd369513dfa08`, 7,856,576 bytes and 205,250 triangles including instances. Two Blender 5.1.2 exports matched byte for byte. Khronos glTF Validator reported zero errors and warnings.

- The Blender checker passed 49 panel poses, 36,015 panel pairs, 72 wheel poses, 21,222 quarter panel probes, 4,192 lip probes and 870 quarter trim probes. Sampling does not guarantee every intermediate pose.
- All 116 tests passed, including a camera-facing lamp test at three vehicle headings. The production build completed.
- Desktop Chromium and touch-emulated WebKit loaded the verified bytes. Checks covered panel controls, lights, rain, both wiper speeds, wash, parking, camera changes, steering, acceleration, braking, reverse and return to the showroom. Driving inputs used keyboard events in both sessions. No physical phone was tested.

![Desktop and emulated touch sessions](controls.jpg)

The comparison set contained one initial Gallery screenshot and 340 controlled views per version. Both sets were checked against their capture hashes. The manifest retains selected views and sheet hashes. Each camera array contains eye XYZ, target XYZ and vertical field of view in degrees. Optional offsets use the 580-pixel reference height with negated X and Y offsets in the camera view. The pose is the panel opening step in seconds after closing all panels. Crops use centre X, centre Y, width and height. Photo hashes identify the inspected browser captures. Third-party photographs are linked only.

Rebuild from the repository root with full history including donor commit `b2a21a6`.

```sh
scripts=vehicles/proton-saga-1985/build
work=$(mktemp -d)
blender -b -t 1 --factory-startup --python-exit-code 1 -P "$scripts/coachwork.py" -- "$work/saga.glb"
cmp "$work/saga.glb" public/models/proton-saga-1985-coachwork.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P "$scripts/check_opening.py" -- "$work/saga.glb"
npm test
npm run build
```
