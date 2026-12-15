import type { Drive } from './drive';

/** Created only by a user gesture. A four-stroke inline four fires twice per revolution. */
export function engineAudio(drive: Drive) {
  const audio = new AudioContext();
  const volume = audio.createGain();
  volume.gain.value = 0;
  volume.connect(audio.destination);
  const motor = audio.createOscillator();
  const voice = new Float32Array([0, 0.52, 0.42, 0.21, 0.08, 0.11, 0.05, 0.025, 0.035]);
  motor.setPeriodicWave(audio.createPeriodicWave(new Float32Array(voice.length), voice));
  const filter = audio.createBiquadFilter();
  filter.type = 'lowpass';
  motor.connect(filter).connect(volume);
  motor.start();
  let previous = drive.gear;

  function shift(now: number) {
    // Short damped mechanical knock, with a brief drop in engine level.
    const click = audio.createOscillator();
    const envelope = audio.createGain();
    click.type = 'triangle';
    click.frequency.setValueAtTime(390, now);
    click.frequency.exponentialRampToValueAtTime(72, now + 0.085);
    envelope.gain.setValueAtTime(0, now);
    envelope.gain.linearRampToValueAtTime(0.13, now + 0.005);
    envelope.gain.exponentialRampToValueAtTime(0.0001, now + 0.12);
    click.connect(envelope).connect(audio.destination);
    click.start(now);
    click.stop(now + 0.13);
  }

  let cutUntil = 0;
  function update() {
    const now = audio.currentTime;
    const load = !drive.braking && (drive.held.has('gas') || drive.held.has('reverse'));
    const rpm = drive.car.rpm;
    if (drive.gear && drive.gear !== previous) {
      shift(now);
      cutUntil = now + 0.09;
    }
    previous = drive.gear;
    motor.frequency.setTargetAtTime(rpm / 30, now, 0.035);
    filter.frequency.setTargetAtTime((load ? 460 : 175) + rpm * 0.13, now, 0.06);
    volume.gain.cancelScheduledValues(now);
    volume.gain.setTargetAtTime(now < cutUntil ? 0.025 : load ? 0.17 : 0.085, now, 0.025);
    if (now < cutUntil) volume.gain.setTargetAtTime(load ? 0.17 : 0.085, cutUntil, 0.05);
  }
  drive.onEngine = update;
  update();
  return {
    ready: audio.resume(),
    close() {
      drive.onEngine = undefined;
      motor.stop();
      void audio.close();
    },
  };
}
