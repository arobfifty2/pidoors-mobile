import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createSimulator } from '../src/management.ts';
import { Session } from '../src/session.ts';

function fresh() {
  const s = createSimulator().simulation;
  s.reset();
  return s;
}

test('invitations never accept arbitrary profiles, stale or duplicate enrollment', () => {
  const s = fresh();
  for (const id of ['visit', 'unknown', '', null]) assert.throws(() => s.begin(id));
  assert.throws(() => s.issue());
  assert.throws(() => s.cancel());
  s.begin('research');
  assert.throws(() => s.begin('team'));
  s.issue();
  assert.equal(s.snapshot().current.holder, 'Jordan Lee');
  assert.throws(() => s.issue());
  assert.throws(() => s.begin('team'));
});

test('cancel restores an empty wallet and reset restores day one', () => {
  const s = fresh();
  const start = s.snapshot();
  s.begin('team');
  s.cancel();
  assert.deepEqual(s.snapshot(), start);
  s.advance(10);
  s.reset();
  assert.deepEqual(s.snapshot(), start);
});

test('expiry on the last pending day prevents confirmation', () => {
  const s = fresh();
  s.begin('contract');
  s.advance(7);
  assert.throws(() => s.issue());
  s.cancel();
  assert.throws(() => s.begin('contract'));
  s.begin('research');
  s.issue();
  assert.equal(s.snapshot().current.issued, 8);
});

test('clock rejects invalid input without publishing changes', () => {
  const s = fresh();
  let renders = 0;
  const off = s.subscribe(() => renders++);
  for (const d of [0, -1, 0.5, Infinity, NaN, '1', 100000]) assert.throws(() => s.advance(d));
  assert.equal(renders, 0);
  s.advance(1);
  off();
  s.advance(1);
  assert.equal(renders, 1);
});

test('identity snapshots cannot be forged and sessions are independent', () => {
  const a = fresh(), b = fresh();
  a.invitations()[0].holder = 'Other';
  a.begin('team');
  assert.throws(() => { a.snapshot().pending.group = 'Other'; });
  a.issue();
  assert.equal(a.snapshot().current.holder, 'Alex Morgan');
  assert.throws(() => { a.snapshot().current.status = 'Revoked'; });
  assert.equal(b.snapshot().current, null);
});

test('management is a standalone module and BLE sources do not depend on it', () => {
  const source = file => readFileSync(new URL('../src/' + file, import.meta.url), 'utf8');
  assert.doesNotMatch(source('management.ts'), /\b(import|require|fetch|WebSocket|XMLHttpRequest|Bluetooth|NativeAdapter)\b/);
  for (const file of ['session.ts', 'native.ts', 'Dashboard.tsx'])
    assert.doesNotMatch(source(file), /management|EnrollmentPanel|createSimulator/);
});

test('enrollment never contacts an adapter or fabricates door history', () => {
  const m = createSimulator();
  const history = m.history();
  const calls = [];
  const session = new Session(new Proxy({}, { get(_, key) {
    return () => calls.push(key);
  }}));
  const before = session.snapshot();
  m.simulation.reset();
  m.simulation.begin('contract');
  m.simulation.issue();
  assert.deepEqual(calls, []);
  assert.deepEqual(m.history(), history);
  assert.equal(session.snapshot(), before);
  const wallet = m.simulation.snapshot();
  session.reset();
  assert.equal(m.simulation.snapshot(), wallet);
});
