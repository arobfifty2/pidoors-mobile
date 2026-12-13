import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createSimulator } from '../src/management.ts';

test('synthetic records have unique IDs and resolve to virtual doors', () => {
  const m = createSimulator();
  assert.equal(m.credential().holder, 'Alex Morgan');
  const ids = new Set(m.doors().map(d => d.id));
  assert.equal(ids.size, 3);
  assert.equal(new Set(m.history().map(e => e.id)).size, 5);
  assert.ok(m.history().every(e => ids.has(e.doorId)));
});

test('activity filters partition a stable chronological sample', () => {
  const m = createSimulator();
  for (const outcome of ['Granted', 'Denied']) {
    assert.ok(m.history(outcome).length);
    assert.deepEqual(m.history(outcome), m.history().filter(e => e.outcome === outcome));
  }
  const times = m.history().map(e => e.time);
  assert.deepEqual(times, [...times].sort().reverse());
});

test('view mutations do not leak into fixtures or later sessions', () => {
  const m = createSimulator();
  m.credential().status = 'Suspended';
  m.history()[0].reason = 'Changed';
  m.doors().pop();
  m.doors()[0].name = 'Changed';
  const clean = createSimulator();
  for (const key of ['credential', 'doors', 'history']) assert.deepEqual(m[key](), clean[key]());
});
