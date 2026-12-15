# 1985 Proton Saga · MDL-0815 · v31

[Gallery](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Capture manifest](manifest.json) · [Blender rebuild](../v25/README.md#verification)

The paired Gallery views show [v30](../v30/README.md) on the left and v31 on the right, except for the labelled repair close-ups. The [red display car](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg), [street view](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg) and [profile](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) guide the bonnet lines and panel relationships. The [1990–92 cabin](https://commons.wikimedia.org/wiki/File%3A1990%E2%80%931992_Proton_Saga_1.5L_saloon_in_Cyberjaya%2C_Malaysia_%2808%2C_Interior%29.jpg) provides period guidance for the dashboard and visible front seat. Exact 1985 trim, cushion sections, head restraints, rear bench and camera calibration remain uncertain. The owner's custom wheels, wide tyres and auxiliary lights remain fitted.

![Initial Gallery camera](default.jpg)

## Panel fit

The bonnet now clears the wings by 4.2 mm per side and the scuttle by 3.6 mm in the model. The recessed channels stay on the shell while the two tapered ridges travel with the lid. The C-pillar highlight rolls into the rear shoulder over a wider area.

![Bonnet from above, along both wings and open](body.jpg)

The first candidate passed the 521 top-down gap checks. Independent inspection still found a kink at both rear corners in `wingTip` and `wingTipOpp`. The cut had inherited a dent on both sides. The final pass fits the two edges to the same local slope before separating them. Four new profiles sample the exported surfaces every millimetre over 26 mm at each corner. The largest adjacent height change fell from 1.78 mm to 0.12 mm against a 0.20 mm limit.

![First pass and corrected rear corners](corners.jpg)

[Quarter panels and open doors](finish.jpg) · [Full rotation](spin.jpg) · [Low views](macro.jpg) · [High views](roof.jpg)

## Cabin

The cloth inserts and bolsters share continuous surfaces, with the fabric pulled into the transverse grooves. The front seats have separate runners, rounded head restraints and red release buttons. The rear bench repeats the two cloth inserts.

![Seat contours and cabin](seats.jpg)

The two auxiliary scales follow the short pointers through their 1.92-radian sweep. The contrasting odometer drum reads tenths of a kilometre. At the deliberately low `pilotDial` angle the steering hub hides some digits. They are visible from the driving view in the test sequence. Small labels remain hard to read on a phone at full-cabin scale.

![Day and illuminated cluster, dashboard and controls](instruments.jpg)

![Odometer and three mirrors before and after 113.4 metres](trip.jpg)

## Acceptance

Independent reviewer `saga_v31_visual_review` checked the first candidate and reviewed the corrected export again against the photographs and v30.

| Visual check | Result | Evidence |
| --- | --- | --- |
| Bonnet and wing seams | PASS after repair | The two kinks are gone in `wingTip` and `wingTipOpp`. The ridges taper in `hoodTop`, `hoodLine` and `hoodMatch`. The front edge and opening remain complete in `hoodOpen`. |
| Surrounding bodywork | PASS | `default`, `hero`, `frontLow`, `side`, `cPostR` and `open` retain the lights, grille, arches, doors and wheels. A slight ripple in the C-pillar reflection remains in grazing light. |
| Seats and trim | PASS | `driveSeat`, `passSeat`, `seatDetail`, `squab`, `rearSew`, `rearBench`, `cardFront` and `inside` show aligned ribbing, shaped sides, buckles, rests and the right-hand dashboard. |
| Instruments and driving visibility | PASS | `cluster`, `night`, `desktopCruise` and `trip` show the illuminated dials, a speed reading consistent with 40 km/h, changing counter, warmer coolant and road movement in all three mirrors. |

## Technical checks

Two Blender 5.1.2 exports produced identical files of 10,568,632 bytes with 287,484 triangles counting instances. SHA-256 is `5bc857c55bb56447b80051f810e49c736b647576d40c783b06eaa9f18e9265ee`. Khronos glTF Validator reported zero errors and zero warnings. The Blender checks covered six closed seat surfaces with two materials each, the new gap and profile checks, 49 poses, 36,015 panel pairs and 72 wheel poses. Sampling leaves angles between probes untested.

WebKit 27.2 captured 446 controlled views plus the default Gallery camera for each build. The raw capture helper used a v31 label for both sets. The baseline hash and default screenshot identify v30. The manifest records matched camera settings, selected frame hashes, source hashes and comparison files. Reference photographs are linked only.

[Chromium desktop and touch-emulated WebKit](controls.jpg) exercised panels, lights, rain, wash, wipers, audio, acceleration, steering, braking, reverse and exit. The [gear sequence](shiftRun.jpg) covered all five ratios, reverse and automatic selection. Over 113.4 m, the counter advanced from 01985.0 to 01985.1 km. No physical phone was tested.

The production build completed with a bundle-size advisory for the 706.09 kB viewer. All 127 tests passed with one worker, including odometer increment, carry and relighting. The owner authorized publication after verification. No new owner likeness rating was collected.
