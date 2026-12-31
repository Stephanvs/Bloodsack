import test from 'node:test';
import assert from 'node:assert/strict';
import { keyButton, assetURL, Host } from '../../engine/web/host.mjs';

test('physical keyboard codes have engine button names', () => {
  assert.equal(keyButton('KeyD'), 'D'); assert.equal(keyButton('ShiftRight'), 'Shift');
  assert.equal(keyButton('Digit9'), 'Digit9'); assert.equal(keyButton('F12'), 'F12');
  assert.equal(keyButton('F13'), null); assert.equal(keyButton('Semicolon'), null);
});
test('fetch stays in the asset folder, including encoded traversal', () => {
  const base = 'http://localhost/game/index.html';
  assert.equal(assetURL('levels/one.txt', base).pathname, '/game/assets/levels/one.txt');
  for (const path of ['../secret', '%2e%2e/secret', 'a/%2e%2e/secret', '/secret', 'https://other/a', 'a\\b', 'a?b']) assert.throws(() => assetURL(path, base), path);
});
test('pad axes use up-positive game coordinates and held buttons have only edges', () => {
  const fake = { pads: new Map(), queue: [], inputCount: 0, send: Host.prototype.send };
  const pad = { index: 1, axes: [.4, -.7, 0, 0], buttons: [{ pressed: true }] };
  Host.prototype.pollPads.call(fake, [pad]);
  assert.deepEqual(fake.queue.find(x => x.kind === 'left'), { kind: 'left', x: .4, y: .7, pad: 2 });
  assert.equal(fake.queue.filter(x => x.kind === 'down').length, 1);
  fake.queue = []; Host.prototype.pollPads.call(fake, [pad]); assert.equal(fake.queue.length, 0);
  Host.prototype.pollPads.call(fake, []); assert.deepEqual(fake.queue, [{ kind: 'padremoved', pad: 2 }]);
});
test('storage writes merge with earlier keys and report refusal', () => {
  let written;
  const fake = { saved: new Map([['best', '9']]), storageKey: 'test', storage: { setItem: (_, value) => written = value } };
  Host.prototype.save.call(fake, [{ key: 'name', text: 'Ada' }]);
  assert.deepEqual(JSON.parse(written), [{ key: 'best', text: '9' }, { key: 'name', text: 'Ada' }]);
  fake.storage.setItem = () => { throw Error('full'); }; fake.problem = text => written = text;
  Host.prototype.save.call(fake, []); assert.match(written, /full/);
});
