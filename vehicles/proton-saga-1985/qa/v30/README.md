# 1985 Proton Saga · MDL-0815 · v30

[Open the Gallery](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Capture manifest](manifest.json) · [Blender rebuild](../v25/README.md#verification)

Compare [v29](../v29/README.md) on the left with v30 on the right. The initial Gallery camera, controlled views, poses, display scale and direct lights are matched. The new studio reflections are part of the change. The [red display car](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg) guides the engine grille, shield, lenses and red mirror shells. The [1985 street photo](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg) and [first-generation profile](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) guide proportions and glass response. Photo camera settings and exact trim are unknown. Custom wheels, wide tyres and auxiliary lamps remain fitted.

![Initial Gallery view](default.jpg)

## Exterior

The grille and bonnet share the red enamel. Four openings have narrow black returns. The early shield uses the grille rake with a shallower backing. The headlamp normal map changes flute spacing by zone and the corner prisms wrap around the sides. The first grille bevel produced a degenerate triangle. Stopping the slot flare at its upper opening restored clearance without changing the face-area check.

![Front, lamp and emblem comparisons](exterior.jpg)

## Paint, glazing and mirrors

The GLB carries a nonmetallic red base, a separate clear coat, cooler neutral glazing and slightly shallower mirror housings. The Gallery uses a local reflection map for the ceiling diffusers, side windows and reflected light from the floor. The windscreen gets a lower reflection intensity than the side and rear glass. An intermediate review found that the silver shield washed out at the front camera. Sharing the studio map with the bright trim restored the facet shading.

![Paint and glass at matched angles](finish.jpg)

[Mirror housings and open panels](mirrors.jpg) · [Full rotation](spin.jpg) · [Lower close-ups](macro.jpg) · [Upper close-ups](roof.jpg)

The map is removed during a drive. The three live cabin mirrors render the rear scene at 320 × 180 on each side and 576 × 148 in the centre. The showroom map represents an environment and does not trace nearby objects. Other GLB viewers supply their own lighting.

![Instruments and live mirror views before and after 116.1 m](trip.jpg)

## Acceptance

Independent visual reviewer `saga_optical_review` inspected the final Gallery render against the photographs and v29. The release follows the owner's prior instruction to publish after verification. No new owner likeness rating was collected.

| Check | Result | Evidence |
| --- | --- | --- |
| Front, trim and accessories | PASS | `default`, `hero`, `front`, `lampEdge`, `badge`, `litCrest`. Four slots, clear rectangular lenses and a readable blue and gold crest. The custom wheel and lamp set remains visible. |
| Paint and glazing | PASS | `spin`, `side`, `wind`, `window`, `rearGlass`. Highlights move across red panels. The interior and seals remain visible through oblique reflections. |
| Mirrors and door motion | PASS | `mirror1`, `mirror-1`, `mirrorGlass`, `open`. Compact shell, attached base and continuous black rim. |
| Driving visibility | PASS | `start` and `return` mirror views show changes in the road. [Desktop and touch captures](controls.jpg) include driving, night and wet glass. |

Two Blender 5.1.2 builds produced the same 9,162,488 bytes with 242,476 triangles counting instances. SHA-256 is `8f48e5ba37c7e6d82548315b28735836281684e0b8564620c0620e298b02a619`. Khronos glTF Validator reported zero errors and warnings. The Blender checker passed 49 poses, 36,015 panel pairs and 72 wheel poses, including separate glass registration, seal, mirror attachment and grille tests. Sampling does not cover every angle.

The capture script retained a v29 label in its raw viewer field. The manifest uses the model version verified from the asset hash and the initial Gallery view. The runner was WebKit 27.2 for both sets of 432 controlled views and one default view. The manifest includes camera arrays, capture hashes for selected views and source hashes. Third-party photos are linked only.

Chromium desktop and touch-emulated WebKit exercised panel operation, lights, audio, rain, wipers, wash, steering, acceleration, braking, reverse and exit. A separate [selector sequence](shiftRun.jpg) checks the five forward ratios, automatic selection and reverse. No physical phone was tested.

A local wiper sweep test timed out at five seconds during concurrent checks. All seven wiper tests then passed in isolation and the full 126-test suite passed serially at the same timeout. The build completed with a size advisory for the lazy 705.83 kB viewer bundle.
