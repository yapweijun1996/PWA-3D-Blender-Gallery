import type { Drive } from './drive';
import type { FetchHooks } from './loader';

/** MDS viewer states V01–V12. */
export type ViewerState =
  | 'poster'
  | 'fetching'
  | 'verifying'
  | 'decoding'
  | 'first-frame'
  | 'ready'
  | 'suspended'
  | 'context-lost'
  | 'error'
  | 'unsupported'
  | 'cancelled'
  | 'disposed';

export type ViewerErrorKind = 'network' | 'size' | 'integrity' | 'invalid' | 'unsupported-asset' | 'timeout' | 'bounds' | 'context' | 'generic';

export interface ViewerSnapshot {
  state: ViewerState;
  error?: ViewerErrorKind;
  /** Only set while fetching; total is the registry's decoded size, so units always match. */
  progress?: { received: number; total: number };
}

export const PANELS = ['FrontLeft', 'FrontRight', 'RearLeft', 'RearRight', 'Bonnet', 'Boot'] as const;
export type Panel = (typeof PANELS)[number];

export interface VehicleControls {
  drive?: Drive;
  panels: Panel[];
  isOpen(panel: Panel): boolean;
  setOpen(panel: Panel, value: boolean): void;
  cabin?: (inside: boolean) => void;
  toggleWheels?: () => boolean;
}

export interface MotionControls {
  readonly canMove: boolean;
  readonly labels: string[];
  readonly index: number;
  readonly playing: boolean;
  select(index: number): void;
  toggle(): void;
}

export interface ViewControls {
  readonly vehicle?: VehicleControls;
  readonly motion?: MotionControls;
  rotate(dTheta: number, dPhi: number): void;
  pan(fx: number, fy: number): void;
  zoom(factor: number): void;
  reset(): void;
  setEngaged(on: boolean): void;
}

export interface Engine<H> extends ViewControls {
  decode(buffer: ArrayBuffer): Promise<H>;
  /** Resolves once the first correct frame has been rendered. */
  present(handle: H): Promise<void>;
  disposeHandle(handle: H): void;
  suspend(): void;
  resume(): void;
  /** One bounded restore attempt. */
  restoreContext(): Promise<boolean>;
  destroy(): void;
}

export interface Deadlines {
  fetch: number;
  verify: number;
  decode: number;
  firstFrame: number;
  total: number;
}
/** Proposed deadlines from the MDS viewer contract; the earliest applicable limit wins. */
export const DEFAULT_DEADLINES: Deadlines = { fetch: 30_000, verify: 20_000, decode: 20_000, firstFrame: 5_000, total: 60_000 };

export interface SessionDeps<H> {
  supported: () => boolean;
  fetchAsset: (hooks: FetchHooks) => Promise<ArrayBuffer>;
  loadEngine: () => Promise<Engine<H>>;
  onChange: (s: ViewerSnapshot) => void;
  deadlines?: Partial<Deadlines>;
}

function classify(e: unknown): ViewerErrorKind {
  const err = e as { name?: string; code?: string };
  if (err?.name === 'BoundsError') return 'bounds';
  switch (err?.code) {
    case 'network': return 'network';
    case 'size': return 'size';
    case 'integrity': return 'integrity';
    case 'invalid': return 'invalid';
    case 'unsupported': return 'unsupported-asset';
    default: return 'generic';
  }
}

/**
 * Owns one viewer's lifecycle. Every async continuation checks a generation token, so results that arrive
 * after cancel / retry / dispose are discarded and their resources released. One session = at most one engine.
 */
export class ViewerSession<H> {
  private state: ViewerState = 'poster';
  private gen = 0;
  private disposed = false;
  private abort: AbortController | null = null;
  private engine: Engine<H> | null = null;
  private phaseTimer: ReturnType<typeof setTimeout> | undefined;
  private totalTimer: ReturnType<typeof setTimeout> | undefined;
  private readonly dl: Deadlines;

  constructor(private deps: SessionDeps<H>) {
    this.dl = { ...DEFAULT_DEADLINES, ...deps.deadlines };
  }

  getState(): ViewerState {
    return this.state;
  }
  /** Camera controls, available only while an engine exists. */
  get controls(): ViewControls | null {
    return this.state === 'ready' || this.state === 'suspended' ? this.engine : null;
  }

  private set(state: ViewerState, extra: Omit<ViewerSnapshot, 'state'> = {}) {
    this.state = state;
    this.deps.onChange({ state, ...extra });
  }

  private clearTimers() {
    clearTimeout(this.phaseTimer);
    clearTimeout(this.totalTimer);
  }

  private arm(gen: number, ms: number) {
    clearTimeout(this.phaseTimer);
    this.phaseTimer = setTimeout(() => this.fail(gen, 'timeout'), ms);
  }

  /** Abort in-flight work, stop timers and release the engine (canvas, renderer, GPU resources). */
  private cleanup() {
    this.abort?.abort();
    this.abort = null;
    this.clearTimers();
    this.engine?.destroy();
    this.engine = null;
  }

  private fail(gen: number, kind: ViewerErrorKind) {
    if (gen !== this.gen || this.disposed) return;
    this.cleanup();
    this.set('error', { error: kind });
  }

  /** Start (or restart after error/cancel) loading. A fresh generation is created every time. */
  start(): void {
    if (this.disposed) return;
    if (this.state !== 'poster' && this.state !== 'error' && this.state !== 'cancelled') return;
    if (!this.deps.supported()) {
      this.set('unsupported');
      return;
    }
    const gen = ++this.gen;
    this.abort = new AbortController();
    this.set('fetching');
    this.totalTimer = setTimeout(() => this.fail(gen, 'timeout'), this.dl.total);
    this.arm(gen, this.dl.fetch);
    void this.run(gen, this.abort.signal);
  }

  private async run(gen: number, signal: AbortSignal): Promise<void> {
    const alive = () => gen === this.gen && !this.disposed;
    try {
      const enginePromise = this.deps.loadEngine().then((engine) => {
        if (!alive()) {
          engine.destroy();
          throw Object.assign(new Error('stale'), { name: 'StaleError' });
        }
        this.engine = engine;
        return engine;
      });
      // Avoid an unhandled rejection if the fetch fails first.
      enginePromise.catch(() => undefined);
      const [buffer, engine] = await Promise.all([
        this.deps.fetchAsset({
          signal,
          onProgress: (received, total) => alive() && this.set('fetching', { progress: { received, total } }),
          onPhase: () => {
            if (!alive()) return;
            this.set('verifying');
            this.arm(gen, this.dl.verify);
          },
        }),
        enginePromise,
      ]);
      if (!alive()) return;

      this.set('decoding');
      this.arm(gen, this.dl.decode);
      const handle = await engine.decode(buffer);
      if (!alive()) {
        // Decoding cannot be aborted: discard the late result and release it right away.
        engine.disposeHandle(handle);
        return;
      }

      this.set('first-frame');
      this.arm(gen, this.dl.firstFrame);
      await engine.present(handle);
      if (!alive()) return;
      this.clearTimers();
      this.set('ready');
    } catch (e) {
      if (!alive() || (e as { name?: string })?.name === 'StaleError') return;
      this.fail(gen, classify(e));
    }
  }

  /** User cancel (or leaving the page): abort, discard late results, free everything. */
  cancel(): void {
    if (this.state !== 'fetching' && this.state !== 'verifying' && this.state !== 'decoding' && this.state !== 'first-frame') return;
    this.gen++;
    this.cleanup();
    this.set('cancelled');
  }

  suspend(): void {
    if (this.state !== 'ready') return;
    this.engine?.suspend();
    this.set('suspended');
  }

  resume(): void {
    if (this.state !== 'suspended') return;
    this.engine?.resume();
    this.set('ready');
  }

  /** WebGL context lost: exactly one bounded restore attempt, otherwise fall back to the poster with Retry. */
  contextLost(): void {
    if (this.state !== 'ready' && this.state !== 'suspended' && this.state !== 'first-frame') return;
    const gen = this.gen;
    const engine = this.engine;
    if (!engine) return;
    this.set('context-lost');
    void engine
      .restoreContext()
      .catch(() => false)
      .then((ok) => {
        if (gen !== this.gen || this.disposed || this.state !== 'context-lost') return;
        if (ok) {
          engine.resume();
          this.set('ready');
        } else {
          this.fail(gen, 'context');
        }
      });
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.gen++;
    this.cleanup();
    this.set('disposed');
  }
}
