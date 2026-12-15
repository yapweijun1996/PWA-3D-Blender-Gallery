import { DataTexture, EquirectangularReflectionMapping, Group, LinearFilter, Mesh, MeshStandardMaterial } from 'three';

// Project the long ceiling diffusers and divided side windows of a studio
// onto one panorama. Three prefilters it for each surface roughness.
function studioWindows() {
  const width = 512, height = width / 2;
  const pixels = new Uint8Array(width * height * 4);
  for (let j = 0; j < height; j++) {
    const elevation = ((j + 0.5) / height - 0.5) * Math.PI;
    const rise = Math.tan(elevation);
    for (let i = 0; i < width; i++) {
      const angle = ((i + 0.5) / width - 0.5) * 2 * Math.PI;
      const x = Math.cos(angle), z = Math.sin(angle);
      const wall = Math.max(Math.abs(x), Math.abs(z) * 0.75);
      const y = rise / wall;
      let light = y < 0 ? 5 + 12 * Math.min(1, -y) : 5 + 6 * Math.min(1, y);
      if (y > -0.75 && y < 0.59) {
        const along = (Math.abs(x) === wall ? z : x) / wall;
        const bay = Math.abs(along + 0.16);
        if (bay < 1.16 && bay % 0.39 > 0.055) {
          if (y > 0.13) light = 155 - 88 * bay;
          else if (y < -0.08) light += (42 - 24 * bay) * (1 + y / 0.75);
        }
      }
      if (y > 1) {
        const strip = Math.abs(x / rise);
        if (strip > 0.32 && strip < 0.48 && Math.abs(z / rise) < 1.1) light = 238;
      }
      const offset = (j * width + i) * 4;
      pixels[offset] = light * 0.90;
      pixels[offset + 1] = light * 0.96;
      pixels[offset + 2] = light;
      pixels[offset + 3] = 255;
    }
  }
  const texture = new DataTexture(pixels, width, height);
  texture.magFilter = texture.minFilter = LinearFilter;
  texture.mapping = EquirectangularReflectionMapping;
  texture.needsUpdate = true;
  return texture;
}

// The clear windscreen needs less reflected light over the instruments.
// Mirror silver reflects most of the incident light even at normal incidence.
const intensity = new Map([
  ['Refinished bonnet enamel', 5.2],
  ['Laminated windscreen', 10],
  ['Side glazing', 11],
  ['Smoky blue glazing', 11],
  ['Bright metal', 3.5],
  ['Saga crest enamel', 3],
  ['Cobalt blue enamel', 3],
  ['Silvered mirror glass', 3.2],
  ['Interior silvered glass', 3.2],
]);

export function showroomFinish(root: Group) {
  const surfaces = new Map<MeshStandardMaterial, number>();
  root.traverse((object) => {
    if (!(object instanceof Mesh) || !(object.material instanceof MeshStandardMaterial)) return;
    const strength = intensity.get(object.material.name);
    if (strength) surfaces.set(object.material, strength);
  });
  const windows = surfaces.size ? studioWindows() : null;
  let shown = false;
  function show(on: boolean) {
    if (on === shown) return;
    shown = on;
    for (const [material, strength] of surfaces) {
      material.envMap = on ? windows : null;
      material.envMapIntensity = on ? strength : 1;
      material.needsUpdate = true;
    }
  }
  return { show, dispose() { show(false); windows?.dispose(); } };
}
