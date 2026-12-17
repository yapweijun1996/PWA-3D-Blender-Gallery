import { Group, Mesh } from 'three';
import type { Drive } from './drive';

interface Dial {
  input: 'kmh' | 'rpm';
  pivot: [number, number, number];
  rest: number;
  maximum: number;
  sweep: number;
}

// The drive simulator tracks wheel motion, not engine telemetry. Estimate
// engine speed with four smoothly blended ratios and low-speed clutch slip.
export function simulatedRpm(drive: Drive, idle: number) {
  const speed = Math.abs(drive.car.speed);
  const kmh = speed * 3.6;
  const upshift = (at: number) => {
    const t = Math.min(1, Math.max(0, (kmh - at) / 5));
    return t * t * (3 - 2 * t);
  };
  const ratio = drive.gear < 0 ? 10.9 : 11.8 - 5 * upshift(22) - 2.4 * upshift(44) - 1.2 * upshift(68);
  const powered = !drive.braking && drive.held.has(drive.gear < 0 ? 'reverse' : 'gas');
  const slip = powered ? 520 * Math.min(1, speed / 2) / (1 + kmh / 18) : 0;
  return Math.max(idle, (speed * 30 * ratio) / (Math.PI * drive.tyreRadius)) + slip;
}

/** Only independently exported needles specify a dial. Earlier cars keep their fixed faces. */
export function installMyviDials(root: Group) {
  const hands: { pivot: Group; dial: Dial; mesh: Mesh }[] = [];
  root.traverse((mesh) => {
    if (!(mesh instanceof Mesh)) return;
    const dial: Dial | undefined = mesh.userData.dial;
    if (!dial || !['kmh', 'rpm'].includes(dial.input) || !(dial.maximum > 0) ||
        !Array.isArray(dial.pivot) || dial.pivot.length !== 3 ||
        ![...dial.pivot, dial.rest, dial.maximum, dial.sweep].every(Number.isFinite)) return;
    const pivot = new Group();
    pivot.name = 'Myvi dial ' + dial.input;
    pivot.position.fromArray(dial.pivot);
    hands.push({ pivot, dial, mesh });
  });
  for (const { mesh, pivot } of hands) {
    mesh.parent!.add(pivot);
    pivot.attach(mesh);
  }
  return (drive: Drive) => {
    for (const { pivot, dial } of hands) {
      const value = !drive.active ? dial.rest :
        dial.input === 'rpm' ? simulatedRpm(drive, dial.rest) : Math.abs(drive.car.speed) * 3.6;
      const reading = Math.max(0, Math.min(dial.maximum, value));
      pivot.rotation.z = dial.sweep * (reading - dial.rest) / dial.maximum;
    }
  };
}
