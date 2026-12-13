# 1985 Proton Saga · MDL-0815 · v6

![Custom Saga, circuit, lighting and cockpit](overview.jpg)

The [matched comparison](comparison.jpg) shows the published v5 on the left and v6 on the right.
[Close-ups](details.jpg) and [overhead views](overhead.jpg) cover the actual export.
[Desktop](viewer.jpg) and [touch](touch.jpg) show the Gallery running the same model.
The [capture manifest](captures.json) records camera settings, source, GLB and image hashes.

## Reference and scope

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

- The exported GLB contains 106,138 triangles in 5,228,400 bytes. Khronos glTF Validator
  reported zero errors and warnings. An independent Blender rebuild matched byte for byte.
- Both axles retain the original centres. Wheelbase is 2.380 m, tracks are 1.390 m front
  and 1.340 m rear and the rolling radius is 0.289 m. The axle midpoint retains the donor
  offset of -0.165 m on Blender Y. These are model measurements.
- Front doors turn 62 degrees, rear doors 54, bonnet 48 and boot 56. The Blender sweep
  tested each hinge against the fixed body at 25 frames over 0.8 seconds and all 9,375
  two-panel combinations. It also checked tyre clearance at 72 poses, including front
  steering from -25 to +25 degrees at five-degree intervals. No triangle intersections
  occurred at those samples. This is a discrete check, not a continuous collision proof.
- The viewer uses the four named sport wheel nodes and the separate left and right lens
  materials. With the wheels present, a single renderer serves inspection and test drive.
  The gallery uses a low-speed bicycle steering model with a speed-dependent limit,
  Ackermann front wheel angles and simplified track boundaries. The UI, simulated
  lighting, road and driving controls are external to the downloadable GLB.

## Visual acceptance

| Feature | Evidence and outcome |
| --- | --- |
| Rear door skins and jambs | PASS. The new loft removes the duplicate seam. Both front handle views show a closed backing. Some transitions at the pillars remain angular. |
| Glazing and mirrors | PASS. One flat perimeter replaces the overlapping tubes. Side, front and rear glass, both mirrors and the interior show no detached loops. |
| Rear quarter windows | PASS after rework. An earlier candidate left shelf fragments at both C pillars. The final rear handle views and open doors show the revised cut and jamb. |
| Front emblem and lettering | PASS. The shield detail, front and tail views show the crescent, star, PROTON wordmark and SAGA 1985 lettering. |
| Sports wheels | PASS. The arch and side views show six spokes and distinct directional blocks on wide tyres. |
| Drive and lighting | PASS. Verified front and rear indicator circuits, blink cycle, hazards, brake and reversing states, fog and headlight controls, door projections, wheel movement, camera changes, reset, exit, re-entry and return to a static model. |

Independent visual reviewer `visual_check` reviewed the final geometry and the interactive
layouts against v5 and the prior rejected candidate. The final outdoor reflection adjustment
was checked separately. The six original opening controls remain available in inspection.
Browser checks covered Chrome and WebKit, including simulated touch at 320, 390, 430, 768
and 844 px and desktop at 1440 px. Physical phone performance remains untested. No claim
of full draft master-body compliance or owner sign-off on the final appearance is made.
