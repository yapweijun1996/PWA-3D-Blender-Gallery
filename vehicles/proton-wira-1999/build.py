"""Optimise the textured Tripo export of the 1999 Proton Wira for the gallery.

Run:
  /Applications/Blender.app/Contents/MacOS/Blender -b -P vehicles/proton-wira-1999/build.py -- <tripo.glb> <out.glb>

Source: "proton wira 3d model (1).glb" (Tripo textured export, 95 meshes / 94 materials / 94 JPEG textures, 14.3 MB,
one 8192x8192 body texture). The gallery viewer rejects more than 32 images (src/features/viewer/glb.ts) and the
vehicle standard (docs/vehicle-standard.md, section 4) caps a file at 6 MB with textures <= 1024 (hero parts 2048).

Geometry is not touched. Only textures change:
  1. body (the largest part): 8192 -> 2048, own material;
  2. every other part: texture capped at 256 px, packed into shared 1024 px atlases (shelf packing, 4 px edge
     padding), UVs remapped into the atlas, one shared material per atlas.
3. number plates: Tripo painted garbled lettering ("PFROTON WIRA 1620") on its plates. The lettering on the
   front and boot-lid plates is erased (PLATE_TEXT) so they read as blank black plates with the frame kept.
   Tripo also put a second plate on the rear bumper: its loose duplicate part is removed (DROP_PARTS) and the
   lettering painted into the body texture is erased the same way (BODY_PLATE_TEXT).
4. badge: the loose emblem inlays (front tiger, rear tiger) are removed (DROP_PARTS). The rear badge base
   (LOGO_BASE) would leave a hole in the boot lid, so it stays as an empty boss painted in the lid colour
   (blank_rear_badge). The front shield bezel is part of the grille in the body mesh and also stays, empty.
5. the chrome "WIRA" / "EVO16" lettering painted on the boot lid is erased from the body texture (erase_lettering).
Geometry is otherwise untouched; parts stay separate objects (wheels, mirrors, lamps ...) so they can still be animated or recoloured later.
"""
import sys
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
BODY_PX, ATLAS_PX, PART_MAX_PX, PAD, JPEG_Q = 2048, 1024, 256, 4, 85
# part name -> text rectangles (x0, y0, x1, y1) in the source texture, pixel rows counted from the TOP of the image.
# Each rectangle lies inside the black plate face (frame excluded) and is flat-filled with the plate's own dark colour.
PLATE_TEXT = {
    "tripo_part_24": [(20, 120, 236, 176)],   # front plate, 256 px texture
    "tripo_part_23": [(32, 235, 470, 357)],   # rear plate on the boot lid, 512 px texture
}
# same, for the rear-bumper plate that is painted into the 8192 body texture
BODY_PLATE_TEXT = [                                              # (x0, row0, x1, row1), rows counted from the BOTTOM
    (560, 3932 - 1 - 175, 960, 3932 - 1 - 65),                   # rear-bumper plate
    (2632, 1580, 2752, 2075),                                    # boot-lid plate (lettering lies rotated 90 degrees)
]
DROP_PARTS = [
    "tripo_part_43",   # loose, duplicate copy of the bumper plate
    "tripo_part_10",   # front badge inlay
    "tripo_part_11",   # rear badge inlay
]
# chrome lettering painted on the boot lid ("WIRA", "EVO16"): (x, z, half width, half height) in object space
BODY_LETTERING = [(-0.143, 0.233, 0.035, 0.013), (0.137, 0.233, 0.035, 0.013)]
LETTER_DELTA = 0.05    # luminance difference from the local paint that counts as lettering
LOGO_BASE = "tripo_part_13"                  # rear badge base: kept as an empty boss, painted with the lid colour
LOGO_LID = (0.0, 0.234, 0.027, 0.045)        # (x, z, ring inner radius, ring outer radius): boot lid around the badge

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]


def base_image(obj):
    mat = obj.material_slots[0].material
    nodes = [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
    assert len(nodes) == 1, (obj.name, len(nodes))
    return nodes[0].image


dropped = [o for o in meshes if o.name in DROP_PARTS]
assert len(dropped) == len(DROP_PARTS), DROP_PARTS
meshes = [o for o in meshes if o.name not in DROP_PARTS]
for o in dropped:
    bpy.data.objects.remove(o, do_unlink=True)
body = max(meshes, key=lambda o: len(o.data.polygons))
parts = []
for o in meshes:
    assert len(o.material_slots) == 1, o.name
    if o is not body:
        parts.append((o, base_image(o)))

def fill_plate(im, rects, bottom_up=False):
    """Flat-fill each rectangle with the median of its own dark pixels (the plate colour)."""
    w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    for x0, y0, x1, y1 in rects:
        r0, r1 = (y0, y1) if bottom_up else (h - y1, h - y0)
        reg = px[r0:r1, x0:x1]
        dark = reg[reg[..., :3].max(axis=2) < 0.2]
        reg[...] = (np.median(dark[:, :3], axis=0).tolist() if len(dark) else [0.03] * 3) + [1.0]
    im.pixels.foreach_set(px.reshape(-1)); im.update()


for o, im in parts:
    if o.name in PLATE_TEXT:
        fill_plate(im, PLATE_TEXT[o.name])

def blank_rear_badge():
    """Paint the rear badge base with the boot-lid colour (sampled from the body texture) so it is an empty boss.

    Pressing the boss into the lid was tried and rejected: the lid mesh is coarse, so moving its vertices bends
    the whole boot lid."""
    cx, cz, r_in, r_out = LOGO_LID
    img = base_image(body)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    uvl = body.data.uv_layers.active.data
    samples = []
    for p in body.data.polygons:
        c = p.center
        if c.y > 0.44 and p.normal.y > 0.5 and r_in < ((c.x - cx) ** 2 + (c.z - cz) ** 2) ** 0.5 < r_out:
            u, v = np.mean([uvl[l].uv[:] for l in p.loop_indices], axis=0)
            samples.append(px[min(h - 1, int(v * h)), min(w - 1, int(u * w)), :3])
    assert samples, "no boot-lid samples around the badge"
    colour = np.median(np.array(samples), axis=0).tolist()
    print("LOGO colour from %d faces: %s" % (len(samples), [round(x, 3) for x in colour]))
    bimg = dict((o.name, im) for o, im in parts)[LOGO_BASE]
    bpx = np.empty(bimg.size[0] * bimg.size[1] * 4, np.float32).reshape(-1, 4)
    bpx[:] = colour + [1.0]
    bimg.pixels.foreach_set(bpx.reshape(-1)); bimg.update()


def erase_lettering(img, regions):
    """Replace the chrome lettering (texels whose luminance departs from the median) in the faces inside each
    region with the median colour of the remaining paint texels of the same face."""
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    uvl = body.data.uv_layers.active.data
    done = np.zeros((h, w), bool)
    n = 0
    for cx, cz, rx, rz in regions:
        for p in body.data.polygons:
            c = p.center
            if c.y < 0.45 or p.normal.y < 0.3 or abs(c.x - cx) > rx or abs(c.z - cz) > rz:
                continue
            uvs = np.array([uvl[l].uv[:] for l in p.loop_indices])
            x0, y0 = np.floor(uvs.min(axis=0) * (w, h)).astype(int) - 1
            x1, y1 = np.ceil(uvs.max(axis=0) * (w, h)).astype(int) + 1
            x0, y0 = max(0, x0), max(0, y0)
            if done[y0:y1, x0:x1].all():
                continue
            reg = px[y0:y1, x0:x1, :3]
            lum = reg.mean(axis=2)
            letter = np.abs(lum - np.median(lum)) > LETTER_DELTA
            if letter.all() or not letter.any():
                continue
            reg[letter] = np.median(reg[~letter], axis=0)
            done[y0:y1, x0:x1] = True; n += 1
    img.pixels.foreach_set(px.reshape(-1)); img.update()
    print("LETTERING cleaned", n, "face regions")


# ---- 1. body texture ------------------------------------------------------------------------------------------
body_img = base_image(body)
blank_rear_badge()
assert tuple(body_img.size) == (8192, 8192), body_img.size   # BODY_PLATE_TEXT is in source pixels
fill_plate(body_img, BODY_PLATE_TEXT, bottom_up=True)
erase_lettering(body_img, BODY_LETTERING)
print("BODY", body.name, "tex", tuple(body_img.size), "->", BODY_PX)
body_img.scale(BODY_PX, BODY_PX)


def make_material(name, image, roughness):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    return m


# ---- 2. shelf-pack all other textures into atlases ---------------------------------------------------------------
sizes = []
for o, im in parts:
    w, h = im.size
    s = min(max(w, h), PART_MAX_PX) / max(w, h)
    sizes.append((max(1, round(w * s)), max(1, round(h * s))))
order = sorted(range(len(parts)), key=lambda i: -sizes[i][1])

atlases = []  # each: dict(pixels, x, y, row_h)
placement = {}  # part index -> (atlas index, x, y, w, h)
for i in order:
    w, h = sizes[i]
    pw, ph = w + 2 * PAD, h + 2 * PAD
    for ai, a in enumerate(atlases):
        if a["x"] + pw > ATLAS_PX:                       # new shelf
            a["y"] += a["row_h"]; a["x"] = 0; a["row_h"] = 0
        if a["y"] + ph <= ATLAS_PX and a["x"] + pw <= ATLAS_PX:
            break
    else:
        a = dict(pix=np.zeros((ATLAS_PX, ATLAS_PX, 4), np.float32), x=0, y=0, row_h=0)
        a["pix"][..., 3] = 1.0
        atlases.append(a); ai = len(atlases) - 1
    placement[i] = (ai, a["x"] + PAD, a["y"] + PAD, w, h)
    a["x"] += pw; a["row_h"] = max(a["row_h"], ph)

for i, (o, im) in enumerate(parts):
    ai, x, y, w, h = placement[i]
    im.scale(w, h)
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)
    px[..., 3] = 1.0
    pix = atlases[ai]["pix"]
    pix[y:y + h, x:x + w] = px
    pix[y - PAD:y, x:x + w] = px[0:1]                    # edge padding stops mip-map bleed between parts
    pix[y + h:y + h + PAD, x:x + w] = px[-1:]
    pix[y - PAD:y + h + PAD, x - PAD:x] = pix[y - PAD:y + h + PAD, x:x + 1]
    pix[y - PAD:y + h + PAD, x + w:x + w + PAD] = pix[y - PAD:y + h + PAD, x + w - 1:x + w]

atlas_imgs, atlas_mats = [], []
for ai, a in enumerate(atlases):
    img = bpy.data.images.new(f"wira_atlas_{ai}", ATLAS_PX, ATLAS_PX, alpha=False)
    img.pixels.foreach_set(a["pix"].reshape(-1)); img.update()
    img.pack(); img.file_format = "JPEG"
    atlas_imgs.append(img); atlas_mats.append(make_material(f"wira_atlas_{ai}", img, 0.7))

# ---- 3. remap UVs, swap materials ---------------------------------------------------------------------------------
outside = 0
for i, (o, im) in enumerate(parts):
    ai, x, y, w, h = placement[i]
    uvl = o.data.uv_layers.active
    n = len(uvl.data)
    uv = np.empty(n * 2, np.float32); uvl.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    outside += int(((uv < -1e-4) | (uv > 1 + 1e-4)).any(axis=1).sum())
    uv = np.clip(uv, 0.0, 1.0)
    uv[:, 0] = (x + uv[:, 0] * w) / ATLAS_PX
    uv[:, 1] = (y + uv[:, 1] * h) / ATLAS_PX
    uvl.data.foreach_set("uv", uv.reshape(-1))
    o.data.materials.clear(); o.data.materials.append(atlas_mats[ai])
body.data.materials.clear(); body.data.materials.append(make_material("wira_body", body_img, 0.5))
print("ATLASES", len(atlases), "parts", len(parts), "uv-loops-outside-0..1 (clamped):", outside)

bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_image_format="JPEG", export_jpeg_quality=JPEG_Q,
                          export_apply=False, export_animations=False, export_cameras=False, export_lights=False, export_yup=True)
print("BUILD_OK", OUT)
