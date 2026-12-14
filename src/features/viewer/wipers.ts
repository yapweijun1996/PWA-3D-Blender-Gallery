import { Box3, MathUtils, Mesh, Quaternion, Raycaster, Vector3, type Group } from 'three';

// Saga coachwork uses car-local coordinates, in metres, for the moving parts.
const normal = new Vector3(0, .83, .55).normalize();
const sections = 20;
const poses = 24;
const cycle = 1.5;

function linkage(root: Group, glass: Mesh, second: boolean) {
  const suffix = second ? '001' : '';
  const pivot = root.getObjectByName(second ? 'Wiper_pivot003' : 'Wiper_pivot001');
  const names = ['Wiper_blade', 'Wiper_arm', 'Blade_bridge', 'Wiper_coupler', 'Coupler_pin'];
  const parts = [...names.map(name => name + suffix),
    ...(second ? ['Blade_yoke002', 'Blade_yoke003'] : ['Blade_yoke', 'Blade_yoke001']),
  ].map(name => root.getObjectByName(name)).filter((part): part is Mesh => part instanceof Mesh);
  if (!pivot || parts.length !== 7) return;
  const center = pivot.position.clone();
  center.y += .005;
  const rotation = new Quaternion();
  const offset = new Vector3();
  const [rubber, arm] = parts;
  const blade = rubber.geometry;
  blade.computeBoundingBox();
  const { min, max } = blade.boundingBox!;
  const station = (x: number) => sections * MathUtils.clamp((x - min.x) / (max.x - min.x), 0, 1);
  const boxes = Array.from({ length: sections + 1 }, () => new Box3());
  const moving = parts.map(mesh => {
    const attr = mesh.geometry.getAttribute('position');
    const vertices = Array.from({ length: attr.count }, (_, i) => {
      const rest = new Vector3().fromBufferAttribute(attr, i);
      const u = station(rest.x);
      if (mesh === rubber) boxes[Math.round(u)].expandByPoint(rest);
      const index = Math.min(Math.floor(u), sections - 1);
      const weight = MathUtils.clamp((rest.x - center.x) / ((min.x + max.x) / 2 - center.x), 0, 1);
      return { rest, index, fraction: u - index, weight };
    });
    return { mesh, attr, vertices };
  });

  // Sample the pane in the car frame, independent of the road and camera.
  const ray = new Raycaster();
  ray.ray.direction.copy(normal).negate();
  const point = new Vector3();
  function depth(p: Vector3) {
    ray.ray.origin.copy(p).addScaledVector(normal, .18);
    return ray.intersectObject(glass, false)[0]?.distance;
  }
  const samples = boxes.map(box => box.getCenter(new Vector3()));
  const parked = samples.map(depth);
  if (boxes.some(box => box.isEmpty()) || parked.some(d => !Number.isFinite(d))) return;
  const lift = new Float32Array(samples.length);
  // The outer blade reaches the A-pillar sooner than the inboard blade.
  const limit = MathUtils.degToRad(second ? 74 : 41);
  // Cache the glass profile at fixed angles so repeated cycles need no raycasts.
  const profiles: Float32Array[] = [new Float32Array(samples.length)];
  function orient(sweep: number) {
    rotation.setFromAxisAngle(normal, limit * sweep);
    offset.copy(center).applyQuaternion(rotation).negate().add(center);
  }
  function profile(index: number) {
    if (profiles[index]) return profiles[index];
    orient(index / poses);
    const result = new Float32Array(samples.length);
    for (const [i, sample] of samples.entries()) {
      const distance = depth(point.copy(sample).applyQuaternion(rotation).add(offset));
      if (distance !== undefined) result[i] = parked[i] - distance;
    }
    profiles[index] = result;
    return result;
  }
  return (sweep: number) => {
    const u = sweep * poses;
    const low = Math.floor(u);
    const a = profile(low);
    const b = profile(Math.ceil(u));
    for (let i = 0; i < lift.length; i++) lift[i] = MathUtils.lerp(a[i], b[i], u - low);
    orient(sweep);
    for (const { mesh, attr, vertices } of moving) {
      mesh.quaternion.copy(rotation);
      mesh.position.copy(offset);
      // Flex the blade to follow the glass and keep the arm fixed at its pin.
      for (let i = 0; i < vertices.length; i++) {
        const v = vertices[i];
        const adjustment = mesh === arm ? lift[sections / 2] * v.weight
          : MathUtils.lerp(lift[v.index], lift[v.index + 1], v.fraction);
        point.copy(v.rest).addScaledVector(normal, adjustment);
        attr.setXYZ(i, point.x, point.y, point.z);
      }
      attr.needsUpdate = true;
    }
  };
}

export function bindWipers(root: Group) {
  const pane = root.getObjectByName('Windshield_glass');
  if (!(pane instanceof Mesh)) return;
  const glass = new Mesh(pane.geometry, pane.material);
  const outer = linkage(root, glass, false);
  const inner = linkage(root, glass, true);
  if (!outer || !inner) return;
  let elapsed = 0;
  return {
    enabled: false,
    sweep: 0,
    step(seconds: number) {
      if (!this.enabled && !elapsed) return false;
      elapsed += seconds;
      if (elapsed >= cycle) elapsed = this.enabled ? elapsed % cycle : 0;
      this.sweep = .5 - .5 * Math.cos(2 * Math.PI * elapsed / cycle);
      outer(this.sweep);
      inner(this.sweep);
      return this.enabled || elapsed > 0;
    },
  };
}
