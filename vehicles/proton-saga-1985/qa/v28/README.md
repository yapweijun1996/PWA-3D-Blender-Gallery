# 1985 Proton Saga · MDL-0815 · v28

[View the model](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Capture manifest](manifest.json) · [Rebuild commands](../v25/README.md#verification)

The paired exterior, interior, gauge and lamp pictures use v27 at ffc7f6b on the left and v28 on the right. The camera, lighting and pose are matched. The reference photographs have unknown camera settings, so the comparison with them is qualitative.

## Exterior

The [first-generation side view](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) guides the shape of the wheel openings, the stamped fold below the rubbing strip and the 1.5 S plaque. The [1985 car](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg) and the [red front view](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg) guide checks of the grille, bumper and front lamp surrounds. The [later rear variant](https://commons.wikimedia.org/wiki/File:1989_Proton_Saga_(Magma)_1.3S_4-door_saloon_(19203962874).jpg) provides context for the rear three-quarter view.

![Door pressing and front and rear wheel openings](exterior.jpg)

[Whole-car orbit](spin.jpg) · [Lower body and doors](macro.jpg) · [Upper body and glazing](roof.jpg) · [Lamps](lights.jpg)

## Instruments and cabin

The [1990–92 right-hand-drive cabin](https://commons.wikimedia.org/wiki/File%3A1990%E2%80%931992_Proton_Saga_1.5L_saloon_in_Cyberjaya%2C_Malaysia_%2808%2C_Interior%29.jpg) guides the layered dashboard pad, vent controls, glovebox pull, instrument surround and the tray ahead of the shifter. The clock, audio panel, fine graduations and five-speed shift pattern are interpretations. The shifter is a static detail. The trial car retains its sport wheels, wide tyres and auxiliary lamps. Exact launch-year trim is unconfirmed.

![Dashboard, glovebox, heater controls, radio and shifter](interior.jpg)

![Instruments by day and night](gauges.jpg)

## Checks and repair history

The first body export was checked with the original panel and tyre tests. The first cabin pass exposed 16 degenerate triangles in the glovebox recess. Its bevel consumed the full depth of the part. A narrower bevel preserves the flat wall. The original floor mesh also protruded through the console in v27. The revised tunnel sits underneath the console. The new ray test found the old floor at the first sample on v27. It now checks six console points, the gear insert and the door pressing on all four leaves.

The next cabin pass exposed two more issues. The temperature slider shared space with a rotary tick in both the climate and audio views. The shorter slider, higher FAN lettering and separated radio frequencies put the markings in their own spaces. Blender also found a collision between the wide carpet and the left rear tyre. The carpet now ends under the rear bench, 96 mm farther forward. The wheel track, tyres, ride height and collision test are unchanged.

![Live mirrors and instrument response](trip.jpg)

![Desktop Chromium and WebKit touch simulation](controls.jpg)

## Verification

Two Blender 5.1.2 exports were byte-identical. The GLB is 8,902,128 bytes with 234,370 triangles counting instances. Its SHA-256 is `c9ccbcf49af960499a6d67714c2f589130c7cbbb03ab800986eaa24ca73bfc5c`. Khronos glTF Validator reported zero errors and zero warnings.

- The centre of each wheel opening measures 305 mm from the front axle and 298 mm from the rear axle, down from 314 mm and 304 mm respectively. Blender checked 4,192 lip samples, 870 trim samples, 21,222 quarter panel probes, 24 door samples, six console points and the gear insert.
- The geometry checks cover 49 poses for each of six hinged panels, 36,015 panel combinations and 72 wheel poses including steering up to 25 degrees. These are discrete samples.
- The evidence check covered 432 controlled WebKit views and one default Gallery screenshot per version. The manifest retains the selected camera settings and hashes, original photo URLs and reference capture hashes.
- Desktop Chromium and touch-emulated WebKit exercised the panels, lamps, audio, steering, braking, reverse, night, rain, washer and wipers. The driving checks used keyboard input on both platforms. No physical handset was tested.
- The separate 113.46 m drive advanced the trip reading from 01985.0 to 01985.1 km. The three rear views tracked movement, fuel dropped from 82% to about 79% and the coolant needle rose.
- All 122 tests passed. The production build completed with a size warning for the lazy 704 kB viewer bundle. An earlier run during concurrent exports exceeded the five-second wiper test timeout. The test and timeout are unchanged.

## Review status

Independent visual review by `exterior_audit` passed the following items against the final export. The version labels in the paired pictures identify the baseline and candidate. The photos linked above establish the reference views.

| Item | Result | Observations |
| --- | --- | --- |
| Wheel openings and stance | PASS | `spin6`, `archSide` and `archBack` show a flatter crown and tighter tyre gap on both axles. The outer shoulders still look slightly rounder than the side photograph. |
| Moving doors and wing badges | PASS | `sidePress`, `rearCut`, `doors` and `open` show the fold lining up when shut and moving with the doors. Both `insignia` views show framed 1.5 S plaques. |
| Roof, glazing and lighting | PASS | The high orbit, `hero` and lamp views retain the front surrounds, quarter windows, door trim and illuminated lenses. |
| Right-hand-drive dashboard | PASS | `heritage`, `passenger` and `hub` show the split pad, glovebox pull, vents, ignition and instrument surround. |
| Heater and radio | PASS | `climate` and `audio` show space between the slider and dial ticks, clearance above the fan scale and a tuning index between 92 and 96. All six presets are legible in the close-up. |
| Console and footwells | PASS | `shift` and `inside` show a clear gate, stepped boot, tray, mats and pedals. The old floor no longer pierces the console. |
| Gauges and driving | PASS | `driverPod`, `meterDetail`, `night` and the trip views show finer divisions, the red band and responsive instruments. Small markings remain fine on a phone. |

Technical checks passed for the hash above. The owner authorized publication after checks. No separate owner visual sign-off is recorded for this version.
