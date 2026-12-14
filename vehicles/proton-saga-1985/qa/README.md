# 1985 Proton Saga · MDL-0815 · v11

![Custom Saga, exterior views, opening panels and cabin](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v10 on the left and v11 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [review comparison](review.jpg) shows development exports on the left and the
accepted export on the right. Rows 1–3 cover both front mudflap mounts. Rows 4–5
cover the height, finish and projection of the exhaust system.
The accepted GLB has SHA-256
`d98118797d887f1f8fef956c6a8855cd27f274bead599d93b81b5608e2d55b8d`.

## Reference and scope

- The [1985 Kuala Lumpur car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg)
  and the [1987 saloon](https://commons.wikimedia.org/wiki/File:1987_Proton_Saga_1.5_GLX_Saloon_(6819389105).jpg)
  show the window frames, quarter lights, handles, key barrels, rubbing strips and wheel arches.
  For this review the reference capture IDs are `ref1` and `ref2` respectively.
  The red museum front is `ref0` and the 1989 rear is `ref3`. Reference cameras are unknown.
  Matched views compare revisions. Real-car comparisons are qualitative.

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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v11.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v11.glb
cmp /tmp/saga-v11.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 133,522 triangles including instances and
  occupies 6,153,852 bytes. Khronos glTF Validator reported zero errors and warnings.
  A fresh Blender 5.1.2 rebuild matched byte for byte. All 107 project tests and the production build passed.
- Wheelbase is 2.380 m, tracks are 1.390 m front and 1.340 m rear and rolling radius
  is 0.289 m. These are model measurements. Wheel geometry and driving physics are unchanged.
  The viewer binds the Saga crest enamel to the headlight switch.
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

The initial signal lens bevel collapsed triangles along the rim. Reducing its
width preserved the edge. The first exhaust sat low and looked too bright.
The revised casing tucks against the underbody. The front flaps initially missed
the liners. Moving them into the sill exposed red and grey fragments through
the rubber, flagged by independent reviewer `exterior_review`. A separate
tapered mounting return now connects the flap to the arch. The indicator lenses
keep the original material names required by the Gallery tests.

Independent reviewer `exterior_review` passed all six items on the final export.
The final set contains 76 Gallery captures including the default view.
Owner review is unrecorded. The red display car takes priority for the nose.
The 1989 rear view informs the mudflaps and exhaust. Their profiles, attachment
points and dimensions are inferred. The driving controls and wheel setup are unchanged.
Mirrors use simulated reflections and the wipers remain static.

| Feature | Evidence and verdict |
| --- | --- |
| Bumper and air intake | PASS. Display, apron, lower and frontLow show the continuous dark strip, rounded shoulders, stepped red chin and slats beside the fog lamps (ref0, ref1). |
| Front lamps | PASS. Blinker, litBumper and nose show shallow amber lenses with intersecting prisms and end screws. The additional narrow fog lamps remain visible (ref0). |
| Display plate | PASS. Plate and display show a framed two-line plate with angular lettering, clear at both low angles (ref0). |
| Lower trim | PASS. Arch, archOpposite, stripOpposite, frontWheel, flap and tailpipe show dark attached mudflaps and a single hollow right outlet (ref1–ref3). |
| Retained exterior | PASS. Default, hero, back, left, right, crest, trim and window retain the three-box silhouette, emblem, dark frames, mirrors, raised badges and six-spoke wheels with wide tread (ref0–ref3). |
| Panel poses | PASS. Mid, open, above, doors, motor and cargo show no new visible interference. |
