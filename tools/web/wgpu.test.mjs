import test from 'node:test';
import assert from 'node:assert/strict';
import { shaderBindings, WebGPUHost } from '../../engine/web/wgpu.mjs';

test('a refused picture consumes the list without encoding or submitting GPU work', () => {
  const host = new WebGPUHost();
  Object.assign(host, { discardNext: true, objects: new Map(), next: 0,
    device: { createCommandEncoder() { throw Error('refused work reached the GPU'); } } });
  const ticket = host.submit(new Uint32Array(), new Uint8Array());
  assert.equal(host.object(ticket, 8).state, 1);
  assert.equal(host.discardNext, false);
  assert.throws(() => host.submit(new Uint32Array(), new Uint8Array()), /refused work reached the GPU/);
});
test('WGSL binding reflection accepts Slang and conventional attribute order', () => {
  const got = shaderBindings('@binding(2) @group(0) var t:texture_2d<f32>;\n@group(3)\n@binding(1) var<uniform> u:vec4f;');
  assert.deepEqual([...got], [[0,[2]],[3,[1]]]);
});

test('light blending scales source colour and preserves destination object keys', () => {
  const source = [.8, .6, .4, .25], destination = [.2, .3, .4, 181];
  const factor = (name, channel) => ({ zero: 0, one: 1, src: source[channel], dst: destination[channel], 'src-alpha': source[3], 'dst-alpha': destination[3], 'one-minus-src': 1-source[channel], 'one-minus-src-alpha': 1-source[3] })[name];
  for (const [mode, expected] of [[3, [.4,.45,.5,181]], [4, [.16,.18,.16,181]]]) {
    const blend = new WebGPUHost().blend(mode);
    for (let channel=0; channel<4; channel++) {
      const state = channel === 3 ? blend.alpha : blend.color;
      assert.equal(state.operation, 'add');
      const actual = source[channel]*factor(state.srcFactor,channel) + destination[channel]*factor(state.dstFactor,channel);
      assert(Math.abs(actual-expected[channel])<1e-12, `mode ${mode}, channel ${channel}: ${actual}`);
    }
  }
});
