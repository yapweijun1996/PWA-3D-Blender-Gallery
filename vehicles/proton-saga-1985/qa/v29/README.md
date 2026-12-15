# 1985 Proton Saga · MDL-0815 · v29

[Open the Gallery](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Capture manifest](manifest.json) · [Rebuild commands](../v25/README.md#verification)

## H-pattern shifter

Start a test drive. Tap the speed display or press **T** for a close-up. The selector row temporarily takes the place of the lamp and weather switches. Choose **1–5** to hold a gear. Tap the display again to see the road. The number keys also work from any driving camera. **Auto** or **0** resumes automatic shifts. **R** or the reverse pedal returns to automatic control and reverses after slowing. Reset and exit centre the lever.

![Neutral, five forward ratios, reverse and return to automatic](shiftRun.jpg)

[Phone](enshift390.jpg) · [Small landscape](enshift568.jpg) · [Night](nightSelector.jpg) · [Dashboard comparison](interior.jpg) · [Gauges](gauges.jpg)

The knob, gate markings and stick share a socket. Five rubber pleats move progressively with the shaft. When changing lanes, the lever retracts to the neutral crossbar, moves across and engages. A change of mind during the sweep respects the same constraint. The simulation selects the new engine ratio immediately. Clutch engagement is automatic, acceleration and engine speed are approximate and a manual downshift above 6,500 rpm is declined. The printed layout uses the model's existing 1/2, 3/4 and 5/R pattern.

## Exterior and window comparisons

The left column shows v28 at 81d1b5a2 and the right shows v29. The matched views use the same camera, lights and panel poses. The [first-generation side reference](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) guided the flatter crown and the narrow side seals. The [1985 front](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg), [red front](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg) and [later rear](https://commons.wikimedia.org/wiki/File:1989_Proton_Saga_(Magma)_1.3S_4-door_saloon_(19203962874).jpg) inform the three-quarter checks. The [1990–92 interior](https://commons.wikimedia.org/wiki/File%3A1990%E2%80%931992_Proton_Saga_1.5L_saloon_in_Cyberjaya%2C_Malaysia_%2808%2C_Interior%29.jpg) supports only a period comparison. Camera calibration and launch-year trim are unconfirmed. Six-spoke rims, wide tyres and auxiliary lamps remain custom.

![Matched wheel arches, side panels and full body](exterior.jpg)

[24 whole-car views](spin.jpg) · [36 lower close-ups](macro.jpg) · [36 high views](roof.jpg) · [Lamp comparisons](lights.jpg)

![Window corners, door gaps and rubber seals](glazing.jpg)

The model's nominal central door gap went from 7 to 5.5 mm. The scraper ends now sit 7 mm apart instead of 11 mm. The seal profile uses one low crown. The inward seat offset went from 13 to 10 mm at the doors and from 15 to 11.5 mm at the rear glass. The windshield keeps its 9 mm seat for the wipers. These values describe model geometry and are not manufacturer specifications.

## Technical verification

- The first export lost contact between the left rear scraper and the inner cap. Extending the cap restored contact. The next collision check found the closed front door touching the fixed post and its scraper touching the jamb backing. Insetting the post by 2 mm and repositioning the backing cleared both contacts. The original clearance assertions remain in place.
- Two Blender 5.1.2 exports produced the same 9,156,228 bytes and 241,456 triangles counting instances. SHA-256 is `c8c58c21f8fe73b13621e5e5af384db695a74ba4cbd9037ad5d0752cae4b7569`. Khronos glTF Validator reported zero errors and zero warnings.
- Blender checked glass registration, closed seal edges, channel continuity, wiper contact and the gear insert and its parent. It sampled 49 poses for six hinged panels, 36,015 panel combinations, 72 wheel poses, 21,222 quarter panel probes, 4,192 arch lip probes and 870 trim probes. These are discrete checks.
- Hash verification covered 432 controlled Gallery views and one default WebKit screenshot per version. The manifest retains the selected camera settings, sources and capture hashes. Photos are linked only.
- Chromium desktop and touch-emulated WebKit exercised lights, audio, rain, washer, wiper speed, steering, acceleration, braking, reverse and exit. A separate [trip](trip.jpg) covered 113.06 m. See [driving checks](controls.jpg).
- The 568 px landscape review exposed a button covering the gear markings. Two rows now clear the knob. Touch simulation checked the road and selector in English, Malay and Simplified Chinese at ten sizes. The indicator font rule previously enlarged buttons 2–5. It now excludes the selector. All 60 combinations passed the button bounds, uniform digit size, 44 px minimum target and overlap checks. No physical phone was used.
- The WebKit run switched from second to fifth across the neutral bar. Across 75 animation-frame samples, p95 was 18 ms and p99 was 32 ms. This short sample cannot predict sustained phone performance. A separate acceleration check held first gear, selected third and refused an over-revving downshift.
- All 125 tests passed. The production build completed with a size advisory for the 704.52 kB lazy viewer bundle.

## Visual follow-up

The oblique rear view (`cPostR`) revealed a small dent in the highlight below the glass. Matching the surface normals across the apron and shell removed the sharp change in reflection. Both rear corners were checked again. In the narrow [320 px road view](enroad320.jpg), Wipers now fits on one line. In the [568 px landscape view](enroad568.jpg), the rain control clears the roof.

Independent visual review passed the exterior, gear animation, windows and full rotation on the final export. The reviewer cross-checked hashes for 433 views, eight selector states and 20 English touch captures. Desktop scored 93/100 and mobile and tablet scored 92/100. Both received 8/10 for visual impact and 8/10 for originality. These are design judgments, not historical accuracy scores. The H pattern is small and the 568 px landscape lamp labels have little space at the edges. Neither was clipped in the captures.
