# 1985 Proton Saga · MDL-0815 · v27

[Gallery](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Evidence manifest](manifest.json) · [Rebuild instructions](../v25/README.md#verification)

## Body

The [side profile](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) guided the flatter wheel openings and shorter rear bumper return. The [1985 front](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg) and [red car](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg) guided the front detail checks. The [1989 rear](https://commons.wikimedia.org/wiki/File:1989_Proton_Saga_(Magma)_1.3S_4-door_saloon_(19203962874).jpg) is a later variant used for lettering scale. The badge height parameter fell from 46 to 40 mm and the tilt was reduced. The arches are still slightly rounder than the reference. The [existing cabin](../v26/README.md) is a period approximation. The six-spoke wheels, wide tyres and auxiliary lamps remain custom.

The left column shows v26 at 21443b1. The right shows v27. The centre radii of the openings now measure 314 mm in front and 304 mm at the rear on both sides. The rear impact strip ends 84 mm farther aft.

![Matched body views](exterior.jpg)

[24 whole-car views](spin.jpg) · [36 close views](macro.jpg) · [36 high views](roof.jpg) · [Lamp comparisons](lights.jpg) · [Static dashboard comparisons](interior.jpg)

## Rear views and instruments

The centre and wing mirrors use separate rear-facing cameras mapped to the glass. They follow the car and side hinges. Their fields of view are fixed. Dragging the driver view reveals the mirrors beyond the edges of a narrow screen. Small dial markings are easier to see in landscape.

The paired WebKit images show the start and end of a 113 m reverse and forward run. The counter advances from 01985.0 to 01985.1 km, the fuel level drops from 82% to about 79%, and the coolant pointer rises from cold to near centre. Reset restores the initial readings. Distance accumulates both ways. Fuel and warm-up use accelerated scales during travel. These gauges illustrate a session and fuel depletion does not disable driving.

![Trip instruments and three rear-facing views](trip.jpg)

## Night and sound

The moon button or L selects night and switches on the headlights. The speaker or M opts into Web Audio. The oscillator follows simulated engine speed and load. A separate short tone marks gear engagement. Chromium and WebKit checks measured a nonzero waveform and detected engagement of first and second gears. Muting closed the audio context. The checks cover signal generation and control behaviour. No original engine recordings were used.

![Desktop and phone driving checks](controls.jpg)

## Verification

- Two single-thread Blender 5.1.2 exports matched byte for byte. The 8,437,600 byte GLB has 221,902 triangles counting instances. Its SHA-256 is `4bf1ace97f75001ee20829844095ee8a3c6b7609ad23d27b158160018e5e7202`. Khronos glTF Validator reported zero errors and zero warnings.
- Blender checked 49 opening poses, 36,015 panel pairs, 72 wheel poses, 21,222 quarter panel probes, 4,192 wheel lip probes and 870 trim probes. The comparisons used 421 matched views plus one default Gallery screenshot per version. Hash checks covered all these captures. The manifest lists the selected views, sources and reference photograph hashes.
- All 122 tests passed. The production build passed with a size warning for the lazy 704 kB viewer bundle. A regression in the idle render loop was corrected by advancing coolant only during travel. The distance test checks actual displacement up to the barrier and stops input before checking that the reading holds.
- Chromium at 1440×900 and touch-emulated WebKit at 844×390 exercised controls, steering, braking, reverse, rain, wash, audio and night. WebKit checked visible control bounds, overlap and minimum 44 px targets across 17 sizes, three languages and three cameras. No physical handset was tested.
- The first mobile review found that the weather row covered the mirror at 667×375 and 960×540. On short displays the controls now use a compact row or wrap to the right. The camera pitch follows viewport height. The smallest landscape layouts use narrower pedal buttons. Star positions now use a deterministic hash to remove regular rows.

![Landscape mirror clearance](landscape.jpg)

Independent visual review passed the exterior, mirror, gauge and night-drive checks. After the landscape corrections the reviewer scored the desktop view 92/100 and mobile 89/100. At widths of 568 and 640 px the weather controls still overlap part of the decorative track sign. The mirror and main gauges remain visible.
