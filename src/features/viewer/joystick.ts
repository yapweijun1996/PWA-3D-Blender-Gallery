/** One captured pointer drives movement. Other touches can still orbit the camera. */
export function addJoystick(host: HTMLElement, input: (x: number, z: number, fast: boolean) => void, signal: AbortSignal) {
  const pad = document.createElement('div');
  const thumb = document.createElement('span');
  pad.className = 'motion-stick';
  pad.setAttribute('aria-hidden', 'true');
  pad.append(thumb);
  host.append(pad);
  let pointer: number | undefined;
  const options = { signal };
  function drag(event: PointerEvent) {
    if (pointer !== event.pointerId) return;
    const rect = pad.getBoundingClientRect();
    const dx = event.clientX - rect.left - rect.width / 2;
    const dy = event.clientY - rect.top - rect.height / 2;
    const radius = rect.width * 0.33;
    const length = Math.hypot(dx, dy);
    const scale = radius / Math.max(length, radius);
    thumb.style.transform = `translate(${dx * scale}px, ${dy * scale}px)`;
    const fast = length >= radius * 0.9;
    pad.classList.toggle('running', fast);
    if (length < radius * 0.18) input(0, 0, false);
    else input(dx / length, -dy / length, fast);
  }
  function release() {
    if (pointer === undefined) return;
    const id = pointer;
    pointer = undefined;
    if (pad.hasPointerCapture(id)) pad.releasePointerCapture(id);
    thumb.style.transform = '';
    pad.classList.remove('running');
    input(0, 0, false);
  }
  pad.addEventListener('pointerdown', event => {
    if (pointer !== undefined || event.button !== 0) return;
    event.preventDefault();
    pointer = event.pointerId;
    pad.setPointerCapture(pointer);
    drag(event);
  }, options);
  pad.addEventListener('pointermove', drag, options);
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
    pad.addEventListener(type, event => { if (event.pointerId === pointer) release(); }, options);
  }
  signal.addEventListener('abort', () => pad.remove(), { once: true });
  return release;
}
