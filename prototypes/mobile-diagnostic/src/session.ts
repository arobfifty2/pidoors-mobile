// Platform-neutral diagnostic contract. No native handles, credentials or persistence.
export type Peer = { id: string; name: string; rssi?: number };
export type Command = 'HELLO' | 'PING';
export type Operation = Command | 'READ';
export type Reply = 'READY' | 'WORLD' | 'PONG';
export interface Adapter {
  scan(found: (peer: Peer) => void, failed: (err: Error) => void): Promise<void>;
  stopScan(): void;
  connect(id: string, dropped: () => void): Promise<void>;
  disconnect(): void;
  read(): Promise<Reply>;
  write(command: Command): Promise<void>;
}
export const SERVICE = '7ae40001-b6ec-4afb-95ce-a287f25e9e35';
export const CHARACTERISTIC = '7ae40002-b6ec-4afb-95ce-a287f25e9e35';
export const EXPECTED = { HELLO: 'WORLD', PING: 'PONG' } as const;
type Phase = 'idle' | 'scanning' | 'connecting' | 'connected' | 'recovering' | 'offline';
export type Exchange = { op: Operation; reply: Reply; ms: number; ok: boolean };
export interface Snapshot {
  phase: Phase;
  peers: Peer[];
  peer?: Peer;
  error?: string;
  pending?: Operation;
  history: Exchange[];
  attempt: number;
}
const initial = (): Snapshot => ({ phase: 'idle', peers: [], history: [], attempt: 0 });
export class LabError extends Error {}
const message = (e: unknown, fallback: string) => e instanceof LabError ? e.message : fallback;
const defaults = { scan: 12000, connect: 12000, exchange: 6000, retry: [1000, 2500] };

export class Session {
  private state = initial();
  private version = 0;
  private timer?: ReturnType<typeof setTimeout>;
  private listeners = new Set<() => void>();
  private adapter: Adapter;
  private limits: typeof defaults;

  constructor(adapter: Adapter, limits = defaults) {
    this.adapter = adapter;
    this.limits = limits;
  }
  snapshot = () => this.state;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => { this.listeners.delete(listener); };
  };
  private set(change: Partial<Snapshot>) {
    this.state = { ...this.state, ...change };
    this.listeners.forEach(cb => cb());
  }
  private invalidate() {
    clearTimeout(this.timer);
    return ++this.version;
  }
  reset = () => {
    this.invalidate();
    this.adapter.stopScan();
    this.adapter.disconnect();
    this.state = initial();
    this.set({});
  };
  stopScan = (reason?: string) => {
    if (this.state.phase !== 'scanning') return;
    this.invalidate();
    this.adapter.stopScan();
    this.set({ phase: 'idle', error: reason || (this.state.peers.length ? undefined :
      'No lab devices found. Check that PD-Lab is advertising nearby, then scan again.') });
  };
  scan = async () => {
    this.reset();
    const v = this.version;
    this.set({ phase: 'scanning' });
    try {
      await this.adapter.scan(peer => {
        if (v !== this.version) return;
        const peers = this.state.peers.filter(p => p.id !== peer.id);
        this.set({ peers: [...peers, peer].slice(-12) });
      }, e => {
        if (v === this.version) this.stopScan(message(e, 'Scan interrupted. Check Bluetooth and retry.'));
      });
      if (v === this.version) this.timer = setTimeout(() => this.stopScan(), this.limits.scan);
    } catch (e) {
      if (v === this.version) this.stopScan(message(e, 'Scan failed. Check Bluetooth permissions.'));
    }
  };
  connect = async (peer: Peer, attempt = 0) => {
    const v = this.invalidate();
    this.adapter.stopScan();
    this.adapter.disconnect();
    this.set({ phase: 'connecting', peer, history: [], pending: undefined, attempt, error: undefined });
    const failed = (error: string, retry: boolean) => {
      if (v !== this.version) return;
      const ticket = this.invalidate();
      this.adapter.disconnect();
      const delay = this.limits.retry[attempt];
      if (retry && delay !== undefined) {
        this.set({ phase: 'recovering', pending: undefined, error, attempt: attempt + 1 });
        this.timer = setTimeout(() => {
          if (ticket === this.version) void this.connect(peer, attempt + 1);
        }, delay);
      } else {
        this.set({ phase: 'offline', error, pending: undefined });
      }
    };
    this.timer = setTimeout(() => failed('Connection timed out. Check the peripheral.', attempt > 0), this.limits.connect);
    try {
      await this.adapter.connect(peer.id, () =>
        failed('Connection lost. Check the Pi session timer and Bluetooth.', true));
      if (v !== this.version) return;
      clearTimeout(this.timer);
      this.set({ phase: 'connected' });
      await this.exchange('READ');
    } catch (e) {
      failed(message(e, 'Could not connect. Move closer, then retry.'), attempt > 0);
    }
  };
  exchange = async (op: Operation) => {
    if (this.state.phase !== 'connected' || this.state.pending) return;
    const v = this.version;
    const start = Date.now();
    this.set({ pending: op, error: undefined });
    const fail = (error: string) => {
      if (v !== this.version) return;
      this.invalidate();
      this.adapter.disconnect();
      this.set({ phase: 'offline', pending: undefined, error });
    };
    this.timer = setTimeout(() => fail('Response timed out. Reconnect and read before retrying.'), this.limits.exchange);
    try {
      if (op !== 'READ') await this.adapter.write(op);
      if (v !== this.version) return;
      const reply = await this.adapter.read();
      if (v !== this.version) return;
      clearTimeout(this.timer);
      const ok = op === 'READ' || reply === EXPECTED[op];
      const entry = { op, reply, ok, ms: Math.max(0, Date.now() - start) };
      this.set({ pending: undefined, history: [entry, ...this.state.history].slice(0, 8),
        error: ok ? undefined : 'Unexpected reply. Use one client and read again.' });
    } catch (e) {
      fail(message(e, 'Exchange interrupted. Reconnect and check the last value.'));
    }
  };
}
