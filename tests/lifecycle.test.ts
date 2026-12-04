import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ViewerSession, type Engine, type ViewerSnapshot } from '../src/features/viewer/lifecycle';
import { AssetError } from '../src/features/viewer/loader';

type H = { id: number };
interface Fake extends Engine<H> {
  destroyed: boolean;
  disposed: H[];
  calls: string[];
}
function fakeEngine(over: Partial<Engine<H>> = {}): Fake {
  const e: Fake = {
    destroyed: false,
    disposed: [],
    calls: [],
    decode: async () => ({ id: 1 }),
    present: async () => undefined,
    disposeHandle(h) { e.disposed.push(h); },
    suspend() { e.calls.push('suspend'); },
    resume() { e.calls.push('resume'); },
    restoreContext: async () => true,
    destroy() { e.destroyed = true; },
    rotate() {}, pan() {}, zoom() {}, reset() {}, setEngaged() {},
    ...over,
  };
  return e;
}
const deferred = <T>() => {
  let resolve!: (v: T) => void, reject!: (e: unknown) => void;
  const promise = new Promise<T>((res, rej) => { resolve = res; reject = rej; });
  return { promise, resolve, reject };
};
const buf = new ArrayBuffer(8);
const flush = () => new Promise((r) => setTimeout(r, 0));

function make(opts: { engine?: Fake; fetchAsset?: () => Promise<ArrayBuffer>; supported?: boolean; loadEngine?: () => Promise<Fake> } = {}) {
  const engine = opts.engine ?? fakeEngine();
  const states: ViewerSnapshot[] = [];
  const session = new ViewerSession<H>({
    supported: () => opts.supported ?? true,
    fetchAsset: async (hooks) => {
      hooks.onProgress?.(4, 8);
      hooks.onPhase?.('verifying');
      return opts.fetchAsset ? opts.fetchAsset() : buf;
    },
    loadEngine: opts.loadEngine ?? (async () => engine),
    onChange: (s) => states.push(s),
  });
  return { session, engine, states, names: () => states.map((s) => s.state) };
}

describe('ViewerSession', () => {
  it('walks poster -> fetching -> verifying -> decoding -> first-frame -> ready', async () => {
    const { session, names } = make();
    expect(session.getState()).toBe('poster');
    session.start();
    await flush();
    expect(names()).toEqual(['fetching', 'fetching', 'verifying', 'decoding', 'first-frame', 'ready']);
    expect(session.controls).not.toBeNull();
  });

  it('reports unsupported without loading anything', async () => {
    const loadEngine = vi.fn();
    const { session } = make({ supported: false, loadEngine: loadEngine as never });
    session.start();
    expect(session.getState()).toBe('unsupported');
    expect(loadEngine).not.toHaveBeenCalled();
  });

  it('cancel aborts, frees the engine and discards a late decode result', async () => {
    const d = deferred<H>();
    const engine = fakeEngine({ decode: () => d.promise });
    const { session } = make({ engine });
    session.start();
    await flush();
    expect(session.getState()).toBe('decoding');
    session.cancel();
    expect(session.getState()).toBe('cancelled');
    expect(engine.destroyed).toBe(true);
    d.resolve({ id: 99 });
    await flush();
    expect(session.getState()).toBe('cancelled'); // late result never becomes ready
    expect(engine.disposed).toEqual([{ id: 99 }]); // and was released immediately
  });

  it('retry after cancel starts a fresh generation and ignores the old one', async () => {
    const first = deferred<H>();
    let n = 0;
    const engines: Fake[] = [];
    const { session } = make({
      loadEngine: async () => {
        const e = fakeEngine({ decode: n++ === 0 ? () => first.promise : async () => ({ id: 2 }) });
        engines.push(e);
        return e;
      },
    });
    session.start();
    await flush();
    session.cancel();
    session.start();
    await flush();
    expect(session.getState()).toBe('ready');
    first.resolve({ id: 1 }); // stale A result arrives after B is ready
    await flush();
    expect(session.getState()).toBe('ready');
    expect(engines[0]!.destroyed).toBe(true);
    expect(engines[1]!.destroyed).toBe(false);
  });

  it.each([
    ['integrity', 'integrity'],
    ['network', 'network'],
    ['size', 'size'],
    ['invalid', 'invalid'],
    ['unsupported', 'unsupported-asset'],
  ] as const)('maps asset error %s to %s and keeps the poster path (error state, engine freed)', async (code, kind) => {
    const engine = fakeEngine();
    const { session, states } = make({ engine, fetchAsset: async () => { throw new AssetError(code, 'x'); } });
    session.start();
    await flush();
    expect(session.getState()).toBe('error');
    expect(states.at(-1)?.error).toBe(kind);
    expect(engine.destroyed).toBe(true);
    expect(session.controls).toBeNull();
  });

  it('maps degenerate bounds to a bounds error', async () => {
    const { session, states } = make({ engine: fakeEngine({ decode: async () => { throw Object.assign(new Error('b'), { name: 'BoundsError' }); } }) });
    session.start();
    await flush();
    expect(states.at(-1)).toMatchObject({ state: 'error', error: 'bounds' });
  });

  it('retry after an error starts a new run', async () => {
    let fail = true;
    const { session } = make({ fetchAsset: async () => { if (fail) throw new AssetError('network', 'x'); return buf; } });
    session.start();
    await flush();
    expect(session.getState()).toBe('error');
    fail = false;
    session.start();
    await flush();
    expect(session.getState()).toBe('ready');
  });

  it('suspends and resumes only from ready', async () => {
    const { session, engine } = make();
    session.suspend();
    expect(session.getState()).toBe('poster');
    session.start();
    await flush();
    session.suspend();
    expect(session.getState()).toBe('suspended');
    session.resume();
    expect(session.getState()).toBe('ready');
    expect(engine.calls).toEqual(['suspend', 'resume']);
  });

  it('context loss: one restore attempt, success returns to ready', async () => {
    const restoreContext = vi.fn(async () => true);
    const { session } = make({ engine: fakeEngine({ restoreContext }) });
    session.start();
    await flush();
    session.contextLost();
    expect(session.getState()).toBe('context-lost');
    await flush();
    expect(session.getState()).toBe('ready');
    expect(restoreContext).toHaveBeenCalledTimes(1);
  });

  it('context loss: failed restore falls back to error and frees the engine', async () => {
    const engine = fakeEngine({ restoreContext: async () => false });
    const { session, states } = make({ engine });
    session.start();
    await flush();
    session.contextLost();
    await flush();
    expect(states.at(-1)).toMatchObject({ state: 'error', error: 'context' });
    expect(engine.destroyed).toBe(true);
  });

  it('dispose frees everything and later async results are ignored', async () => {
    const d = deferred<ArrayBuffer>();
    const engine = fakeEngine();
    const { session } = make({ engine, fetchAsset: () => d.promise });
    session.start();
    await flush();
    session.dispose();
    expect(session.getState()).toBe('disposed');
    expect(engine.destroyed).toBe(true);
    d.resolve(buf);
    await flush();
    expect(session.getState()).toBe('disposed');
    session.start();
    expect(session.getState()).toBe('disposed');
  });

  it('an engine that finishes loading after cancel is destroyed (no leak)', async () => {
    const d = deferred<Fake>();
    const late = fakeEngine();
    const { session } = make({ loadEngine: () => d.promise, fetchAsset: () => new Promise(() => undefined) });
    session.start();
    await flush();
    session.cancel();
    d.resolve(late);
    await flush();
    expect(late.destroyed).toBe(true);
  });
});

describe('deadlines', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('fetch deadline -> timeout error and cleanup', async () => {
    const engine = fakeEngine();
    const states: ViewerSnapshot[] = [];
    const session = new ViewerSession<H>({
      supported: () => true,
      fetchAsset: () => new Promise(() => undefined),
      loadEngine: async () => engine,
      onChange: (s) => states.push(s),
      deadlines: { fetch: 1000 },
    });
    session.start();
    await vi.advanceTimersByTimeAsync(1001);
    expect(states.at(-1)).toMatchObject({ state: 'error', error: 'timeout' });
    expect(engine.destroyed).toBe(true);
  });

  it('first-frame deadline fires when present never resolves', async () => {
    const states: ViewerSnapshot[] = [];
    const session = new ViewerSession<H>({
      supported: () => true,
      fetchAsset: async () => buf,
      loadEngine: async () => fakeEngine({ present: () => new Promise(() => undefined) }),
      onChange: (s) => states.push(s),
      deadlines: { firstFrame: 500 },
    });
    session.start();
    await vi.advanceTimersByTimeAsync(10);
    expect(states.at(-1)?.state).toBe('first-frame');
    await vi.advanceTimersByTimeAsync(501);
    expect(states.at(-1)).toMatchObject({ state: 'error', error: 'timeout' });
  });
});
