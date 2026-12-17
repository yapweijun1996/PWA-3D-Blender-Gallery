# PWA 3D Blender Gallery

Browser-first PWA for browsing Blender 3D models. Static site, no backend, no account, no tracking.

Live: https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/

## Status

Skeleton + gallery home. Implemented: gallery (search, filters, sort, URL state),
model detail stub, categories, About/License, en / zh-Hans / ms, Light/Dark/System theme, accent palettes,
installable PWA with offline shell and a user-triggered update flow.

3D viewer: opt-in ("View in 3D"), three.js loaded as a lazy chunk, GLB verified (size, SHA-256 from `registry.json`, container checks) before decoding, one renderer at a time, disposed on leave/cancel, suspended off-screen, one bounded WebGL context-restore attempt. A model gets a viewer only if its registry entry has an `asset` (`path`, `bytes`, `sha256`); `MDL-S0009` is a generated orientation test (`node scripts/make-sample-glb.mjs`).

[2017 Perodua Myvi V27](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0845) (`MDL-0845`) pairs softer bonnet reflections with a continuous painted surface beneath the tail lamps. The 7.76 MB GLB uses Meshopt, with working opening panels, lights and a right-hand-drive cabin. It is an unofficial reconstruction adapted from a Tripo Studio model.

[1985 Proton Saga](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0815) (`MDL-0815`) includes independent controls for four doors, the bonnet and the boot, plus a cabin view. The viewer discovers clips named `OpenFrontLeft`, `OpenFrontRight`, `OpenRearLeft`, `OpenRearRight`, `OpenBonnet` and `OpenBoot` and an optional perspective camera named `Cabin`. Each clip must drive its own hinge, starting closed. Reduced motion jumps to the requested pose. See [rebuild instructions and visual checks](vehicles/proton-saga-1985/qa/README.md).

Select **View in 3D** to use the controls in the showroom or choose **Test drive**. Weather settings carry across both views. Keyboard shortcuts apply on the circuit.

| Control | Key | Action |
| --- | --- | --- |
| Rain | N | Toggle falling rain and windscreen droplets. The glass dries after rain stops. |
| Wipers | V | Start continuous wiping or finish the current sweep and park. |
| Slow / Fast | B | Toggle the selected speed between 1.5 and 0.85 seconds per cycle. |
| Wash | J | Spray from both bonnet jets and run two full cycles. Continuous wiping stays on if previously enabled. |
| Night drive | L | Switch between day and night. Entering night turns on the headlights. H still works independently. |
| Engine sound | M | Enable synthesized engine and shift sounds. Sound starts off and stops on focus loss or exit. |

For MDL-0815, tap the speed readout or press **T** during a test drive to show the gear lever. Tap a ratio or press **1–5** to hold it, then tap the readout again or press **T** to return to the road. **Auto** or **0** restores automatic shifting. Reverse and reset also clear a manual selection. The H-pattern stick and boot follow the selected gear, including automatic shifts. The simulation uses automatic clutch engagement and declines downshifts above 6,500 rpm. See the [v29 comparisons and control checks](vehicles/proton-saga-1985/qa/v29/README.md).

On the circuit, use the on-screen controls, WASD or the arrow keys. Down or Space brakes, R reverses, Q/E signal, X toggles hazards, H toggles headlights and G toggles fog lights. C cycles through chase, driver and side views. Esc leaves the test drive. In the driver view, drag the scene to look at either side mirror or the gauges. Release to look ahead. The three mirrors show live rear-facing camera views. Fuel, coolant and distance respond to simulated travel. Reset or exit starts a fresh session at 01985.0 km.

The [v32 360° review](vehicles/proton-saga-1985/qa/v32/README.md) covers the C-pillars and roof, twin-spoke steering wheel, dashboard, optical patterns, sport rims and tyre tread. It includes matched views of v31 and v32.

See the [v31 bonnet, upholstery and instrument comparisons](vehicles/proton-saga-1985/qa/v31/README.md). The driving odometer starts at 01985.0 km. The contrasting rightmost drum advances every 100 metres.

See [v30 exterior and mirror comparisons](vehicles/proton-saga-1985/qa/v30/README.md) for the updated grille, optics and finish. The showroom projects reflections of studio windows onto the paint, glazing and bright trim. The cabin cameras show the rear scene during a drive.

The circuit, weather, sound, live mirrors, gauge updates, wiper motion, light controls and steering are gallery features. The downloaded GLB contains the car, six opening clips and the inspection camera.

[1985 Proton Saga | Showroom Red](https://yapweijun1996.github.io/PWA-3D-Blender-Gallery/#/model/MDL-0820) (`MDL-0820`) is a separate interactive saloon. Choose **View in 3D** to orbit, open the doors, bonnet and boot, spin the wheels or switch to the right-hand cabin. Its optional `mobileAsset` loads on a coarse pointer or at widths up to 700 CSS pixels. Both previews use byte and SHA-256 validation. The details and download policy refer to the primary file. Licensing is unreviewed.

Gallery UI (batch 1): one-row toolbar (search, sort, grid/list toggle, filters), category sidebar with icons, compact 4:3 cards with Sample / 3D / license-unreviewed badges, settings as an icon button. Batch 2: collapsible Category/Format/License sidebar with counts, card quick actions (Preview, disabled Download until a reviewed license + verified asset exist, local-only favourites in localStorage). Thumbnails: `npm run thumbnails` renders every GLB-backed model that lacks one (640x480 JPEG, shared studio backdrop) with the real viewer engine in headless Chrome (needs Chrome; set `CHROME_PATH` if not in a default location) and writes `thumbnail` into the registry; `--force` regenerates generated ones, ids can be passed to limit it. Loading: shimmer placeholders for lazy thumbnails and a card-shaped skeleton grid while the catalog loads (static under reduced motion). Quality status (`status` in the registry, single source of truth): sample / draft / qa-pending / verified. Validation requires an asset for anything but sample and a reviewed license for verified; shown as a card badge, a Status filter (URL `?status=`) and a detail row. Downloads: `src/features/download/policy.ts` (`canDownload`: status verified + reviewed license + asset) is the single gate for the card and detail buttons; the file is fetched through the viewer's size/SHA-256/GLB checks and saved only if they pass. `MDL-0001` is the first model that qualifies. Filters (all in the URL): collection (`collections` field, ids in `COLLECTION_IDS`; `malaysia` includes `MDL-0001` and `MDL-0815`), polygon-count and file-size buckets (`TRIANGLE_BUCKETS` / `SIZE_BUCKETS`; unknown values match no bucket). Animation / Rigged filters: registry `animated` / `rigged` are derived from each GLB (`inspectGlb`); run `node scripts/annotate-registry.mjs` after adding or changing a model (a test fails if the registry drifts from the files). Models without an asset are unknown and match neither Yes nor No. Virtual grid: results are no longer paginated; up to `VIRTUAL_THRESHOLD` (60) render in full, above that only the visible rows (+2 overscan) are in the DOM (`windowRows`, pure and unit-tested; spacer padding keeps the scrollbar honest, `aria-posinset`/`aria-setsize` on each card, Back restores focus to the card you left). Old `?page=` links are ignored. Collections also appear on the Categories page (non-empty only) and as links on the detail page. Not implemented yet: LOD filter (LOD cannot be derived from a GLB, so there is no field). iOS pinch behaviour is unverified (no device).
The catalog holds sample entries plus real models. `MDL-0001` (AI-generated Proton Saga-style sedan, `status: verified`, license CC-BY-4.0,
reference-image use confirmed by the project owner) and 41 models imported with `node scripts/import-models.mjs` from the sibling Blender-3D-Gallery repo
(billiards and sports balls; original procedural assets with no third-party content, released by the project owner under CC-BY-4.0, `status: verified`) plus the `singapore` collection (147 models from two batches, same source and licence), plus shopping-mall, festival and nature batches from the same source (550 models incl. fish, public, workplace, street, housing, heritage, retail, building and character items, same licence; landmarks and brands are unofficial, with a non-affiliation note in each description).
Sample entries have no license and cannot be downloaded.

## Animation playback

Open **Boy Character** (`MDL-0817`) and choose **View in 3D**. **Walk to chair** plays the approach, turn, sit-down, seated pose, stand-up and idle in order. Choose **Sit** to stay seated or **Laptop** to type on a laptop. The clips include animated facial morphs and ground contact corrections. Click the canvas, use **WASD** to walk relative to the camera and hold **Shift** to run. Release the movement keys to stop. Press **0** to restore the original position and camera. The chair appears during the seating sequence and disappears once the character stands. The model is QA pending with an unreviewed license, so the gallery download stays disabled.

**Walk to laptop** plays the approach, sit-down, lid opening and a full typing cycle before continuing with **Laptop**. **Talk** animates the mouth without audio. Move the mouse over a playing character to guide the eyes and head. Gaze is disabled during computer use and falls. On touch devices the joystick starts at rest. Push partway to walk, push to the outer ring to run and release to stop.

The lazy viewer reads animation clips from verified GLBs. Manual clip changes blend over 0.36 seconds. Playback pauses while the viewer is off-screen. Static models and paused animations render on demand. Standard animated models start paused. The character starts in Idle, paused when reduced motion is requested.

Optional GLB scene extras configure the character viewer. `motionSequences` maps an entry clip name to an ordered list of subsequent clip names. The clips must meet at matching poses. `followNode` names the Three.js node to track horizontally, `shadowFloor` sets the floor height for the tracked character, and `visibilityNodes` lists props keyed with uniform zero or unit scale. A single `visibilityNode` is also supported. For a tracked character with a shadow floor, `movement` maps `idle`, `walk` and `run` to clip names for keyboard control. The optional `gaze` object names the `head` node and lists clips to `ignore`. LookX and LookY morphs respond to pointer input. Travel and pointer tracking run in the viewers. Standalone GLB players can play the individual clips. Automatic chaining and blending run in the gallery and the local HTML viewer.

## Develop

```bash
npm ci
npm run dev       # http://localhost:5173/PWA-3D-Blender-Gallery/
npm test          # unit tests (search/filter/sort/pagination, URL state, router, contrast, registry, SW template)
npm run build     # type-check + production build into dist/
npm run preview   # serve dist/ at the project base path
```

## Change the colour palette

All colour lives in `src/ui/tokens/colors.css` (32 semantic roles, light and dark).
- Edit the teal defaults at the top, or add a `[data-palette="name"]` block (accent group only).
- Register the id in `src/ui/palettes.ts` and add its label in `src/i18n/*.json` (`palette.<id>`).
- `npm test` checks WCAG contrast for every palette in both themes.
Users can also switch palette at runtime from Settings (stored in localStorage, applied before first paint).

## Deployment

Push to `main`. `.github/workflows/deploy.yml` runs `npm ci`, `npm test`, `npm run build` and deploys `dist/`
to GitHub Pages. Pages must use the "GitHub Actions" source (already configured for this repo).

## Layout

```
src/app/        shell, router, entry, PWA update coordinator + service worker template
src/features/   gallery (engine = pure functions, view), detail
src/domain/     catalog types, validation, repository (digest-verified load)
src/infra/      guarded localStorage preferences
src/ui/         tokens, theme, DOM helper, shared components, static pages
src/i18n/       en, zh-Hans, ms
public/         manifest, icons, catalog/registry.json (models go under public/models/)
scripts/        release plugin (release.json + sw.js), icon generator
tests/          vitest
```

## Decisions to know about

- **Zoom lock**: the viewport meta disables pinch zoom (owner standard for installed PWAs). This conflicts with
  WCAG 1.4.4 and with the MDS 200% text-zoom goal; layouts are built to survive large browser text sizes,
  but pinch zoom is off. Real iOS pinch behaviour is unverified (needs a device).
- **Runtime palette picker** is an owner-requested exception to the MDS "no runtime palette switch" rule.
- **Service worker** never activates by itself: a new release waits until the user clicks "Update now".
  Models under `/models/` are never cached automatically.
