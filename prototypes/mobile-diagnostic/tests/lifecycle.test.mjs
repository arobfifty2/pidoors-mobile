import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createSimulator } from '../src/management.ts';

const setup = {
  Active() {},
  Suspended(s) { s.suspend(); },
  Revoked(s) { s.revoke(); },
  Expired(s) { s.advance(30); },
  Empty(s) { s.reset(); },
  Pending(s) { s.reset(); s.begin('team'); },
};
const transitions = {
  Active: { suspend: 'Suspended', revoke: 'Revoked' },
  Suspended: { reinstate: 'Active', revoke: 'Revoked' },
  Expired: { reissue: 'Pending' },
  Revoked: { reissue: 'Pending' },
  Empty: {}, Pending: { issue: 'Active' },
};

for (const [status, commands] of Object.entries(transitions)) {
  test(status + ' accepts only defined transitions', () => {
    for (const command of ['suspend', 'reinstate', 'revoke', 'reissue', 'issue']) {
      const m = createSimulator(), s = m.simulation;
      setup[status](s);
      const before = s.snapshot();
      const history = m.history();
      if (command in commands) {
        s[command]();
        assert.equal(s.snapshot().pending ? 'Pending' : m.credential().status, commands[command]);
      } else {
        assert.throws(() => s[command]());
        assert.equal(s.snapshot(), before);
      }
      assert.deepEqual(m.history(), history);
    }
  });
}

for (const status of ['Active', 'Suspended']) {
  test(status + ' expires at the boundary and cannot be reinstated', () => {
    const s = createSimulator().simulation;
    setup[status](s);
    s.advance(29);
    assert.equal(s.snapshot().current.status, status);
    s.advance(1);
    assert.equal(s.snapshot().current.status, 'Expired');
    assert.throws(() => s.reinstate());
  });
}

test('revoke is permanent and replacement preserves prior records', () => {
  const s = createSimulator().simulation;
  s.revoke();
  s.advance(31);
  const original = s.snapshot().current;
  assert.equal(original.status, 'Revoked');
  s.reissue();
  s.cancel();
  assert.equal(s.snapshot().current, original);
  s.reissue();
  s.advance(7);
  assert.throws(() => s.issue());
  s.cancel();
  s.reissue();
  s.issue();
  assert.equal(s.snapshot().current.serial, 2);
  assert.equal(s.snapshot().current.holder, original.holder);
  s.advance(30);
  s.reissue();
  s.issue();
  assert.equal(s.snapshot().current.serial, 3);
  assert.deepEqual(s.snapshot().retired.map(x => x.status), ['Revoked', 'Expired']);
  assert.throws(() => s.snapshot().retired.pop());
  assert.throws(() => { original.status = 'Active'; });
  s.reset();
  assert.equal(s.snapshot().retired.length, 0);
});
