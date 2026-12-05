# Vehicle Asset Standard v1.0 (draft)

Purpose: one repeatable way to produce a high-quality car for the gallery, so quality does not depend on
patching a bad scan by eye. Written after MDL-0211 (Red Car, Tripo scan + Blender patching).

## 1. What went wrong on MDL-0211 (evidence, not opinion)

| Failure | Root cause | Rule it produces |
| --- | --- | --- |
| Doors cannot open | Body, doors and bumpers are one mesh (`tripo_part_0`) | Panels must be separate objects with hinge pivots from the start (R2) |
| Glass looked wrong, wipers floating | Placed by eye on a scan with no clean window openings | Glass is built from measured openings, never eyeballed (R5) |
| Mirror fragments left around the new mirror | Old geometry deleted with a guessed box, checked from one far camera | Replace a part only after listing and removing all of its old faces, then close-up check (R7) |
| Mirror shards after splitting a pair | Mesh had 62 disconnected islands; splitting by face centre tore them | Split by island, never by face (R4) |
| 10 MB file | 4096 textures taken as delivered | Texture and triangle budgets are gates (R6) |
| "Looks fine" claims that were wrong | Verified only from wide shots | Fixed close-up camera set is mandatory (R7) |

Conclusion: a single-shell AI scan has a hard quality ceiling. Patching it improves one view and breaks another.
Do not make the scan the master.

## 2. Pipeline

1. **Reference pack** – real photos (front, rear, side, top, 3/4), verified dimensions (length, width, height,
   wheelbase, track, tyre size). Store in `vehicles/<id>/reference/` with sources. Unverified numbers are marked.
2. **Blueprint** – `vehicles/<id>/blueprint.json` (section 3). One coordinate system for the whole car.
3. **Master body** – hard-surface model in Blender, built to the blueprint. Body shell with real openings
   (windows, door cut lines, wheel arches). AI scans are allowed only as shape reference.
4. **Panels** – doors, bonnet and boot lid are cut from the master at the cut lines, given thickness and an
   inner skin, and get a hinge pivot from the blueprint.
5. **Detail parts** – wheels, mirrors, lamps, seats, steering wheel. These may come from Tripo or the user, one
   part per generation, then are registered to an anchor (scale and rotation come from the blueprint, not by eye).
6. **Glass** – generated from the opening outline of the body (offset inwards), separate object, tinted.
7. **Assembly script** – one Blender Python script builds the final GLB from the master and the parts.
   No manual steps after it runs.
8. **Quality gate** (section 4) – automated checks plus a fixed close-up review.
9. **Publish** – export GLB, registry record, thumbnail, tests, commit.

## 3. Blueprint schema (`blueprint.json`)

```json
{
  "id": "proton-saga-1985",
  "units": "m",
  "axes": { "length": "y", "front": "-y", "width": "x", "up": "z" },
  "dimensions": { "length": 4.2, "width": 1.6, "height": 1.4, "wheelbase": 2.4, "track_front": 1.34, "track_rear": 1.34 },
  "tyre": { "diameter": 0.58, "width": 0.165 },
  "anchors": {
    "wheel_fl": { "pos": [0, 0, 0], "rot": [0, 0, 0], "scale_ref": "tyre.diameter" },
    "mirror_l": { "pos": [0, 0, 0], "rot": [0, 0, 180], "scale_ref": "mirror.width" },
    "door_fl":  { "hinge": { "pos": [0, 0, 0], "axis": [0, 0, 1], "open_deg": 65 } },
    "bonnet":   { "hinge": { "pos": [0, 0, 0], "axis": [1, 0, 0], "open_deg": 45 } },
    "boot":     { "hinge": { "pos": [0, 0, 0], "axis": [1, 0, 0], "open_deg": 60 } }
  }
}
```

Numbers above are placeholders; real values come from the reference pack and must be marked `verified: true/false`.

## 4. Quality gate

Automated (script fails the build):

| Check | Target |
| --- | --- |
| Overall length/width/height vs blueprint | within 1 % |
| Wheelbase, wheel positions | within 5 mm / 2 mm (real scale) |
| Wheels touch the ground plane | z error < 1 mm |
| Loose islands / degenerate faces | none outside named parts |
| Parts overlapping unexpectedly (body vs glass vs parts) | 0 |
| Every hinge defined, animation range does not clip the body | 100 % |
| Materials: no missing, no default grey | 0 |
| Triangles / file size / texture size | <= 120k tris, <= 6 MB, textures <= 1024 (hero parts 2048) |
| GLB validation + `npm test` | pass |

Visual (fixed cameras, rendered by script, reviewed before publish): front 3/4, rear 3/4, left, right, top,
and close-ups of each mirror, each door handle area, wheel arch, windshield base, tail lamp, plus doors open.
Reviewer lists what is wrong, not whether it "looks fine".

## 5. Rules

- R1. One coordinate system and one blueprint per car; no per-part ad hoc scaling.
- R2. Moving panels are separate objects from the start.
- R3. Never rely on AI output for panel fit; AI parts go through anchors.
- R4. Split or edit meshes by connected island/named part, not by face position.
- R5. Glass and trim derive from measured openings.
- R6. Budgets are gates, not goals.
- R7. Replacing a part means removing all of its old geometry, then a close-up check from at least two angles.
- R8. Every claim of "done" cites the gate output and the close-up images.

## 6. Scope of v1.0

Defines the process, blueprint format and gate. Not yet built: the assembly script, the gate script, door
animation playback in the viewer. MDL-0211 stays a "scan-based, patched" asset and should not be used as the
quality reference.
