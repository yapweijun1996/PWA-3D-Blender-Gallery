# 1985 Proton Saga · MDL-0815 · v32

See the [v32 exterior, cabin, lighting, wheels and 360° review](v32/README.md).

## Archived v31 review

See the [v31 panel gaps, seating and instrument checks](v31/README.md).

## Archived v30 review

See the [v30 fascia, paint, glass and mirror comparisons](v30/README.md).

## Archived v29 review

See the [v29 glazing, body and H-pattern shifter checks](v29/README.md).

## Archived v28 review

See the [v28 exterior and cabin comparisons](v28/README.md).

## Archived v27 review

See the [v27 body, mirror, instrument and night drive checks](v27/README.md).

## Archived v26 review

See the [v26 exterior, cockpit, test drive and orbit checks](v26/README.md).

## Archived v25 review

See the [exterior review, reference comparison and technical checks](v25/README.md).

## Archived v24 review

See the [wiper comparison, motion checks and rebuild notes](v24/README.md).

## Archived v23 review

The following images, commands and results refer to the v23 export at `f45e917`.

The first row reconstructs the owner's high front view, the second
reflects the camera across the car. The published v22 is on the left
and v23 on the right.

![Windscreen, pillars, mirror pads, wipers and dashboard](screen.jpg)

![Custom Saga, exterior views, opening panels and cabin](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v22 on the left and v23 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [turnaround](turnaround.jpg) samples 24 azimuths in 15° steps, starting
at the front. The [closer views](zoom.jpg) use the same angles at 71.5% of the
camera distance. The [review comparison](review.jpg) pairs each trial export beside the final
export in manifest order, two pairs per row. Each pair starts with a trial. Each block shows
owner23, roofSide, mirrorLip, windLow, rubber23, cluster23, wiper23 and pilot.
Historical comparisons show [v21 to v22](pillars.jpg), [v20 to v21](trim.jpg)
and [v19 to v20](finishes.jpg).
The final GLB has SHA-256 `cfb6039db2a370a1b091630032690cc9daf7448413467896273f8e41b099c10e`.

## Reference and scope

- The baseline is the published v22 GLB from `b1ca6c9`. The private
  owner screenshot from 14 December 2026 at 23:21:19 Singapore time
  is identified by its hash. Camera settings were unavailable. The
  owner23 framing was estimated from the mirror mounts, aerial, wiper
  pivots and other visible landmarks. See offsetViews in the manifest.
  Each export uses the same 337 Gallery views, including 18 new views.
  The halfOpen list uses 0.4 seconds. The open list uses 0.8 seconds.
  The doorsOnly list overrides other poses and opens both doors on the named side.
- Scope covers A post trim, front glass and dashboard corners, mirror
  mounts, instrument hood and parked wipers. The finishes, profiles and
  hardware are visual interpretations. Historical styling references follow.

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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v23.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v23.glb
cmp /tmp/saga-v23.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 200,624 triangles including instances and
  occupies 7,730,004 bytes. Khronos glTF Validator reported zero errors and warnings.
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
- The oblique channel check casts 7,876 rays (179 rows of 22 per side).
  Hits must be on the window frame, mirror mount or fixed surround. On v21
  1,612 rays reached other objects including upholstery and door panels.
  The check follows a band in the reconstructed view and its reflection.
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

## Windscreen and dashboard review

The first trial rounded the instrument hood, reduced the front mirror
pads and narrowed the wipers. The smaller seal exposed body colour at
the corners. The second extended the concealed flap. The third rounded
the glass and seal together, separated the inner trim finish and
recessed the dark strip below the mirror. Independent review found the
wing visible between the dashboard and the A post from inside, and a
dark fork along the post from outside. The fourth lifted the ends of
the dash trim. It closed the cabin gaps but moved the fork down the
screen. The final profile covers the steel return all the way up to
the header.

- The checker tests both seating positions with 99 sight lines each.
  These detect the exposed scuttle on trial three.
- In the reconstructed front view, 112 rows of 94 samples per side
  trace the glass and the nearest surface behind it from the same eye.
  The fourth trial showed the underlying shell on 662 rays. The final
  check found none among 6,181 qualifying hits. Starting both rays at
  the eye avoids skipping the layer immediately under the glass.
- The instrument hood overlaps the dash and gauge cluster. Three height
  checks verify its rise. Both mirror pads meet their moving frames.
  The checker tests pivot, arm, coupler, bridge, yoke and blade contact
  and the parked blade profile. The GLB stores the parked wipers. The gallery animates them at runtime.

## Visual acceptance

Independent reviewer exterior_review compared the 337 final views with
the owner screenshot, v22 and the four trial exports. All six areas passed.

- owner23, rake, seal23 and roofSide show no fork or lifted frame.
  The dark gap at the roof turn still varies slightly in fore and rake
  at extreme angles.
- The exterior bead in rubber23 and its opposite is thinner and continuous.
- windLow and glassSky show closed corners. Both pilot views cover the
  wing below the A posts.
- In mirrorLip and aBase the pad ends under the pivot on both doors.
- cluster23 and pilot show the sloped instrument hood and readable dials.
- wiper23, blade and the overhead views show the slimmer linkage.
  Rotation, open panel and lighting views show no obvious regressions.

Technical and independent visual checks passed. Owner review of v23 is
unrecorded. The checks cover the sampled poses and lighting only.
The Blender exporter retains its existing shared texture sampler warning.
The exported file passed the separate Khronos validator.

## Gallery wiper check

The v23 captures above predate the gallery wiper switch. The model file is unchanged.
These front views show the parked position, rising stroke, maximum travel and return
to park in reading order. The first and last WebKit captures matched byte for byte.

![Saga wiper cycle viewed from the front](wipers.jpg)

Run `npm test -- tests/wipers.test.ts` to check the exported mesh names, blade
clearance against the pane, separation and return to rest. For a manual check,
turn on **Wipers**, enter **Test drive**, switch to the cabin and press V or tap
**Wipers** mid-stroke. Both blades should finish the cycle and stay parked.
Return to the showroom and verify that the switch is off.

## Rain and washer checks

![Front view of rain, a partial sweep, the washer jets and the return stroke](weather.jpg)

The top row shows rain with the blades parked and during a sweep. Water should
remain beyond the blade paths. The bottom row shows the washer spray and
return stroke in dry weather. The droplet positions vary on each run.

In the showroom, start **Rain** and switch on **Wipers**. Change **Slow**
to **Fast** mid-sweep. Watch for continuity, then enter the cabin on the
circuit. Turn off the wipers and rain. Use **Wash** from rest and check
that the blades park after two full cycles. Repeat with continuous wiping
enabled and check that wiping continues. Return to the showroom and verify
that both control rows reflect the same settings.
