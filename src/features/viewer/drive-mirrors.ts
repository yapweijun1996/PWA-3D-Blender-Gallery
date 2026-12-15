import {
  Float32BufferAttribute, Frustum, Group, Matrix4, Mesh, MeshBasicMaterial,
  PerspectiveCamera, Scene, Vector3, WebGLRenderer, WebGLRenderTarget,
} from 'three';

/** Rear-facing views on the actual silvered glass. The side panes ride on the door hinges. */
export function driveMirrors(root: Group, scene: Scene) {
  const panes: Array<{
    glass: Mesh; silver: Mesh['material']; target: WebGLRenderTarget; screen: MeshBasicMaterial;
    camera: PerspectiveCamera; center: Vector3; aim: Vector3;
  }> = [];
  const point = new Vector3();
  root.updateWorldMatrix(true, true);
  for (const [name, side] of [['Rearview_glass', 0], ['Mirror_pane_L', 1], ['Mirror_pane_R', -1]] as const) {
    const glass = root.getObjectByName(name);
    if (!(glass instanceof Mesh)) continue;
    const position = glass.geometry.getAttribute('position');
    const coords = new Float32Array(position.count * 2);
    glass.geometry.computeBoundingBox();
    const box = glass.geometry.boundingBox!;
    const center = box.getCenter(new Vector3());
    const size = box.getSize(new Vector3());
    // Looking forward from inside, vehicle +X appears on the left.
    for (let i = 0; i < position.count; i++) {
      point.fromBufferAttribute(position, i);
      coords[2 * i] = (box.max.x - point.x) / size.x;
      coords[2 * i + 1] = (point.y - box.min.y) / size.y;
    }
    glass.geometry.setAttribute('uv', new Float32BufferAttribute(coords, 2));
    // Match the wider glass and keep the rear view legible during a glance.
    const target = new WebGLRenderTarget(side ? 320 : 576, side ? 180 : 148);
    const screen = new MeshBasicMaterial({ map: target.texture, fog: false });
    const camera = new PerspectiveCamera(side ? 32 : 17, target.width / target.height, 0.06, 310);
    // Toe the wing mirrors out, keeping a sliver of the flank in view.
    const aim = center.clone().add(new Vector3(side * 0.36, side ? -0.14 : -0.042, -1));
    panes.push({ glass, silver: glass.material, target, screen, camera, center, aim });
  }
  const frustum = new Frustum();
  const matrix = new Matrix4();
  return {
    render(renderer: WebGLRenderer, view: PerspectiveCamera, enabled: boolean) {
      if (!enabled) {
        for (const pane of panes) pane.glass.material = pane.silver;
        return;
      }
      view.updateWorldMatrix(true, false);
      frustum.setFromProjectionMatrix(matrix.multiplyMatrices(view.projectionMatrix, view.matrixWorldInverse));
      const previous = renderer.getRenderTarget();
      // Hide all panes for the offscreen pass to prevent recursive feedback.
      for (const pane of panes) pane.glass.visible = false;
      try {
        for (const { glass, center, aim, camera, target } of panes) {
          glass.updateWorldMatrix(true, false);
          if (!frustum.intersectsObject(glass)) continue;
          camera.position.copy(center).applyMatrix4(glass.matrixWorld);
          camera.lookAt(point.copy(aim).applyMatrix4(glass.matrixWorld));
          renderer.setRenderTarget(target);
          renderer.render(scene, camera);
        }
      } finally {
        renderer.setRenderTarget(previous);
        for (const pane of panes) {
          pane.glass.visible = true;
          pane.glass.material = pane.screen;
        }
      }
    },
    dispose() {
      for (const pane of panes) {
        pane.glass.material = pane.silver;
        pane.screen.dispose();
        pane.target.dispose();
      }
    },
  };
}
