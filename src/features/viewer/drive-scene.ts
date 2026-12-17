import {
  AdditiveBlending,
  NormalBlending,
  Box3,
  Color,
  Fog,
  Group,
  MathUtils,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  PerspectiveCamera,
  PlaneGeometry,
  Scene,
  Sprite,
  SpriteMaterial,
  Vector3,
} from 'three';
import { showroomFinish } from './showroom-finish';
import { driveMirrors } from './drive-mirrors';
import { circuit, paintTexture } from './circuit';
import { Drive, type Light } from './drive';
import { myviDisplay, myviLights, type myviRig, myviUprights } from './myvi-setup';
import { installMyviDials } from './myvi-dials';
import { installWingMirrors } from './wing-mirrors';

type Circuit = Light | 'reverse';

function odometer(root: Group) {
  const digits = root.getObjectByName('Odometer_digits');
  if (!digits) return;
  const map = paintTexture(256, () => {});
  const ctx = map.image?.getContext('2d');
  if (!ctx) return;
  digits.visible = false;
  const display = new Mesh(new PlaneGeometry(0.048, 0.010), new MeshBasicMaterial({ map }));
  display.rotation.y = Math.PI;
  display.position.copy(digits.position);
  root.add(display);
  ctx.canvas.height = 64;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = 'bold 52px monospace';
  const shade = ctx.createLinearGradient(0, 0, 0, 64);
  shade.addColorStop(0, '#000a');
  shade.addColorStop(0.36, '#0000');
  shade.addColorStop(0.68, '#0000');
  shade.addColorStop(1, '#000a');
  let last = '';
  return (metres: number, lit: boolean) => {
    // Five kilometre drums and a contrasting drum for tenths, starting at 01985.0.
    const drums = String(19850 + Math.floor(metres / 100)).padStart(6, '0').slice(-6);
    if (last === drums + lit) return;
    last = drums + lit;
    const ink = lit ? '#ffd182' : '#eee6d3';
    ctx.fillStyle = '#08090a';
    ctx.fillRect(0, 0, 256, 64);
    for (let i = 0; i < drums.length; i++) {
      const x = 23 + i * 42;
      ctx.fillStyle = i === 5 ? ink : '#242628';
      ctx.fillRect(x - 19, 0, 38, 64);
      ctx.fillStyle = i === 5 ? '#201b14' : ink;
      ctx.fillText(drums[i], x, 35);
    }
    ctx.fillStyle = shade;
    ctx.fillRect(0, 0, 256, 64);
    map.needsUpdate = true;
  };
}

function lamps(root: Group) {
  const counter = odometer(root);
  const fuel = root.getObjectByName('Fuel_needle');
  const coolant = root.getObjectByName('Temperature_needle');
  const emitters: Array<{ key: Circuit; material: MeshStandardMaterial; dash?: boolean }> = [];
  const print = new Set<MeshStandardMaterial>();
  const speed = root.getObjectByName('Speed_needle');
  const tach = root.getObjectByName('Tach_needle');
  root.traverse((m) => {
    if (!(m instanceof Mesh) || !(m.material instanceof MeshStandardMaterial)) return;
    const mat = m.material.name;
    if (['Warm instrument print', 'Needle', 'Redline'].includes(mat)) {
      m.material.emissive.copy(m.material.color);
      if (mat === 'Warm instrument print') m.material.emissive.setHex(0xffaf48);
      print.add(m.material);
      return;
    }
    if (m.name.startsWith('Tell_')) {
      const key = m.name.slice(5) as Light;
      const material = m.material.clone();
      material.emissive.setHex(key === 'head' ? 0x398fff : key === 'fog' ? 0xffa62e : 0x28f068);
      m.material = material;
      emitters.push({ key, material, dash: true });
      return;
    }
    let key: Circuit;
    const crest = mat === 'Saga crest enamel';
    if (crest || /headlamp_and_indicator_lens/.test(m.name) || mat.startsWith('Lamp bulb glass')) key = 'head';
    else if (m.name.startsWith('Fog_lamp')) key = 'fog';
    else if (mat === 'Ruby lens') key = 'stop';
    else if (mat === 'Clear corner reflector' && m.name.startsWith('Rear_lens')) key = 'reverse';
    else if (mat === 'Tangerine lens' || mat === 'Plain Tangerine lens' || /^(Left|Right) indicator/.test(mat)) {
      key = new Box3().setFromObject(m).getCenter(new Vector3()).x > 0 ? 'left' : 'right';
    } else return;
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
    // The early Saga badge shares the headlight switch and shines through gold enamel.
    if (crest) material.emissive.copy(material.color);
    m.material = material;
    emitters.push({ key, material });
  });
  const glow = paintTexture(128, (c) => {
    const g = c.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, '#fff');
    g.addColorStop(0.28, '#ffffff69');
    g.addColorStop(1, '#ffffff00');
    c.fillStyle = g;
    c.fillRect(0, 0, 128, 128);
  });
  // A tapered footprint on the road, broad and dim at the far end.
  const beam = paintTexture(256, (c) => {
    for (let y = 0; y < 256; y++) {
      const t = y / 256;
      const radius = 25 + 102 * t;
      const g = c.createLinearGradient(128 - radius, 0, 128 + radius, 0);
      g.addColorStop(0, '#ffffff00');
      g.addColorStop(0.5, '#fff');
      g.addColorStop(1, '#ffffff00');
      c.globalAlpha = Math.min(1, t * 12) * (1 - t) ** 1.5;
      c.fillStyle = g;
      c.fillRect(0, y, 256, 1);
    }
  });
  const logo = paintTexture(256, (c) => {
    c.drawImage(glow.image, 0, 0, 256, 256);
    c.strokeStyle = '#fff';
    c.lineWidth = 3;
    c.beginPath();
    c.arc(128, 128, 84, 0, 2 * Math.PI);
    c.stroke();
    c.textAlign = 'center';
    c.fillStyle = '#fff';
    c.font = 'italic bold 48px sans-serif';
    c.fillText('SAGA', 128, 136);
    c.font = 'bold 20px sans-serif';
    c.fillText('1 9 8 5', 128, 164);
  });
  const effects: Array<{ key: Circuit; object: Sprite | Mesh; hinge?: Group }> = [];
  for (const s of [1, -1]) {
    const turn = s > 0 ? 'left' : 'right';
    for (const [key, x, y, z, size, color] of [
      ['head', 0.53, 0.632, 2.025, 0.83, 0xfff2c7],
      ['fog', 0.315, 0.35, 2.14, 0.44, 0xffbb44],
      ['stop', 0.52, 0.73, -2.12, 0.73, 0xff1a0a],
      [turn, 0.55, 0.41, 2.14, 0.48, 0xff8900],
      [turn, 0.7, 0.73, -2.1, 0.48, 0xff8900],
      ['reverse', 0.35, 0.73, -2.12, 0.32, 0xffffff],
    ] as const) {
      const sprite = new Sprite(
        new SpriteMaterial({
          map: glow, color, blending: AdditiveBlending, depthWrite: false, depthTest: false,
        }),
      );
      sprite.position.set(x * s, y, z);
      sprite.scale.set(size, size * 0.82, 1);
      // A flare belongs to the lens image. Depth testing its flat quad
      // cuts through the bumper. Fade it out as the lamp turns away.
      const eye = new Vector3();
      sprite.renderOrder = 1;
      sprite.onBeforeRender = (_renderer, _scene, camera) => {
        root.worldToLocal(eye.setFromMatrixPosition(camera.matrixWorld));
        const facing = Math.sign(z) * eye.sub(sprite.position).normalize().z;
        // Leave the moulded lens visible around the bright bulb.
        const strength = key === 'head' ? 0.39 : key === 'stop' ? 0.59 : 0.8;
        sprite.material.opacity = strength * MathUtils.smoothstep(facing, 0.08, 0.65);
      };
      root.add(sprite);
      effects.push({ key, object: sprite });
    }
    for (const [key, x, z, width, length, color] of [
      ['head', 0.83, 8.1, 5.8, 12.2, 0xffefc4],
      ['fog', 0.95, 4.1, 4.8, 4.2, 0xffbb4d],
      ['stop', 0.54, -2.38, 1.3, 1.3, 0xf8351c],
      ['reverse', 0.38, -3.1, 1.85, 2.6, 0xfff9de],
      [turn, 0.84, 2.36, 0.96, 1.3, 0xff7800],
      [turn, 0.81, -2.35, 0.97, 1.2, 0xff7800],
      ['welcome', 1.43, 0.1, 1.04, 1.04, 0xffedbb],
      ['welcome', 1.4, -0.86, 0.84, 0.84, 0xffedbb],
    ] as const) {
      const welcome = key === 'welcome';
      const plane = new Mesh(
        new PlaneGeometry(width, length),
        new MeshBasicMaterial({
          map: welcome ? logo : key === 'head' || key === 'fog' ? beam : glow,
          color,
          transparent: true,
          opacity: welcome ? 0.95 : 0.52,
          blending: welcome ? NormalBlending : AdditiveBlending,
          depthWrite: false,
        }),
      );
      plane.rotation.x = -Math.PI / 2;
      if (welcome) plane.rotation.z = (s * Math.PI) / 2;
      plane.position.set(s * x, 0.003, z);
      root.add(plane);
      const name = (z > 0 ? 'Front' : 'Rear') + (s > 0 ? 'Left' : 'Right') + 'Hinge';
      effects.push({ key, object: plane, hinge: welcome ? (root.getObjectByName(name) as Group) : undefined });
    }
  }
  return (drive: Drive) => {
    const lit = (key: Circuit) => {
      if (key === 'reverse') return drive.car.speed < 0;
      if (key === 'stop') return drive.braking;
      if (key === 'left' || key === 'right')
        return drive.flash < 0.45 && (drive.lights.has(key) || drive.lights.has('hazard'));
      return drive.lights.has(key);
    };
    // Both dial faces cover 240 degrees. Local +Z rotation appears
    // clockwise from the driver seat, looking towards the windscreen.
    counter?.(drive.car.metres, lit('head'));
    if (fuel) fuel.rotation.z = (0.5 - drive.car.fuel) * 1.92;
    if (coolant) coolant.rotation.z = (0.5 - drive.car.coolant) * 1.92;
    const sweep = Math.PI * 4 / 3;
    if (speed) speed.rotation.z = sweep * Math.min(1, Math.abs(drive.car.speed) / 50);
    if (tach) tach.rotation.z = drive.active ? sweep * Math.min(1, drive.car.rpm / 8000) : 0;
    for (const material of print) material.emissiveIntensity = lit('head') ? 1.45 : 0;
    for (const { key, material, dash } of emitters) {
      if (dash) {
        material.emissiveIntensity = lit(key) ? 2 : 0;
        continue;
      }
      material.emissiveIntensity = lit(key)
        ? key === 'head'
          ? 3
          : 1.65
        : key === 'stop' && lit('head')
          ? 0.29
          : 0;
    }
    for (const { key, object, hinge } of effects) {
      object.visible = lit(key) && (!hinge || Math.abs(hinge.quaternion.y) > 0.09);
    }
  };
}

export function driveScene(
  root: Group, scene: Scene, drive: Drive, cabin: PerspectiveCamera, myvi?: ReturnType<typeof myviRig>,
) {
  const updateLights = myvi ? myviLights(root) : lamps(root);
  const updateDisplay = myvi ? myviDisplay(root) : undefined;
  const updateDials = myvi ? installMyviDials(root) : undefined;
  const mirrors = myvi ? undefined : driveMirrors(root, scene);
  const liveWingMirrors = myvi ? installWingMirrors(root) : undefined;
  const finish = showroomFinish(root);
  const wheels = myvi?.wheels ?? root.children.filter((o) => o.name.startsWith('Sport_wheel_'));
  const uprights = myvi ? myviUprights(root, wheels) : undefined;
  const column = new Group();
  if (myvi) column.position.set(-0.348, 0.854, 0.371);
  else column.position.set(-0.334, 0.826, 0.287);
  const axis = new Vector3(0, 0.39, -1).normalize();
  root.add(column);
  if (myvi) {
    const pieces: Mesh[] = [];
    root.traverse((item) => {
      if (item instanceof Mesh && item.userData.vehiclePart === 'steering') pieces.push(item);
    });
    for (const piece of pieces) column.attach(piece);
  } else {
    for (const item of [...root.children]) {
      if (/^(Steering_(rim|spoke|crest)|Horn_(pad|logo))/.test(item.name)) column.attach(item);
    }
  }
  const selector = root.getObjectByName('Gear_selector');
  const folds = root.children.filter(o => o.name.startsWith('Shift_gaiter')).sort((a, b) => a.name.localeCompare(b.name));
  const consoleView = new PerspectiveCamera(41, 1, 0.01, 350);
  consoleView.position.set(-0.035, 0.985, 0.047);
  consoleView.lookAt(0, 0.592, 0.233);
  root.add(consoleView);
  const camera = new PerspectiveCamera(49, 1, 0.04, 350);
  const driver = cabin.clone();
  if (myvi) {
    driver.position.set(-0.314, 1.147, -0.085);
    driver.far = 350;
  } else driver.position.set(-0.303, 1.14, -0.083);
  driver.fov = 78;
  root.add(driver);
  const shade = paintTexture(128, (c) => {
    const g = c.createRadialGradient(64, 64, 0, 64, 64, 63);
    g.addColorStop(0, '#050810e6');
    g.addColorStop(0.57, '#050810aa');
    g.addColorStop(1, '#05081000');
    c.fillStyle = g;
    c.fillRect(0, 0, 128, 128);
  });
  const shadow = new Mesh(
    new PlaneGeometry(3.6, 6.6),
    new MeshBasicMaterial({ map: shade, transparent: true, depthWrite: false }),
  );
  shadow.position.set(myvi ? 0 : 0.26, -0.004, myvi ? 0 : 0.15);
  shadow.rotation.x = -Math.PI / 2;
  root.add(shadow);
  const target = new Vector3();
  let course: ReturnType<typeof circuit> | undefined;
  const fog = new Fog(0xd4e6eb, 50, 224);
  const overcast = new Color(0x8299ab);
  const rainFog = new Fog(0xa9bac8, 16, 90);
  const nightFog = new Fog(0x18243f, 15, 138);
  const wetNightFog = new Fog(0x142035, 10, 78);
  const studio = new Color(0x202937);
  return {
    reflect(renderer: Parameters<ReturnType<typeof driveMirrors>['render']>[0], eye: PerspectiveCamera, inside: boolean) {
      mirrors?.render(renderer, eye, inside);
      liveWingMirrors?.(inside || drive.active);
    },
    render(aspect: number, height = 900) {
      const car = drive.car;
      root.position.set(car.x, 0, car.z);
      root.rotation.y = car.yaw;
      for (const wheel of wheels) {
        // The inspection mixer owns Myvi axles while the car is parked.
        if (myvi && !drive.active && !course?.group.parent) continue;
        const front = myvi ? wheel.name.startsWith('Front') : wheel.name.includes('_front_');
        const steering = front
          ? Math.atan2(drive.wheelbase * Math.tan(car.steer), drive.wheelbase - wheel.position.x * Math.tan(car.steer))
          : 0;
        // The outside tyre covers a longer path than the inside tyre.
        const roll = car.roll - wheel.position.x * car.yaw / drive.tyreRadius;
        wheel.rotation.set(roll, steering, 0, 'YXZ');
        const upright = uprights?.get(wheel.name);
        if (upright) upright.rotation.y = steering;
      }
      column.quaternion.setFromAxisAngle(axis, car.steer * 7);
      if (selector) {
        const { lane, stroke } = drive.lever;
        selector.rotation.set(0.22 * stroke, 0, -0.19 * lane, 'ZXY');
        // The base is clamped. Each higher pleat follows more of the shaft.
        folds.forEach((fold, i) => {
          fold.position.set(0.0019 * i * lane, 0, 0.0022 * i * stroke);
        });
      }
      shadow.visible = drive.active;
      finish.show(!drive.active);
      updateLights(drive);
      updateDials?.(drive);
      updateDisplay?.(drive);
      if (!drive.active) {
        if (course?.group.parent) {
          course.group.removeFromParent();
          scene.fog = null;
        }
        scene.background = drive.wipers?.rain || drive.lights.size ? studio : null;
        return;
      }
      if (!course) course = circuit(myvi ? 'MYVI   /   2017' : undefined);
      if (!course.group.parent) scene.add(course.group);
      course.lighting(drive.night);
      const wet = drive.wipers?.rain;
      scene.background = drive.night ? course.nightSky : wet ? overcast : course.sky;
      scene.fog = drive.night ? (wet ? wetNightFog : nightFog) : wet ? rainFog : fog;
      if (selector && drive.inspectShift) {
        consoleView.aspect = aspect;
        consoleView.fov = Math.max(41, 2 * Math.atan(0.31 / aspect) * 180 / Math.PI);
        consoleView.updateProjectionMatrix();
        return consoleView;
      }
      const view = drive.camera === 'cabin' ? driver : camera;
      if (view !== driver) {
        const side = drive.camera === 'side';
        const zoom = Math.max(1, Math.min(1.68, (side ? 1.55 : 1.03) / aspect));
        camera.position
          .set(side ? 5.8 * zoom : 0, side ? 1.6 : 2.34, side ? 3.95 * zoom : -6.1 * zoom)
          .applyQuaternion(root.quaternion)
          .add(root.position);
        target
          .set(0, side ? 0.69 : 0.58, side ? 0 : 1.6)
          .applyQuaternion(root.quaternion)
          .add(root.position);
        camera.lookAt(target);
      }
      // Leave room above the rear-view mirror for the controls on short displays.
      const pitch = MathUtils.lerp(0.034, -0.105, MathUtils.smoothstep(height, 415, 620));
      driver.rotation.set(pitch + drive.pitch, Math.PI + drive.glance, 0, 'YXZ');
      view.aspect = aspect;
      view.updateProjectionMatrix();
      return view;
    },
    dispose() {
      mirrors?.dispose();
      finish.dispose();
      if (!course) return;
      course.group.removeFromParent();
      course.sky.dispose();
      course.nightSky.dispose();
      for (const m of course.group.children)
        if (m instanceof Mesh) {
          m.geometry.dispose();
          m.material.map?.dispose();
          m.material.dispose();
          if ('dispose' in m) (m as import('three').InstancedMesh).dispose();
        }
    },
  };
}
