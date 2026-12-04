/**
 * Update coordinator (pwa:versioned-update-button). A new release is detected from release.json (strict SemVer,
 * strictly newer) and/or a waiting service worker, and is applied ONLY after the user clicks. Never auto-reloads.
 */
import { compareSemver, parseSemver } from './semver';

export type UpdateState = 'unsupported' | 'idle' | 'checking' | 'current' | 'available' | 'applying' | 'failed';

export const APP_VERSION = __APP_VERSION__;
const AUTO_CHECK_MS = 10 * 60 * 1000;
const FETCH_TIMEOUT_MS = 8000;
const APPLY_TIMEOUT_MS = 10000;

let state: UpdateState = 'idle';
let remoteVersion: string | null = null;
let registration: ServiceWorkerRegistration | null = null;
let reloading = false;
let inFlight = false;
let lastAutoCheck = 0;
let base = '/';
const listeners = new Set<(s: UpdateState) => void>();

function set(s: UpdateState) {
  state = s;
  listeners.forEach((l) => l(s));
}
export const getUpdateState = () => state;
/** The newer version found by the last check, or null. */
export const getAvailableVersion = () => remoteVersion;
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

const swSupported = () => 'serviceWorker' in navigator && import.meta.env.PROD;
let listening = false;

/** Register (or re-register after a failure). Returns null when the worker cannot be registered. */
async function ensureRegistration(): Promise<ServiceWorkerRegistration | null> {
  if (registration) return registration;
  try {
    registration = await navigator.serviceWorker.register(`${base}sw.js`, { scope: base });
  } catch {
    return null;
  }
  track(registration);
  if (!listening) {
    listening = true;
    navigator.serviceWorker.addEventListener('controllerchange', () => {
      // One bounded reload, and only after the user asked for the update.
      if (state === 'applying' && !reloading) {
        reloading = true;
        location.reload();
      }
    });
  }
  return registration;
}

export async function registerServiceWorker(appBase: string): Promise<void> {
  base = appBase;
  if (!swSupported()) {
    set('unsupported');
    return;
  }
  if (!(await ensureRegistration())) {
    set('failed');
    return;
  }
  // Automatic checks: on load and when the tab becomes visible again, throttled to once per 10 minutes.
  void autoCheck();
  document.addEventListener('visibilitychange', () => document.visibilityState === 'visible' && void autoCheck());
}

async function autoCheck(): Promise<void> {
  if (Date.now() - lastAutoCheck < AUTO_CHECK_MS) return;
  lastAutoCheck = Date.now();
  await checkForUpdate();
}

/** Fetch release.json uncached with a timeout. Returns the version string, or throws. */
async function fetchRemoteVersion(): Promise<string> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), FETCH_TIMEOUT_MS);
  try {
    const res = await fetch(`${base}release.json?check=${Date.now()}`, { cache: 'no-store', signal: ctl.signal });
    if (!res.ok) throw new Error(`release.json ${res.status}`);
    const v = ((await res.json()) as { version?: unknown }).version;
    if (!parseSemver(v)) throw new Error('release.json: invalid version');
    return v as string;
  } finally {
    clearTimeout(timer);
  }
}

/** A click bypasses the throttle but never starts a second check while one is in flight. */
export async function checkForUpdate(): Promise<void> {
  if (!swSupported() || inFlight || state === 'applying') return;
  inFlight = true;
  set('checking');
  try {
    const reg = await ensureRegistration();
    if (!reg) throw new Error('service worker registration failed');
    const [v] = await Promise.all([fetchRemoteVersion(), reg.update()]);
    // Give an installing worker a moment to finish; availability is also reported via track().
    await new Promise((r) => setTimeout(r, 1500));
    const cmp = compareSemver(v, APP_VERSION);
    if (cmp === 1) remoteVersion = v;
    // Older or equal is never "available"; a waiting worker (same-version rebuild) still is.
    if ((cmp === 1 || reg.waiting) && navigator.serviceWorker.controller) set('available');
    else if (cmp === -1) set('failed');
    else set('current');
  } catch {
    set('failed');
  } finally {
    inFlight = false;
  }
}

/** Apply once: activate the waiting worker and reload after controllerchange; without a worker, reload once. */
export function applyUpdate(): void {
  if (state !== 'available' || reloading) return;
  set('applying');
  if (registration?.waiting) {
    registration.waiting.postMessage({ type: 'SKIP_WAITING' });
    // If activation never happens, recover instead of leaving a dead button.
    setTimeout(() => {
      if (state === 'applying' && !reloading) set('failed');
    }, APPLY_TIMEOUT_MS);
  } else {
    reloading = true;
    location.reload();
  }
}
