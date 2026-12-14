# Saga v24 · Windscreen wipers

The [matched front, driver and hardware views](sweep.jpg) show the v23 baseline
at `f45e917` on the left and the final v24 export on the right. See also
[default and motion views](park.jpg), [wet glass and cabin views](water.jpg),
[touch controls](touch.jpg) and the [capture and measurement manifest](manifest.json).
The first row estimates the owner's front camera and stroke from the screenshot
of 15 December 2026 at 00:09:06 Singapore time. The camera and phase were
unknown. All revisions use the same comparison cameras and times.

## Reference and design

The [1985 Kuala Lumpur car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg)
and [red 1985 display car](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg)
guide the low parked pair, dark frames and relative proportions.
A [replacement blade listing](https://protonperoduaparts.com.my/product/bosch-front-wiper-blade-for-proton-saga-8v-12v-iswara-lmst-satria-neo-size-18-19-inci-ba1918-2-pieces-1-pair/)
covering the 1985 Saga suggests an 18 and 19 inch pair. The custom model uses
480 and 456 mm horizontal spans for driver and passenger respectively.
Pivot centres, fastener details, arm profiles and travel are fitted to the
model. The parked photos cannot establish exact factory geometry or sweep angles.

## Review history

[Trial comparisons](rework.jpg) show each rejected trial on the left and
the final export on the right, in this order.

- `old` is the owner's rejected v23 baseline. Its 41° driver sweep missed the
  horizontal forward sight line by about 89 mm in the glass projection.
- `trial` moved the driver pivot and lengthened the arms. The passenger tip
  obstructed the corner inspection ray. Its mount moved inboard.
- `v24` is an intermediate label in the manifest. The arm heels still entered
  the lower pivot rings near full travel. Shorter heels and slimmer pads cleared them.
- `heel` passed the sampled joint checks. Independent review found too much
  exposed glass below the parked rubber compared with the photographs.
- `sill` lowered the pair. The passenger tip hooked back at full travel.
- `arc` is the final candidate. Each strip follows a single smooth bow.

Independent reviewer `wiper_review` checked the final export against the
owner image, both parked references and the prior candidates. Visual PASS
for low parking and spacing (nose/front/raised/overhead-park), the passenger
tip (inner/right-park and raised-peak), tapered arms, attachment and pads
(base, low and driver), coordinated driver reach (owner, pilot, left and
right sequences), default view and return (raised-down/stop). Owner review
of this revision is unrecorded.

## Technical checks

Technical PASS for GLB SHA-256
`6f503971315f146d20053c000c53f234122e0c5538c93986badc9fd3287f6c72`.
The 7,759,992 byte file has 201,360 triangles including instances.
Khronos glTF Validator reported zero errors and warnings. Two single-thread
Blender 5.1.2 exports matched byte for byte. The GLB stores the parked
geometry. The Gallery applies the 78° driver and 76° passenger sweeps.

- Sampled 1,201 positions of the projected rubber centreline on the outward
  stroke. At the cabin eye, 30 rays span horizontal offsets from −8° to +8°
  and vertical offsets from −9° to +4°. All 30 fell within the wet-film
  brush footprint, including the horizontal centre. The maximum sampled
  distance was 0.40 mm. This test covers the central driving view only.
- At 49 poses, projected every rubber vertex onto the glass. All hit the
  pane. The deepest rubber overlap was 0.51 mm. Blender triangle overlap
  checks on the transformed parts found contact at each joint and no
  intersection between assemblies, with the gasket or with the scuttle.
  These are discrete checks. They do not simulate rubber pressure.
- Both parked blade profiles passed the 21-section Blender check. The
  checker also passed 49 panel poses and 72 wheel poses. The viewer checks
  covered wet and dry strokes, washing, both speeds, parking, doors, lights,
  acceleration, steering, stopping and reversing in desktop Chromium and
  touch-emulated WebKit. No physical handset was used.
- The previous test required more than half a radian of mismatch at the
  end stops. The new test checks coordinated travel, both individual angles
  and driver coverage, retaining glass and separation checks.

Rebuild from the repository root with the donor commit `b2a21a6` available.

```sh
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v24.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v24.glb
cmp /tmp/saga-v24.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```
