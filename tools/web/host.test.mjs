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

test('resize reports points and density while the render target uses real pixels', () => {
  const saved=globalThis.devicePixelRatio,calls=[];
  globalThis.devicePixelRatio=3;
  try{
    const canvas={width:1280,height:720,getBoundingClientRect:()=>({width:390,height:844})};
    const fake={canvas,id:7,exports:{sack_web_resize:(...args)=>{calls.push(args);return 1;}}};
    Host.prototype.resize.call(fake);
    assert.deepEqual([canvas.width,canvas.height],[1170,2532]);
    assert.deepEqual(calls,[[7,390,844,3]]);
    Host.prototype.resize.call(fake);assert.equal(calls.length,1);
    globalThis.devicePixelRatio=2;Host.prototype.resize.call(fake);
    assert.deepEqual([canvas.width,canvas.height],[780,1688]);assert.equal(calls.length,2);
  }finally{if(saved===undefined)delete globalThis.devicePixelRatio;else globalThis.devicePixelRatio=saved;}
});

test('leaving the canvas releases held input and pauses until it regains focus', () => {
  const fake={keys:new Set(['KeyD']),touches:new Map([[1,{}]]),queue:[],inputCount:0,send:Host.prototype.send};
  Host.prototype.pauseForPage.call(fake);
  assert.equal(fake.keys.size,0);assert.equal(fake.touches.size,0);assert.equal(fake.pagePaused,true);
  assert.deepEqual(fake.queue,[{kind:'blur'}]);
  assert.equal(Host.prototype.step.call(fake),true);
});

test('message eleven brackets pipeline preparation without taking window message ten', () => {
  const modes = [], windows = [];
  const memory = new WebAssembly.Memory({ initial: 1 });
  const host = Object.assign(Object.create(Host.prototype), { exports: { memory },
    renderer: { imports: () => ({}), setPreparation: on => modes.push(on) }, followWindow: want => windows.push(want) });
  const message = host.imports().env.sack_web_message, bytes = new Uint8Array(memory.buffer);
  bytes[0] = 1; message(11, 0, 1); bytes[0] = 0; message(11, 0, 1);
  const request = new TextEncoder().encode('{"title":"Game"}'); bytes.set(request); message(10, 0, request.length);
  assert.deepEqual(modes, [true, false]); assert.deepEqual(windows, [{ title: 'Game' }]);
  bytes[0] = 2; assert.throws(() => message(11, 0, 1), /invalid pipeline preparation mode/);
  assert.throws(() => message(11, 0, 0), /invalid pipeline preparation mode/);
});
