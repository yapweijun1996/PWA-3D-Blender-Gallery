# 1985 Proton Saga · MDL-0815 · v9

![Custom Saga, exterior views, opening panels and cabin](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v8 on the left and v9 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [review comparison](review.jpg) shows rejected exports on the left and the
corrected export on the right. The first row shows the old lamp protruding
through the corner. Rows 2–4 cover the projecting wing edge and lens flutes
showing through the black seal. Accepted GLB SHA-256
`0c67b44f863b7301be80cd55b168c6065978e40c91d4afc6e22e1e6ff4945b41`.

## Reference and scope

- The [1985 Kuala Lumpur car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg)
  and the [1987 saloon](https://commons.wikimedia.org/wiki/File:1987_Proton_Saga_1.5_GLX_Saloon_(6819389105).jpg)
  show the window frames, quarter lights, handles, key barrels, rubbing strips and wheel arches.
  For this review the reference capture IDs are `photo2` and `photo3` respectively.
  The red museum front is `web2` and the 1989 rear is `photo4`. Reference cameras are unknown.
  Matched views compare revisions. Real-car comparisons are qualitative.

- The [National Museum Saga](https://www.muziumnegara.gov.my/en/proton-saga-car)
  (capture `museum`) provided a second angle on the dark lamp borders, clear corner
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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v9.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v9.glb
cmp /tmp/saga-v9.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 118,000 triangles including instances and
  occupies 5,588,512 bytes. Khronos glTF Validator reported zero errors and warnings.
  A fresh Blender 5.1.2 rebuild matched byte for byte. All 107 project tests and the production build passed.
- Wheelbase is 2.380 m, tracks are 1.390 m front and 1.340 m rear and rolling radius
  is 0.289 m. These are model measurements. The wheel geometry and drive code are unchanged.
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
- The exported front doors open 62 degrees, rear doors 54, bonnet 48 and boot 56.
  Tests covered 49 positions per panel over 0.8 seconds, including half frames at 30 fps,
  against fixed geometry and all 36,015 independent two-panel combinations. Wheel checks
  covered 72 poses including front steering from -25 to +25 degrees. No intersections
  were detected in these samples. The tests do not prove continuous clearance.
- Chromium 160 at 1440 × 900 and WebKit 27.2 at 390 × 844 loaded the matching GLB.
  Checks covered panel opening and closing, light switches, welcome projections, acceleration,
  steering, braking, reverse, reset, camera changes and exit. The mobile viewport used
  simulated touch for buttons and pointer input for held pedals. No physical phone was tested.
- The gallery shots use the exported GLB in the viewer with a cloned camera and
  fixed panel poses. The two interactive browser runs use the normal viewer controls.

## Visual acceptance

The first wider lid and the initial lamp cap interfered with the rear wing and
bonnet. The lid was narrowed and the return behind the boot moved inboard.
Independent reviewer `exterior_review` flagged pointed red edges and ribbing
crossing the upper seal. The final wing uses the body surface with blended normals.
Lens fluting now fades into a plain narrow border. The reviewer checked the
corrected GLB again against the reference views. The manifest records 53 final
Gallery views. Owner review of the final appearance has not been recorded.

| Feature | Evidence and verdict |
| --- | --- |
| Front corner lights | PASS after rework. Light, lampEdge and bright show a continuous dark border without projecting paint or ribs through the seal. |
| Headlamps and grille | PASS. Eye, nose and ref show rectangular lamps with the upper gaps closed. |
| Bumper | PASS. Front and grille show the black strip seated under the lamps. |
| Boot and badges | PASS. BootLid, bootEdge and corner show a smooth roll into the rear face with seated lettering and lock. The lid follows the model opening and the rear reference is a 1989 car. |
| Window trim | PASS. Post and window show an even belt across the foot of the centre pillar. |
| Opening poses | PASS. Mid, open, above, motor, doors and cargo show the six panels with no visible new misalignment. |
| Shape and custom details | PASS. Default, hero, both sides and both arch views retain the three-box shape, six-spoke alloys, wide tyres and extra lamps. The wipers remain static. |
