# 1985 Proton Saga · MDL-0815 · v20

The left column shows v19. The right column shows v20 under the same
Gallery lighting. The rows compare the rear shoulder, side glass, front
badge and alloy wheel.

![Paint, glazing and metal finishes](finishes.jpg)

![Custom Saga, exterior views, opening panels and cabin](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v19 on the left and v20 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [turnaround](turnaround.jpg) samples 24 azimuths in 15° steps, starting
at the front. The [closer views](zoom.jpg) use the same angles at 71.5% of the
camera distance. The [review comparison](review.jpg) pairs the first material
trial on the left with the final export on the right. The views are hero,
back, zoom12, rearGlass, sideView, frontWheel, crest and wind. The
[previous roof detail](corners.jpg) is the historical v18 to v19 comparison.
The final GLB has SHA-256 `ddc820371a468e4050f057ed36741956de409e4f39435d133f43b2f703cfc1bf`.

## Reference and scope

- The reference for the finish pass is the published v19 car at
  `a8723ed`. Both versions use identical cameras, lighting, renderer
  settings and frame poses. The target is a richer red with readable
  reflections, a clearer view into the cabin and distinct metal finishes.
  These are visual interpretations for this custom car. No factory paint
  code, measured gloss, optical transmission or physical mirror simulation
  is implied. Historical styling references follow.

- The [1985 Kuala Lumpur car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg)
  and the [1987 saloon](https://commons.wikimedia.org/wiki/File:1987_Proton_Saga_1.5_GLX_Saloon_(6819389105).jpg)
  show the window frames, quarter lights, handles, key barrels, rubbing strips and wheel arches.
  In the v17 manifest real0 is the 1985 car and real1 is the adjacent-year
  1989 rear view linked below. The first-generation side view is real2.
  Matched views compare revisions. Real-car comparisons are qualitative.

- The [first-generation side view](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg)
  and the rear view guide the body-coloured window frames and the
  position of the centre seam. The 1985 car takes priority for the windscreen and mirror
  area. The project styling images are synthetic and secondary. The exact frame
  profile, rubber widths and paint colour are interpretations for this custom car.
  See the [dimension notes](../blueprint.json).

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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v20.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v20.glb
cmp /tmp/saga-v20.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 177,869 triangles including instances and
  occupies 7,086,532 bytes. Khronos glTF Validator reported zero errors and warnings.
  A fresh Blender 5.1.2 rebuild matched byte for byte. All 108 project tests and the production build passed.
- Wheelbase is 2.380 m, tracks are 1.390 m front and 1.340 m rear and rolling radius
  is 0.289 m. These are model measurements. Wheel geometry and driving physics are unchanged.
  The viewer binds the Saga crest enamel to the headlight switch.
  The wheels retain the v12 arch profiles and centres.
- Every painted window frame follows its door hinge and contacts both the seal and
  door skin. At 336 heights per side, three rays check for two painted faces
  separated by the recessed post. Another 400 rays per door sample the waist
  strip just above the door skin. These probes cover the central seam and the
  exposed straight lengths of the strips. The corner transitions are reviewed visually.
- The six closed seals share their inner boundaries with the panes. The check welds hard
  edges by position, checks side-window contact with each door and tests both divider bars.
  All four window scrapers touch the respective seals and doors and share their hinges.
  After welding split edges, each edge of the four frames and four scrapers
  belongs to two faces. A grid of 2,964 vertical rays checks both lower windscreen
  corners for exposed sheet metal or holes. A further 82 oblique rays check the
  paint beside the windscreen at the angle used for the mirror close-ups.
  The shoulder test returned 21,222 surface hits across both sides.
- The four vinyl caps must move with their respective doors and contact both the
  painted door and the scraper. Four pairs of imported cabin trim pieces must
  clear the windscreen. Fourteen samples on each door top in front of the
  mirror check for exposed paint. Eight rows of 259 samples on each side follow rays
  through the visible front glass and check that no near-side painted inner
  return is visible there. The angled ends are also reviewed in the Gallery.
- The plan-view test scans the front bend at 106 sections per side,
  spaced 1 mm apart. A ray every 0.25 mm across each section locates the
  dark strip between the roof and the painted moving frame. It must stay
  continuous and its inner edge must follow the widening body without
  reversing direction. The same probe fails on v18 at y = −243 mm.
- Across both sides, 588 probes check the rear bumper strip, 784 check the
  adjacent red panel and 1,470 check the front wing enamel above the arches.
  Two oblique sight lines check the lamp backing through the outer lenses.
  Another 613 forward rays at 2 mm intervals check the bonnet seal above the lamps.
  Both washer jets must contact the bonnet and move with its hinge.
- Rays at 2 × 1 mm spacing found no gaps in the repaired regions of the boot and
  bonnet. The checker samples each parked wiper at 21 points relative to the curved
  windscreen and probes the six rear optics at 27 heights each for visibility and
  the material names expected by the viewer. Front optics are visible at 20 heights
  per lens on each side. Another 3,420 samples cover the lower corner lenses
  and their side returns. A 1 mm longitudinal sampling interval across 41 sections
  checks that the boot edge curves down progressively without a reversal.
- The moving boot and fixed shoulders share a longitudinal profile with a
  nominal 5 mm lateral gap. At 282 positions along each upper edge and 82
  down each rear face, three rays check the moving skin, recessed gutter
  and fixed shoulder. The two painted samples differ by less than 2 mm.
  The gutter sits 6–16 mm below the lid at the samples.
  Across the two C post joins, 6,728 vertical probes check coverage and
  adjacent surface heights. Another 619 rays cover the sill above the lamps
  and plate, and 2,408 check for painted metal along the upper screen border.
  The tolerances apply to this model. Factory tolerances are unknown.
- The roof check samples 7,191 positions around the aerial and 166 on the
  two channels. The windscreen check follows 62 sight lines through the glass
  to detect painted pillar returns. Another 4,032 rays sample both ends of
  the scuttle. The checker verifies surface contact along the rearview
  assembly from the roof to the pane and along the aerial to the mast.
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
- Chromium used Metal. The lamp checks cover switch states and the welcome
  view. WebKit material samples verified the lit crest, both headlamps, fog
  lamps, brake lenses, left and right indicators and both phases of the hazards.
- The comparison views use a fixed perspective camera and fixed panel positions in the Gallery.
  Browser interaction tests use normal controls.

## Material review

The first export reduced the pale reflection on the side window and
separated the wheel finishes. Its strong clear coat washed out the boot
and roof under the studio lights. Six temporary parameter previews helped
select the second export. Both paint layers were adjusted in Blender.
The Gallery lighting, exposure and environment stayed fixed.

In the fixed 1000 × 580 rear view (zoom12), the number of near-white
pixels with all three decoded JPEG channels above 248 was 7,283 in v19,
26,351 in the first trial and zero in the final v20. In sideView the
99th percentile of rounded 0.299R + 0.587G + 0.114B fell from 181 to 145
across x = 400–574 and y = 129–401. The roofView windscreen crop at
(172, 336), 584 × 178 pixels, went from 137 to 133 on the same scale.
These comparisons describe the captured images only. They do not measure
physical reflectance or rule out a bright highlight at every angle.

The v19 and v20 exports have matching triangle positions and winding for
all 580 meshes after sorting triangles across material groups. All 589 node
records, the camera and the six animation clips including their keyframe
data match. The machined lip, hub surround and fasteners now use a
different material from the satin spokes, darker barrel and brake disc.
There are seven material groups per wheel, up from five.

## Visual acceptance

Independent reviewer exterior_review inspected the 263 final Gallery
captures against v19 and the first trial. All four items passed. Owner
review is unrecorded. The grille in zoom0 and the boot in zoom12 still
show pale pink highlights facing the light, with detail retained.

| Feature | Independent verdict and evidence |
| --- | --- |
| Red finish | Pass. Default, hero, hoodTop and back show deeper red and clear panel edges. The large white patches in the first trial are contained in rearGlass and spin12. |
| Glass | Pass. Wind, roofView, glassSky, both sideView angles and rearGlass retain cabin visibility with a light blue-grey tint and angle-dependent reflections. |
| Metals | Pass. FrontWheel and frontL separate the polished lip, satin spokes and red centre. Crest, litCrest and bootLetters retain relief and readable lettering. |
| Body and cabin | Pass. Joint, jointOpp, foreOpp, roofViewOpp, rearJoin, litNose, panel poses, cabin and all 48 turntable frames retain the previous styling and seams. |
