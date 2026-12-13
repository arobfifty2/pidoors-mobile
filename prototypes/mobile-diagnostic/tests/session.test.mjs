import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setTimeout as tick } from 'node:timers/promises';
import { LabError, Session } from '../src/session.ts';

const peer = { id: 'mock', name: 'PD-Lab', rssi: -52 };
class MockAdapter {
  value = 'READY';
  writes = [];
  links = 0;
  stops = 0;
  async scan(found, error) { this.found = found; this.error = error; }
  stopScan() { this.stops++; }
  async connect(id, dropped) { this.links++; this.drop = dropped; }
  disconnect() {}
  async read() { return this.value; }
  async write(op) {
    this.writes.push(op);
    this.value = op === 'HELLO' ? 'WORLD' : 'PONG';
  }
}

function setup(overrides = {}) {
  const a = new MockAdapter();
  const s = new Session(a, { scan: 100, connect: 100, exchange: 100, retry: [1, 1], ...overrides });
  return { a, s, state: s.snapshot };
}

test('scan deduplicates and ignores late results after cancellation', async () => {
  const { a, s, state } = setup();
  await s.scan();
  a.found(peer);
  a.found({ ...peer, rssi: -42 });
  s.stopScan();
  a.found({ ...peer, id: 'other' });
  assert.deepEqual(state().peers, [{ ...peer, rssi: -42 }]);
  assert.equal(state().phase, 'idle');
});

test('denied permissions show actionable error', async () => {
  const { a, s, state } = setup();
  a.scan = async () => { throw new LabError('Check Settings'); };
  await s.scan();
  assert.equal(state().error, 'Check Settings');
});

test('scan expires with useful guidance', async () => {
  const { s, state } = setup({ scan: 1 });
  await s.scan();
  await tick(15);
  assert.match(state().error, /No lab devices/);
});

test('initial read, both messages, read only and bounded history', async () => {
  const { a, s, state } = setup();
  await s.connect(peer);
  assert.equal(state().history[0].reply, 'READY');
  await s.exchange('HELLO');
  await s.exchange('PING');
  await s.exchange('READ');
  assert.deepEqual(state().history.map(x => x.reply), ['PONG', 'PONG', 'WORLD', 'READY']);
  assert.deepEqual(a.writes, ['HELLO', 'PING']);
  for (let n = 0; n < 10; n++) await s.exchange('READ');
  assert.equal(state().history.length, 8);
});

test('a write acknowledgement alone cannot pass the test', async () => {
  const { a, s, state } = setup();
  await s.connect(peer);
  a.write = async () => {};
  await s.exchange('HELLO');
  assert.equal(state().history[0].ok, false);
  assert.match(state().error, /Unexpected/);
});

test('double tap cannot overlap writes', async () => {
  const { a, s } = setup();
  await s.connect(peer);
  await Promise.all([s.exchange('HELLO'), s.exchange('PING')]);
  assert.deepEqual(a.writes, ['HELLO']);
});

test('drop recovers with a read and never replays the write', async () => {
  const { a, s, state } = setup();
  await s.connect(peer);
  await s.exchange('PING');
  const stale = a.drop;
  stale();
  await tick(20);
  stale();
  assert.equal(a.links, 2);
  assert.equal(state().phase, 'connected');
  assert.equal(state().history[0].op, 'READ');
  assert.deepEqual(a.writes, ['PING']);
});

test('failed retries are bounded', async () => {
  const { a, s, state } = setup();
  await s.connect(peer);
  a.connect = async () => { a.links++; throw new Error('offline'); };
  a.drop();
  await tick(40);
  assert.equal(a.links, 3);
  assert.equal(state().phase, 'offline');
});

test('background reset cancels scheduled recovery and clears ephemeral data', async () => {
  const { a, s, state } = setup();
  await s.connect(peer);
  a.drop();
  s.reset();
  await tick(15);
  assert.equal(a.links, 1);
  assert.equal(state().peer, undefined);
  assert.deepEqual(state().history, []);
});

test('stale read cannot affect a new session', async () => {
  const { a, s, state } = setup();
  await s.connect(peer);
  const read = Promise.withResolvers();
  a.read = () => read.promise;
  const op = s.exchange('READ');
  s.reset();
  read.resolve('WORLD');
  await op;
  assert.equal(state().phase, 'idle');
  assert.equal(state().history.length, 0);
});

test('timeout cancels the link and ignores a late write', async () => {
  const { a, s, state } = setup({ exchange: 1 });
  await s.connect(peer);
  const gate = Promise.withResolvers();
  a.write = () => gate.promise;
  const op = s.exchange('PING');
  await tick(15);
  gate.resolve();
  await op;
  assert.equal(state().phase, 'offline');
  assert.match(state().error, /timed out/);
  assert.equal(state().history.length, 1);
});

test('discovery failure does not send or expose raw native errors', async () => {
  const { a, s, state } = setup();
  a.connect = async () => { throw new Error('mock-internal-id'); };
  await s.connect(peer);
  await s.exchange('PING');
  assert.equal(state().phase, 'offline');
  assert.doesNotMatch(state().error, /mock-internal/);
  assert.deepEqual(a.writes, []);
});
