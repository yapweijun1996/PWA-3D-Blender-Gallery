# 1985 Proton Saga · MDL-0815 · v5

![Exterior, open panels, cabin and luggage compartment](overview.jpg)

[Comparison](comparison.jpg) shows the local static v4 on the left and v5 on the right.
The first row uses the same front camera. The second row shows the previous fixed doors
beside the open ones. See [close-ups](details.jpg), [overhead](overhead.jpg),
[desktop](viewer.jpg) and [touch layouts](touch.jpg). The [capture manifest](captures.json)
binds camera settings and raw capture hashes to the exported asset, scripts and sheets.

## Reference and scope

- [Proton gallery](https://www.proton.com/happenings/2021/november/proton-unveils-new-brand-gallery)
  and [front detail](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg)
  informed the red paint, twin grille openings, badge, rectangular lamps, bumper and steel wheel colours.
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
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/coachwork.py -- /tmp/saga-v5.glb
blender -b -t 1 --factory-startup --python-exit-code 1 -P vehicles/proton-saga-1985/build/check_opening.py -- /tmp/saga-v5.glb
cmp /tmp/saga-v5.glb public/models/proton-saga-1985-coachwork.glb
npm test
npm run build
```

## Findings

- The GLB has 112,952 triangles and 5,818,880 bytes. The largest texture edge is 1024 px.
  Khronos glTF Validator reported zero errors and zero warnings. All meshes have materials.
  No imported triangle had an area below 1e-12 square metres.
- Measured length is 4.304 m. Body width is 1.659 m excluding mirrors, 1.781 m including them.
  The roof is approximately 1.36 m and the aerial reaches 1.543 m. Wheelbase is 2.380 m.
  Tracks are 1.390 m front and 1.340 m rear. Tyre contact is within 0.5 mm of ground.
  The inherited axle midpoint is at Blender Y -0.165 m relative to the draft blueprint origin.
- Front doors turn 62 degrees, rear doors 54, bonnet 48 and boot 56. The Blender sweep
  tested each hinge against the fixed body at 25 frames over 0.8 seconds and all 9,375
  two-panel combinations at those frames. No triangle intersections were detected.
  The test samples motion and does not check every instant or intersections within one assembly.
- Independent review caught exposed luggage liners and detached quarter-light bars.
  The revised liners sit inside the tail and the bars now follow both rear hinges.
  The final 26 captures passed visual review. Rear door seams still show small kinks up close.
  This version reuses the v3 donor surface and does not claim full draft master-body compliance.
- Chrome and WebKit rendered closed, open and cabin states. Closing all restored the initial
  frame in each browser. Tested 320, 390, 430, 768, 1024 and 1440 px widths.
  Chrome also exercised each panel separately and checked that MDL-0001 has no panel controls.
  Touch checks used browser emulation. Control labels follow the selected language.
  Model descriptions remain in English.
