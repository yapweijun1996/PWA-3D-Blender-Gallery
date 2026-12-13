# 1985 Proton Saga · MDL-0815 · v8

![Custom Saga, exterior views, opening panels and cabin](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v7 on the left and v8 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

The [review comparison](review.jpg) shows two rejected iterations on the left and
the corrected export on the right. Rows 1 and 2 show the folded lens corner and the
boot face. Rows 3 and 4 show paint spilling onto the wheel liner and remnants of
the scanned side strip. The accepted GLB has SHA-256
`4a869232cbdc09ec59533acaea26138162dc546b9f4fdf5ba9045ed37d948948`.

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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v8.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v8.glb
cmp /tmp/saga-v8.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Geometry and interaction checks

- Technical review passed. The exported GLB has 112,803 triangles including instances and
  occupies 5,513,144 bytes. Khronos glTF Validator reported zero errors and warnings.
  A fresh Blender 5.1.2 rebuild matched byte for byte. All 107 project tests and the production build passed.
- Wheelbase is 2.380 m, tracks are 1.390 m front and 1.340 m rear and rolling radius
  is 0.289 m. These are model measurements. The wheel geometry and drive code are unchanged.
- The six closed seals share their inner boundaries with the panes. The check welds hard
  edges by position, checks side-window contact with each door and tests both divider bars.
  The shoulder test returned 21,222 surface hits across both sides.
- Rays at 2 × 1 mm spacing found no gaps in the repaired regions of the boot and
  bonnet. The checker samples each parked wiper at 21 points relative to the curved
  windscreen and probes the six rear optics at 27 heights each for visibility and
  the material names expected by the viewer.
- The exported front doors open 62 degrees, rear doors 54, bonnet 48 and boot 56.
  Tests covered 49 positions per panel over 0.8 seconds, including half frames at 30 fps,
  against fixed geometry and all 36,015 independent two-panel combinations. Wheel checks
  covered 72 poses including front steering from -25 to +25 degrees. No intersections
  were detected in these samples. The tests do not prove continuous clearance.
- Chromium 160 at 1440 × 900 and WebKit 27.2 at 390 × 844 loaded the matching GLB.
  Checks covered panel opening and closing, light switches, welcome projections, acceleration,
  steering, braking, reverse, reset, camera changes and exit. The mobile viewport used
  simulated touch for buttons and pointer input for held pedals. No physical phone was tested.

- In the local WebKit viewer, each rear indicator alternated between off and lit
  independently. Hazards activated both. The brake switch illuminated both red
  lenses. The driving captures show the white reversing lights and the brake lights.

## Visual acceptance

Independent reviewer `exterior_review` identified the wheel liner and strip defects.
After the paint boundary and surface normals were corrected, the reviewer checked
the final export again, including the opposite front arch and wing. Visual review
passed for the requested refinements. The manifest records 45 final Gallery views.
Owner review of the final appearance has not been recorded.

| Feature | Evidence and verdict |
| --- | --- |
| Wipers and scuttle | PASS. Wipers, blade and motor show two separate arms, pivots, blades and vents. The wipers are static. |
| Tail lights | PASS. Wrap, corner and quarter show tapered amber returns, fluting and a continuous border. The rear reference is a 1989 car. |
| Boot | PASS. RearPanel, back and cargo show the slanted badges and central lock following the lid. Slight uneven reflections remain along its upper edge. |
| Side trim | PASS. Left, right and trim show the wing strips aligned with the door strips. |
| Front arches | PASS after rework. Arch, archOpposite, moulding and stripOpposite show dark liners and mudflaps on both sides with the old strip marks removed. |
| Shape and glazing | PASS. Default, hero, ref, front, side and window retain the three-box silhouette, rectangular lamps, badge, framed windows and broad C pillars. |
| Custom features | PASS. Both arch views, front and hero retain the six-spoke alloys, patterned wide tyres and additional lamps. |
| Opening poses | PASS. Above, mid, open, doors, motor and cargo show all six panels with no visible new misalignment. |
