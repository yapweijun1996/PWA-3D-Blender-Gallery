# 1985 Proton Saga · MDL-0815 · v16

![Custom Saga, exterior views, opening panels and cabin](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v15 on the left and v16 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [turnaround](turnaround.jpg) samples 24 azimuths in 15° steps, starting
at the front. The [review comparison](review.jpg) pairs intermediate
exports on the left with the final model on the right. Each group of five rows
shows the rear door channel, its upper corner, the front three-quarter view,
the windscreen header and the rearview housing.
The final GLB has SHA-256 `401e2ce8282db31b2ebdda14b060f7d0bd41471d118c373956a94c927b040c2a`.

## Reference and scope

- Two supplied screenshots show the rear roof corner and the front windscreen.
  The rearUser and frontUser views approximate their perspectives. The original
  camera settings are unknown. The manifest records the screenshot hashes.
  The private screenshots are excluded. The left column shows v15 under the
  same cameras as v16. The first rows match the supplied rear and front views.

- The [1985 Kuala Lumpur car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg)
  and the [1987 saloon](https://commons.wikimedia.org/wiki/File:1987_Proton_Saga_1.5_GLX_Saloon_(6819389105).jpg)
  show the window frames, quarter lights, handles, key barrels, rubbing strips and wheel arches.
  In the v16 manifest real0 is the 1985 car and real1 is the adjacent-year
  1989 rear view linked below. Reference cameras are unknown.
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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v16.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v16.glb
cmp /tmp/saga-v16.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 168,801 triangles including instances and
  occupies 7,033,528 bytes. Khronos glTF Validator reported zero errors and warnings.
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

## Visual acceptance

In the first export, deleting the old aerial also removed part of the roof.
Restricting the cut to the mast and reshaping the foot restored the surface.
The next pass left a red patch through the interior mirror bracket. A deeper
pad and a dark headlining return closed it. Independent review then found a
pointed end and a hairline on the rear channel in topRear. The final revisions
tuck the channel into the C post, limit the lining material to the interior
and refine the front mirror plinth. The cabin side of the front channel tapers
inside the lining to prevent a small red triangle showing through the opposite
upper windscreen corner. The review sheet shows intermediate
exports in build order. Lighting and camera settings are unchanged.

The independent review used a set of 179 Gallery captures including the default page.
Owner review is unrecorded. The glass of both mirror types uses simulated
reflections. Wipers remain static. The checks cover the views and poses listed.

| Feature | Evidence and verdict |
| --- | --- |
| Roof channels | PASS. TopRear, rearTrack and its opposite show the channel ending at the quarter without the jagged pale strip. |
| Roof and C posts | PASS. RearTurn, rearGlass, rim and lip retain the seal and heater lines with a smoother roof highlight. |
| Front corners | PASS. FrontUser, aBase and opposite views show clear glass without the red wedges. |
| Header and aerial | PASS. Header, headerOpp and wind show an uninterrupted painted edge above the seal and a seated aerial. |
| Scuttle | PASS. FrontCap and frontOpen on both sides show the tray joining the wings without the detached end caps. |
| Interior mirror | PASS. InnerMirror and fromSeat show a supported housing and recessed glass facing the cabin. |
| Open panels | PASS. UpperOpen, frontOpen, halfB and open retain the fixed channels and moving door frames. |
| Whole car | PASS. Spin0–23, hero, back and shot preserve the custom wheels, lamps, red body and v15 boot fit. |
