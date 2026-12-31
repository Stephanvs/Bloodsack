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
