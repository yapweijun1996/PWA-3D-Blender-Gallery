import { Color, Group, Mesh, MeshBasicMaterial, MeshStandardMaterial, PlaneGeometry, type Object3D } from 'three';
import { paintTexture } from './circuit';
import type { Drive, Light } from './drive';

type Circuit = Light | 'reverse';

export function myviRig(root: Group) {
  const unscaled = root.children.find((item) => item.userData.driveModel === 'myvi2017');
  if (!unscaled) return;
  const matches = ['FrontLeftAxle', 'FrontRightAxle', 'RearLeftAxle', 'RearRightAxle']
    .map((name) => unscaled.getObjectByName(name));
  if (!matches.every((wheel): wheel is Object3D => !!wheel && wheel.position.y > 0)) return;
  const wheelbase = matches[0].position.z - matches[2].position.z;
  const tyreRadius = matches[0].position.y;
  if (wheelbase > 0 && Number.isFinite(wheelbase + tyreRadius)) return { wheels: matches, wheelbase, tyreRadius };
}

export function myviUprights(root: Group, wheels: Object3D[]) {
  const uprights = new Map<string, Group>();
  for (const wheel of wheels.slice(0, 2)) {
    const name = wheel.name.replace(/Axle$/, 'Upright');
    const parts: Mesh[] = [];
    root.traverse((item) => {
      if (item instanceof Mesh && item.userData.vehiclePart === name) parts.push(item);
    });
    if (!parts.length || !wheel.parent) continue;
    const pivot = new Group();
    pivot.name = name;
    pivot.position.copy(wheel.position);
    wheel.parent.add(pivot);
    for (const part of parts) pivot.attach(part);
    uprights.set(wheel.name, pivot);
  }
  return uprights;
}

export function myviLights(root: Group) {
  const emitters: Array<{ key: Circuit; material: MeshStandardMaterial; lens?: Color }> = [];
  root.traverse((m) => {
    if (!(m instanceof Mesh) || !(m.material instanceof MeshStandardMaterial)) return;
    const key = m.userData.vehiclePart as Circuit;
    if (!['head', 'fog', 'left', 'right', 'reverse', 'stop'].includes(key)) return;
    // glTF shares materials between several lenses. Split the electrical circuits.
    const material = m.material.clone();
    material.emissive.setHex(
      key === 'stop'
        ? 0xff1006
        : key === 'left' || key === 'right'
          ? 0xff6000
          : key === 'fog'
            ? 0xffca53
            : 0xfff5cf,
    );
    m.material = material;
    // The ribbed mirror insert has a silver backing. Tint it while the
    // indicator is on so white studio light cannot wash out the amber.
    const ribbed = (key === 'left' || key === 'right') &&
      m.parent?.name.endsWith('Hinge') && m.parent.children.some(
        (part) => part instanceof Mesh && part.material.name === 'Glass flute' && part.userData.vehiclePart === key,
      );
    emitters.push({ key, material, lens: ribbed ? material.color.clone() : undefined });
  });
  return (drive: Drive) => {
    const lit = (key: Circuit) => {
      if (key === 'reverse') return drive.car.speed < 0;
      if (key === 'stop') return drive.braking;
      if (key === 'left' || key === 'right')
        return drive.flash < 0.45 && (drive.lights.has(key) || drive.lights.has('hazard'));
      return drive.lights.has(key);
    };
    for (const { key, material, lens } of emitters) {
      if (lens) material.color.copy(lens).multiplyScalar(lit(key) ? 0.025 : 1);
      material.emissiveIntensity = lit(key)
        ? key === 'head'
          ? 3
          : (key === 'left' || key === 'right' || key === 'fog')
            ? 2.6
            : 1.65
        : key === 'stop' && lit('head')
          ? 0.29
          : 0;
    }
  };
}

// Cover the parked trip display only while driving. Upload a texture only
// when the rounded speed or the selected direction changes.
export function myviDisplay(root: Group) {
  const texture = paintTexture(256, () => {});
  const panel = new Mesh(new PlaneGeometry(0.042, 0.066), new MeshBasicMaterial({ map: texture }));
  panel.position.set(-0.34755, 0.923, 0.549);
  panel.rotation.y = Math.PI;
  root.add(panel);
  let last = '';
  return (drive: Drive) => {
    panel.visible = drive.active;
    if (!drive.active) return;
    const gear = drive.gear < 0 ? 'R' : drive.gear ? 'D' : 'N';
    const next = gear + drive.kmh;
    if (next === last) return;
    last = next;
    const ctx = texture.image.getContext('2d')!;
    ctx.fillStyle = '#0c315e';
    ctx.fillRect(0, 0, 256, 256);
    ctx.fillStyle = '#abedff';
    ctx.textAlign = 'center';
    ctx.font = 'bold 68px sans-serif';
    ctx.fillText(gear, 128, 75);
    ctx.fillStyle = '#ffffff';
    ctx.font = 'bold 86px sans-serif';
    ctx.fillText(String(drive.kmh), 128, 174);
    ctx.font = '36px sans-serif';
    ctx.fillText('km/h', 128, 232);
    texture.needsUpdate = true;
  };
}
