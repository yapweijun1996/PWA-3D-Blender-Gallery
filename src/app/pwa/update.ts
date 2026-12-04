/** Update coordinator: a new release is installed in the background and applied only on user click. */
export type UpdateState = 'unsupported' | 'current' | 'checking' | 'available' | 'applying' | 'failed';

let state: UpdateState = 'current';
let registration: ServiceWorkerRegistration | null = null;
let reloading = false;
const listeners = new Set<(s: UpdateState) => void>();

function set(s: UpdateState) {
  state = s;
  listeners.forEach((l) => l(s));
}
export const getUpdateState = () => state;
export function onUpdateState(l: (s: UpdateState) => void): () => void {
  listeners.add(l);
  return () => listeners.delete(l);
}

function track(reg: ServiceWorkerRegistration) {
  if (reg.waiting && navigator.serviceWorker.controller) set('available');
  reg.addEventListener('updatefound', () => {
    const sw = reg.installing;
    sw?.addEventListener('statechange', () => {
      if (sw.state === 'installed' && navigator.serviceWorker.controller) set('available');
    });
  });
}

export async function registerServiceWorker(base: string): Promise<void> {
  if (!('serviceWorker' in navigator) || !import.meta.env.PROD) {
    set('unsupported');
    return;
  }
  try {
    registration = await navigator.serviceWorker.register(`${base}sw.js`, { scope: base });
    track(registration);
    navigator.serviceWorker.addEventListener('controllerchange', () => {
      // One bounded reload, and only after the user asked for the update.
      if (state === 'applying' && !reloading) {
        reloading = true;
        location.reload();
      }
    });
  } catch {
    set('failed');
  }
}

export async function checkForUpdate(): Promise<void> {
  if (!registration) return;
  set('checking');
  try {
    await registration.update();
    // Give an installing worker a moment to finish; availability is reported via track().
    await new Promise((r) => setTimeout(r, 1500));
    if (registration.waiting && navigator.serviceWorker.controller) set('available');
    else if (state === 'checking') set('current');
  } catch {
    set('failed');
  }
}

export function applyUpdate(): void {
  if (!registration?.waiting) return;
  set('applying');
  registration.waiting.postMessage({ type: 'SKIP_WAITING' });
  // If activation never happens, recover instead of hanging.
  setTimeout(() => {
    if (state === 'applying' && !reloading) set('failed');
  }, 10000);
}
