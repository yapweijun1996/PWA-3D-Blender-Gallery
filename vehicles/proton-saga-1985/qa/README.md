# 1985 Proton Saga · MDL-0815 · v12

![Custom Saga, exterior views, opening panels and cabin](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v11 on the left and v12 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [review comparison](review.jpg) shows intermediate exports on the left and the
accepted export on the right. Rows 1–2 cover liner interference in the rear lips.
Rows 3–5 show the wing reflections and front bumper return. Rows 6–8 show the rear tub and trim. The accepted GLB has SHA-256
`197cf0e4e2901a8416cd94114e7a9885ca2bffe20560cb6a510270436c2b83b5`.

## Reference and scope

- The [1985 Kuala Lumpur car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg)
  and the [1987 saloon](https://commons.wikimedia.org/wiki/File:1987_Proton_Saga_1.5_GLX_Saloon_(6819389105).jpg)
  show the window frames, quarter lights, handles, key barrels, rubbing strips and wheel arches.
  For this review the reference capture IDs are `ref1` and `ref2` respectively.
  The red museum front is `ref0` and the 1989 rear is `ref3`. Reference cameras are unknown.
  Matched views compare revisions. Real-car comparisons are qualitative.

- The [first-generation side view](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg)
  (ref4) supplements the two early saloon photos for the continuous painted sill and
  raised wheel opening edges. The 1985 photo takes priority. The wheel openings
  are fitted to the custom tyres. Their curvature and the longitudinal placement
  of the wheelbase are visual estimates. See the [dimension notes](../blueprint.json).

- The [early illuminated badge](https://paultan.org/2019/09/24/gallery-the-evolution-of-protons-logo-1985-to-2019/)
  and [detail photo](https://paultan.org/image/2019/09/Proton-Logo-Old-to-New-2.jpg)
  guide the raised chrome facets, star above the crescent and
  recessed grille. The red display car guides the grille colour and mirror caps.
  The simulated warm light level and switch pairing are interpretations.
- The [National Museum Saga](https://www.muziumnegara.gov.my/en/proton-saga-car)
  provided a second angle on the dark lamp borders, clear corner
  lenses, central crest and bumper strip. The trim and paint vary between cars.
- [Proton gallery](https://www.proton.com/happenings/2021/november/proton-unveils-new-brand-gallery)
  and [front detail](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg)
  informed the red paint, twin grille openings, badge, rectangular lamps, bumper and original proportions. The six-spoke alloys, wide patterned tyres, fog lamps and projected welcome marks are custom features requested for v6.
- [Owner's car](https://paultan.org/2016/10/13/proton-search-saga-owner-mohd-isa-wins-new-one/)
  and [Bernama](https://lifestyle.bernama.com/news-en.php?id=2320438) informed the right-hand-drive
  layout, twin-spoke wheel, analogue instruments, vents, radio and manual gear lever.
- The [1990 restoration](https://paultan.org/2023/06/28/1990-proton-saga-1-5s-by-dream-street-restoration-a-year-and-a-half-long-project-for-the-og-national-car/)
  and [1989 rear view](https://commons.wikimedia.org/wiki/File:1989_Proton_Saga_(Magma)_1.3S_4-door_saloon_(19203962874).jpg)
  are adjacent-year references. Upholstery, boot trim, lamp details, emblem and engine bay
  are approximations. No reference photos are embedded. This is an unofficial reconstruction.

## Rebuild and verify

Run from the repository root with Blender 5.1.2 and Git history containing `b2a21a6`.
The builder verifies the donor GLB hash before importing it. Use a single thread for
repeatable tangents. The check reads the exported clips back into a fresh scene.

```sh
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v12.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v12.glb
cmp /tmp/saga-v12.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 142,388 triangles including instances and
  occupies 6,330,056 bytes. Khronos glTF Validator reported zero errors and warnings.
  A fresh Blender 5.1.2 rebuild matched byte for byte. All 108 project tests and the production build passed.
- Wheelbase is 2.380 m, tracks are 1.390 m front and 1.340 m rear and rolling radius
  is 0.289 m. These are model measurements. Wheel geometry and driving physics are unchanged.
  The viewer binds the Saga crest enamel to the headlight switch.
  The highest shell vertex within 150 mm of the centreline, excluding the aerial,
  measures 1.3603 m in both versions.
  The two axle centres move aft together by 37.07 mm in the model, to Y = -1.318
  and +1.062 m. Wheel pivots and shadow placement use the same coordinates.
- The test samples each outer opening from the hub at 10-degree steps between
  40 and 140 degrees, measured from the forward horizontal. It tests the first
  shell or formed lip beyond 730 mm lateral offset in 1 mm radial steps.
  The 40° and 140° results below are measurements of the model.
  The 11 readings per wheel are symmetric to the sampling resolution. A second
  check uses 4,192 rays to verify uninterrupted paint from 30° through 160°.

| Opening | v11 radii, mm | v12 radii, mm | v12 at 90°, mm |
| --- | --- | --- | --- |
| Front left | 335 / 404 | 349 / 349 | 339 |
| Front right | 340 / 392 | 349 / 349 | 339 |
| Rear left | 308 / 400 | 334 / 334 | 322 |
| Rear right | 315 / 397 | 334 / 334 | 322 |

- The six closed seals share their inner boundaries with the panes. The check welds hard
  edges by position, checks side-window contact with each door and tests both divider bars.
  All four window scrapers touch the respective seals and doors and share their hinges.
  The shoulder test returned 21,222 surface hits across both sides.
- Rays at 2 × 1 mm spacing found no gaps in the repaired regions of the boot and
  bonnet. The checker samples each parked wiper at 21 points relative to the curved
  windscreen and probes the six rear optics at 27 heights each for visibility and
  the material names expected by the viewer. Front optics are visible at 20 heights
  per lens on each side. A 1 mm longitudinal sampling interval across 41 sections
  checks that the boot edge curves down progressively without a reversal.
- The imported mirrors are checked for hinge ownership, contact at the mounting
  joints and clearance from the glass. The boot hardware follows the boot hinge.
  Probes verify the slot openings and crossbars, plus 710 samples across the black
  front bumper strip. The crest inserts are separate and share the Saga enamel.
- The checker verifies contact between the fascia and front strip, each front
  mudflap, its mount and the body, each rear flap and liner, and the tailpipe,
  silencer and underbody. Front rays identify the fog lenses, intake slat,
  indicator faces and fasteners. Lens material checks distinguish left and right.
- The exported front doors open 62 degrees, rear doors 54, bonnet 48 and boot 56.
  Tests covered 49 positions per panel over 0.8 seconds, including half frames at 30 fps,
  against fixed geometry and all 36,015 independent two-panel combinations. Wheel checks
  covered 72 poses including front steering from -25 to +25 degrees. No intersections
  were detected in these samples. The tests do not prove continuous clearance.
- Chromium 160 at 1440 × 900 and WebKit 27.2 at 390 × 844 loaded the matching GLB.
  Checks covered panel opening and closing, light switches, welcome projections, acceleration,
  steering, braking, reverse, reset, camera changes and exit. The mobile viewport used
  simulated touch for buttons and pointer input for held pedals. No physical phone was tested.
- WebKit material sampling verified the crest, headlights, fog lamps, brake lights,
  independent left and right signals and hazards at both ends. Chromium used Metal.
- The comparison views use a cloned camera and fixed panel positions in the Gallery.
  Browser interaction tests use normal controls.

## Visual acceptance

The original wheel centres sat forward of the openings. Repositioning the axles
revealed steering interference in the inner wheelhouse. The front axle components
were moved with the wheels and the inner liner was reshaped for the steering sweep.
The first formed lips exposed the donor liners through the rear paint. The return
now covers the recessed backing and tapers into the mudflap. A trial adjustment
at the bumper extended too high and failed a paint probe at 30 degrees. The wrap
now ends below the crown. Independent review found two small remnants of the
donor trim material and a view of the seat cloth through the rear wheel wells.
Both quarters now use the new paint through the former trim line. The two inner
tubs close the space between the seat and the tread. The checker adds 870 trim
samples and 302 inner tub samples to the crown checks. The sill has a continuous folded section below the doors.

Independent reviewer `exterior_review` checked the final export. The final set contains
92 Gallery captures including the default view. Owner review is unrecorded.
Mirrors use simulated reflections and the wipers remain static.

| Feature | Evidence and verdict |
| --- | --- |
| Stance and proportions | PASS. Silhouette, silhouetteR, left, right, front and rear show a retained three-box profile with the wheels centred beneath the crowns (ref1, ref2, ref4). |
| Front wings | PASS. FrontL, frontR, both rake angles and frontWheel show smooth painted returns from the bumper to the mudflap (ref0, ref1, ref2). |
| Rear quarters | PASS. RearL, rearR, both rake angles and flap show smooth lips and an unobstructed rear shut line and fuel door (ref2, ref3). |
| Metal finish | PASS. Sill, both silhouettes and line views show continuous lower panels and cleaner reflections above the openings (ref1, ref4). |
| Retained features | PASS. Default, hero, back, nose, litNose, window, mirrors and arch views retain the emblem, lights, glazing, badges and custom six-spoke wheels with wide tread. |
| Moving panels | PASS. Mid, open, above, doors, motor and cargo show no new visible interference. |
