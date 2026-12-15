# 1985 Proton Saga · MDL-0815 · v32

[Open the Gallery](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) · [Capture manifest](manifest.json) · [Rebuild](../v25/README.md#verification)

The comparison sheets show [v31](../v31/README.md) on the left and v32 on the right. The Gallery camera, pose and lighting controls match for each pair. The [red display car](https://engear.tv/wp-content/uploads/2022/07/Proton-Saga-1985-01.jpg), [street view](https://commons.wikimedia.org/wiki/File:%2785_Proton_Saga_in_Kuala_Lumpur.jpg) and [profile](https://commons.wikimedia.org/wiki/File:First_generation_Proton_Saga,_Kuala_Lumpur.jpg) guide the silhouette, reflections and front lights. The [1990–92 cabin](https://commons.wikimedia.org/wiki/File%3A1990%E2%80%931992_Proton_Saga_1.5L_saloon_in_Cyberjaya%2C_Malaysia_%2808%2C_Interior%29.jpg) guides the right-hand dashboard and wheel. The exact 1985 trim and camera calibration are unknown. The six-spoke wheels and wide tyres are owner-selected custom equipment.

![Initial Gallery view](default.jpg)

## Body and reflections

The roof crown now rolls gradually into the rails. The C-pillar shading follows the rake of the rear glass, reducing the kink visible in reflected highlights. The glass, weatherstrips and door hinges keep their previous positions.

![Quarter panels and roof](body.jpg)

## Steering wheel and dashboard

An inclined, rounded rubber grip replaces the four-sided tube. Thumb rests, recessed spoke details, the horn pad edge and the emblem move together on the steering axis. The vents have angled blades and ridged tabs. The clock has a recessed face and two button details. These details are decorative.

![Steering wheel and fascia](cockpit.jpg)

## Lighting and wheels

The first optical pass produced a prominent grid on the clear corner lens. The final pass softens the cross pattern, preserves vertical fluting and reduces glare over the lit lenses. The headlamps and brake lamps use separate emission maps. The reverse, indicator and brake circuits remain independently controlled.

![Front and rear optics](lighting.jpg)

The rims have turned lips, recessed spoke centres and stepped fasteners. The staggered tread wraps into the tyre shoulder around three drainage grooves. Wheelbase, track and rolling radius are unchanged.

![Wheel faces, shoulders and tread](wheels.jpg)

## 360° review

[24 views at 15° intervals](spin.jpg) · [36 close views](macro.jpg) · [36 elevated views](roof.jpg) · [12 views per C-pillar](pillars.jpg)

Independent visual reviewer `saga_v32_review` compared the final WebKit capture with the photographs and v31. The technical tests below were run separately.

| Scope | Result | Evidence and limitations |
| --- | --- | --- |
| A · Body | PASS | `pillarL10`, `roof23` and the pillar sweep show a continuous band of reflected light. The glass and seals stay seated. Slight faceting remains at extreme magnification. |
| B · Cockpit | PASS | `grip`, `dash`, `desktopCruise` and `trip` retain the two spokes, horn, layered vents and legible instruments. The needle agrees with the 40 km/h readout. |
| C · Lamps and wheels | PASS | `frontLens`, `litNose`, `tailLens` and `signalLeft` show the flutes, reflector and switching states. The unlit bulb is more visible than in the reference. `sportFace` and `rubber` retain six spokes with a defined lip and rounded tread shoulders. |
| D · Orbit and operation | PASS | `default`, the four sweeps, `open`, `cargo` and `doors` show no conspicuous missing faces or detached parts. Drive captures show day, night, rain, reverse and mirror views. |

## Verification

- WebKit 27.2 captured the default Gallery view and 482 controlled views for each model. Camera, size, lighting controls and pose were compared for every pair. The manifest records the source and asset hashes and the hashes of selected views. Photographs are linked only.
- Two Blender 5.1.2 exports produced identical files of 11,646,260 bytes and 325,236 triangles counting instances. SHA-256 is `45d0dfac02c92755937707431472e330bef22a3d5c533ebc59ce58b5da73b1d2`. Blender retained the existing shared sampler advisory. Khronos glTF Validator reported zero errors and warnings.
- Blender passed 49 opening poses, 36,015 panel pairs, 72 tyre poses, glazing registration, the four scuttle edge profiles and 521 bonnet cross-sections. The checks cover sampled positions.
- All 127 tests passed with one worker. The extended model test checks lamp maps, side repeaters, horn and spoke attachment, steering and wheel roll. The production build completed with a size advisory for the 706.15 kB viewer bundle.
- [Desktop Chromium and touch-emulated WebKit](controls.jpg) exercised the panels, lights, audio, wipers, wash, acceleration, steering, braking, reverse and exit. The [gear sequence](shiftRun.jpg) includes ratios 1–5, reverse and automatic mode. The [113.4 m run](trip.jpg) shows the instruments and all three mirrors. No physical phone was used.
- Publication follows the owner's standing authorization after verification. No new owner likeness rating was collected.
