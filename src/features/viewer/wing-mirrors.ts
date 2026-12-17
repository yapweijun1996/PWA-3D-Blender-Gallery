import { Group, Mesh, Quaternion, Vector3 } from 'three';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';

// The exported glass stays metallic in standalone viewers. In the gallery
// the planar insert follows its own hinge and reflects the circuit or studio.
export function installWingMirrors(root: Group): (live: boolean) => void {
  const panes: Mesh[] = [];
  root.traverse((node) => {
    if (node instanceof Mesh && /^(Wing|Studio wing) mirror [RL]$/.test(node.material.name)) panes.push(node);
  });
  const coated: { pane: Mesh; mirror: Reflector }[] = [];
  const mirrors = panes.map((pane) => {
    const geometry = pane.geometry.clone();
    geometry.computeBoundingBox();
    const center = geometry.boundingBox!.getCenter(new Vector3());
    // Use the planar backing for reflection even with convex shading on the coated pane.
    if (!Array.isArray(pane.material) && pane.material.name.startsWith('Studio wing')) geometry.computeVertexNormals();
    const normal = new Vector3().fromBufferAttribute(geometry.getAttribute('normal'), 0).normalize();
    const rotation = new Quaternion().setFromUnitVectors(new Vector3(0, 0, 1), normal);
    geometry.translate(-center.x, -center.y, -center.z).applyQuaternion(rotation.clone().invert());
    const mirror = new Reflector(geometry, {
      color: 0xb3bec9, textureWidth: 384, textureHeight: 256, multisample: 0,
    });
    mirror.position.copy(center);
    mirror.quaternion.copy(rotation);
    if (!Array.isArray(pane.material)) {
      pane.material.visible = false;
      if (pane.material.name.startsWith('Studio wing')) coated.push({ pane, mirror });
    }
    pane.add(mirror);
    return mirror;
  });
  for (const mirror of mirrors) {
    const render = mirror.onBeforeRender.bind(mirror);
    mirror.onBeforeRender = (...args) => {
      const scene = args[1];
      const background = scene.background;
      // Exclude both mirrors from the nested pass to avoid recursive renders.
      for (const other of mirrors) other.visible = false;
      try {
        scene.background ??= scene.environment;
        render(...args);
      } finally {
        scene.background = background;
        for (const other of mirrors) other.visible = true;
      }
    };
  }
  // Close exterior views use the coated insert. Cabin and driving cameras
  // need the scene behind the vehicle. Older models keep their live inserts.
  function setLive(live: boolean) {
    for (const { pane, mirror } of coated) {
      mirror.visible = live;
      if (!Array.isArray(pane.material)) pane.material.visible = !live;
    }
  }
  setLive(false);
  return setLive;
}

export function disposeMirrorTarget(mesh: Mesh): void {
  if (mesh instanceof Reflector) mesh.getRenderTarget().dispose();
}
