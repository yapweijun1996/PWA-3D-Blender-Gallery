# 1985 Proton Saga · MDL-0815 · v7

![Custom Saga, circuit, lighting and cockpit](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v6 on the left and v7 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [review comparison](review.jpg) isolates both C-pillar corners and an open rear door.
The left column is a rejected intermediate export. All final images use the GLB with
SHA-256 `983774e1d4dc2e62596adc137a40b541ba66dd9055ff55d418f608ce97456828`.

## Reference and scope

- The [1985 Kuala Lumpur car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg)
  and the [1987 saloon](https://commons.wikimedia.org/wiki/File:1987_Proton_Saga_1.5_GLX_Saloon_(6819389105).jpg)
  show the window frames, quarter lights, handles, key barrels, rubbing strips and wheel arches.
  For this review the reference capture IDs are `photo2` and `photo3` respectively.
  The red museum front is `web2` and the 1989 rear is `photo4`. Reference cameras are unknown.
  Matched views compare revisions. Real-car comparisons are qualitative.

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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v6.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v6.glb
cmp /tmp/saga-v6.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 108,760 triangles including instances and
  occupies 5,298,960 bytes. Khronos glTF Validator reported zero errors and warnings.
  A fresh Blender 5.1.2 rebuild matched byte for byte. All 107 project tests and the production build passed.
- Wheelbase is 2.380 m, tracks are 1.390 m front and 1.340 m rear and rolling radius
  is 0.289 m. These are model measurements. The wheel geometry and drive code are unchanged.
- The six closed seals share their inner boundaries with the panes. The check welds hard
  edges by position, checks side-window contact with each door and tests both divider bars.
  The v6 flat windshield strip fails the closed perimeter check. A 0.5 mm sampling grid
  over the repaired shoulders returned 21,222 surface hits across both sides.
- The first revision interfered with mirror mounts, B pillars and a rear cut. The revised
  wheel arch also required reshaping the inner hem. After the visual review found a red
  wedge at each C pillar, a separate sill insert collided with the seal. The final single
  trim profile seats against the shoulder. Folded scan faces were removed from the shoulder.
- The exported front doors open 62 degrees, rear doors 54, bonnet 48 and boot 56.
  Tests covered 49 positions per panel over 0.8 seconds, including half frames at 30 fps,
  against fixed geometry and all 36,015 independent two-panel combinations. Wheel checks
  covered 72 poses including front steering from -25 to +25 degrees. No intersections
  were detected in these samples. The tests do not prove continuous clearance.
- Chromium 160 at 1440 × 900 and WebKit 27.2 at 390 × 844 loaded the matching GLB.
  Checks covered panel opening and closing, light switches, welcome projections, acceleration,
  steering, braking, reverse, reset, camera changes and exit. The mobile viewport used
  simulated touch for buttons and pointer input for held pedals. No physical phone was tested.

## Visual acceptance

Independent reviewer `saga_review` compared 35 Gallery captures against the references and
the previous version, then inspected the final set again after rework. Visual review passed
for the requested refinements. Owner review of the final appearance has not been recorded.

| Feature | Evidence and verdict |
| --- | --- |
| Silhouette and nose | PASS. Default, hero, ref, front and badge preserve the square lamps, crescent and star. Grille braces stay within the slots. |
| Side and tail | PASS. Left, right, back and quarter show the filler door, side mouldings and tail layout. Tail lenses are squarer and thicker than the adjacent-year reference. |
| Door fit | PASS. Trim, window and both handle pairs show one shut line, aligned strips, a curved rear opening and front key barrels. |
| Glass, pillars and mirrors | PASS. Wind, rearGlass, post and both mirrors show continuous seals and seated mirror bases. The cowl and lower screen corners still look angular up close. |
| Rear quarter | PASS after rework. Both rear handle views, seal and jamb show the black trim reaching the sill without a wedge of paint. |
| Opening poses | PASS. Mid, doors, open, above and cargo show attached frames and mirrors with no obvious panel interference. |
| Custom features | PASS. Arch, front, rear and inside preserve six-spoke alloys, wide tread, fog lights and right-hand drive. |
